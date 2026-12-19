const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tagName) { this.tagName = tagName; this.value = ""; this.children = []; this.handlers = {}; this.hidden = false; this.attributes = {}; }
  addEventListener(name, callback) { this.handlers[name] = callback; }
  append(...items) { this.children.push(...items); }
  add(item) { this.children.push(item); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this[name]; }
  focus() { this.focused = true; }
  showModal() { this.open = true; }
  close() { this.open = false; }
}

test("browser catalog filters records and opens a book profile", async () => {
  const selectors = ["#query", "#year", "#subject", "#books", "#status", "#profile", "#profile-title", "#profile-meta", "#profile-subjects", "#profile-author-dates", "#profile-rights", "#profile-source-name", "#profile-source", "#profile-source-note", "#profile-year-source", "#shelf", "#table-panel", "#shelf-view", "#table-view", "#view-options", "#filters", "#clear-filters"];
  const elements = Object.fromEntries(selectors.map(selector => [selector, new Element()]));
  const document = {
    currentScript: { src: "https://example.github.io/project/web/app.js" },
    querySelector: selector => elements[selector],
    createElement: tagName => new Element(tagName),
  };
  const csv = "id,title,authors,publication_year,author_birth_years,languages,subjects,source_url,metadata_source_url,source_name,rights_status,retrieved_at,publication_year_source_url,source_note\n" +
    'one,Book One,Author A,1900,1870,en,"solitude;nature",https://example.org/one,https://api.example.org/one,Source,Review,2025-01-01,https://archive.example.org/one,"Includes two works,\r\nincluding ""Book One""."\r\n' +
    'two,Book Two,Author B,,1880,en,war,not-an-absolute-url,https://api.example.org/two,Source,Review,2025-01-01,,';
  const context = {
    document, location: { href: "https://example.github.io/project/" }, URL,
    Option: function (text, value) { const option = new Element(); option.textContent = text; option.value = value; return option; },
    fetch: async () => ({ ok: true, text: async () => csv }),
  };
  vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), context);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(elements["#shelf"].children.length, 2);
  assert.equal(elements["#table-panel"].hidden, true);
  assert.equal(elements["#shelf-view"].attributes["aria-pressed"], "true");
  assert.equal(elements["#filters"].disabled, false);
  assert.equal(elements["#clear-filters"].hidden, true);
  elements["#query"].value = "solitude, Authór";
  elements["#query"].handlers.input();
  assert.equal(elements["#shelf"].children.length, 1, "search terms may come from different fields");
  elements["#subject"].value = "nature";
  elements["#subject"].handlers.change();
  assert.equal(elements["#shelf"].children.length, 1);
  assert.equal(elements["#status"].textContent, "1 work");
  const card = elements["#shelf"].children[0].children[0];
  assert.equal(card.tagName, "button");
  assert.equal(card.children[0].attributes["data-book"], "one");
  card.handlers.click();
  assert.equal(card.focused, true);
  assert.equal(elements["#profile-title"].textContent, "Book One");
  assert.equal(elements["#profile"].open, true);
  assert.equal(elements["#profile-source"].href, "https://example.org/one");
  assert.equal(elements["#profile-year-source"].href, "https://archive.example.org/one");
  assert.equal(elements["#profile-source-note"].textContent, 'Includes two works,\r\nincluding "Book One".');
  elements["#profile"].close();
  elements["#table-view"].handlers.click();
  assert.equal(elements["#table-panel"].hidden, false);
  assert.equal(elements["#shelf"].hidden, true);
  assert.equal(elements["#table-view"].attributes["aria-pressed"], "true");
  assert.equal(elements["#books"].children.length, 1, "view switch preserves the subject filter");
  elements["#subject"].value = "";
  elements["#subject"].handlers.change();
  elements["#query"].value = "";
  elements["#query"].handlers.input();
  const secondButton = elements["#books"].children[1].children[0].children[0];
  assert.equal(secondButton.tagName, "button");
  secondButton.handlers.click();
  assert.equal(elements["#profile-title"].textContent, "Book Two");
  assert.match(elements["#profile-meta"].textContent, /Publication year unknown/);
  assert.equal(elements["#profile-source"].hidden, true);
  assert.equal(elements["#profile-source"].href, undefined);
  assert.equal(elements["#profile-year-source"].hidden, true);
  assert.equal(elements["#profile-source-note"].hidden, true);
  elements["#year"].value = "1900";
  elements["#year"].handlers.change();
  assert.equal(elements["#books"].children.length, 1);
  assert.equal(elements["#books"].children[0].children[0].children[0].textContent, "Book One");
  assert.equal(elements["#profile"].open, false);
  elements["#query"].value = "nothing matches";
  elements["#query"].handlers.input();
  assert.match(elements["#status"].textContent, /No matching works/);
  assert.equal(elements["#table-panel"].hidden, true);
  elements["#shelf-view"].handlers.click();
  assert.equal(elements["#shelf"].hidden, true);
  elements["#clear-filters"].handlers.click();
  assert.equal(elements["#shelf"].children.length, 2);
  assert.equal(elements["#query"].focused, true);
  assert.equal(elements["#year"].value, "");
  assert.equal(elements["#clear-filters"].hidden, true);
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

test("opening index.html directly shows local preview instructions without fetching", async () => {
  const elements = {
    "#status": new Element(),
    "#local-preview-help": Object.assign(new Element(), { hidden: true }),
  };
  await vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), {
    document: {
      currentScript: { src: "file:///project/web/app.js" },
      querySelector: selector => elements[selector],
    },
    URL,
    fetch: () => assert.fail("a file URL must be handled before fetching"),
  });
  assert.match(elements["#status"].textContent, /local HTTP server/);
  assert.equal(elements["#local-preview-help"].hidden, false);
});

function atlasPage(atlasUrl, fetch) {
  const html = fs.readFileSync("atlas.html", "utf8");
  const elements = Object.fromEntries([...html.matchAll(/\bid="(atlas-[^"]+)"/g)]
    .map(([, id]) => [id, new Element()]));
  elements["atlas-main"].dataset = { atlasUrl };
  const document = {
    baseURI: "https://example.github.io/project/atlas.html",
    getElementById: id => elements[id],
    createElement: tag => Object.assign(new Element(tag), { style: {} }),
  };
  vm.runInNewContext(fs.readFileSync("web/atlas.js", "utf8"), {
    document, fetch, URL, Option: function (text, value) { return { text, value }; },
  });
  return elements;
}

function atlasFixture() {
  const editions = ["First", "Second", "Third"].map((title, index, titles) => ({
    id: title.toLowerCase(), title, x: index, y: 0, passage_count: 3, neighbors_retained: 1,
    source: index === 0 ? "https://example.org/first" : "javascript:void(0)",
    rights_basis: "Original fixture",
    neighbors: [{ id: titles[(index + 1) % 3].toLowerCase(), cosine: 0.8 }],
  }));
  return {
    schema_version: 1, projection: "classical-mds-unit-chord-v1", neighbors_k: 1, editions,
    umap: { seed: 0, points: Object.fromEntries(editions.map(row => [
      row.id, { x: 0, y: row.x, neighbors_retained: 1 },
    ])) },
  };
}

test("static atlas opens local layouts and keeps full-vector neighbors when filtered", async () => {
  const elements = atlasPage("", () => assert.fail("a local-only page must not fetch an atlas"));
  const atlas = atlasFixture();
  async function open(data) {
    elements["atlas-file"].files = [{ text: async () => JSON.stringify(data) }];
    await elements["atlas-file"].handlers.change();
  }
  await open(atlas);
  assert.equal(elements["atlas-load-status"].textContent, "");
  assert.equal(elements["atlas-explorer"].hidden, false);
  assert.equal(elements["atlas-layout"].value, "mds");
  assert.equal(elements["atlas-title"].textContent, "First");
  assert.equal(elements["atlas-source"].href, "https://example.org/first");
  assert.equal(elements["atlas-map"].children[0].style.left, "6%");

  elements["atlas-layout"].value = "umap";
  elements["atlas-layout"].handlers.change();
  assert.equal(elements["atlas-map"].children[0].style.left, "50%");
  assert.match(elements["atlas-map-status"].textContent, /UMAP \(seed 0\)/);
  elements["atlas-filter"].value = "first";
  elements["atlas-filter"].handlers.input();
  assert.equal(elements["atlas-map"].children.length, 1);
  assert.equal(elements["atlas-map"].children[0].style.left, "50%");
  elements["atlas-neighbors"].children[0].children[0].handlers.click();
  assert.equal(elements["atlas-title"].textContent, "Second");
  assert.equal(elements["atlas-title"].focused, true);
  assert.equal(elements["atlas-source"].hidden, true);
  assert.equal(elements["atlas-filter"].value, "");
  assert.equal(elements["atlas-map"].children.length, 3);

  await open({ ...atlas, umap: { seed: 0, points: { first: { x: 1, y: 2, neighbors_retained: 1 } } } });
  assert.match(elements["atlas-load-status"].textContent, /must cover the same editions/);
  assert.equal(elements["atlas-title"].textContent, "Second");
  await open({ ...atlas, umap: undefined });
  assert.equal(elements["atlas-layout-control"].hidden, true);
  assert.equal(elements["atlas-title"].textContent, "First");
  elements["atlas-filter"].value = "no edition";
  elements["atlas-filter"].handlers.input();
  assert.equal(elements["atlas-map"].hidden, true);
  assert.equal(elements["atlas-profile"].hidden, true);
});

test("bundled atlas loads from the site subdirectory and respects a newer local selection", async () => {
  const atlas = atlasFixture();
  const response = { ok: true, text: async () => JSON.stringify(atlas) };
  const bundled = atlasPage("data/atlas.json", async url => {
    assert.equal(url.href, "https://example.github.io/project/data/atlas.json");
    return response;
  });
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(bundled["atlas-load-status"].textContent, "");
  assert.equal(bundled["atlas-map"].children.length, 3);
  assert.equal(bundled["atlas-layout"].value, "mds");

  let finishFetch;
  const concurrent = atlasPage("data/atlas.json", () => new Promise(resolve => { finishFetch = resolve; }));
  const local = atlasFixture();
  local.editions[0].title = "Local edition";
  concurrent["atlas-file"].files = [{ text: async () => JSON.stringify(local) }];
  await concurrent["atlas-file"].handlers.change();
  finishFetch(response);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(concurrent["atlas-title"].textContent, "Local edition");

  const missing = atlasPage("data/atlas.json", async () => ({ ok: false, status: 404 }));
  await new Promise(resolve => setImmediate(resolve));
  assert.match(missing["atlas-load-status"].textContent, /HTTP 404/);
  missing["atlas-file"].files = [{ text: async () => JSON.stringify(local) }];
  await missing["atlas-file"].handlers.change();
  assert.equal(missing["atlas-title"].textContent, "Local edition");
  assert.equal(missing["atlas-load-status"].textContent, "");
});
