import { useEffect, useId, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import ChipInput from "../components/ChipInput";
import PinInput from "../components/PinInput";
import {
  ALLOWED_AVAILABILITIES,
  ALLOWED_ROLES,
  ALLOWED_WORKING_STYLES,
  MAX_BIO_LENGTH,
} from "../constants";
import {
  isProfileChoicesValid,
  validateSignupPin,
  validateStep4Fields,
  validateStep5PhoneDigits,
  validateTrimmedLength,
} from "../validation";

const TOTAL_STEPS = 5;

function ChoiceGroup({ legend, options, selected, onSelect }) {
  return (
    <fieldset className="space-y-2.5">
      <legend className="mb-2 text-sm font-semibold text-ink-primary">{legend}</legend>
      <div className="grid gap-2.5">
        {options.map((option) => {
          const isSelected = selected === option;
          return (
            <label
              key={option}
              className={`flex cursor-pointer items-center gap-3 rounded-xl border px-4 py-3 text-base transition ${
                isSelected
                  ? "border-accent bg-accent-soft font-semibold text-accent-text"
                  : "border-slate-200 bg-white text-ink-primary hover:border-slate-300 hover:bg-surface-muted/60"
              }`}
            >
              <input
                type="radio"
                name={legend}
                value={option}
                checked={isSelected}
                onChange={() => onSelect(option)}
                className="h-4 w-4 accent-indigo-600"
              />
              <span>{option}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export default function OnboardingPage() {
  const navigate = useNavigate();
  const { signup } = useAuth();

  const pastHackathonsId = useId();
  const githubId = useId();
  const bioId = useId();
  const nameId = useId();
  const phoneId = useId();
  const collegeId = useId();

  const [step, setStep] = useState(1);
  const [showLeavePrompt, setShowLeavePrompt] = useState(false);

  // Profile fields kept strictly in React state until Step 5 submission.
  const [skills, setSkills] = useState([]);
  const [tools, setTools] = useState([]);
  const [roleWanted, setRoleWanted] = useState("");
  const [workingStyle, setWorkingStyle] = useState("");
  const [availability, setAvailability] = useState("");
  const [pastHackathons, setPastHackathons] = useState("0");
  const [githubUrl, setGithubUrl] = useState("");
  const [bio, setBio] = useState("");

  // Account fields on Step 5.
  const [name, setName] = useState("");
  const [phoneDigits, setPhoneDigits] = useState("");
  const [pin, setPin] = useState("");
  const [college, setCollege] = useState("");
  const [touched, setTouched] = useState({});

  const [submitting, setSubmitting] = useState(false);
  const [submitSuccess, setSubmitSuccess] = useState(false);
  const [serverError, setServerError] = useState(null);

  const hasUnsavedProgress = useMemo(() => {
    return (
      skills.length > 0 ||
      tools.length > 0 ||
      Boolean(roleWanted) ||
      Boolean(workingStyle) ||
      Boolean(availability) ||
      pastHackathons !== "0" ||
      Boolean(githubUrl.trim()) ||
      Boolean(bio.trim()) ||
      Boolean(name.trim()) ||
      Boolean(phoneDigits) ||
      Boolean(pin) ||
      Boolean(college.trim())
    );
  }, [
    skills,
    tools,
    roleWanted,
    workingStyle,
    availability,
    pastHackathons,
    githubUrl,
    bio,
    name,
    phoneDigits,
    pin,
    college,
  ]);

  // Warn if the student tries to refresh or close the tab with unsaved onboarding answers.
  useEffect(() => {
    if (!hasUnsavedProgress || submitSuccess) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [hasUnsavedProgress, submitSuccess]);

  const step4Errors = useMemo(
    () => validateStep4Fields({ availability, pastHackathons, githubUrl, bio }),
    [availability, pastHackathons, githubUrl, bio]
  );

  const step5Errors = useMemo(() => {
    return {
      name: validateTrimmedLength(name, "Full name", 2, 60),
      phone: validateStep5PhoneDigits(phoneDigits),
      pin: validateSignupPin(pin),
      college: validateTrimmedLength(college, "College", 2, 100),
    };
  }, [name, phoneDigits, pin, college]);

  const isStep5Valid =
    !step5Errors.name &&
    !step5Errors.phone &&
    !step5Errors.pin &&
    !step5Errors.college &&
    isProfileChoicesValid({ roleWanted, workingStyle, availability }) &&
    Object.keys(step4Errors).length === 0;

  function markTouched(field) {
    setTouched((prev) => ({ ...prev, [field]: true }));
  }

  function handleBack() {
    setServerError(null);
    if (step > 1) {
      setShowLeavePrompt(false);
      setStep((prev) => prev - 1);
      return;
    }
    if (hasUnsavedProgress) {
      setShowLeavePrompt(true);
    } else {
      navigate("/");
    }
  }

  function canAdvanceCurrentStep() {
    if (step === 1) return true;
    if (step === 2) return ALLOWED_ROLES.includes(roleWanted);
    if (step === 3) return ALLOWED_WORKING_STYLES.includes(workingStyle);
    if (step === 4) return Object.keys(step4Errors).length === 0;
    return false;
  }

  function handleNext() {
    if (step === 4) {
      setTouched((prev) => ({
        ...prev,
        availability: true,
        past_hackathons: true,
        github_url: true,
        bio: true,
      }));
    }
    if (!canAdvanceCurrentStep()) return;
    setStep((prev) => Math.min(TOTAL_STEPS, prev + 1));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setTouched({
      name: true,
      phone: true,
      pin: true,
      college: true,
    });
    if (!isStep5Valid || submitting) return;

    setSubmitting(true);
    setServerError(null);
    try {
      await signup({
        name: name.trim(),
        phone: `+91${phoneDigits}`,
        pin,
        college: college.trim(),
        profile: {
          skills,
          tools,
          role_wanted: roleWanted,
          working_style: workingStyle,
          availability,
          past_hackathons: Number(pastHackathons),
          github_url: githubUrl.trim() || null,
          bio: bio.trim() || null,
        },
      });
      // Clear PIN from state immediately after account creation.
      setPin("");
      setSubmitSuccess(true);
      navigate("/home", { replace: true });
    } catch (err) {
      setServerError({ status: err.status, message: err.message });
    } finally {
      setSubmitting(false);
    }
  }

  const progressPercent = Math.round((step / TOTAL_STEPS) * 100);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-xl flex-col justify-center px-4 py-8">
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        {/* Top bar: back arrow + progress bar */}
        <div className="mb-6">
          <div className="mb-3 flex items-center justify-between">
            <button
              type="button"
              onClick={handleBack}
              aria-label={step === 1 ? "Back to home" : `Back to step ${step - 1}`}
              className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-sm font-semibold text-ink-secondary transition hover:bg-surface-muted hover:text-ink-primary"
            >
              <span aria-hidden="true">←</span>
              <span>Back</span>
            </button>
            <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Step {step} of {TOTAL_STEPS}
            </span>
          </div>

          <div
            role="progressbar"
            aria-valuenow={step}
            aria-valuemin={1}
            aria-valuemax={TOTAL_STEPS}
            aria-label="Onboarding progress"
            className="h-2 w-full overflow-hidden rounded-pill bg-surface-muted"
          >
            <div
              className="h-full rounded-pill bg-accent transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>

        {showLeavePrompt && (
          <div
            role="alert"
            className="mb-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
          >
            <p className="font-semibold">Leave onboarding?</p>
            <p className="mt-1">Your answers are only in memory and will be lost if you go back now.</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => navigate("/")}
                className="rounded-lg bg-amber-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-900"
              >
                Leave anyway
              </button>
              <button
                type="button"
                onClick={() => setShowLeavePrompt(false)}
                className="rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
              >
                Keep editing
              </button>
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-ink-primary">Your skills &amp; tools</h1>
              <p className="mt-1 text-sm text-ink-secondary">
                Add what you build with so teams know where you shine.
              </p>
            </div>

            <ChipInput
              label="Skills"
              placeholder="e.g. react, python, figma"
              items={skills}
              onChange={setSkills}
              helperText="Press Enter or comma after each skill. Lowercased automatically."
            />

            <ChipInput
              label="Tools"
              placeholder="e.g. git, vs code, docker"
              items={tools}
              onChange={setTools}
              helperText="Optional — frameworks, editors, or design tools you use."
            />

            <button
              type="button"
              onClick={handleNext}
              className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover"
            >
              Continue
            </button>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-ink-primary">Role you want</h1>
              <p className="mt-1 text-sm text-ink-secondary">
                Pick the main role you’d like to take on a hackathon team.
              </p>
            </div>

            <ChoiceGroup
              legend="Role wanted"
              options={ALLOWED_ROLES}
              selected={roleWanted}
              onSelect={setRoleWanted}
            />

            <button
              type="button"
              onClick={handleNext}
              disabled={!canAdvanceCurrentStep()}
              className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              Continue
            </button>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-ink-primary">Your working style</h1>
              <p className="mt-1 text-sm text-ink-secondary">
                Great teams balance different habits—pick what fits you best.
              </p>
            </div>

            <ChoiceGroup
              legend="Working style"
              options={ALLOWED_WORKING_STYLES}
              selected={workingStyle}
              onSelect={setWorkingStyle}
            />

            <button
              type="button"
              onClick={handleNext}
              disabled={!canAdvanceCurrentStep()}
              className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              Continue
            </button>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-ink-primary">Availability &amp; background</h1>
              <p className="mt-1 text-sm text-ink-secondary">
                Share when you can sprint and a little context for potential teammates.
              </p>
            </div>

            <ChoiceGroup
              legend="Availability"
              options={ALLOWED_AVAILABILITIES}
              selected={availability}
              onSelect={(val) => {
                setAvailability(val);
                markTouched("availability");
              }}
            />
            {touched.availability && step4Errors.availability && (
              <p role="alert" className="-mt-3 text-xs font-medium text-red-600">
                {step4Errors.availability}
              </p>
            )}

            <div>
              <label htmlFor={pastHackathonsId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
                Past hackathons attended
              </label>
              <input
                id={pastHackathonsId}
                type="number"
                min={0}
                max={100}
                value={pastHackathons}
                onChange={(e) => setPastHackathons(e.target.value)}
                onBlur={() => markTouched("past_hackathons")}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary focus:border-accent"
              />
              {touched.past_hackathons && step4Errors.past_hackathons && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step4Errors.past_hackathons}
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
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                onBlur={() => markTouched("github_url")}
                placeholder="https://github.com/your-username"
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
              />
              {step4Errors.github_url && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step4Errors.github_url}
                </p>
              )}
            </div>

            <div>
              <div className="mb-1.5 flex items-baseline justify-between gap-2">
                <label htmlFor={bioId} className="text-sm font-semibold text-ink-primary">
                  Short bio <span className="font-normal text-ink-muted">(optional)</span>
                </label>
                <span className="text-xs font-medium text-ink-muted">
                  {bio.length} / {MAX_BIO_LENGTH}
                </span>
              </div>
              <textarea
                id={bioId}
                rows={3}
                maxLength={MAX_BIO_LENGTH}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="What do you enjoy building, and what kind of teammates are you looking for?"
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
              />
              {step4Errors.bio && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step4Errors.bio}
                </p>
              )}
            </div>

            <button
              type="button"
              onClick={handleNext}
              disabled={!canAdvanceCurrentStep()}
              className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              Continue
            </button>
          </div>
        )}

        {step === 5 && (
          <form onSubmit={handleSubmit} noValidate className="space-y-5">
            <div>
              <h1 className="text-2xl font-bold text-ink-primary">Save your progress</h1>
              <p className="mt-2 rounded-xl border border-accent-border bg-accent-soft px-3.5 py-2.5 text-sm font-medium text-accent-text">
                Your answers are not saved until you create an account.
              </p>
            </div>

            {serverError && (
              <div
                role="alert"
                className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
              >
                <p className="font-medium">{serverError.message}</p>
                {serverError.status === 409 && (
                  <p className="mt-1">
                    <Link to="/login" className="font-semibold underline hover:text-red-900">
                      Log in to your existing account →
                    </Link>
                  </p>
                )}
              </div>
            )}

            <div>
              <label htmlFor={nameId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
                Full name
              </label>
              <input
                id={nameId}
                type="text"
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                onBlur={() => markTouched("name")}
                placeholder="e.g. Ananya Sharma"
                aria-invalid={Boolean(touched.name && step5Errors.name)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
              />
              {touched.name && step5Errors.name && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step5Errors.name}
                </p>
              )}
            </div>

            <div>
              <label htmlFor={phoneId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
                Mobile number
              </label>
              <div className="flex overflow-hidden rounded-xl border border-slate-300 bg-white focus-within:border-accent focus-within:ring-2 focus-within:ring-accent">
                <span className="flex items-center border-r border-slate-200 bg-surface-muted px-3.5 text-base font-semibold text-ink-secondary">
                  +91
                </span>
                <input
                  id={phoneId}
                  type="tel"
                  inputMode="numeric"
                  autoComplete="tel-national"
                  value={phoneDigits}
                  onChange={(e) => {
                    // Accept spaces when typing/pasting, keeping up to 10 mobile digits.
                    let digits = e.target.value.replace(/\D/g, "");
                    if (digits.length === 12 && digits.startsWith("91")) {
                      digits = digits.slice(2);
                    }
                    setPhoneDigits(digits.slice(0, 10));
                  }}
                  onBlur={() => markTouched("phone")}
                  placeholder="9876543210"
                  aria-invalid={Boolean(touched.phone && step5Errors.phone)}
                  className="w-full px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:outline-none"
                />
              </div>
              {touched.phone && step5Errors.phone && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step5Errors.phone}
                </p>
              )}
            </div>

            <PinInput
              value={pin}
              onChange={(val) => {
                setPin(val);
                markTouched("pin");
              }}
              onBlur={() => markTouched("pin")}
              autoComplete="new-password"
              helperText="Make a PIN like your ATM or UPI PIN. Do not share it."
              error={touched.pin ? step5Errors.pin : null}
            />

            <div>
              <label htmlFor={collegeId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
                College
              </label>
              <input
                id={collegeId}
                type="text"
                autoComplete="organization"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
                onBlur={() => markTouched("college")}
                placeholder="e.g. NIT Surathkal"
                aria-invalid={Boolean(touched.college && step5Errors.college)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
              />
              {touched.college && step5Errors.college && (
                <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                  {step5Errors.college}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={!isStep5Valid || submitting}
              className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting ? "Creating my account..." : "Create my account"}
            </button>
          </form>
        )}
      </section>
    </main>
  );
}
