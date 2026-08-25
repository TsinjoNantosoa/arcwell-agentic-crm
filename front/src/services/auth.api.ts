import { apiClient, USE_MOCK_API } from "./api-client";
import type { User } from "../types";
export const authApi = {
  async login(email: string): Promise<User> {
    if (USE_MOCK_API) {
      await apiClient.mock(500);
      return { id: "usr-1", name: "Sarah Jones", email, role: "MANAGER" };
    }
    return apiClient.request<User>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },
};
