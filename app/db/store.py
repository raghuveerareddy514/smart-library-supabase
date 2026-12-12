"""
Unified data-access layer for the Smart Library.

Two backends behind one API:

  * Supabase (hosted PostgreSQL + PostgREST) — cloud mode
  * Local SQLite / PostgreSQL via SQLAlchemy ORM — dev / self-hosted mode

Every function takes the `db` argument (a SQLAlchemy session in SQL mode,
None in Supabase mode) and returns plain attribute-records (`Rec`) whose field
names match the relational columns, so routers and Pydantic schemas behave
identically in both modes.

Supabase tables: users, authors, categories, books, book_copies, issues,
returns, fines, reservations, notifications, reviews. Book rows denormalize
their authors/categories into JSONB arrays (see supabase/schema.sql), so the
PostgREST path needs a single round-trip per book. The SQL path uses the
book_authors / book_categories join tables instead.
"""
from datetime import datetime, date
from types import SimpleNamespace

from app.db.supabase_client import is_supabase, get_sb
from app.models.models import (
    User, Author, Category, Book, BookAuthor, BookCategory, BookCopy,
    Issue, ReturnLog, Fine, Reservation, Notification, Review,
)

SQL_MODELS = {
    "users": User,
    "authors": Author,
    "categories": Category,
    "books": Book,
    "book_copies": BookCopy,
    "issues": Issue,
    "returns": ReturnLog,
    "fines": Fine,
    "reservations": Reservation,
    "notifications": Notification,
    "reviews": Review,
}

# Fields that PostgREST returns as ISO strings, converted back on read.
DATETIME_KEYS = {
    "issued_at", "returned_at", "created_at", "updated_at", "paid_at",
    "reserved_at", "expires_at",
}
DATE_KEYS = {"due_date"}


class Rec(SimpleNamespace):
    """A single record — works with attribute access and Pydantic from_attributes."""


def utcnow() -> datetime:
    return datetime.utcnow()


# --------------------------------------------------------------------------- #
#  Serialization / hydration
# --------------------------------------------------------------------------- #
def _serialize(value):
    """Convert datetimes/dates (recursively) to ISO strings for PostgREST."""
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize(v) for v in value]
    return value


def _hydrate(name: str, rid: int, data: dict) -> Rec:
    """PostgREST row dict -> Rec with proper date/datetime objects."""
    if data is None:
        return None
    d = dict(data)
    d.pop("id", None)   # PostgREST rows carry the id; we pass it explicitly as rid
    for k, v in d.items():
        if isinstance(v, str):
            if k in DATE_KEYS:
                try:
                    d[k] = date.fromisoformat(v)
                except ValueError:
                    pass
            elif k in DATETIME_KEYS:
                try:
                    d[k] = datetime.fromisoformat(v)
                except ValueError:
                    pass
    if name == "books":
        d["authors"] = [
            Rec(author=Rec(id=a["id"], name=a["name"], bio=a.get("bio")))
            for a in d.get("authors", []) or []
        ]
        d["categories"] = [
            Rec(category=Rec(id=c["id"], name=c["name"], description=c.get("description")))
            for c in d.get("categories", []) or []
        ]
    return Rec(id=rid, **d)


def _cols(Model, obj) -> dict:
    return {c.name: getattr(obj, c.name) for c in Model.__table__.columns}


def _rec_sql(name: str, obj) -> Rec:
    """SQLAlchemy model instance -> Rec (books get denormalized link lists)."""
    if obj is None:
        return None
    if name == "books":
        d = _cols(Book, obj)
        d.pop("id", None)
        d["authors"] = [
            Rec(author=Rec(id=ba.author.id, name=ba.author.name, bio=ba.author.bio))
            for ba in obj.authors
        ]
        d["categories"] = [
            Rec(category=Rec(id=bc.category.id, name=bc.category.name,
                            description=bc.category.description))
            for bc in obj.categories
        ]
        return Rec(id=obj.id, **d)
    Model = SQL_MODELS[name]
    d = _cols(Model, obj)
    d.pop("id", None)
    return Rec(id=obj.id, **d)


# --------------------------------------------------------------------------- #
#  Core CRUD
# --------------------------------------------------------------------------- #
def fetch_all(db, name: str) -> list:
    """All records in a table."""
    if is_supabase():
        rows = get_sb().table(name).select("*").execute().data or []
        return [_hydrate(name, int(r["id"]), r) for r in rows]
    return [_rec_sql(name, o) for o in db.query(SQL_MODELS[name]).all()]


def get(db, name: str, rid) -> Rec | None:
    """One record by id."""
    if rid is None:
        return None
    if is_supabase():
        rows = (get_sb().table(name).select("*")
                .eq("id", int(rid)).limit(1).execute().data or [])
        return _hydrate(name, int(rows[0]["id"]), rows[0]) if rows else None
    obj = db.get(SQL_MODELS[name], int(rid))
    return _rec_sql(name, obj)


def insert(db, name: str, data: dict) -> Rec:
    """Create a record. Returns the stored Rec (with id)."""
    if is_supabase():
        payload = _serialize(data)
        rows = get_sb().table(name).insert(payload).execute().data or []
        if not rows:
            return None
        return _hydrate(name, int(rows[0]["id"]), rows[0])
    Model = SQL_MODELS[name]
    obj = Model(**data)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _rec_sql(name, obj)


def update(db, name: str, rid, patch: dict) -> Rec | None:
    """Patch specific fields on a record."""
    if is_supabase():
        payload = _serialize(patch)
        rows = (get_sb().table(name).update(payload)
                .eq("id", int(rid)).execute().data or [])
        return _hydrate(name, int(rows[0]["id"]), rows[0]) if rows else None
    Model = SQL_MODELS[name]
    obj = db.get(Model, int(rid))
    if not obj:
        return None
    for k, v in patch.items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    return _rec_sql(name, obj)


def delete(db, name: str, rid) -> None:
    """Delete a record by id."""
    if is_supabase():
        get_sb().table(name).delete().eq("id", int(rid)).execute()
        return
    obj = db.get(SQL_MODELS[name], int(rid))
    if obj:
        db.delete(obj)
        db.commit()


def find(db, name: str, **filters) -> list:
    """Records where every field equals the given value (in-memory filter)."""
    recs = fetch_all(db, name)
    for k, v in filters.items():
        recs = [r for r in recs if getattr(r, k, None) == v]
    return recs


def find_one(db, name: str, **filters) -> Rec | None:
    recs = find(db, name, **filters)
    return recs[0] if recs else None


# --------------------------------------------------------------------------- #
#  Book <-> author/category links (join tables in SQL, JSONB arrays in Supabase)
# --------------------------------------------------------------------------- #
def set_book_links(db, book_id: int, author_ids: list, category_ids: list) -> None:
    if is_supabase():
        authors = []
        for aid in author_ids:
            a = get(db, "authors", aid)
            if a:
                authors.append({"id": a.id, "name": a.name, "bio": a.bio})
        categories = []
        for cid in category_ids:
            c = get(db, "categories", cid)
            if c:
                categories.append({"id": c.id, "name": c.name, "description": c.description})
        update(db, "books", book_id, {"authors": authors, "categories": categories})
    else:
        db.query(BookAuthor).filter(BookAuthor.book_id == book_id).delete()
        db.query(BookCategory).filter(BookCategory.book_id == book_id).delete()
        for aid in author_ids:
            db.add(BookAuthor(book_id=book_id, author_id=aid))
        for cid in category_ids:
            db.add(BookCategory(book_id=book_id, category_id=cid))
        db.commit()


def delete_book_cascade(db, book_id: int) -> None:
    """Delete a book plus its copies, reviews and reservations."""
    if is_supabase():
        delete(db, "books", book_id)
        for r in find(db, "book_copies", book_id=book_id):
            delete(db, "book_copies", r.id)
        for r in find(db, "reviews", book_id=book_id):
            delete(db, "reviews", r.id)
        for r in find(db, "reservations", book_id=book_id):
            delete(db, "reservations", r.id)
    else:
        obj = db.get(Book, book_id)
        if obj:
            db.delete(obj)   # ON DELETE CASCADE removes related rows
            db.commit()
