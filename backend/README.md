# my_blog backend

my_blog의 API 서버입니다. FastAPI로 만들며, 패키지와 가상환경은 [uv](https://docs.astral.sh/uv/)로 관리합니다.

현재는 상태 확인 API(`GET /health`)와 CORS 설정까지 되어 있습니다.

## 요구 사항

- uv (`brew install uv`)
- Python 3.14 (`.python-version`에 지정, 없으면 uv가 내려받습니다)

## 시작하기

저장소 루트에서 DB와 함께 컨테이너로 실행합니다. 루트의 `.env`가 필요합니다([루트 README](../README.md#로컬-실행-방법) 참고).

```bash
docker compose up -d --build
```

`DATABASE_URL`은 `docker-compose.yml`이 컨테이너에 넣어 주며, `.env.local`은 컨테이너에서 사용하지 않습니다.

### 컨테이너 없이 실행

테스트, 린트, 마이그레이션을 내 컴퓨터에서 실행할 때도 아래 준비가 필요합니다. 이 절부터의 명령은 모두 `backend` 폴더에서 실행합니다.

```bash
uv sync
```

`.env.example`을 `.env.local`로 복사합니다.

```bash
cp .env.example .env.local
```

컨테이너의 백엔드가 8000번 포트를 쓰고 있으므로 먼저 `docker compose stop backend`로 끕니다.

```bash
uv run fastapi dev app/main.py
```

- 상태 확인: http://localhost:8000/health
- API 문서: http://localhost:8000/docs

## DB 모델과 마이그레이션

테이블 모델은 [SQLModel](https://sqlmodel.tiangolo.com/)로 `app/models/`에 작성하고, 스키마 변경은 Alembic으로 관리합니다. 아래 명령은 저장소 루트에서 `docker compose up -d db`로 DB를 띄운 뒤 실행합니다.

새 모델 모듈은 `alembic/env.py`에서 import합니다. import하지 않으면 `--autogenerate`가 테이블을 찾지 못합니다.

```bash
uv run alembic revision --autogenerate -m "변경 내용"
```

생성된 `alembic/versions/` 파일을 확인한 뒤 적용합니다.

```bash
uv run alembic upgrade head
```

## 테스트와 린트

```bash
uv run pytest
```

```bash
uv run ruff check .
```

```bash
uv run ruff format .
```

## 환경 변수

`backend/.env.local` 파일이나 환경 변수로 설정합니다. `.env.local`은 커밋하지 않습니다.

| 이름 | 설명 | 기본값 |
| --- | --- | --- |
| `DATABASE_URL` | DB 접속 주소 | 없음 (필수) |
| `CORS_ORIGINS` | 허용할 프론트 주소 (JSON 배열) | `["http://localhost:3000"]` |

```bash
CORS_ORIGINS=["http://localhost:3000"]
```

## 의존성 관리

`requirements.txt` 대신 `pyproject.toml`과 `uv.lock`을 사용합니다. 두 파일 모두 커밋합니다.

```bash
uv add <패키지>
```

```bash
uv add --dev <패키지>
```

```bash
uv remove <패키지>
```

## 폴더 구조

```text
backend/
├── app/
│   ├── main.py        # 앱 진입점, 미들웨어, 라우터 등록
│   ├── api/           # 라우터
│   └── core/          # 설정
├── alembic/           # DB 마이그레이션
├── Dockerfile
└── tests/
```

`services/`, `models/`, `schemas/`는 기능을 추가할 때 만듭니다. 전체 구조는 [아키텍처 문서](../docs/03-architecture.md)를 참고하세요.
