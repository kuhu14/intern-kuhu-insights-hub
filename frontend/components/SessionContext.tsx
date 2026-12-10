"use client";

import { createContext, useContext } from "react";
import type { Me, Permission } from "@/lib/api";

/** The logged-in user and their permissions; null until loaded. */
export const SessionContext = createContext<Me | null>(null);

export function useSession(): Me | null {
  return useContext(SessionContext);
}

/**
 * Whether to show a link or button. This is only for a tidy UI: the API
 * checks the permission again on every request.
 */
export function hasPermission(
  session: Me | null,
  permission: Permission,
): boolean {
  return session?.permissions.includes(permission) ?? false;
}
