import { Link } from "react-router-dom";

import ScoutMascot from "../components/ScoutMascot";

export default function LandingPage() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-4 py-10">
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-9">
        <ScoutMascot />

        <div className="mt-7 space-y-2.5">
          <h1 className="text-3xl font-extrabold tracking-tight text-ink-primary sm:text-4xl">
            TeamUp
          </h1>
          <p className="text-lg font-medium text-ink-secondary sm:text-xl">
            Find the right team, not the same team.
          </p>
        </div>

        <div className="mt-8 flex flex-col gap-3">
          <Link
            to="/onboarding"
            className="inline-flex w-full items-center justify-center rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white shadow-sm transition hover:bg-accent-hover"
          >
            Get started
          </Link>

          <Link
            to="/login"
            className="inline-flex w-full items-center justify-center rounded-xl border border-slate-300 bg-white px-5 py-3.5 text-base font-semibold text-ink-primary transition hover:bg-surface-muted"
          >
            I already have an account
          </Link>
        </div>

        <nav
          aria-label="Explore TeamUp"
          className="mt-6 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 border-t border-slate-100 pt-5 text-sm font-medium text-ink-secondary"
        >
          <Link to="/hackathons" className="underline-offset-4 hover:text-accent hover:underline">
            Browse hackathons
          </Link>
          <Link to="/how-it-works" className="underline-offset-4 hover:text-accent hover:underline">
            How matching works
          </Link>
        </nav>
      </section>
    </main>
  );
}
