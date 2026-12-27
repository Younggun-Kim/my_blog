import "server-only";

import { cookies } from "next/headers";

import { type ApiPath, request } from "./request";

// 서버 렌더링 조회용. 로그인 쿠키를 API로 전달하며, 토큰은 갱신하지 않는다.
// cacheComponents를 켰으므로 호출하는 컴포넌트는 <Suspense> 안에 둔다
export async function serverFetch<T>(path: ApiPath): Promise<T> {
  const cookieHeader = (await cookies()).toString();

  return request<T>(path, { headers: { cookie: cookieHeader } });
}
