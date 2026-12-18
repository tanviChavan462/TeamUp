import { useCallback, useEffect, useId, useState } from "react";
import { Link } from "react-router-dom";

import { apiFetch } from "../api";
import ChipInput from "../components/ChipInput";
import { DetailSkeleton, ErrorRetryCard } from "../components/StatusBlocks";

const DISCOVER_QUESTIONS = [
  {
    number: 1,
    prompt: "What do you enjoy doing on a free day with tech?",
    placeholder: "e.g. Experimenting with AI tools, building interactive React pages, or designing apps in Figma...",
  },
  {
    number: 2,
    prompt: "Which part of that do you enjoy the most?",
    placeholder: "e.g. Seeing ideas turn into clean APIs, solving tricky data problems, or crafting smooth UX...",
  },
  {
    number: 3,
    prompt: "What do teammates or friends ask you for help with?",
    placeholder: "e.g. Debugging Python backends, wiring up Postgres, or polishing demo pitches...",
  },
  {
    number: 4,
    prompt: "What do you actually do when you help them?",
    placeholder: "e.g. Pair-program API endpoints, structure the database schema, or build reusable UI components...",
  },
];

const MAX_ANSWER_CHARS = 500;
const MAX_DISCOVER_KEYWORDS = 10;

export default function DiscoverPage() {
  const answerInputId = useId();

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  // phase: "questions" | "review"
  const [phase, setPhase] = useState("questions");
  const [stepIndex, setStepIndex] = useState(0);
  const [answers, setAnswers] = useState(["", "", "", ""]);

  const [extracting, setExtracting] = useState(false);
  const [extractError, setExtractError] = useState("");
  const [extractSource, setExtractSource] = useState(null); // "llm" | "fallback" | null

  const [loveKeywords, setLoveKeywords] = useState([]);
  const [goodAtKeywords, setGoodAtKeywords] = useState([]);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saveSuccess, setSaveSuccess] = useState(false);

  const loadExisting = useCallback(async () => {
    setLoading(true);
    setLoadError("");
    try {
      const data = await apiFetch("/discover/me", { auth: true });
      if (Array.isArray(data.answers) && data.answers.length === 4) {
        setAnswers(data.answers);
      }
      setLoveKeywords(Array.isArray(data.love) ? data.love : []);
      setGoodAtKeywords(Array.isArray(data.good_at) ? data.good_at : []);
      if (data.completed) {
        setPhase("review");
      }
    } catch (err) {
      setLoadError(err.message || "Could not load your Discover progress.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadExisting();
  }, [loadExisting]);

  function updateAnswer(value) {
    const trimmedToMax = value.slice(0, MAX_ANSWER_CHARS);
    setAnswers((prev) => prev.map((item, idx) => (idx === stepIndex ? trimmedToMax : item)));
    if (extractError) setExtractError("");
  }

  async function handleExtract() {
    setExtracting(true);
    setExtractError("");
    setSaveSuccess(false);
    try {
      const trimmedAnswers = answers.map((a) => a.trim());
      await apiFetch("/discover/answers", {
        method: "POST",
        auth: true,
        body: { answers: trimmedAnswers },
      });
      const draft = await apiFetch("/discover/extract", {
        method: "POST",
        auth: true,
        body: { answers: trimmedAnswers },
      });
      setLoveKeywords(Array.isArray(draft.love) ? draft.love : []);
      setGoodAtKeywords(Array.isArray(draft.good_at) ? draft.good_at : []);
      setExtractSource(draft.source || "fallback");
      setPhase("review");
    } catch (err) {
      setExtractError(err.message || "Could not extract keywords right now. Please try again.");
    } finally {
      setExtracting(false);
    }
  }

  async function handleSaveKeywords() {
    setSaving(true);
    setSaveError("");
    setSaveSuccess(false);
    try {
      const saved = await apiFetch("/discover/keywords", {
        method: "PUT",
        auth: true,
        body: {
          love: loveKeywords,
          good_at: goodAtKeywords,
        },
      });
      setLoveKeywords(saved.love || []);
      setGoodAtKeywords(saved.good_at || []);
      setSaveSuccess(true);
    } catch (err) {
      setSaveError(err.message || "Could not save your sweet spot keywords.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <DetailSkeleton />;
  }

  if (loadError) {
    return <ErrorRetryCard message={loadError} onRetry={loadExisting} />;
  }

  const currentQuestion = DISCOVER_QUESTIONS[stepIndex];
  const currentAnswer = answers[stepIndex] || "";
  const progressPercent =
    phase === "review"
      ? 100
      : Math.round(((stepIndex + 1) / DISCOVER_QUESTIONS.length) * 100);

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-wide text-accent">
          Ikigai Discover
        </p>
        <h1 className="mt-1 text-2xl font-bold text-ink-primary sm:text-3xl">
          Find your hackathon sweet spot
        </h1>
        <p className="mt-1.5 text-sm text-ink-secondary">
          Tell us what excites you and what teammates count on you for.
        </p>
      </div>

      {/* Privacy notice */}
      <div className="rounded-xl border border-slate-200 bg-surface-card px-4 py-3 text-sm text-ink-secondary shadow-sm">
        Your answers are sent to an AI service to pull out keywords. Don’t include personal or
        private details.
      </div>

      {phase === "questions" && (
        <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
          <div className="mb-6">
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => setStepIndex((prev) => Math.max(0, prev - 1))}
                disabled={stepIndex === 0 || extracting}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-sm font-semibold text-ink-secondary hover:bg-surface-muted disabled:opacity-40"
              >
                <span aria-hidden="true">←</span>
                <span>Previous</span>
              </button>
              <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                Question {currentQuestion.number} of {DISCOVER_QUESTIONS.length}
              </span>
            </div>

            <div
              role="progressbar"
              aria-valuenow={stepIndex + 1}
              aria-valuemin={1}
              aria-valuemax={DISCOVER_QUESTIONS.length}
              aria-label="Discover progress"
              className="h-2 w-full overflow-hidden rounded-pill bg-surface-muted"
            >
              <div
                className="h-full rounded-pill bg-accent transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>

          {extractError && (
            <div
              role="alert"
              className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
            >
              {extractError}
            </div>
          )}

          <div className="space-y-4">
            <div className="flex items-baseline justify-between gap-2">
              <label htmlFor={answerInputId} className="text-lg font-bold text-ink-primary">
                {currentQuestion.prompt}
              </label>
            </div>

            <textarea
              id={answerInputId}
              rows={4}
              maxLength={MAX_ANSWER_CHARS}
              value={currentAnswer}
              onChange={(e) => updateAnswer(e.target.value)}
              placeholder={currentQuestion.placeholder}
              disabled={extracting}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent disabled:bg-surface-muted"
            />
            <div className="flex justify-end">
              <span className="text-xs font-medium text-ink-muted">
                {currentAnswer.length} / {MAX_ANSWER_CHARS}
              </span>
            </div>

            {stepIndex < DISCOVER_QUESTIONS.length - 1 ? (
              <button
                type="button"
                onClick={() => setStepIndex((prev) => prev + 1)}
                disabled={!currentAnswer.trim()}
                className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
              >
                Next question
              </button>
            ) : (
              <button
                type="button"
                onClick={handleExtract}
                disabled={!currentAnswer.trim() || extracting}
                className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
              >
                {extracting ? "Extracting your keywords..." : "Extract my keywords"}
              </button>
            )}
          </div>
        </section>
      )}

      {phase === "review" && (
        <section className="space-y-6 rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold text-ink-primary">Review &amp; confirm your keywords</h2>
              <p className="mt-1 text-sm text-ink-secondary">
                Add or remove chips before saving them to your matching profile.
              </p>
            </div>
            {extractSource && (
              <span className="rounded-pill border border-accent-border bg-accent-soft px-3 py-1 text-xs font-semibold text-accent-text">
                {extractSource === "llm" ? "Extracted with Gemini AI" : "Extracted via fallback"}
              </span>
            )}
          </div>

          {saveError && (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
            >
              {saveError}
            </div>
          )}

          {saveSuccess && (
            <div
              role="status"
              className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"
            >
              <p className="font-semibold">Your sweet spot keywords are saved!</p>
              <div className="mt-2 flex flex-wrap gap-4 text-xs font-semibold underline">
                <Link to="/hackathons">Browse hackathons &amp; find teams →</Link>
                <Link to="/home">Back to Home</Link>
              </div>
            </div>
          )}

          <ChipInput
            label="What you love"
            placeholder="e.g. ai, backend, design systems"
            items={loveKeywords}
            onChange={(items) => {
              setLoveKeywords(items);
              setSaveSuccess(false);
            }}
            maxItems={MAX_DISCOVER_KEYWORDS}
            helperText="Topics, tech, and roles you genuinely enjoy working on (max 10)."
          />

          <ChipInput
            label="What you're good at"
            placeholder="e.g. python, fastapi, debugging"
            items={goodAtKeywords}
            onChange={(items) => {
              setGoodAtKeywords(items);
              setSaveSuccess(false);
            }}
            maxItems={MAX_DISCOVER_KEYWORDS}
            helperText="Strengths and skills teammates ask you for help with (max 10)."
          />

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={handleSaveKeywords}
              disabled={saving || loveKeywords.length === 0}
              className="rounded-xl bg-accent px-6 py-3 text-sm font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save my sweet spot"}
            </button>

            <button
              type="button"
              onClick={() => {
                setPhase("questions");
                setStepIndex(0);
                setSaveSuccess(false);
              }}
              disabled={saving}
              className="rounded-xl border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-ink-primary transition hover:bg-surface-muted"
            >
              Edit my 4 answers
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
