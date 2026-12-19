const projectionNames = new Map([
  ["classical-mds-unit-chord-v1", "Classical MDS"],
  ["metric-mds-squared-unit-chord-v1", "Refined MDS"],
]);

function fitMap(points) {
  // Use the same scale on both axes and keep point locations fixed when filtering.
  const bound = points.reduce((max, p) => Math.max(max, Math.abs(p.x), Math.abs(p.y)), 0) || 1;
  const scaled = points.map(p => ({ x: p.x / bound, y: p.y / bound }));
  let left = Infinity, right = -Infinity, bottom = Infinity, top = -Infinity;
  for (const { x, y } of scaled) {
    left = Math.min(left, x);
    right = Math.max(right, x);
    bottom = Math.min(bottom, y);
    top = Math.max(top, y);
  }
  const extent = Math.max(right - left, top - bottom) || 1;
  return scaled.map(({ x, y }) => [
    50 + 88 * ((x - (left + right) / 2) / extent),
    50 - 88 * ((y - (bottom + top) / 2) / extent),
  ]);
}

function readAtlas(raw) {
  const data = JSON.parse(raw);
  const k = data?.neighbors_k;
  if (data?.schema_version !== 1 || !projectionNames.has(data.projection)
      || !Array.isArray(data.editions) || !Number.isSafeInteger(k) || k < 1 || data.editions.length <= k) {
    throw Error("Choose a version 1 export from the atlas builder.");
  }
  const validPoint = row => Number.isFinite(row?.x) && Number.isFinite(row?.y)
    && Number.isSafeInteger(row.neighbors_retained) && row.neighbors_retained >= 0 && row.neighbors_retained <= k;
  const editions = new Map();
  for (const [index, row] of data.editions.entries()) {
    if (!validPoint(row) || typeof row.id !== "string" || !row.id.trim() || editions.has(row.id)
        || typeof row.title !== "string" || !row.title.trim() || typeof row.source !== "string"
        || typeof row.rights_basis !== "string" || !Number.isSafeInteger(row.passage_count) || row.passage_count < 0) {
      throw Error("The export contains a malformed or duplicate edition.");
    }
    editions.set(row.id, { ...row, index });
  }
  for (const row of editions.values()) {
    if (!Array.isArray(row.neighbors) || row.neighbors.length !== k
        || new Set(row.neighbors.map(neighbor => neighbor?.id)).size !== k
        || row.neighbors.some(neighbor => !editions.has(neighbor?.id) || neighbor.id === row.id
          || !Number.isFinite(neighbor.cosine) || Math.abs(neighbor.cosine) > 1)) {
      throw Error("The export contains an invalid edition neighbor list.");
    }
  }

  function layout(name, points) {
    const kept = points.reduce((sum, point) => sum + point.neighbors_retained, 0);
    return { name, positions: fitMap(points), retention: Math.round(100 * kept / (points.length * k)) };
  }

  const layouts = { mds: layout(projectionNames.get(data.projection), data.editions) };
  if (data.umap != null) {
    const points = [...editions.keys()].map(id => data.umap.points?.[id]);
    if (!Number.isSafeInteger(data.umap.seed) || !points.every(validPoint)
        || Object.keys(data.umap.points).length !== editions.size) {
      throw Error("The UMAP layout must cover the same editions as MDS.");
    }
    layouts.umap = layout(`UMAP (seed ${data.umap.seed})`, points);
  }
  return { editions, layouts, k };
}

const get = id => document.getElementById(id);
const fileInput = get("atlas-file");
const filter = get("atlas-filter");
const picker = get("atlas-edition");
const projection = get("atlas-layout");
const plot = get("atlas-map");
const profile = get("atlas-profile");
const title = get("atlas-title");
const source = get("atlas-source");
const neighbors = get("atlas-neighbors");
let atlas;
let selected;
let loadSequence = 0;

function selectEdition(id) {
  selected = id;
  if (!atlas.editions.get(id).title.toLowerCase().includes(filter.value.trim().toLowerCase())) filter.value = "";
  renderAtlas();
  title.focus();
}

function renderAtlas() {
  const { editions, layouts, k } = atlas;
  const active = layouts[projection.value];
  const query = filter.value.trim().toLowerCase();
  const visible = [...editions.values()].filter(row => row.title.toLowerCase().includes(query));
  if (!visible.some(row => row.id === selected)) selected = visible[0]?.id;
  picker.replaceChildren(...visible.map(row => new Option(`${row.title} (${row.id})`, row.id)));
  picker.value = selected ?? "";
  picker.disabled = !visible.length;
  profile.hidden = !visible.length;
  plot.hidden = !visible.length;
  get("atlas-map-status").textContent = visible.length
    ? `${visible.length} of ${editions.size} editions · ${active.name} · ${active.retention}% of top-${k} neighbors retained across the map`
    : "No atlas editions match that title.";
  if (!visible.length) return;

  plot.replaceChildren(...visible.map(row => {
    const point = document.createElement("button");
    const [x, y] = active.positions[row.index];
    point.type = "button";
    point.className = "atlas-point";
    // The edition select exposes the same choices in one keyboard stop.
    point.tabIndex = -1;
    point.title = row.title;
    point.setAttribute("aria-label", `Select ${row.title}`);
    point.setAttribute("aria-pressed", row.id === selected);
    point.style.left = `${x}%`;
    point.style.top = `${y}%`;
    point.addEventListener("click", () => selectEdition(row.id));
    return point;
  }));

  const row = editions.get(selected);
  title.textContent = row.title;
  get("atlas-passage-count").textContent = `${row.passage_count.toLocaleString()} passages analyzed`;
  get("atlas-rights").textContent = row.rights_basis;
  let url;
  try { url = new URL(row.source); } catch { /* Some local fixtures have plain-text sources. */ }
  source.hidden = !url || !["https:", "http:"].includes(url.protocol) || Boolean(url.username || url.password);
  if (source.hidden) source.removeAttribute("href");
  else source.href = url.href;
  neighbors.replaceChildren(...row.neighbors.map(({ id, cosine }) => {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "table-title";
    button.textContent = editions.get(id).title;
    button.addEventListener("click", () => selectEdition(id));
    item.append(button, ` · ${cosine.toFixed(3)} similarity`);
    return item;
  }));
}

async function openAtlas(read) {
  const sequence = ++loadSequence;
  const status = get("atlas-load-status");
  try {
    const loaded = readAtlas(await read());
    if (loadSequence !== sequence) return;
    atlas = loaded;
    selected = undefined;
    filter.value = "";
    projection.value = "mds";
    get("atlas-layout-control").hidden = !atlas.layouts.umap;
    get("atlas-explorer").hidden = false;
    status.textContent = "";
    renderAtlas();
  } catch (error) {
    if (loadSequence === sequence) status.textContent = `Could not open the atlas. ${error.message}`;
  }
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];
  if (file) return openAtlas(() => file.text());
});
filter.addEventListener("input", renderAtlas);
picker.addEventListener("change", () => { selected = picker.value; renderAtlas(); });
projection.addEventListener("change", renderAtlas);

const bundledUrl = get("atlas-main").dataset?.atlasUrl;
if (bundledUrl) {
  get("atlas-load-status").textContent = "Loading the bundled atlas…";
  openAtlas(async () => {
    const response = await fetch(new URL(bundledUrl, document.baseURI));
    if (!response.ok) throw Error(`The bundled file returned HTTP ${response.status}.`);
    return response.text();
  });
}
