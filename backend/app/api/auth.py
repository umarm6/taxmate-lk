"""Register, log in, and "who am I"."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select

from app.auth.deps import CurrentUser
from app.auth.schemas import Token, UserCreate, UserRead
from app.auth.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.db import SessionDep
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(body: UserCreate, session: SessionDep):
    email = body.email.lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=email, full_name=body.full_name.strip(),
                hashed_password=hash_password(body.password))
    session.add(user)
    session.commit()
    session.refresh(user)          # reload to get the generated id and created_at
    return user                    # response_model=UserRead drops hashed_password


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    # OAuth2 standard form fields are "username" and "password"; our username is the email
    user = session.exec(select(User).where(User.email == form.username.lower())).first()

    # Always run one hash check, so "no such email" takes as long as "wrong password".
    # Otherwise an attacker could time responses to discover which emails exist.
    hashed = user.hashed_password if user else DUMMY_HASH
    password_ok = verify_password(form.password, hashed)

    if not user or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",     # same message for both cases
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(str(user.id)))


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user
