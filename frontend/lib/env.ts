// NEXT_PUBLIC_ 값은 빌드할 때 번들에 고정된다
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const env = {
  // 형식이 잘못되면 시작할 때 바로 실패한다
  apiUrl: new URL(apiUrl).origin,
};
