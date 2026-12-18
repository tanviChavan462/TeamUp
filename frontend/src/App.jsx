import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AuthProvider } from "./auth";
import AppLayout from "./components/AppLayout";
import ProtectedRoute from "./components/ProtectedRoute";
import DiscoverPage from "./pages/DiscoverPage";
import HackathonDetailPage from "./pages/HackathonDetailPage";
import HackathonsPage from "./pages/HackathonsPage";
import HomePage from "./pages/HomePage";
import LandingPage from "./pages/LandingPage";
import LoginPage from "./pages/LoginPage";
import OnboardingPage from "./pages/OnboardingPage";
import PlaceholderPage from "./pages/PlaceholderPage";
import ProfilePage from "./pages/ProfilePage";
import TeamSuggestionPage from "./pages/TeamSuggestionPage";

function ProtectedLayout({ children }) {
  return (
    <ProtectedRoute>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/onboarding" element={<OnboardingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/home"
            element={
              <ProtectedLayout>
                <HomePage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/discover"
            element={
              <ProtectedLayout>
                <DiscoverPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/profile"
            element={
              <ProtectedLayout>
                <ProfilePage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/hackathons"
            element={
              <ProtectedLayout>
                <HackathonsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/hackathons/:id"
            element={
              <ProtectedLayout>
                <HackathonDetailPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/hackathons/:id/team"
            element={
              <ProtectedLayout>
                <TeamSuggestionPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/how-it-works"
            element={
              <PlaceholderPage
                title="How matching works"
                message="TeamUp compares your skills, preferred role, working style, and availability with the specific roles each hackathon needs. Full matching arrives next!"
              />
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
