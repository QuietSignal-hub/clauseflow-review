"""Run a review engine over CUAD contracts and score clause extraction (and optionally classification).

Examples (from the repo root):
  .venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json --engine baseline --split dev
  LLM_PROVIDER=bedrock .venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json \
      --engine llm --split dev --limit 5 --classify --yes

LLM runs cost money: the script prints an estimate and stops unless --yes is given.
Model replies are cached in eval/.cache/llm_cache.db, so re-running the same configuration is free.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import REPO_ROOT
from .cuad import CuadContract, load_cuad
from .metrics import ClauseCounts, fmt
from .split import load_or_create_split

from app.config import Settings  # noqa: E402
from app.db import Base, make_engine, make_session_factory  # noqa: E402
from app.engine import ReviewEngine, baseline_engine, build_review_engine, extract_clause, review_clause  # noqa: E402
from app.llm.cache import CachedProvider  # noqa: E402
from app.parsing import Page, chunk_pages  # noqa: E402
from app.playbook import PlaybookClause, load_playbook_file  # noqa: E402

PLAYBOOK_PATH = REPO_ROOT / "playbook" / "playbook_v1.yaml"


def build_engine(kind: str, settings: Settings) -> ReviewEngine:
    if kind == "baseline":
        return baseline_engine()
    if settings.llm_provider == "baseline":
        raise SystemExit("--engine llm needs LLM_PROVIDER=bedrock, foundry or azure_openai (env var or .env).")
    cache_path = REPO_ROOT / "eval" / ".cache" / "llm_cache.db"
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_engine = make_engine(f"sqlite:///{cache_path}")
    Base.metadata.create_all(cache_engine)
    return build_review_engine(settings.model_copy(update={"llm_cache_enabled": True}), make_session_factory(cache_engine))


def evaluate(
    contracts: list[CuadContract],
    clauses: list[PlaybookClause],
    engine: ReviewEngine,
    *,
    classify: bool = False,
    workers: int = 4,
) -> tuple[list[dict], dict]:
    prepared = {c.title: ([Page(1, c.text)], chunk_pages([Page(1, c.text)])) for c in contracts}

    def run(job: tuple[CuadContract, PlaybookClause]) -> dict:
        contract, clause = job
        pages, chunks = prepared[contract.title]
        row = {"title": contract.title, "clause_code": clause.code, "clause_name": clause.name,
               "gold_spans": contract.gold(clause.cuad_categories)}
        if classify:
            finding = review_clause(clause, pages, chunks, engine)
            predicted = finding.source_text if finding.verified else None
            status = "verified" if finding.verified else "unverified" if finding.needs_human_check else "not_found"
            row.update(status=status, predicted_text=predicted, predicted_level=finding.deviation_level,
                       confidence=finding.confidence)
        else:
            attempt = extract_clause(clause, pages, chunks, engine)
            predicted = attempt.output.source_text if attempt.status == "verified" and attempt.output else None
            row.update(status=attempt.status, predicted_text=predicted, predicted_level=None,
                       confidence=attempt.output.confidence if attempt.output else None)
        return row

    jobs = [(c, clause) for c in contracts for clause in clauses]
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        rows = list(pool.map(run, jobs))

    per_clause = {c.code: ClauseCounts() for c in clauses}
    for row in rows:
        row["match"] = per_clause[row["clause_code"]].add(row["predicted_text"], row["gold_spans"])
    overall = ClauseCounts()
    for counts in per_clause.values():
        overall.merge(counts)
    metrics = {"per_clause": {code: c.as_dict() for code, c in per_clause.items()}, "overall": overall.as_dict()}
    return rows, metrics


def metrics_markdown(metrics: dict, clauses: list[PlaybookClause], info: dict) -> str:
    lines = [
        f"### Extraction results: {info['engine_label']} on CUAD {info['split']} ({info['contracts']} contracts)",
        "",
        "| Clause | Precision | Recall | F1 | Missing-clause accuracy | TP | FP | FN | TN |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for clause in clauses:
        m = metrics["per_clause"][clause.code]
        lines.append(f"| {clause.code} {clause.name} | {fmt(m['precision'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | "
                     f"{fmt(m['missing_accuracy'])} | {m['tp']} | {m['fp']} | {m['fn']} | {m['tn']} |")
    o = metrics["overall"]
    lines.append(f"| **Overall (micro-average)** | **{fmt(o['precision'])}** | **{fmt(o['recall'])}** | **{fmt(o['f1'])}** | "
                 f"{fmt(o['missing_accuracy'])} | {o['tp']} | {o['fp']} | {o['fn']} | {o['tn']} |")
    lines += ["", f"Model: `{info['model_version']}` · prompts: {', '.join(info['prompt_versions']) or 'n/a'} · "
                  f"playbook {info['playbook_version']} · run {info['finished_at']}"]
    return "\n".join(lines) + "\n"


def write_outputs(out_dir: Path, rows: list[dict], metrics: dict, info: dict, clauses: list[PlaybookClause]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "predictions.jsonl").open("w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (out_dir / "run_info.json").write_text(json.dumps(info, indent=2) + "\n")
    (out_dir / "metrics.md").write_text(metrics_markdown(metrics, clauses, info))


def main(argv: list[str] | None = None) -> Path:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cuad", required=True, type=Path, help="Path to CUAD's SQuAD-format JSON (e.g. CUADv1.json)")
    parser.add_argument("--engine", choices=["baseline", "llm"], default="baseline")
    parser.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    parser.add_argument("--limit", type=int, default=None, help="Only the first N contracts of the split")
    parser.add_argument("--classify", action="store_true", help="Also classify verified clauses (doubles LLM calls)")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, default=None, help="Output folder (default eval/results/<timestamp>-...)")
    parser.add_argument("--yes", action="store_true", help="Confirm an LLM run that will spend money")
    args = parser.parse_args(argv)

    playbook = load_playbook_file(PLAYBOOK_PATH)
    contracts = load_cuad(args.cuad)
    if args.split != "all":
        wanted = load_or_create_split(contracts)[args.split]
        by_title = {c.title: c for c in contracts}
        contracts = [by_title[t] for t in wanted if t in by_title]
    if args.limit:
        contracts = contracts[: args.limit]
    if not contracts:
        raise SystemExit("No contracts selected.")

    settings = Settings()
    if args.engine == "llm" and not args.yes:
        calls = len(contracts) * len(playbook.clauses) * (2 if args.classify else 1)
        print(f"This run makes up to {calls} model calls ({len(contracts)} contracts x {len(playbook.clauses)} clauses"
              f"{' x 2 steps' if args.classify else ''}) on {settings.engine_label}.")
        print("Cached calls are free. Re-run with --yes to proceed.")
        raise SystemExit(2)

    engine = build_engine(args.engine, settings)
    started = datetime.now(timezone.utc)
    rows, metrics = evaluate(contracts, playbook.clauses, engine, classify=args.classify, workers=args.workers)
    finished = datetime.now(timezone.utc)

    provider = getattr(engine.extractor, "provider", None)
    info = {
        "engine": engine.name,
        "engine_label": "Rules baseline" if engine.name == "baseline" else settings.engine_label,
        "model_version": engine.model_version,
        "prompt_versions": engine.prompt_versions,
        "playbook_version": playbook.version,
        "split": args.split,
        "contracts": len(contracts),
        "classify": args.classify,
        "cache_hits": provider.hits if isinstance(provider, CachedProvider) else None,
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": finished.isoformat(timespec="seconds"),
        "seconds": round((finished - started).total_seconds(), 1),
    }
    out_dir = args.out or REPO_ROOT / "eval" / "results" / f"{started:%Y%m%d-%H%M%S}-{engine.name}-{args.split}"
    write_outputs(out_dir, rows, metrics, info, playbook.clauses)
    print(metrics_markdown(metrics, playbook.clauses, info))
    print(f"Saved to {out_dir}")
    return out_dir


if __name__ == "__main__":
    main()
