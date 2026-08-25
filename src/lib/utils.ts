import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { Permission, Role } from "../types";

export const cn = (...inputs: ClassValue[]) => twMerge(clsx(inputs));
export const money = (value: number, compact = false) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: compact ? "compact" : "standard",
    maximumFractionDigits: 0,
  }).format(value);
export const scoreLabel = (score: number) =>
  score >= 81
    ? "Very hot"
    : score >= 61
      ? "Hot"
      : score >= 31
        ? "Warm"
        : "Cold";
export const initials = (name: string) =>
  name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

const permissions: Record<Role, Permission[]> = {
  ADMIN: [
    "lead.read",
    "lead.update",
    "approval.read",
    "approval.approve",
    "knowledge.write",
    "audit.read",
    "admin.settings",
  ],
  MANAGER: [
    "lead.read",
    "lead.update",
    "approval.read",
    "approval.approve",
    "knowledge.write",
    "audit.read",
  ],
  SALES_REP: ["lead.read", "lead.update", "approval.read"],
};
export const can = (role: Role, permission: Permission) =>
  permissions[role].includes(permission);
