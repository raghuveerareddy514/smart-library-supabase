"""Database initialization: creates tables (SQL mode) and seeds demo data.

Seeding goes through the store layer, so it works identically for the local
SQLite/PostgreSQL backend and the Supabase backend. In Supabase mode the
schema must already exist (apply ``supabase/schema.sql`` first) — tables are
not created here.
"""
from app.db.database import engine, SessionLocal, Base
from app.db.supabase_client import is_supabase
from app.db import store
from app.models.models import User
from app.core.security import hash_password
from app.services.qr_service import generate_qr_token, generate_qr_image


def init_db():
    """Create tables (SQL) and seed a small demo dataset if the DB is empty."""
    if is_supabase():
        # Supabase tables come from supabase/schema.sql — just seed if empty.
        try:
            _seed_if_empty(None)
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(
                "Could not seed the Supabase database. Make sure you have run "
                "supabase/schema.sql in your project (SQL editor, or "
                "`python scripts/apply_supabase_schema.py`). "
                f"Original error: {exc}"
            ) from exc
        return

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        _seed_if_empty(db)
    finally:
        db.close()


def _seed_if_empty(db):
    if store.fetch_all(db, "users"):
        return  # already seeded

    now = store.utcnow()

    # --- users ---------------------------------------------------------
    store.insert(db, "users", {
        "full_name": "Anita Sharma", "email": "librarian@library.in",
        "roll_no": None, "role": "librarian", "phone": None,
        "hashed_password": hash_password("password123"),
        "is_active": True, "created_at": now,
    })
    store.insert(db, "users", {
        "full_name": "Rahul Verma", "email": "rahul@student.in", "roll_no": "CS21B001",
        "role": "student", "phone": None,
        "hashed_password": hash_password("password123"),
        "is_active": True, "created_at": now,
    })
    store.insert(db, "users", {
        "full_name": "Priya Nair", "email": "priya@student.in", "roll_no": "CS21B042",
        "role": "student", "phone": None,
        "hashed_password": hash_password("password123"),
        "is_active": True, "created_at": now,
    })

    # --- authors -------------------------------------------------------
    authors_data = [
        ("Andrew Ng", "AI educator, Stanford."),
        ("Aurelien Geron", "ML author and engineer."),
        ("Mark Lutz", "Python author."),
        ("Gayle Laakmann McDowell", "Coding-interview author."),
        ("Brian Kernighan", "C / Unix pioneer."),
    ]
    author_ids = []
    for name, bio in authors_data:
        a = store.insert(db, "authors", {"name": name, "bio": bio})
        author_ids.append(a.id)

    # --- categories ------------------------------------------------------
    cats_data = [
        ("Artificial Intelligence", "AI / ML books"),
        ("Programming", "Software development"),
        ("Algorithms", "DSA & problem solving"),
        ("Systems", "OS / networks / low-level"),
    ]
    cat_ids = []
    for name, desc in cats_data:
        c = store.insert(db, "categories", {"name": name, "description": desc})
        cat_ids.append(c.id)

    ai, prog, algo, sys = cat_ids
    ng, geron, lutz, gayle, kern = author_ids

    # --- books (+ copies with QR) ----------------------------------------
    books_data = [
        {
            "title": "Machine Learning Yearning",
            "tags": "machine learning,ai,deep learning,neural networks",
            "publisher": "Draft", "edition": "1st", "rack": "A-1",
            "author_ids": [ng], "category_ids": [ai],
        },
        {
            "title": "Hands-On Machine Learning with Scikit-Learn and TensorFlow",
            "tags": "machine learning,scikit-learn,tensorflow,python,ai",
            "publisher": "O'Reilly", "edition": "2nd", "rack": "A-2",
            "author_ids": [geron], "category_ids": [ai, prog],
        },
        {
            "title": "Learning Python",
            "tags": "python,programming,basics",
            "publisher": "O'Reilly", "edition": "5th", "rack": "A-3",
            "author_ids": [lutz], "category_ids": [prog],
        },
        {
            "title": "Cracking the Coding Interview",
            "tags": "algorithms,data structures,interview,programming",
            "publisher": "CareerCup", "edition": "6th", "rack": "A-4",
            "author_ids": [gayle], "category_ids": [algo, prog],
        },
        {
            "title": "The C Programming Language",
            "tags": "c,programming,systems,unix",
            "publisher": "Prentice Hall", "edition": "2nd", "rack": "A-5",
            "author_ids": [kern], "category_ids": [prog, sys],
        },
    ]
    for idx, bd in enumerate(books_data, start=1):
        book = store.insert(db, "books", {
            "isbn": f"978-00000000{idx:02d}",
            "title": bd["title"],
            "publisher": bd["publisher"],
            "edition": bd["edition"],
            "description": f"{bd['title']} — a core reference for {bd['tags'].split(',')[0]}.",
            "tags": bd["tags"],
            "digital_file_key": None,
            "location_rack": bd["rack"],
            "cover_image": None,
            "total_copies": 3,
            "available_copies": 3,
            "avg_rating": 0.0,
            "created_at": now,
            "updated_at": now,
        })
        store.set_book_links(db, book.id, bd["author_ids"], bd["category_ids"])

        for i in range(1, 4):
            code = f"LIB-{book.id:04d}-{i:02d}"
            token = generate_qr_token()
            generate_qr_image(token, code)
            store.insert(db, "book_copies", {
                "book_id": book.id, "copy_code": code,
                "qr_token": token, "status": "available",
            })

    print("Seeded demo data: 1 librarian, 2 students, 5 authors, 4 categories, 5 books.")
