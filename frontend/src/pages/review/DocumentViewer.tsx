import { useEffect, useMemo, useRef } from "react";
import { useReviewPages } from "../../api/hooks";
import { ErrorBlock, LoadingBlock } from "../../components/States";
import { findQuote, splitForHighlight } from "../../lib/highlight";

export interface Selection {
  findingId: string;
  pageNo: number | null;
  quote: string | null;
  /** Changes on every click, so clicking the same link again scrolls again. */
  nonce: number;
}

interface Props {
  reviewId: string;
  selection: Selection | null;
}

/** S4: the extracted contract text, page by page, with the selected clause highlighted. */
export function DocumentViewer({ reviewId, selection }: Props) {
  const pages = useReviewPages(reviewId);
  const pageRefs = useRef(new Map<number, HTMLElement>());
  const markRef = useRef<HTMLElement | null>(null);

  // Where to highlight: the cited page if the quote is there, otherwise the first page that has it.
  const target = useMemo(() => {
    if (!selection || !pages.data) return null;
    const list = pages.data.pages;
    const cited = list.find((p) => p.page_no === selection.pageNo);
    if (selection.quote) {
      if (cited && findQuote(cited.text, selection.quote)) return { pageNo: cited.page_no, found: true };
      const other = list.find((p) => findQuote(p.text, selection.quote ?? ""));
      if (other) return { pageNo: other.page_no, found: true };
    }
    return { pageNo: cited?.page_no ?? null, found: false };
  }, [selection, pages.data]);

  useEffect(() => {
    if (!selection || !target) return;
    const element = (target.found ? markRef.current : null) ?? (target.pageNo ? pageRefs.current.get(target.pageNo) : null);
    element?.scrollIntoView?.({ behavior: "smooth", block: target.found ? "center" : "start" });
  }, [selection, target]);

  if (pages.isPending) return <LoadingBlock label="Loading contract text…" />;
  if (pages.isError) return <ErrorBlock title="Couldn't load the contract text" error={pages.error} />;

  return (
    <div className="space-y-3">
      {selection === null ? (
        <p className="rounded-md bg-slate-50 px-3 py-2 text-sm text-slate-600 ring-1 ring-slate-200">
          Select <span className="font-medium">Page N</span> on a finding to jump to its clause.
        </p>
      ) : (
        target &&
        !target.found &&
        selection.quote && (
          <p role="status" className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 ring-1 ring-amber-200">
            Couldn't find this quote word for word in the extracted text
            {target.pageNo ? ` (showing page ${target.pageNo})` : ""}. It may run across a page break, or it may be
            one of the quotes flagged for a human check.
          </p>
        )
      )}
      {pages.data.pages.map((page) => {
        const highlightHere = Boolean(selection && target?.found && target.pageNo === page.page_no);
        const segments = highlightHere ? splitForHighlight(page.text, selection?.quote) : [{ text: page.text, highlight: false }];
        return (
          <article
            key={page.page_no}
            ref={(element) => {
              if (element) pageRefs.current.set(page.page_no, element);
              else pageRefs.current.delete(page.page_no);
            }}
            className={`scroll-mt-4 rounded-lg bg-white ring-1 ${
              target?.pageNo === page.page_no && selection ? "ring-indigo-400" : "ring-slate-200"
            }`}
            aria-label={`Page ${page.page_no}`}
          >
            <header className="border-b border-slate-100 px-4 py-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Page {page.page_no}
            </header>
            <pre className="overflow-x-auto whitespace-pre-wrap break-words px-4 py-3 font-sans text-sm leading-relaxed text-slate-800">
              {page.text.trim() ? (
                segments.map((segment, index) =>
                  segment.highlight ? (
                    <mark
                      key={index}
                      ref={(element) => {
                        markRef.current = element;
                      }}
                      className="cf-highlight"
                    >
                      {segment.text}
                    </mark>
                  ) : (
                    <span key={index}>{segment.text}</span>
                  ),
                )
              ) : (
                <span className="italic text-slate-400">No text on this page.</span>
              )}
            </pre>
          </article>
        );
      })}
    </div>
  );
}
