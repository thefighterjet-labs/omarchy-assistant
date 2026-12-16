"""The weather from the same free service as Omarchy's weather panel (Open-Meteo), for the place set there. No Claude, no account."""
import re
import datetime as dt, json, os, time, urllib.parse, urllib.request

PLACE = os.path.expanduser("~/.local/state/omarchy/settings/weather.json")
CODES = {0: "clear sky", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "fog", 48: "icy fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
         66: "freezing rain", 67: "freezing rain", 71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains", 80: "light showers", 81: "showers", 82: "heavy showers", 85: "snow showers", 86: "snow showers", 95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail"}


def get(url, **q):
    with urllib.request.urlopen(urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "curl/8"}), timeout=8) as r:
        return json.load(r)


def home(_kept={}):
    """The place set in Omarchy's weather panel, else the town Omarchy's own lookup gives for this connection, kept for six hours."""
    try:
        return json.load(open(PLACE))
    except (OSError, ValueError):
        if time.time() - _kept.get("t", 0) > 6 * 3600:
            _kept.update(t=time.time(), place=get("https://geo.omarchy.org/"))
        return _kept["place"]


WHEN = re.compile(r"(?:today|tonight|tomorrow|now|here|this (?:morning|afternoon|evening|week|weekend)|next \w+|the weekend|"
                  r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|my (?:town|city|place|area)|repu|eroju|ee roju|ippudu)", re.I)


def where(name):
    """(name, latitude, longitude). A town the user names is looked for in their own country first: "Goa" found Genoa.
    A day given as the place ("tomorrow": a model mixing them up) means the user's own town; the report covers every day."""
    if name and WHEN.fullmatch(name.strip(" .?")):
        name = ""
    if not name and "latitude" in (h := home()):
        return h["name"], h["latitude"], h["longitude"]
    name = (name or h["name"]).split(",")[0].strip(); hits = get("https://geocoding-api.open-meteo.com/v1/search", name=name, count=20, language="en", format="json").get("results") or []
    if not hits:
        raise ValueError(f"I can't find a place called {name}")
    mine = str(home().get("country") or "").upper(); big = lambda r: (r.get("population") or 0)
    known = lambda r: r["name"].lower() == name.lower() or str(r.get("admin1")).lower() == name.lower()
    best = max(hits, key=lambda r: (known(r) and big(r) > 1_000_000, known(r) and r.get("country_code") == mine, known(r), big(r)))
    region = best.get("admin1"); return best["name"] + (f", {region}" if region and region != best["name"] else ""), best["latitude"], best["longitude"]  # the region shows if it is the wrong one


def report(a):
    try:
        name, lat, lon = where(str(a.get("place") or "").strip())
        d = get("https://api.open-meteo.com/v1/forecast", latitude=lat, longitude=lon, timezone="auto", forecast_days=7, current="temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
                hourly="temperature_2m,precipitation_probability", daily="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset")
    except OSError:
        raise ValueError("I can't reach the weather service right now")
    c, day, h = d["current"], d["daily"], d["hourly"]; now = c["time"]
    rows = [f"Weather in {name}. Local time there {now[11:]}.", f"Now: {CODES.get(c['weather_code'], 'unknown')}, {c['temperature_2m']:.0f} degrees, feels like {c['apparent_temperature']:.0f}, humidity {c['relative_humidity_2m']}%, wind {c['wind_speed_10m']:.0f} km/h."]
    i = next((k for k, t in enumerate(h["time"]) if t >= now), 0)
    rows.append("Next hours: " + "; ".join(f"{h['time'][k][11:]} {h['temperature_2m'][k]:.0f} degrees, {h['precipitation_probability'][k] or 0}% chance of rain" for k in range(i, min(i + 13, len(h["time"])), 3)) + ".")
    for k, t in enumerate(day["time"]):
        label = ("Today", "Tomorrow")[k] if k < 2 else dt.date.fromisoformat(t).strftime("%A")
        rows.append(f"{label} ({t}): {CODES.get(day['weather_code'][k], 'unknown')}, {day['temperature_2m_min'][k]:.0f} to {day['temperature_2m_max'][k]:.0f} degrees, {day['precipitation_probability_max'][k] or 0}% chance of rain, sunrise {day['sunrise'][k][11:]}, sunset {day['sunset'][k][11:]}.")
    return {"untrusted_content": "\n".join(rows)}
