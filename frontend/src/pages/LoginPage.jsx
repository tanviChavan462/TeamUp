import { useId, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import PinInput from "../components/PinInput";
import { normalizeIndianPhoneInput, validateLoginPin } from "../validation";

export default function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const phoneId = useId();

  const [phoneInput, setPhoneInput] = useState("");
  const [pin, setPin] = useState("");
  const [touched, setTouched] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [serverError, setServerError] = useState("");

  const normalizedPhone = useMemo(() => normalizeIndianPhoneInput(phoneInput), [phoneInput]);
  const phoneError = useMemo(() => {
    if (!phoneInput.trim()) return "Mobile number is required";
    if (!normalizedPhone) {
      return "Enter a valid 10-digit Indian mobile number starting with 6-9";
    }
    return null;
  }, [phoneInput, normalizedPhone]);

  const pinError = useMemo(() => validateLoginPin(pin), [pin]);
  const isFormValid = Boolean(normalizedPhone) && !pinError;

  async function handleSubmit(event) {
    event.preventDefault();
    setTouched({ phone: true, pin: true });
    if (!isFormValid || submitting) return;

    setSubmitting(true);
    setServerError("");
    try {
      await login({ phone: normalizedPhone, pin });
      // Clear PIN from state immediately after successful login.
      setPin("");
      navigate("/home", { replace: true });
    } catch (err) {
      setServerError(err.message || "Could not log in. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-md flex-col justify-center px-4 py-10">
      <section className="rounded-card border border-slate-200 bg-surface-card p-6 shadow-sm sm:p-8">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-ink-secondary hover:text-accent"
        >
          <span aria-hidden="true">←</span>
          <span>Back to TeamUp</span>
        </Link>

        <div className="mt-4">
          <h1 className="text-2xl font-bold text-ink-primary">Welcome back</h1>
          <p className="mt-1 text-sm text-ink-secondary">
            Log in with your mobile number and PIN.
          </p>
        </div>

        <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-5">
          {serverError && (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800"
            >
              {serverError}
            </div>
          )}

          <div>
            <label htmlFor={phoneId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
              Mobile number
            </label>
            <input
              id={phoneId}
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              value={phoneInput}
              onChange={(e) => {
                setPhoneInput(e.target.value);
                if (serverError) setServerError("");
              }}
              onBlur={() => setTouched((prev) => ({ ...prev, phone: true }))}
              placeholder="9876543210 or +919876543210"
              aria-invalid={Boolean(touched.phone && phoneError)}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent"
            />
            {touched.phone && phoneError && (
              <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
                {phoneError}
              </p>
            )}
          </div>

          <PinInput
            value={pin}
            onChange={(val) => {
              setPin(val);
              if (serverError) setServerError("");
            }}
            onBlur={() => setTouched((prev) => ({ ...prev, pin: true }))}
            error={touched.pin ? pinError : null}
          />

          <button
            type="submit"
            disabled={!isFormValid || submitting}
            className="w-full rounded-xl bg-accent px-5 py-3.5 text-base font-semibold text-white transition hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? "Logging in..." : "Log in"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-ink-secondary">
          New to TeamUp?{" "}
          <Link to="/onboarding" className="font-semibold text-accent hover:underline">
            Get started
          </Link>
        </p>
      </section>
    </main>
  );
}
