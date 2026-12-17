import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ApiError, apiFetch } from "../api";
import { useAuth } from "../auth";
import { DetailSkeleton, ErrorRetryCard } from "../components/StatusBlocks";
import { formatIndianDateTime, getDeadlineStatus } from "../dateUtils";
import { checkHackathonEligibility } from "../profileUtils";

function formatTeamSize(min, max) {
  if (min === max) return `${min} member${min === 1 ? "" : "s"}`;
  return `${min}–${max} members`;
}

export default function HackathonDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();

  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState("");
  const [hackathon, setHackathon] = useState(null);

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setNotFound(false);
    setError("");
    try {
      const data = await apiFetch(`/hackathons/${encodeURIComponent(id)}`);
      setHackathon(data);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setNotFound(true);
      } else {
        setError(err.message || "Could not load hackathon details.");
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  if (loading) {
    return <DetailSkeleton />;
  }

  if (notFound) {
    return (
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 text-center shadow-sm sm:p-10">
        <p className="text-xs font-semibold uppercase tracking-wide text-accent">404</p>
        <h1 className="mt-2 text-2xl font-bold text-ink-primary">Hackathon not found</h1>
        <p className="mt-2 text-sm text-ink-secondary">
          We couldn’t find a hackathon with ID #{id}. It may have been removed or never existed.
        </p>
        <Link
          to="/hackathons"
          className="mt-6 inline-flex items-center justify-center rounded-xl bg-accent px-5 py-2.5 text-sm font-semibold text-white hover:bg-accent-hover"
        >
          Back to hackathons
        </Link>
      </section>
    );
  }

  if (error) {
    return <ErrorRetryCard message={error} onRetry={loadDetail} />;
  }

  if (!hackathon) return null;

  const deadlineInfo = getDeadlineStatus(hackathon.deadline);
  const eligibility = checkHackathonEligibility(hackathon, user?.college);
  const roles = Array.isArray(hackathon.roles) ? hackathon.roles : [];

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/hackathons"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-secondary hover:text-accent"
        >
          <span aria-hidden="true">←</span>
          <span>Back to hackathons</span>
        </Link>
      </div>

      {/* Overview card */}
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-pill bg-surface-muted px-3 py-1 text-xs font-semibold capitalize text-ink-secondary">
            {hackathon.mode}
          </span>
          <span
            className={`rounded-pill px-3 py-1 text-xs font-semibold ${
              deadlineInfo.isClosed
                ? "bg-slate-200 text-slate-700"
                : "bg-accent-soft text-accent-text"
            }`}
          >
            {deadlineInfo.label}
          </span>
          <span
            className={`rounded-pill px-3 py-1 text-xs font-semibold ${
              hackathon.open_to_all_colleges
                ? "bg-emerald-50 text-emerald-800"
                : "bg-amber-50 text-amber-800"
            }`}
          >
            {hackathon.open_to_all_colleges
              ? "Open to all colleges"
              : `Only ${hackathon.eligible_college}`}
          </span>
        </div>

        <h1 className="mt-4 text-2xl font-extrabold text-ink-primary sm:text-3xl">
          {hackathon.name}
        </h1>
        <p className="mt-3 text-base leading-relaxed text-ink-secondary">{hackathon.description}</p>

        <dl className="mt-6 grid gap-4 rounded-xl border border-slate-200 bg-surface-bg p-4 sm:grid-cols-3">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Deadline</dt>
            <dd className="mt-1 text-sm font-semibold text-ink-primary">
              {formatIndianDateTime(hackathon.deadline)}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Location</dt>
            <dd className="mt-1 text-sm font-semibold text-ink-primary">
              {hackathon.location || "Online"}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Team size</dt>
            <dd className="mt-1 text-sm font-semibold text-ink-primary">
              {formatTeamSize(hackathon.team_size_min, hackathon.team_size_max)}
            </dd>
          </div>
        </dl>

        {/* Eligibility check */}
        <div
          role="status"
          className={`mt-5 rounded-xl border px-4 py-3 text-sm font-medium ${
            eligibility.eligible
              ? "border-emerald-200 bg-emerald-50 text-emerald-900"
              : "border-amber-200 bg-amber-50 text-amber-900"
          }`}
        >
          {eligibility.message}
        </div>

        <div className="mt-6">
          <Link
            to={`/hackathons/${hackathon.id}/team`}
            className="inline-flex w-full items-center justify-center rounded-xl bg-accent px-6 py-3.5 text-base font-semibold text-white shadow-sm transition hover:bg-accent-hover sm:w-auto"
          >
            Find teammates
          </Link>
        </div>
      </section>

      {/* Roles table */}
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <h2 className="text-lg font-bold text-ink-primary">Roles needed</h2>
        <p className="mt-1 text-sm text-ink-secondary">
          Recommended team composition and key skills for this hackathon.
        </p>

        {roles.length === 0 ? (
          <p className="mt-4 text-sm text-ink-muted">No specific roles listed for this hackathon yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                  <th className="py-3 pr-4">Role</th>
                  <th className="py-3 pr-4">Skills needed</th>
                  <th className="py-3 text-right">Needed</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {roles.map((role) => (
                  <tr key={role.id} className="align-top">
                    <td className="py-3.5 pr-4 font-semibold text-ink-primary">{role.role_name}</td>
                    <td className="py-3.5 pr-4">
                      <ul className="flex flex-wrap gap-1.5" aria-label={`Skills for ${role.role_name}`}>
                        {(role.skills_needed || []).map((skill) => (
                          <li
                            key={skill}
                            className="rounded-pill border border-accent-border bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent-text"
                          >
                            {skill}
                          </li>
                        ))}
                      </ul>
                    </td>
                    <td className="whitespace-nowrap py-3.5 text-right font-semibold text-ink-primary">
                      {role.count_needed}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
