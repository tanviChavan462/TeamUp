import { Link } from "react-router-dom";

export default function PlaceholderPage({ title, message }) {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-lg flex-col justify-center px-4 py-10">
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-ink-primary">{title}</h1>
        <p className="mt-2 text-base text-ink-secondary">{message}</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/onboarding"
            className="rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-white hover:bg-accent-hover"
          >
            Get started
          </Link>
          <Link
            to="/"
            className="rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-ink-primary hover:bg-surface-muted"
          >
            Back to home
          </Link>
        </div>
      </section>
    </main>
  );
}
