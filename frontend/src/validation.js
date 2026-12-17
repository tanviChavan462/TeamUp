import {
  ALLOWED_AVAILABILITIES,
  ALLOWED_ROLES,
  ALLOWED_WORKING_STYLES,
  DISALLOWED_PINS,
  MAX_BIO_LENGTH,
} from "./constants";

const TEN_DIGIT_INDIAN_RE = /^[6-9]\d{9}$/;
const PIN_DIGITS_RE = /^\d{4,6}$/;

export function normalizeIndianPhoneInput(raw) {
  const compact = String(raw || "").replace(/\s+/g, "");
  if (TEN_DIGIT_INDIAN_RE.test(compact)) {
    return `+91${compact}`;
  }
  if (/^\+91[6-9]\d{9}$/.test(compact)) {
    return compact;
  }
  return null;
}

export function validateStep5PhoneDigits(rawDigits) {
  const compact = String(rawDigits || "").replace(/\s+/g, "");
  if (!compact) return "Mobile number is required";
  if (!TEN_DIGIT_INDIAN_RE.test(compact)) {
    return "Enter a valid 10-digit Indian mobile number starting with 6-9";
  }
  return null;
}

export function validateSignupPin(pin) {
  if (!pin) return "PIN is required";
  if (!PIN_DIGITS_RE.test(pin)) {
    return "PIN must be 4 to 6 digits";
  }
  // Matches backend/schemas.py wording so client and server rejections align.
  if (new Set(pin).size === 1 || DISALLOWED_PINS.has(pin)) {
    return "PIN is too weak; avoid repeated digits or trivial sequences like 1234 or 0000";
  }
  return null;
}

export function validateLoginPin(pin) {
  if (!pin) return "PIN is required";
  if (!PIN_DIGITS_RE.test(pin)) {
    return "PIN must be 4 to 6 digits";
  }
  return null;
}

export function validateTrimmedLength(value, label, min, max) {
  const trimmed = String(value || "").trim();
  if (!trimmed) return `${label} is required`;
  if (trimmed.length < min || trimmed.length > max) {
    return `${label} must be between ${min} and ${max} characters`;
  }
  return null;
}

export function validateStep4Fields({ availability, pastHackathons, githubUrl, bio }) {
  const errors = {};
  if (!ALLOWED_AVAILABILITIES.includes(availability)) {
    errors.availability = "Choose your availability";
  }

  const parsedCount = Number(pastHackathons);
  if (
    pastHackathons === "" ||
    !Number.isInteger(parsedCount) ||
    parsedCount < 0 ||
    parsedCount > 100
  ) {
    errors.past_hackathons = "Enter a whole number between 0 and 100";
  }

  const trimmedGithub = String(githubUrl || "").trim();
  if (trimmedGithub) {
    if (!trimmedGithub.startsWith("https://github.com/")) {
      errors.github_url = "GitHub URL must start with https://github.com/";
    } else if (trimmedGithub.length > 255 || /\s/.test(trimmedGithub)) {
      errors.github_url = "Enter a valid GitHub URL under 255 characters";
    }
  }

  const trimmedBio = String(bio || "").trim();
  if (trimmedBio.length > MAX_BIO_LENGTH) {
    errors.bio = `Bio must be at most ${MAX_BIO_LENGTH} characters`;
  }

  return errors;
}

export function isProfileChoicesValid({ roleWanted, workingStyle, availability }) {
  return (
    ALLOWED_ROLES.includes(roleWanted) &&
    ALLOWED_WORKING_STYLES.includes(workingStyle) &&
    ALLOWED_AVAILABILITIES.includes(availability)
  );
}
