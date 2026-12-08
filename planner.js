"use strict";

const { places, routes } = window.KARELIA_PLANNER;
const { groups, items } = window.KARELIA_EXPLORE;
const placesById = new Map(items.filter(item => item.coords).map(item => [item.id, item]));
const routeList = document.querySelector("#routes");
const itinerary = document.querySelector("#itinerary");
const explore = document.querySelector("#explore");
const placesMode = document.querySelector("#places-mode");
const routesMode = document.querySelector("#routes-mode");
const mapContainer = document.querySelector("#map");
const mapReset = document.querySelector("#map-reset");
const sunDate = document.querySelector("#sun-date");
const sunOverview = document.querySelector("#sun-overview");
const chosenRouteId = "two-bases";
const ladogaGroups = new Set(["skerries", "ladoga-west", "ladoga-south", "ladoga-east", "ladoga"]);
const referencePlaces = ["sortavala", "petrozavodsk"];
const paths = {
  base: '<path d="M2 11 12 3l10 8-2 2-2-1.6V21h-4v-6h-4v6H6v-9.6L4 13z"/>',
  nature: '<path d="m2 20 7-12 4 6 3-4 6 10z"/>',
  start: '<path d="M6 3h2v18H6zm3 1h10l-2.5 4 2.5 4H9z"/>',
};

const icon = kind => `<svg viewBox="0 0 24 24" aria-hidden="true">${paths[kind]}</svg>`;
const esc = value => String(value).replace(/[&<>"]/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;",
}[char]));
const first = day => day.path[0];
const last = day => day.path.at(-1);
const stops = day => day.path.slice(1, -1);
const isRest = day => day.path.length === 1;
const isOuting = day => !isRest(day) && first(day) === last(day);
const nights = count => `${count} ${count === 1 ? "ночь" : count < 5 ? "ночи" : "ночей"}`;

function staysFor(route) {
  const counts = new Map();
  for (const day of route.days.slice(0, -1)) {
    const id = last(day);
    counts.set(id, (counts.get(id) || 0) + 1);
  }
  return counts;
}

function duration(minutes) {
  const rounded = Math.max(10, Math.round(minutes / 10) * 10);
  const hours = Math.floor(rounded / 60);
  const remainder = rounded % 60;
  return [hours && `${hours} ч`, remainder && `${remainder} мин`].filter(Boolean).join(" ");
}

function dayName(day) {
  if (isRest(day)) return "Свободный день у дома";
  const highlights = stops(day).map(id => places[id].name);
  if (isOuting(day)) return highlights.join(" и ");
  if (highlights.length) return highlights.join(" и ");
  return `${places[first(day)].name} → ${places[last(day)].name}`;
}

const time = minute => minute === null ? "—" : `${Math.floor(minute / 60)}:${String(minute % 60).padStart(2, "0")}`;
const dateLabel = date => `${Number(date.slice(-2))} января`;
const selectedSun = place => place.sun?.[sunDate.value];

function renderSunOverview() {
  sunOverview.innerHTML = `<table class="sun-table">
    <thead><tr><th scope="col">МСК</th><th scope="col">Восход</th><th scope="col">Полдень</th><th scope="col">Закат</th></tr></thead>
    <tbody>${referencePlaces.map(id => {
      const place = places[id];
      const sun = selectedSun(place);
      return `<tr><th scope="row"><button type="button" data-place="${id}">${esc(place.name)}</button></th>
        <td>${time(sun.rise)}</td><td>${time(sun.noon)}</td><td>${time(sun.set)}</td></tr>`;
    }).join("")}</tbody>
  </table>
  <p>В полдень солнце выше всего. Скалы и лес могут заслонить его раньше заката</p>`;
}

function sunDetails(place) {
  const sun = selectedSun(place);
  if (!sun) return "";
  const height = sun.height.toLocaleString("ru", { maximumFractionDigits: 1 });
  const daylight = sun.rise !== null && sun.set !== null
    ? `Солнце ${time(sun.rise)}–${time(sun.set)}`
    : sun.height < 0 ? "Солнце за горизонтом весь день" : "Солнце над горизонтом весь день";
  return `<div class="sun-detail">
    <strong>${dateLabel(sunDate.value)} · МСК</strong>
    <span>${daylight}</span>
    <span>Полдень ${time(sun.noon)} · высота ${height}°</span>
    <span>Сумерки утром с ${time(sun.dawn)} · вечером до ${time(sun.dusk)}</span>
  </div>`;
}

function popup(place, kind, count) {
  const photo = place.photo;
  return `<article class="popup">
    ${photo ? `<img src="${esc(photo.src)}" alt="${esc(place.name)}" referrerpolicy="no-referrer">` : ""}
    <div class="popup-text">
      <h3>${esc(place.name)}</h3>
      <div class="label">${kind === "base" ? esc(nights(count)) : esc(place.label)}</div>
      ${kind === "base" ? `<p>${esc(place.label)}</p>` : ""}
      ${sunDetails(place)}
      ${place.text ? `<p>${esc(place.text)}</p>` : ""}
      ${place.source ? `<p><a href="${esc(place.source)}" target="_blank" rel="noopener">Сайт или описание места ↗</a></p>` : ""}
      ${photo ? `<div class="credit">${photo.season ? `${esc(photo.season)} · ` : ""}Фото <a href="${esc(photo.page)}" target="_blank" rel="noopener">${esc(photo.author || "Wikimedia Commons")}</a>${photo.license ? ` · ${esc(photo.license)}` : ""}</div>` : ""}
    </div>
  </article>`;
}

const map = window.L && L.map(mapContainer, { zoomSnap: 0.25 });
const roadLayer = map && L.layerGroup().addTo(map);
const directionLayer = map && L.layerGroup().addTo(map);
const pinLayer = map && L.layerGroup().addTo(map);
const features = new Map();
let route;
let activeDay = null;
let markers = new Map();
let currentPopup = null;

if (map) {
  map.on("moveend", drawDirections);
  map.on("popupopen", event => { currentPopup = event.popup; });
  map.on("popupclose", event => { if (currentPopup === event.popup) currentPopup = null; });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    className: "tiles",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
} else {
  mapContainer.innerHTML = '<p class="map-error">Карта не загрузилась. План по дням доступен рядом</p>';
  mapReset.disabled = true;
}

function fitMap(days, viewpoints) {
  if (!map) return;
  const bounds = L.latLngBounds([]);
  for (const day of days) {
    for (const line of day.lines) bounds.extend(L.latLngBounds(line));
    for (const id of day.path) bounds.extend(places[id].coords);
  }
  for (const id of viewpoints) bounds.extend(placesById.get(id).coords);
  fitBounds(bounds);
}

function fitBounds(bounds) {
  map.fitBounds(bounds, { paddingTopLeft: [30, 36], paddingBottomRight: [30, 56], maxZoom: 12, animate: false });
}

function addMarker(place, kind, count) {
  const size = kind === "base" ? 26 : 21;
  const pin = L.divIcon({
    className: "",
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
    popupAnchor: [0, -size / 2],
    html: `<div class="pin ${kind}" style="width:${size}px;height:${size}px">${icon(kind === "viewpoint" ? "nature" : kind)}</div>`,
  });
  const marker = L.marker(place.coords, {
    icon: pin, title: place.name, zIndexOffset: kind === "base" ? 500 : 0,
  }).bindPopup(() => popup(place, kind, count), {
    minWidth: 220, maxWidth: 248, maxHeight: Math.min(360, map.getSize().y - 72),
    autoPanPaddingTopLeft: [12, 48],
  }).addTo(pinLayer);
  marker.getElement().setAttribute("aria-label", place.name);
  return marker;
}

function drawDirections() {
  if (!map || !route || !explore.hidden) return;
  directionLayer.clearLayers();
  const days = activeDay === null ? route.days.filter(day => !isOuting(day)) : [route.days[activeDay]];
  const zoom = map.getZoom();
  const pixels = map.getPixelBounds();
  const visible = L.bounds(pixels.min.add([18, 18]), pixels.max.subtract([18, 25]));
  const occupied = Array.from(markers.values(), marker => map.project(marker.getLatLng(), zoom));
  let count = 0;
  for (const day of days) {
    const points = day.lines.flat().map(coords => map.project(coords, zoom));
    const lengths = points.slice(1).map((point, index) => point.distanceTo(points[index]));
    const total = lengths.reduce((sum, length) => sum + length, 0);
    if (total < 55) continue;
    const spacing = total / Math.max(1, Math.round(total / 135));
    // A quarter interval leaves room for arrows in both directions on overlapping roads.
    const offset = spacing / 4;
    let traveled = 0;
    for (let index = 0; index < lengths.length; index += 1) {
      const length = lengths[index];
      if (!length) continue;
      const start = points[index];
      const end = points[index + 1];
      const clipped = L.LineUtil.clipSegment(start, end, visible);
      if (clipped) {
        const from = traveled + start.distanceTo(clipped[0]);
        const to = traveled + start.distanceTo(clipped[1]);
        const angle = Math.atan2(end.y - start.y, end.x - start.x) * 180 / Math.PI;
        const firstArrow = offset + Math.ceil((from - offset) / spacing) * spacing;
        for (let distance = firstArrow; distance < to; distance += spacing) {
          const point = start.add(end.subtract(start).multiplyBy((distance - traveled) / length));
          if (occupied.some(position => position.distanceTo(point) < 30)) continue;
          occupied.push(point);
          const icon = L.divIcon({
            className: "route-arrow",
            iconSize: [16, 16],
            html: `<svg viewBox="0 0 16 16" aria-hidden="true" style="transform:rotate(${angle}deg)">
              <path class="route-arrow-halo" d="M5 3l6 5-6 5"/><path d="M5 3l6 5-6 5"/>
            </svg>`,
          });
          L.marker(map.unproject(point, zoom), { icon, interactive: false, keyboard: false, zIndexOffset: -1000 }).addTo(directionLayer);
          if (++count === 12) return;
        }
      }
      traveled += length;
    }
  }
}

const viewpointsFor = days => [...new Set(days.flatMap(day => day.viewpoints || []))]
  .filter(id => placesById.has(id));

function drawMap() {
  if (!map) return;
  roadLayer.clearLayers();
  pinLayer.clearLayers();
  markers = new Map();
  const stays = staysFor(route);
  const days = activeDay === null ? route.days : [route.days[activeDay]];
  const viewpoints = viewpointsFor(days);
  document.querySelector("#viewpoint-legend").hidden = !viewpoints.length;
  fitMap(days, viewpoints);
  const lines = [...days.filter(day => !isOuting(day)), ...days.filter(isOuting)];
  for (const day of lines) {
    const dashArray = isOuting(day) ? "7 7" : undefined;
    L.polyline(day.lines, { color: "#fff", opacity: 0.93, weight: 7, dashArray, interactive: false }).addTo(roadLayer);
    L.polyline(day.lines, { color: "#196e66", opacity: 0.95, weight: 4, dashArray, interactive: false }).addTo(roadLayer);
  }
  for (const id of new Set(days.flatMap(day => day.path))) {
    const place = places[id];
    const kind = stays.has(id) ? "base" : id === "spb" ? "start" : "nature";
    markers.set(id, addMarker(place, kind, stays.get(id)));
  }
  for (const id of viewpoints) markers.set(id, addMarker(placesById.get(id), "viewpoint"));
  drawDirections();
}

function fitExplore(group) {
  if (!map) return;
  const bounds = L.latLngBounds([]);
  const visible = group === "around-ladoga"
    ? items.filter(item => ladogaGroups.has(item.group))
    : items.filter(item => group ? item.group === group : item.group !== "finland");
  for (const item of visible) {
    if (item.line) bounds.extend(L.latLngBounds(item.line));
    else bounds.extend(item.coords);
  }
  fitBounds(bounds);
}

function drawExplore(group) {
  if (!map) return;
  roadLayer.clearLayers();
  directionLayer.clearLayers();
  pinLayer.clearLayers();
  features.clear();
  fitExplore(group);
  for (const item of items) {
    if (item.line) {
      L.polyline(item.line, { color: "#fff", weight: 7, opacity: 0.8, interactive: false }).addTo(roadLayer);
      const line = L.polyline(item.line, { color: "#226e9d", weight: 4, dashArray: "8 6" })
        .bindTooltip(item.name, { sticky: true })
        .bindPopup(() => popup(item, "road"), { maxWidth: 248, autoPanPaddingTopLeft: [12, 48] })
        .addTo(roadLayer);
      features.set(item.id, line);
    } else {
      features.set(item.id, addMarker(item, "nature"));
    }
  }
}

function renderExplore() {
  explore.innerHTML = `<div class="explore-group-heading">
      <h2 id="explore-title">Места и дороги</h2>
      <button type="button" class="explore-area" data-area="around-ladoga">Вокруг Ладоги</button>
    </div>
    ${groups.map(([id, name]) => `<section class="explore-group">
      <div class="explore-group-heading">
        <h3>${esc(name)}</h3>
        <button type="button" class="explore-area" data-area="${id}" aria-label="Показать на карте: ${esc(name)}">На карте</button>
      </div>
      <ul class="explore-items">${items.filter(item => item.group === id).map(item =>
        `<li><button class="explore-item" type="button" data-feature="${item.id}" ${item.line ? "data-road" : ""}>
          ${item.photo ? `<img src="${esc(item.photo.src)}" alt="" width="44" height="30" loading="lazy" referrerpolicy="no-referrer">` : ""}
          <strong>${esc(item.name)}</strong><span>${esc(item.label)}</span>
        </button></li>`).join("")}</ul>
    </section>`).join("")}`;
}

function setMode(placesSelected) {
  placesMode.setAttribute("aria-pressed", placesSelected);
  routesMode.setAttribute("aria-pressed", !placesSelected);
  explore.hidden = !placesSelected;
  document.querySelector("#route-choices").hidden = placesSelected;
  itinerary.hidden = placesSelected;
  document.querySelector("#route-legend").hidden = placesSelected;
  document.querySelector("#places-legend").hidden = !placesSelected;
  mapReset.textContent = placesSelected ? "Все места" : "Весь маршрут";
  document.querySelector(".panel").scrollTop = 0;
  if (map) map.closePopup();
}

function setHash(id) {
  try {
    const url = new URL(location.href);
    url.hash = id;
    history.replaceState(null, "", url);
  } catch { /* Local file previews can restrict history changes. */ }
}

function renderDays() {
  const stays = staysFor(route);
  const totalKm = route.days.reduce((total, day) => total + day.km, 0);
  const dates = route.days[0].date
    ? `${Number(route.days[0].date.slice(-2))}–${dateLabel(route.days.at(-1).date)} · `
    : "";
  const viewpoints = viewpointsFor(route.days);
  const tripLengths = route.extraDay ? `<div class="trip-lengths" role="group" aria-label="Длительность поездки">
    ${[5, 6].map(length => `<button type="button" data-length="${length}" aria-pressed="${route.days.length === length}">${length} дней</button>`).join("")}
  </div>` : "";
  itinerary.innerHTML = `<h2 id="itinerary-title">По дням</h2>
    ${tripLengths}
    <p class="plan-note">${dates}${nights(route.days.length - 1)} · ≈ ${totalKm} км</p>
    <ul class="bases" aria-label="Где ночевать">
      ${Array.from(stays, ([id, count]) => `<li><button type="button" data-place="${id}">${icon("base")} ${esc(places[id].name)} · ${nights(count)}</button></li>`).join("")}
    </ul>
    ${viewpoints.length ? `<details class="route-viewpoints">
      <summary>Виды по пути · ${viewpoints.length}</summary>
      <ul class="viewpoint-list">${viewpoints.map(id =>
        `<li><button type="button" class="point" data-place="${esc(id)}">${esc(placesById.get(id).name)}</button></li>`
      ).join("")}</ul>
    </details>` : ""}
    <ol class="days">
      ${route.days.map((day, index) => {
        const points = stops(day);
        const end = places[last(day)].name;
        const sleep = isOuting(day) ? `Выезд с возвращением · ${end}` : stays.has(last(day)) ? `Ночёвка · ${end}` : "Дорога домой";
        const label = day.date ? dateLabel(day.date) : `День ${index + 1}`;
        return `<li class="day">
          <button type="button" class="day-select" data-day="${index}" aria-expanded="false" aria-controls="day-points-${index}">
            <span class="day-number" aria-label="${label}">${day.date ? Number(day.date.slice(-2)) : index + 1}</span>
            <span class="day-name">${esc(dayName(day))}</span>
            <span class="day-time">${day.km} км</span>
            <span class="day-sleep">${esc(sleep)}${isRest(day) ? "" : ` · ≈ ${duration(day.minutes)} за рулём`}</span>
          </button>
          <div class="day-points" id="day-points-${index}" hidden>
            ${Array.from(new Set(points.concat(last(day))), id => `<button type="button" class="point" data-place="${id}">${esc(places[id].name)}</button>`).join("")}
          </div>
        </li>`;
      }).join("")}
    </ol>`;
}

function selectDay(index) {
  activeDay = index;
  const date = route.days[index]?.date;
  if (date && date !== sunDate.value) {
    sunDate.value = date;
    renderSunOverview();
  }
  for (const button of itinerary.querySelectorAll("[data-day]")) {
    const selected = Number(button.dataset.day) === index;
    button.setAttribute("aria-expanded", selected);
    document.getElementById(button.getAttribute("aria-controls")).hidden = !selected;
  }
  drawMap();
}

function selectRoute(id, extended = false) {
  route = routes.find(option => option.id === id) || routes.find(option => option.id === chosenRouteId);
  if (extended && route.extraDay) {
    const home = { ...route.days.at(-1), date: route.extendedReturnDate };
    route = { ...route, days: [...route.days.slice(0, -1), route.extraDay, home] };
  }
  activeDay = null;
  setMode(false);
  for (const button of routeList.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button.dataset.route === route.id);
  }
  setHash(extended && route.extraDay ? `${route.id}-6` : route.id);
  renderDays();
  drawMap();
}

function selectExplore(aroundLadoga = false) {
  setMode(true);
  setHash(aroundLadoga ? "around-ladoga" : "places");
  drawExplore(aroundLadoga ? "around-ladoga" : undefined);
}

function openExplorePoint(id) {
  if (!map) return;
  const marker = features.get(id);
  map.setView(marker.getLatLng(), Math.max(12, map.getZoom()), { animate: false });
  marker.openPopup();
}

function openRoutePoint(id) {
  if (!map) return;
  if (!markers.has(id)) selectDay(null);
  const marker = markers.get(id);
  map.setView(marker.getLatLng(), Math.max(map.getZoom(), 10), { animate: false });
  marker.openPopup();
}

sunDate.innerHTML = Object.keys(places.sortavala.sun).map(date =>
  `<option value="${date}">${dateLabel(date)} 2027</option>`
).join("");
renderSunOverview();
sunDate.addEventListener("change", () => {
  renderSunOverview();
  currentPopup?.update();
});
sunOverview.addEventListener("click", event => {
  const point = event.target.closest("[data-place]");
  if (!point || !map) return;
  if (!explore.hidden || !route.days.some(day => day.path.includes(point.dataset.place))) selectRoute(chosenRouteId);
  openRoutePoint(point.dataset.place);
});

renderExplore();
const orderedRoutes = [...routes].sort((a, b) => Number(b.id === chosenRouteId) - Number(a.id === chosenRouteId));
routeList.innerHTML = orderedRoutes.map(option => `<button type="button" class="route${option.id === chosenRouteId ? "" : " discarded"}" data-route="${option.id}">
  <strong>${esc(option.name)}</strong>
  <span class="route-count">${option.id === chosenRouteId ? "5–6 дней" : "Вычеркнут"}</span>
  <small>${esc(option.summary)}</small>
</button>`).join("");

placesMode.addEventListener("click", () => selectExplore());
routesMode.addEventListener("click", () => {
  if (itinerary.hidden) selectRoute(route?.id, route?.extraDay && route.days.length === 6);
});
explore.addEventListener("click", event => {
  const area = event.target.closest("[data-area]");
  if (area && map) {
    map.closePopup();
    explore.querySelector("[aria-current]")?.removeAttribute("aria-current");
    setHash(area.dataset.area === "around-ladoga" ? "around-ladoga" : "places");
    fitExplore(area.dataset.area);
    return;
  }
  const button = event.target.closest("[data-feature]");
  if (!button || !map) return;
  explore.querySelector("[aria-current]")?.removeAttribute("aria-current");
  button.setAttribute("aria-current", "true");
  const layer = features.get(button.dataset.feature);
  if (button.hasAttribute("data-road")) {
    fitBounds(layer.getBounds());
    const line = layer.getLatLngs();
    layer.openPopup(line[Math.floor(line.length / 2)]);
  } else {
    openExplorePoint(button.dataset.feature);
  }
});
routeList.addEventListener("click", event => {
  const button = event.target.closest("[data-route]");
  if (button) selectRoute(button.dataset.route);
});
itinerary.addEventListener("click", event => {
  const length = event.target.closest("[data-length]");
  if (length && length.getAttribute("aria-pressed") !== "true") {
    const panel = itinerary.closest(".panel");
    const scrollTop = panel.scrollTop;
    selectRoute(chosenRouteId, length.dataset.length === "6");
    panel.scrollTop = scrollTop;
    itinerary.querySelector(`[data-length="${length.dataset.length}"]`).focus({ preventScroll: true });
    return;
  }
  const day = event.target.closest("[data-day]");
  if (day) {
    const index = Number(day.dataset.day);
    selectDay(activeDay === index ? null : index);
  }
  const point = event.target.closest("[data-place]");
  if (point) openRoutePoint(point.dataset.place);
});
mapReset.addEventListener("click", () => {
  if (explore.hidden) selectDay(null);
  else {
    map.closePopup();
    explore.querySelector("[aria-current]")?.removeAttribute("aria-current");
    setHash("places");
    fitExplore();
  }
});
const initialRoute = location.hash.slice(1);
if (initialRoute === "places" || initialRoute === "around-ladoga") selectExplore(initialRoute === "around-ladoga");
else selectRoute(initialRoute === `${chosenRouteId}-6` ? chosenRouteId : initialRoute, initialRoute === `${chosenRouteId}-6`);
