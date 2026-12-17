const API_BASE_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

export const AUTH_STORAGE_KEY = "teamup_auth";

let unauthorizedHandler = null;

export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

export function readStoredAuth() {
  try {
    const raw = window.localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw) return { token: null, user: null };
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed.token !== "string" || !parsed.user) {
      return { token: null, user: null };
    }
    return { token: parsed.token, user: parsed.user };
  } catch {
    return { token: null, user: null };
  }
}

export function clearStoredAuth() {
  try {
    window.localStorage.removeItem(AUTH_STORAGE_KEY);
  } catch {
    // Ignore storage errors in restricted browsing modes.
  }
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function extractErrorMessage(data, status) {
  if (data && typeof data.detail === "string" && data.detail.trim()) {
    return data.detail;
  }
  if (data && Array.isArray(data.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  if (status >= 500) {
    return "Something went wrong on our server. Please try again in a moment.";
  }
  return `Request failed with status ${status}`;
}

/**
 * Fetch wrapper that attaches JSON headers, Bearer JWT when logged in,
 * normalizes backend {"detail": "..."} errors, and handles protected 401 redirects.
 */
export async function apiFetch(path, { method = "GET", body, token, auth = false } = {}) {
  const storedToken = token ?? readStoredAuth().token;
  const headers = {};

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  // Only attach Bearer auth when a token exists (or the route explicitly requires auth).
  if (storedToken) {
    headers.Authorization = `Bearer ${storedToken}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, "Could not reach the TeamUp server. Check that the backend is running.");
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const isProtectedCall = auth || (Boolean(storedToken) && !path.startsWith("/auth/"));
    if (response.status === 401 && isProtectedCall) {
      clearStoredAuth();
      if (unauthorizedHandler) {
        unauthorizedHandler();
      } else if (typeof window !== "undefined") {
        window.location.assign("/login");
      }
    }
    throw new ApiError(response.status, extractErrorMessage(data, response.status));
  }

  return data;
}
