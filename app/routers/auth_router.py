"""
ROUTER: /auth
-------------
HTTP-слой — маршрутизация запросов к AuthController.
Роутер ничего не считает, только принимает и отдаёт.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.base import get_db
from app.models.user import User
from app.views.auth_schemas import (
    UserRegisterRequest, UserLoginRequest, UserUpdateRequest, ChangePasswordRequest,
    TokenResponse, UserResponse, MessageResponse,
)
from app.controllers.auth_controller import AuthController
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    """Регистрация нового пользователя. Возвращает JWT-токен."""
    return AuthController.register(payload, db)


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    """Логин по email + паролю. Возвращает JWT-токен."""
    return AuthController.login(payload, db)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Профиль текущего авторизованного пользователя."""
    return AuthController.get_me(current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Обновить имя/телефон текущего пользователя."""
    return AuthController.update_me(payload, current_user, db)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Смена пароля (требуется текущий пароль)."""
    return AuthController.change_password(payload, current_user, db)
