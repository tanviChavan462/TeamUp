export default function ChoiceGroup({
  legend,
  options,
  selected,
  onSelect,
  columns = 1,
  error,
}) {
  const gridClass = columns === 2 ? "grid gap-2.5 sm:grid-cols-2" : "grid gap-2.5";

  return (
    <fieldset className="space-y-2.5">
      <legend className="mb-1 text-sm font-semibold text-ink-primary">{legend}</legend>
      <div className={gridClass}>
        {options.map((option) => {
          const isSelected = selected === option;
          return (
            <label
              key={option}
              className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition sm:text-base ${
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
                className="h-4 w-4 shrink-0 accent-indigo-600"
              />
              <span>{option}</span>
            </label>
          );
        })}
      </div>
      {error && (
        <p role="alert" className="text-xs font-medium text-red-600">
          {error}
        </p>
      )}
    </fieldset>
  );
}
