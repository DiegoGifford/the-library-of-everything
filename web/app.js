const catalogUrl = new URL("../data/sample/books.csv", document.currentScript.src);
const requiredColumns = ["id", "title", "authors", "publication_year", "author_birth_years", "subjects", "source_url", "source_name", "rights_status"];
const parseCsv = (text) => {
  const rows = text.trim().split(/\r?\n/).map(line => line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(cell => cell.replace(/^"|"$/g, "").replaceAll('""', '"')));
  const [headers, ...records] = rows;
  if (!requiredColumns.every(column => headers.includes(column))) throw Error("Catalog is missing required columns.");
  if (records.some(row => row.length !== headers.length)) throw Error("Catalog contains a malformed row.");
  return records.map(row => Object.fromEntries(headers.map((header, i) => [header, row[i] ?? ""])));
};
const query = document.querySelector("#query"), year = document.querySelector("#year"), subject = document.querySelector("#subject"), body = document.querySelector("#books"), status = document.querySelector("#status");
const profile = document.querySelector("#profile");
let books = [];
let selectedBook;

function showProfile(book) {
  selectedBook = book;
  profile.hidden = false;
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

function render() {
  const q = query.value.trim().toLowerCase();
  const results = books.filter(book =>
    (!year.value || book.publication_year === year.value)
    && (!subject.value || book.subjectList.includes(subject.value))
    && [book.title, book.authors, book.subjects].join(" ").toLowerCase().includes(q)
  );
  body.replaceChildren(...results.map(book => {
    const row = document.createElement("tr");
    row.tabIndex = 0; row.setAttribute("role", "button"); row.setAttribute("aria-label", `View ${book.title}`);
    row.addEventListener("click", () => showProfile(book));
    row.addEventListener("keydown", event => { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); showProfile(book); } });
    for (const value of [book.title, book.authors, book.publication_year || "Unknown", book.subjects]) {
      const cell = document.createElement("td"); cell.textContent = value; row.append(cell);
    }
    return row;
  }));
  status.textContent = results.length ? `${results.length} works` : "No matching works. Publication years marked unknown remain searchable.";
  if (!results.includes(selectedBook)) profile.hidden = true;
}
fetch(catalogUrl).then(response => { if (!response.ok) throw Error(`Catalog request failed (${response.status})`); return response.text(); }).then(text => {
  books = parseCsv(text).map(book => ({
    ...book,
    subjectList: book.subjects.split(";").map(value => value.trim()).filter(Boolean),
  }));
  [...new Set(books.map(book => book.publication_year).filter(Boolean))].sort().forEach(value => year.add(new Option(value, value)));
  [...new Set(books.flatMap(book => book.subjectList))].sort().forEach(value => subject.add(new Option(value, value)));
  render(); query.addEventListener("input", render); year.addEventListener("change", render); subject.addEventListener("change", render);
}).catch(error => { status.textContent = `Could not load the book catalog. ${error.message} Try refreshing the page or report a broken catalog link.`; });
