import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { AppProvider } from "../app/app-context";
import { ApprovalCard } from "../components/shared";
import { initialApprovals } from "../data/mock-data";
import { can } from "../lib/utils";
import { LoginPage } from "../pages/auth-pages";
import { AccountDetailPage, LeadsPage } from "../pages/crm-pages";
import { AutomationsPage, KnowledgePage } from "../pages/intelligence-pages";

function Providers({ children }: { children: React.ReactNode }) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return (
    <QueryClientProvider client={client}>
      <AppProvider>{children}</AppProvider>
    </QueryClientProvider>
  );
}

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

afterEach(() => cleanup());

describe("authentication", () => {
  it("renders the login form", () => {
    render(
      <Providers>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </Providers>,
    );
    expect(
      screen.getByRole("heading", { name: /welcome back/i }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/work email/i)).toHaveValue(
      "manager@arcwell.demo",
    );
  });

  it("blocks an invalid login", async () => {
    const user = userEvent.setup();
    render(
      <Providers>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </Providers>,
    );
    const email = screen.getByLabelText(/work email/i);
    await user.clear(email);
    await user.type(email, "invalid");
    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText(/valid work email/i)).toBeInTheDocument();
  });
});

describe("CRM", () => {
  it("renders and filters lead data", async () => {
    const user = userEvent.setup();
    render(
      <Providers>
        <MemoryRouter>
          <LeadsPage />
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("John Smith")).toBeInTheDocument();
    await user.type(screen.getByPlaceholderText("Search leads…"), "Northstar");
    expect(screen.getByText("Maya Patel")).toBeInTheDocument();
    expect(screen.queryByText("John Smith")).not.toBeInTheDocument();
  });

  it("renders the grounded AI account summary", async () => {
    render(
      <Providers>
        <MemoryRouter initialEntries={["/accounts/1"]}>
          <Routes>
            <Route
              path="/accounts/:accountId"
              element={<AccountDetailPage />}
            />
          </Routes>
        </MemoryRouter>
      </Providers>,
    );
    expect(await screen.findByText("AI Sales Assistant")).toBeInTheDocument();
    expect(
      screen.getByText(/confirmed an active business need/i),
    ).toBeInTheDocument();
    expect(screen.getAllByText("91%").length).toBeGreaterThan(0);
  });
});

describe("controlled actions", () => {
  it("requires confirmation before approval", async () => {
    const user = userEvent.setup();
    render(
      <ApprovalCard
        approval={initialApprovals[0]!}
        onResolve={() => undefined}
      />,
    );
    await user.click(
      screen.getByRole("button", { name: /approve & execute/i }),
    );
    expect(
      screen.getByRole("heading", { name: /approve proposed change/i }),
    ).toBeInTheDocument();
  });

  it("hides privileged capabilities from a sales representative", () => {
    expect(can("SALES_REP", "approval.approve")).toBe(false);
    expect(can("SALES_REP", "admin.settings")).toBe(false);
    expect(can("MANAGER", "approval.approve")).toBe(true);
  });

  it("renders automation status and execution telemetry", async () => {
    render(
      <Providers>
        <MemoryRouter>
          <AutomationsPage />
        </MemoryRouter>
      </Providers>,
    );
    const workflow = (
      await screen.findByText("New Lead Qualification")
    ).closest("section");
    expect(workflow).not.toBeNull();
    expect(within(workflow!).getByText("98.7%")).toBeInTheDocument();
    expect(within(workflow!).getByText("Active")).toBeInTheDocument();
  });

  it("accepts a valid knowledge document for ingestion", async () => {
    localStorage.setItem(
      "arcwell_user",
      JSON.stringify({
        id: "usr-1",
        name: "Sarah Jones",
        email: "sarah@arcwell.ai",
        role: "MANAGER",
      }),
    );
    const user = userEvent.setup();
    render(
      <Providers>
        <KnowledgePage />
      </Providers>,
    );
    await user.click(screen.getByRole("button", { name: /upload document/i }));
    const input = document.querySelector(
      'input[type="file"]',
    ) as HTMLInputElement;
    await user.upload(
      input,
      new File(["policy"], "New Policy.txt", { type: "text/plain" }),
    );
    expect(screen.getByText("New Policy.txt")).toBeInTheDocument();
    expect(screen.getAllByText("Processing").length).toBeGreaterThan(0);
  });
});
