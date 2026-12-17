import { useCallback, useEffect, useId, useMemo, useState } from "react";

import { apiFetch } from "../api";
import { useUnsavedGuard } from "../components/AppLayout";
import ChipInput from "../components/ChipInput";
import ChoiceGroup from "../components/ChoiceGroup";
import { DetailSkeleton, ErrorRetryCard } from "../components/StatusBlocks";
import {
  ALLOWED_AVAILABILITIES,
  ALLOWED_ROLES,
  ALLOWED_WORKING_STYLES,
  MAX_BIO_LENGTH,
} from "../constants";
import { computeProfileCompleteness } from "../profileUtils";
import { parseBackendFieldErrors, validateProfileForm } from "../validation";

function toDraft(profile) {
  return {
    skills: Array.isArray(profile?.skills) ? profile.skills : [],
    tools: Array.isArray(profile?.tools) ? profile.tools : [],
    roleWanted: profile?.role_wanted || "",
    workingStyle: profile?.working_style || "",
    availability: profile?.availability || "",
    pastHackathons:
      profile?.past_hackathons !== undefined && profile?.past_hackathons !== null
        ? String(profile.past_hackathons)
        : "0",
    githubUrl: profile?.github_url || "",
    bio: profile?.bio || "",
  };
}

function draftsEqual(a, b) {
  if (!a || !b) return true;
  return (
    a.roleWanted === b.roleWanted &&
    a.workingStyle === b.workingStyle &&
    a.availability === b.availability &&
    String(a.pastHackathons).trim() === String(b.pastHackathons).trim() &&
    a.githubUrl.trim() === b.githubUrl.trim() &&
    a.bio.trim() === b.bio.trim() &&
    JSON.stringify(a.skills) === JSON.stringify(b.skills) &&
    JSON.stringify(a.tools) === JSON.stringify(b.tools)
  );
}

export default function ProfilePage() {
  const unsavedGuard = useUnsavedGuard();
  const pastHackathonsId = useId();
  const githubId = useId();
  const bioId = useId();

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [identity, setIdentity] = useState({ name: "", college: "" });
  const [savedDraft, setSavedDraft] = useState(null);
  const [draft, setDraft] = useState(toDraft(null));

  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState("");
  const [generalError, setGeneralError] = useState("");
  const [serverFieldErrors, setServerFieldErrors] = useState({});
  const [showValidation, setShowValidation] = useState(false);

  const loadProfile = useCallback(async () => {
    setLoading(true);
    setLoadError("");
    try {
      const data = await apiFetch("/profile/me", { auth: true });
      setIdentity({ name: data.name, college: data.college });
      const initial = toDraft(data);
      setSavedDraft(initial);
      setDraft(initial);
      setServerFieldErrors({});
      setShowValidation(false);
    } catch (err) {
      setLoadError(err.message || "Unable to load your profile.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfile();
  }, [loadProfile]);

  const isDirty = useMemo(
    () => Boolean(savedDraft) && !draftsEqual(draft, savedDraft),
    [draft, savedDraft]
  );

  // Sync unsaved state to AppLayout navigation guard and browser tab close warning.
  useEffect(() => {
    unsavedGuard?.setHasUnsavedChanges(isDirty);
    return () => unsavedGuard?.setHasUnsavedChanges(false);
  }, [isDirty, unsavedGuard]);

  useEffect(() => {
    if (!isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [isDirty]);

  const clientErrors = useMemo(() => validateProfileForm(draft), [draft]);

  const completeness = useMemo(
    () =>
      computeProfileCompleteness({
        name: identity.name,
        college: identity.college,
        skills: draft.skills,
        tools: draft.tools,
        role_wanted: draft.roleWanted,
        working_style: draft.workingStyle,
        availability: draft.availability,
        github_url: draft.githubUrl,
        bio: draft.bio,
      }),
    [identity, draft]
  );

  function updateField(field, value, backendKey) {
    setDraft((prev) => ({ ...prev, [field]: value }));
    setSaveSuccess("");
    setGeneralError("");
    if (backendKey && serverFieldErrors[backendKey]) {
      setServerFieldErrors((prev) => {
        const next = { ...prev };
        delete next[backendKey];
        return next;
      });
    }
  }

  function getFieldError(fieldKey) {
    if (serverFieldErrors[fieldKey]) return serverFieldErrors[fieldKey];
    if (showValidation || fieldKey === "github_url" || fieldKey === "bio" || fieldKey === "past_hackathons") {
      return clientErrors[fieldKey] || null;
    }
    return null;
  }

  async function handleSave(event) {
    event.preventDefault();
    setShowValidation(true);
    setSaveSuccess("");
    setGeneralError("");

    if (Object.keys(clientErrors).length > 0 || saving) {
      return;
    }

    setSaving(true);
    setServerFieldErrors({});
    try {
      const updated = await apiFetch("/profile/me", {
        method: "PUT",
        auth: true,
        body: {
          skills: draft.skills,
          tools: draft.tools,
          role_wanted: draft.roleWanted,
          working_style: draft.workingStyle,
          availability: draft.availability,
          past_hackathons: Number(draft.pastHackathons),
          github_url: draft.githubUrl.trim() || null,
          bio: draft.bio.trim() || null,
        },
      });
      setIdentity({ name: updated.name, college: updated.college });
      const refreshed = toDraft(updated);
      setSavedDraft(refreshed);
      setDraft(refreshed);
      setShowValidation(false);
      setSaveSuccess("Profile saved! Your updates are ready for teammate matching.");
      unsavedGuard?.setHasUnsavedChanges(false);
    } catch (err) {
      if (err.status === 422) {
        const parsed = parseBackendFieldErrors(err.message);
        setServerFieldErrors(parsed.fieldErrors);
        setGeneralError(parsed.general);
      } else {
        setGeneralError(err.message || "Could not save your profile.");
      }
    } finally {
      setSaving(false);
    }
  }

  function handleDiscard() {
    if (!savedDraft) return;
    setDraft(savedDraft);
    setServerFieldErrors({});
    setGeneralError("");
    setSaveSuccess("");
    setShowValidation(false);
  }

  if (loading) {
    return <DetailSkeleton />;
  }

  if (loadError) {
    return <ErrorRetryCard message={loadError} onRetry={loadProfile} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-ink-primary sm:text-3xl">Your profile</h1>
          <p className="mt-1 text-sm text-ink-secondary">
            Keep your skills and preferences up to date so teammates can find the right fit.
          </p>
        </div>
        {isDirty && (
          <span className="rounded-pill border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800">
            Unsaved changes
          </span>
        )}
      </div>

      {/* Profile completeness bar */}
      <section className="rounded-card border border-slate-200 bg-surface-card p-5 shadow-sm sm:p-6">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-bold text-ink-primary">Profile completeness</h2>
          <span className="text-sm font-semibold text-accent">
            {completeness.filled} of {completeness.total} fields filled ({completeness.percent}%)
          </span>
        </div>
        <div
          role="progressbar"
          aria-valuenow={completeness.filled}
          aria-valuemin={0}
          aria-valuemax={completeness.total}
          aria-label="Profile completeness"
          className="mt-3 h-2.5 w-full overflow-hidden rounded-pill bg-surface-muted"
        >
          <div
            className="h-full rounded-pill bg-accent transition-all duration-300"
            style={{ width: `${completeness.percent}%` }}
          />
        </div>
        <p className="mt-2.5 text-sm text-ink-secondary">
          {completeness.missing.length === 0
            ? "Everything is filled out — your profile is 100% ready."
            : `Missing: ${completeness.missing.join(", ")}.`}
        </p>
      </section>

      {/* Read-only identity card */}
      <section className="rounded-card border border-slate-200 bg-surface-card p-5 shadow-sm sm:p-6">
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-base font-bold text-ink-primary">Account details</h2>
          <span className="rounded-pill bg-surface-muted px-2.5 py-0.5 text-xs font-medium text-ink-muted">
            Read-only
          </span>
        </div>
        <dl className="grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Full name</dt>
            <dd className="mt-1 text-base font-semibold text-ink-primary">{identity.name}</dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-ink-muted">College</dt>
            <dd className="mt-1 text-base font-semibold text-ink-primary">{identity.college}</dd>
          </div>
        </dl>
      </section>

      {/* Editable profile form */}
      <form
        onSubmit={handleSave}
        noValidate
        className="space-y-6 rounded-card border border-slate-200 bg-surface-card p-5 shadow-sm sm:p-6"
      >
        {saveSuccess && (
          <div
            role="status"
            className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800"
          >
            {saveSuccess}
          </div>
        )}

        {generalError && (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
          >
            {generalError}
          </div>
        )}

        <ChipInput
          label="Skills"
          placeholder="e.g. react, python, figma"
          items={draft.skills}
          onChange={(items) => updateField("skills", items, "skills")}
          helperText="Press Enter or comma after each skill. Lowercased automatically."
          externalError={getFieldError("skills")}
        />

        <ChipInput
          label="Tools"
          placeholder="e.g. git, vs code, docker"
          items={draft.tools}
          onChange={(items) => updateField("tools", items, "tools")}
          helperText="Frameworks, design tools, or databases you work with."
          externalError={getFieldError("tools")}
        />

        <ChoiceGroup
          legend="Role wanted"
          options={ALLOWED_ROLES}
          selected={draft.roleWanted}
          onSelect={(val) => updateField("roleWanted", val, "role_wanted")}
          columns={2}
          error={getFieldError("role_wanted")}
        />

        <ChoiceGroup
          legend="Working style"
          options={ALLOWED_WORKING_STYLES}
          selected={draft.workingStyle}
          onSelect={(val) => updateField("workingStyle", val, "working_style")}
          columns={2}
          error={getFieldError("working_style")}
        />

        <ChoiceGroup
          legend="Availability"
          options={ALLOWED_AVAILABILITIES}
          selected={draft.availability}
          onSelect={(val) => updateField("availability", val, "availability")}
          columns={2}
          error={getFieldError("availability")}
        />

        <div className="grid gap-5 sm:grid-cols-2">
          <div>
            <label
              htmlFor={pastHackathonsId}
              className="mb-1.5 block text-sm font-semibold text-ink-primary"
            >
              Past hackathons attended
            </label>
            <input
              id={pastHackathonsId}
              type="number"
              min={0}
              max={100}
              value={draft.pastHackathons}
              onChange={(e) => updateField("pastHackathons", e.target.value, "past_hackathons")}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary focus:border-accent"
            />
            {getFieldError("past_hackathons") && (
              <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                {getFieldError("past_hackathons")}
              </p>
            )}
          </div>

          <div>
            <label htmlFor={githubId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
              GitHub URL <span className="font-normal text-ink-muted">(optional)</span>
            </label>
            <input
              id={githubId}
              type="url"
              value={draft.githubUrl}
              onChange={(e) => updateField("githubUrl", e.target.value, "github_url")}
              placeholder="https://github.com/your-username"
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
            />
            {getFieldError("github_url") && (
              <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                {getFieldError("github_url")}
              </p>
            )}
          </div>
        </div>

        <div>
          <div className="mb-1.5 flex items-baseline justify-between gap-2">
            <label htmlFor={bioId} className="text-sm font-semibold text-ink-primary">
              Short bio <span className="font-normal text-ink-muted">(optional)</span>
            </label>
            <span className="text-xs font-medium text-ink-muted">
              {draft.bio.length} / {MAX_BIO_LENGTH}
            </span>
          </div>
          <textarea
            id={bioId}
            rows={3}
            maxLength={MAX_BIO_LENGTH}
            value={draft.bio}
            onChange={(e) => updateField("bio", e.target.value, "bio")}
            placeholder="Share what you love building and what kind of teammates you work best with."
            className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
          />
          {getFieldError("bio") && (
            <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
              {getFieldError("bio")}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <button
            type="submit"
            disabled={!isDirty || saving}
            className="rounded-xl bg-accent px-6 py-3 text-sm font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            {saving ? "Saving changes..." : "Save changes"}
          </button>
          {isDirty && (
            <button
              type="button"
              onClick={handleDiscard}
              disabled={saving}
              className="rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-ink-primary transition hover:bg-surface-muted disabled:opacity-50"
            >
              Discard changes
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
