"""Lending rules. Only the repositories know how records are stored."""
import re
from collections.abc import Callable
from datetime import date, timedelta
from uuid import uuid4

from models import Book, Copy, Loan
from store import BookRepository, LoanRepository

LOAN_PERIOD = timedelta(days=14)


class LibraryError(Exception):
    """An expected problem that can be explained to a library user."""


class InvalidInputError(LibraryError):
    pass


class BookNotFoundError(LibraryError):
    pass


class DuplicateBookError(LibraryError):
    pass


class NoCopyAvailableError(LibraryError):
    pass


class LoanNotFoundError(LibraryError):
    pass


class AlreadyReturnedError(LibraryError):
    pass


def clean_text(value: str, label: str, limit: int = 100) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(f"Enter a {label}.")
    value = value.strip()
    if not value.isprintable() or len(value) > limit:
        raise InvalidInputError(f"Use up to {limit} printable characters for {label}.")
    return value


def validate_count(count: int) -> None:
    if type(count) is not int or not 1 <= count <= 50:
        raise InvalidInputError("Add between 1 and 50 copies at a time.")


class LibraryService:
    def __init__(self, books: BookRepository, loans: LoanRepository,
                 today: Callable[[], date] = date.today):
        self.books = books
        self.loans = loans
        self.today = today

    def add_book(self, title: str, author: str, isbn: str, count: int = 1) -> Book:
        """Register an edition and its initial copies. Accept hyphenated ISBNs."""
        validate_count(count)
        isbn = clean_text(isbn, "book ISBN", 32).replace("-", "").replace(" ", "").upper()
        if not re.fullmatch(r"[0-9]{9}[0-9X]|[0-9]{13}", isbn):
            raise InvalidInputError("Enter an ISBN with 10 or 13 characters.")
        if self.books.get(isbn):
            raise DuplicateBookError("This ISBN already exists. Add copies from the book details.")
        book = Book(clean_text(title, "title", 140), clean_text(author, "name"), isbn)
        self.books.add(book)
        self.add_copies(isbn, count)
        return book

    def add_copies(self, isbn: str, count: int) -> list[Copy]:
        validate_count(count)
        book = self.books.get(isbn)
        if book is None:
            raise BookNotFoundError("Book not found.")
        copies = [Copy("C-" + uuid4().hex, book) for _ in range(count)]
        for copy in copies:
            self.books.add_copy(copy)
        return copies

    def checkout(self, isbn: str, borrower_name: str) -> Loan:
        name = clean_text(borrower_name, "borrower name", 80)
        if self.books.get(isbn) is None:
            raise BookNotFoundError("Book not found.")
        for copy in self.books.list_copies(isbn):
            if copy.is_available:
                loan = Loan("L-" + uuid4().hex, copy, name, self.today() + LOAN_PERIOD)
                self.loans.add(loan)
                copy.is_available = False
                return loan
        raise NoCopyAvailableError("No copies available. Return a copy or add another one.")

    def return_copy(self, loan_id: str) -> Loan:
        loan = self.loans.get(loan_id)
        if loan is None:
            raise LoanNotFoundError("Loan not found.")
        if loan.returned:
            raise AlreadyReturnedError("This loan was already returned.")
        loan.returned = True
        loan.copy.is_available = True
        return loan

    def list_overdue(self, today: date) -> list[Loan]:
        """A book is still on time throughout its due date."""
        if type(today) is not date:
            raise InvalidInputError("Provide a calendar date.")
        return [loan for loan in self.loans.list() if not loan.returned and loan.due_date < today]
