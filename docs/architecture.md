# 1차 개발(MVP) 아키텍처

> 상태: 초안 · 기준: [requirements.md](requirements.md)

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

Frontend와 Backend의 라이브러리는 [frontend/README.md](../frontend/README.md#기술-스택), [backend/README.md](../backend/README.md#기술-스택)에 정리한다. Frontend·Backend 프레임워크, SQLModel, JWT, AWS 배포는 확정이고 나머지는 제안 단계다.

| 영역      | 선택                             |
| --------- | -------------------------------- |
| 배포      | AWS (ECS Fargate, ALB, RDS, ECR) |
| 파일 저장 | Amazon S3 + CloudFront           |
| CI        | GitHub Actions                   |
| 에러 수집 | Sentry                           |

1차에 넣지 않는 것:

- **Zustand, Redux:** TanStack Query, `useState`, Context로 충분하다
- **Auth.js (NextAuth):** 인증은 FastAPI가 담당한다
- **Server Actions로 데이터 변경:** 쿠키와 `Origin` 헤더를 Next.js 서버가 다시 전달해야 하고, 토큰 갱신을 할 수 없다

각 도구의 버전은 착수 시점의 안정 버전을 사용하고 잠금 파일로 고정한다. 업체의 요금제와 제공 기능(백업 보존 기간 등)은 가입 전에 확인한다.

## 4. 저장소 구조

백엔드와 프론트엔드 모두 **기능별**로 나눈다. 로드맵이 기능 단위로 진행되므로 한 기능의 코드를 한곳에 모은다. 폴더 구조는 [frontend/README.md](../frontend/README.md#폴더-구조), [backend/README.md](../backend/README.md#폴더-구조)를 참고한다.

### 의존 규칙

- **Frontend:** `app` → `features` → `components`, `lib` 방향으로만 참조한다. 여러 기능이 필요한 화면은 `app`에서 조립한다
- **Backend:** `router`는 HTTP 입출력만 맡고, 업무 로직과 권한 검사는 `service`에 둔다. 도메인마다 `router`, `schemas`, `service` 파일을 둔다. 테이블 모델은 여러 도메인이 함께 쓰므로 `app/models`에 모은다. `core`, `models`, `utils`는 `domains`를 참조하지 않는다
- repository 계층은 두지 않고 `service`가 SQLModel 세션을 사용한다

## 5. 주요 설계

### 5.1 인증

액세스 토큰은 **JWT**, 리프레시 토큰은 무작위 문자열을 사용한다. 웹은 토큰을 `localStorage`가 아닌 쿠키에 담고, 네이티브 앱은 응답 본문으로 받아 Bearer 헤더로 보낸다([앱 인증](#앱-인증)). 저장 방식은 [5.7 데이터 모델](#57-데이터-모델)을 따른다.

| 토큰     | 수명                 | 쿠키 범위                              | 서버 저장     |
| -------- | -------------------- | -------------------------------------- | ------------- |
| 액세스   | 15분                 | `Domain=example.com`                   | 저장하지 않음 |
| 리프레시 | 로그인 시각부터 14일 | `api.example.com`, `Path=/api/v1/auth` | 해시를 DB에   |

표의 쿠키 범위와 아래 항목의 쿠키·브라우저 관련 내용은 웹에 해당한다. 토큰의 수명, 교체, 폐기 규칙은 웹과 앱이 같다.

- 쿠키 속성은 `HttpOnly`, `Secure`, `SameSite=Lax`다
- 데이터 변경 요청은 브라우저에서 FastAPI로 직접 보낸다 (`credentials: "include"`)
- 여러 요청이 동시에 401을 받아도 갱신 요청은 하나만 보낸다. 여러 탭에서 동시에 갱신하는 경우도 처리한다
- 로그인 화면 이동은 클라이언트에서 판단한다. 리프레시 쿠키는 API 도메인에만 전달되므로, Next.js 서버는 액세스 쿠키가 없다는 이유만으로 로그아웃 상태라고 단정할 수 없다
- 액세스 토큰이 만료되면 브라우저가 리프레시를 요청한다. 리프레시 토큰은 쓸 때마다 교체하고 만료 시각은 늘리지 않는다
- 액세스 토큰에 로그인 ID(`sid`)를 넣고, 인증이 필요한 요청마다 DB에서 폐기 여부를 확인한다. 로그아웃하면 즉시 사용할 수 없다 (AUT-07)
- 서버 렌더링 중에는 토큰을 갱신하지 않는다. 만료됐으면 비로그인 상태로 그리고 브라우저에서 갱신한다
- 비밀번호는 Argon2id로 해시한다

#### 앱 인증

앱은 쿠키를 쓰지 않는다. 앱 전용 API는 `/api/v1/auth` 아래에 둔다.

| 요청                | 보내는 값                              | 응답 |
| ------------------- | -------------------------------------- | ---- |
| `POST /app/signup`  | `email`, `password`, `name`            | 토큰 |
| `POST /app/login`   | `email`, `password`                    | 토큰 |
| `POST /app/refresh` | `refresh_token`                        | 토큰 |
| `POST /app/logout`  | `refresh_token`, Bearer 헤더(선택)     | 204  |

- 토큰 응답은 `access_token`, `refresh_token`, `token_type`, `expires_in`, `refresh_expires_at`이다
- `refresh_token`이 `null`이면(동시 갱신) 앱은 저장한 값을 바꾸지 않는다
- 로그인이 필요한 API에는 `Authorization: Bearer <access_token>`을 보낸다. Bearer 헤더가 있으면 쿠키는 보지 않는다
- 로그인 시도 제한은 웹과 함께 적용한다
- 앱은 토큰을 iOS Keychain, Android Keystore로 보호하는 저장소에 둔다

### 5.2 CSRF와 CORS

- CORS는 프론트 도메인만 허용하고 자격 증명 전송을 켠다
- 상태를 바꾸는 요청(POST, PUT, PATCH, DELETE)은 `Origin` 헤더가 허용 목록에 있거나 API 자신의 주소(`/docs`)일 때만 처리한다
- 다음 요청은 `Origin`을 검사하지 않는다. 네이티브 앱은 `Origin`을 보내지 않는다
  - `/api/v1/auth/app/` 아래의 요청. 이 API는 쿠키를 읽거나 심지 않아야 한다
  - Bearer 헤더가 있고 쿠키가 없는 요청. 다른 출처의 화면은 CORS 허용 없이 `Authorization` 헤더를 붙일 수 없다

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

### 5.7 데이터 모델

#### 공통 규칙

- 테이블 이름은 복수형, 테이블과 컬럼 이름은 `snake_case`를 사용한다
- PK는 `id`이며 UUIDv7을 사용한다. 앱에서 `uuid.uuid7()`로 생성한다. PostgreSQL 17에는 생성 함수가 없다
- UUIDv7은 대체로 생성 순서로 정렬되고 개수를 추측하기 어렵다. 다만 ID에서 생성 시각을 알 수 있다
- `session_id`처럼 서버가 만드는 다른 UUID도 UUIDv7을 사용한다. 리프레시 토큰 값에는 사용하지 않는다
- 시각은 `timestamptz`로 만들고 UTC로 저장한다. 시각 컬럼 이름은 `_at`으로 끝낸다
- 컬럼은 표에 `NULL 가능`으로 적은 경우가 아니면 `NOT NULL`이다

#### users

| 컬럼                | 타입           | 제약·설명                                    |
| ------------------- | -------------- | -------------------------------------------- |
| `id`                | `uuid`         | PK                                           |
| `email`             | `varchar(254)` | `UNIQUE`. 소문자로 바꿔 저장한다 (AUT-01)    |
| `password_hash`     | `text`         | Argon2id 해시                                |
| `name`              | `varchar(30)`  | 1자 이상. 중복 허용 (AUT-03)                 |
| `bio`               | `varchar(160)` | 기본값은 빈 문자열                           |
| `profile_image_key` | `text`         | NULL 가능. 전체 URL이 아닌 저장소의 키       |
| `created_at`        | `timestamptz`  |                                              |
| `updated_at`        | `timestamptz`  |                                              |

- 가입과 로그인 모두 이메일을 소문자로 바꾼 뒤 처리한다
- 비밀번호 길이(AUT-02)는 해시하기 전에 API에서 검사한다

#### refresh_tokens

토큰 하나가 한 행이다. 한 번의 로그인에서 교체된 토큰들은 같은 `session_id`를 가진다.

| 컬럼         | 타입          | 제약·설명                                  |
| ------------ | ------------- | ------------------------------------------ |
| `id`         | `uuid`        | PK                                         |
| `user_id`    | `uuid`        | FK `users.id`, `ON DELETE CASCADE`         |
| `session_id` | `uuid`        | 로그인 ID. 액세스 토큰의 `sid`             |
| `token_hash` | `char(64)`    | `UNIQUE`. 토큰의 SHA-256 (16진수)          |
| `expires_at` | `timestamptz` | 로그인 시각 + 14일. 교체해도 그대로 복사   |
| `rotated_at` | `timestamptz` | NULL 가능. 새 토큰으로 교체한 시각         |
| `revoked_at` | `timestamptz` | NULL 가능. 폐기한 시각                     |
| `created_at` | `timestamptz` |                                            |

인덱스: `session_id`, `user_id`

- 리프레시 토큰은 JWT가 아닌 무작위 문자열(32바이트 이상)이다. 긴 무작위 값이므로 SHA-256으로 해시하고, 해시로 바로 조회한다
- **갱신:** 만료되거나 폐기된 토큰은 거부한다. `rotated_at`이 없으면 값을 채우고 새 행을 만든다. 동시 요청이 함께 교체하지 않도록 행을 잠그고 처리한다
- **동시 갱신:** 교체하고 10초 안에 같은 토큰이 다시 오면 액세스 토큰만 발급하고 리프레시 토큰은 바꾸지 않는다 (웹은 쿠키를 그대로 두고, 앱에는 `null`을 보낸다)
- **재사용:** 10초가 지난 뒤 다시 오면 탈취로 보고 같은 `session_id`를 모두 폐기한다
- **로그아웃:** 같은 `session_id`의 모든 행에 `revoked_at`을 채운다
- **인증 확인:** 액세스 토큰의 `sid`로 조회해 폐기된 행이 있거나 행이 없으면 거부한다
- **정리:** 로그인할 때 해당 사용자의 만료된 행을 삭제한다

#### login_attempts

실패한 로그인만 기록한다. 가입하지 않은 이메일의 실패도 남겨야 하므로 `users`를 참조하지 않는다.

| 컬럼           | 타입           | 제약·설명                       |
| -------------- | -------------- | ------------------------------- |
| `id`           | `uuid`         | PK                              |
| `email`        | `varchar(254)` | 소문자로 바꿔 저장한다          |
| `ip`           | `inet`         | 클라이언트 IP (5.3 참고)        |
| `attempted_at` | `timestamptz`  |                                 |

인덱스: (`email`, `attempted_at`), (`ip`, `attempted_at`)

- 최근 15분의 실패가 같은 이메일로 5회, 같은 IP에서 20회에 이르면 비밀번호를 확인하지 않고 `429`로 거부한다. 거부한 요청은 기록하지 않는다
- 로그인에 성공하면 해당 이메일의 기록을 삭제한다
- 로그인할 때 15분이 지난 기록을 삭제한다. 별도 배치는 두지 않는다
- 남이 일부러 틀려 계정의 로그인을 막을 수 있다. 1차에서는 15분 뒤 풀리는 것으로 감수한다

#### 관계도

```mermaid
erDiagram
    users ||--o{ refresh_tokens : "로그인"
    users {
        uuid id PK
        varchar email UK
        text password_hash
        varchar name
        varchar bio
        text profile_image_key
        timestamptz created_at
        timestamptz updated_at
    }
    refresh_tokens {
        uuid id PK
        uuid user_id FK
        uuid session_id
        char token_hash UK
        timestamptz expires_at
        timestamptz rotated_at
        timestamptz revoked_at
        timestamptz created_at
    }
    login_attempts {
        uuid id PK
        varchar email
        inet ip
        timestamptz attempted_at
    }
```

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

| 항목        | 1차 구성                         | 실무 권장                             | 바꾸는 시점           |
| ----------- | -------------------------------- | ------------------------------------- | --------------------- |
| 네트워크    | 태스크를 퍼블릭 서브넷에 배치    | 프라이빗 서브넷 + NAT Gateway         | 실제 사용자를 받기 전 |
| 가용성      | 서비스당 태스크 1개, RDS 단일 AZ | 태스크 2개 이상을 여러 AZ에, Multi-AZ | 중단이 문제가 될 때   |
| 환경        | 운영만                           | 스테이징과 운영 분리                  | 외부 공개 전          |
| 인프라 관리 | AWS 콘솔에서 구성                | Terraform 등 코드로 관리              | 구성을 한 번 익힌 뒤  |

## 7. 운영

| 항목      | 방법                                                               |
| --------- | ------------------------------------------------------------------ |
| 에러      | 프론트와 백엔드 모두 Sentry로 수집. 비밀번호, 쿠키는 보내지 않는다 |
| 로그      | 요청 ID를 포함한 구조화 로그를 CloudWatch Logs에 수집              |
| 상태 확인 | `GET /health`                                                      |
| 백업      | RDS 자동 백업, 출시 전에 복원 연습                                 |

## 8. 남은 결정

| 항목   | 내용                                                       |
| ------ | ---------------------------------------------------------- |
| 도메인 | 구매할 이름 (문서의 `example.com`은 자리 표시자)           |
| 비용   | 월 예산에 맞춰 Fargate, ALB, RDS 비용과 Sentry 요금제 확인 |
| 리전   | AWS 리전 (서울 `ap-northeast-2` 제안)                      |

## 9. 기술적 의사결정

### 인증: 웹은 쿠키, 앱은 Bearer 토큰에 담는 JWT

- **문제:** `localStorage`의 토큰은 XSS에 노출되기 쉽고, 순수 JWT는 로그아웃해도 만료 전까지 유효합니다.
- **선택:** `HttpOnly`·`Secure`·`SameSite=Lax` 쿠키를 사용하고, 리프레시 토큰은 사용할 때마다 교체합니다. 인증 요청마다 DB에서 로그인 폐기 여부를 확인합니다.
- **감수한 점:** 요청마다 DB 조회가 발생하며, CSRF 방어(`Origin` 헤더 검사)가 필요합니다.
- **앱:** 네이티브 앱은 `Origin`을 보내지 않고 안전한 저장소를 직접 쓸 수 있어, 앱 전용 API에서 토큰을 본문으로 주고받습니다. 로그인 API가 두 벌이 되고, CSRF 검사의 예외를 관리해야 합니다.

### 본문: HTML 대신 JSON 저장

- **문제:** 사용자가 작성한 HTML을 그대로 저장하면 XSS 위험이 있습니다.
- **선택:** Tiptap JSON으로 저장하고, API에서 허용한 노드·서식·속성과 링크 형식만 통과시킵니다.
- **감수한 점:** 서버에 검증 규칙이 필요하고, 화면에 그릴 때 JSON 변환을 거칩니다.

### 배포: 단순하게 시작하고 전환 시점을 명시

- **문제:** 1인 개발이라 비용과 운영 부담을 줄여야 합니다.
- **선택:** ECS Fargate와 관리형 DB·저장소를 사용합니다. NAT Gateway 없이 태스크를 퍼블릭 서브넷에 두고, 보안 그룹으로 ALB 요청만 허용합니다.
- **감수한 점:** 서비스당 태스크 1개, RDS 단일 AZ라 가용성이 낮습니다. 실무 권장 구성으로 바꿀 시점은 [아키텍처 문서](#61-실무-권장-구성과의-차이)에 정리했습니다.
