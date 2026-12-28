from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.domains.auth.exceptions import EmailAlreadyExistsError
from app.domains.auth.schemas import SignupRequest
from app.models.users import User

# recommended()는 Argon2id를 사용한다
password_hash = PasswordHash.recommended()


def signup(session: Session, body: SignupRequest) -> User:
    try:
        if session.exec(select(User).where(User.email == body.email)).first():
            raise EmailAlreadyExistsError

        user = User(
            email=body.email,
            name=body.name,
            password_hash=password_hash.hash(body.password.get_secret_value()),
        )
        session.add(user)
        session.commit()

        return user
    except IntegrityError as error:
        # 위의 조회 뒤에 같은 이메일이 먼저 저장된 경우
        session.rollback()
        raise EmailAlreadyExistsError from error
