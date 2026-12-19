const catalogUrl = new URL("../data/sample/books.csv", document.currentScript.src);
const requiredColumns = ["id", "title", "authors", "publication_year", "author_birth_years", "subjects", "source_url", "source_name", "rights_status"];
const parseCsv = (text) => {
  const rows = [];
  const field = /("(?:[^"]|"")*"|[^",\r\n]*)(,|\r\n|\r|\n|$)/y;
  text = text.replace(/^\uFEFF/, "");
  let row = [];
  while (true) {
    const match = field.exec(text);
    if (!match) throw Error("Catalog contains a malformed row.");
    const [, value, separator] = match;
    row.push(value.startsWith('"') ? value.slice(1, -1).replaceAll('""', '"') : value);
    if (separator === ",") continue;
    if (row.length > 1 || value) rows.push(row);
    if (!separator || field.lastIndex === text.length) break;
    row = [];
  }
  const [headers = [], ...records] = rows;
  if (!requiredColumns.every(column => headers.includes(column))) throw Error("Catalog is missing required columns.");
  if (records.some(row => row.length !== headers.length)) throw Error("Catalog contains a malformed row.");
  return records.map(row => Object.fromEntries(headers.map((header, i) => [header, row[i] ?? ""])));
};
const query = document.querySelector("#query");
const year = document.querySelector("#year");
const subject = document.querySelector("#subject");
const shelf = document.querySelector("#shelf");
const tablePanel = document.querySelector("#table-panel");
const body = document.querySelector("#books");
const status = document.querySelector("#status");
const clearFilters = document.querySelector("#clear-filters");
const shelfView = document.querySelector("#shelf-view");
const tableView = document.querySelector("#table-view");
const profile = document.querySelector("#profile");
let books = [];
let selectedBook;
let view = "shelf";

function showProfile(book) {
  selectedBook = book;
  document.querySelector("#profile-title").textContent = book.title;
  const date = book.publication_year ? `First published ${book.publication_year}` : "Publication year unknown";
  document.querySelector("#profile-meta").textContent = `${book.authors} · ${date}`;
  document.querySelector("#profile-subjects").textContent = `Subjects: ${book.subjects || "Not listed"}`;
  document.querySelector("#profile-author-dates").textContent = `Author birth year(s): ${book.author_birth_years || "Unknown"}`;
  document.querySelector("#profile-rights").textContent = book.rights_status || "Not reviewed";
  document.querySelector("#profile-source-name").textContent = book.source_name || "Unknown";
  const note = document.querySelector("#profile-source-note");
  note.textContent = book.source_note || "";
  note.hidden = !note.textContent;
  setSourceLink("#profile-source", book.source_url);
  setSourceLink("#profile-year-source", book.publication_year && book.publication_year_source_url);
  if (!profile.open) profile.showModal();
}

function setSourceLink(selector, value) {
  const link = document.querySelector(selector);
  let url;
  try {
    url = new URL(value);
  } catch {
    // Source data can omit a link or contain an incomplete URL.
  }
  if (url && ["http:", "https:"].includes(url.protocol) && !url.username && !url.password) {
    link.href = url.href;
    link.hidden = false;
  } else {
    link.removeAttribute("href");
    link.hidden = true;
  }
}

function element(tag, className, text = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

function profileButton(book, className, text = "") {
  const button = element("button", className, text);
  button.type = "button";
  button.setAttribute("aria-label", `View ${book.title}`);
  button.addEventListener("click", () => {
    button.focus();
    showProfile(book);
  });
  return button;
}

function shelfCard(book) {
  const item = document.createElement("li");
  const button = profileButton(book, "book-card");
  const art = element("span", "book-art");
  art.setAttribute("data-book", book.id);
  art.setAttribute("aria-hidden", "true");
  const tags = element("span", "book-tags");
  for (const name of book.subjectList.slice(0, 3)) tags.append(element("span", "tag", name));
  button.append(
    art,
    element("span", "book-title", book.title),
    element("span", "book-meta", `${book.authors} · ${book.publication_year || "Year unknown"}`),
    tags,
  );
  item.append(button);
  return item;
}

function tableRow(book) {
  const row = document.createElement("tr");
  const title = document.createElement("td");
  title.append(profileButton(book, "table-title", book.title));
  row.append(
    title,
    element("td", "", book.authors),
    element("td", "", book.publication_year || "Unknown"),
    element("td", "", book.subjects),
  );
  return row;
}

function searchText(value) {
  return value.normalize("NFKD").toLowerCase().replace(/\p{Mark}/gu, "").replace(/[^\p{Letter}\p{Number}]+/gu, " ").trim();
}

function render() {
  const terms = searchText(query.value).split(" ").filter(Boolean);
  const results = books.filter(book =>
    (!year.value || book.publication_year === year.value)
    && (!subject.value || book.subjectList.includes(subject.value))
    && terms.every(term => book.searchText.includes(term))
  );
  clearFilters.hidden = !query.value && !year.value && !subject.value;
  const showShelf = view === "shelf";
  shelf.hidden = !showShelf || !results.length;
  tablePanel.hidden = showShelf || !results.length;
  shelfView.setAttribute("aria-pressed", String(showShelf));
  tableView.setAttribute("aria-pressed", String(!showShelf));
  shelf.replaceChildren(...(showShelf ? results.map(shelfCard) : []));
  body.replaceChildren(...(showShelf ? [] : results.map(tableRow)));
  status.textContent = results.length
    ? `${results.length} ${results.length === 1 ? "work" : "works"}`
    : "No matching works. Try a different search or clear the filters.";
  if (profile.open && !results.includes(selectedBook)) profile.close();
}
async function loadCatalog() {
  if (catalogUrl.protocol === "file:") {
    status.textContent = "This page needs a local HTTP server to load the catalog.";
    document.querySelector("#local-preview-help").hidden = false;
    return;
  }
  try {
    const response = await fetch(catalogUrl);
    if (!response.ok) throw Error(`Catalog request failed (${response.status})`);
    books = parseCsv(await response.text()).map(book => ({
      ...book,
      subjectList: book.subjects.split(";").map(value => value.trim()).filter(Boolean),
      searchText: searchText([book.title, book.authors, book.subjects].join(" ")),
    }));
    [...new Set(books.map(book => book.publication_year).filter(Boolean))].sort().forEach(value => year.add(new Option(value, value)));
    [...new Set(books.flatMap(book => book.subjectList))].sort().forEach(value => subject.add(new Option(value, value)));
    document.querySelector("#filters").disabled = false;
    document.querySelector("#view-options").hidden = false;
    render();
    query.addEventListener("input", render);
    year.addEventListener("change", render);
    subject.addEventListener("change", render);
    clearFilters.addEventListener("click", () => {
      query.value = year.value = subject.value = "";
      query.focus();
      render();
    });
    shelfView.addEventListener("click", () => { view = "shelf"; render(); });
    tableView.addEventListener("click", () => { view = "table"; render(); });
  } catch (error) {
    status.textContent = `Could not load the book catalog. ${error.message} Try refreshing the page or report a broken catalog link.`;
  }
}
loadCatalog();
