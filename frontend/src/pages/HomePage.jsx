import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { apiFetch } from "../api";
import { useAuth } from "../auth";
import DiscoverBanner from "../components/DiscoverBanner";
import { DetailSkeleton, ErrorRetryCard } from "../components/StatusBlocks";
import { getDeadlineStatus } from "../dateUtils";
import { computeProfileCompleteness } from "../profileUtils";

export default function HomePage() {
  const { user } = useAuth();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [completeness, setCompleteness] = useState(null);
  const [upcomingCount, setUpcomingCount] = useState(0);
  const [discoverCompleted, setDiscoverCompleted] = useState(true);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [profileData, hackathonsData, discoverData] = await Promise.all([
        apiFetch("/profile/me", { auth: true }),
        apiFetch("/hackathons"),
        apiFetch("/discover/me", { auth: true }),
      ]);
      setCompleteness(computeProfileCompleteness(profileData));
      const upcoming = (Array.isArray(hackathonsData) ? hackathonsData : []).filter(
        (h) => !getDeadlineStatus(h.deadline).isClosed
      );
      setUpcomingCount(upcoming.length);
      setDiscoverCompleted(Boolean(discoverData?.completed));
    } catch (err) {
      setError(err.message || "Could not load your dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSummary();
  }, [loadSummary]);

  if (loading) {
    return <DetailSkeleton />;
  }

  if (error) {
    return <ErrorRetryCard message={error} onRetry={loadSummary} />;
  }

  return (
    <div className="space-y-6">
      {!discoverCompleted && <DiscoverBanner />}

      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold text-ink-primary sm:text-3xl">
          Welcome, {user?.name}
        </h1>
        <p className="mt-1 text-base font-medium text-ink-secondary">{user?.college}</p>

        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-surface-bg p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Profile completeness
            </p>
            <p className="mt-2 text-2xl font-extrabold text-ink-primary">
              {completeness ? `${completeness.filled} / ${completeness.total}` : "—"}
            </p>
            {completeness && (
              <div
                role="progressbar"
                aria-valuenow={completeness.filled}
                aria-valuemin={0}
                aria-valuemax={completeness.total}
                aria-label="Profile completeness"
                className="mt-3 h-2 w-full overflow-hidden rounded-pill bg-slate-200"
              >
                <div
                  className="h-full rounded-pill bg-accent"
                  style={{ width: `${completeness.percent}%` }}
                />
              </div>
            )}
            <p className="mt-2.5 text-sm text-ink-secondary">
              {completeness && completeness.missing.length > 0
                ? `Missing: ${completeness.missing.join(", ")}.`
                : "All profile fields filled out."}
            </p>
            <Link
              to="/profile"
              className="mt-4 inline-flex text-sm font-semibold text-accent hover:underline"
            >
              Update profile →
            </Link>
          </div>

          <div className="rounded-xl border border-slate-200 bg-surface-bg p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Upcoming hackathons
            </p>
            <p className="mt-2 text-2xl font-extrabold text-ink-primary">
              {upcomingCount}
            </p>
            <p className="mt-2.5 text-sm text-ink-secondary">
              {upcomingCount === 0
                ? "No open hackathons right now."
                : `${upcomingCount} ${upcomingCount === 1 ? "hackathon" : "hackathons"} open for team building.`}
            </p>
            <Link
              to="/hackathons"
              className="mt-4 inline-flex text-sm font-semibold text-accent hover:underline"
            >
              Browse hackathons →
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
