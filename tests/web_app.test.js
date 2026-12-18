const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor() { this.value = ""; this.children = []; this.handlers = {}; this.hidden = false; this.attributes = {}; }
  addEventListener(name, callback) { this.handlers[name] = callback; }
  append(...items) { this.children.push(...items); }
  add(item) { this.children.push(item); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this[name]; }
}

test("browser catalog filters records and opens a book profile", async () => {
  const selectors = ["#query", "#year", "#subject", "#books", "#status", "#profile", "#profile-title", "#profile-meta", "#profile-subjects", "#profile-author-dates", "#profile-rights", "#profile-source-name", "#profile-source", "#profile-source-note", "#profile-year-source"];
  const elements = Object.fromEntries(selectors.map(selector => [selector, new Element()]));
  const document = {
    currentScript: { src: "https://example.github.io/project/web/app.js" },
    querySelector: selector => elements[selector],
    createElement: () => new Element(),
  };
  const csv = "id,title,authors,publication_year,author_birth_years,languages,subjects,source_url,metadata_source_url,source_name,rights_status,retrieved_at,publication_year_source_url,source_note\n" +
    'one,Book One,Author A,1900,1870,en,"solitude;nature",https://example.org/one,https://api.example.org/one,Source,Review,2025-01-01,https://archive.example.org/one,Includes two works.\n' +
    'two,Book Two,Author B,,1880,en,war,not-an-absolute-url,https://api.example.org/two,Source,Review,2025-01-01,,';
  const context = {
    document, location: { href: "https://example.github.io/project/" }, URL,
    Option: function (text, value) { const option = new Element(); option.textContent = text; option.value = value; return option; },
    fetch: async () => ({ ok: true, text: async () => csv }),
  };
  vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), context);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(elements["#books"].children.length, 2);
  elements["#subject"].value = "nature";
  elements["#subject"].handlers.change();
  assert.equal(elements["#books"].children.length, 1);
  elements["#books"].children[0].handlers.click();
  assert.equal(elements["#profile-title"].textContent, "Book One");
  assert.equal(elements["#profile"].hidden, false);
  assert.equal(elements["#profile-source"].href, "https://example.org/one");
  assert.equal(elements["#profile-year-source"].href, "https://archive.example.org/one");
  assert.equal(elements["#profile-source-note"].textContent, "Includes two works.");
  elements["#subject"].value = "";
  elements["#subject"].handlers.change();
  elements["#query"].value = "";
  elements["#query"].handlers.input();
  const secondRow = elements["#books"].children[1];
  secondRow.handlers.keydown({ key: "Enter", preventDefault() {} });
  assert.equal(elements["#profile-title"].textContent, "Book Two");
  assert.match(elements["#profile-meta"].textContent, /Publication year unknown/);
  assert.equal(elements["#profile-source"].hidden, true);
  assert.equal(elements["#profile-source"].href, undefined);
  assert.equal(elements["#profile-year-source"].hidden, true);
  assert.equal(elements["#profile-source-note"].hidden, true);
  elements["#year"].value = "1900";
  elements["#year"].handlers.change();
  assert.equal(elements["#books"].children.length, 1);
  assert.equal(elements["#books"].children[0].children[0].textContent, "Book One");
  elements["#query"].value = "nothing matches";
  elements["#query"].handlers.input();
  assert.match(elements["#status"].textContent, /No matching works/);
  assert.equal(elements["#profile"].hidden, true);
});

test("browser catalog reports an invalid CSV schema", async () => {
  const selectors = ["#query", "#year", "#subject", "#books", "#status", "#profile", "#profile-title"];
  const elements = Object.fromEntries(selectors.map(selector => [selector, new Element()]));
  const document = {
    currentScript: { src: "https://example.github.io/project/web/app.js" },
    querySelector: selector => elements[selector],
    createElement: () => new Element(),
  };
  const context = {
    document, location: { href: "https://example.github.io/project/" }, URL,
    Option: function (text, value) { return Object.assign(new Element(), { textContent: text, value }); },
    fetch: async () => ({ ok: true, text: async () => "id,title\\n1,Only partial data" }),
  };
  vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), context);
  await new Promise(resolve => setImmediate(resolve));
  assert.match(elements["#status"].textContent, /missing required columns/);
  assert.equal(elements["#books"].children.length, 0);
});
