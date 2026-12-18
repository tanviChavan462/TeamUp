/**
 * Accessible 4-circle Ikigai Venn SVG.
 * Uses radius scaling, fill opacity, stroke pattern, SVG labels, and a text percentage
 * breakdown so meaning never depends on color alone.
 */
const CIRCLE_SPECS = [
  {
    key: "love",
    label: "Love",
    cx: 88,
    cy: 46,
    lx: 88,
    ly: 14,
    anchor: "middle",
    fill: "#F43F5E",
    stroke: "#BE123C",
    dashed: false,
  },
  {
    key: "good_at",
    label: "Good at",
    cx: 108,
    cy: 66,
    lx: 136,
    ly: 69,
    anchor: "start",
    fill: "#4F46E5",
    stroke: "#3730A3",
    dashed: false,
  },
  {
    key: "need",
    label: "Needed",
    cx: 88,
    cy: 86,
    lx: 88,
    ly: 126,
    anchor: "middle",
    fill: "#D97706",
    stroke: "#92400E",
    dashed: true,
  },
  {
    key: "fit",
    label: "Fits you",
    cx: 68,
    cy: 66,
    lx: 40,
    ly: 69,
    anchor: "end",
    fill: "#0D9488",
    stroke: "#115E59",
    dashed: false,
  },
];

export default function IkigaiVenn({ circles, discoverPending = false }) {
  const safeCircles = circles || { love: 0, good_at: 0, need: 0, fit: 0 };

  const summaryText = CIRCLE_SPECS.map((spec) => {
    if (spec.key === "love" && discoverPending) {
      return `${spec.label}: pending`;
    }
    const pct = Math.round((Number(safeCircles[spec.key]) || 0) * 100);
    return `${spec.label}: ${pct}%`;
  }).join(", ");

  return (
    <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-surface-bg p-3">
      <svg
        width="168"
        height="116"
        viewBox="0 0 184 134"
        role="img"
        aria-label={`Ikigai four circles — ${summaryText}`}
        className="shrink-0"
      >
        {CIRCLE_SPECS.map((spec) => {
          const isPendingLove = spec.key === "love" && discoverPending;
          const raw = isPendingLove
            ? 0
            : Math.max(0, Math.min(1, Number(safeCircles[spec.key]) || 0));
          const radius = isPendingLove ? 14 : 14 + raw * 10;
          const fillOpacity = isPendingLove ? 0.06 : 0.14 + raw * 0.46;
          const strokeWidth = isPendingLove ? 1.2 : 1.5 + raw * 1.3;

          return (
            <g key={spec.key}>
              <circle
                cx={spec.cx}
                cy={spec.cy}
                r={radius}
                fill={spec.fill}
                fillOpacity={fillOpacity}
                stroke={spec.stroke}
                strokeWidth={strokeWidth}
                strokeDasharray={isPendingLove || spec.dashed ? "3 2" : undefined}
              />
              <text
                x={spec.lx}
                y={spec.ly}
                textAnchor={spec.anchor}
                fontSize="9"
                fontWeight="700"
                fill="#334155"
              >
                {spec.label}
              </text>
            </g>
          );
        })}
        {/* Center sweet-spot dot */}
        <circle cx="88" cy="66" r="3.5" fill="#0F172A" />
      </svg>

      <dl className="grid min-w-[140px] flex-1 grid-cols-2 gap-x-3 gap-y-1.5 text-xs">
        {CIRCLE_SPECS.map((spec) => {
          const isPendingLove = spec.key === "love" && discoverPending;
          const pct = Math.round((Number(safeCircles[spec.key]) || 0) * 100);
          return (
            <div key={spec.key} className="flex items-baseline justify-between gap-1">
              <dt className="font-semibold text-ink-secondary">{spec.label}</dt>
              <dd className="font-bold text-ink-primary">
                {isPendingLove ? "Pending" : `${pct}%`}
              </dd>
            </div>
          );
        })}
      </dl>
    </div>
  );
}
