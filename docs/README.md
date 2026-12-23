# my_blog docs

Medium과 같은 블로그 시스템을 만들기 위한 개발 문서.

## 개발 단계

| 단계      | 내용                                        |
| --------- | ------------------------------------------- |
| 1차 (MVP) | 가입, 글 작성·발행, 읽기, 댓글·좋아요, 배포 |
| 2차       | 탐색, 소셜, 계정 편의 기능 등 추가          |

## 기술 스택

| 영역        | 기술                                    |
| ----------- | --------------------------------------- |
| Frontend    | Next.js, Tiptap                         |
| Backend     | FastAPI, SQLAlchemy 2.0, Alembic        |
| Database    | PostgreSQL                              |
| 인증        | JWT                                     |
| 이미지 저장 | Amazon S3 + CloudFront                  |
| 배포        | AWS (ECS Fargate, RDS)                  |

Frontend·Backend 프레임워크, SQLAlchemy, JWT, AWS 배포는 확정이고 나머지는 제안 단계다. 상세는 [03-architecture.md](03-architecture.md) 참고.

## 문서 목록

| 문서                                     | 내용                                  | 상태 |
| ---------------------------------------- | ------------------------------------- | ---- |
| [01-mvp-scope.md](01-mvp-scope.md)       | 목표, 포함·제외 기능, 완료 기준       | 초안 |
| [02-requirements.md](02-requirements.md) | 사용자 흐름, 화면 목록, 기능 요구사항 | 초안 |
| [03-architecture.md](03-architecture.md) | 기술 스택, 시스템 구성, 배포 방식     | 초안 |
| [04-data-model.md](04-data-model.md)     | ERD, 테이블 정의                      | 목차 |
| [05-api-spec.md](05-api-spec.md)         | 엔드포인트, 요청·응답, 에러 규칙      | 목차 |
| [06-roadmap.md](06-roadmap.md)           | 마일스톤, 작업 순서, 2차 후보         | 초안 |

## 작성 규칙

- 위 번호 순서로 작성한다.
- 범위가 바뀌면 `01-mvp-scope.md`를 먼저 고친 뒤 다른 문서에 반영한다.
