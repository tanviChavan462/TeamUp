import { Link, useParams } from "react-router-dom";

export default function ComingSoonTeamPage() {
  const { id } = useParams();

  return (
    <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
      <p className="text-xs font-semibold uppercase tracking-wide text-accent">Coming soon</p>
      <h1 className="mt-2 text-2xl font-bold text-ink-primary">
        Teammate matching is arriving next
      </h1>
      <p className="mt-2 text-base text-ink-secondary">
        Soon you’ll be able to browse recommended teammates for hackathon #{id}, compare skill
        coverage, and send team invites right from here.
      </p>

      <div className="mt-6 flex flex-wrap gap-3">
        <Link
          to={`/hackathons/${id}`}
          className="rounded-xl bg-accent px-5 py-2.5 text-sm font-semibold text-white hover:bg-accent-hover"
        >
          Back to hackathon
        </Link>
        <Link
          to="/hackathons"
          className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-ink-primary hover:bg-surface-muted"
        >
          Browse all hackathons
        </Link>
      </div>
    </section>
  );
}
