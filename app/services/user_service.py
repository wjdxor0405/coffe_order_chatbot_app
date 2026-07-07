# app/services/user_service.py
# 회원(User) 관련 DB 작업을 담당하는 서비스 계층입니다.

from typing import Optional  # 조회 결과가 없을 수 있으므로 Optional을 사용합니다.
from sqlalchemy.orm import Session  # DB 세션 타입 힌트에 사용합니다.
from app.models import User  # 회원 ORM 모델입니다.
from app.schemas import UserCreate  # 회원가입 요청 스키마입니다.
from app.security import hash_password, verify_password  # 비밀번호 해싱/검증 유틸입니다.


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    # 아이디로 회원을 조회합니다. 없으면 None을 반환합니다.
    return db.query(User).filter(User.username == username).first()  # username이 일치하는 첫 회원을 반환합니다.


def create_user(db: Session, user_data: UserCreate) -> User:
    # 회원가입 처리: 새 회원을 DB에 저장합니다.
    new_user = User(  # 저장할 회원 ORM 객체를 만듭니다.
        username=user_data.username,  # 요청에서 받은 아이디를 저장합니다.
        password_hash=hash_password(user_data.password),  # 원문 비밀번호를 해시하여 저장합니다.
        name=user_data.name,  # 요청에서 받은 이름을 저장합니다.
    )
    db.add(new_user)  # 새 회원 객체를 세션에 추가합니다.
    db.commit()  # INSERT 쿼리를 실제 DB에 반영합니다.
    db.refresh(new_user)  # 자동 생성된 id, created_at 값을 객체에 반영합니다.
    return new_user  # 생성된 회원 객체를 반환합니다.


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    # 로그인 인증: 아이디로 회원을 찾고 비밀번호가 맞으면 회원을 반환합니다.
    user = get_user_by_username(db, username)  # 아이디로 회원을 조회합니다.
    if not user:  # 회원이 없으면 인증 실패입니다.
        return None  # None을 반환합니다.
    if not verify_password(password, user.password_hash):  # 비밀번호가 일치하지 않으면 인증 실패입니다.
        return None  # None을 반환합니다.
    return user  # 인증에 성공한 회원 객체를 반환합니다.
