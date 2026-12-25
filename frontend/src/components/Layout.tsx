import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/context";
import { canViewAudit } from "../lib/permissions";
import { Badge } from "./Badge";
import { Logo } from "./Logo";

function navClass({ isActive }: { isActive: boolean }) {
  return `rounded-md px-3 py-2 text-sm font-medium whitespace-nowrap ${
    isActive ? "bg-indigo-50 text-indigo-700" : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
  }`;
}

export function Layout() {
  const { config, user } = useAuth();
  const showAudit = canViewAudit(user);

  return (
    <div className="flex min-h-screen flex-col">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2"
      >
        Skip to content
      </a>
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6 lg:px-8">
          <NavLink to="/contracts" className="flex shrink-0 items-center gap-2.5">
            <Logo />
            <span className="leading-tight">
              <span className="block font-semibold text-slate-900">ClauseFlow Review</span>
              <span className="block text-xs text-slate-500">Northfield Components (demo)</span>
            </span>
          </NavLink>
          <nav aria-label="Main" className="order-3 -mx-1 flex w-full gap-1 overflow-x-auto md:order-none md:mx-0 md:w-auto">
            <NavLink to="/contracts" className={navClass}>
              Contracts
            </NavLink>
            <NavLink to="/dashboard" className={navClass}>
              Dashboard
            </NavLink>
            <NavLink to="/playbook" className={navClass}>
              Playbook
            </NavLink>
            {showAudit && (
              <NavLink to="/audit" className={navClass}>
                Audit log
              </NavLink>
            )}
          </nav>
          <div className="ml-auto flex min-w-0 items-center gap-3">
            <Badge
              className="hidden max-w-[16rem] truncate bg-slate-100 text-slate-700 ring-slate-500/20 sm:inline-flex"
              title={`Review engine: ${config.engine_label}`}
            >
              <span className="truncate">{config.engine_label}</span>
            </Badge>
            <UserMenu />
          </div>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-4 text-xs text-slate-500 sm:px-6 lg:px-8">
          ClauseFlow Review v{config.app_version} · Portfolio demo with a fictional client. The AI suggests; a person
          decides every flag.
        </div>
      </footer>
    </div>
  );
}

function UserMenu() {
  const { config, user, demoUsers, switchUser, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false);
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const initials = user.display_name
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  const isDemo = config.auth_mode === "demo";

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className="flex items-center gap-2 rounded-full py-1 pl-1 pr-2 hover:bg-slate-100"
      >
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-600 text-xs font-semibold text-white">
          {initials}
        </span>
        <span className="hidden text-left leading-tight sm:block">
          <span className="block text-sm font-medium text-slate-900">{user.display_name}</span>
          <span className="block text-xs text-slate-500">{user.roles.join(", ")}</span>
        </span>
        <svg className="h-4 w-4 text-slate-500" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
          <path d="M5.23 7.21a.75.75 0 0 1 1.06.02L10 11.17l3.71-3.94a.75.75 0 1 1 1.08 1.04l-4.25 4.5a.75.75 0 0 1-1.08 0l-4.25-4.5a.75.75 0 0 1 .02-1.06z" />
        </svg>
      </button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-20 mt-2 w-72 max-w-[calc(100vw-2rem)] rounded-lg bg-white p-2 shadow-lg ring-1 ring-slate-200"
        >
          <div className="px-2 py-1.5">
            <p className="font-medium text-slate-900">{user.display_name}</p>
            <p className="truncate text-sm text-slate-500">{user.email}</p>
            <p className="mt-0.5 text-xs text-slate-500">Roles: {user.roles.join(", ")}</p>
          </div>
          {isDemo && demoUsers.length > 1 && (
            <div className="mt-1 border-t border-slate-100 pt-1">
              <p className="px-2 py-1 text-xs font-medium uppercase tracking-wide text-slate-500">Switch persona</p>
              {demoUsers
                .filter((u) => u.id !== user.id)
                .map((other) => (
                  <button
                    key={other.id}
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setOpen(false);
                      switchUser(other.email);
                    }}
                    className="flex w-full items-center justify-between gap-2 rounded-md px-2 py-1.5 text-left text-sm hover:bg-slate-100"
                  >
                    <span className="text-slate-800">{other.display_name}</span>
                    <span className="text-xs text-slate-500">{other.roles.join(", ")}</span>
                  </button>
                ))}
            </div>
          )}
          <div className="mt-1 border-t border-slate-100 pt-1">
            <button
              type="button"
              role="menuitem"
              onClick={() => {
                setOpen(false);
                signOut();
              }}
              className="w-full rounded-md px-2 py-1.5 text-left text-sm text-slate-700 hover:bg-slate-100"
            >
              {isDemo ? "Sign out (choose a persona)" : "Sign out"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
