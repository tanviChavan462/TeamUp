import { Link } from "react-router-dom";

export default function DiscoverBanner({ compact = false }) {
  return (
    <section
      aria-label="Complete Ikigai Discover"
      className={`rounded-card border border-accent-border bg-accent-soft ${
        compact ? "p-4 sm:p-5" : "p-5 sm:p-6"
      }`}
    >
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-accent">
            Ikigai Discover
          </p>
          <h2 className="mt-1 text-base font-bold text-ink-primary">
            Unlock your Love circle for better team matches
          </h2>
          <p className="mt-1 text-sm text-ink-secondary">
            Answer 4 quick questions about what you enjoy building so TeamUp can match your sweet spot.
          </p>
        </div>
        <Link
          to="/discover"
          className="inline-flex shrink-0 items-center justify-center rounded-xl bg-accent px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-accent-hover"
        >
          Complete Discover →
        </Link>
      </div>
    </section>
  );
}
