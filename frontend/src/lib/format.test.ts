import { describe, expect, it } from "vitest";
import { formatBytes, formatCurrency, formatDate, formatMinutes, formatPercent } from "./format";

describe("format helpers", () => {
  it("reads date-only values as calendar dates in any time zone", () => {
    expect(formatDate("2026-11-16")).toBe("Nov 16, 2026");
  });

  it("formats money, percentages, minutes and sizes", () => {
    expect(formatCurrency(250000)).toBe("$250,000");
    expect(formatCurrency(null)).toBe("—");
    expect(formatPercent(0.825)).toBe("83%");
    expect(formatPercent(null)).toBe("—");
    expect(formatMinutes(14.4)).toBe("14 min");
    expect(formatMinutes(4.25)).toBe("4.3 min");
    expect(formatBytes(48213)).toBe("47.1 KB");
  });
});
