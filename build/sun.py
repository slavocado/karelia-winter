"""Восход, закат и длина светлого дня (алгоритм NOAA), время московское UTC+3."""
import math
from datetime import date, timedelta


TRIP_DATES = tuple(date(2027, 1, 2) + timedelta(days=i) for i in range(9))
UTC_OFFSET = 180


def solar_position(julian_day):
    """Return declination (radians) and equation of time (minutes) per NOAA."""
    t = (julian_day - 2451545) / 36525
    mean_longitude = math.radians((280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360)
    anomaly = math.radians(357.52911 + t * (35999.05029 - 0.0001537 * t))
    eccentricity = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    center = (math.sin(anomaly) * (1.914602 - t * (0.004817 + 0.000014 * t))
              + math.sin(2 * anomaly) * (0.019993 - 0.000101 * t)
              + math.sin(3 * anomaly) * 0.000289)
    omega = math.radians(125.04 - 1934.136 * t)
    longitude = mean_longitude + math.radians(center - 0.00569 - 0.00478 * math.sin(omega))
    tilt = math.radians(23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - 0.001813 * t))) / 60) / 60
                        + 0.00256 * math.cos(omega))
    declination = math.asin(math.sin(tilt) * math.sin(longitude))
    y = math.tan(tilt / 2) ** 2
    equation = (y * math.sin(2 * mean_longitude) - 2 * eccentricity * math.sin(anomaly)
                + 4 * eccentricity * y * math.sin(anomaly) * math.cos(2 * mean_longitude)
                - 0.5 * y ** 2 * math.sin(4 * mean_longitude) - 1.25 * eccentricity ** 2 * math.sin(2 * anomaly))
    return declination, 4 * math.degrees(equation)


def solar_day(lat, lon, day):
    """Return minute-of-day events in Moscow time for a level horizon."""
    latitude = math.radians(lat)
    julian_midnight = day.toordinal() + 1721424.5 - UTC_OFFSET / 1440
    mean_noon = 720 + UTC_OFFSET - 4 * lon

    def position_at(minute):
        return solar_position(julian_midnight + minute / 1440)

    def crossing(altitude, direction):
        time = mean_noon
        for _ in range(3):
            declination, equation = position_at(time)
            cosine = ((math.sin(math.radians(altitude)) - math.sin(latitude) * math.sin(declination))
                      / (math.cos(latitude) * math.cos(declination)))
            if not -1 <= cosine <= 1:
                return None
            time = mean_noon - equation + direction * 4 * math.degrees(math.acos(cosine))
        return round(time)

    _, equation = position_at(mean_noon)
    noon = mean_noon - equation
    declination, _ = position_at(noon)
    return {
        "dawn": crossing(-6, -1),
        "rise": crossing(-0.833, -1),
        "noon": round(noon),
        "set": crossing(-0.833, 1),
        "dusk": crossing(-6, 1),
        "height": round(90 - abs(lat - math.degrees(declination)), 1),
    }


def trip_sun(lat, lon):
    return {day.isoformat(): solar_day(lat, lon, day) for day in TRIP_DATES}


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
