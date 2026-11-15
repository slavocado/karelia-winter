"""Ищет фото точек на Wikimedia Commons, качает 3 кандидата на точку в cand/.
Потом из них собирается контактный лист для ручного выбора."""
import json, os, re, sys, time, urllib.request, urllib.parse

UA = {"User-Agent": "karelia-trip-planner/1.0 (personal trip map)"}
Q = {
    "korela": ["Korela fortress winter", "Korela fortress Priozersk"],
    "lumivaara": ["Lumivaara church ruins", "Лумиваара кирха"],
    "lahdenpohja": ["Lahdenpohja winter", "Lahdenpohja"],
    "sortavala": ["Sortavala winter", "Sortavala"],
    "ahvenkoski": ["Ahvenkoski waterfall winter", "Ruskeala waterfalls"],
    "ruskeala": ["Ruskeala winter", "Ruskeala marble canyon"],
    "paaso": ["Paasonvuori", "Helylä Paaso"],
    "sorola": ["Ladoga skerries winter", "Ladoga skerries"],
    "lyaskelya": ["Läskelä waterfall", "Lyaskelya"],
    "hiidenvuori": ["Hiidenvuori", "Хийденвуори"],
    "belye_mosty": ["Belye Mosty waterfall winter", "Belye Mosty waterfall", "Jukankoski"],
    "impilahti": ["Impilahti", "Impilakhti"],
    "pitkyaranta": ["Pitkyaranta winter", "Pitkyaranta"],
    "salmi": ["Salmi Karelia", "Salmi Ladoga"],
    "vidlitsa": ["Vidlitsa", "Видлица"],
    "tuloksa": ["Ladoga winter shore", "Lake Ladoga winter"],
    "olonets": ["Olonets winter", "Olonets"],
    "syandeba": ["Syandema monastery", "Сяндемский монастырь"],
    "lodeynoe": ["Lodeynoye Pole winter", "Lodeynoye Pole"],
    "staraya_ladoga": ["Staraya Ladoga fortress winter", "Staraya Ladoga fortress"],
    "nurmolitsy": ["Nurmolitsy", "Olonets plain"],
    "kinerma": ["Kinerma winter", "Kinerma village"],
    "vedlozero": ["Vedlozero", "Ведлозеро"],
    "tulmozero": ["Колатсельга", "Kolatselga", "Tulmozero"],
    "kukshegory": ["Karelian forest winter", "Karelia winter forest"],
    "petrozavodsk": ["Petrozavodsk Onega embankment", "Петрозаводск набережная", "Petrozavodsk winter"],
    "talviukko": ["Talvi Ukko", "Талвиукко"],
    "dolina_zaitsev": ["Valley of hares Karelia", "Долина зайцев"],
    "sampo": ["Sampo mountain Karelia", "гора Сампо"],
    "martsialnye": ["Церковь Петра Марциальные Воды", "Marcial Waters Karelia", "Martsialnye Vody church"],
    "kivach": ["Kivach waterfall winter", "Kivach waterfall"],
    "girvas": ["Girvas winter", "Girvas volcano"],
    "medgora": ["Medvezhyegorsk winter", "Medvezhyegorsk"],
    "sandarmokh": ["Sandarmokh", "Sandarmokh memorial"],
    "povenets": ["Povenets locks", "White Sea Baltic Canal Povenets"],
    "shunga": ["Shunga Zaonezhye", "Шуньга"],
    "tolvuya": ["Tolvuya", "Толвуя"],
    "velikaya_guba": ["Velikaya Guba", "Zaonezhye winter"],
    "kizhi": ["Kizhi Pogost in winter", "Кижи зимой", "Kizhi winter"],
    "oyatevshchina": ["Onega lake winter ice", "Онежское озеро зимой", "Lake Onega winter"],
    "gimoly": ["Gimoly", "Гимолы"],
    "vottovaara": ["Vottovaara winter", "Vottovaara seid"],
    "segezha": ["Segezha", "Сегежа"],
    "belomorsk": ["Belomorsk winter", "Belomorsk"],
    "besovy_sledki": ["Besovy Sledki petroglyphs", "White Sea petroglyphs"],
    "kem": ["Kem Assumption Cathedral winter", "Kem Assumption Cathedral"],
    "rabocheostrovsk": ["Rabocheostrovsk", "White Sea Kem winter"],
    "kalevala": ["Kalevala Karelia village winter", "Kalevala Uhtua"],
    "voknavolok": ["Voknavolok", "Vuokkiniemi"],
    "kostomuksha": ["Kostomuksha winter", "Kostomuksha"],
    "louhi": ["Louhi Karelia", "Лоухи"],
    "pyaozersky": ["Пяозерский", "Pyaozero lake", "Paanajärvi"],
    "vartiolampi": ["Паанаярви", "Paanajärvi national park", "Paanajarvi lake"],
    "kivakka": ["Кивакка", "Kivakkatunturi", "Paanajärvi Kivakka"],
    "kivakkakoski": ["Киваккакоски", "Kivakkakoski", "Olanga river waterfall"],
    "vytegra": ["Vytegra submarine museum", "Vytegra submarine"],
    "andoma": ["Andoma mountain Onega", "Андомская гора"],
    "pudozh": ["Pudozh", "Пудож"],
    "shalsky": ["Shalsky Vodla", "Шальский"],
    "besov_nos": ["Besov Nos petroglyphs", "Onega petroglyphs"],
    "podporozhye": ["Podporozhye", "Svir river winter"],
    "koivuselga": ["Karelian village winter", "Karelia village winter"],
    "kohtuselga": ["Karelia lake winter", "Karelian lake winter"],
}

os.makedirs("cand", exist_ok=True)
try:
    META = json.load(open("cand/meta.json"))
except Exception:
    META = {}


def api(params):
    params.update({"action": "query", "format": "json"})
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


def strip(h):
    return re.sub(r"<[^>]+>", "", h or "").strip()


only = set(sys.argv[1:])
for sid, queries in Q.items():
    if only and sid not in only: continue
    if META.get(sid) and not only: continue
    cands = []
    for q in queries:
        try:
            r = api({"generator": "search", "gsrnamespace": 6, "gsrsearch": q + " filetype:bitmap", "gsrlimit": 10,
                     "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 900})
        except Exception as e:
            print("ERR", sid, e); time.sleep(20); continue
        pages = sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") != "image/jpeg" or ii.get("width", 0) < 900: continue
            if any(c["title"] == p["title"] for c in cands): continue
            em = ii.get("extmetadata", {})
            cands.append({"title": p["title"], "thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"),
                          "author": strip(em.get("Artist", {}).get("value"))[:80],
                          "license": strip(em.get("LicenseShortName", {}).get("value")),
                          "q": q})
            if len(cands) >= 3: break
        time.sleep(2.0)
        if len(cands) >= 3: break
    for i, c in enumerate(cands):
        fn = f"cand/{sid}_{i}.jpg"
        if not os.path.exists(fn):
            try:
                data = urllib.request.urlopen(urllib.request.Request(c["thumb"], headers=UA), timeout=60).read()
                open(fn, "wb").write(data)
            except Exception as e:
                print("DL ERR", fn, e)
        c["file"] = fn
    META[sid] = cands
    json.dump(META, open("cand/meta.json", "w"), ensure_ascii=False, indent=1)
    print(sid, [c["title"][5:60] for c in cands])
