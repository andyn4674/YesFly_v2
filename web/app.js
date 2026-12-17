import { createBasemap, isActive, isTimed } from "./basemap.js";

const get = (id) => document.getElementById(id);
const map = get("map");
const basemapContainer = get("basemap");
const mapPanel = map.closest(".map-panel");
const flightForm = get("flight-form");
const result = get("result-content");
const check = get("check");
const flightPanel = get("flight-panel");
const sheetToggle = get("sheet-toggle");
const layersToggle = get("layers-toggle");
const SVG_NS = "http://www.w3.org/2000/svg";
const headings = {
  restriction_applies: "Restriction applies",
  no_restriction_found: "No restriction found in sample data",
  unknown: "Coverage unknown",
};
const fields = ["latitude", "longitude", "plannedAt", "altitudeFtAgl"];
const pinHeadings = {
  restriction_applies: "Restricted",
  no_restriction_found: "Sample check complete",
  unknown: "Coverage unknown",
};
const viewCenter = [400, 300];
const airportCoordinates = [-97.6699, 30.1945];
let geoCenter;
let scale;
let selected;
let dataset;
let request;
let hasChecked = false;
let pointerStart;
let basemap;
let mapResult;

new ResizeObserver(() => {
  mapPanel.style.setProperty("--sheet-height", flightPanel.getBoundingClientRect().height + "px");
}).observe(flightPanel);

function setSheetCollapsed(collapsed) {
  flightPanel.classList.toggle("collapsed", collapsed);
  sheetToggle.setAttribute("aria-expanded", String(!collapsed));
  sheetToggle.setAttribute("aria-label", (collapsed ? "Expand" : "Collapse") + " flight check panel");
}

function showPanel(view) {
  flightPanel.dataset.view = view;
  setSheetCollapsed(false);
}

function showFlightForm() {
  flightForm.hidden = false;
  get("flight-summary").hidden = true;
  showPanel("form");
}

function summarizeFlight(plannedAt, altitudeFtAgl) {
  const time = plannedAt.replace("T", " ").replace(/:00(?:\.000)?Z$/, " UTC").replace(/Z$/, " UTC");
  get("flight-summary-details").textContent = time + " · " + altitudeFtAgl + " ft AGL";
  get("flight-summary").hidden = false;
  flightForm.hidden = true;
  showPanel("result");
  get("flight-panel-body").scrollTop = 0;
}

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function svgPath(geometry, style) {
  const path = document.createElementNS(SVG_NS, "path");
  const commands = polygons(geometry).flatMap((polygon) => polygon.map((ring) => {
    const points = ring.map(project).map((position) => position.join(" "));
    return "M" + points.join("L") + "Z";
  }));
  path.setAttribute("d", commands.join(" "));
  path.setAttribute("class", "map-layer " + style);
  return path;
}

function polygons(geometry) {
  if (geometry.type === "Polygon") return [geometry.coordinates];
  if (geometry.type === "MultiPolygon") return geometry.coordinates;
  throw new Error("Unsupported demo geometry");
}

function project([longitude, latitude]) {
  return [
    viewCenter[0] + (longitude - geoCenter[0]) * scale[0],
    viewCenter[1] - (latitude - geoCenter[1]) * scale[1],
  ];
}

function positionMarker(id, coordinates) {
  get(id).setAttribute("transform", "translate(" + project(coordinates).join(" ") + ")");
  get(id).removeAttribute("hidden");
}

function plannedInstant() {
  const value = get("plannedAt").value;
  if (!value) return null;
  const date = new Date(value + "Z");
  if (!Number.isFinite(date.getTime())) return null;
  const instant = date.toISOString();
  return /^\d{4}-/.test(instant) ? instant : null;
}

function updateTimedLayers() {
  const instant = plannedInstant();
  basemap?.setTime(instant);
  const legend = get("timed-legend");
  legend.replaceChildren();
  for (const rule of dataset?.restrictions.filter(isTimed) ?? []) {
    const active = isActive(rule, instant);
    get("layer-" + rule.id).classList.toggle("inactive", Boolean(instant && !active));
    const formatDate = (time) => time?.replace("T", " ").replace(/:00Z$/, " UTC").replace(/Z$/, " UTC");
    const from = formatDate(rule.startsAt) ?? "Open start";
    const until = formatDate(rule.endsAt) ?? "Open end";
    const state = instant ? (active ? " · Active at selected time" : " · Inactive at selected time") : "";
    legend.append(element("p", rule.maxAltitudeFtAgl + " ft AGL · " + from + " – " + until + state));
  }
}

function addLegendItem(text, style) {
  const item = element("li");
  item.append(element("span", "", "swatch " + style), text);
  get("legend").append(item);
}

function renderMap(data) {
  const coverage = data.coverage.geometry;
  const points = polygons(coverage).flat(2);
  const longitude = points.map(([x]) => x);
  const latitude = points.map(([, y]) => y);
  geoCenter = [(Math.min(...longitude) + Math.max(...longitude)) / 2, (Math.min(...latitude) + Math.max(...latitude)) / 2];
  const width = Math.max(...longitude) - Math.min(...longitude);
  const height = Math.max(...latitude) - Math.min(...latitude);
  const longitudeRatio = Math.cos(geoCenter[1] * Math.PI / 180);
  const factor = Math.min(610 / (width * longitudeRatio), 445 / height);
  if (!Number.isFinite(factor) || width <= 0 || height <= 0) throw new Error("Invalid coverage extent");
  scale = [factor * longitudeRatio, factor];

  const layers = get("layers");
  layers.replaceChildren(svgPath(coverage, "coverage"));
  get("legend").replaceChildren();
  addLegendItem("Demo coverage", "coverage");
  const staticRules = data.restrictions.filter((rule) => !isTimed(rule))
    .sort((left, right) => left.maxAltitudeFtAgl - right.maxAltitudeFtAgl);
  staticRules.forEach((rule, index) => {
    const style = index % 2 === 0 ? "static-a" : "static-b";
    const path = svgPath(rule.geometry, style);
    path.id = "layer-" + rule.id;
    layers.append(path);
    addLegendItem(rule.maxAltitudeFtAgl + " ft AGL", style);
  });
  for (const rule of data.restrictions.filter(isTimed)) {
    const path = svgPath(rule.geometry, "timed");
    path.id = "layer-" + rule.id;
    layers.append(path);
    addLegendItem("Timed sample limit", "timed");
  }
  dataset = data;
  updateTimedLayers();
  positionMarker("airport", airportCoordinates);
  if (selected) positionMarker("pin", [selected.longitude, selected.latitude]);
  return [[Math.min(...longitude), Math.min(...latitude)], [Math.max(...longitude), Math.max(...latitude)]];
}

function basemapUnavailable() {
  basemap = undefined;
  mapPanel.classList.remove("has-basemap");
  basemapContainer.setAttribute("aria-hidden", "true");
  map.hidden = false;
  get("basemap-note").hidden = true;
  get("map-camera").hidden = true;
  get("basemap-status").hidden = false;
  get("map-help").textContent = "Select a point on the map to place or move your pin.";
}

function showBasemap(controller) {
  basemap = controller;
  mapPanel.classList.add("has-basemap");
  basemapContainer.setAttribute("aria-hidden", "false");
  map.hidden = true;
  get("basemap-note").hidden = false;
  get("map-camera").hidden = false;
  get("basemap-status").hidden = true;
  get("map-help").textContent = "Pan or zoom the map. Select a point to place a pin, or drag it to move it.";
  if (selected) basemap.setPin(selected.latitude, selected.longitude);
  basemap.setTime(plannedInstant());
  if (mapResult) basemap.setResult(mapResult.matchedRestrictionIds, pinHeadings[mapResult.status]);
}

async function loadMap() {
  const status = get("layer-status");
  status.hidden = false;
  status.textContent = "Loading demo map layers…";
  let bounds;
  try {
    const response = await fetch("/demo-data.json");
    if (!response.ok) throw new Error("Demo layers request failed");
    bounds = renderMap(await response.json());
    status.hidden = true;
  } catch {
    dataset = undefined;
    get("layers").replaceChildren();
    get("legend").replaceChildren();
    get("timed-legend").replaceChildren();
    const retry = element("button", "Retry map", "secondary");
    retry.type = "button";
    retry.addEventListener("click", loadMap);
    status.replaceChildren(document.createTextNode("Could not load demo map layers"), retry);
    return;
  }
  try {
    createBasemap(basemapContainer, dataset, bounds, {
      onPick: setPin,
      onReady: showBasemap,
      onUnavailable: basemapUnavailable,
    });
  } catch {
    basemapUnavailable();
  }
}

function showStatus(state, heading, reason) {
  const status = element("div", "", "result-status");
  status.dataset.state = state;
  const title = element("h3", heading);
  title.tabIndex = -1;
  status.append(title);
  if (reason) status.append(element("p", reason));
  result.replaceChildren(status);
  return title;
}

function addResultList(title, values) {
  if (!values.length) return;
  const section = element("div", "", "result-list");
  const list = element("ul");
  list.append(...values.map((value) => element("li", value)));
  section.append(element("h3", title), list);
  result.append(section);
}

function showResponse(data, plannedAt, altitudeFtAgl) {
  if (!Object.hasOwn(headings, data?.status) || typeof data.reason !== "string"
    || !Array.isArray(data.matchedRestrictionIds) || !data.matchedRestrictionIds.every((id) => typeof id === "string")
    || !Array.isArray(data.sources) || !data.sources.every((source) => typeof source?.name === "string")) {
    throw new Error("Unexpected flight check response");
  }
  const title = showStatus(data.status, headings[data.status], data.reason);
  addResultList("Sources", data.sources.map(({ name }) => name));
  if (!data.sources.length) result.append(element("p", "No sources checked.", "source-empty"));
  addResultList("Applicable sample rules", data.matchedRestrictionIds.map((id) => {
    const rule = dataset?.restrictions.find((item) => item.id === id);
    return rule ? rule.description : id;
  }));
  result.append(element("p", "Map information only. This is not FAA authorization.", "result-note"));
  for (const id of data.matchedRestrictionIds) get("layer-" + id)?.classList.add("applies");
  const pinStatus = get("pin-status");
  pinStatus.textContent = pinHeadings[data.status];
  pinStatus.removeAttribute("hidden");
  mapResult = data;
  basemap?.setResult(data.matchedRestrictionIds, pinHeadings[data.status]);
  summarizeFlight(plannedAt, altitudeFtAgl);
  title.focus({ preventScroll: true });
  title.parentElement.scrollIntoView({ block: "nearest" });
}

function clearError(field) {
  get(field).removeAttribute("aria-invalid");
  get(field + "-error").textContent = "";
}

function showValidation(errors, message, focus) {
  showFlightForm();
  showStatus("validation", "Check the highlighted fields.", message);
  const invalidFields = fields.filter((field) => errors[field]);
  for (const field of invalidFields) {
    get(field).setAttribute("aria-invalid", "true");
    get(field + "-error").textContent = errors[field];
  }
  if (focus === "latitude" || ["latitude", "longitude"].includes(invalidFields[0])) {
    get("coordinate-controls").open = true;
  }
  const target = focus ?? invalidFields[0];
  if (target) get(target).focus();
}

function clearMapResult() {
  mapResult = undefined;
  basemap?.setResult();
  get("pin-status").setAttribute("hidden", "");
  for (const layer of map.querySelectorAll(".applies")) layer.classList.remove("applies");
}

function selectionEdited() {
  request?.abort();
  request = undefined;
  check.disabled = false;
  check.textContent = "Check flight";
  clearMapResult();
  if (hasChecked) result.replaceChildren(element("p", "Flight details changed. Run a new check.", "muted"));
}

function setPin(latitude, longitude) {
  selected = { latitude, longitude };
  get("latitude").value = latitude;
  get("longitude").value = longitude;
  clearError("latitude");
  clearError("longitude");
  get("location-error").textContent = "";
  const coordinate = (number, positive, negative) => Math.abs(number).toFixed(5) + "° " + (number < 0 ? negative : positive);
  get("selection").textContent = coordinate(latitude, "N", "S") + ", " + coordinate(longitude, "E", "W");
  if (dataset) positionMarker("pin", [longitude, latitude]);
  basemap?.setPin(latitude, longitude);
  showFlightForm();
  selectionEdited();
  if (!hasChecked) result.replaceChildren(element("p", "Ready to check.", "muted"));
}

function setPinFromFields() {
  const latitude = get("latitude").valueAsNumber;
  const longitude = get("longitude").valueAsNumber;
  const errors = {};
  clearError("latitude");
  clearError("longitude");
  if (!Number.isFinite(latitude) || Math.abs(latitude) > 90) errors.latitude = "Enter a latitude from −90 to 90.";
  if (!Number.isFinite(longitude) || Math.abs(longitude) > 180) errors.longitude = "Enter a longitude from −180 to 180.";
  if (Object.keys(errors).length) {
    for (const [field, message] of Object.entries(errors)) {
      get(field).setAttribute("aria-invalid", "true");
      get(field + "-error").textContent = message;
    }
    get(Object.keys(errors)[0]).focus();
    return;
  }
  setPin(latitude, longitude);
}

map.addEventListener("pointerdown", (event) => {
  if (event.isPrimary && event.button === 0) pointerStart = [event.clientX, event.clientY];
});
map.addEventListener("pointercancel", () => { pointerStart = undefined; });
map.addEventListener("click", (event) => {
  if (!dataset || !pointerStart) return;
  const distance = Math.hypot(event.clientX - pointerStart[0], event.clientY - pointerStart[1]);
  pointerStart = undefined;
  if (distance > 8) return;
  const matrix = map.getScreenCTM();
  if (!matrix) return;
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
  if (point.x < 0 || point.y < 0 || point.x > 800 || point.y > 600) return;
  setPin(geoCenter[1] - (point.y - viewCenter[1]) / scale[1], geoCenter[0] + (point.x - viewCenter[0]) / scale[0]);
});

get("set-pin").addEventListener("click", setPinFromFields);
get("zoom-in").addEventListener("click", () => basemap?.zoomBy(1));
get("zoom-out").addEventListener("click", () => basemap?.zoomBy(-1));
get("reset-map").addEventListener("click", () => basemap?.reset());
get("edit-flight").addEventListener("click", () => {
  showFlightForm();
  get("plannedAt").focus();
});
sheetToggle.addEventListener("click", () => setSheetCollapsed(sheetToggle.getAttribute("aria-expanded") === "true"));
layersToggle.addEventListener("click", () => {
  const open = layersToggle.getAttribute("aria-expanded") !== "true";
  layersToggle.setAttribute("aria-expanded", String(open));
  get("map-key").classList.toggle("is-open", open);
});
get("coordinate-controls").addEventListener("toggle", (event) => {
  if (event.currentTarget.open && flightPanel.dataset.view === "peek") showFlightForm();
});
for (const field of ["latitude", "longitude"]) {
  get(field).addEventListener("input", () => clearError(field));
  get(field).addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      setPinFromFields();
    }
  });
}

for (const field of ["plannedAt", "altitudeFtAgl"]) {
  get(field).addEventListener("input", () => {
    clearError(field);
    selectionEdited();
    if (field === "plannedAt") updateTimedLayers();
  });
}

flightForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (request) return;
  hasChecked = true;
  fields.forEach(clearError);
  get("location-error").textContent = "";
  const plannedAt = plannedInstant();
  const altitudeFtAgl = get("altitudeFtAgl").valueAsNumber;
  const errors = {};
  if (!plannedAt) errors.plannedAt = "Enter a valid planned flight time in UTC.";
  if (!Number.isFinite(altitudeFtAgl) || altitudeFtAgl < 0) errors.altitudeFtAgl = "Enter an altitude of zero or more feet AGL.";
  if (!selected) get("location-error").textContent = "Place a pin on the map or enter coordinates.";
  if (!selected || Object.keys(errors).length) {
    showValidation(errors, "", selected ? undefined : "latitude");
    return;
  }

  const controller = new AbortController();
  request = controller;
  check.disabled = true;
  check.textContent = "Checking flight…";
  clearMapResult();
  showStatus("loading", "Checking flight…");
  try {
    const response = await fetch("/api/flight-check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...selected, plannedAt, altitudeFtAgl }),
      signal: controller.signal,
    });
    const body = await response.json();
    if (request !== controller) return;
    if (response.status === 400 && body?.error?.code === "invalid_request"
      && typeof body.error.message === "string" && body.error.fields && typeof body.error.fields === "object") {
      showValidation(body.error.fields, body.error.message);
    } else {
      if (!response.ok) throw new Error("Flight check failed");
      showResponse(body, plannedAt, altitudeFtAgl);
    }
  } catch {
    if (request === controller) {
      showStatus("error", "Could not check flight", "Try again.");
      const retry = element("button", "Try again", "secondary");
      retry.type = "button";
      retry.addEventListener("click", () => flightForm.requestSubmit());
      result.append(retry);
    }
  } finally {
    if (request === controller) {
      request = undefined;
      check.disabled = false;
      check.textContent = "Check flight";
    }
  }
});

loadMap();
