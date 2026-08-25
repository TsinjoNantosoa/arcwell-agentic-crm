import { createElement, useMemo, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  Bot,
  Building2,
  CheckSquare,
  ChevronDown,
  ChevronsLeft,
  CircleGauge,
  FileCheck2,
  FileSearch,
  HelpCircle,
  LayoutDashboard,
  Menu,
  Moon,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  Users,
  Workflow,
  X,
  Zap,
  type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";
import { accounts, leads } from "../data/mock-data";
import { can, cn } from "../lib/utils";
import { useApp } from "../app/app-context";
import { Avatar, Button, Dropdown } from "./ui";
import type { Permission } from "../types";

type NavigationItem =
  | {
      section: string;
      label?: never;
      path?: never;
      icon?: never;
      badge?: never;
      permission?: never;
    }
  | {
      section?: never;
      label: string;
      path: string;
      icon: LucideIcon;
      badge?: string;
      permission?: Permission;
    };

const navigation: NavigationItem[] = [
  { label: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
  { section: "Workspace" },
  { label: "Leads", path: "/leads", icon: Users },
  { label: "Accounts", path: "/accounts", icon: Building2 },
  { label: "Opportunities", path: "/opportunities", icon: CircleGauge },
  { label: "Tasks", path: "/tasks", icon: CheckSquare, badge: "8" },
  { section: "Intelligence" },
  { label: "AI Assistant", path: "/ai-assistant", icon: Sparkles },
  {
    label: "Approvals",
    path: "/approvals",
    icon: FileCheck2,
    badge: "3",
    permission: "approval.read" as Permission,
  },
  { label: "Knowledge", path: "/knowledge", icon: FileSearch },
  { label: "Automations", path: "/automations", icon: Workflow },
  { section: "Operations" },
  {
    label: "Audit logs",
    path: "/audit",
    icon: ShieldCheck,
    permission: "audit.read" as Permission,
  },
  { label: "Monitoring", path: "/monitoring", icon: Activity },
  { label: "Settings", path: "/settings", icon: Settings },
];

const pageNames: Record<string, string> = {
  dashboard: "Dashboard",
  leads: "Leads",
  accounts: "Accounts",
  opportunities: "Opportunities",
  tasks: "Tasks",
  "ai-assistant": "AI Assistant",
  approvals: "Approvals",
  knowledge: "Knowledge Base",
  automations: "Automations",
  audit: "Audit Logs",
  monitoring: "Monitoring",
  settings: "Settings",
};

export function AppShell() {
  const { user, logout, setRole, theme, toggleTheme } = useApp();
  const navigate = useNavigate();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(false);
  const [mobile, setMobile] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");
  const title = pageNames[location.pathname.split("/")[1] ?? ""] ?? "Arcwell";
  const results = useMemo(
    () =>
      query.length < 2
        ? []
        : [
            ...leads.map((l) => ({
              name: `${l.firstName} ${l.lastName}`,
              meta: l.company,
              path: `/leads/${l.id}`,
              kind: "Lead",
            })),
            ...accounts.map((a) => ({
              name: a.name,
              meta: a.industry,
              path: `/accounts/${a.id}`,
              kind: "Account",
            })),
          ]
            .filter((i) =>
              (i.name + i.meta).toLowerCase().includes(query.toLowerCase()),
            )
            .slice(0, 6),
    [query],
  );
  if (!user) return null;
  return (
    <div className={cn("app-shell", collapsed && "sidebar-collapsed")}>
      <aside className={cn("sidebar", mobile && "sidebar-mobile-open")}>
        <div className="brand">
          <span>
            <Zap size={19} />
          </span>
          {!collapsed && (
            <div>
              <strong>arcwell</strong>
              <small>REVENUE AI</small>
            </div>
          )}
          <button className="mobile-close" onClick={() => setMobile(false)}>
            <X />
          </button>
        </div>
        <nav>
          {navigation.map((item) =>
            item.section ? (
              <div className="nav-section" key={item.section}>
                {!collapsed && item.section}
              </div>
            ) : (
              (!item.permission || can(user.role, item.permission)) && (
                <NavLink
                  key={item.path}
                  to={item.path!}
                  onClick={() => setMobile(false)}
                  className={({ isActive }) =>
                    cn("nav-item", isActive && "active")
                  }
                  title={collapsed ? item.label : undefined}
                >
                  {item.icon && createElement(item.icon, { size: 18 })}
                  {!collapsed && <span>{item.label}</span>}
                  {!collapsed && item.badge && <b>{item.badge}</b>}
                </NavLink>
              )
            ),
          )}
        </nav>
        <div className="sidebar-bottom">
          {!collapsed && (
            <div className="ai-status">
              <span>
                <Bot size={16} />
              </span>
              <div>
                <strong>AI services</strong>
                <small>
                  <i />
                  All systems operational
                </small>
              </div>
            </div>
          )}
          <button
            className="collapse-button"
            onClick={() => setCollapsed(!collapsed)}
          >
            <ChevronsLeft className={collapsed ? "rotate-180" : ""} />
            {!collapsed && "Collapse sidebar"}
          </button>
        </div>
      </aside>
      {mobile && (
        <button
          className="mobile-overlay"
          onClick={() => setMobile(false)}
          aria-label="Close menu"
        />
      )}
      <main className="main">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu" onClick={() => setMobile(true)}>
              <Menu />
            </button>
            <span className="top-title">{title}</span>
          </div>
          <div className="topbar-actions">
            <button
              className="global-search"
              onClick={() => setSearchOpen(true)}
            >
              <Search />
              <span>Search anything…</span>
              <kbd>⌘ K</kbd>
            </button>
            <Button
              size="sm"
              onClick={() => toast.success("Create menu opened")}
            >
              <Plus />
              Create
            </Button>
            <button
              className="icon-button notification-button"
              onClick={() => toast.info("You have 3 pending approvals")}
            >
              <Bell />
              <i />
            </button>
            <Dropdown.Root>
              <Dropdown.Trigger className="user-trigger">
                <Avatar name={user.name} />
                <div>
                  <strong>{user.name}</strong>
                  <small>{user.role.replace("_", " ")}</small>
                </div>
                <ChevronDown />
              </Dropdown.Trigger>
              <Dropdown.Portal>
                <Dropdown.Content className="dropdown-content" align="end">
                  <div className="dropdown-label">
                    Signed in as
                    <br />
                    <strong>{user.email}</strong>
                  </div>
                  <Dropdown.Separator />
                  <Dropdown.Item onSelect={() => navigate("/settings")}>
                    <Settings />
                    Settings
                  </Dropdown.Item>
                  <Dropdown.Item onSelect={toggleTheme}>
                    {theme === "light" ? <Moon /> : <Sun />}
                    {theme === "light" ? "Dark mode" : "Light mode"}
                  </Dropdown.Item>
                  <Dropdown.Item
                    onSelect={() =>
                      toast.info("Help center is available in the full product")
                    }
                  >
                    <HelpCircle />
                    Help center
                  </Dropdown.Item>
                  <Dropdown.Separator />
                  <div className="role-switch">
                    <small>Demo role</small>
                    {(["ADMIN", "MANAGER", "SALES_REP"] as const).map(
                      (role) => (
                        <button
                          key={role}
                          className={user.role === role ? "selected" : ""}
                          onClick={() => setRole(role)}
                        >
                          {role.replace("_", " ")}
                        </button>
                      ),
                    )}
                  </div>
                  <Dropdown.Separator />
                  <Dropdown.Item
                    className="danger-item"
                    onSelect={() => {
                      logout();
                      navigate("/login");
                    }}
                  >
                    Log out
                  </Dropdown.Item>
                </Dropdown.Content>
              </Dropdown.Portal>
            </Dropdown.Root>
          </div>
        </header>
        <div className="page-content">
          <Outlet />
        </div>
      </main>
      {searchOpen && (
        <div
          className="command-overlay"
          onMouseDown={() => setSearchOpen(false)}
        >
          <div
            className="command-dialog"
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div className="command-input">
              <Search />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search leads and accounts…"
              />
              <button onClick={() => setSearchOpen(false)}>ESC</button>
            </div>
            <div className="command-results">
              {query.length < 2 ? (
                <div className="command-empty">
                  <Search />
                  <p>Search your entire workspace</p>
                  <small>
                    Find leads, accounts, contacts, and opportunities.
                  </small>
                </div>
              ) : results.length ? (
                results.map((result) => (
                  <button
                    key={result.path}
                    onClick={() => {
                      navigate(result.path);
                      setSearchOpen(false);
                      setQuery("");
                    }}
                  >
                    <span className="command-result-icon">
                      {result.kind === "Lead" ? <Users /> : <Building2 />}
                    </span>
                    <span>
                      <strong>{result.name}</strong>
                      <small>{result.meta}</small>
                    </span>
                    <em>{result.kind}</em>
                  </button>
                ))
              ) : (
                <div className="command-empty">
                  <p>No results for “{query}”</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
