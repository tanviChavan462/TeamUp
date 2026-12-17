import { useCallback, useEffect, useId, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { apiFetch } from "../api";
import { CardGridSkeleton, ErrorRetryCard } from "../components/StatusBlocks";
import { formatIndianDateTime, getDeadlineStatus, sortHackathonsByDeadline } from "../dateUtils";

const MODE_OPTIONS = [
  { value: "all", label: "All modes" },
  { value: "online", label: "Online" },
  { value: "in-person", label: "In-person" },
  { value: "hybrid", label: "Hybrid" },
];

function formatTeamSize(min, max) {
  if (min === max) return `${min} member${min === 1 ? "" : "s"}`;
  return `${min}–${max} members`;
}

export default function HackathonsPage() {
  const searchId = useId();
  const modeId = useId();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [hackathons, setHackathons] = useState([]);

  const [search, setSearch] = useState("");
  const [modeFilter, setModeFilter] = useState("all");
  const [openToAllOnly, setOpenToAllOnly] = useState(false);

  const loadHackathons = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await apiFetch("/hackathons");
      setHackathons(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || "Could not load hackathons.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHackathons();
  }, [loadHackathons]);

  const filteredHackathons = useMemo(() => {
    const query = search.trim().toLowerCase();
    const filtered = hackathons.filter((item) => {
      if (query && !item.name.toLowerCase().includes(query)) {
        return false;
      }
      if (modeFilter !== "all" && item.mode?.toLowerCase() !== modeFilter) {
        return false;
      }
      if (openToAllOnly && !item.open_to_all_colleges) {
        return false;
      }
      return true;
    });
    return sortHackathonsByDeadline(filtered);
  }, [hackathons, search, modeFilter, openToAllOnly]);

  const hasFilters = Boolean(search.trim()) || modeFilter !== "all" || openToAllOnly;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-ink-primary sm:text-3xl">Hackathons</h1>
        <p className="mt-1 text-sm text-ink-secondary">
          Explore upcoming hackathons, see the roles each team needs, and find your fit.
        </p>
      </div>

      {/* Filters */}
      <section
        aria-label="Filter hackathons"
        className="rounded-card border border-slate-200 bg-surface-card p-4 shadow-sm sm:p-5"
      >
        <div className="grid gap-4 sm:grid-cols-3 sm:items-end">
          <div>
            <label htmlFor={searchId} className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Search by name
            </label>
            <input
              id={searchId}
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="e.g. FinTech, Smart Campus"
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-ink-primary placeholder:text-slate-400 focus:border-accent"
            />
          </div>

          <div>
            <label htmlFor={modeId} className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Mode
            </label>
            <select
              id={modeId}
              value={modeFilter}
              onChange={(e) => setModeFilter(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-ink-primary focus:border-accent"
            >
              {MODE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <label className="flex cursor-pointer items-center gap-2.5 rounded-xl border border-slate-200 bg-surface-bg px-3.5 py-2.5 text-sm font-semibold text-ink-primary hover:border-slate-300">
            <input
              type="checkbox"
              checked={openToAllOnly}
              onChange={(e) => setOpenToAllOnly(e.target.checked)}
              className="h-4 w-4 accent-indigo-600"
            />
            <span>Open to all colleges only</span>
          </label>
        </div>
      </section>

      {loading && <CardGridSkeleton count={3} />}

      {!loading && error && <ErrorRetryCard message={error} onRetry={loadHackathons} />}

      {!loading && !error && filteredHackathons.length === 0 && (
        <div className="rounded-card border border-slate-200 bg-surface-card p-8 text-center shadow-sm">
          <p className="text-base font-semibold text-ink-primary">
            {hasFilters ? "No hackathons match your filters" : "No hackathons listed yet"}
          </p>
          <p className="mt-1 text-sm text-ink-secondary">
            {hasFilters
              ? "Try clearing your search or switching the mode filter."
              : "Check back soon for new hackathons."}
          </p>
          {hasFilters && (
            <button
              type="button"
              onClick={() => {
                setSearch("");
                setModeFilter("all");
                setOpenToAllOnly(false);
              }}
              className="mt-4 rounded-xl bg-accent-soft px-4 py-2 text-sm font-semibold text-accent-text hover:bg-indigo-100"
            >
              Clear filters
            </button>
          )}
        </div>
      )}

      {!loading && !error && filteredHackathons.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {filteredHackathons.map((hackathon) => {
            const deadlineInfo = getDeadlineStatus(hackathon.deadline);
            const isClosed = deadlineInfo.isClosed;

            return (
              <Link
                key={hackathon.id}
                to={`/hackathons/${hackathon.id}`}
                className={`group flex flex-col justify-between rounded-card border p-5 shadow-sm transition ${
                  isClosed
                    ? "border-slate-200 bg-slate-100/80 opacity-65 hover:opacity-85"
                    : "border-slate-200 bg-surface-card hover:border-accent-border hover:shadow-md"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-pill bg-surface-muted px-2.5 py-0.5 text-xs font-semibold capitalize text-ink-secondary">
                      {hackathon.mode}
                    </span>
                    <span
                      className={`rounded-pill px-2.5 py-0.5 text-xs font-semibold ${
                        isClosed
                          ? "bg-slate-200 text-slate-700"
                          : "bg-accent-soft text-accent-text"
                      }`}
                    >
                      {deadlineInfo.label}
                    </span>
                  </div>

                  <h2 className="mt-3 text-lg font-bold text-ink-primary group-hover:text-accent">
                    {hackathon.name}
                  </h2>

                  <dl className="mt-3 space-y-1.5 text-sm text-ink-secondary">
                    <div>
                      <dt className="inline font-semibold text-ink-primary">Deadline: </dt>
                      <dd className="inline">{formatIndianDateTime(hackathon.deadline)}</dd>
                    </div>
                    <div>
                      <dt className="inline font-semibold text-ink-primary">Location: </dt>
                      <dd className="inline">{hackathon.location || "Online"}</dd>
                    </div>
                    <div>
                      <dt className="inline font-semibold text-ink-primary">Team size: </dt>
                      <dd className="inline">
                        {formatTeamSize(hackathon.team_size_min, hackathon.team_size_max)}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3.5 text-xs font-semibold">
                  <span
                    className={`rounded-pill px-2.5 py-1 ${
                      hackathon.open_to_all_colleges
                        ? "bg-emerald-50 text-emerald-800"
                        : "bg-amber-50 text-amber-800"
                    }`}
                  >
                    {hackathon.open_to_all_colleges
                      ? "Open to all colleges"
                      : `Only ${hackathon.eligible_college}`}
                  </span>
                  <span className="text-ink-secondary">
                    {hackathon.roles_count} {hackathon.roles_count === 1 ? "role" : "roles"} needed
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
