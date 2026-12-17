// Mirrors backend/constants.py so UI options, API validation, and matching share one vocabulary.

export const ALLOWED_ROLES = [
  "Frontend Developer",
  "Backend Developer",
  "Full-Stack Developer",
  "ML Engineer",
  "AI Engineer",
  "AI / Computer Vision Engineer",
  "Mobile App Developer",
  "UI/UX Designer",
  "Pitch & Product Lead",
  "Product & Pitch Lead",
];

export const ALLOWED_WORKING_STYLES = [
  "Rapid prototyper",
  "Structured planner & communicator",
  "Research-oriented experimenter",
  "Design-first collaborator",
  "Async nocturnal builder",
  "Sprint-driven generalist",
  "Deep-focus coder",
];

export const ALLOWED_AVAILABILITIES = [
  "Weekends + Evenings (20 hrs/wk)",
  "Weekends + Evenings (15 hrs/wk)",
  "Full 36-hour hackathon sprint",
  "Evenings after 6 PM",
  "Flexible full-weekend",
  "Night owl + Full weekend",
];

export const DISALLOWED_PINS = new Set(["1234", "123456", "0000", "000000"]);

export const MAX_TAG_ITEMS = 20;
export const MAX_TAG_LENGTH = 40;
export const MAX_BIO_LENGTH = 500;
