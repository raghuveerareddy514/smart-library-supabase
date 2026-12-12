"""Auth router: register + login (backend-agnostic via store)."""
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import UserCreate, UserLogin, UserOut, Token
from app.core.security import hash_password, verify_password, create_access_token
from app.core.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db=Depends(get_db)):
    if store.find_one(db, "users", email=payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    user = store.insert(db, "users", {
        "full_name": payload.full_name,
        "email": payload.email,
        "roll_no": payload.roll_no,
        "role": payload.role,
        "phone": payload.phone,
        "hashed_password": hash_password(payload.password),
        "is_active": True,
        "created_at": store.utcnow(),
    })
    return user


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db=Depends(get_db)):
    user = store.find_one(db, "users", email=payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account inactive")
    token = create_access_token(user.id, user.role)
    return Token(access_token=token, role=user.role, user_id=user.id)


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)):
    return user
