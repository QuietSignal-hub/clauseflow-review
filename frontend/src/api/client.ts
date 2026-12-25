import { ApiError, parseErrorDetail } from "./errors";

type HeaderProvider = () => Promise<Record<string, string>>;
type QueryValue = string | number | boolean | null | undefined;

let authHeaderProvider: HeaderProvider = async () => ({});

/** Called by the auth layer once the user is known (demo header or Entra bearer token). */
export function setAuthHeaderProvider(provider: HeaderProvider): void {
  authHeaderProvider = provider;
}

export function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const params = new URLSearchParams();
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined || value === null || value === "") continue;
      params.set(key, String(value));
    }
  }
  const qs = params.toString();
  return qs ? `${path}?${qs}` : path;
}

interface RequestOptions {
  query?: Record<string, QueryValue>;
  json?: unknown;
  formData?: FormData;
  signal?: AbortSignal;
  auth?: boolean;
}

async function send(method: string, path: string, options: RequestOptions = {}): Promise<Response> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (options.auth !== false) Object.assign(headers, await authHeaderProvider());

  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData; // the browser sets the multipart boundary
  } else if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, options.query), { method, headers, body, signal: options.signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError(0, parseErrorDetail(undefined, 0));
  }

  if (!response.ok) {
    const parsed = await readBody(response);
    throw new ApiError(response.status, parseErrorDetail(parsed, response.status, response.statusText), parsed);
  }
  return response;
}

async function readBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) return undefined;
  const type = response.headers.get("content-type") ?? "";
  if (type.includes("json")) {
    try {
      return JSON.parse(text);
    } catch {
      return text;
    }
  }
  return text;
}

async function requestJson<T>(method: string, path: string, options?: RequestOptions): Promise<T> {
  const response = await send(method, path, options);
  return (await readBody(response)) as T;
}

/** Pull the filename out of a Content-Disposition header (RFC 5987 form first). */
export function filenameFromDisposition(header: string | null, fallback: string): string {
  if (!header) return fallback;
  const star = /filename\*\s*=\s*(?:UTF-8'')?([^;]+)/i.exec(header);
  if (star) {
    try {
      return decodeURIComponent(star[1].trim().replace(/^"|"$/g, ""));
    } catch {
      /* fall through */
    }
  }
  const plain = /filename\s*=\s*"?([^";]+)"?/i.exec(header);
  return plain ? plain[1].trim() : fallback;
}

export const api = {
  get<T>(path: string, query?: Record<string, QueryValue>, signal?: AbortSignal): Promise<T> {
    return requestJson<T>("GET", path, { query, signal });
  },

  getPublic<T>(path: string): Promise<T> {
    return requestJson<T>("GET", path, { auth: false });
  },

  post<T>(path: string, json?: unknown): Promise<T> {
    return requestJson<T>("POST", path, { json: json ?? {} });
  },

  upload<T>(path: string, formData: FormData): Promise<T> {
    return requestJson<T>("POST", path, { formData });
  },

  /** Download a file with the auth header attached, then save it through a temporary link. */
  async download(path: string, query: Record<string, QueryValue>, fallbackName: string): Promise<void> {
    const response = await send("GET", path, { query });
    const blob = await response.blob();
    const name = filenameFromDisposition(response.headers.get("content-disposition"), fallbackName);
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },
};
