"use strict";

const $ = (selector) => document.querySelector(selector);
const dialog = $("dialog");
const editor = $("#editor");
const search = $("#search");
const filter = $("#filter");
const covers = [
  "9780743273565",
  "9780735211292",
  "9780441172719",
  "9780547928227",
  "9780141439518",
  "9780451524935",
  "9780062315007",
  "9781455586691",
  "9780147514011",
  "9781590302255",
];
const filters = {
  catalog: { all: "All books", available: "Available", out: "On loan" },
  loans: { active: "On loan", overdue: "Overdue", returned: "Returned", all: "All loans" },
};
let data,
  books,
  page,
  layout = "grid",
  toastTimer,
  version = 0;

function icon(name) {
  return `<svg class="icon" aria-hidden="true"><use href="assets/icons.svg#${name}"/></svg>`;
}
document.querySelectorAll("[data-icon]").forEach((el) => (el.outerHTML = icon(el.dataset.icon)));

// Escape all book and borrower strings before inserting them into HTML.
function escapeHTML(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
function dateLabel(day, weekday = false) {
  const options = { day: "numeric", month: "long", year: "numeric" };
  if (weekday) options.weekday = "long";
  return new Date(day + "T12:00:00").toLocaleDateString("en-US", options);
}
function notify(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (toast.hidden = true), 3800);
}
function currentPage() {
  const hash = location.hash.slice(1);
  return ["loans", "guide"].includes(hash) ? hash : "catalog";
}

function navigate(selected = null) {
  page = currentPage();
  const catalog = page === "catalog";
  const guide = page === "guide";
  document.title = `ShelfSpace · ${catalog ? "Catalog" : guide ? "Project guide" : "Loans"}`;
  document.querySelectorAll("nav a").forEach((a) => {
    if (a.hash === "#" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  $("#overview").hidden = guide;
  $("#guide").hidden = !guide;
  $("#collection").hidden = guide || !data;
  if (guide) return;
  $("#page-title").textContent = catalog ? "Book catalog" : "Loan records";
  search.value = "";
  search.placeholder = catalog ? "Title, author or ISBN" : "Search book or borrower";
  search.setAttribute("aria-label", "Search " + page);
  filter.setAttribute("aria-label", "Filter " + page);
  filter.replaceChildren(...Object.entries(filters[page]).map(([k, v]) => new Option(v, k)));
  if (selected && Object.hasOwn(filters[page], selected)) filter.value = selected;
  $("#switch").hidden = !catalog;
  if (data) render();
}

function visit(target, selected) {
  if (target !== currentPage()) history.pushState({}, "", "#" + target);
  navigate(selected);
  window.scrollTo(0, 0);
}
document.querySelectorAll("header a").forEach((link) => {
  link.addEventListener("click", (event) => {
    if (link.hash !== location.hash || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    visit(currentPage());
  });
});
window.addEventListener("hashchange", () => {
  if (dialog.open) dialog.close();
  navigate();
  window.scrollTo(0, 0);
});

function stat(symbol, label, count, target, value, color) {
  return `<button class="stat ${color}" data-action="stat" data-target="${target}" data-value="${value}">
    <span class="stat-icon">${icon(symbol)}</span><span><b>${count}</b>${label}</span></button>`;
}
function render() {
  if (page === "guide") return;
  const active = data.loans.filter((l) => !l.returned).length;
  const available = data.books.reduce((sum, b) => sum + b.available, 0);
  $("#today").textContent = dateLabel(data.today, true);
  $("#stats").innerHTML = [
    stat("library", "Book titles", data.books.length, "catalog", "all", "mint"),
    stat("book-check", "Available copies", available, "catalog", "available", "gold"),
    stat("book-open", "On loan", active, "loans", "active", "blue"),
    stat("clock-3", "Overdue", data.loans.filter((l) => l.overdue).length, "loans", "overdue", "rust"),
  ].join("");
  $("#collection").hidden = false;
  renderResults();
}

function cover(book) {
  const index = covers.indexOf(book.isbn);
  const art =
    index < 0
      ? `<span class="custom-cover"><b>${escapeHTML(book.title)}</b>${icon("book-open")}<span>${escapeHTML(book.author)}</span></span>`
      : `<img src="covers/${book.isbn}.svg" alt="" width="160" height="240">`;
  return `<span class="stage theme-${index < 0 ? Number(book.isbn[2]) : index}">
    <span class="binding">${art}</span></span>`;
}

function bookCard(book) {
  const title = escapeHTML(book.title);
  const available = book.available > 0;
  return `<article class="book">
    <button class="details" data-action="details" data-id="${book.isbn}" aria-label="Details for ${title}">
      ${cover(book)}
      <span class="metadata"><strong>${title}</strong><span>${escapeHTML(book.author)}</span>
      <span class="isbn">ISBN ${book.isbn}</span></span>
    </button>
    <div class="book-foot">
      <span class="stock ${available ? "" : "out"}">${available ? book.available + " of " + book.total + " free" : "All on loan"}</span>
      <button class="small" data-id="${book.isbn}" data-action="${available ? "lend" : "loans"}"
        aria-label="${available ? "Lend" : "View loans for"} ${title}">${available ? "Lend" : "Loans"} ${icon("arrow-up-right")}</button>
    </div>
  </article>`;
}

function loanRow(loan) {
  const book = books.get(loan.isbn);
  const title = escapeHTML(book.title);
  const state = loan.returned ? "Returned" : loan.overdue ? "Overdue" : "On loan";
  return `<article class="loan">
    <button class="details" data-action="details" data-id="${book.isbn}">
      ${cover(book)}<span class="metadata"><strong>${title}</strong><span>${escapeHTML(book.author)}</span></span>
    </button>
    <div><small>Borrower</small><strong>${escapeHTML(loan.borrower)}</strong></div>
    <div><small>Due date</small><strong>${dateLabel(loan.due)}</strong></div>
    <span class="status ${loan.overdue ? "late" : loan.returned ? "closed" : ""}">${state}</span>
    ${loan.returned ? "" : `<button class="small" data-action="return" data-id="${loan.id}" aria-label="Return ${title} from ${escapeHTML(loan.borrower)}">${icon("undo-2")} Return</button>`}
  </article>`;
}

function renderResults() {
  const query = search.value.trim().toLowerCase();
  const mode = filter.value;
  const catalog = page === "catalog";
  const records = (catalog ? [...data.books].reverse() : data.loans).filter((item) => {
    const book = books.get(item.isbn);
    const fields = [book.title, book.author, book.isbn, item.borrower || ""];
    if (
      !fields.some((text) => text.toLowerCase().includes(query)) &&
      !book.isbn.includes(query.replace(/[\s-]/g, "") || "!")
    )
      return false;
    if (mode === "available") return book.available > 0;
    if (mode === "out") return book.available === 0;
    if (mode === "overdue") return item.overdue;
    if (mode === "returned") return item.returned;
    if (mode === "active") return !item.returned;
    return true;
  });
  // Prepend user additions, preserving the original illustrated shelf order.
  if (catalog) records.sort((a, b) => covers.indexOf(a.isbn) - covers.indexOf(b.isbn));
  $("#count").textContent = records.length;
  const results = $("#results");
  results.className = catalog ? layout : "loans";
  if (records.length) {
    results.innerHTML = records.map(catalog ? bookCard : loanRow).join("");
    return;
  }
  const filtered = query || mode !== (catalog ? "all" : "active");
  const title = filtered ? "No matches found" : catalog ? "Your shelf is empty" : "No active loans";
  results.innerHTML = `<div class="empty">${icon("inbox")}<h3>${title}</h3>
    <button class="small" data-action="${filtered ? "clear" : catalog ? "add" : "catalog"}">
    ${filtered ? "Clear search and filters" : catalog ? "Add your first book" : "Browse catalog"}</button></div>`;
}

function update(state) {
  data = state;
  books = new Map(state.books.map((b) => [b.isbn, b]));
  $("#loan-count").textContent = state.loans.filter((l) => !l.returned).length;
  $("#connection").hidden = true;
  render();
}
async function refresh() {
  if (editor.getAttribute("aria-busy") === "true") return;
  const request = ++version;
  try {
    const response = await fetch("/api/library");
    if (!response.ok) throw Error();
    const state = await response.json();
    if (request === version) update(state);
  } catch {
    if (request === version) $("#connection").hidden = false;
  }
}

function openForm(title, content, submit, route, key = "") {
  $("#dialog-title").textContent = title;
  editor.dataset.route = route;
  editor.dataset.key = key;
  editor.innerHTML =
    content +
    `<p id="error" role="alert" hidden></p>
    <div class="form-actions"><button type="button" data-action="close">Cancel</button>
      <button class="primary" type="submit">${submit}</button></div>`;
  if (!dialog.open) dialog.showModal();
  (editor.querySelector("input") || editor.querySelector("[type=submit]")).focus();
}
function field(label, name, hint, max) {
  return `<label>${label}<input required name="${name}" placeholder="${hint}" maxlength="${max}" autocomplete="off"></label>`;
}
const quantity = `<label>Number of copies<input type="number" name="count" min="1" max="50" value="1" required></label>`;
function preview(book) {
  return `<div class="preview">${cover(book)}<div><strong>${escapeHTML(book.title)}</strong>
    <p>${escapeHTML(book.author)}</p><small>ISBN ${book.isbn}</small>
    <p>${book.available} of ${book.total} available</p></div></div>`;
}
function showLoans(isbn) {
  if (dialog.open) dialog.close();
  visit("loans", "active");
  search.value = isbn;
  renderResults();
}
function showDetails(book) {
  openForm(
    "Book details",
    preview(book) +
      `<div class="shortcuts">
    ${book.available ? `<button type="button" class="small" data-action="lend" data-id="${book.isbn}">${icon("book-open")} Lend book</button>` : ""}
    <button type="button" class="small" data-action="loans" data-id="${book.isbn}">View active loans ${icon("arrow-up-right")}</button>
    </div>${quantity}`,
    "Add copies",
    "copies",
    book.isbn,
  );
}
function openCheckout(book) {
  openForm(
    "Lend book",
    preview(book) +
      field("Borrower name", "borrower", "Full name", 80) +
      `<div class="due">${icon("calendar-days")} Due ${dateLabel(data.due)} · 14 days</div>`,
    "Confirm checkout",
    "checkout",
    book.isbn,
  );
}
function openReturn(id) {
  const loan = data.loans.find((l) => l.id === id);
  openForm(
    "Return book",
    preview(books.get(loan.isbn)) +
      `<p>Confirm the return from <strong>${escapeHTML(loan.borrower)}</strong>. This copy will be available again.</p>
      <small>Loan ${loan.id.slice(0, 10)} · Copy ${loan.copy.slice(0, 10)}</small>`,
    "Confirm return",
    "return",
    id,
  );
}

editor.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (editor.getAttribute("aria-busy") === "true") return;
  editor.setAttribute("aria-busy", "true");
  const { route, key } = editor.dataset;
  const form = Object.fromEntries(new FormData(editor));
  if ("count" in form) form.count = Number(form.count);
  if (route === "return") form.id = key;
  else if (key) form.isbn = key;
  const error = $("#error");
  error.hidden = true;
  dialog.querySelectorAll("button").forEach((b) => (b.disabled = true));
  version++;
  try {
    const response = await fetch("/api/" + route, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(form),
    });
    const result = await response.json();
    if (!response.ok) {
      error.textContent = result.error;
      error.hidden = false;
      return;
    }
    dialog.close();
    if (route === "books") visit("catalog", "all");
    update(result);
    notify(
      {
        books: "Book added to the catalog.",
        checkout: `Checked out to ${form.borrower} · Due ${dateLabel(result.due)}`,
        return: "Book returned. The copy is available again.",
        copies: `Added ${form.count} ${form.count === 1 ? "copy" : "copies"}.`,
      }[route],
    );
  } catch {
    error.textContent = "Connection interrupted. Check the catalog before trying again.";
    error.hidden = false;
  } finally {
    editor.removeAttribute("aria-busy");
    dialog.querySelectorAll("button").forEach((b) => (b.disabled = false));
    if (!error.hidden) refresh();
  }
});

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button) return;
  const { action, target, value, id } = button.dataset;
  switch (action) {
    case "add":
      openForm(
        "Add a book",
        field("Book title", "title", "e.g. The Secret Garden", 140) +
          field("Author", "author", "Author’s name", 100) +
          field("ISBN", "isbn", "10 or 13 characters", 32) +
          quantity,
        "Add book",
        "books",
      );
      break;
    case "close":
      dialog.close();
      break;
    case "details":
      showDetails(books.get(id));
      break;
    case "lend":
      openCheckout(books.get(id));
      break;
    case "loans":
      showLoans(id);
      break;
    case "return":
      openReturn(id);
      break;
    case "catalog":
      visit("catalog", "all");
      break;
    case "stat":
      visit(target, value);
      break;
    case "clear":
      navigate();
      break;
    case "reload":
      refresh();
      break;
    case "grid":
    case "list":
      layout = action;
      $("#switch")
        .querySelectorAll("button")
        .forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
      renderResults();
      break;
  }
});
dialog.addEventListener("cancel", (event) => {
  if (editor.hasAttribute("aria-busy")) event.preventDefault();
});
search.addEventListener("input", renderResults);
filter.addEventListener("change", renderResults);
window.addEventListener("focus", refresh);
navigate();
refresh();
