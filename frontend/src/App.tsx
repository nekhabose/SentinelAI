import { Routes, Route, Navigate } from "react-router-dom";
import { Layout } from "./components/layout/Layout";
import { Dashboard } from "./pages/Dashboard";
import { Identities } from "./pages/Identities";
import { IdentityDetail } from "./pages/IdentityDetail";
import { AIAgents } from "./pages/AIAgents";
import { Alerts } from "./pages/Alerts";
import { Settings } from "./pages/Settings";

export function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/identities" element={<Identities />} />
        <Route path="/identities/:id" element={<IdentityDetail />} />
        <Route path="/ai-agents" element={<AIAgents />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
