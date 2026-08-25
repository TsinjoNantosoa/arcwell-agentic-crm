import { Navigate, Outlet, createBrowserRouter } from "react-router-dom";
import { lazy } from "react";
import { useApp } from "./app-context";
import { AppShell } from "../components/app-shell";
import { LoginPage, NotFoundPage, UnauthorizedPage } from "../pages/auth-pages";
import { can } from "../lib/utils";
import type { Permission } from "../types";

const DashboardPage = lazy(() =>
  import("../pages/dashboard-page").then((module) => ({
    default: module.DashboardPage,
  })),
);
const lazyCrm = <K extends keyof typeof import("../pages/crm-pages")>(
  name: K,
) =>
  lazy(() =>
    import("../pages/crm-pages").then((module) => ({ default: module[name] })),
  );
const lazyIntelligence = <
  K extends keyof typeof import("../pages/intelligence-pages"),
>(
  name: K,
) =>
  lazy(() =>
    import("../pages/intelligence-pages").then((module) => ({
      default: module[name],
    })),
  );
const LeadsPage = lazyCrm("LeadsPage");
const LeadDetailPage = lazyCrm("LeadDetailPage");
const AccountsPage = lazyCrm("AccountsPage");
const AccountDetailPage = lazyCrm("AccountDetailPage");
const OpportunitiesPage = lazyCrm("OpportunitiesPage");
const TasksPage = lazyCrm("TasksPage");
const AIAssistantPage = lazyIntelligence("AIAssistantPage");
const ApprovalsPage = lazyIntelligence("ApprovalsPage");
const AuditPage = lazyIntelligence("AuditPage");
const AutomationDetailPage = lazyIntelligence("AutomationDetailPage");
const AutomationRunPage = lazyIntelligence("AutomationRunPage");
const AutomationsPage = lazyIntelligence("AutomationsPage");
const KnowledgePage = lazyIntelligence("KnowledgePage");
const MonitoringPage = lazyIntelligence("MonitoringPage");
const SettingsPage = lazyIntelligence("SettingsPage");

function ProtectedRoute() {
  const { user } = useApp();
  return user ? <Outlet /> : <Navigate to="/login" replace />;
}
function PermissionRoute({ permission }: { permission: Permission }) {
  const { user } = useApp();
  return user && can(user.role, permission) ? (
    <Outlet />
  ) : (
    <Navigate to="/403" replace />
  );
}

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    path: "/",
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/dashboard" replace /> },
          { path: "dashboard", element: <DashboardPage /> },
          { path: "leads", element: <LeadsPage /> },
          { path: "leads/:leadId", element: <LeadDetailPage /> },
          { path: "accounts", element: <AccountsPage /> },
          { path: "accounts/:accountId", element: <AccountDetailPage /> },
          { path: "opportunities", element: <OpportunitiesPage /> },
          {
            path: "opportunities/:opportunityId",
            element: <OpportunitiesPage />,
          },
          { path: "tasks", element: <TasksPage /> },
          { path: "ai-assistant", element: <AIAssistantPage /> },
          {
            path: "approvals",
            element: <PermissionRoute permission="approval.read" />,
            children: [{ index: true, element: <ApprovalsPage /> }],
          },
          { path: "knowledge", element: <KnowledgePage /> },
          { path: "automations", element: <AutomationsPage /> },
          {
            path: "automations/:automationId",
            element: <AutomationDetailPage />,
          },
          { path: "automations/runs/:runId", element: <AutomationRunPage /> },
          {
            path: "audit",
            element: <PermissionRoute permission="audit.read" />,
            children: [{ index: true, element: <AuditPage /> }],
          },
          { path: "monitoring", element: <MonitoringPage /> },
          { path: "settings", element: <SettingsPage /> },
        ],
      },
    ],
  },
  { path: "/403", element: <UnauthorizedPage /> },
  { path: "*", element: <NotFoundPage /> },
]);
