# my_blog

> 글을 쓰고 발행하면 누구나 읽을 수 있는 Medium 스타일 블로그 서비스 (1인 개발)

🚧 **현재 상태:** M0 프로젝트 기반 작업 중

아래의 기능과 기술 스택은 **구현 예정인 계획**입니다. 지금 실행되는 것은 Next.js 기본 화면, `GET /health` API, 로컬 DB·저장소입니다.

"쓰기 → 발행 → 읽기 → 반응"의 기본 흐름을 완성하고 실제 운영 환경에 배포하는 것이 목표입니다. 마일스톤별 작업과 완료 조건은 [로드맵](docs/06-roadmap.md)을 참고하세요.

- [ ] **M0** 프로젝트 기반
- [ ] **M1** 계정
- [ ] **M2** 글 작성
- [ ] **M3** 읽기
- [ ] **M4** 반응
- [ ] **M5** 배포와 출시 준비

## 주요 기능 (1차 MVP 예정)

| 영역 | 기능 |
| --- | --- |
| 계정 | 이메일 가입·로그인·로그아웃, 프로필 수정 |
| 글쓰기 | 리치 텍스트 에디터, 이미지 업로드, 임시저장·자동 저장, 발행·수정·삭제 |
| 읽기 | 최신 글 목록, 글 상세, 작성자 페이지, 내 글 관리 |
| 반응 | 댓글 작성·수정·삭제, 좋아요 |

검색, 태그, 팔로우, 소셜 로그인 등은 [2차 후보](docs/06-roadmap.md#3-2차-개발-후보)로 분리했습니다.

## 기술 스택 (계획)

- **Frontend:** Next.js, TypeScript, Tailwind CSS, Tiptap
- **Backend:** FastAPI, SQLModel, Alembic, PostgreSQL
- **배포:** AWS (ECS Fargate, RDS, S3, CloudFront)

## 로컬 실행 방법

### 요구 사항

- Docker (Docker Compose 포함)
- Node.js 24 이상 권장, pnpm (`frontend/package.json`의 `packageManager` 버전)
- [uv](https://docs.astral.sh/uv/) (백엔드 테스트·린트용, Python 3.14는 없으면 uv가 내려받습니다)

### 1. 백엔드, DB, 이미지 저장소 (저장소 루트)

처음 한 번만 환경 변수 파일을 만듭니다.

```bash
cp .env.example .env
```

```bash
docker compose up -d --build
```

FastAPI(`localhost:8000`), PostgreSQL(`localhost:5432`), MinIO(`localhost:9000`, 관리 화면 http://localhost:9001)가 실행됩니다.

- 상태 확인: http://localhost:8000/health
- API 문서: http://localhost:8000/docs
- 로그: `docker compose logs -f backend`

`backend/app`의 코드를 바꾸면 서버가 자동으로 다시 시작합니다. 의존성을 바꿨다면 위 명령을 다시 실행해 이미지를 새로 만듭니다.

테스트, 린트, 환경 변수, 컨테이너 없이 실행하는 방법은 [백엔드 README](backend/README.md)를 참고하세요.

### 2. 프론트엔드 (새 터미널, `frontend` 폴더)

```bash
pnpm install
```

```bash
pnpm dev
```

http://localhost:3000 에서 확인합니다. 빌드와 린트는 [프론트엔드 README](frontend/README.md)를 참고하세요.

### 종료

프론트 개발 서버는 `Ctrl+C`로 끄고, 나머지는 저장소 루트에서 내립니다. 데이터는 볼륨에 남습니다.

```bash
docker compose down
```

## 문서

[개발 문서 목록](docs/README.md)에서 범위, 요구사항, 설계를 볼 수 있습니다. 시스템 구성과 기술적 의사결정은 [아키텍처 문서](docs/03-architecture.md)에 있습니다.
