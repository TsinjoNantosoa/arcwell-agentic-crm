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

const delay = (ms = 450) => new Promise((resolve) => setTimeout(resolve, ms));

export const apiClient = {
  async request<T>(path: string, init?: RequestInit): Promise<T> {
    const token = sessionStorage.getItem("arcwell_access_token");
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...init?.headers,
      },
    });
    if (!response.ok)
      throw new ApiError(
        response.status,
        "The request could not be completed.",
        response.headers.get("x-request-id") ?? undefined,
      );
    return response.json() as Promise<T>;
  },
  mock: delay,
};
