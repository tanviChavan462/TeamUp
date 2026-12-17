import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  AUTH_STORAGE_KEY,
  apiFetch,
  clearStoredAuth,
  readStoredAuth,
  setUnauthorizedHandler,
} from "./api";

const AuthContext = createContext(null);

function writeStoredAuth(token, user) {
  try {
    window.localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify({ token, user }));
  } catch {
    // Keep session working in memory even if localStorage is unavailable.
  }
}

export function AuthProvider({ children }) {
  const navigate = useNavigate();
  const [authState, setAuthState] = useState(() => readStoredAuth());

  const saveSession = useCallback((data) => {
    const token = data.access_token;
    const user = data.user;
    writeStoredAuth(token, user);
    setAuthState({ token, user });
  }, []);

  const logout = useCallback(() => {
    clearStoredAuth();
    setAuthState({ token: null, user: null });
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      clearStoredAuth();
      setAuthState({ token: null, user: null });
      navigate("/login", { replace: true });
    });
    return () => setUnauthorizedHandler(null);
  }, [navigate]);

  const login = useCallback(
    async ({ phone, pin }) => {
      // Login payload contains only phone and pin; PIN is never persisted in React state or storage.
      const data = await apiFetch("/auth/login", {
        method: "POST",
        body: { phone, pin },
      });
      saveSession(data);
      return data;
    },
    [saveSession]
  );

  const signup = useCallback(
    async (payload) => {
      const data = await apiFetch("/auth/signup", {
        method: "POST",
        body: payload,
      });
      saveSession(data);
      return data;
    },
    [saveSession]
  );

  const value = useMemo(
    () => ({
      user: authState.user,
      token: authState.token,
      isAuthenticated: Boolean(authState.token && authState.user),
      login,
      signup,
      logout,
    }),
    [authState, login, signup, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
