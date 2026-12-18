import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";

const UnsavedGuardContext = createContext(null);

export function useUnsavedGuard() {
  return useContext(UnsavedGuardContext);
}

const NAV_ITEMS = [
  { to: "/home", label: "Home" },
  { to: "/hackathons", label: "Hackathons" },
  { to: "/discover", label: "Discover" },
  { to: "/profile", label: "Profile" },
];

export default function AppLayout({ children }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { logout } = useAuth();

  const [menuOpen, setMenuOpen] = useState(false);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [pendingAction, setPendingAction] = useState(null);

  const runWithUnsavedGuard = useCallback(
    (action) => {
      if (hasUnsavedChanges) {
        setPendingAction(() => action);
        return;
      }
      setMenuOpen(false);
      action();
    },
    [hasUnsavedChanges]
  );

  function handleNavClick(event, to) {
    if (location.pathname === to) {
      setMenuOpen(false);
      return;
    }
    if (hasUnsavedChanges) {
      event.preventDefault();
      setPendingAction(() => () => navigate(to));
      return;
    }
    setMenuOpen(false);
  }

  function handleLogout() {
    runWithUnsavedGuard(() => {
      logout();
      navigate("/login", { replace: true });
    });
  }

  const guardValue = useMemo(
    () => ({ hasUnsavedChanges, setHasUnsavedChanges }),
    [hasUnsavedChanges]
  );

  return (
    <UnsavedGuardContext.Provider value={guardValue}>
      <div className="min-h-screen bg-surface-bg text-ink-primary">
        <header className="sticky top-0 z-20 border-b border-slate-200 bg-surface-card/95 backdrop-blur">
          <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 sm:px-6">
            <NavLink
              to="/home"
              onClick={(e) => handleNavClick(e, "/home")}
              className="text-xl font-extrabold tracking-tight text-accent"
            >
              TeamUp
            </NavLink>

            {/* Desktop navigation */}
            <nav aria-label="Main navigation" className="hidden items-center gap-2 sm:flex">
              {NAV_ITEMS.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={(e) => handleNavClick(e, item.to)}
                  className={({ isActive }) =>
                    `rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                      isActive
                        ? "bg-accent-soft text-accent-text"
                        : "text-ink-secondary hover:bg-surface-muted hover:text-ink-primary"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}

              <button
                type="button"
                onClick={handleLogout}
                className="ml-2 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold text-ink-primary transition hover:bg-surface-muted"
              >
                Log out
              </button>
            </nav>

            {/* Mobile menu button */}
            <button
              type="button"
              onClick={() => setMenuOpen((prev) => !prev)}
              aria-expanded={menuOpen}
              aria-controls="mobile-nav-menu"
              aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-ink-primary hover:bg-surface-muted sm:hidden"
            >
              <span>{menuOpen ? "Close" : "Menu"}</span>
            </button>
          </div>

          {menuOpen && (
            <nav
              id="mobile-nav-menu"
              aria-label="Mobile navigation"
              className="border-t border-slate-200 bg-surface-card px-4 py-3 sm:hidden"
            >
              <div className="flex flex-col gap-1.5">
                {NAV_ITEMS.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={(e) => handleNavClick(e, item.to)}
                    className={({ isActive }) =>
                      `rounded-xl px-3.5 py-2.5 text-sm font-semibold transition ${
                        isActive
                          ? "bg-accent-soft text-accent-text"
                          : "text-ink-secondary hover:bg-surface-muted hover:text-ink-primary"
                      }`
                    }
                  >
                    {item.label}
                  </NavLink>
                ))}

                <button
                  type="button"
                  onClick={handleLogout}
                  className="mt-1 rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-left text-sm font-semibold text-ink-primary hover:bg-surface-muted"
                >
                  Log out
                </button>
              </div>
            </nav>
          )}
        </header>

        {pendingAction && (
          <div
            role="alertdialog"
            aria-modal="true"
            aria-label="Unsaved profile changes"
            className="mx-auto mt-4 max-w-5xl px-4 sm:px-6"
          >
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 shadow-sm">
              <p className="font-semibold">You have unsaved profile changes.</p>
              <p className="mt-1">Leaving now will discard edits you haven’t saved yet.</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    const next = pendingAction;
                    setPendingAction(null);
                    setHasUnsavedChanges(false);
                    setMenuOpen(false);
                    next();
                  }}
                  className="rounded-lg bg-amber-800 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-900"
                >
                  Discard &amp; leave
                </button>
                <button
                  type="button"
                  onClick={() => setPendingAction(null)}
                  className="rounded-lg border border-amber-300 bg-white px-3.5 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
                >
                  Stay &amp; keep editing
                </button>
              </div>
            </div>
          </div>
        )}

        <main className="mx-auto w-full max-w-5xl px-4 py-6 sm:px-6 sm:py-8">{children}</main>
      </div>
    </UnsavedGuardContext.Provider>
  );
}
