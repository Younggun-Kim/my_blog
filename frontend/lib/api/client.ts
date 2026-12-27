import { type ApiPath, request } from "./request";

// 브라우저용. 토큰 갱신은 M1에서 여기에 추가한다
export function clientFetch<T>(path: ApiPath, init?: RequestInit): Promise<T> {
  return request<T>(path, { ...init, credentials: "include" });
}
