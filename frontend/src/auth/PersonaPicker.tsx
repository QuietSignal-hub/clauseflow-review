import type { UserOut } from "../api/types";
import { Badge } from "../components/Badge";
import { Logo } from "../components/Logo";
import { personaDescription } from "../lib/permissions";

interface Props {
  users: UserOut[];
  onChoose(email: string): void;
}

/** Demo-mode sign-in: pick one of the seeded personas. */
export function PersonaPicker({ users, onChoose }: Props) {
  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-2xl">
        <div className="flex items-center gap-3">
          <Logo className="h-10 w-10" />
          <div>
            <h1 className="text-xl font-semibold text-slate-900">ClauseFlow Review</h1>
            <p className="text-sm text-slate-500">Northfield Components (demo)</p>
          </div>
        </div>
        <h2 className="mt-8 text-lg font-semibold text-slate-900">Choose a persona to continue</h2>
        <p className="mt-1 text-slate-600">
          This is a demo with a fictional client. Each persona has a different role, so you can walk through the
          whole review process: upload, AI review, reviewer decisions, and escalation.
        </p>
        <ul className="mt-6 grid gap-3 sm:grid-cols-2">
          {users.map((user) => (
            <li key={user.id}>
              <button
                type="button"
                onClick={() => onChoose(user.email)}
                className="flex h-full w-full flex-col items-start rounded-lg bg-white p-4 text-left shadow-sm ring-1 ring-slate-200 transition hover:ring-2 hover:ring-indigo-500"
              >
                <span className="flex w-full items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{user.display_name}</span>
                  <span className="flex flex-wrap gap-1">
                    {user.roles.map((role) => (
                      <Badge key={role} className="bg-indigo-50 text-indigo-800 ring-indigo-600/20">
                        {role}
                      </Badge>
                    ))}
                  </span>
                </span>
                <span className="mt-1 text-sm text-slate-500">{user.email}</span>
                <span className="mt-2 text-sm text-slate-700">{personaDescription(user)}</span>
              </button>
            </li>
          ))}
        </ul>
        {users.length === 0 && (
          <p className="mt-6 rounded-md bg-amber-50 p-3 text-sm text-amber-800 ring-1 ring-amber-200">
            The server returned no demo users. Check that the database was seeded.
          </p>
        )}
      </div>
    </div>
  );
}
