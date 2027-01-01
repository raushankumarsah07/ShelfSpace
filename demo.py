"""Fictional transactions for the UI. All dates follow the computer's calendar."""
from datetime import date, timedelta

from library_service import LibraryService
from store import BookRepository, LoanRepository

# Title, author, edition ISBN and physical copy count.
CATALOG = [
    ("The Great Gatsby", "F. Scott Fitzgerald", "9780743273565", 3),
    ("Atomic Habits", "James Clear", "9780735211292", 2),
    ("Dune", "Frank Herbert", "9780441172719", 2),
    ("The Hobbit", "J.R.R. Tolkien", "9780547928227", 4),
    ("Pride and Prejudice", "Jane Austen", "9780141439518", 2),
    ("1984", "George Orwell", "9780451524935", 3),
    ("The Alchemist", "Paulo Coelho", "9780062315007", 2),
    ("Deep Work", "Cal Newport", "9781455586691", 1),
    ("Little Women", "Louisa May Alcott", "9780147514011", 3),
    ("The Art of War", "Sun Tzu", "9781590302255", 2),
]


def make_library(seed: bool = True) -> LibraryService:
    library = LibraryService(BookRepository(), LoanRepository())
    if not seed:
        return library
    for record in CATALOG:
        library.add_book(*record)
    today = library.today()

    def past_checkout(book_index: int, borrower: str, days_ago: int):
        past = today - timedelta(days=days_ago)
        desk = LibraryService(library.books, library.loans, lambda: past)
        return desk.checkout(CATALOG[book_index][2], borrower)

    closed = past_checkout(4, "Nina Shah", 23)
    library.return_copy(closed.loan_id)
    past_checkout(2, "Aarav Singh", 17)
    past_checkout(0, "Maya Roy", 14)
    past_checkout(7, "Dev Kumar", 10)
    past_checkout(3, "Ananya Rao", 8)
    past_checkout(2, "Isha Patel", 5)
    past_checkout(5, "Kabir Das", 3)
    past_checkout(1, "Priya Sen", 1)
    return library


if __name__ == "__main__":
    desk = make_library(seed=False)
    book = desk.add_book("Atomic Habits", "James Clear", "9780735211292")
    loan = desk.checkout(book.isbn, "Raushan")
    print(f"{book.title} borrowed by {loan.borrower_name}, due {loan.due_date}")
    print(f"Available during loan? {loan.copy.is_available}")
    desk.return_copy(loan.loan_id)
    print(f"Returned? {loan.returned} · Available again? {loan.copy.is_available}")
