"""Считает геометрию дорог для каждого перегона и кладёт в legs.json.

road  -> OSRM (машина)
track -> Valhalla auto с use_tracks=1, если не вышло, то OSRM
sled  -> прямая линия: снегоход, лёд, пешком
"""
import json, math, time, urllib.request, urllib.parse
from routes_def import C, ROUTES

UA = {"User-Agent": "karelia-trip-planner/1.0"}
try:
    CACHE = json.load(open("legs.json"))
except Exception:
    CACHE = {}


def get(url, data=None):
    req = urllib.request.Request(url, data=data, headers={**UA, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def decode6(s):
    coords, idx, lat, lon = [], 0, 0, 0
    while idx < len(s):
        for which in (0, 1):
            shift = result = 0
            while True:
                b = ord(s[idx]) - 63; idx += 1
                result |= (b & 0x1F) << shift; shift += 5
                if b < 0x20: break
            d = ~(result >> 1) if result & 1 else result >> 1
            if which == 0: lat += d
            else: lon += d
        coords.append((lat / 1e6, lon / 1e6))
    return coords


def rdp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]
    dmax, idx = 0, 0
    ax, ay, bx, by = a[1], a[0], b[1], b[0]
    dx, dy = bx - ax, by - ay
    n = math.hypot(dx, dy) or 1e-12
    for i in range(1, len(pts) - 1):
        px, py = pts[i][1], pts[i][0]
        d = abs(dy * px - dx * py + bx * ay - by * ax) / n
        if d > dmax: dmax, idx = d, i
    if dmax > eps:
        return rdp(pts[: idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [a, b]


def hav(a, b):
    R = 6371000
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def osrm(a, b):
    url = f"https://router.project-osrm.org/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}?overview=full&geometries=geojson"
    r = get(url)
    rt = r["routes"][0]
    pts = [(c[1], c[0]) for c in rt["geometry"]["coordinates"]]
    return pts, rt["distance"], rt["duration"]


def valhalla(a, b):
    body = {"locations": [{"lat": a[0], "lon": a[1]}, {"lat": b[0], "lon": b[1]}],
            "costing": "auto", "costing_options": {"auto": {"use_tracks": 1.0}}, "units": "kilometers"}
    url = "https://valhalla1.openstreetmap.de/route?json=" + urllib.parse.quote(json.dumps(body))
    r = get(url)
    leg = r["trip"]["legs"][0]
    return decode6(leg["shape"]), leg["summary"]["length"] * 1000, leg["summary"]["time"]


def leg(a_id, b_id, kind):
    key = f"{a_id}|{b_id}|{kind}"
    if key in CACHE: return CACHE[key]
    a, b = C[a_id], C[b_id]
    src = kind
    if kind == "sled":
        pts, dist, dur = [a, b], hav(a, b), None
    elif kind == "track":
        try:
            pts, dist, dur = valhalla(a, b); src = "valhalla"
        except Exception as e:
            print("  valhalla fail", key, e)
            pts, dist, dur = osrm(a, b); src = "osrm"
        time.sleep(1.2)
    else:
        pts, dist, dur = osrm(a, b); src = "osrm"
        time.sleep(1.1)
    pts = [(round(p[0], 5), round(p[1], 5)) for p in rdp(pts, 0.00025)]
    CACHE[key] = {"pts": pts, "dist": round(dist), "dur": round(dur) if dur else None, "src": src}
    json.dump(CACHE, open("legs.json", "w"))
    # насколько точка маршрута далеко от точки, куда реально довёл роутер
    gap_a, gap_b = hav(a, pts[0]), hav(b, pts[-1])
    flag = "  !!" if max(gap_a, gap_b) > 1500 else ""
    print(f"{key:45} {dist/1000:7.1f} km  {len(pts):4} pts  gap {gap_a:.0f}/{gap_b:.0f} m{flag}")
    return CACHE[key]


if __name__ == "__main__":
    for days in ROUTES.values():
        for day in days:
            prev = day[0]
            for item in day[1:]:
                kind, nid = (item if isinstance(item, tuple) else ("road", item))
                leg(prev, nid, kind)
                prev = nid
    print("done", len(CACHE))
