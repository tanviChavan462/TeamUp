export function ErrorRetryCard({ message, onRetry }) {
  return (
    <div
      role="alert"
      className="rounded-card border border-red-200 bg-red-50 p-6 text-sm text-red-900 shadow-sm"
    >
      <p className="font-semibold">Couldn’t load this page</p>
      <p className="mt-1 text-red-800">{message || "Something went wrong. Please try again."}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 rounded-xl bg-red-700 px-4 py-2 text-xs font-semibold text-white transition hover:bg-red-800"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function CardGridSkeleton({ count = 3 }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="animate-pulse space-y-3 rounded-card border border-slate-200 bg-surface-card p-6"
        >
          <div className="h-5 w-3/4 rounded bg-slate-200" />
          <div className="h-4 w-1/2 rounded bg-slate-200" />
          <div className="h-4 w-2/3 rounded bg-slate-200" />
          <div className="flex gap-2 pt-2">
            <div className="h-6 w-20 rounded-pill bg-slate-200" />
            <div className="h-6 w-24 rounded-pill bg-slate-200" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function DetailSkeleton() {
  return (
    <div
      className="animate-pulse space-y-5 rounded-card border border-slate-200 bg-surface-card p-6 sm:p-8"
      aria-busy="true"
      aria-label="Loading"
    >
      <div className="h-7 w-2/3 rounded bg-slate-200" />
      <div className="h-4 w-1/3 rounded bg-slate-200" />
      <div className="space-y-2 pt-2">
        <div className="h-4 w-full rounded bg-slate-200" />
        <div className="h-4 w-5/6 rounded bg-slate-200" />
      </div>
      <div className="h-24 w-full rounded-xl bg-slate-200" />
    </div>
  );
}
