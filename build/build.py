"""Собирает data.js для карты: маршруты, дни, геометрия, точки, фото, свет."""
import json, os, shutil
from routes_def import C, ROUTES as PATHS
from content import STOPS, ROUTES, TIPS, SRC
from sun import daylight

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGS = json.load(open("legs.json"))
META = json.load(open("cand/meta.json"))
CHOICE = json.load(open("photo_choice.json")) if os.path.exists("photo_choice.json") else {}

os.makedirs(os.path.join(ROOT, "photos"), exist_ok=True)


def photo_for(sid):
    pick = CHOICE.get(sid, 0)
    if pick is None: return None
    if isinstance(pick, str):  # фото другой точки
        sid2, idx = pick.split(":")
        cands = META.get(sid2) or []; pick = int(idx)
    else:
        cands = META.get(sid) or []
    if pick >= len(cands): return None
    c = cands[pick]
    if not os.path.exists(c["file"]): return None
    name = os.path.basename(c["file"])
    shutil.copy(c["file"], os.path.join(ROOT, "photos", name))
    return {"src": "photos/" + name, "author": c["author"], "license": c["license"], "page": c["page"],
            "title": c["title"].replace("File:", "")}


# Valhalla считает лесовозку в парк как тропу на 6 часов. Т-Ж: от посёлка до парка около 1,5 ч летом
DUR_FIX = {"pyaozersky|vartiolampi": 7200, "vartiolampi|pyaozersky": 7200}
used = set()
routes_out = []
for r in ROUTES:
    days_out, tot_km, tot_min, tot_winter = [], 0, 0, 0
    hikes = set()
    for di, path in enumerate(PATHS[r["id"]]):
        legs, stops = [], [path[0]]
        prev = path[0]; dkm = dmin = dwin = 0
        for item in path[1:]:
            kind, nid = (item if isinstance(item, tuple) else ("road", item))
            L = LEGS[f"{prev}|{nid}|{kind}"]
            km = L["dist"] / 1000
            legs.append({"kind": kind, "pts": L["pts"], "km": round(km, 1), "a": prev, "b": nid})
            if kind != "sled":
                m = (DUR_FIX.get(f"{prev}|{nid}") or L["dur"] or 0) / 60
                dkm += km; dmin += m
                dwin += m * (1.3 if kind == "road" else 2.0)
            if nid not in stops: stops.append(nid)
            prev = nid
        for s in stops:
            used.add(s)
            if "hike" in STOPS.get(s, {}): hikes.add(s)
        last = path[-1] if isinstance(path[-1], str) else path[-1][1]
        night = last if di < len(PATHS[r["id"]]) - 1 else None
        light = daylight(*C[last])
        meta = r["days"][di]
        days_out.append({"title": meta["title"], "note": meta["note"], "km": round(dkm), "min": round(dmin),
                         "winterMin": round(dwin / 15) * 15, "stops": stops, "legs": legs,
                         "night": night, "light": light})
        tot_km += dkm; tot_min += dmin; tot_winter += dwin
    lights = [d["light"]["len"] for d in days_out]
    ro = {k: v for k, v in r.items() if k != "days"}
    ro.update({"days": days_out, "km": round(tot_km), "min": round(tot_min), "winterMin": round(tot_winter / 30) * 30,
               "hikes": len(hikes), "minLight": min(lights),
               "minLightTxt": f"{min(lights)//60} ч {min(lights)%60:02d} мин"})
    routes_out.append(ro)

stops_out = {}
for sid in used:
    s = dict(STOPS[sid]); s["lat"], s["lon"] = C[sid]
    if s["kind"] not in ("town",):
        p = photo_for(sid)
        if p: s["photo"] = p
    if s["kind"] == "night" or s["kind"] in ("hike", "sight"):
        s["light"] = daylight(*C[sid])
    stops_out[sid] = s

data = {"routes": routes_out, "stops": stops_out, "tips": TIPS,
        "src": {k: {"label": v[0], "url": v[1]} for k, v in SRC.items()}}
open(os.path.join(ROOT, "data.js"), "w").write("window.KARELIA = " + json.dumps(data, ensure_ascii=False) + ";\n")
for r in routes_out:
    print(f'{r["id"]:8} {len(r["days"])}д {r["km"]:5} км  навигатор {r["min"]/60:4.1f} ч  зимой {r["winterMin"]/60:4.1f} ч  хайков {r["hikes"]}  свет мин {r["minLightTxt"]}')
    for i, d in enumerate(r["days"]):
        print(f'    д{i+1} {d["km"]:4} км {d["min"]/60:4.1f} ч  {d["title"]}  -> {d["night"]}  {d["light"]["txt"]}')
print("photos:", sum(1 for s in stops_out.values() if "photo" in s), "/", len(stops_out))
