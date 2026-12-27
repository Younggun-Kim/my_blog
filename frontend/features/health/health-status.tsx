"use client";

import { useHealth } from "./use-health";

export function HealthStatus() {
  const { data, isPending, isError } = useHealth();

  if (isPending) return <p>확인 중…</p>;
  if (isError) return <p>API에 연결할 수 없습니다.</p>;
  return <p>API 상태: {data.status}</p>;
}
