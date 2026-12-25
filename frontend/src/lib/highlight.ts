// Finds a clause quote inside extracted page text so the document viewer can highlight it.
// Whitespace-insensitive (line breaks and runs of spaces match any whitespace) and case-sensitive,
// mirroring the backend's verbatim check. Curly quotes and non-breaking spaces are treated as their
// plain equivalents. Every substitution is one character for one character, so offsets found in the
// normalized text are valid offsets in the original text.

const CHAR_MAP: Record<string, string> = {
  "‘": "'",
  "’": "'",
  "‚": "'",
  "‛": "'",
  "“": '"',
  "”": '"',
  "„": '"',
  " ": " ",
};

const CHAR_PATTERN = /[‘’‚‛“”„ ]/g;

export function normalizeQuotes(text: string): string {
  return text.replace(CHAR_PATTERN, (ch) => CHAR_MAP[ch] ?? ch);
}

function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Build a regex for `quote`; null when the quote has no visible characters. */
export function buildQuotePattern(quote: string): RegExp | null {
  const tokens = normalizeQuotes(quote).split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return null;
  return new RegExp(tokens.map(escapeRegExp).join("\\s+"));
}

export interface Match {
  start: number;
  end: number;
}

export function findQuote(text: string, quote: string): Match | null {
  const pattern = buildQuotePattern(quote);
  if (!pattern) return null;
  const match = pattern.exec(normalizeQuotes(text));
  if (!match) return null;
  return { start: match.index, end: match.index + match[0].length };
}

export interface Segment {
  text: string;
  highlight: boolean;
}

/** Split text into plain and highlighted segments (one highlight: the first match). */
export function splitForHighlight(text: string, quote: string | null | undefined): Segment[] {
  if (!quote) return [{ text, highlight: false }];
  const match = findQuote(text, quote);
  if (!match) return [{ text, highlight: false }];
  const segments: Segment[] = [];
  if (match.start > 0) segments.push({ text: text.slice(0, match.start), highlight: false });
  segments.push({ text: text.slice(match.start, match.end), highlight: true });
  if (match.end < text.length) segments.push({ text: text.slice(match.end), highlight: false });
  return segments;
}
