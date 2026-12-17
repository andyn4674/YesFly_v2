const libertyStyle = "https://tiles.openfreemap.org/styles/liberty";
const pinClickDelay = 450;
const activeOutline = "#9b1c1c";
const staticColors = [
  { fill: "#b182d9", line: "#6e3aa1" },
  { fill: "#d0b6e6", line: "#8055a8" },
];

export function isTimed(rule) {
  return rule.startsAt !== null || rule.endsAt !== null;
}

export function isActive(rule, instant) {
  return !instant || ((!rule.startsAt || Date.parse(instant) >= Date.parse(rule.startsAt))
    && (!rule.endsAt || Date.parse(instant) < Date.parse(rule.endsAt)));
}

function hatchImage() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 12;
  const context = canvas.getContext("2d");
  context.strokeStyle = "#c36b0b";
  context.lineWidth = 2;
  context.beginPath();
  context.moveTo(0, 12);
  context.lineTo(12, 0);
  context.stroke();
  return context.getImageData(0, 0, 12, 12);
}

function addArea(map, id, geometry, fill, line, before) {
  map.addSource(id, { type: "geojson", data: { type: "Feature", geometry, properties: {} } });
  map.addLayer({ id: id + "-fill", type: "fill", source: id, paint: fill }, before);
  map.addLayer({ id: id + "-line", type: "line", source: id, paint: line }, before);
}

function addDemoLayers(map, data) {
  const firstSymbol = map.getStyle().layers.find((layer) => layer.type === "symbol")?.id;
  addArea(map, "demo-coverage", data.coverage.geometry,
    { "fill-color": "#fff", "fill-opacity": 0.08 },
    { "line-color": "#5b6168", "line-width": 2, "line-dasharray": [3, 2] },
    firstSymbol);

  const staticRules = data.restrictions.filter((rule) => !isTimed(rule))
    .sort((left, right) => left.maxAltitudeFtAgl - right.maxAltitudeFtAgl);
  map.addImage("demo-time-hatch", hatchImage());
  return [...staticRules, ...data.restrictions.filter(isTimed)].map((rule, index) => {
    const id = "demo-rule-" + index;
    const timed = isTimed(rule);
    const color = timed ? { line: "#ac5706" } : staticColors[index % staticColors.length];
    const fill = timed ? { "fill-pattern": "demo-time-hatch", "fill-opacity": 0.8 }
      : { "fill-color": color.fill, "fill-opacity": 0.43 };
    addArea(map, id, rule.geometry, fill, { "line-color": color.line, "line-width": 2 }, firstSymbol);
    return { id, rule, color, timed };
  });
}

export function createBasemap(container, data, bounds, { onPick, onReady, onUnavailable }) {
  const { Map, Marker, ScaleControl } = globalThis.maplibregl;
  const map = new Map({
    container,
    style: libertyStyle,
    bounds,
    fitBoundsOptions: { padding: 24, maxZoom: 15 },
    attributionControl: { compact: false },
    dragRotate: false,
    touchPitch: false,
    renderWorldCopies: false,
  });
  map.addControl(new ScaleControl({ unit: "nautical", maxWidth: 80 }), "bottom-right");
  map.touchZoomRotate.disableRotation();
  const marker = new Marker({ color: "#1456d9", draggable: true });
  const markerElement = marker.getElement();
  markerElement.setAttribute("aria-label", "Selected flight pin");
  const badge = document.createElement("span");
  badge.className = "basemap-pin-status";
  badge.hidden = true;
  markerElement.append(badge);
  let areas = [];
  let unavailable = false;
  let hasPin = false;
  let pendingClick;

  const pick = (point) => onPick(point.lat, point.wrap().lng);
  const cancelClick = () => clearTimeout(pendingClick);
  map.on("click", ({ lngLat, originalEvent }) => {
    cancelClick();
    // Allow the camera's double-click or double-tap handler to claim the gesture.
    if (originalEvent.detail <= 1) pendingClick = setTimeout(() => pick(lngLat), pinClickDelay);
  });
  map.on("dblclick", cancelClick);
  map.on("movestart", cancelClick);
  marker.on("dragstart", cancelClick);
  marker.on("dragend", () => pick(marker.getLngLat()));

  function reset() {
    const padding = Math.min(32, Math.floor(container.clientHeight / 5));
    map.fitBounds(bounds, { padding, maxZoom: 15, duration: 0 });
  }

  const resize = new ResizeObserver(() => map.resize());
  resize.observe(container);
  const timeout = setTimeout(fail, 10000);

  function fail() {
    if (unavailable) return;
    unavailable = true;
    cancelClick();
    clearTimeout(timeout);
    resize.disconnect();
    map.remove();
    onUnavailable();
  }

  map.on("error", fail);
  map.on("webglcontextlost", fail);
  map.once("load", () => {
    try {
      areas = addDemoLayers(map, data);
      clearTimeout(timeout);
      onReady({
        reset,
        zoomBy: (delta) => map.zoomTo(map.getZoom() + delta, { duration: 0 }),
        setPin(latitude, longitude) {
          cancelClick();
          marker.setLngLat([longitude, latitude]);
          if (!hasPin) marker.addTo(map);
          hasPin = true;
        },
        setTime(instant) {
          for (const { id, rule, timed } of areas) {
            if (!timed) continue;
            const active = isActive(rule, instant);
            map.setPaintProperty(id + "-fill", "fill-opacity", active ? 0.8 : 0.25);
            map.setPaintProperty(id + "-line", "line-opacity", active ? 1 : 0.5);
          }
        },
        setResult(ids = [], label = "") {
          for (const { id, rule, color } of areas) {
            const applies = ids.includes(rule.id);
            map.setPaintProperty(id + "-line", "line-color", applies ? activeOutline : color.line);
            map.setPaintProperty(id + "-line", "line-width", applies ? 3 : 2);
          }
          badge.textContent = label;
          badge.hidden = !label;
        },
      });
    } catch {
      fail();
    }
  });
}
