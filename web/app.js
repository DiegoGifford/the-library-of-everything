const catalogUrl = new URL("../data/sample/books.csv", document.currentScript.src);
const parseCsv = (text) => {
  const rows = text.trim().split(/\r?\n/).map(line => line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(cell => cell.replace(/^"|"$/g, "").replaceAll('""', '"')));
  const [headers, ...records] = rows;
  return records.map(row => Object.fromEntries(headers.map((header, i) => [header, row[i] ?? ""])));
};
const query = document.querySelector("#query"), year = document.querySelector("#year"), body = document.querySelector("#books"), status = document.querySelector("#status");
let books = [];
function render() {
  const q = query.value.toLowerCase();
  const results = books.filter(book => (!year.value || book.publication_year === year.value) && [book.title, book.authors, book.subjects].join(" ").toLowerCase().includes(q));
  body.replaceChildren(...results.map(book => {
    const row = document.createElement("tr");
    for (const value of [book.title, book.authors, book.publication_year || "Unknown", book.subjects]) {
      const cell = document.createElement("td"); cell.textContent = value; row.append(cell);
    }
    return row;
  }));
  status.textContent = results.length ? `${results.length} works` : "No matching works. Publication years marked unknown remain searchable.";
}
fetch(catalogUrl).then(response => { if (!response.ok) throw Error(`Catalog request failed (${response.status})`); return response.text(); }).then(text => {
  books = parseCsv(text); [...new Set(books.map(book => book.publication_year).filter(Boolean))].sort().forEach(value => year.add(new Option(value, value)));
  render(); query.addEventListener("input", render); year.addEventListener("change", render);
}).catch(error => { status.textContent = `Could not load catalog: ${error.message}`; });
