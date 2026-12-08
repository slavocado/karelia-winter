"""Build the places layer and KML from the same list of points and road sections."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from route import C, leg
from sun import trip_sun

ROOT = Path(__file__).resolve().parents[1]
LOCAL_ROADS = "https://kodeks.karelia.ru/api/table/919301965/P000B"
VOTTOVAARA_PERMIT = "https://www.vodlozero.ru/tourizm/razreshenie-na-vottovaara/"
FINLAND_BORDER = "https://valtioneuvosto.fi/en/situation-at-finlands-eastern-border"

GROUPS = [
    ("skerries", "Ладожские шхеры"),
    ("to-onega", "По дороге к Онего"),
    ("ladoga-west", "Запад Ладоги"),
    ("ladoga-south", "Юг Ладоги"),
    ("ladoga-east", "Восток Ладоги"),
    ("janis", "Рускеала, Вяртсиля и Янисъярви"),
    ("loimola", "Суйстамо, Лоймола и Суоярви"),
    ("porosozero", "Поросозеро, Воттоваара и Пизанец"),
    ("onega", "Онего и долина Суны"),
    ("white-sea", "Белое море"),
    ("kuito", "Озёра Куйто"),
    ("paanajarvi", "Паанаярви"),
    ("ladoga", "Скалы и водопады у Ладоги"),
    ("finland", "Финляндия"),
]

# ID, area, title, category, coordinates, what to see, source
POINTS = [
    ("koyonsaari", "skerries", "Остров Койонсаари", "Пешая тропа", (61.28033, 30.09921),
     "Сосновые скалы и песчаные бухты. Метка у начала круглогодичной тропы нацпарка, около 6 км туда и обратно. На острове пешком, для нацпарка нужен билет",
     "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/turistskiy-marshrut-rayskiy-ostrov-koyonsaari/"),
    ("sorola-bay", "skerries", "Сорола и Змеиная гора", "Скалы у залива", (61.48102, 30.21747),
     "Узкий залив со скальными берегами. Метка у Змеиной горы рядом с Соролой, где есть виды на залив. Скальные трассы предназначены для лазания",
     "https://parkladoga.ru/press/news/news-turizm/otkrytie-skalolaznogo-marshruta-zmeinaya-gora/"),
    ("kiryavalahti", "skerries", "Кирьявалахти и гора Композиторов", "Залив и тропа", (61.78268, 30.77995),
     "Скалы над длинным заливом. От начала экотропы «Вдохновение» можно подняться на гору Композиторов. На тропе есть каскады, лесное озеро и настилы",
     "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/ekologicheskaya-tropa-vdokhnovenie/"),
    ("kuhavuori", "skerries", "Гора Кухавуори", "Смотровая в Сортавале", (61.70575, 30.67170),
     "Подъём из парка Ваккосалми к виду на Сортавалу и залив Ляппяярви. Есть видовые площадки на холме и смотровая башня",
     "https://gov10.ru/news/26-10-2026-vodonapornoy-bashne-na-gore-kukhavuori-v-sortavale-ispolnilos-100-let/"),
    ("rautalahti", "skerries", "Рауталахти и залив Ораванселькя", "Тропа вдоль шхер", (61.75404, 30.86447),
     "Сосны и скалы над ладожским заливом. Метка у стоянки у начала тропы «Северная Фиваида». Для тропы нужно разрешение нацпарка",
     "https://parkladoga.ru/upload/iblock/b7d/4mgvuxej9qlgxcpjpxxsf3dnv3szyrxm/Ladozhskie-shkhery-Severnaya-Fivaida_1.PDF"),
    ("impilahti", "skerries", "Залив Импилахти", "Берег Ладоги", C["impilahti"],
     "Узкий залив между лесистыми склонами. Метка со стороны посёлка, у вершины залива",
     "https://ru.wikipedia.org/wiki/Импилахти"),
    ("ristiniemi", "skerries", "Мыс Ристиниеми", "Открытая Ладога", (61.53620, 31.48497),
     "Каменный мыс недалеко от Питкяранты с видом на открытую воду. К берегу ведёт пешая тропа со стороны Юляристиоя",
     "https://parkladoga.ru/press/articles/biznes-sovety/mys-ristiniemi-pitkyarantskiy-rayon/"),
    ("kinerma", "to-onega", "Кинерма", "Деревня среди холмов", (61.52629, 32.82664),
     "Деревня с деревянными домами и елями на пологом холме. От трассы около 7 км в одну сторону через Ведлозеро",
     "https://kinerma.ru/"),
    ("tolli", "to-onega", "Порог Большой Толли", "Берег Шуи", (61.77903, 33.78377),
     "Короткий заезд к реке у посёлка Матросы. С берега видно порог, каменные плиты и сосны над водой. Если подъезд занесло, последнюю часть можно пройти пешком",
     "https://ticrk.ru/putevoditel/dostoprimechatelnosti-karelii/prirodnye-dostoprimechatelnosti-karelii/reki-karelii/splavnye-reki/reka-shuya/"),
    ("devils-chair", "onega", "Чёртов Стул", "Панорама Онего", (61.84000, 34.39252),
     "Скальная площадка над Петрозаводской губой. Сверху видно Онего и город на другом берегу. Последний участок пешком со стороны Соломенного",
     "https://hikarelia.ru/attractions/chertov-stul"),
    ("yastrebinoe", "ladoga-west", "Ястребиное озеро и скала Парнас", "Пешая тропа и скалы", (61.16063, 29.70654),
     "Гранитные обрывы над лесным озером в стороне от Ладоги. Метка на Парнасе. От Кузнечного это отдельный пеший выезд, зимой стоит заранее проверить тропу и подход",
     "https://www.ooptlo.ru/pdf_prav_act/reka-ragusha/N494_25-12-1996.pdf"),
    ("osinovets", "ladoga-west", "Мыс Осиновец", "Маяк и открытая Ладога", (60.11802, 31.07954),
     "Полосатый маяк над открытой Ладогой. Метка у маяка, смотреть можно с берега рядом. Поблизости музей «Дорога жизни»",
     "https://navalmuseum.ru/Files/pdf/1754914976buklet_pro_filial.pdf"),
    ("kokkorevo", "ladoga-west", "Экотропа «Ладожские берега»", "Сосновый бор и смотровая", (60.04303, 31.10392),
     "Тропа у Коккорево через сосны к мысу Сосновец. Со смотровой видно болото и Ладогу. Метка у начала маршрута, полный маршрут около 6 км",
     "https://www.ooptlo.ru/ekologicheskij-marshrut-v-zakaznike-kokkorevskij.html"),
    ("shlisselburg", "ladoga-south", "Шлиссельбург и вид на Орешек", "Исток Невы и крепость", (59.94596, 31.02986),
     "Метка у набережной в Шлиссельбурге. Стоит пройти вдоль воды до вида на остров и исток Невы. В январе крепость закрыта, её можно увидеть с материка",
     "https://spbmuseum.ru/themuseum/visitors/regis.php"),
    ("kobona", "ladoga-south", "Кобона и Ладожские каналы", "Каналы и берег", (60.02410, 31.55646),
     "Деревня у Ладоги, где рядом идут старый и новый каналы. Короткая прогулка вдоль воды и музей «Дорога жизни». Метка в деревне",
     "https://doroga-zhizni.ru/museums/muzey-kobona-doroga-zhizni/"),
    ("staraya-ladoga", "ladoga-south", "Сопки Старой Ладоги", "Панорама Волхова", (60.01195, 32.30251),
     "Курганы на высоком берегу Волхова. Отсюда видно реку и окрестности Старой Ладоги. Заезд в стороне от озера, по пути мимо Волхова",
     "https://tur-ray.ru/staraya-ladoga-attractions.html"),
    ("storozhno", "ladoga-east", "Мыс Сторожно", "Маяк и открытая Ладога", (60.53142, 32.62599),
     "Узкий мыс между Волховской и Свирской губами. Самое интересное здесь берег и высокий полосатый маяк. Зимнее состояние последнего участка дороги стоит узнать перед выездом",
     "https://spbarchives.ru/cgia_publications/-/asset_publisher/HIa8/content/id/8659887"),
    ("tuloksa-mouth", "ladoga-east", "Дюны у устья Тулоксы", "Песчаный берег и сосны", (61.11044, 32.54580),
     "Песчаные дюны, сосны и широкая Ладога. Метка на берегу. Рассчитывай на пеший подход по лесной дороге, её расчистку зимой нужно уточнить",
     "https://www.plantarium.ru/page/landscapes/point/10958.html"),
    ("vidlitsa-mouth", "ladoga-east", "Берег у устья Видлицы", "Песчаный берег и река", (61.19806, 32.38722),
     "Песчаный берег и сосновый лес у места, где Видлица выходит к Ладоге. Метка на берегу, последний участок зимой может быть пешим",
     "https://www.plantarium.ru/lang/en/page/landscape/id/90713.html"),
    ("ruskeala", "janis", "Мраморный каньон Рускеала", "Каньон", C["ruskeala"],
     "Затопленный мраморный карьер. С тропы вдоль кромки видно отвесные стенки и воду внизу", "https://ruskeala.ru/"),
    ("ahvenkoski", "janis", "Ахвенкоски", "Водопады", C["ahvenkoski"],
     "Пороги Тохмайоки и тропа с подвесными мостами над водой", "https://karelia-gardarika.ru/excursions-across-karelia/ruskealskie-vodopady/"),
    ("vyartsilya", "janis", "Вяртсиля", "Посёлок", (62.17694, 30.69722),
     "Бывший заводской посёлок на Юуванйоки. Перед поездкой в посёлок и к северному берегу озера уточни порядок въезда в погранзону", "https://sortavala.city/blog/229-sortavala-i-granica-pogranzona/"),
    ("rysya", "janis", "Рысья гора", "Смотровая", (62.13426, 30.76642),
     "Скальный выступ с видом на лес и Янисъярви. Последний участок пешком. Подъезд со стороны Вяртсиля связан с погранзоной", "https://prowalk.ru/blog/ozero-janisjarvi-rysja-gora-baza-otdyha-arsenal"),
    ("janis-lake", "janis", "Северный берег Янисъярви", "Озеро", (62.12496, 30.75454),
     "Широкое озеро со скалистыми берегами. Метка у «Гардарики» служит ориентиром, доступ к берегу на территории базы уточняй на месте", "https://karelia-gardarika.ru/excursions-across-karelia/ozero-janisjarvi/"),
    ("hyamekoski", "janis", "ГЭС Хямекоски", "Старая ГЭС", (61.85533, 30.94575),
     "Старая станция на Янисйоки и скальное русло. Ехать со стороны Харлу, смотреть с доступного берега", "https://vokrug-ladogi.ru/dostoprimechatelnosti/dejstvuyushhie-plotiny/ges-xyamekoski/"),
    ("suistamo", "loimola", "Суйстамо", "Посёлок", (61.91417, 31.14889),
     "Посёлок у озера Суйстамонъярви. В нескольких минутах от центра сохранился Никольский храм", "https://vokrug-ladogi.ru/dostoprimechatelnosti/cerkvi-chasovni-kirxi/chasovnya-nikolskaya-v-sujstamo/"),
    ("leppasyurya", "loimola", "Леппясюрья", "Посёлок", (61.85893, 31.35960),
     "Посёлок на боковой дороге из Суйстамо в Райконкоски. Метка у школы", LOCAL_ROADS),
    ("raikonkoski", "loimola", "Райконкоски и Уксунйоки", "Речные пороги", (61.92404, 31.56287),
     "Ориентир в посёлке на реке Уксунйоки. У водников в отчётах есть пороги в черте посёлка, к берегу стоит подходить с местных дорог", "https://turclub-kostroma.ru/reports/otchet-o-vodnom-pohode-3-k-s-po-yu-karelii-r-uksunyoki-r-tohmayoki"),
    ("loimola", "loimola", "Лоймола", "Озеро и станция", (61.97844, 31.74139),
     "Станция у южной части Лоймоланъярви. В этом районе из озера вытекает река Лоймоланйоки", "https://railwayz.info/photolines/station/4155"),
    ("kollas", "loimola", "Колласъярви", "Мемориал", (61.99012, 31.78806),
     "Лесной мемориал советским и финским солдатам на высотах Колла рядом с дорогой из Лоймолы", "https://ru-sights.ru/respublika-kareliya/suoyarvskiy-munitsipalnyy-okrug/kollasyarvi/"),
    ("suoyarvi", "loimola", "Суоярви", "Город у озера", (62.088, 32.365),
     "Город на южном берегу одноимённого озера. Отсюда расходятся дороги на Лоймолу и Поросозеро", "https://ticrk.ru/regions/region/?ID=7518"),
    ("kaipa", "loimola", "Бывшая станция Кайпа", "Архитектура", (62.11869, 32.39119),
     "Деревянный вокзал финского периода. Сейчас это жилой дом, посмотреть на него можно снаружи", "https://railwayz.info/photolines/station/25410"),
    ("veshkelitsa", "loimola", "Вешкелица", "Село среди озёр", (61.92007, 32.81309),
     "Село на холмах между семью озёрами. Можно заехать ради видов на воду и старой деревянной застройки", "https://kareliya.ru/useful/pryazha/veshkelica.html"),
    ("porosozero", "porosozero", "Поросозеро", "Посёлок на Суне", (62.71895, 32.73202),
     "Посёлок на реке Суне и ориентир на лесной дороге к Гимолам", "https://regionum.ru/respublika-kareliya/suoyarvskiy-rayon/porosozero/"),
    ("valazma", "porosozero", "Валазминский порог", "Порог и история", (62.68263, 32.80258),
     "Порог на Суне, у которого стоял чугуноплавильный завод. Метка на пороге, зимний подход с дороги не проверен", "https://tur-ray.ru/kareliya-vodopady.html#%E2%84%9618"),
    ("gimoly", "porosozero", "Гимолы", "Посёлок у озера", C["gimoly"],
     "Точка у Гимольского озера и ориентир на южном подходе к Воттовааре", "https://vottovaara.info/map/"),
    ("vottovaara", "porosozero", "Воттоваара", "Гора", C["vottovaara"],
     "Скальные уступы, небольшие озёра и сухие сосны на вершине. Нужен пропуск нацпарка. Метка на горе, зимний подъезд к началу тропы нужно уточнить отдельно", VOTTOVAARA_PERMIT),
    ("pizanets", "porosozero", "Озеро Пизанец", "Скальное озеро", (63.23920, 32.94570),
     "Длинное узкое озеро между скальными берегами. Метка у северного конца. Это отдельный участок нацпарка «Воттоваара», с разрешением и отдельным подъездом, состояние которого зимой нужно уточнять",
     "https://vodlozero.ru/vottovaara/karta/"),
    ("sampo", "onega", "Гора Сампо", "Смотровая", C["sampo"],
     "Лесистый холм над Кончезером. Сверху видно озеро и острова",
     "https://gora-sampo.ru/"),
    ("kivach", "onega", "Водопад Кивач", "Заповедник", C["kivach"],
     "Ступени водопада на Суне и смотровые площадки. Зимой вокруг воды нарастают ледяные наплывы",
     "https://zapkivach.ru/"),
    ("girvas-park", "onega", "Палеовулкан Гирвас", "Лавовые скалы", (62.48478, 33.67010),
     "Древние лавовые потоки в русле Суны рядом с плотиной. Часть скал зимой скрыта снегом",
     "https://igkrc.ru/images/books/putevoditel/exc10.pdf"),
    ("lysuha", "onega", "Гора Лысуха", "Панорама Онего", (62.90128, 34.43337),
     "Смотровая над Медвежьегорском и Онежским озером. В скале остались финские тоннельные укрепления. Метка у входа в тоннельный комплекс",
     "https://photo-review.ru/kareliya/gora-lysuha-i-finskie-ukrepleniya.html"),
    ("tolvuya", "onega", "Толвуя", "Берег Заонежья", C["tolvuya"],
     "Село на берегу Повенецкого залива Онего. По дороге сюда открываются виды на заонежские деревни и воду",
     "https://economy.gov10.ru/news/14-02-2026-medvezhegorskiy-rayon-issleduyte-mesta-sily-za-predelami-ostrova-kizhi/"),
    ("rabocheostrovsk", "white-sea", "Берег в Рабочеостровске", "Белое море", C["rabocheostrovsk"],
     "Каменистый берег у выхода Кеми в Белое море, острова и причалы. Метка в посёлке; берег можно посмотреть с суши",
     "https://shootingphoto.ru/blog/tpost/foto-kemi-i-rabocheostrovska"),
    ("zalavruga", "white-sea", "Петроглифы Залавруги", "Наскальные рисунки", (64.49823, 34.67462),
     "Рисунки охоты и лодок на скалах у старой протоки Выга. Петроглифы под открытым небом, зимой их может закрывать снег",
     "https://belomorsklib.karelia.ru/kraevedenie/kraevedcheskie_resursi/vechnie_pismena__kulturnii_kod_belomorskogo_raiona/site318/site332"),
    ("kalevala", "kuito", "Калевала и Среднее Куйто", "Озеро и посёлок", C["kalevala"],
     "Посёлок на северном берегу Среднего Куйто. Можно совместить прогулку у воды с деревянной застройкой и музеем рунопевцев",
     "https://visitkalevala.ru/turizm/"),
    ("voknavolok", "kuito", "Вокнаволок", "Деревня у озера", C["voknavolok"],
     "Рунопевческая деревня на Верхнем Куйто, с деревянными домами и видом на озёрный залив",
     "https://hikarelia.ru/attractions/voknavolok"),
    ("kivakka", "paanajarvi", "Гора Кивакка", "Гора и панорама", C["kivakka"],
     "С вершины открывается вид на Пяозеро, долину Оланги и соседние сопки. Зимнее посещение и транспорт согласуют с нацпарком",
     "https://base.garant.ru/414034761/"),
    ("kivakkakoski", "paanajarvi", "Киваккакоски", "Порог Оланги", C["kivakkakoski"],
     "Широкий каскад на реке Оланге. Зимой до порога ходят по маршрутам парка, доступ зависит от сезона и условий",
     "https://legendary-karelia.ru/to-do/ekomarshruty-v-natsionalnom-parke-paanayarvi/"),
    ("paana-lake", "paanajarvi", "Озеро Паанаярви", "Озеро и красные скалы", (66.27000, 30.00333),
     "Длинное глубокое озеро между скальными стенами. На фото скала Рускеакаллио зимой. Метка на озере, зимний маршрут оформляют через визит центр в Пяозерском",
     "https://base.garant.ru/414034815/"),
    ("paaso", "ladoga", "Паасо", "Смотровая", C["paaso"],
     "Скальный холм над Хелюля. С вершины видно озеро, лес и изгиб железной дороги", "https://www.xn--80aa6bbm.xn--p1ai/"),
    ("hiidenvuori", "skerries", "Хийденвуори", "Смотровая", C["hiidenvuori"],
     "Короткий подъём к панораме Ладожских шхер. У нацпарка есть описание тропы и правила посещения", "https://parkladoga.ru/totravel/vidy-turov/ekologicheskie-marshruty-i-tropy/turistskiy-marshrut-khiydenvuori/"),
    ("koirinoja", "ladoga", "Мюллюкоски у Койриноя", "Водопад", (61.65173, 31.41216),
     "Каскад прямо у деревни. У ручья сохранился остов плотины бывшей малой ГЭС", "https://www.youtube.com/watch?v=U7RYfb8M1Jc"),
    ("belye-mosty", "ladoga", "Белые мосты", "Водопад", C["belye_mosty"],
     "Юканкоски на Кулисмайоки. Метка на водопаде, состояние последних километров лесной дороги зависит от сезона", "https://karelia.news/news/10258381/samye-krasivye-vodopady-karelii-gde-nakhodyatsya-i-kak-dobratsya/"),
    ("koli", "finland", "Укко Коли, 347 м", "Смотровая", (63.09439, 29.80886),
     "Твоя точка из ссылки. Скала над озером Пиелинен в Финляндии. Сухопутные переходы из России закрыты до дальнейшего уведомления", FINLAND_BORDER),
]

# Waypoints select the intended roads rather than the fastest through route.
C.update({item[0]: item[4] for item in POINTS})
C.update({
    "soanlahti-junction": (62.03981, 31.06989),
    "piytsiyoki-road": (62.03483, 32.10044),
    "suoyarvi-road": (62.083, 32.355),
    "lakhkolampi-road": (62.42944, 32.63711),
})

ROADS = [
    ("around-janis", "janis", "Вяртсиля → Суйстамо", "Лесная дорога",
     "Объезд Янисъярви с севера и востока через район Соанлахти. Заезды к озеру и Рысьей горе можно прикинуть по соседним меткам. У Вяртсиля проверь режим погранзоны",
     "https://vokrug-ladogi.ru/dostoprimechatelnosti/skaly/rysya-gora/", ["vyartsilya", "janis-lake", "soanlahti-junction", "suistamo"]),
    ("to-raikonkoski", "loimola", "Суйстамо → Райконкоски", "Местная дорога",
     "Окрестная дорога через Леппясюрью и Майсулу. Дальше можно продолжить на Лоймолу",
     LOCAL_ROADS, ["suistamo", "leppasyurya", "raikonkoski"]),
    ("to-suoyarvi", "loimola", "Райконкоски → Суоярви", "86К-13",
     "Выезд из Райконкоски на 86К-13, затем Лоймола, развилка у Колласъярви и Пийтсиёки. Линия заканчивается на въезде в Суоярви",
     "https://velotrex.ru/trackview.php?file=4821", ["raikonkoski", "loimola", "piytsiyoki-road", "suoyarvi-road"]),
    ("to-porosozero", "porosozero", "Суоярви → Поросозеро", "86К-14",
     "Тот самый перегон на север: мимо поворота на Найстенъярви и через Лахколампи. Региональная дорога с разным покрытием, в Лахколампи в 2026 году ремонтировали участок",
     "https://gazeta-suoyarvi.ru/?action=view&id=31035&module=articles", ["suoyarvi-road", "lakhkolampi-road", "porosozero"]),
    ("to-gimoly", "porosozero", "Поросозеро → Гимолы", "86К-7",
     "Продолжение по лесной дороге в сторону Гимольского озера. Линия заканчивается в посёлке Гимолы",
     "https://kodivaara.ru/route", ["porosozero", "gimoly"]),
]


def feature(item_id, group, name, label, text, source, **geometry):
    return dict(id=item_id, group=group, name=name, label=label, text=text, source=source, **geometry)


def road_feature(item):
    item_id, group, name, label, text, source, via = item
    segments = [leg(a, b, "road") for a, b in zip(via, via[1:])]
    coords = [point for segment in segments for point in segment["pts"]]
    km = round(sum(segment["dist"] for segment in segments) / 1000)
    print(f"{name}: {km} км")
    text += " Геометрия по OSM. Зимний проезд не проверен"
    return feature(item_id, group, name, f"{label} · ≈ {km} км", text, source, line=coords)


def write_kml(items):
    root = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = ET.SubElement(root, "Document")
    ET.SubElement(doc, "name").text = "Карелия: места и дороги"
    for item in items:
        placemark = ET.SubElement(doc, "Placemark")
        ET.SubElement(placemark, "name").text = item["name"]
        ET.SubElement(placemark, "description").text = "\n".join(item[key] for key in ("label", "text", "source"))
        line = item.get("line")
        geometry = ET.SubElement(placemark, "LineString" if line else "Point")
        if line:
            ET.SubElement(geometry, "tessellate").text = "1"
        ET.SubElement(geometry, "coordinates").text = " ".join(
            f"{lon:.5f},{lat:.5f}" for lat, lon in (line or [item["coords"]])
        )
    ET.indent(root)
    (ROOT / "export").mkdir(exist_ok=True)
    ET.ElementTree(root).write(ROOT / "export" / "places-and-roads.kml", encoding="utf-8", xml_declaration=True)


def main():
    photos = json.loads((Path(__file__).with_name("explore_photos.json")).read_text())
    items = [feature(item_id, group, name, label, text, source, coords=coords, photo=photos[item_id],
                     sun=trip_sun(*coords))
             for item_id, group, name, label, coords, text, source in POINTS]
    items.extend(road_feature(item) for item in ROADS)
    data = {"groups": GROUPS, "items": items}
    (ROOT / "explore-data.js").write_text(
        "window.KARELIA_EXPLORE = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    )
    write_kml(items)


if __name__ == "__main__":
    main()
