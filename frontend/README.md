# my_blog frontend

my_blog의 웹 화면입니다. 현재는 Next.js 프로젝트를 생성한 상태이며, Next.js, TypeScript, Tailwind CSS, ESLint, pnpm만 설치되어 있습니다. 설계는 [아키텍처 문서](../docs/architecture.md)를 참고하세요.

## 기술 스택

| 영역        | 사용 중                           | 예정                                                  |
| ----------- | --------------------------------- | ----------------------------------------------------- |
| 프레임워크  | Next.js 16 (App Router), React 19 |                                                       |
| 언어        | TypeScript                        |                                                       |
| 스타일·UI   | Tailwind CSS 4                    | shadcn/ui, `@tailwindcss/typography`                  |
| 에디터·본문 |                                   | Tiptap, `@tiptap/static-renderer`                     |
| 데이터·API  | `fetch`                           | TanStack Query, `openapi-typescript`, `openapi-fetch` |
| 폼·검증     |                                   | React Hook Form, Zod                                  |
| 린트·테스트 | ESLint                            | Vitest, Testing Library, Playwright                   |
| 에러 수집   |                                   | Sentry                                                |
| 패키지 관리 | pnpm                              |                                                       |

## 시작하기

아래 명령은 모두 `frontend` 폴더에서 실행합니다.

```bash
pnpm install
```

```bash
pnpm dev
```

http://localhost:3000 에서 확인합니다.

## 빌드와 린트

```bash
pnpm build
```

```bash
pnpm start
```

```bash
pnpm lint
```

## 환경 변수

| 이름                  | 설명                           | 기본값                  |
| --------------------- | ------------------------------ | ----------------------- |
| `NEXT_PUBLIC_API_URL` | API 서버 주소 (빌드할 때 고정) | `http://localhost:8000` |

바꿀 때는 `.env.example`을 `.env.local`로 복사해 수정합니다.

## 폴더 구조

```text
frontend/
├── app/            # 라우팅과 화면 조립
│   ├── (main)/     # 공통 헤더가 있는 화면
│   ├── (auth)/     # 가입, 로그인
│   └── (editor)/   # 글 작성, 수정
├── features/       # 기능별 컴포넌트, API 호출, 훅 (예정)
├── components/     # 기능을 모르는 공통 UI (예정)
├── lib/            # API 클라이언트, 환경 변수
├── e2e/            # Playwright 테스트 (예정)
└── public/         # 정적 파일
```

`(예정)` 폴더는 해당 기능을 만들 때 추가합니다. 의존 방향은 `app` → `features` → `components`, `lib`입니다. 자세한 구조는 [아키텍처 문서](../docs/architecture.md#4-저장소-구조)를 참고하세요.
