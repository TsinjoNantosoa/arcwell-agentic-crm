import { useQueryClient } from "@tanstack/react-query";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import type {
  Approval,
  AuditEvent,
  KnowledgeDocument,
  Role,
  Task,
  User,
} from "../types";
import { dataProvider } from "../services/data-provider";
import { authApi } from "../services/auth.api";
import { USE_MOCK_API } from "../services/api-client";

interface AppContextValue {
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  setRole: (role: Role) => void;
  approvals: Approval[];
  resolveApproval: (
    id: string,
    status: "APPROVED" | "REJECTED",
    reason?: string,
  ) => Promise<void>;
  appTasks: Task[];
  toggleTask: (id: string) => void;
  appDocuments: KnowledgeDocument[];
  refreshApprovals: () => Promise<void>;
  addDocument: (file: File) => Promise<void>;
  removeDocument: (id: string) => void;
  reindexDocument: (id: string) => void;
  appAudit: AuditEvent[];
  theme: "light" | "dark";
  toggleTheme: () => void;
}

const AppContext = createContext<AppContextValue | null>(null);
const storageKey = "arcwell_user";
const INDEXING_POLL_INTERVAL_MS = 2_000;
const INDEXING_POLL_ATTEMPTS = 60;

export function AppProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(() => {
    const stored = localStorage.getItem(storageKey);
    return stored ? (JSON.parse(stored) as User) : null;
  });
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [appTasks, setTasks] = useState<Task[]>([]);
  const [appDocuments, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [appAudit, setAudit] = useState<AuditEvent[]>([]);
  const [theme, setTheme] = useState<"light" | "dark">(
    () =>
      (localStorage.getItem("arcwell_theme") as "light" | "dark") ?? "light",
  );

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("arcwell_theme", theme);
  }, [theme]);
  useEffect(() => {
    if (!user) return;
    void Promise.all([
      dataProvider.getApprovals(),
      dataProvider.getTasks(),
      dataProvider.getKnowledgeDocuments(),
      dataProvider.getAuditEvents(),
    ])
      .then(([nextApprovals, nextTasks, nextDocuments, nextAudit]) => {
        setApprovals(nextApprovals);
        setTasks(nextTasks);
        setDocuments((current) => {
          const optimistic = current.filter(
            (document) => document.createdAt === "Just now",
          );
          return [
            ...optimistic,
            ...nextDocuments.filter(
              (document) => !optimistic.some((item) => item.id === document.id),
            ),
          ];
        });
        setAudit(nextAudit);
      })
      .catch(() => undefined);
  }, [user]);
  const login = async (email: string, password: string) => {
    const nextUser = await authApi.login(email, password);
    setUser(nextUser);
    localStorage.setItem(storageKey, JSON.stringify(nextUser));
    if (USE_MOCK_API)
      sessionStorage.setItem("arcwell_access_token", "mock_access_token");
  };
  const logout = () => {
    void authApi.logout();
    setUser(null);
    localStorage.removeItem(storageKey);
    sessionStorage.removeItem("arcwell_access_token");
  };
  const setRole = (role: Role) =>
    setUser((current) => {
      if (!current) return current;
      const next = { ...current, role };
      localStorage.setItem(storageKey, JSON.stringify(next));
      return next;
    });
  const resolveApproval = async (
    id: string,
    status: "APPROVED" | "REJECTED",
    reason?: string,
  ) => {
    const resolved = await dataProvider.resolveApproval(id, status, reason);
    setApprovals((items) =>
      items.map((item) => (item.id === id ? resolved : item)),
    );
    // The decision may have changed CRM records, so drop every cached read.
    void queryClient.invalidateQueries();
    void dataProvider
      .getAuditEvents()
      .then(setAudit)
      .catch(() => undefined);
  };
  const refreshApprovals = async () =>
    setApprovals(await dataProvider.getApprovals());
  const toggleTask = (id: string) =>
    setTasks((items) =>
      items.map((item) =>
        item.id === id
          ? {
              ...item,
              status: item.status === "COMPLETED" ? "OPEN" : "COMPLETED",
            }
          : item,
      ),
    );
  const trackIndexing = async (id: string) => {
    for (let attempt = 0; attempt < INDEXING_POLL_ATTEMPTS; attempt += 1) {
      await new Promise((resolve) =>
        setTimeout(resolve, INDEXING_POLL_INTERVAL_MS),
      );
      const documents = await dataProvider.getKnowledgeDocuments();
      const current = documents.find((item) => item.id === id);
      if (!current) return;
      if (current.status !== "Processing") {
        setDocuments((items) =>
          items.map((item) => (item.id === id ? current : item)),
        );
        return;
      }
    }
  };
  const addDocument = async (file: File) => {
    const pending: KnowledgeDocument = {
      id: `doc-${Date.now()}`,
      filename: file.name,
      type: file.name.split(".").pop()?.toUpperCase() ?? "FILE",
      size: `${(file.size / 1024 / 1024).toFixed(1)} MB`,
      status: "Processing",
      chunks: 0,
      uploadedBy: user?.name ?? "Current user",
      createdAt: "Just now",
      access: "Sales",
    };
    setDocuments((items) => [pending, ...items]);
    try {
      const created = await dataProvider.uploadDocument(file);
      setDocuments((items) =>
        items.map((item) => (item.id === pending.id ? created : item)),
      );
      if (!USE_MOCK_API) void trackIndexing(created.id).catch(() => undefined);
    } catch (error) {
      setDocuments((items) => items.filter((item) => item.id !== pending.id));
      throw error;
    }
  };
  const removeDocument = (id: string) =>
    setDocuments((items) => items.filter((item) => item.id !== id));
  const reindexDocument = (id: string) =>
    setDocuments((items) =>
      items.map((item) =>
        item.id === id ? { ...item, status: "Processing", chunks: 0 } : item,
      ),
    );
  const value: AppContextValue = {
    user,
    login,
    logout,
    setRole,
    approvals,
    resolveApproval,
    refreshApprovals,
    appTasks,
    toggleTask,
    appDocuments,
    addDocument,
    removeDocument,
    reindexDocument,
    appAudit,
    theme,
    toggleTheme: () =>
      setTheme((value) => (value === "light" ? "dark" : "light")),
  };
  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) throw new Error("useApp must be used inside AppProvider");
  return context;
};
