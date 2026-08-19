import React, { useEffect } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { AuthProvider, useAuth } from "./services/auth";
import Layout from "./components/Layout";
import Landing from "./pages/Landing";
import { Login, Register } from "./pages/Auth";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import Transactions from "./pages/Transactions";
import Analytics from "./pages/Analytics";
import Forecast from "./pages/Forecast";
import Anomalies from "./pages/Anomalies";
import Risk from "./pages/Risk";
import Simulator from "./pages/Simulator";
import Assistant from "./pages/Assistant";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import ImportPage from "./pages/Import";

function Protected({ children }: { children: React.ReactNode }) {
  const { hasToken, loading } = useAuth();
  const location = useLocation();
  if (loading) {
    return (
      <div className="grid place-items-center h-screen">
        <Loader2 className="animate-spin text-brand-600" size={36} />
      </div>
    );
  }
  if (!hasToken) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return <>{children}</>;
}

function BootstrapRedirect() {
  const { hasToken, loading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  useEffect(() => {
    if (!loading) {
      if (!hasToken) navigate("/landing", { replace: true });
      else navigate("/dashboard", { replace: true });
    }
  }, [hasToken, loading, navigate]);
  return (
    <div className="grid place-items-center h-screen">
      <Loader2 className="animate-spin text-brand-600" size={36} />
    </div>
  );
}

function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<BootstrapRedirect />} />
        <Route path="/landing" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        <Route
          path="/onboarding"
          element={
            <Protected>
              <Onboarding />
            </Protected>
          }
        />

        <Route
          element={
            <Protected>
              <Layout />
            </Protected>
          }
        >
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/transactions" element={<Transactions />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/forecast" element={<Forecast />} />
          <Route path="/anomalies" element={<Anomalies />} />
          <Route path="/risk" element={<Risk />} />
          <Route path="/simulator" element={<Simulator />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/import" element={<ImportPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  );
}

export default App;