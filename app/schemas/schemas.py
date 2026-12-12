"""Pydantic request/response schemas."""
from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# --------------------------------------------------------------------------- #
#  Auth
# --------------------------------------------------------------------------- #
class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=6)
    roll_no: Optional[str] = None
    phone: Optional[str] = None
    role: str = Field("student", pattern="^(student|librarian|admin)$")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: EmailStr
    roll_no: Optional[str] = None
    role: str
    phone: Optional[str] = None
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: int


# --------------------------------------------------------------------------- #
#  Author / Category
# --------------------------------------------------------------------------- #
class AuthorCreate(BaseModel):
    name: str
    bio: Optional[str] = None


class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    bio: Optional[str] = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str] = None


# Association wrappers — Book.authors is List[BookAuthor], so we expose the
# nested .author through a thin schema that reads from the association object.
class BookAuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    author: AuthorOut


class BookCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    category: CategoryOut


class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None


# --------------------------------------------------------------------------- #
#  Book
# --------------------------------------------------------------------------- #
class BookCreate(BaseModel):
    isbn: Optional[str] = None
    title: str
    publisher: Optional[str] = None
    edition: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None                 # comma-separated
    digital_file_key: Optional[str] = None
    location_rack: Optional[str] = None
    cover_image: Optional[str] = None
    total_copies: int = 1
    author_ids: List[int] = []
    category_ids: List[int] = []


class BookUpdate(BaseModel):
    title: Optional[str] = None
    publisher: Optional[str] = None
    edition: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None
    digital_file_key: Optional[str] = None
    location_rack: Optional[str] = None
    cover_image: Optional[str] = None
    author_ids: Optional[List[int]] = None
    category_ids: Optional[List[int]] = None


class BookOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    isbn: Optional[str] = None
    title: str
    publisher: Optional[str] = None
    edition: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None
    digital_file_key: Optional[str] = None
    location_rack: Optional[str] = None
    cover_image: Optional[str] = None
    total_copies: int
    available_copies: int
    avg_rating: float
    authors: List[BookAuthorOut] = []
    categories: List[BookCategoryOut] = []
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------------------------------- #
#  Book copy / QR
# --------------------------------------------------------------------------- #
class BookCopyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    book_id: int
    copy_code: str
    qr_token: str
    status: str


class QRSendPayload(BaseModel):
    """What the client sends after scanning a QR code."""
    qr_token: str
    action: str = Field(..., pattern="^(issue|return)$")


# --------------------------------------------------------------------------- #
#  Issue / Return / Fine
# --------------------------------------------------------------------------- #
class IssueCreate(BaseModel):
    book_id: int
    copy_id: Optional[int] = None


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    book_id: int
    copy_id: Optional[int] = None
    issued_at: datetime
    due_date: date
    returned_at: Optional[datetime] = None
    status: str


class ReturnOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    issue_id: int
    returned_at: datetime
    days_late: int


class FineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    issue_id: Optional[int] = None
    amount: float
    days_late: int
    status: str
    paid_at: Optional[datetime] = None
    created_at: datetime


# --------------------------------------------------------------------------- #
#  Reservation
# --------------------------------------------------------------------------- #
class ReservationCreate(BaseModel):
    book_id: int


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    book_id: int
    reserved_at: datetime
    expires_at: Optional[datetime] = None
    status: str


# --------------------------------------------------------------------------- #
#  Notification / Review
# --------------------------------------------------------------------------- #
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    student_id: int
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime


class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    book_id: int
    student_id: int
    rating: int
    comment: Optional[str] = None
    created_at: datetime


# --------------------------------------------------------------------------- #
#  Generic message
# --------------------------------------------------------------------------- #
class Msg(BaseModel):
    message: str
