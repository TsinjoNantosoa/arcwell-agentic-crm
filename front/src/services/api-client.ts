const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
export const USE_MOCK_API = import.meta.env.VITE_USE_MOCK_API !== "false";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public requestId?: string,
  ) {
    super(message);
  }
}

type ErrorEnvelope = {
  error?: { message?: string };
  requestId?: string;
};

const delay = (ms = 450) => new Promise((resolve) => setTimeout(resolve, ms));

export const apiClient = {
  async request<T>(path: string, init?: RequestInit, retried = false): Promise<T> {
    const token = sessionStorage.getItem("arcwell_access_token");
    const isFormData = init?.body instanceof FormData;
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      credentials: "include",
      headers: {
        ...(!isFormData ? { "Content-Type": "application/json" } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
    });

    if (response.status === 401 && !retried && !path.startsWith("/auth/")) {
      const refresh = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });
      if (refresh.ok) {
        const session = (await refresh.json()) as { accessToken: string };
        sessionStorage.setItem("arcwell_access_token", session.accessToken);
        return this.request<T>(path, init, true);
      }
      sessionStorage.removeItem("arcwell_access_token");
    }

    if (!response.ok) {
      const payload = (await response.json().catch(() => ({}))) as ErrorEnvelope;
      throw new ApiError(
        response.status,
        payload.error?.message ?? "The request could not be completed.",
        payload.requestId ?? response.headers.get("x-request-id") ?? undefined,
      );
    }
    if (response.status === 204) return undefined as T;
    return response.json() as Promise<T>;
  },
  mock: delay,
};
