"""Build the nature itinerary map from cached road segments and existing photos."""
import json
from pathlib import Path

from route import C, leg
from sun import trip_sun

ROOT = Path(__file__).resolve().parents[1]
PHOTO_DATA = json.loads((ROOT / "data.js").read_text().removeprefix("window.KARELIA = ").strip().removesuffix(";"))["stops"]
C.update({
    "waterfall-valley": (61.47763, 30.03070),
    "girvas-park": (62.48478, 33.67010),
})

PLACES = {
    "spb": ("Санкт-Петербург", "Старт и финиш", "", ""),
    "sortavala": ("Сортавала", "Домик в окрестностях Сортавалы или жильё в городе", "Отсюда удобно ездить к скалам, водопадам и мраморному каньону", ""),
    "petrozavodsk": ("Петрозаводск", "Жильё в городе или домик к северу от него", "Удобная база для выездов к Кивачу, Гирвасу и Кончезеру", ""),
    "lahdenpohja": ("Лахденпохья", "Домик у Ладоги на первые две ночи", "Ближайшая база к Долине водопадов", ""),
    "pitkyaranta": ("Питкяранта", "Ночёвка на восточном берегу Ладоги", "После Хийденвуори и Импилахти можно остаться здесь и утром продолжить на юг", ""),
    "olonets": ("Олонец", "Ночёвка в городе или у берега Ладоги", "Последняя остановка перед дорогой домой", ""),
    "paaso": ("Гора Паасо", "Смотровая", "Подъём по оборудованной тропе. Сверху вид на озеро, скалы и лес", "https://www.xn--80aa6bbm.xn--p1ai/"),
    "ahvenkoski": ("Ахвенкоски", "Водопады", "Каскады на реке Тохмайоки. Вокруг водопадов проходит тропа с подвесными мостами", "https://tourskazka.ru/useful_info/vodopady-karelii/ruskealskie-vodopady/"),
    "ruskeala": ("Рускеала", "Мраморный каньон", "Затопленный мраморный карьер. Можно обойти каньон по тропе и посмотреть на него сверху", "https://ruskeala.ru/"),
    "hiidenvuori": ("Гора Хийденвуори", "Ладожские шхеры", "Около 2 км по тропе нацпарка с панорамой шхер. Перед выездом уточни доступ к тропе и оформи разрешение", "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/turistskiy-marshrut-khiydenvuori/"),
    "impilahti": ("Залив Импилахти", "Берег Ладоги", "Узкий ладожский залив между скалистыми берегами. Можно выйти к воде со стороны посёлка", ""),
    "waterfall-valley": ("Долина водопадов", "Лесная тропа", "Прогулка вдоль реки Иййоки к каскадам возле посёлка Ихала", ""),
    "sampo": ("Гора Сампо", "Вид на Кончезеро", "Короткий подъём на лесистый холм с видом на озеро и острова", "https://gora-sampo.ru/"),
    "kivach": ("Водопад Кивач", "Заповедник", "Водопад на реке Суне среди скал и леса. Смотровые площадки находятся на экскурсионной территории заповедника", "https://zapkivach.ru/"),
    "girvas-park": ("Палеовулкан Гирвас", "Лавовые скалы", "Застывшие потоки лавы в русле Суны. Зимой часть обнажений скрывает снег", "https://igkrc.ru/images/books/putevoditel/exc10.pdf"),
    "vidlitsa": ("Берег у Видлицы", "Берег Ладоги", "Открытая Ладога у устья реки Видлицы. На карте отмечен район остановки, подход к берегу зависит от снега", ""),
    "tuloksa": ("Дюны у Тулоксы", "Песчаный берег", "Ладожский берег с песчаными дюнами. Линия на карте ведёт в район Тулоксы, к берегу можно пройти при доступном подходе", ""),
}

RUSKEALA = ["sortavala", "ahvenkoski", "ruskeala", "sortavala"]
ITINERARIES = [
    ("ladoga", "Один домик у Ладоги", "Сортавала и четыре выезда с возвращением", [
        ["spb", "sortavala"],
        RUSKEALA,
        ["sortavala", "paaso", "sortavala"],
        ["sortavala", "hiidenvuori", "impilahti", "sortavala"],
        ["sortavala", "waterfall-valley", "sortavala"],
        ["sortavala", "spb"],
    ]),
    ("two-bases", "Ладога и Онего", "Три ночи под Сортавалой, три под Петрозаводском", [
        ["spb", "sortavala"],
        RUSKEALA,
        ["sortavala", "paaso", "hiidenvuori", "sortavala"],
        ["sortavala", "impilahti", "petrozavodsk"],
        ["petrozavodsk", "kivach", "girvas-park", "petrozavodsk"],
        ["petrozavodsk", "sampo", "petrozavodsk"],
        ["petrozavodsk", "spb"],
    ]),
    ("ladoga-loop", "Вокруг Ладоги", "Шхеры на севере, открытый берег на востоке", [
        ["spb", "lahdenpohja"],
        ["lahdenpohja", "waterfall-valley", "lahdenpohja"],
        ["lahdenpohja", "paaso", "sortavala"],
        RUSKEALA,
        ["sortavala", "hiidenvuori", "impilahti", "pitkyaranta"],
        ["pitkyaranta", "vidlitsa", "tuloksa", "olonets"],
        ["olonets", "spb"],
    ]),
]


def build_route(route):
    route_id, name, summary, paths = route
    days = []
    for path in paths:
        segments = [leg(start, end, "road") for start, end in zip(path, path[1:])]
        days.append({
            "path": path,
            "lines": [segment["pts"] for segment in segments],
            "km": round(sum(segment["dist"] for segment in segments) / 1000),
            "minutes": round(sum(segment["dur"] for segment in segments) / 60),
        })
    return {"id": route_id, "name": name, "summary": summary, "days": days}


def main():
    places = {}
    for key, (name, label, text, source) in PLACES.items():
        photo_key = "girvas" if key == "girvas-park" else key
        places[key] = {
            "name": name, "label": label, "text": text, "source": source,
            "coords": C[key], "photo": PHOTO_DATA.get(photo_key, {}).get("photo"),
            "sun": trip_sun(*C[key]),
        }
    data = {"places": places, "routes": [build_route(route) for route in ITINERARIES]}
    (ROOT / "planner-data.js").write_text(
        "window.KARELIA_PLANNER = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )
    for route in data["routes"]:
        print(route["id"], [(day["km"], day["minutes"]) for day in route["days"]])


if __name__ == "__main__":
    main()
