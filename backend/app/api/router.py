from fastapi import APIRouter

# 도메인 라우터는 여기에 include_router로 등록한다
api_router = APIRouter(prefix="/api/v1")
