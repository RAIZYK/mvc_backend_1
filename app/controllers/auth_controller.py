"""
CONTROLLER: Auth
----------------
Бизнес-логика регистрации, аутентификации и управления профилем.
Не знает ничего про HTTP — только про данные и правила.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.views.auth_schemas import (
    UserRegisterRequest, UserLoginRequest, UserUpdateRequest, ChangePasswordRequest,
    TokenResponse, UserResponse, MessageResponse,
)
from app.utils.security import hash_password, verify_password, create_access_token


class AuthController:

    @staticmethod
    def register(payload: UserRegisterRequest, db: Session) -> TokenResponse:
        """Регистрация нового пользователя."""
        if db.query(User).filter(User.email == payload.email).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email уже зарегистрирован")
        if db.query(User).filter(User.username == payload.username).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username уже занят")
        if payload.phone and db.query(User).filter(User.phone == payload.phone).first():
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Телефон уже зарегистрирован")

        user = User(
            email=payload.email,
            username=payload.username,
            phone=payload.phone,
            full_name=payload.full_name,
            hashed_password=hash_password(payload.password),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        token = create_access_token(data={"sub": str(user.id)})
        return TokenResponse(access_token=token, user=UserResponse.model_validate(user))

    @staticmethod
    def login(payload: UserLoginRequest, db: Session) -> TokenResponse:
        """Логин по email + пароль."""
        user = db.query(User).filter(User.email == payload.email).first()

        if not user or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный email или пароль")
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Аккаунт деактивирован")

        token = create_access_token(data={"sub": str(user.id)})
        return TokenResponse(access_token=token, user=UserResponse.model_validate(user))

    @staticmethod
    def get_me(current_user: User) -> UserResponse:
        """Текущий авторизованный пользователь."""
        return UserResponse.model_validate(current_user)

    @staticmethod
    def update_me(payload: UserUpdateRequest, current_user: User, db: Session) -> UserResponse:
        """Обновление профиля (имя, телефон)."""
        if payload.phone and payload.phone != current_user.phone:
            exists = db.query(User).filter(User.phone == payload.phone, User.id != current_user.id).first()
            if exists:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Телефон уже используется")

        update_data = payload.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(current_user, field, value)

        db.commit()
        db.refresh(current_user)
        return UserResponse.model_validate(current_user)

    @staticmethod
    def change_password(payload: ChangePasswordRequest, current_user: User, db: Session) -> MessageResponse:
        """Смена пароля текущим пользователем."""
        if not verify_password(payload.old_password, current_user.hashed_password):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный текущий пароль")

        current_user.hashed_password = hash_password(payload.new_password)
        db.commit()
        return MessageResponse(message="Пароль успешно изменён")
