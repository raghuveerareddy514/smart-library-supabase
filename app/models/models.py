"""SQLAlchemy ORM models for the Smart Library."""
from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Date, Float,
    ForeignKey, UniqueConstraint, Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


# --------------------------------------------------------------------------- #
#  Student / Librarian (users)
# --------------------------------------------------------------------------- #
class User(Base):
    """A person who can log in — either a student or a librarian."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    roll_no = Column(String(50), unique=True, index=True, nullable=True)  # students only
    role = Column(String(20), default="student", nullable=False)  # student | librarian | admin
    hashed_password = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    issues = relationship("Issue", back_populates="student")
    reservations = relationship("Reservation", back_populates="student")
    fines = relationship("Fine", back_populates="student")
    notifications = relationship("Notification", back_populates="student", order_by="Notification.created_at.desc()")
    reviews = relationship("Review", back_populates="student")


# --------------------------------------------------------------------------- #
#  Author / Category (lookup tables)
# --------------------------------------------------------------------------- #
class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False, index=True)
    bio = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    books = relationship("BookAuthor", back_populates="author")


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    books = relationship("BookCategory", back_populates="category")


# --------------------------------------------------------------------------- #
#  Book
# --------------------------------------------------------------------------- #
class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    isbn = Column(String(20), unique=True, index=True, nullable=True)
    title = Column(String(300), nullable=False, index=True)
    publisher = Column(String(200), nullable=True)
    edition = Column(String(50), nullable=True)
    description = Column(Text, nullable=True)
    # Smart-search / recommendation features
    tags = Column(Text, nullable=True)            # comma-separated keywords e.g. "ai,machine learning,python"
    digital_file_key = Column(String(500), nullable=True)  # S3 key or local filename for digital books
    location_rack = Column(String(50), nullable=True)
    cover_image = Column(String(500), nullable=True)
    total_copies = Column(Integer, default=1, nullable=False)
    available_copies = Column(Integer, default=1, nullable=False)
    avg_rating = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    authors = relationship("BookAuthor", back_populates="book", cascade="all, delete-orphan")
    categories = relationship("BookCategory", back_populates="book", cascade="all, delete-orphan")
    copies = relationship("BookCopy", back_populates="book", cascade="all, delete-orphan")
    issues = relationship("Issue", back_populates="book")
    reservations = relationship("Reservation", back_populates="book")
    reviews = relationship("Review", back_populates="book")


class BookAuthor(Base):
    __tablename__ = "book_authors"
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), primary_key=True)
    author_id = Column(ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True)
    book = relationship("Book", back_populates="authors")
    author = relationship("Author", back_populates="books")


class BookCategory(Base):
    __tablename__ = "book_categories"
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), primary_key=True)
    category_id = Column(ForeignKey("categories.id", ondelete="CASCADE"), primary_key=True)
    book = relationship("Book", back_populates="categories")
    category = relationship("Category", back_populates="books")


# --------------------------------------------------------------------------- #
#  Physical copies (each has a unique QR code)
# --------------------------------------------------------------------------- #
class BookCopy(Base):
    __tablename__ = "book_copies"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    copy_code = Column(String(50), unique=True, nullable=False, index=True)  # e.g. LIB-001
    qr_token = Column(String(100), unique=True, nullable=False, index=True)  # encoded in QR
    status = Column(String(20), default="available", nullable=False)  # available | issued | reserved | lost
    created_at = Column(DateTime, default=datetime.utcnow)

    book = relationship("Book", back_populates="copies")


# --------------------------------------------------------------------------- #
#  Issue / Return / Fine
# --------------------------------------------------------------------------- #
class Issue(Base):
    __tablename__ = "issues"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    copy_id = Column(ForeignKey("book_copies.id", ondelete="SET NULL"), nullable=True)
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    due_date = Column(Date, nullable=False)
    returned_at = Column(DateTime, nullable=True)
    status = Column(String(20), default="active", nullable=False)  # active | returned | overdue
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="issues")
    book = relationship("Book", back_populates="issues")
    returns = relationship("ReturnLog", back_populates="issue", uselist=False)
    fines = relationship("Fine", back_populates="issue")


class ReturnLog(Base):
    __tablename__ = "returns"

    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(ForeignKey("issues.id", ondelete="CASCADE"), nullable=False, index=True)
    returned_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    days_late = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    issue = relationship("Issue", back_populates="returns")


class Fine(Base):
    __tablename__ = "fines"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    issue_id = Column(ForeignKey("issues.id", ondelete="SET NULL"), nullable=True)
    amount = Column(Float, default=0.0, nullable=False)
    days_late = Column(Integer, default=0, nullable=False)
    status = Column(String(20), default="unpaid", nullable=False)  # unpaid | paid | waived
    paid_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="fines")
    issue = relationship("Issue", back_populates="fines")


# --------------------------------------------------------------------------- #
#  Reservation
# --------------------------------------------------------------------------- #
class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    reserved_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)   # reservation holds for N hours
    status = Column(String(20), default="pending", nullable=False)  # pending | approved | fulfilled | cancelled | expired
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="reservations")
    book = relationship("Book", back_populates="reservations")


# --------------------------------------------------------------------------- #
#  Notification / Review
# --------------------------------------------------------------------------- #
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(40), default="info", nullable=False)  # info | due_date | overdue | reservation | fine | new_book
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    student = relationship("User", back_populates="notifications")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)        # 1-5
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("book_id", "student_id", name="uq_book_student_review"),)

    book = relationship("Book", back_populates="reviews")
    student = relationship("User", back_populates="reviews")
