# my_blog frontend

my_blog의 웹 화면입니다. 현재는 Next.js 프로젝트를 생성한 상태이며, Next.js, TypeScript, Tailwind CSS, ESLint, pnpm만 설치되어 있습니다. 아래 기술 스택의 나머지는 사용할 예정입니다.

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

기준 문서: [요구사항](../docs/02-requirements.md), [아키텍처](../docs/03-architecture.md)

## 기술 스택

### 기본 (아키텍처 문서 기준)

| 영역        | 기술                            |
| ----------- | ------------------------------- |
| 프레임워크  | Next.js (App Router)            |
| 언어        | TypeScript                      |
| 스타일      | Tailwind CSS                    |
| 에디터      | Tiptap                          |
| 패키지 관리 | pnpm                            |
| 린트        | ESLint                          |
| 테스트      | Vitest (단위), Playwright (E2E) |
| 에러 수집   | Sentry                          |

### 추가 (제안)

| 영역              | 기술                                  | 용도                                 |
| ----------------- | ------------------------------------- | ------------------------------------ |
| UI 컴포넌트       | shadcn/ui                             | 메뉴, 다이얼로그, 탭, 토스트         |
| 본문 타이포그래피 | `@tailwindcss/typography`             | 글 상세 본문 스타일                  |
| 서버 렌더링 조회  | 서버 컴포넌트 + `fetch`               | 홈, 글 상세, 작성자 페이지           |
| 클라이언트 데이터 | TanStack Query                        | "더 보기", 댓글, 좋아요, 자동 저장   |
| API 타입          | `openapi-typescript`, `openapi-fetch` | FastAPI의 OpenAPI 스펙에서 타입 생성 |
| 폼·검증           | React Hook Form, Zod                  | 가입, 로그인, 프로필 수정            |
| 본문 렌더링       | `@tiptap/static-renderer`             | 저장한 JSON을 React로 렌더링         |
| 컴포넌트 테스트   | Testing Library                       | Vitest와 함께 사용                   |

### 1차에 넣지 않는 것

| 대상                         | 이유                                                                             |
| ---------------------------- | -------------------------------------------------------------------------------- |
| Zustand, Redux               | TanStack Query, `useState`, Context로 충분                                       |
| Auth.js (NextAuth)           | 인증은 FastAPI가 담당                                                            |
| Server Actions로 데이터 변경 | 쿠키와 `Origin` 헤더를 Next.js 서버가 다시 전달해야 하고, 토큰 갱신을 할 수 없음 |

## 구현 원칙

### 렌더링

- 홈, 글 상세, 작성자 페이지는 서버에서 렌더링하며, 1차에는 페이지 캐시를 두지 않습니다.
- 에디터, 내 글 관리, 프로필 수정은 클라이언트에서 처리합니다.
- 서버 렌더링 조회에는 로그인 쿠키를 API로 전달합니다.

### API 호출과 인증

- 데이터 변경 요청은 브라우저에서 FastAPI로 직접 보냅니다 (`credentials: "include"`).
- 토큰 갱신은 브라우저에서만 합니다. 여러 요청이 동시에 401을 받아도 갱신 요청은 하나만 보냅니다. 여러 탭에서 동시에 갱신하는 경우도 처리해야 합니다.
- 로그인 화면 이동은 클라이언트에서 판단합니다. 리프레시 쿠키는 API 도메인에만 전달되므로, Next.js 서버는 액세스 쿠키가 없다는 이유만으로 로그아웃 상태라고 단정할 수 없습니다.

### 본문 표시

- 사용자가 보낸 HTML 문자열을 삽입하지 않고, Tiptap JSON을 변환해 그립니다.

## 버전

착수 시점의 안정 버전을 사용하고 잠금 파일로 고정합니다.
