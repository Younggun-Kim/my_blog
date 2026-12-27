import { env } from "@/lib/env";

export type ApiPath = `/${string}`;

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`API 요청 실패 (${status})`);
    this.name = "ApiError";
  }
}

export async function request<T>(path: ApiPath, init?: RequestInit): Promise<T> {
  const response = await fetch(`${env.apiUrl}${path}`, init);

  if (!response.ok) throw new ApiError(response.status);
  if (response.status === 204) return undefined as T;

  return (await response.json()) as T;
}
