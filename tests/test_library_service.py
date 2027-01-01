from datetime import date

import pytest

from library_service import (
    AlreadyReturnedError, BookNotFoundError, DuplicateBookError, InvalidInputError,
    LibraryService, LoanNotFoundError, NoCopyAvailableError,
)
from models import Book, Copy
from store import BookRepository, LoanRepository

ISBN = "9780735211292"


@pytest.fixture
def library():
    service = LibraryService(BookRepository(), LoanRepository(), lambda: date(2027, 1, 1))
    service.add_book("Atomic Habits", "James Clear", ISBN)
    return service


def test_checkout_and_due_date(library):
    loan = library.checkout(ISBN, "  Raushan  ")
    assert loan.borrower_name == "Raushan"
    assert loan.due_date == date(2027, 1, 15)
    assert not loan.returned and not loan.copy.is_available
    assert library.loans.get(loan.loan_id) is loan


def test_last_copy_cannot_be_lent_twice(library):
    first = library.checkout(ISBN, "Raushan")
    with pytest.raises(NoCopyAvailableError):
        library.checkout(ISBN, "Priya")
    assert library.loans.list() == [first]


def test_each_copy_can_circulate_separately(library):
    library.add_copies(ISBN, 1)
    first = library.checkout(ISBN, "A")
    second = library.checkout(ISBN, "B")
    assert first.copy.copy_id != second.copy.copy_id
    library.return_copy(first.loan_id)
    assert first.copy.is_available and not second.copy.is_available


def test_return_and_reissue(library):
    loan = library.checkout(ISBN, "A")
    library.return_copy(loan.loan_id)
    assert loan.returned and loan.copy.is_available
    assert library.checkout(ISBN, "B").copy is loan.copy


def test_duplicate_return_cannot_release_a_new_loan(library):
    first = library.checkout(ISBN, "A")
    library.return_copy(first.loan_id)
    second = library.checkout(ISBN, "B")
    with pytest.raises(AlreadyReturnedError):
        library.return_copy(first.loan_id)
    assert not second.copy.is_available


def test_unknown_loan(library):
    with pytest.raises(LoanNotFoundError):
        library.return_copy("missing")


def test_overdue_excludes_due_today_and_returned_loans(library):
    loan = library.checkout(ISBN, "A")
    assert not library.list_overdue(date(2027, 1, 15))
    assert library.list_overdue(date(2027, 1, 16)) == [loan]
    library.return_copy(loan.loan_id)
    assert not library.list_overdue(date(2027, 1, 16))


def test_invalid_date(library):
    with pytest.raises(InvalidInputError):
        library.list_overdue("tomorrow")


@pytest.mark.parametrize("name", ["", "   ", None, "x" * 81])
def test_invalid_borrower_leaves_copy_available(library, name):
    with pytest.raises(InvalidInputError):
        library.checkout(ISBN, name)
    assert library.books.list_copies(ISBN)[0].is_available


@pytest.mark.parametrize("count", [0, 1.5, True, 51])
def test_invalid_count_does_not_create_book(library, count):
    with pytest.raises(InvalidInputError):
        library.add_book("Test", "A", "0141439513", count)
    assert len(library.books.list()) == 1


def test_duplicate_isbn_even_with_hyphens(library):
    with pytest.raises(DuplicateBookError):
        library.add_book("Atomic Habits", "James Clear", "978-0-7352-1129-2")
    assert len(library.books.list_copies()) == 1


def test_bad_isbn(library):
    with pytest.raises(InvalidInputError):
        library.add_book("Test", "Author", "banana")


def test_unknown_book(library):
    with pytest.raises(BookNotFoundError):
        library.add_copies("missing", 1)
    with pytest.raises(BookNotFoundError):
        library.checkout("missing", "A")


def test_repository_guards(library):
    book = Book("Pride and Prejudice", "Jane Austen", "0141439513")
    with pytest.raises(ValueError):
        library.books.add_copy(Copy("absent", book))
    with pytest.raises(ValueError):
        library.books.add(library.books.get(ISBN))
    loan = library.checkout(ISBN, "A")
    with pytest.raises(ValueError):
        library.books.add_copy(loan.copy)
    with pytest.raises(ValueError):
        library.loans.add(loan)
