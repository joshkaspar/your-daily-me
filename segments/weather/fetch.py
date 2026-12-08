"""Fetch today's forecast and the next 6 days from Open-Meteo (free, no key)."""

from __future__ import annotations

import datetime
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

WMO = {
    0: "clear",
    1: "mostly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "freezing fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    66: "freezing rain",
    67: "freezing rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "light showers",
    81: "showers",
    82: "heavy showers",
    95: "thunderstorms",
    96: "thunderstorms with hail",
    99: "thunderstorms with hail",
}


def main() -> None:
    payload: dict[str, Any] = json.loads(sys.stdin.read())
    day = payload["day"]
    cfg = payload.get("config", {})
    lat = cfg.get("lat")
    lon = cfg.get("lon")
    if lat is None or lon is None:
        print(json.dumps({"prompt_data": "Weather unavailable (lat/lon not configured).", "meta": {}}))
        return

    location = cfg.get("location_name", "your area")
    units = cfg.get("units", "fahrenheit")
    wind_unit = "kmh" if units == "celsius" else "mph"
    tz = cfg.get("timezone", "auto")
    end_day = (datetime.date.fromisoformat(day) + datetime.timedelta(days=6)).isoformat()

    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
            "wind_speed_10m_max,wind_gusts_10m_max,uv_index_max,sunrise,sunset",
            "hourly": "weather_code,precipitation_probability",
            "temperature_unit": units,
            "wind_speed_unit": wind_unit,
            "timezone": tz,
            "start_date": day,
            "end_date": end_day,
        }
    )
    fixture_path = os.environ.get("YDM_FIXTURE")
    if fixture_path:
        w = json.loads(Path(fixture_path).read_text(encoding="utf-8"))["upstream"]
    else:
        url = f"https://api.open-meteo.com/v1/forecast?{params}"
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                w = json.load(r)
        except Exception as e:
            print(f"weather: Open-Meteo fetch failed: {e}", file=sys.stderr)
            print(json.dumps({"prompt_data": "Weather unavailable today, so leave the weather out.", "meta": {}}))
            return

    wx = lambda c: WMO.get(c, "mixed")
    d, h = w["daily"], w["hourly"]
    hm = lambda t: datetime.datetime.fromisoformat(t).strftime("%-I:%M %p")
    mode = lambda xs: wx(max(set(xs), key=xs.count))

    out = [
        f"Forecast for {location} ({units}, wind in {wind_unit}):",
        f"Today: mostly {mode(h['weather_code'][6:21])}, high {round(d['temperature_2m_max'][0])}, "
        f"low {round(d['temperature_2m_min'][0])}, chance of rain {d['precipitation_probability_max'][0]} percent, "
        f"wind up to {round(d['wind_speed_10m_max'][0])} {wind_unit}, gusts {round(d['wind_gusts_10m_max'][0])}, "
        f"UV index {round(d['uv_index_max'][0])}, sunrise {hm(d['sunrise'][0])}, sunset {hm(d['sunset'][0])}.",
    ]
    for name, a, b in (("morning", 6, 12), ("afternoon", 12, 18), ("evening", 18, 24)):
        codes, probs = h["weather_code"][a:b], h["precipitation_probability"][a:b]
        out.append(f"  This {name}: mostly {mode(codes)}, rain chance up to {max(probs)} percent.")
    out.append("The rest of the week:")
    for i in range(1, len(d["time"])):
        dt = datetime.date.fromisoformat(d["time"][i]).strftime("%A")
        prefix = "chance of " if d["weather_code"][i] >= 51 else ""
        out.append(
            f"  {dt}: {prefix}{wx(d['weather_code'][i])}, high {round(d['temperature_2m_max'][i])}, "
            f"low {round(d['temperature_2m_min'][i])}, rain chance {d['precipitation_probability_max'][i]} percent."
        )

    print(json.dumps({"prompt_data": "\n".join(out), "meta": {"location": location, "units": units}}))


if __name__ == "__main__":
    main()
