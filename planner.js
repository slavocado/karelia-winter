"use strict";

const { places, routes } = window.KARELIA_PLANNER;
const { groups, items } = window.KARELIA_EXPLORE;
const routeList = document.querySelector("#routes");
const itinerary = document.querySelector("#itinerary");
const explore = document.querySelector("#explore");
const placesMode = document.querySelector("#places-mode");
const routesMode = document.querySelector("#routes-mode");
const mapContainer = document.querySelector("#map");
const mapReset = document.querySelector("#map-reset");
const sunDate = document.querySelector("#sun-date");
const sunOverview = document.querySelector("#sun-overview");
const ladogaGroups = new Set(["skerries", "ladoga-west", "ladoga-south", "ladoga-east", "ladoga"]);
const referencePlaces = [
  ["koyonsaari", "Койонсаари"],
  ["kivach", "Кивач"],
  ["vottovaara", "Воттоваара"],
  ["rabocheostrovsk", "Белое море"],
  ["paana-lake", "Паанаярви"],
].map(([id, name]) => ({ item: items.find(item => item.id === id), name }));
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
const isOuting = day => first(day) === last(day);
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
    <tbody>${referencePlaces.map(({ item, name }) => {
      const sun = selectedSun(item);
      return `<tr><th scope="row"><button type="button" data-feature="${item.id}">${name}</button></th>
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
const pinLayer = map && L.layerGroup().addTo(map);
const features = new Map();
let route;
let activeDay = null;
let markers = new Map();
let currentPopup = null;

if (map) {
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

function fitMap(days) {
  if (!map) return;
  const bounds = L.latLngBounds([]);
  for (const day of days) {
    for (const line of day.lines) bounds.extend(L.latLngBounds(line));
    for (const id of day.path) bounds.extend(places[id].coords);
  }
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
    html: `<div class="pin ${kind}" style="width:${size}px;height:${size}px">${icon(kind)}</div>`,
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

function drawMap() {
  if (!map) return;
  roadLayer.clearLayers();
  pinLayer.clearLayers();
  markers = new Map();
  const stays = staysFor(route);
  const days = activeDay === null ? route.days : [route.days[activeDay]];
  fitMap(days);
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
  itinerary.innerHTML = `<h2 id="itinerary-title">По дням</h2>
    <p class="plan-note">${dates}${nights(route.days.length - 1)} · ≈ ${totalKm} км</p>
    <ul class="bases" aria-label="Где ночевать">
      ${Array.from(stays, ([id, count]) => `<li><button type="button" data-place="${id}">${icon("base")} ${esc(places[id].name)} · ${nights(count)}</button></li>`).join("")}
    </ul>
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
            <span class="day-sleep">${esc(sleep)} · ≈ ${duration(day.minutes)} за рулём</span>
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

function selectRoute(id) {
  route = routes.find(option => option.id === id) || routes[1];
  activeDay = null;
  setMode(false);
  for (const button of routeList.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button.dataset.route === route.id);
  }
  setHash(route.id);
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

sunDate.innerHTML = Object.keys(referencePlaces[0].item.sun).map(date =>
  `<option value="${date}">${dateLabel(date)} 2027</option>`
).join("");
renderSunOverview();
sunDate.addEventListener("change", () => {
  renderSunOverview();
  currentPopup?.update();
});
sunOverview.addEventListener("click", event => {
  const point = event.target.closest("[data-feature]");
  if (!point || !map) return;
  if (explore.hidden) selectExplore();
  openExplorePoint(point.dataset.feature);
});

renderExplore();
routeList.innerHTML = routes.map(option => `<button type="button" class="route" data-route="${option.id}">
  <strong>${esc(option.name)}</strong>
  <span class="route-count">${option.days.length} дн. · ${staysFor(option).size} ${staysFor(option).size === 1 ? "база" : "базы"}</span>
  <small>${esc(option.summary)}</small>
</button>`).join("");

placesMode.addEventListener("click", () => selectExplore());
routesMode.addEventListener("click", () => {
  if (itinerary.hidden) selectRoute(route?.id);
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
  const day = event.target.closest("[data-day]");
  if (day) {
    const index = Number(day.dataset.day);
    selectDay(activeDay === index ? null : index);
  }
  const point = event.target.closest("[data-place]");
  if (point && map) {
    const id = point.dataset.place;
    if (!markers.has(id)) selectDay(null);
    const marker = markers.get(id);
    map.setView(marker.getLatLng(), Math.max(map.getZoom(), 10), { animate: false });
    marker.openPopup();
  }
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
if (routes.some(option => option.id === initialRoute)) selectRoute(initialRoute);
else selectExplore(initialRoute === "around-ladoga");
