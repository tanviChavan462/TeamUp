import { useNavigate } from "react-router-dom";

import { useAuth } from "../auth";

export default function HomePage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-4 py-10">
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <p className="text-xs font-semibold uppercase tracking-wide text-accent">TeamUp</p>
        <h1 className="mt-2 text-2xl font-bold text-ink-primary sm:text-3xl">
          Welcome, {user?.name}
        </h1>
        <p className="mt-1 text-base font-medium text-ink-secondary">{user?.college}</p>

        <div className="mt-6 rounded-xl border border-accent-border bg-accent-soft p-4 text-sm text-accent-text">
          You’re signed in! Hackathons and teammate matching are coming next.
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="mt-6 inline-flex items-center justify-center rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-ink-primary transition hover:bg-surface-muted"
        >
          Log out
        </button>
      </section>
    </main>
  );
}
