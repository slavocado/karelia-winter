# Карелия зимой

Карта шести маршрутов на неделю из Питера на своей машине в новогодние. Открывать `index.html` через сервер: конфигурация `karelia-winter` в `.claude/launch.json`, порт 8853, или `python3 serve.py`.

## Хостинг

Публичная ссылка: https://karelia-winter.onrender.com

Статический сайт `karelia-winter` на Render в воркспейсе Tech's workspace, собирается из публичного репозитория [slavocado/karelia-winter](https://github.com/slavocado/karelia-winter), ветка `main`. Автодеплой включён: любой push в `main` выкатывается сам за минуту. Push по HTTPS: SSH-ключа под GitHub нет, а с VPN без `http.postBuffer` большой push обрывается

## Что где

| Файл | Что внутри |
|---|---|
| `index.html` | Вся страница: Leaflet, вкладки, попапы, тёмная тема |
| `data.js` | Собранные данные, руками не править |
| `photos/` | Отобранные фото с Wikimedia Commons, авторы и лицензии в попапах |
| `build/routes_def.py` | Точки маршрутов по дням и тип каждого перегона: дорога, лесная, снегоход |
| `build/content.py` | Тексты точек, маршрутов, советов и список источников |
| `build/photo_choice.json` | Какой кадр из кандидатов взят для точки, `null` значит без фото |

## Пересобрать

```bash
cd build
python3 route.py      # геометрия дорог: OSRM, лесные через Valhalla, кэш в legs.json
python3 photos.py     # кандидаты фото с Commons в cand/
python3 build.py      # data.js и photos/
```

После правки текста в `content.py` достаточно `build.py`. Новая точка: координаты в `geo_raw.json` или в словарь `C` в `routes_def.py`, текст в `STOPS`, потом все три шага.

## Что учесть

- Время за рулём зимой: навигатор, умноженный на 1,3 для трасс и на 2 для лесных дорог. Это прикидка, не замер
- Свет посчитан формулой NOAA на 2 января 2027
- Сайты КарелияОК и kalevala-welt с иностранного IP не открываются, в источниках ссылки на Web Archive
- Подложка OSM: CARTO в ноябре 2026 отдавал вместо плиток заглушку "API KEY REQUIRED"
