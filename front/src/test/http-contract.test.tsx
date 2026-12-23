import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApprovalCard } from "../components/shared";
import { initialApprovals } from "../data/mock-data";

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.resetModules();
});

async function httpProvider() {
  vi.stubEnv("VITE_USE_MOCK_API", "false");
  vi.resetModules();
  const fetchMock = vi.fn(async (_url: string, _init?: RequestInit) =>
    Promise.resolve(new Response("{}", { status: 200 })),
  );
  vi.stubGlobal("fetch", fetchMock);
  const { dataProvider } = await import("../services/data-provider");
  const { aiApi } = await import("../services/ai.api");
  const path = () => new URL(String(fetchMock.mock.calls.at(-1)![0])).pathname;
  const init = () => fetchMock.mock.calls.at(-1)![1]!;
  return { dataProvider, aiApi, path, init };
}

describe("HTTP contract", () => {
  it("sends decisions to the endpoints the backend exposes", async () => {
    const { dataProvider, path, init } = await httpProvider();
    await dataProvider.resolveApproval("apr-1", "APPROVED");
    expect(path()).toMatch(/\/approvals\/apr-1\/approve$/);
    expect(init().method).toBe("POST");
    await dataProvider.resolveApproval("apr-1", "REJECTED", "Not ready");
    expect(path()).toMatch(/\/approvals\/apr-1\/reject$/);
    expect(JSON.parse(String(init().body))).toEqual({ reason: "Not ready" });
  });

  it("runs the account graph instead of re-reading the stored context", async () => {
    const { aiApi, path, init } = await httpProvider();
    await aiApi.analyze("1");
    expect(path()).toMatch(/\/ai\/accounts\/1\/analyze$/);
    expect(init().method).toBe("POST");
  });

  it("uploads the file itself", async () => {
    const { dataProvider, path, init } = await httpProvider();
    const file = new File(["policy"], "policy.txt", { type: "text/plain" });
    await dataProvider.uploadDocument(file);
    expect(path()).toMatch(/\/knowledge\/documents$/);
    expect((init().body as FormData).get("file")).toBeInstanceOf(File);
  });
});

describe("approval decisions", () => {
  it("keeps the dialog open when the server refuses the decision", async () => {
    const user = userEvent.setup();
    const onResolve = vi.fn().mockRejectedValue(new Error("Refused"));
    render(
      <ApprovalCard approval={initialApprovals[0]!} onResolve={onResolve} />,
    );
    await user.click(
      screen.getByRole("button", { name: /approve & execute/i }),
    );
    const buttons = await screen.findAllByRole("button", {
      name: /approve & execute/i,
    });
    await user.click(buttons.at(-1)!);
    expect(onResolve).toHaveBeenCalledWith("APPROVED", undefined);
    expect(
      screen.getByRole("heading", { name: /approve proposed change/i }),
    ).toBeInTheDocument();
  });

  it("requires a reason before rejecting", async () => {
    const user = userEvent.setup();
    const onResolve = vi.fn();
    render(
      <ApprovalCard approval={initialApprovals[0]!} onResolve={onResolve} />,
    );
    await user.click(screen.getByRole("button", { name: /^reject$/i }));
    const submit = screen.getByRole("button", { name: /reject request/i });
    expect(submit).toBeDisabled();
    await user.type(
      screen.getByPlaceholderText(/reason for rejection/i),
      "Not ready",
    );
    await user.click(submit);
    expect(onResolve).toHaveBeenCalledWith("REJECTED", "Not ready");
  });
});
