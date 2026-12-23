# my_blog

> 글을 쓰고 발행하면 누구나 읽을 수 있는 Medium 스타일 블로그 서비스 (1인 개발)

🚧 **현재 상태:** MVP 설계 문서 초안 작성 · 구현 전

이 README의 기능과 구조는 **구현 예정인 설계**입니다.

## 목표

"쓰기 → 발행 → 읽기 → 반응"의 기본 흐름을 완성하고 실제 운영 환경에 배포합니다.

## 주요 기능 (1차 MVP 예정)

| 영역 | 기능 |
| --- | --- |
| 계정 | 이메일 가입·로그인·로그아웃, 프로필 수정 |
| 글쓰기 | 리치 텍스트 에디터, 이미지 업로드, 임시저장·자동 저장, 발행·수정·삭제 |
| 읽기 | 최신 글 목록, 글 상세, 작성자 페이지, 내 글 관리 |
| 반응 | 댓글 작성·수정·삭제, 좋아요 |

검색, 태그, 팔로우, 소셜 로그인 등은 [2차 후보](docs/06-roadmap.md#3-2차-개발-후보)로 분리했습니다.

## 기술 스택 (계획)

| 영역 | 기술 |
| --- | --- |
| Frontend | Next.js (App Router), TypeScript, Tailwind CSS, Tiptap |
| Backend | FastAPI, Pydantic, SQLAlchemy 2.0, Alembic |
| Database | PostgreSQL |
| 인증 | JWT (액세스 + 리프레시 토큰) |
| 인프라 | AWS ECS Fargate, ALB, RDS, ECR, S3, CloudFront |
| 테스트·품질 | Vitest, Playwright, pytest, ESLint, Ruff |
| CI/CD·모니터링 | GitHub Actions, Sentry |

## 아키텍처

```mermaid
flowchart LR
    B[브라우저] -->|HTTPS| L[ALB]
    L -->|example.com| F
    L -->|api.example.com| A
    subgraph ECS[AWS ECS Fargate]
        F[Next.js 서비스]
        A[FastAPI 서비스]
    end
    F -->|서버 렌더링 조회, ALB 경유| L
    A --> D[(RDS PostgreSQL)]
    A -->|업로드| S[(S3)]
    B -->|이미지 조회| C[CloudFront]
    C --> S
```

## 기술적 의사결정

### 인증: 쿠키에 담는 JWT

- **문제:** `localStorage`의 토큰은 XSS에 노출되기 쉽고, 순수 JWT는 로그아웃해도 만료 전까지 유효합니다.
- **선택:** `HttpOnly`·`Secure`·`SameSite=Lax` 쿠키를 사용하고, 리프레시 토큰은 사용할 때마다 교체합니다. 인증 요청마다 DB에서 로그인 폐기 여부를 확인합니다.
- **감수한 점:** 요청마다 DB 조회가 발생하며, CSRF 방어(`Origin` 헤더 검사)가 필요합니다.

### 본문: HTML 대신 JSON 저장

- **문제:** 사용자가 작성한 HTML을 그대로 저장하면 XSS 위험이 있습니다.
- **선택:** Tiptap JSON으로 저장하고, API에서 허용한 노드·서식·속성과 링크 형식만 통과시킵니다.
- **감수한 점:** 서버에 검증 규칙이 필요하고, 화면에 그릴 때 JSON 변환을 거칩니다.

### 배포: 단순하게 시작하고 전환 시점을 명시

- **문제:** 1인 개발이라 비용과 운영 부담을 줄여야 합니다.
- **선택:** ECS Fargate와 관리형 DB·저장소를 사용합니다. NAT Gateway 없이 태스크를 퍼블릭 서브넷에 두고, 보안 그룹으로 ALB 요청만 허용합니다.
- **감수한 점:** 서비스당 태스크 1개, RDS 단일 AZ라 가용성이 낮습니다. 실무 권장 구성으로 바꿀 시점은 [아키텍처 문서](docs/03-architecture.md#61-실무-권장-구성과의-차이)에 정리했습니다.

## 진행 상황

- [ ] **M0** 프로젝트 기반과 배포 연결
- [ ] **M1** 계정
- [ ] **M2** 글 작성
- [ ] **M3** 읽기
- [ ] **M4** 반응
- [ ] **M5** 출시 준비

마일스톤별 작업과 완료 조건은 [로드맵](docs/06-roadmap.md)을 참고하세요.

## 문서

| 문서 | 내용 |
| --- | --- |
| [MVP 범위](docs/01-mvp-scope.md) | 목표, 포함·제외 기능, 완료 기준 |
| [요구사항](docs/02-requirements.md) | 화면 목록, 사용자 흐름, 기능 요구사항 |
| [아키텍처](docs/03-architecture.md) | 시스템 구성, 주요 설계, 배포 방식 |
| [데이터 모델](docs/04-data-model.md) | ERD, 테이블 정의 (작성 예정) |
| [API 명세](docs/05-api-spec.md) | 엔드포인트, 에러 규칙 (작성 예정) |
| [로드맵](docs/06-roadmap.md) | 마일스톤, 2차 후보 |
