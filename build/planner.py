"""Build the nature itinerary map from cached road segments and existing photos."""
import json
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from route import C, leg
from sun import TRIP_DATES, trip_sun

ROOT = Path(__file__).resolve().parents[1]
PHOTO_DATA = json.loads((ROOT / "data.js").read_text().removeprefix("window.KARELIA = ").strip().removesuffix(";"))["stops"]
EXPLORE_PHOTOS = json.loads(Path(__file__).with_name("explore_photos.json").read_text())
C.update({
    "waterfall-valley": (61.47763, 30.03070),
    "girvas-park": (62.48478, 33.67010),
    "koyonsaari-parking": (61.28588, 30.09038),
    "sorola-bay": (61.48102, 30.21747),
    "hiidenvuori-start": (61.71472, 30.98214),
    "koirinoja-stop": (61.65173, 31.41216),
    "petrozavodsk-station": (61.78481, 34.34612),
})

PLACES = {
    "spb": ("Санкт-Петербург", "Старт и финиш", "", ""),
    "sortavala": ("Сортавала", "Жильё в Сортавале или окрестностях", "Первые две ночи вдвоём. Отсюда удобно съездить к скалам, водопадам и мраморному каньону", ""),
    "petrozavodsk": ("Петрозаводск", "Общий дом в Петрозаводске или окрестностях", "Заселение 4 января после встречи на вокзале. Отсюда можно съездить на Сампо, Кивач или Чёртов Стул", ""),
    "petrozavodsk-station": ("Вокзал Петрозаводска", "Встреча друзей 4 января", "Площадь Гагарина, 3. Утренняя «Ласточка» из Петербурга прибывает по расписанию в 11:57. Время встречи зависит от вашего переезда с Ладоги", "https://petrozavodsk.dzvr.ru/"),
    "lahdenpohja": ("Лахденпохья", "Домик у Ладоги или в Ихале", "База на 2–5 января, чтобы съездить на Койонсаари и к Долине водопадов", ""),
    "lyaskelya": ("Ляскеля", "Домик в Ляскеле или Импилахти", "База на 5–8 января для выездов в Рускеалу и на Хийденвуори", ""),
    "olonets": ("Олонец", "Ночёвка в Олонце или Лодейном Поле", "Остановка на ночь с 8 на 9 января перед дорогой домой", ""),
    "paaso": ("Гора Паасо", "Смотровая", "Подъём по оборудованной тропе. Сверху вид на озеро, скалы и лес", "https://www.xn--80aa6bbm.xn--p1ai/"),
    "ahvenkoski": ("Ахвенкоски", "Водопады", "Каскады на реке Тохмайоки. Вокруг водопадов проходит тропа с подвесными мостами", "https://tourskazka.ru/useful_info/vodopady-karelii/ruskealskie-vodopady/"),
    "ruskeala": ("Рускеала", "Мраморный каньон", "Затопленный мраморный карьер. Можно обойти каньон по тропе и посмотреть на него сверху", "https://ruskeala.ru/"),
    "hiidenvuori": ("Гора Хийденвуори", "Ладожские шхеры", "Около 2 км по тропе нацпарка с панорамой шхер. Перед выездом уточни доступ к тропе и оформи разрешение", "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/turistskiy-marshrut-khiydenvuori/"),
    "hiidenvuori-start": ("Гора Хийденвуори", "Начало тропы", "Подъём пешком к виду на шхеры. Для посещения тропы нужно разрешение нацпарка", "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/turistskiy-marshrut-khiydenvuori/"),
    "impilahti": ("Залив Импилахти", "Берег Ладоги", "Узкий ладожский залив между скалистыми берегами. Можно выйти к воде со стороны посёлка", ""),
    "waterfall-valley": ("Долина водопадов", "Лесная тропа", "Прогулка вдоль реки Иййоки к каскадам возле посёлка Ихала", ""),
    "koyonsaari-parking": ("Койонсаари", "Парковка перед пешим подходом", "Скалы, сосны и пляжи в Ладожских шхерах. До 6 км по тропе туда и обратно. Для нацпарка нужно разрешение", "https://base.garant.ru/413980734/"),
    "sorola-bay": ("Сорола", "Деревня у залива", "Узкий залив и скалистые берега возле Змеиной горы", "https://parkladoga.ru/press/news/news-turizm/otkrytie-skalolaznogo-marshruta-zmeinaya-gora/"),
    "koirinoja-stop": ("Водопад у Койринои", "Каскад у деревни", "Мюллюкоски и остатки старой плотины на ручье Койриноя", "https://www.youtube.com/watch?v=U7RYfb8M1Jc"),
    "sampo": ("Гора Сампо", "Вид на Кончезеро", "Короткий подъём на лесистый холм с видом на озеро и острова", "https://gora-sampo.ru/"),
    "kivach": ("Водопад Кивач", "Заповедник", "Водопад на реке Суне среди скал и леса. Смотровые площадки находятся на экскурсионной территории заповедника", "https://zapkivach.ru/"),
    "girvas-park": ("Палеовулкан Гирвас", "Лавовые скалы", "Застывшие потоки лавы в русле Суны. Зимой часть обнажений скрывает снег", "https://igkrc.ru/images/books/putevoditel/exc10.pdf"),
    "vidlitsa": ("Берег у Видлицы", "Берег Ладоги", "Открытая Ладога у устья реки Видлицы. На карте отмечен район остановки, подход к берегу зависит от снега", ""),
    "tuloksa": ("Дюны у Тулоксы", "Песчаный берег", "Ладожский берег с песчаными дюнами. Линия на карте ведёт в район Тулоксы, к берегу можно пройти при доступном подходе", ""),
}

RUSKEALA = ["sortavala", "ahvenkoski", "ruskeala", "sortavala"]
CHOSEN_ROUTE = "two-bases"
VIEWPOINTS = {
    ("spb", "sortavala"): ["kuhavuori", "paaso"],
    ("sortavala", "petrozavodsk"): ["kiryavalahti", "rautalahti", "ristiniemi", "kinerma", "tolli"],
    ("petrozavodsk", "petrozavodsk"): ["devils-chair", "kivach"],
}
ITINERARIES = [
    ("ladoga", "Один домик у Ладоги", "Сортавала и четыре выезда с возвращением", [
        ["spb", "sortavala"],
        RUSKEALA,
        ["sortavala", "paaso", "sortavala"],
        ["sortavala", "hiidenvuori", "impilahti", "sortavala"],
        ["sortavala", "waterfall-valley", "sortavala"],
        ["sortavala", "spb"],
    ]),
    (CHOSEN_ROUTE, "Ладожское + Онежское", "Две ночи вдвоём, затем общий дом под Петрозаводском", [
        ["spb", "sortavala"],
        RUSKEALA,
        ["sortavala", "impilahti", "petrozavodsk-station", "petrozavodsk"],
        ["petrozavodsk", "sampo", "petrozavodsk"],
        ["petrozavodsk", "spb"],
    ]),
    ("ladoga-loop", "Вокруг Ладоги", "2–9 января · Лахденпохья, Ляскеля и Олонец", [
        ["spb", "lahdenpohja"],
        ["lahdenpohja", "koyonsaari-parking", "lahdenpohja"],
        ["lahdenpohja", "waterfall-valley", "sorola-bay", "lahdenpohja"],
        ["lahdenpohja", "paaso", "lyaskelya"],
        ["lyaskelya", "ahvenkoski", "ruskeala", "lyaskelya"],
        ["lyaskelya", "hiidenvuori-start", "impilahti", "lyaskelya"],
        ["lyaskelya", "koirinoja-stop", "vidlitsa", "tuloksa", "olonets"],
        ["olonets", "spb"],
    ]),
]


def build_route(route):
    route_id, name, summary, paths = route
    days = []
    for index, path in enumerate(paths):
        segments = [leg(start, end, "road") for start, end in zip(path, path[1:])]
        days.append({
            "path": path,
            "lines": [segment["pts"] for segment in segments],
            "km": round(sum(segment["dist"] for segment in segments) / 1000),
            "minutes": round(sum(segment["dur"] for segment in segments) / 60),
        })
        if route_id in (CHOSEN_ROUTE, "ladoga-loop"):
            days[-1]["date"] = TRIP_DATES[index].isoformat()
        if route_id == CHOSEN_ROUTE:
            viewpoints = VIEWPOINTS.get((path[0], path[-1]))
            if viewpoints:
                days[-1]["viewpoints"] = viewpoints
    result = {"id": route_id, "name": name, "summary": summary, "days": days}
    if route_id == CHOSEN_ROUTE:
        result["extraDay"] = {
            "path": ["petrozavodsk"],
            "lines": [],
            "km": 0,
            "minutes": 0,
            "date": days[-1]["date"],
            "viewpoints": VIEWPOINTS["petrozavodsk", "petrozavodsk"],
        }
        result["extendedReturnDate"] = TRIP_DATES[len(paths)].isoformat()
    return result


def write_route_kml(route, places):
    root = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    document = ET.SubElement(root, "Document")
    ET.SubElement(document, "name").text = route["name"]
    for day in route["days"]:
        placemark = ET.SubElement(document, "Placemark")
        date = int(day["date"][-2:])
        ET.SubElement(placemark, "name").text = f"{date} января · {day['km']} км"
        ET.SubElement(placemark, "description").text = " → ".join(places[key]["name"] for key in day["path"])
        line = ET.SubElement(placemark, "LineString")
        ET.SubElement(line, "tessellate").text = "1"
        ET.SubElement(line, "coordinates").text = " ".join(
            f"{lon:.5f},{lat:.5f}" for segment in day["lines"] for lat, lon in segment
        )
    stays = Counter(day["path"][-1] for day in route["days"][:-1])
    for key in dict.fromkeys(key for day in route["days"] for key in day["path"]):
        place = places[key]
        placemark = ET.SubElement(document, "Placemark")
        name = f"Ночёвка · {place['name']}" if key in stays else place["name"]
        ET.SubElement(placemark, "name").text = name
        stay_note = f"Ночей: {stays[key]}" if key in stays else ""
        ET.SubElement(placemark, "description").text = "\n".join(filter(None, (stay_note, place["label"], place["text"])))
        lat, lon = place["coords"]
        ET.SubElement(ET.SubElement(placemark, "Point"), "coordinates").text = f"{lon:.5f},{lat:.5f}"
    ET.indent(root)
    ET.ElementTree(root).write(ROOT / "export" / f"{route['id']}.kml", encoding="utf-8", xml_declaration=True)


def main():
    places = {}
    photo_keys = {
        "girvas-park": "girvas",
        "koyonsaari-parking": "koyonsaari",
        "hiidenvuori-start": "hiidenvuori",
        "koirinoja-stop": "koirinoja",
    }
    for key, (name, label, text, source) in PLACES.items():
        photo_key = photo_keys.get(key, key)
        explore_photo = EXPLORE_PHOTOS.get(key) or EXPLORE_PHOTOS.get(photo_key)
        photo = PHOTO_DATA.get(photo_key, {}).get("photo")
        if explore_photo and (explore_photo.get("season", "").startswith("Зимнее фото") or not photo):
            photo = explore_photo
        places[key] = {
            "name": name, "label": label, "text": text, "source": source,
            "coords": C[key], "photo": photo,
            "sun": trip_sun(*C[key]),
        }
    data = {"places": places, "routes": [build_route(route) for route in ITINERARIES]}
    (ROOT / "planner-data.js").write_text(
        "window.KARELIA_PLANNER = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )
    for route in data["routes"]:
        if route["id"] in (CHOSEN_ROUTE, "ladoga-loop"):
            write_route_kml(route, places)
        print(route["id"], [(day["km"], day["minutes"]) for day in route["days"]])


if __name__ == "__main__":
    main()
