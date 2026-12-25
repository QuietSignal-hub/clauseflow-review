// Renders every screen against a mocked API (fixtures follow the API contract), to catch
// runtime errors and wiring mistakes that unit tests miss.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { AuthProvider } from "./auth/AuthProvider";
import { fixtureRoutes } from "./test/fixtures";

const requests: { url: string; headers: Record<string, string> }[] = [];

function mockFetch(routes: Record<string, unknown>) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      requests.push({ url, headers: (init?.headers ?? {}) as Record<string, string> });
      const path = url.split("?")[0];
      if (path in routes) {
        return new Response(JSON.stringify(routes[path]), { status: 200, headers: { "content-type": "application/json" } });
      }
      return new Response(JSON.stringify({ detail: `No fixture for ${path}` }), {
        status: 404,
        headers: { "content-type": "application/json" },
      });
    }),
  );
}

function renderAt(path: string, persona: string | null = "priya@northfield.example") {
  if (persona) window.localStorage.setItem("clauseflow.demoUser", persona);
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <AuthProvider>
          <App />
        </AuthProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  requests.length = 0;
  window.localStorage.clear();
  mockFetch(fixtureRoutes());
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("app smoke test", () => {
  it("asks for a persona when none is stored", async () => {
    const user = userEvent.setup();
    renderAt("/contracts", null);
    expect(await screen.findByText("Choose a persona to continue")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Priya Shah/ }));
    expect(await screen.findByRole("heading", { name: "Contracts" })).toBeInTheDocument();
    expect(window.localStorage.getItem("clauseflow.demoUser")).toBe("priya@northfield.example");
  });

  it("lists contracts and sends the demo user header", async () => {
    renderAt("/contracts");
    expect(await screen.findByRole("link", { name: "Apex Precision Castings" })).toBeInTheDocument();
    expect(screen.getByText("$250,000")).toBeInTheDocument();
    const listCall = requests.find((r) => r.url.startsWith("/api/contracts"));
    expect(listCall?.headers["X-Demo-User"]).toBe("priya@northfield.example");
  });

  it("shows contract detail with versions", async () => {
    renderAt("/contracts/c-1");
    expect(await screen.findByRole("heading", { name: "Apex Precision Castings" })).toBeInTheDocument();
    expect(screen.getByText("apex-msa-v2.pdf")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open review" })).toHaveAttribute("href", "/reviews/r-2");
  });

  it("renders the review workspace and highlights a cited clause", async () => {
    const user = userEvent.setup();
    renderAt("/reviews/r-2");
    expect(await screen.findByRole("heading", { name: /clause review/ })).toBeInTheDocument();
    expect(screen.getByText("Limitation of liability")).toBeInTheDocument();
    expect(screen.getByText("Needs human check")).toBeInTheDocument();
    expect(screen.getByText(/Overrode to Fallback/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Complete the review" })).toBeInTheDocument();

    await screen.findByLabelText("Page 2");
    await user.click(screen.getByRole("button", { name: "Page 2" }));
    const page = screen.getByLabelText("Page 2");
    const mark = page.querySelector("mark.cf-highlight");
    expect(mark?.textContent).toContain("IN NO EVENT SHALL SUPPLIER'S AGGREGATE LIABILITY EXCEED THE FEES PAID\nIN THE THREE");
  });

  it("shows the version comparison tab", async () => {
    const user = userEvent.setup();
    renderAt("/reviews/r-2");
    await user.click(await screen.findByRole("tab", { name: "Compare with previous version" }));
    expect(await screen.findByText("Version 1 → version 2")).toBeInTheDocument();
    expect(screen.getByText("Improved")).toBeInTheDocument();
  });

  it("blocks requesters from reviews", async () => {
    renderAt("/reviews/r-2", "marcus@northfield.example");
    expect(await screen.findByText("Your role can't open clause reviews")).toBeInTheDocument();
  });

  it("renders the playbook and lets counsel open the editor", async () => {
    const user = userEvent.setup();
    renderAt("/playbook", "elena@northfield.example");
    expect(await screen.findByText("Version 1.0")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Edit and publish new version" }));
    expect(screen.getByText("Editing a new version based on v1.0")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Publish…" })).toBeDisabled();
  });

  it("renders the dashboard with null-safe metrics", async () => {
    renderAt("/dashboard");
    expect(await screen.findByText("No completed reviews yet")).toBeInTheDocument();
    expect(screen.getByText("82%")).toBeInTheDocument();
  });

  it("shows the audit log to counsel and hides it from reviewers", async () => {
    renderAt("/audit", "elena@northfield.example");
    const table = await screen.findByRole("table");
    expect(within(table).getByText("finding.decision")).toBeInTheDocument();
    expect(within(table).getByText("System")).toBeInTheDocument();
  });

  it("hides the audit nav item from reviewers", async () => {
    renderAt("/contracts");
    await screen.findByRole("heading", { name: "Contracts" });
    expect(screen.queryByRole("link", { name: "Audit log" })).not.toBeInTheDocument();
  });

  it("validates the upload form before sending", async () => {
    const user = userEvent.setup();
    renderAt("/contracts/new");
    await user.click(await screen.findByRole("button", { name: "Upload and review" }));
    expect(screen.getByText("Choose a contract file to upload.")).toBeInTheDocument();
    expect(screen.getByText("Enter the supplier name.")).toBeInTheDocument();
    expect(requests.some((r) => r.url === "/api/contracts" && r.headers["Content-Type"] === undefined)).toBe(false);
  });

  it("shows a 404 page for unknown routes", async () => {
    renderAt("/nope");
    expect(await screen.findByText("Page not found")).toBeInTheDocument();
  });
});
