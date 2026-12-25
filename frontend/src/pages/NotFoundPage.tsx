import { LinkButton } from "../components/Button";

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-md py-16 text-center">
      <p className="text-sm font-semibold text-indigo-600">404</p>
      <h1 className="mt-2 text-2xl font-semibold text-slate-900">Page not found</h1>
      <p className="mt-2 text-slate-600">The page you were looking for doesn't exist or has moved.</p>
      <LinkButton to="/contracts" className="mt-6">
        Back to contracts
      </LinkButton>
    </div>
  );
}
