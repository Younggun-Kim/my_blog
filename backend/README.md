# my_blog backend

my_blog의 API 서버입니다. FastAPI로 만들며, 패키지와 가상환경은 [uv](https://docs.astral.sh/uv/)로 관리합니다.

현재는 상태 확인 API(`GET /health`)와 CORS 설정까지 되어 있습니다.

## 기술 스택

| 영역        | 사용 중                                   | 예정                     |
| ----------- | ----------------------------------------- | ------------------------ |
| 프레임워크  | FastAPI, Pydantic                         |                          |
| 언어        | Python 3.14                               |                          |
| DB·ORM      | PostgreSQL 17, SQLModel, Alembic, psycopg |                          |
| 인증        |                                           | JWT, Argon2id            |
| 이미지 저장 |                                           | Amazon S3 (로컬은 MinIO) |
| 린트·테스트 | Ruff, pytest                              |                          |
| 에러 수집   |                                           | Sentry                   |
| 패키지 관리 | uv                                        |                          |

## 컨테이너로 실행

평소에는 저장소 루트에서 DB와 함께 컨테이너로 실행합니다. 방법은 [루트 README](../README.md#로컬-실행-방법)를 참고하세요.

## 내 컴퓨터에서 작업하기

테스트, 린트, 마이그레이션은 내 컴퓨터에서 실행합니다. 아래 명령은 모두 `backend` 폴더에서 실행합니다.

### 준비

- uv (`brew install uv`)
- Python 3.14 (`.python-version`에 지정, 없으면 uv가 내려받습니다)

```bash
uv sync
```

```bash
cp .env.example .env.local
```

### 테스트와 린트

테스트에는 DB가 필요합니다. 루트에서 `docker compose up -d db`로 띄웁니다. 테스트는 개발 DB와 같은 서버에 `<DB 이름>_test`(예: `blog_test`)를 만들어 사용하며, 이 DB의 테이블은 실행할 때마다 새로 만듭니다.

```bash
uv run pytest
```

```bash
uv run ruff check .
```

```bash
uv run ruff format .
```

### DB 모델과 마이그레이션

테이블 모델은 [SQLModel](https://sqlmodel.tiangolo.com/)로 `app/models/<테이블>.py`에 작성하고, 스키마 변경은 Alembic으로 관리합니다. 새 모델 모듈은 `alembic/env.py`에서 import합니다. import하지 않으면 `--autogenerate`가 테이블을 찾지 못합니다.

마이그레이션에는 DB가 필요합니다. 루트의 `.env`를 만든 상태에서 DB를 띄웁니다.

```bash
docker compose up -d db
```

```bash
uv run alembic revision --autogenerate -m "변경 내용"
```

생성된 `alembic/versions/` 파일을 확인한 뒤 적용합니다.

```bash
uv run alembic upgrade head
```

### 컨테이너 없이 서버 실행

컨테이너의 백엔드가 8000번 포트를 쓰고 있다면 먼저 끕니다. DB는 떠 있어야 합니다.

```bash
docker compose stop backend
```

```bash
uv run fastapi dev app/main.py
```

- 상태 확인: http://localhost:8000/health
- API 문서: http://localhost:8000/docs

## 환경 변수

내 컴퓨터에서 실행할 때는 `backend/.env.local` 파일이나 환경 변수로 설정합니다. `.env.local`은 커밋하지 않습니다.

**컨테이너에는 `.env.local`이 적용되지 않습니다.** `DATABASE_URL`은 `docker-compose.yml`이 넣어 주고, `CORS_ORIGINS`는 따로 전달하지 않아 기본값을 씁니다.

| 이름           | 설명                           | 기본값                      |
| -------------- | ------------------------------ | --------------------------- |
| `DATABASE_URL` | DB 접속 주소                   | 없음 (필수)                 |
| `CORS_ORIGINS` | 허용할 프론트 주소 (JSON 배열) | `["http://localhost:3000"]` |

```bash
CORS_ORIGINS=["http://localhost:3000"]
```

## 의존성 관리

`requirements.txt` 대신 `pyproject.toml`과 `uv.lock`을 사용하며, 두 파일 모두 커밋합니다. 의존성을 바꿨다면 컨테이너 이미지를 다시 빌드합니다.

## 폴더 구조

```text
backend/
├── app/
│   ├── main.py        # 앱 진입점, 미들웨어, 라우터 등록
│   ├── models/        # 테이블 모델 (테이블마다 파일 하나)
│   ├── api/           # 라우터 모음, 상태 확인
│   ├── core/          # 설정, DB 연결 등 공통 코드
│   ├── utils/         # 여러 곳에서 쓰는 작은 함수
│   └── domains/       # 기능별 코드: auth, users, posts, images, comments, likes (예정)
├── alembic/           # DB 마이그레이션
├── tests/             # pytest
└── Dockerfile
```

`(예정)` 도메인 폴더는 해당 기능을 만들 때 추가합니다. 자세한 구조는 [아키텍처 문서](../docs/architecture.md#4-저장소-구조)를 참고하세요.
