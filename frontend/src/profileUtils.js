const COMPLETENESS_FIELDS = [
  { key: "name", label: "full name", check: (p) => Boolean(p?.name?.trim()) },
  { key: "college", label: "college", check: (p) => Boolean(p?.college?.trim()) },
  { key: "skills", label: "skills", check: (p) => Array.isArray(p?.skills) && p.skills.length > 0 },
  { key: "tools", label: "tools", check: (p) => Array.isArray(p?.tools) && p.tools.length > 0 },
  { key: "role_wanted", label: "role wanted", check: (p) => Boolean(p?.role_wanted) },
  { key: "working_style", label: "working style", check: (p) => Boolean(p?.working_style) },
  { key: "availability", label: "availability", check: (p) => Boolean(p?.availability) },
  { key: "github_url", label: "GitHub URL", check: (p) => Boolean(p?.github_url?.trim()) },
  { key: "bio", label: "short bio", check: (p) => Boolean(p?.bio?.trim()) },
];

export function computeProfileCompleteness(profile) {
  const total = COMPLETENESS_FIELDS.length;
  const missing = [];
  let filled = 0;

  for (const item of COMPLETENESS_FIELDS) {
    if (item.check(profile)) {
      filled += 1;
    } else {
      missing.push(item.label);
    }
  }

  return {
    filled,
    total,
    percent: Math.round((filled / total) * 100),
    missing,
  };
}

export function checkHackathonEligibility(hackathon, userCollege) {
  if (!hackathon) {
    return { eligible: true, message: "" };
  }
  if (hackathon.open_to_all_colleges) {
    return {
      eligible: true,
      message: "You are eligible — this hackathon is open to all colleges.",
    };
  }

  const required = (hackathon.eligible_college || "").trim();
  const mine = (userCollege || "").trim();

  if (required && mine && required.toLowerCase() === mine.toLowerCase()) {
    return {
      eligible: true,
      message: `You are eligible — open to ${required} students, which matches your profile.`,
    };
  }

  return {
    eligible: false,
    message: `Not eligible — this hackathon is limited to ${required || "a specific college"}, while your account lists ${mine || "another college"}.`,
  };
}

const SKILL_ALIASES = {
  reactjs: "react",
  "react.js": "react",
  nextjs: "next.js",
  next: "next.js",
  nodejs: "node",
  "node.js": "node",
  js: "javascript",
  ts: "typescript",
  py: "python",
  postgres: "postgresql",
  psql: "postgresql",
  tailwind: "tailwind css",
  tailwindcss: "tailwind css",
  sklearn: "scikit-learn",
  "scikit learn": "scikit-learn",
  "ui / ux": "ui/ux",
  "ui ux": "ui/ux",
  "ux/ui": "ui/ux",
  vscode: "vs code",
};

export function normalizeSkillLabel(raw) {
  const cleaned = String(raw || "").trim().replace(/\s+/g, " ").toLowerCase();
  if (!cleaned) return "";
  return SKILL_ALIASES[cleaned] || cleaned;
}
