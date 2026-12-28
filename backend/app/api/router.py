from fastapi import APIRouter

from app.domains.auth import router as auth_router

# 도메인 라우터는 여기에 include_router로 등록한다
api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router.router)
