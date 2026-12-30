from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health_api
from app.api.router import api_router
from app.core.config import settings
from app.core.csrf import verify_origin

app = FastAPI(title="my_blog API")

# 나중에 추가한 미들웨어가 바깥에 놓인다. 403 응답에도 CORS 헤더가 붙도록 먼저 추가한다
app.middleware("http")(verify_origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_api.router)
app.include_router(api_router)
