import { useId, useState } from "react";

import { MAX_TAG_ITEMS, MAX_TAG_LENGTH } from "../constants";

export default function ChipInput({
  label,
  placeholder,
  items,
  onChange,
  helperText,
  externalError,
  maxItems = MAX_TAG_ITEMS,
}) {
  const inputId = useId();
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");

  function addItem(rawValue) {
    const normalized = rawValue.trim().toLowerCase();
    if (!normalized) return;

    if (normalized.length > MAX_TAG_LENGTH) {
      setError(`Each item must be at most ${MAX_TAG_LENGTH} characters.`);
      return;
    }
    if (items.includes(normalized)) {
      setError(`"${normalized}" is already added.`);
      setDraft("");
      return;
    }
    if (items.length >= maxItems) {
      setError(`You can add at most ${maxItems} items.`);
      return;
    }

    onChange([...items, normalized]);
    setDraft("");
    setError("");
  }

  function removeItem(target) {
    onChange(items.filter((item) => item !== target));
    setError("");
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      addItem(draft);
    } else if (event.key === "Backspace" && !draft && items.length > 0) {
      removeItem(items[items.length - 1]);
    }
  }

  const displayError = error || externalError;

  return (
    <div>
      <div className="mb-1.5 flex items-baseline justify-between gap-2">
        <label htmlFor={inputId} className="text-sm font-semibold text-ink-primary">
          {label}
        </label>
        <span className="text-xs font-medium text-ink-muted">
          {items.length} / {maxItems}
        </span>
      </div>

      <div className="flex gap-2">
        <input
          id={inputId}
          type="text"
          value={draft}
          onChange={(e) => {
            setDraft(e.target.value);
            if (error) setError("");
          }}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          disabled={items.length >= maxItems}
          className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-base text-ink-primary placeholder:text-slate-400 focus:border-accent disabled:bg-surface-muted"
        />
        <button
          type="button"
          onClick={() => addItem(draft)}
          disabled={!draft.trim() || items.length >= maxItems}
          className="shrink-0 rounded-xl bg-accent-soft px-4 py-2.5 text-sm font-semibold text-accent-text transition hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Add
        </button>
      </div>

      {helperText && !displayError && (
        <p className="mt-1.5 text-xs text-ink-muted">{helperText}</p>
      )}
      {displayError && (
        <p role="alert" className="mt-1.5 text-xs font-medium text-red-600">
          {displayError}
        </p>
      )}

      {items.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-2" aria-label={`${label} list`}>
          {items.map((item) => (
            <li
              key={item}
              className="inline-flex items-center gap-1.5 rounded-pill border border-accent-border bg-accent-soft px-3 py-1 text-sm font-medium text-accent-text"
            >
              <span>{item}</span>
              <button
                type="button"
                onClick={() => removeItem(item)}
                aria-label={`Remove ${item}`}
                className="rounded-full p-0.5 text-accent-text/70 hover:bg-indigo-200/70 hover:text-accent-text"
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
