# Пути маршрутов: точки по дням и тип каждого перегона.
# road  - асфальт или чищеная дорога, Туарег на шипах едет спокойно
# track - лесная или грунтовая дорога: зимой как повезёт с колеёй и снегом
# sled  - дальше не на машине: снегоход, воздушная подушка, пешком по льду
import json

_geo = json.load(open("geo_raw.json"))
C = {k: (v[0]["lat"], v[0]["lon"]) for k, v in _geo.items() if v}
C.update({
    "paaso": (61.73177, 30.70054),
    "ahvenkoski": (61.91629, 30.62726),
    "vidlitsa": (61.18539, 32.39884),
    "tuloksa": (61.12074, 32.60334),
    "talviukko": (61.88740, 34.08936),
    "dolina_zaitsev": (61.95163, 34.23426),
    "kizhi": (62.06770, 35.22348),
    "oyatevshchina": (62.0816, 35.1800),
    "spb": (59.9386, 30.3141),
    "andoma": (61.28129, 36.36389),
    "myantyukoski": (66.26475, 29.95469),
    "kivakkakoski": (66.21646, 30.58851),
    "vartiolampi": (66.24099, 30.56802),
    "olanga": (66.27257, 30.45487),
    "belye_mosty": (61.75347, 31.41011),
    "lyaskelya": (61.76275, 31.00309),
    "ruskeala": (61.94654, 30.58103),
    "tulmozero": (61.70676, 32.21335),
    "syandeba": (61.15793, 32.78066),
    "sorola": (61.48362, 30.23883),
})

ROUTES = {
    "ladoga": [
        ["spb", "korela", "lumivaara", "lahdenpohja", "sortavala"],
        ["sortavala", "ahvenkoski", "ruskeala", "sortavala"],
        ["sortavala", "paaso", "sorola", "sortavala"],
        ["sortavala", "lyaskelya", "hiidenvuori", "leppasilta", ("track", "belye_mosty"), ("track", "leppasilta"), "impilahti", "pitkyaranta"],
        ["pitkyaranta", "salmi", "vidlitsa", "tuloksa", "syandeba", "olonets"],
        ["olonets", "lodeynoe", "staraya_ladoga", "spb"],
    ],
    "shkola": [
        ["lodeynoe", "nurmolitsy", ("track", "irziyarvi"), ("track", "tigvera"), ("track", "syappevaara"), ("track", "pannila"), "kinerma", "vedlozero", "tulmozero", "kohtuselga"],
        ["kohtuselga", "koivuselga", "bolshie_gory", "vidlitsa", "tuloksa", "nurmolitsy", "kukshegory"],
        ["kukshegory", "syandeba", "lodeynoe"],
    ],
    "onego": [
        ["spb", "lodeynoe", "podporozhye", "vytegra"],
        ["vytegra", "andoma", "shalsky", ("sled", "besov_nos"), ("sled", "shalsky"), "pudozh"],
        ["pudozh", "povenets", "sandarmokh", "medgora"],
        ["medgora", "shunga", "tolvuya", "velikaya_guba"],
        ["velikaya_guba", "oyatevshchina", ("sled", "kizhi"), ("sled", "oyatevshchina"), "velikaya_guba"],
        ["velikaya_guba", "kivach", "martsialnye", "petrozavodsk"],
        ["petrozavodsk", "sampo", "petrozavodsk", "olonets", "lodeynoe", "spb"],
    ],
    "center": [
        ["spb", "lodeynoe", "olonets", "kinerma"],
        ["kinerma", "dolina_zaitsev", "martsialnye", "kivach", "girvas"],
        ["girvas", "gimoly", ("sled", "vottovaara"), ("sled", "gimoly")],
        ["gimoly", "medgora", "sandarmokh", "povenets", "medgora"],
        ["medgora", "shunga", "tolvuya", "velikaya_guba"],
        ["velikaya_guba", "oyatevshchina", ("sled", "kizhi"), ("sled", "oyatevshchina"), "velikaya_guba"],
        ["velikaya_guba", "petrozavodsk"],
        ["petrozavodsk", "olonets", "lodeynoe", "spb"],
    ],
    "north": [
        ["spb", "lodeynoe", "olonets", "petrozavodsk"],
        ["petrozavodsk", "kivach", "medgora", "segezha", "belomorsk"],
        ["belomorsk", "besovy_sledki", "kem", "rabocheostrovsk", "kem"],
        ["kem", "kalevala"],
        ["kalevala", "voknavolok", "kostomuksha"],
        ["kostomuksha", "muezersky", "gimoly"],
        ["gimoly", ("sled", "vottovaara"), ("sled", "gimoly"), "girvas", "petrozavodsk"],
        ["petrozavodsk", "olonets", "lodeynoe", "spb"],
    ],
    "polar": [
        ["spb", "lodeynoe", "olonets", "petrozavodsk"],
        ["petrozavodsk", "medgora", "belomorsk", "kem"],
        ["kem", "louhi", "pyaozersky"],
        ["pyaozersky", ("track", "vartiolampi")],
        ["vartiolampi", ("sled", "kivakkakoski"), ("sled", "kivakka"), ("sled", "vartiolampi")],
        ["vartiolampi", ("track", "pyaozersky"), "louhi", "kem"],
        ["kem", "belomorsk", "segezha", "medgora", "petrozavodsk"],
        ["petrozavodsk", "olonets", "lodeynoe", "spb"],
    ],
}
