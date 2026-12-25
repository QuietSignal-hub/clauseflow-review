/** Error raised for any non-2xx API response or network failure. */
export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, message: string, body?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

const LOCATION_PREFIXES = new Set(["body", "query", "path", "header", "form", "cookie"]);

function humanizeField(name: string): string {
  const words = name.replace(/_/g, " ").trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function cleanMessage(message: string): string {
  // Pydantic v2 prefixes messages raised from validators with "Value error, ".
  return message.replace(/^Value error,\s*/i, "").trim();
}

interface ValidationItem {
  loc?: unknown;
  msg?: unknown;
}

function formatValidationItem(item: ValidationItem): string {
  const message = typeof item.msg === "string" ? cleanMessage(item.msg) : "Invalid value";
  const loc = Array.isArray(item.loc) ? item.loc : [];
  const field = [...loc]
    .reverse()
    .find((part) => typeof part === "string" && !LOCATION_PREFIXES.has(part)) as string | undefined;
  if (!field) return message;
  return `${humanizeField(field)}: ${message}`;
}

/**
 * Turn an API error body into one readable sentence.
 * Handles {"detail": "text"}, FastAPI validation arrays, plain-text bodies, and empty bodies.
 */
export function parseErrorDetail(body: unknown, status: number, statusText = ""): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) return detail.trim();
    if (Array.isArray(detail) && detail.length > 0) {
      const messages = detail.map((item) =>
        item && typeof item === "object" ? formatValidationItem(item as ValidationItem) : String(item),
      );
      return Array.from(new Set(messages)).join("; ");
    }
    if (detail && typeof detail === "object") return JSON.stringify(detail);
  }
  if (typeof body === "string" && body.trim() && body.trim().length <= 300 && !body.trim().startsWith("<")) {
    return body.trim();
  }
  if (status === 0) return "Could not reach the server. Check that the API is running.";
  const suffix = statusText ? ` ${statusText}` : "";
  return `Request failed (${status}${suffix})`;
}

/** Message for anything thrown by a query or mutation. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return "Something went wrong.";
}
