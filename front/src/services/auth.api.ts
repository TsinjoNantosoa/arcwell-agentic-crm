import { apiClient, USE_MOCK_API } from "./api-client";
import type { User } from "../types";
export const authApi = {
  async login(email: string, password = "demo123"): Promise<User> {
    if (USE_MOCK_API) {
      await apiClient.mock(500);
      return { id: "usr-1", name: "Sarah Jones", email, role: "MANAGER" };
    }
    const session = await apiClient.request<{
      user: User;
      accessToken: string;
      expiresIn: number;
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    sessionStorage.setItem("arcwell_access_token", session.accessToken);
    return session.user;
  },
  async logout(): Promise<void> {
    if (!USE_MOCK_API) {
      await apiClient.request<void>("/auth/logout", { method: "POST" });
    }
    sessionStorage.removeItem("arcwell_access_token");
  },
};
