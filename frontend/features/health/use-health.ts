import { queryOptions, useQuery } from "@tanstack/react-query";

import { clientFetch } from "@/lib/api/client";

type Health = { status: string };

export const healthQueryOptions = queryOptions({
  queryKey: ["health"],
  queryFn: ({ signal }) => clientFetch<Health>("/health", { signal }),
});

export function useHealth() {
  return useQuery(healthQueryOptions);
}
