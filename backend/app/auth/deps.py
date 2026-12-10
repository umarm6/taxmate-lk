"""`get_current_user` — FastAPI's version of Laravel's `auth` middleware.

Add `user: CurrentUser` to any endpoint and it becomes login-only.
"""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.auth.security import decode_token
from app.db import SessionDep
from app.models.user import User

# Reads "Authorization: Bearer <token>" and powers the Authorize button in /docs
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = int(decode_token(token))
    except (jwt.InvalidTokenError, ValueError):     # bad/expired token, or non-numeric sub
        raise credentials_error

    user = session.get(User, user_id)
    if user is None:                                # e.g. account deleted after login
        raise credentials_error
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
