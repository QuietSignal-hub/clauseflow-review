import { describe, expect, it } from "vitest";
import { buildUrl, filenameFromDisposition } from "./client";
import { ApiError, errorMessage, parseErrorDetail } from "./errors";

describe("parseErrorDetail", () => {
  it("returns a string detail as-is", () => {
    expect(parseErrorDetail({ detail: "High-risk contracts are decided by Senior Counsel" }, 403)).toBe(
      "High-risk contracts are decided by Senior Counsel",
    );
  });

  it("formats FastAPI validation errors with field names", () => {
    const body = {
      detail: [
        { type: "missing", loc: ["body", "supplier_name"], msg: "Field required", input: null },
        { type: "value_error", loc: ["body", "reason"], msg: "Value error, Enter a reason to override" },
      ],
    };
    expect(parseErrorDetail(body, 422)).toBe("Supplier name: Field required; Reason: Enter a reason to override");
  });

  it("skips numeric path parts and location prefixes", () => {
    const body = { detail: [{ loc: ["body", "clauses", 2, "weight"], msg: "Input should be less than or equal to 5" }] };
    expect(parseErrorDetail(body, 422)).toBe("Weight: Input should be less than or equal to 5");
  });

  it("falls back to the status for HTML or empty bodies", () => {
    expect(parseErrorDetail("<html>Bad gateway</html>", 502, "Bad Gateway")).toBe("Request failed (502 Bad Gateway)");
    expect(parseErrorDetail(undefined, 500)).toBe("Request failed (500)");
    expect(parseErrorDetail(undefined, 0)).toMatch(/Could not reach the server/);
  });

  it("uses short plain-text bodies", () => {
    expect(parseErrorDetail("Internal Server Error", 500)).toBe("Internal Server Error");
  });

  it("errorMessage reads ApiError and generic errors", () => {
    expect(errorMessage(new ApiError(409, "Version 1.0 already exists"))).toBe("Version 1.0 already exists");
    expect(errorMessage(new Error("boom"))).toBe("boom");
    expect(errorMessage("weird")).toBe("Something went wrong.");
  });
});

describe("client helpers", () => {
  it("builds query strings without empty values", () => {
    expect(buildUrl("/api/contracts", { tier: "High", status: "", supplier: undefined, queue: null })).toBe(
      "/api/contracts?tier=High",
    );
    expect(buildUrl("/api/contracts")).toBe("/api/contracts");
  });

  it("reads filenames from Content-Disposition", () => {
    expect(filenameFromDisposition('attachment; filename="review-apex-v1.pdf"', "x")).toBe("review-apex-v1.pdf");
    expect(filenameFromDisposition("attachment; filename*=UTF-8''review%20apex.md", "x")).toBe("review apex.md");
    expect(filenameFromDisposition(null, "fallback.md")).toBe("fallback.md");
  });
});
