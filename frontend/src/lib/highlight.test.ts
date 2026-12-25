import { describe, expect, it } from "vitest";
import { buildQuotePattern, findQuote, normalizeQuotes, splitForHighlight } from "./highlight";

const PAGE =
  "9. LIMITATION OF LIABILITY\n9.1 IN NO EVENT SHALL SUPPLIER'S AGGREGATE\nLIABILITY EXCEED THE FEES PAID (3) MONTHS [sic].";

describe("highlight matcher", () => {
  it("matches across line breaks and repeated spaces", () => {
    const match = findQuote(PAGE, "IN NO EVENT SHALL SUPPLIER'S   AGGREGATE LIABILITY EXCEED");
    expect(match).not.toBeNull();
    expect(PAGE.slice(match!.start, match!.end)).toBe("IN NO EVENT SHALL SUPPLIER'S AGGREGATE\nLIABILITY EXCEED");
  });

  it("treats curly quotes in the quote or the page as straight quotes", () => {
    expect(findQuote(PAGE, "SUPPLIER’S AGGREGATE")).not.toBeNull();
    const curlyPage = "the Supplier’s “fees” apply";
    const match = findQuote(curlyPage, 'Supplier\'s "fees"');
    expect(match).toEqual({ start: 4, end: 4 + 'Supplier\'s "fees"'.length });
  });

  it("is case-sensitive, like the backend's verbatim check", () => {
    expect(findQuote(PAGE, "in no event shall supplier")).toBeNull();
  });

  it("escapes regex characters in the quote", () => {
    expect(findQuote(PAGE, "FEES PAID (3) MONTHS [sic].")).not.toBeNull();
    expect(findQuote("a+b cost $5.00", "a+b cost $5.00")).toEqual({ start: 0, end: 14 });
    expect(findQuote("aXb", "a.b")).toBeNull();
  });

  it("returns null for blank quotes and missing text", () => {
    expect(buildQuotePattern("   \n ")).toBeNull();
    expect(findQuote(PAGE, "")).toBeNull();
    expect(findQuote(PAGE, "SUPPLIER SHALL INDEMNIFY")).toBeNull();
  });

  it("splits text into plain and highlighted segments", () => {
    const segments = splitForHighlight("before QUOTE TEXT after", "QUOTE TEXT");
    expect(segments).toEqual([
      { text: "before ", highlight: false },
      { text: "QUOTE TEXT", highlight: true },
      { text: " after", highlight: false },
    ]);
    expect(splitForHighlight("no match here", "absent")).toEqual([{ text: "no match here", highlight: false }]);
    expect(splitForHighlight("text", null)).toEqual([{ text: "text", highlight: false }]);
  });

  it("keeps offsets valid because every substitution is one character", () => {
    const text = "“quoted” text";
    expect(normalizeQuotes(text)).toHaveLength(text.length);
  });
});
