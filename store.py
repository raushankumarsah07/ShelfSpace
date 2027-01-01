"""Repositories hold live objects for the lifetime of one Python process."""
from __future__ import annotations
from models import Book, Copy, Loan


class BookRepository:
    def __init__(self):
        self._books: dict[str, Book] = {}
        self._copies: dict[str, Copy] = {}

    def add(self, book: Book) -> None:
        if book.isbn in self._books:
            raise ValueError("Duplicate ISBN")
        self._books[book.isbn] = book

    def get(self, isbn: str) -> Book | None:
        return self._books.get(isbn)

    def list(self) -> list[Book]:
        return list(self._books.values())

    def add_copy(self, copy: Copy) -> None:
        if copy.copy_id in self._copies:
            raise ValueError("Duplicate copy ID")
        if self.get(copy.book.isbn) != copy.book:
            raise ValueError("Unknown book")
        self._copies[copy.copy_id] = copy

    def list_copies(self, isbn: str | None = None) -> list[Copy]:
        return [c for c in self._copies.values() if isbn is None or c.book.isbn == isbn]


class LoanRepository:
    def __init__(self):
        self._loans: dict[str, Loan] = {}

    def add(self, loan: Loan) -> None:
        if loan.loan_id in self._loans:
            raise ValueError("Duplicate loan ID")
        self._loans[loan.loan_id] = loan

    def get(self, loan_id: str) -> Loan | None:
        return self._loans.get(loan_id)

    def list(self) -> list[Loan]:
        return list(self._loans.values())
