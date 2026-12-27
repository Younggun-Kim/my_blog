# 1차 개발(MVP) 아키텍처

> 상태: 초안 · 기준: [01-mvp-scope.md](01-mvp-scope.md), [02-requirements.md](02-requirements.md)

## 1. 원칙

- 1인 개발이므로 컨테이너 실행(Fargate), DB, 파일 저장은 관리형 서비스를 써서 직접 운영하는 서버를 두지 않는다
- 구성 요소는 필요해질 때 추가한다. 1차에는 Redis, 메시지 큐, 마이크로서비스를 두지 않는다
- 배포 업체에 묶이지 않도록 백엔드는 Docker 이미지로, 파일 저장은 S3 호환 API로 다룬다

## 2. 시스템 구성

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

## 3. 기술 스택

| 영역        | 선택                                           |
| ----------- | ---------------------------------------------- |
| Frontend    | Next.js (App Router), TypeScript, Tailwind CSS |
| 에디터      | Tiptap                                         |
| Backend     | FastAPI, Pydantic, SQLModel, Alembic           |
| Database    | PostgreSQL                                     |
| 인증        | JWT (액세스 토큰 + 리프레시 토큰)              |
| 이미지 저장 | Amazon S3 + CloudFront                         |
| 패키지 관리 | pnpm (Frontend), uv (Backend)                  |
| 린트·테스트 | ESLint, Vitest, Playwright / Ruff, pytest      |
| 배포        | AWS (ECS Fargate, ALB, RDS, ECR)               |
| CI          | GitHub Actions                                 |
| 에러 수집   | Sentry                                         |

각 도구의 버전은 착수 시점의 안정 버전을 사용하고 잠금 파일로 고정한다. 업체의 요금제와 제공 기능(백업 보존 기간 등)은 가입 전에 확인한다.

## 4. 저장소 구조

```text
my_blog/
├── frontend/          # Next.js
├── backend/
│   ├── app/
│   │   ├── api/       # 라우터
│   │   ├── services/  # 업무 로직, 권한 검사
│   │   ├── models/    # SQLModel 테이블 모델
│   │   ├── schemas/   # 요청·응답 스키마
│   │   └── core/      # 설정, 보안, DB 연결
│   ├── alembic/       # DB 마이그레이션
│   └── tests/
├── docs/
└── docker-compose.yml # 로컬 개발용
```

## 5. 주요 설계

### 5.1 인증

**JWT**를 사용하고, 토큰은 `localStorage`가 아닌 쿠키에 담는다.

| 토큰     | 수명                   | 쿠키 범위                              | 서버 저장     |
| -------- | ---------------------- | -------------------------------------- | ------------- |
| 액세스   | 15분                   | `Domain=example.com`                   | 저장하지 않음 |
| 리프레시 | 로그인 시각부터 14일   | `api.example.com`, `Path=/api/v1/auth` | 해시를 DB에   |

- 쿠키 속성은 `HttpOnly`, `Secure`, `SameSite=Lax`다
- 액세스 토큰이 만료되면 브라우저가 리프레시를 요청한다. 리프레시 토큰은 쓸 때마다 교체하고 만료 시각은 늘리지 않는다
- 액세스 토큰에 로그인 ID(`sid`)를 넣고, 인증이 필요한 요청마다 DB에서 폐기 여부를 확인한다. 로그아웃하면 즉시 사용할 수 없다 (AUT-07)
- 서버 렌더링 중에는 토큰을 갱신하지 않는다. 만료됐으면 비로그인 상태로 그리고 브라우저에서 갱신한다
- 비밀번호는 Argon2id로 해시한다

### 5.2 CSRF와 CORS

- CORS는 프론트 도메인만 허용하고 자격 증명 전송을 켠다
- 상태를 바꾸는 요청(POST, PUT, PATCH, DELETE)은 `Origin` 헤더가 허용 목록에 있을 때만 처리한다

### 5.3 로그인 시도 제한

계정과 IP별 실패 횟수를 DB에 기록해 제한한다. 클라이언트 IP는 ALB가 `X-Forwarded-For` 끝에 덧붙인 값만 읽고, FastAPI 태스크는 ALB에서 오는 요청만 받는다.

### 5.4 렌더링

- 홈, 글 상세, 작성자 페이지는 서버에서 렌더링한다
- 에디터, 내 글 관리, 프로필 수정은 클라이언트에서 처리한다
- 1차에는 페이지 캐시를 두지 않는다
- 로그인 쿠키는 서버 렌더링 요청에도 API로 전달한다

### 5.5 본문 저장과 XSS 방어

- 본문은 Tiptap JSON으로 저장한다
- API가 허용한 노드, 서식, 속성인지 검증한다
- 링크는 `http`, `https`, `mailto`만, 이미지 주소는 서비스의 저장소 도메인만 허용한다
- 화면에는 JSON을 변환해 그리며, 사용자가 보낸 HTML 문자열은 저장하거나 삽입하지 않는다

### 5.6 이미지 업로드

1. 브라우저가 API에 파일을 보낸다
2. API가 크기(5MB)와 실제 파일 형식을 검사하고 위치 정보 등 메타데이터를 제거한다
3. API가 S3에 무작위 이름으로 저장하고 CloudFront 주소를 돌려준다

파일이 작으므로 API를 거치는 단순한 방식을 택한다. 사용하지 않게 된 이미지의 정리는 2차에서 다룬다.

## 6. 환경과 배포

| 환경 | 구성                                                     |
| ---- | -------------------------------------------------------- |
| 로컬 | Docker Compose로 PostgreSQL과 S3 호환 저장소(MinIO) 실행 |
| 운영 | ECS Fargate(Next.js, FastAPI), ALB, RDS, S3, CloudFront  |

- 1차에는 스테이징 환경을 두지 않는다
- 설정과 비밀값은 환경 변수로 주입하고 저장소에 커밋하지 않는다
- Frontend와 Backend는 각각 Dockerfile을 두고 별도의 ECS 서비스로 배포한다. Next.js는 `output: 'standalone'`으로 빌드한다
- HTTPS 인증서는 AWS Certificate Manager로 발급해 ALB에 연결한다
- NAT Gateway 비용을 피하기 위해 태스크는 퍼블릭 서브넷에 두고, 보안 그룹으로 ALB에서 오는 요청만 허용한다. RDS는 프라이빗 서브넷에 둔다
- 비밀값은 SSM Parameter Store에 두고 태스크 정의에서 환경 변수로 주입한다
- S3 버킷은 비공개로 두고 CloudFront를 통해서만 읽는다. FastAPI는 태스크 IAM 역할로 접근한다

배포 절차:

1. 작업 브랜치에서 PR을 연다
2. CI가 린트, 타입 검사, 테스트, 빌드를 실행한다
3. CI를 통과한 PR만 `main`에 병합한다 (브랜치 보호 규칙)
4. GitHub Actions가 이미지를 빌드해 ECR에 올린다 (AWS 인증은 OIDC)
5. `alembic upgrade head`를 일회성 ECS 태스크로 실행한다
6. ECS 서비스를 롤링 업데이트한다. 새 태스크가 상태 확인을 통과한 뒤 이전 태스크를 내리고, 실패하면 자동으로 되돌린다

배포 중에는 이전 코드와 새 코드가 함께 동작하므로, DB 변경은 이전 코드와 호환되게 만든다.

### 6.1 실무 권장 구성과의 차이

1차는 비용과 작업량을 줄이기 위해 아래와 같이 단순화한다.

| 항목        | 1차 구성                            | 실무 권장                             | 바꾸는 시점             |
| ----------- | ----------------------------------- | ------------------------------------- | ----------------------- |
| 네트워크    | 태스크를 퍼블릭 서브넷에 배치       | 프라이빗 서브넷 + NAT Gateway         | 실제 사용자를 받기 전   |
| 가용성      | 서비스당 태스크 1개, RDS 단일 AZ    | 태스크 2개 이상을 여러 AZ에, Multi-AZ | 중단이 문제가 될 때     |
| 환경        | 운영만                              | 스테이징과 운영 분리                  | 외부 공개 전            |
| 인프라 관리 | AWS 콘솔에서 구성                   | Terraform 등 코드로 관리              | 구성을 한 번 익힌 뒤    |

## 7. 운영

| 항목      | 방법                                                               |
| --------- | ------------------------------------------------------------------ |
| 에러      | 프론트와 백엔드 모두 Sentry로 수집. 비밀번호, 쿠키는 보내지 않는다 |
| 로그      | 요청 ID를 포함한 구조화 로그를 CloudWatch Logs에 수집              |
| 상태 확인 | `GET /health`                                                      |
| 백업      | RDS 자동 백업, 출시 전에 복원 연습                                 |

## 8. 남은 결정

| 항목   | 내용                                                  |
| ------ | ----------------------------------------------------- |
| 도메인 | 구매할 이름 (문서의 `example.com`은 자리 표시자)      |
| 비용   | 월 예산에 맞춰 Fargate, ALB, RDS 비용과 Sentry 요금제 확인     |
| 리전   | AWS 리전 (서울 `ap-northeast-2` 제안)                 |
