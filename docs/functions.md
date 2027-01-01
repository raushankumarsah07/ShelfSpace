# ShelfSpace function guide

[Return to setup and screenshots](../README.md)

## Run one complete example

Save this as `example.py` next to `main.py` and run `python3 example.py`, or paste it into a Python session from the project folder. A fixed start date keeps the output the same every time.

```python
from datetime import date

from library_service import (
    AlreadyReturnedError,
    LibraryService,
    LoanNotFoundError,
    NoCopyAvailableError,
)
from store import BookRepository, LoanRepository

desk = LibraryService(
    BookRepository(),
    LoanRepository(),
    today=lambda: date(2027, 1, 1),
)

book = desk.add_book("Atomic Habits", "James Clear", "978-0-7352-1129-2")
loan = desk.checkout(book.isbn, "Raushan")
print(loan.due_date)
print("Available during loan?", loan.copy.is_available)

try:
    desk.checkout(book.isbn, "Priya")
except NoCopyAvailableError as error:
    print(error)

print("Due today, overdue count:", len(desk.list_overdue(date(2027, 1, 15))))
print("One day later, overdue count:", len(desk.list_overdue(date(2027, 1, 16))))

desk.return_copy(loan.loan_id)
print("Available after return?", loan.copy.is_available)
next_loan = desk.checkout(book.isbn, "Priya")
assert next_loan.copy is loan.copy
assert next_loan.loan_id != loan.loan_id

try:
    desk.return_copy(loan.loan_id)
except AlreadyReturnedError as error:
    print(error)

try:
    desk.return_copy("missing")
except LoanNotFoundError as error:
    print(error)

print("Current borrower:", next_loan.borrower_name)
assert not next_loan.copy.is_available
```

Expected output

```text
2027-01-15
Available during loan? False
No copies available. Return a copy or add another one.
Due today, overdue count: 0
One day later, overdue count: 1
Available after return? True
This loan was already returned.
Loan not found.
Current borrower: Priya
```

The final assertion protects Priya's loan. An old receipt must never release a copy that has since been lent to somebody else.

## What each Python function does

| Call | Result | Important rule |
| --- | --- | --- |
| `make_library(seed=False)` | A new empty `LibraryService` | The default, `True`, loads demonstration records. |
| `add_book(title, author, isbn, count=1)` | New `Book` | Creates 1–50 copies. Duplicate ISBNs raise `DuplicateBookError`. |
| `add_copies(isbn, count)` | List of new `Copy` records | Uses the existing edition. Unknown editions raise `BookNotFoundError`. |
| `checkout(isbn, borrower_name)` | New `Loan` | Selects the first free copy and gives it a due date 14 days ahead. An exhausted edition raises `NoCopyAvailableError`. |
| `return_copy(loan_id)` | Updated `Loan` | Rejects unknown or closed loans before changing availability. |
| `list_overdue(today)` | List of late loans | Includes only open loans where `due_date < today`. |
| `books.get(isbn)` or `loans.get(loan_id)` | Record or `None` | The service decides how to handle a missing item. |
| `books.list_copies(isbn)` | All copies of one edition | Omit the ISBN to include all editions. |
| `books.add_copy(copy)` | Stores one copy | Requires a registered edition and a unique ID. |
| `books.add(book)` or `loans.add(loan)` | Stores one object | Duplicate keys raise `ValueError`. |
| `books.list()` or `loans.list()` | A fresh list of stored objects | The objects are live, so changing a loan updates the in-memory record. |

Use the normalized `book.isbn` returned by `add_book` for later calls. Registration strips spaces and hyphens. It checks the shape of ISBN-10 and ISBN-13, including a possible final X in ISBN-10. It does not verify the ISBN checksum or consult an external catalog.

## From a click to a Python method

When you click **Lend**, `openCheckout()` in [app.js](../web/app.js) fills the dialog with the title, author, available count and due date. Confirming the form sends JSON. The Python handler reads it, calls `change()` and returns a new `snapshot()`. The browser calls `update()` and `renderResults()` to redraw the catalog and counts.

| Action | HTTP route | Example JSON body | Python operation |
| --- | --- | --- | --- |
| Load or refresh | `GET /api/library` | None | `snapshot(library)` |
| Register edition | `POST /api/books` | `{"title":"Little Women","author":"Louisa May Alcott","isbn":"9780147514011","count":1}` | `add_book` |
| Add two copies | `POST /api/copies` | `{"isbn":"9780147514011","count":2}` | `add_copies` |
| Borrow | `POST /api/checkout` | `{"isbn":"9780147514011","borrower":"Raushan"}` | `checkout` |
| Return | `POST /api/return` | `{"id":"L-…"}` | `return_copy` |

The example registration assumes an empty library. Each successful action returns the current books and loans, today's date and the next due date. Use the full `id` from a loan in that response when returning it. Send `Content-Type: application/json` for POST requests. Invalid fields return HTTP 400, missing records return 404 and lending conflicts return 409.

## How to demonstrate the project in 45 seconds

- **0–10 seconds** — Open the catalog. Point out that a title can have several copies.
- **10–25 seconds** — Lend the last available copy of *Atomic Habits*. Show the borrower, due date and updated availability.
- **25–35 seconds** — Open **Loans**, locate the new record and return it. Check **Returned** to see its history.
- **35–45 seconds** — Show the overdue filter and the passing `pytest -v` output. Explain that restarting the process resets the dictionaries.
