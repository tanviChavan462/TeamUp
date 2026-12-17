import { useId, useState } from "react";

export default function PinInput({
  label = "PIN (4–6 digits)",
  value,
  onChange,
  onBlur,
  helperText,
  error,
  autoComplete = "current-password",
}) {
  const inputId = useId();
  const [visible, setVisible] = useState(false);

  return (
    <div>
      <label htmlFor={inputId} className="mb-1.5 block text-sm font-semibold text-ink-primary">
        {label}
      </label>
      <div className="relative flex items-center">
        <input
          id={inputId}
          type={visible ? "text" : "password"}
          inputMode="numeric"
          autoComplete={autoComplete}
          maxLength={6}
          value={value}
          onChange={(e) => {
            // Keep digits only so mobile keypads and paste behave predictably.
            const digitsOnly = e.target.value.replace(/\D/g, "").slice(0, 6);
            onChange(digitsOnly);
          }}
          onBlur={onBlur}
          placeholder="4–6 digits"
          aria-invalid={Boolean(error)}
          className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pl-3.5 pr-16 text-base tracking-widest text-ink-primary placeholder:tracking-normal placeholder:text-slate-400 focus:border-accent"
        />
        <button
          type="button"
          onClick={() => setVisible((prev) => !prev)}
          aria-pressed={visible}
          aria-label={visible ? "Hide PIN" : "Show PIN"}
          className="absolute right-2 rounded-lg px-2.5 py-1 text-xs font-semibold text-accent hover:bg-accent-soft"
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
      {helperText && (
        <p className="mt-1.5 text-xs text-ink-muted">{helperText}</p>
      )}
      {error && (
        <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
          {error}
        </p>
      )}
    </div>
  );
}
