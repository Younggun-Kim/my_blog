from fastapi import APIRouter, HTTPException, status

from app.core.db import SessionDepends
from app.domains.auth import service
from app.domains.auth.schemas import SignupRequest, SignUpResponse
from app.models.users import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup", status_code=status.HTTP_201_CREATED, response_model=SignUpResponse
)
def signup(body: SignupRequest, session: SessionDepends) -> User:
    try:
        return service.signup(session, body)
    except service.EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="이미 존재하는 이메일입니다."
        ) from None
