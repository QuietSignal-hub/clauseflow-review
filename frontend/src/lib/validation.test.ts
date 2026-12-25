import { describe, expect, it } from "vitest";
import type { PlaybookClauseIn } from "../api/types";
import {
  hasErrors,
  splitList,
  validateContractMetadata,
  validateOverride,
  validatePublish,
  validateUploadFile,
} from "./validation";

function file(name: string, size: number): File {
  const f = new File(["x"], name);
  Object.defineProperty(f, "size", { value: size });
  return f;
}

describe("override validation", () => {
  it("requires a reason", () => {
    expect(validateOverride({ override_level: "D1", reason: "   " })).toEqual({ reason: "Enter a reason to override" });
  });

  it("requires a corrected level", () => {
    expect(validateOverride({ override_level: "", reason: "Sole-source supplier" }).override_level).toBeDefined();
  });

  it("passes with a level and a reason", () => {
    expect(hasErrors(validateOverride({ override_level: "D1", reason: "Counsel approved by email" }))).toBe(false);
  });
});

describe("upload validation", () => {
  it("accepts PDF, DOCX and TXT within the size limit", () => {
    expect(validateUploadFile(file("msa.PDF", 1000), 20)).toBeNull();
    expect(validateUploadFile(file("msa.docx", 1000), 20)).toBeNull();
    expect(validateUploadFile(file("msa.txt", 1000), 20)).toBeNull();
  });

  it("rejects other types, empty files and oversized files", () => {
    expect(validateUploadFile(file("msa.doc", 1000), 20)).toMatch(/Unsupported file type ".doc"/);
    expect(validateUploadFile(file("msa.pdf", 0), 20)).toMatch(/empty/);
    expect(validateUploadFile(file("msa.pdf", 21 * 1024 * 1024), 20)).toMatch(/20 MB/);
    expect(validateUploadFile(null, 20)).toMatch(/Choose/);
  });

  it("requires all contract metadata", () => {
    const errors = validateContractMetadata({ supplier_name: "", contract_type: "", category: "", estimated_value: "-5" });
    expect(Object.keys(errors).sort()).toEqual(["category", "contract_type", "estimated_value", "supplier_name"]);
    expect(
      hasErrors(
        validateContractMetadata({
          supplier_name: "Apex",
          contract_type: "MSA",
          category: "Direct materials",
          estimated_value: "250000",
        }),
      ),
    ).toBe(false);
  });
});

describe("playbook publish validation", () => {
  const clause: PlaybookClauseIn = {
    code: "C1",
    name: "Limitation of liability",
    weight: 5,
    definition: "",
    keywords: [],
    cuad_categories: [],
    preferred: "12 months",
    fallback: "Contract value",
    red_flag: "Uncapped",
  };

  it("requires a new, unique version label", () => {
    expect(validatePublish({ version_label: "", notes: "" }, [clause], []).form.version_label).toBeDefined();
    expect(validatePublish({ version_label: "1.0", notes: "" }, [clause], ["1.0"]).form.version_label).toMatch(/exists/);
  });

  it("checks weights and duplicate codes", () => {
    const result = validatePublish({ version_label: "1.1", notes: "" }, [clause, { ...clause, weight: 7 }], ["1.0"]);
    expect(result.clauses.join(" ")).toMatch(/used twice/);
    expect(result.clauses.join(" ")).toMatch(/weight must be/);
  });

  it("splits comma lists", () => {
    expect(splitList(" a, b ,,c ")).toEqual(["a", "b", "c"]);
  });
});
