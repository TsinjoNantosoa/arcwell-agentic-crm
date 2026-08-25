import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { AppProvider } from "../app/app-context";
import { ApprovalCard } from "../components/shared";
import { enrichedApprovals, mockSnapshot } from "../data/mock-v2";
import { CallDetailPage } from "../features/calls/pages/calls-pages";
import {
  CRMIntegrationPage,
  IntegrationsPage,
} from "../features/integrations/pages/integrations-pages";
import { AccountDetailPage, LeadDetailPage } from "../pages/crm-pages";
import { AutomationRunPage } from "../pages/intelligence-pages";
import { dataProvider } from "../services/data-provider";

function Providers({ children }: { children: React.ReactNode }) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, staleTime: 0 } },
  });
  return (
    <QueryClientProvider client={client}>
      <AppProvider>{children}</AppProvider>
    </QueryClientProvider>
  );
}

describe("V2 integration layer", () => {
  it("renders the CRM integration and explicit data access policy", async () => {
    render(
      <Providers>
        <MemoryRouter initialEntries={["/integrations"]}>
          <IntegrationsPage />
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("Integration Center")).toBeInTheDocument();
    expect(screen.getAllByText("SuiteCRM").length).toBeGreaterThan(0);

    render(
      <Providers>
        <MemoryRouter initialEntries={["/integrations/crm"]}>
          <CRMIntegrationPage />
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("AI Data Access")).toBeInTheDocument();
    expect(screen.getByText("REQUIRES APPROVAL")).toBeInTheDocument();
    expect(screen.getByText("FORBIDDEN")).toBeInTheDocument();
  });

  it("renders an explicit 404 for an unknown account", async () => {
    render(
      <Providers>
        <MemoryRouter initialEntries={["/accounts/does-not-exist"]}>
          <Routes>
            <Route
              path="/accounts/:accountId"
              element={<AccountDetailPage />}
            />
          </Routes>
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("account not found")).toBeInTheDocument();
    expect(screen.queryByText("ACME Corporation")).not.toBeInTheDocument();
  });

  it("renders call analysis, transcript and governed CRM proposals", async () => {
    render(
      <Providers>
        <MemoryRouter initialEntries={["/calls/call-1"]}>
          <Routes>
            <Route path="/calls/:callId" element={<CallDetailPage />} />
          </Routes>
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("Call analysis")).toBeInTheDocument();
    expect(screen.getByText("Sales Quality Score")).toBeInTheDocument();
    expect(screen.getByText("AI Proposed CRM Updates")).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText(/search transcript/i),
    ).toBeInTheDocument();
  });

  it("exposes approval governance and automation retry telemetry", async () => {
    const user = userEvent.setup();
    render(
      <ApprovalCard
        approval={enrichedApprovals[0]!}
        onResolve={() => undefined}
      />,
    );
    expect(screen.getByText("update_lead_proposal")).toBeInTheDocument();
    await user.click(screen.getByText("Policy checks"));
    expect(screen.getByText("Tool is allowlisted")).toBeInTheDocument();

    render(
      <Providers>
        <MemoryRouter initialEntries={["/automations/runs/run_9377"]}>
          <Routes>
            <Route
              path="/automations/runs/:runId"
              element={<AutomationRunPage />}
            />
          </Routes>
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("Retry now")).toBeInTheDocument();
    expect(screen.getByText(/webhook_signature/)).toBeInTheDocument();
    expect(
      screen.getAllByText("HTTP 429 · Provider rate limit").length,
    ).toBeGreaterThan(0);
  });

  it("keeps pages behind provider hooks and supplies credible demo volumes", async () => {
    const [leads, calls, runs, audit] = await Promise.all([
      dataProvider.getLeads(),
      dataProvider.getCalls(),
      dataProvider.getAutomationRuns(),
      dataProvider.getAuditEvents(),
    ]);
    expect(leads).toHaveLength(50);
    expect(calls.length).toBeGreaterThanOrEqual(15);
    expect(runs.length).toBeGreaterThanOrEqual(25);
    expect(audit.length).toBeGreaterThanOrEqual(50);
    expect(mockSnapshot.activities.length).toBeGreaterThanOrEqual(50);

    render(
      <Providers>
        <MemoryRouter initialEntries={["/leads/1"]}>
          <Routes>
            <Route path="/leads/:leadId" element={<LeadDetailPage />} />
          </Routes>
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("Rules")).toBeInTheDocument();
    expect(screen.getByText("AI semantic")).toBeInTheDocument();
  });
});
