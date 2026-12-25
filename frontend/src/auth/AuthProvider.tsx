import { useQueryClient } from "@tanstack/react-query";
import { Fragment, useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, setAuthHeaderProvider } from "../api/client";
import { errorMessage } from "../api/errors";
import type { ConfigOut, UserOut } from "../api/types";
import { Button } from "../components/Button";
import { Spinner } from "../components/States";
import { AuthContext, type AuthContextValue } from "./context";
import type { EntraAuth } from "./entra";
import { PersonaPicker } from "./PersonaPicker";
import { clearStoredDemoUser, readStoredDemoUser, storeDemoUser } from "./storage";

type State =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "choose"; config: ConfigOut; demoUsers: UserOut[] }
  | { status: "signing-in"; config: ConfigOut }
  | { status: "ready"; config: ConfigOut; user: UserOut; demoUsers: UserOut[] };

function applyDemoHeader(email: string | null) {
  const headers: Record<string, string> = email ? { "X-Demo-User": email } : {};
  setAuthHeaderProvider(async () => headers);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [state, setState] = useState<State>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const entraRef = useRef<EntraAuth | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function start() {
      try {
        const config = await api.getPublic<ConfigOut>("/api/config");
        if (config.auth_mode === "entra") {
          if (!config.entra) throw new Error("Sign-in is not configured: the server has no Entra ID settings.");
          const { getEntraAuth } = await import("./entra");
          const entra = await getEntraAuth(config.entra);
          entraRef.current = entra;
          if (!entra.account) {
            if (!cancelled) setState({ status: "signing-in", config });
            await entra.login();
            return;
          }
          setAuthHeaderProvider(async () => ({ Authorization: `Bearer ${await entra.getToken()}` }));
          const user = await api.get<UserOut>("/api/me");
          if (!cancelled) setState({ status: "ready", config, user, demoUsers: [] });
          return;
        }

        const demoUsers = await api.getPublic<UserOut[]>("/api/demo-users");
        const stored = readStoredDemoUser();
        const user = demoUsers.find((u) => u.email === stored) ?? null;
        if (cancelled) return;
        if (user) {
          applyDemoHeader(user.email);
          setState({ status: "ready", config, user, demoUsers });
        } else {
          setState({ status: "choose", config, demoUsers });
        }
      } catch (error) {
        if (!cancelled) setState({ status: "error", message: errorMessage(error) });
      }
    }
    void start();
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const chooseDemoUser = useCallback(
    (email: string) => {
      if (state.status !== "choose" && state.status !== "ready") return;
      const user = state.demoUsers.find((u) => u.email === email);
      if (!user) return;
      storeDemoUser(user.email);
      applyDemoHeader(user.email);
      queryClient.clear();
      setState({ status: "ready", config: state.config, user, demoUsers: state.demoUsers });
    },
    [queryClient, state],
  );

  const signOut = useCallback(() => {
    if (state.status !== "ready") return;
    if (state.config.auth_mode === "entra") {
      void entraRef.current?.logout();
      return;
    }
    clearStoredDemoUser();
    applyDemoHeader(null);
    queryClient.clear();
    setState({ status: "choose", config: state.config, demoUsers: state.demoUsers });
  }, [queryClient, state]);

  const value = useMemo<AuthContextValue | null>(
    () =>
      state.status === "ready"
        ? {
            config: state.config,
            user: state.user,
            demoUsers: state.demoUsers,
            switchUser: chooseDemoUser,
            signOut,
          }
        : null,
    [state, chooseDemoUser, signOut],
  );

  if (state.status === "loading" || state.status === "signing-in") {
    return (
      <FullScreen>
        <div className="flex items-center gap-3 text-slate-600">
          <Spinner />
          <span>{state.status === "loading" ? "Loading ClauseFlow Review…" : "Redirecting to Microsoft sign-in…"}</span>
        </div>
      </FullScreen>
    );
  }

  if (state.status === "error") {
    return (
      <FullScreen>
        <div className="max-w-md rounded-lg bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <h1 className="text-lg font-semibold text-slate-900">Can't start ClauseFlow Review</h1>
          <p className="mt-2 text-slate-600">{state.message}</p>
          <p className="mt-2 text-sm text-slate-500">
            If you're running locally, start the API on port 8000 and reload this page.
          </p>
          <Button className="mt-4" onClick={() => setAttempt((n) => n + 1)}>
            Try again
          </Button>
        </div>
      </FullScreen>
    );
  }

  if (state.status === "choose") {
    return <PersonaPicker users={state.demoUsers} onChoose={chooseDemoUser} />;
  }

  return (
    <AuthContext.Provider value={value}>
      {/* Remount the app when the persona changes so every screen refetches with the new identity. */}
      <Fragment key={state.user.id}>{children}</Fragment>
    </AuthContext.Provider>
  );
}

function FullScreen({ children }: { children: ReactNode }) {
  return <div className="flex min-h-screen items-center justify-center p-4">{children}</div>;
}
