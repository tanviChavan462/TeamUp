export default function ScoutMascot() {
  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-end sm:gap-5">
      {/* Original geometric owl-scout SVG mascot */}
      <svg
        width="104"
        height="104"
        viewBox="0 0 112 112"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label="TeamUp teammate scout mascot"
        className="shrink-0 drop-shadow-sm"
      >
        <circle cx="56" cy="56" r="52" fill="#EEF2FF" />
        {/* Scout ear tufts */}
        <path d="M26 36L35 18L47 30Z" fill="#4338CA" />
        <path d="M86 36L77 18L65 30Z" fill="#4338CA" />
        {/* Body */}
        <rect x="25" y="28" width="62" height="64" rx="31" fill="#4F46E5" />
        {/* Chest patch */}
        <ellipse cx="56" cy="70" rx="20" ry="18" fill="#E0E7FF" />
        {/* Scout badge */}
        <path
          d="M56 61L58.7 66.5L64.8 67.4L60.4 71.7L61.4 77.7L56 74.9L50.6 77.7L51.6 71.7L47.2 67.4L53.3 66.5L56 61Z"
          fill="#F59E0B"
        />
        {/* Eyes */}
        <circle cx="43" cy="46" r="10.5" fill="#FFFFFF" />
        <circle cx="69" cy="46" r="10.5" fill="#FFFFFF" />
        <circle cx="44" cy="46" r="5" fill="#0F172A" />
        <circle cx="70" cy="46" r="5" fill="#0F172A" />
        <circle cx="46" cy="44" r="1.8" fill="#FFFFFF" />
        <circle cx="72" cy="44" r="1.8" fill="#FFFFFF" />
        {/* Beak */}
        <path d="M51 52H61L56 59Z" fill="#F59E0B" />
        {/* Waving wing */}
        <path
          d="M25 56C17 52 14 43 18 37C22 31 28 38 30 46"
          stroke="#3730A3"
          strokeWidth="6"
          strokeLinecap="round"
        />
        {/* Feet */}
        <path d="M44 92V98M40 98H48M68 92V98M64 98H72" stroke="#F59E0B" strokeWidth="3.5" strokeLinecap="round" />
      </svg>

      {/* Speech bubble */}
      <div className="relative rounded-2xl border border-accent-border bg-surface-card px-4 py-3.5 shadow-sm">
        <p className="text-sm font-medium leading-relaxed text-ink-primary sm:text-base">
          “Hi! I’m your teammate scout. I’ll help you find your team.”
        </p>
      </div>
    </div>
  );
}
