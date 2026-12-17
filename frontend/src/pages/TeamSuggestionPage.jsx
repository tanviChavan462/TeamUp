import { useCallback, useEffect, useId, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { ApiError, apiFetch } from "../api";
import { CardGridSkeleton, DetailSkeleton, ErrorRetryCard } from "../components/StatusBlocks";
import { normalizeSkillLabel } from "../profileUtils";

function MatchScoreBar({ score }) {
  const percent = Math.round((Number(score) || 0) * 100);
  return (
    <div className="min-w-[110px]">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs font-medium text-ink-muted">Match</span>
        <span className="text-sm font-extrabold text-accent">{percent}%</span>
      </div>
      <div
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Match score ${percent}%`}
        className="mt-1 h-2 w-full overflow-hidden rounded-pill bg-surface-muted"
      >
        <div
          className="h-full rounded-pill bg-accent transition-all duration-300"
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}

function SkillChips({ skills, matchedSkills, matchedTools, tools }) {
  const matchedSkillSet = useMemo(() => new Set(matchedSkills || []), [matchedSkills]);
  const matchedToolSet = useMemo(() => new Set(matchedTools || []), [matchedTools]);

  if ((!skills || skills.length === 0) && (!tools || tools.length === 0)) {
    return <p className="text-xs text-ink-muted">No skills listed yet.</p>;
  }

  return (
    <div className="space-y-2">
      {skills && skills.length > 0 && (
        <ul className="flex flex-wrap gap-1.5" aria-label="Candidate skills">
          {skills.map((skill) => {
            const isMatch = matchedSkillSet.has(normalizeSkillLabel(skill));
            return (
              <li
                key={`skill-${skill}`}
                className={`rounded-pill border px-2.5 py-0.5 text-xs font-semibold ${
                  isMatch
                    ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                    : "border-slate-200 bg-surface-muted text-ink-secondary"
                }`}
              >
                {isMatch ? `✓ ${skill}` : skill}
              </li>
            );
          })}
        </ul>
      )}
      {tools && tools.length > 0 && matchedToolSet.size > 0 && (
        <ul className="flex flex-wrap gap-1.5" aria-label="Matched tools">
          {tools
            .filter((tool) => matchedToolSet.has(normalizeSkillLabel(tool)))
            .map((tool) => (
              <li
                key={`tool-${tool}`}
                className="rounded-pill border border-accent-border bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent-text"
              >
                Tool: {tool}
              </li>
            ))}
        </ul>
      )}
    </div>
  );
}

function MatchCard({ item, rank }) {
  const { user, role_name: roleName, score, components, reason, is_requester: isRequester } = item;

  return (
    <article className="flex flex-col justify-between rounded-card border border-slate-200 bg-surface-card p-5 shadow-sm">
      <div>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              {rank !== undefined && (
                <span className="rounded-pill bg-surface-muted px-2 py-0.5 text-xs font-bold text-ink-secondary">
                  #{rank}
                </span>
              )}
              <h3 className="text-base font-bold text-ink-primary">{user.name}</h3>
              {isRequester && (
                <span className="rounded-pill bg-accent-soft px-2.5 py-0.5 text-xs font-semibold text-accent-text">
                  You
                </span>
              )}
            </div>
            <p className="mt-0.5 text-sm text-ink-secondary">{user.college}</p>
          </div>

          <MatchScoreBar score={score} />
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="rounded-pill border border-accent-border bg-accent-soft px-3 py-1 text-xs font-semibold text-accent-text">
            {roleName}
          </span>
          {user.working_style && (
            <span className="rounded-pill bg-surface-muted px-2.5 py-1 text-xs font-medium text-ink-secondary">
              {user.working_style}
            </span>
          )}
        </div>

        <div className="mt-3.5">
          <SkillChips
            skills={user.skills}
            tools={user.tools}
            matchedSkills={components?.matched_skills}
            matchedTools={components?.matched_tools}
          />
        </div>
      </div>

      <div className="mt-4 border-t border-slate-100 pt-3">
        <p className="text-sm leading-relaxed text-ink-secondary">{reason}</p>
      </div>
    </article>
  );
}

export default function TeamSuggestionPage() {
  const { id } = useParams();
  const roleSelectId = useId();

  const [activeTab, setActiveTab] = useState("team");
  const [loadingInitial, setLoadingInitial] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [initialError, setInitialError] = useState("");
  const [hackathon, setHackathon] = useState(null);
  const [eligibility, setEligibility] = useState(null);
  const [teamData, setTeamData] = useState(null);

  const [selectedRole, setSelectedRole] = useState("");
  const [candidatesLoading, setCandidatesLoading] = useState(false);
  const [candidatesError, setCandidatesError] = useState("");
  const [candidatesData, setCandidatesData] = useState(null);

  const loadTeamAndEligibility = useCallback(async () => {
    setLoadingInitial(true);
    setNotFound(false);
    setInitialError("");
    try {
      const [hackDetail, eligResult] = await Promise.all([
        apiFetch(`/hackathons/${encodeURIComponent(id)}`),
        apiFetch(`/hackathons/${encodeURIComponent(id)}/eligibility`, { auth: true }),
      ]);
      setHackathon(hackDetail);
      setEligibility(eligResult);

      if (eligResult.eligible) {
        const suggested = await apiFetch(`/hackathons/${encodeURIComponent(id)}/suggest-team`, {
          auth: true,
        });
        setTeamData(suggested);
      } else {
        setTeamData(null);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setNotFound(true);
      } else {
        setInitialError(err.message || "Could not load team recommendations.");
      }
    } finally {
      setLoadingInitial(false);
    }
  }, [id]);

  const loadCandidates = useCallback(
    async (roleFilter) => {
      setCandidatesLoading(true);
      setCandidatesError("");
      try {
        const query = roleFilter
          ? `?role=${encodeURIComponent(roleFilter)}&limit=20`
          : "?limit=20";
        const data = await apiFetch(`/hackathons/${encodeURIComponent(id)}/candidates${query}`, {
          auth: true,
        });
        setCandidatesData(data);
      } catch (err) {
        setCandidatesError(err.message || "Could not load ranked candidates.");
      } finally {
        setCandidatesLoading(false);
      }
    },
    [id]
  );

  useEffect(() => {
    loadTeamAndEligibility();
  }, [loadTeamAndEligibility]);

  useEffect(() => {
    if (activeTab === "candidates" && eligibility?.eligible) {
      loadCandidates(selectedRole);
    }
  }, [activeTab, selectedRole, eligibility, loadCandidates]);

  if (loadingInitial) {
    return <DetailSkeleton />;
  }

  if (notFound) {
    return (
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 text-center shadow-sm sm:p-10">
        <p className="text-xs font-semibold uppercase tracking-wide text-accent">404</p>
        <h1 className="mt-2 text-2xl font-bold text-ink-primary">Hackathon not found</h1>
        <p className="mt-2 text-sm text-ink-secondary">
          We couldn’t find a hackathon with ID #{id}.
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

  if (initialError) {
    return <ErrorRetryCard message={initialError} onRetry={loadTeamAndEligibility} />;
  }

  if (!hackathon || !eligibility) return null;

  const roles = Array.isArray(hackathon.roles) ? hackathon.roles : [];

  return (
    <div className="space-y-6">
      <div>
        <Link
          to={`/hackathons/${hackathon.id}`}
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-secondary hover:text-accent"
        >
          <span aria-hidden="true">←</span>
          <span>Back to {hackathon.name}</span>
        </Link>
      </div>

      {/* Header */}
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm">
        <p className="text-xs font-semibold uppercase tracking-wide text-accent">
          Role-coverage matching
        </p>
        <h1 className="mt-1 text-2xl font-extrabold text-ink-primary sm:text-3xl">
          {hackathon.name}
        </h1>

        {!eligibility.eligible ? (
          <div
            role="alert"
            className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900"
          >
            <p className="font-bold">You’re not eligible for this hackathon</p>
            <p className="mt-1">{eligibility.reason}</p>
            <Link
              to="/hackathons"
              className="mt-4 inline-flex rounded-xl bg-amber-800 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-900"
            >
              Explore other hackathons
            </Link>
          </div>
        ) : (
          teamData && (
            <div className="mt-5 rounded-xl border border-slate-200 bg-surface-bg p-4 sm:p-5">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <p className="text-sm font-bold text-ink-primary">
                  {teamData.roles_covered_total} of {teamData.roles_needed_total} roles covered,{" "}
                  {teamData.coverage_percent}%
                </p>
                <span className="text-xs font-semibold text-ink-secondary">
                  Team size: {teamData.team_size} / {teamData.team_size_max} max
                </span>
              </div>

              <div
                role="progressbar"
                aria-valuenow={teamData.coverage_percent}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Role coverage"
                className="mt-2.5 h-2.5 w-full overflow-hidden rounded-pill bg-slate-200"
              >
                <div
                  className="h-full rounded-pill bg-accent transition-all duration-300"
                  style={{ width: `${teamData.coverage_percent}%` }}
                />
              </div>

              {teamData.warning && (
                <p
                  role="alert"
                  className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900"
                >
                  {teamData.warning}
                </p>
              )}
            </div>
          )
        )}
      </section>

      {eligibility.eligible && (
        <>
          {/* Tabs */}
          <div
            role="tablist"
            aria-label="Team matching views"
            className="inline-flex rounded-xl border border-slate-200 bg-surface-card p-1 shadow-sm"
          >
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "team"}
              onClick={() => setActiveTab("team")}
              className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
                activeTab === "team"
                  ? "bg-accent text-white"
                  : "text-ink-secondary hover:text-ink-primary"
              }`}
            >
              Suggested team
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "candidates"}
              onClick={() => setActiveTab("candidates")}
              className={`rounded-lg px-4 py-2 text-sm font-semibold transition ${
                activeTab === "candidates"
                  ? "bg-accent text-white"
                  : "text-ink-secondary hover:text-ink-primary"
              }`}
            >
              Ranked candidates
            </button>
          </div>

          {activeTab === "team" && teamData && (
            <div className="space-y-6" role="tabpanel" aria-label="Suggested team">
              {teamData.members.length === 0 ? (
                <div className="rounded-card border border-slate-200 bg-surface-card p-8 text-center shadow-sm">
                  <p className="text-base font-semibold text-ink-primary">
                    No team members suggested yet
                  </p>
                  <p className="mt-1 text-sm text-ink-secondary">
                    This hackathon has no open roles configured yet.
                  </p>
                </div>
              ) : (
                <section className="space-y-3">
                  <h2 className="text-lg font-bold text-ink-primary">Suggested team</h2>
                  <div className="grid gap-4 sm:grid-cols-2">
                    {teamData.members.map((member) => (
                      <MatchCard
                        key={`${member.user.id}-${member.role_id}`}
                        item={member}
                      />
                    ))}
                  </div>
                </section>
              )}

              {teamData.uncovered_roles.length > 0 && (
                <section className="space-y-3">
                  <h2 className="text-lg font-bold text-ink-primary">Uncovered roles</h2>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {teamData.uncovered_roles.map((gap) => (
                      <div
                        key={gap.role_id}
                        role="status"
                        className="rounded-card border border-amber-200 bg-amber-50 p-5 text-amber-950 shadow-sm"
                      >
                        <div className="flex flex-wrap items-baseline justify-between gap-2">
                          <h3 className="text-base font-bold">{gap.role_name}</h3>
                          <span className="text-xs font-semibold text-amber-800">
                            {gap.filled} of {gap.needed} filled
                          </span>
                        </div>
                        <p className="mt-1.5 text-sm font-medium text-amber-900">{gap.reason}</p>
                        {gap.skills_needed?.length > 0 && (
                          <ul className="mt-3 flex flex-wrap gap-1.5" aria-label={`Needed skills for ${gap.role_name}`}>
                            {gap.skills_needed.map((skill) => (
                              <li
                                key={skill}
                                className="rounded-pill border border-amber-300 bg-white px-2.5 py-0.5 text-xs font-medium text-amber-900"
                              >
                                {skill}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </div>
          )}

          {activeTab === "candidates" && (
            <div className="space-y-5" role="tabpanel" aria-label="Ranked candidates">
              <div className="rounded-card border border-slate-200 bg-surface-card p-4 shadow-sm sm:flex sm:items-end sm:justify-between sm:gap-4 sm:p-5">
                <div className="w-full sm:max-w-xs">
                  <label
                    htmlFor={roleSelectId}
                    className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-ink-muted"
                  >
                    Filter by role
                  </label>
                  <select
                    id={roleSelectId}
                    value={selectedRole}
                    onChange={(e) => setSelectedRole(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-ink-primary focus:border-accent"
                  >
                    <option value="">All roles (best fit)</option>
                    {roles.map((r) => (
                      <option key={r.id} value={r.role_name}>
                        {r.role_name}
                      </option>
                    ))}
                  </select>
                </div>
                {candidatesData && (
                  <p className="mt-3 text-sm font-medium text-ink-secondary sm:mt-0">
                    Showing {candidatesData.candidates.length} eligible{" "}
                    {candidatesData.candidates.length === 1 ? "candidate" : "candidates"}
                  </p>
                )}
              </div>

              {candidatesLoading && <CardGridSkeleton count={3} />}

              {!candidatesLoading && candidatesError && (
                <ErrorRetryCard
                  message={candidatesError}
                  onRetry={() => loadCandidates(selectedRole)}
                />
              )}

              {!candidatesLoading && !candidatesError && candidatesData && (
                <>
                  {candidatesData.candidates.length === 0 ? (
                    <div className="rounded-card border border-slate-200 bg-surface-card p-8 text-center shadow-sm">
                      <p className="text-base font-semibold text-ink-primary">
                        No eligible candidates found
                      </p>
                      <p className="mt-1 text-sm text-ink-secondary">
                        Check excluded reasons below or broaden your hackathon selection.
                      </p>
                    </div>
                  ) : (
                    <div className="grid gap-4 sm:grid-cols-2">
                      {candidatesData.candidates.map((cand, idx) => (
                        <MatchCard
                          key={`${cand.user.id}-${cand.role_id}`}
                          item={cand}
                          rank={idx + 1}
                        />
                      ))}
                    </div>
                  )}

                  {candidatesData.excluded?.length > 0 && (
                    <details className="rounded-card border border-slate-200 bg-surface-card p-5 shadow-sm">
                      <summary className="cursor-pointer text-sm font-semibold text-ink-secondary hover:text-ink-primary">
                        Excluded users ({candidatesData.excluded.length}) — why they weren’t ranked
                      </summary>
                      <ul className="mt-3 divide-y divide-slate-100 text-sm">
                        {candidatesData.excluded.map((ex) => (
                          <li key={ex.id} className="flex flex-wrap justify-between gap-2 py-2">
                            <span className="font-semibold text-ink-primary">
                              {ex.name} ({ex.college})
                            </span>
                            <span className="text-ink-secondary">{ex.reason}</span>
                          </li>
                        ))}
                      </ul>
                    </details>
                  )}
                </>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
