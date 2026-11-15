"""Восход, закат и длина светлого дня (алгоритм NOAA), время московское UTC+3."""
import math
from datetime import date


def sun_times(lat, lon, d=date(2027, 1, 2)):
    n = d.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                    - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    zen = math.radians(90.833)
    la = math.radians(lat)
    cos_ha = (math.cos(zen) / (math.cos(la) * math.cos(decl))) - math.tan(la) * math.tan(decl)
    if cos_ha >= 1: return None  # полярная ночь
    if cos_ha <= -1: return "day"
    ha = math.degrees(math.acos(cos_ha))
    rise = 720 - 4 * (lon + ha) - eqt + 180  # минуты, UTC+3
    sset = 720 - 4 * (lon - ha) - eqt + 180
    return rise, sset


def fmt(m):
    return f"{int(m // 60)}:{int(m % 60):02d}"


def daylight(lat, lon):
    r = sun_times(lat, lon)
    if r is None: return {"rise": None, "set": None, "len": 0, "txt": "полярная ночь"}
    rise, sset = r
    L = sset - rise
    return {"rise": fmt(rise), "set": fmt(sset), "len": round(L), "txt": f"{int(L // 60)} ч {int(L % 60):02d} мин"}


if __name__ == "__main__":
    for name, la, lo in [("СПб", 59.94, 30.31), ("Сортавала", 61.70, 30.69), ("Петрозаводск", 61.79, 34.37),
                         ("Кемь", 64.96, 34.60), ("Калевала", 65.20, 31.18), ("Пяозерский", 65.77, 31.07),
                         ("Паанаярви", 66.24, 30.57)]:
        print(name, daylight(la, lo))
