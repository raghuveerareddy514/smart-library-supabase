"""
Book recommendation engine.

Two strategies, fused:
  1. Content-based  — TF-IDF on book tags+title, cosine similarity to books the
     student already borrowed.
  2. Collaborative  — item-item collaborative filtering on the issue history
     (co-borrowing).  Falls back gracefully when history is sparse.

Works identically on both backends (Supabase / SQL) because all data flows
in as plain records from the store layer.
"""
from typing import List
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.db import store


def _book_text(book) -> str:
    """Combine title + tags + authors + categories into one text blob."""
    tags = book.tags or ""
    authors = " ".join(ba.author.name for ba in book.authors)
    cats = " ".join(bc.category.name for bc in book.categories)
    return f"{book.title} {tags} {authors} {cats}".lower().strip()


def content_based_recommendations(book_ids: List[int], db_books: List, top_n: int = 5) -> List[int]:
    """Recommend books most similar (content-wise) to the given book_ids."""
    if not db_books:
        return []
    corpus = [_book_text(b) for b in db_books]
    try:
        tfidf = TfidfVectorizer(stop_words="english")
        matrix = tfidf.fit_transform(corpus)
    except ValueError:
        # All-stopword or empty vocabulary
        return []
    # centroid of liked books
    liked_idx = [i for i, b in enumerate(db_books) if b.id in book_ids]
    if not liked_idx:
        return []
    centroid = matrix[liked_idx].mean(axis=0)
    sims = cosine_similarity(np.asarray(centroid), matrix).flatten()
    # exclude already-borrowed
    for i in liked_idx:
        sims[i] = -1.0
    ranked = sims.argsort()[::-1][:top_n]
    return [db_books[i].id for i in ranked if sims[i] > 0]


def collaborative_recommendations(student_id: int, db_books: List, db_issues: List, top_n: int = 5) -> List[int]:
    """Item-item co-borrowing: books frequently borrowed together by other students."""
    book_ids = [b.id for b in db_books]
    if not book_ids:
        return []
    id_to_idx = {bid: i for i, bid in enumerate(book_ids)}
    n = len(book_ids)
    # build co-occurrence matrix
    cooc = np.zeros((n, n), dtype=float)
    student_books: dict[int, set] = {}
    for iss in db_issues:
        student_books.setdefault(iss.student_id, set()).add(iss.book_id)
    for bids in student_books.values():
        idxs = [id_to_idx[b] for b in bids if b in id_to_idx]
        for i in idxs:
            for j in idxs:
                if i != j:
                    cooc[i][j] += 1
    # student's books
    mine = student_books.get(student_id, set())
    if not mine:
        return []
    my_idx = [id_to_idx[b] for b in mine if b in id_to_idx]
    scores = cooc[my_idx].sum(axis=0)
    for i in my_idx:
        scores[i] = 0
    ranked = scores.argsort()[::-1][:top_n]
    return [book_ids[i] for i in ranked if scores[i] > 0]


def recommend_books(student_id: int, db) -> List[int]:
    """Top recommendations for a student, fusing content + collaborative."""
    all_books = store.fetch_all(db, "books")
    all_issues = store.fetch_all(db, "issues")
    my_book_ids = {i.book_id for i in all_issues if i.student_id == student_id}

    content_recs = content_based_recommendations(list(my_book_ids), all_books, top_n=8)
    collab_recs = collaborative_recommendations(student_id, all_books, all_issues, top_n=8)

    # Fuse: prioritize items appearing in both, then content, then collaborative.
    seen = set(my_book_ids)
    fused: List[int] = []
    for bid in content_recs + collab_recs:
        if bid not in seen:
            fused.append(bid)
            seen.add(bid)
        if len(fused) >= 5:
            break
    return fused
