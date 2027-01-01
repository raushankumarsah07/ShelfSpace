"""Optional end-to-end smoke check with local Chrome and Playwright.

Run from the project root using python -m scripts.check_ui.
A separate, temporary in-memory library keeps the user's session untouched.
"""
from contextlib import contextmanager
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from demo import make_library
from main import LibraryServer


@contextmanager
def local_app(seed):
    with LibraryServer(make_library(seed), 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def check_lending(page, url):
    page.goto(url)
    expect(page.locator(".book")).to_have_count(10)
    no_overflow(page)
    page.get_by_label("List view").click()
    expect(page.locator(".list .book")).to_have_count(10)
    page.locator("#filter").select_option("out")
    expect(page.locator(".book")).to_have_count(2)
    page.locator("#search").fill("DUNE")
    expect(page.locator(".book")).to_have_count(1)
    page.get_by_label("View loans for Dune").click()
    expect(page.locator(".loan")).to_have_count(2)
    page.locator(".stat.rust").click()
    expect(page.locator(".loan")).to_have_count(1)
    page.locator(".stat.mint").click()
    page.get_by_label("Grid view").click()
    page.get_by_label("Lend Atomic Habits").click()
    page.get_by_label("Borrower name").fill("Asha")
    page.get_by_text("Confirm checkout").click()
    expect(page.locator("dialog")).to_be_hidden()
    expect(page.locator("#loan-count")).to_have_text("8")
    page.get_by_label("View loans for Atomic Habits").click()
    page.get_by_label("Return Atomic Habits from Asha").click()
    page.get_by_text("Confirm return").click()
    expect(page.locator("#loan-count")).to_have_text("7")
    page.locator("#filter").select_option("returned")
    expect(page.locator(".loan")).to_contain_text("Asha")
    no_overflow(page)
    page.get_by_text("Project guide", exact=True).click()
    page.get_by_text("2. Check out a copy").click()
    expect(page.get_by_text("loan = desk.checkout", exact=False)).to_be_visible()
    no_overflow(page)


def fill_book(page):
    page.get_by_label("Book title").fill("A Tale of Two Cities")
    page.get_by_label("Author", exact=True).fill("Charles Dickens")
    page.get_by_label("ISBN", exact=True).fill("978-0-14-143960-0")
    page.get_by_label("Number of copies").fill("3")
    page.locator("form button[type=submit]").click()


def check_add(page, url):
    page.goto(url)
    page.get_by_text("Add your first book").click()
    fill_book(page)
    expect(page.locator(".stock")).to_have_text("3 of 3 free")
    expect(page.locator(".custom-cover")).to_be_visible()
    no_overflow(page)
    page.get_by_label("Details for A Tale of Two Cities").click()
    page.get_by_text("Add copies", exact=True).click()
    expect(page.locator(".stock")).to_have_text("4 of 4 free")
    page.locator(".actions .primary").click()
    fill_book(page)
    expect(page.locator("#error")).to_contain_text("already exists")
    page.keyboard.press("Escape")
    page.reload()
    expect(page.locator(".stock")).to_have_text("4 of 4 free")


def run():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for width in (1440, 390, 320):
            page = browser.new_page(viewport={"width": width, "height": 860})
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            for seed, check in [(True, check_lending), (False, check_add)]:
                with local_app(seed) as url:
                    check(page, url)
            assert not errors, errors
            print(f"Browser checks passed at {width}px")
            page.close()
        browser.close()


if __name__ == "__main__":
    run()
