# ShelfSpace

A library lending desk built with Python for the **SkillMe SDE internship, Week 1**. Browse illustrated books, lend a physical copy for 14 days, check overdue loans and accept returns. Open the **Project guide** tab to see the Python behind each step.

![ShelfSpace catalog with ten books and a summary of available copies, loans and overdue items](docs/catalog.png)

## Start in one command

Use Python 3.10 or newer and a modern browser. Extract the ZIP, open a terminal in the folder containing `main.py` and run

```bash
python3 main.py
```

On Windows, use `py main.py`. Open [http://127.0.0.1:8765](http://127.0.0.1:8765) and keep the terminal open. The app runs on your computer using Python's standard library. All illustrations, fonts and icons are included.

- Run `python3 main.py --empty` for a blank library.
- If the port is in use, run `python3 main.py --port 8766` and open the address printed in your terminal.
- Run `python3 demo.py` for a standalone terminal example.
- Press **Ctrl+C** to stop the server.

**Data lifetime** — Changes survive a browser refresh. Stopping the Python process clears every change. A fresh default start loads 10 sample editions, 24 physical copies, 7 active loans and one past return. One active loan is overdue. Dates follow the computer running Python. Names and loans are demonstration data.

## Try a complete loan

1. Find **Atomic Habits**. One of the two copies is available.
2. Select **Lend**, enter `Raushan` and confirm. The loan count increases to eight. The due date is 14 calendar days after checkout.
3. That book now shows **All on loan**. Select **Loans** on the card to see both borrowers.
4. Next to Raushan, select **Return** and confirm. Switch the filter to **Returned** to see the completed transaction.
5. Select **Catalog** and check that one copy is available again. Choose the cover to add another copy.
6. Select **Overdue** in the summary to find a loan whose due date has passed.

To register a new edition, try **Add book** with *A Tale of Two Cities*, Charles Dickens, ISBN `9780141439600` and three copies. Search accepts titles, authors and ISBNs. Switch between the grid and list using the two buttons beside the filter.

| Checkout | Loan records |
| --- | --- |
| ![Checkout showing the borrower and due date](docs/checkout.png) | ![Open loans with due dates and return buttons](docs/loans.png) |

## How it works

A **Book** describes an edition. A **Copy** is one physical item. A **Loan** connects that item to a borrower. Two physical copies of the same edition share an ISBN and have different copy IDs. A return uses the loan ID because the same copy can have many loans over time.

```text
Browser → main.py → LibraryService → BookRepository / LoanRepository
                             ↓                       ↓
                      Book, Copy, Loan         Python dictionaries
```

| File | Tool or concept | What to look for |
| --- | --- | --- |
| [models.py](models.py) | Python `dataclasses` | The fields of Book, Copy and Loan. Book metadata is immutable. |
| [store.py](store.py) | Dictionaries | Repositories expose `add`, `get` and `list`. The book repository also stores copies. |
| [library_service.py](library_service.py) | Classes, exceptions, `datetime` and `uuid4` | Validation, unique identifiers, checkout, returns and overdue rules. |
| [demo.py](demo.py) | Sample data and an injectable clock | `make_library()` prepares the sample library. The standalone example starts empty. |
| [main.py](main.py) | `http.server`, JSON and a lock | Serves the UI on loopback and handles browser requests. A lock serializes operations for one server process. |
| [web/index.html](web/index.html) and [web/style.css](web/style.css) | Semantic HTML, dialogs, CSS Grid and media queries | Page structure, illustrated catalog, responsive layout and forms. |
| [web/app.js](web/app.js) | JavaScript and Fetch | Search, filters, rendering, form validation feedback and requests to Python. |
| [tests/](tests/) | pytest | Separate service and HTTP tests including expected errors. |
| [scripts/check_ui.py](scripts/check_ui.py) | Optional Playwright with Chrome | Exercises the real UI against fresh temporary libraries. |

See the [function walkthrough and examples](docs/functions.md) for the arguments, return values, error cases and browser routes.

## Run the tests

Create a virtual environment in the project folder. The app needs no packages. The automated test suite uses pytest.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
pytest -v
```

In Windows PowerShell, create the environment with `py -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. Then run the last two commands above.

The suite treats warnings as errors. It covers the 14-day deadline, exhausted inventory, valid and invalid returns, a duplicate return after reissue, overdue boundaries, invalid data and two requests competing for the final copy. HTTP tests use temporary loopback ports. To run only the domain tests, use `pytest -v tests/test_library_service.py`.

### Optional browser checks

With Google Chrome installed, run the following in your virtual environment.

```bash
python -m pip install playwright
python -m scripts.check_ui
```

These checks use isolated libraries at widths of 1440, 390 and 320 pixels. They leave any library already open on port 8765 alone.

## Scope and credits

ShelfSpace is a local, single-process teaching project. It has no sign-in, permanent storage or hosted backend. Anyone using the same local server shares its inventory. Use sample data. The browser layer is an extension of the Week 1 Python assignment. The core classes work independently of the server.

The covers and reading illustration are original SVG designs for this project. The title and author labels identify the sample books. Local dependencies include [DM Sans](licenses/dm-sans.txt), [Fraunces](licenses/fraunces.txt) and [Lucide icons](licenses/lucide.txt). Their license files are included.
