"""Live Tamil Nadu & India weather via Open-Meteo Forecast + Geocoding (free, no API key required).

Never fabricates forecasts or substitutes a wrong district when a location is unknown or unreachable.
"""

import asyncio
from datetime import datetime, timedelta, timezone
import time
from typing import Any

from app.services.http_pool import get_http_client

_GEOCODE_CACHE: dict[str, tuple[float, float, str, str]] = {}
_WEATHER_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_WEATHER_TTL_SECONDS = 300.0

DISTRICT_COORDS: dict[str, tuple[float, float, str, str]] = {
    "madurai": (9.9252, 78.1198, "Madurai", "மதுரை"),
    "thanjavur": (10.7870, 79.1378, "Thanjavur", "தஞ்சாவூர்"),
    "coimbatore": (11.0168, 76.9558, "Coimbatore", "கோயம்புத்தூர்"),
    "salem": (11.6643, 78.1460, "Salem", "சேலம்"),
    "trichy": (10.7905, 78.7047, "Trichy", "திருச்சி"),
    "chennai": (13.0827, 80.2707, "Chennai", "சென்னை"),
    "tenkasi": (8.9600, 77.3153, "Tenkasi", "தென்காசி"),
    "tirunelveli": (8.7139, 77.7567, "Tirunelveli", "திருநெல்வேலி"),
    "erode": (11.3410, 77.7172, "Erode", "ஈரோடு"),
    "dindigul": (10.3624, 77.9695, "Dindigul", "திண்டுக்கல்"),
    "vellore": (12.9165, 79.1325, "Vellore", "வேலூர்"),
    "thoothukudi": (8.7642, 78.1348, "Thoothukudi", "தூத்துக்குடி"),
    "kanyakumari": (8.1833, 77.4119, "Kanyakumari (Nagercoil)", "கன்னியாகுமரி"),
    "tiruppur": (11.1085, 77.3411, "Tiruppur", "திருப்பூர்"),
    "pollachi": (10.6588, 77.0087, "Pollachi", "பொள்ளாச்சி"),
    "karur": (10.9601, 78.0766, "Karur", "கரூர்"),
    "namakkal": (11.2189, 78.1674, "Namakkal", "நாமக்கல்"),
    "krishnagiri": (12.5186, 78.2137, "Krishnagiri", "கிருஷ்ணகிரி"),
    "dharmapuri": (12.1211, 78.1582, "Dharmapuri", "தர்மபுரி"),
    "ramanathapuram": (9.3639, 78.8395, "Ramanathapuram", "ராமநாதபுரம்"),
    "sivaganga": (9.8433, 78.4809, "Sivaganga", "சிவகங்கை"),
    "virudhunagar": (9.5680, 77.9624, "Virudhunagar", "விருதுநகர்"),
    "cuddalore": (11.7480, 79.7714, "Cuddalore", "கடலூர்"),
    "villupuram": (11.9401, 79.4861, "Villupuram", "விழுப்புரம்"),
    "kanchipuram": (12.8342, 79.7036, "Kanchipuram", "காஞ்சிபுரம்"),
    "tiruvannamalai": (12.2253, 79.0747, "Tiruvannamalai", "திருவண்ணாமலை"),
    "nagapattinam": (10.7672, 79.8449, "Nagapattinam", "நாகப்பட்டினம்"),
    "pudukkottai": (10.3797, 78.8208, "Pudukkottai", "புதுக்கோட்டை"),
    "theni": (10.0104, 77.4768, "Theni", "தேனி"),
    "nilgiris": (11.4102, 76.6950, "The Nilgiris (Ooty)", "நீலகிரி (ஊட்டி)"),
    "ariyalur": (11.1401, 79.0786, "Ariyalur", "அரியலூர்"),
    "perambalur": (11.2342, 78.8807, "Perambalur", "பெரம்பலூர்"),
    "chengalpattu": (12.6819, 79.9888, "Chengalpattu", "செங்கல்பட்டு"),
    "ranipet": (12.9224, 79.3324, "Ranipet", "ராணிப்பேட்டை"),
    "kallakurichi": (11.7384, 78.9639, "Kallakurichi", "கள்ளக்குறிச்சி"),
    "mayiladuthurai": (11.1018, 79.6524, "Mayiladuthurai", "மயிலாடுதுறை"),
    "tirupattur": (12.4950, 78.5678, "Tirupattur", "திருப்பத்தூர்"),
    "tiruvallur": (13.1438, 79.9089, "Tiruvallur", "திருவள்ளூர்"),
    "tiruvarur": (10.7726, 79.6368, "Tiruvarur", "திருவாரூர்"),
}


async def _geocode_place(place_name: str) -> tuple[float, float, str, str] | None:
    """Resolve any Tamil Nadu / Indian town or district via Open-Meteo Geocoding API."""
    cache_key = place_name.strip().lower()
    if cache_key in _GEOCODE_CACHE:
        return _GEOCODE_CACHE[cache_key]

    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": place_name.strip(), "count": 5, "language": "en", "format": "json"}
    try:
        client = get_http_client(timeout=10.0)
        resp = await client.get(url, params=params, timeout=10.0)
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if results:
            chosen = (
                next((r for r in results if r.get("country_code") == "IN" and "tamil nadu" in (r.get("admin1") or "").lower()), None)
                or next((r for r in results if r.get("country_code") == "IN"), None)
                or results[0]
            )
            name = chosen.get("name", place_name.title())
            admin1 = chosen.get("admin1")
            display_en = f"{name}, {admin1}" if admin1 and admin1.lower() not in name.lower() else name
            resolved_tuple = (float(chosen["latitude"]), float(chosen["longitude"]), display_en, name)
            _GEOCODE_CACHE[cache_key] = resolved_tuple
            return resolved_tuple
    except Exception:
        pass

    # Fallback geocoder when Open-Meteo geocoding is rate-limited on cloud IPs
    try:
        client = get_http_client(timeout=10.0)
        nom_resp = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": f"{place_name.strip()}, India", "format": "json", "limit": 3},
            headers={"User-Agent": "FarmerHelpline/1.0 (github.com/Manoj-2007-03/FARMER_07)"},
            timeout=8.0,
        )
        nom_resp.raise_for_status()
        nom_results = nom_resp.json() or []
        if nom_results:
            top = nom_results[0]
            name = place_name.strip().title()
            resolved_tuple = (float(top["lat"]), float(top["lon"]), name, name)
            _GEOCODE_CACHE[cache_key] = resolved_tuple
            return resolved_tuple
    except Exception:
        pass
    return None


async def fetch_live_weather(location_query: str) -> dict[str, Any]:
    """Fetch verified real-time weather for the exact requested district/town."""
    cleaned = location_query.strip().lower()
    if cleaned in DISTRICT_COORDS:
        lat, lon, dist_en, dist_ta = DISTRICT_COORDS[cleaned]
        resolved = True
    else:
        geo = await _geocode_place(location_query)
        if not geo:
            label = location_query.strip().title() or "Requested Location"
            return {
                "found": False,
                "live": False,
                "district_en": label,
                "district_ta": label,
                "alert_level": "UNKNOWN",
                "today_ta": f"'{label}' இடத்திற்கான நேரடி வானிலை தகவலைக் கண்டறிய முடியவில்லை.",
                "today_en": f"Could not find live weather data for '{label}'.",
                "action_ta": "சரியான நகரம் அல்லது மாவட்டப் பெயரைத் தெளிவாகக் குறிப்பிடவும் (எ.கா: Tenkasi, Madurai, Erode).",
                "action_en": "Please verify the town or district name (e.g., Tenkasi, Madurai, Erode).",
                "source": "Location Not Resolved",
            }
        lat, lon, dist_en, dist_ta = geo
        resolved = True

    weather_key = f"{lat:.4f},{lon:.4f}"
    cached = _WEATHER_CACHE.get(weather_key)
    if cached and (time.monotonic() - cached[0]) < _WEATHER_TTL_SECONDS:
        return cached[1].copy()

def _build_weather_result(
    *,
    resolved: bool,
    dist_ta: str,
    dist_en: str,
    curr_temp: float,
    humidity: float | int | None,
    wind: float | int | None,
    tomorrow_rain_prob: int,
    tomorrow_rain_mm: float,
    today_tmin: float | None,
    today_tmax: float | None,
    has_thunderstorm: bool,
    five_day_summary: list[str],
    obs_time: str,
    source: str,
) -> dict[str, Any]:
    high_wind = wind is not None and wind >= 30
    heat_stress = today_tmax is not None and today_tmax >= 38

    humidity_ta = f", ஈரப்பதம் {humidity}%" if humidity is not None else ""
    humidity_en = f", humidity {humidity}%" if humidity is not None else ""
    wind_en = f", wind {wind} km/h" if wind is not None else ""
    minmax_en = f" (Min {today_tmin}°C / Max {today_tmax}°C)" if today_tmin is not None and today_tmax is not None else ""
    obs_suffix = f" (at {obs_time} IST)" if obs_time else ""

    if has_thunderstorm:
        alert_level = "HIGH"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. இடி, மின்னல் மற்றும் மழை எச்சரிக்கை ({tomorrow_rain_prob}%)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. Thunderstorm/lightning risk; tomorrow rain {tomorrow_rain_prob}% ({tomorrow_rain_mm} mm)."
        action_ta = "இடி மின்னலின்போது திறந்தவெளி வயல் வேலைகளைத் தவிர்க்கவும். அறுவடை செய்த பயிர்களைப் பாதுகாப்பாக மூடி வைக்கவும்."
        action_en = "Avoid exposed outdoor fieldwork during lightning/thunderstorms. Protect harvested produce and clear drainage."
    elif tomorrow_rain_prob >= 60 or tomorrow_rain_mm >= 10:
        alert_level = "HIGH"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை மழை வாய்ப்பு {tomorrow_rain_prob}% ({tomorrow_rain_mm} மி.மீ)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. Tomorrow rain probability is {tomorrow_rain_prob}% ({tomorrow_rain_mm} mm)."
        action_ta = "பயிர் அறுவடைக்குத் தயாராக இருந்தால் இன்றே அறுவடை செய்து பாதுகாப்பாக மூடி வைக்கவும். நாளை மருந்து தெளிக்க வேண்டாம்."
        action_en = "If crop is ready, harvest today and cover produce. Delay spraying tomorrow and check field drainage."
    elif high_wind:
        alert_level = "MEDIUM"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}, பலத்த காற்று ({wind} கி.மீ/மணி)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. Strong winds expected."
        action_ta = "வாழை மற்றும் உயரப் பயிர்களுக்கு முட்டுக் கொடுக்கவும்; காற்றில் மருந்து தெளிப்பதைத் தவிர்க்கவும்."
        action_en = "Provide propping support for banana/tall crops and avoid foliar spraying in high winds."
    elif heat_stress:
        alert_level = "MEDIUM"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. அதிக வெப்பநிலை ({today_tmax}°C)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. High heat conditions."
        action_ta = "அதிக வெப்பத்திலிருந்து பயிரைக் காக்க காலை/மாலை வேளையில் சொட்டு நீர் பாசனம் மற்றும் மூடாக்கு (Mulching) செய்யவும்."
        action_en = "Irrigate early morning or evening and apply crop mulching to reduce heat and evaporation stress."
    elif tomorrow_rain_prob >= 30:
        alert_level = "MEDIUM"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை லேசான மழைக்கு வாய்ப்பு ({tomorrow_rain_prob}%)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. Light rain possible tomorrow ({tomorrow_rain_prob}%)."
        action_ta = "வயல் வடிகால் வசதியைச் சரிபார்க்கவும். மருந்து தெளிப்பைக் காலை வேளையில் செய்யவும்."
        action_en = "Check field drainage. Schedule spraying for early morning."
    else:
        alert_level = "NORMAL"
        today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை வறண்ட வானிலை (மழை வாய்ப்பு {tomorrow_rain_prob}%)."
        today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en}{obs_suffix}. Dry weather expected tomorrow ({tomorrow_rain_prob}% rain chance)."
        action_ta = "உரம் இடுதல், களை எடுத்தல் மற்றும் சொட்டு நீர் பாசனத்திற்கு ஏற்ற நாள்."
        action_en = "Good conditions for fertilizing, weeding, and scheduled irrigation."

    return {
        "found": resolved,
        "live": True,
        "district_ta": dist_ta,
        "district_en": dist_en,
        "today_ta": today_ta,
        "today_en": today_en,
        "action_ta": action_ta,
        "action_en": action_en,
        "alert_level": alert_level,
        "temp_c": curr_temp,
        "temp_min_c": today_tmin,
        "temp_max_c": today_tmax,
        "humidity": humidity,
        "wind_kmh": wind,
        "rain_prob": tomorrow_rain_prob,
        "rain_mm": tomorrow_rain_mm,
        "forecast_5day": five_day_summary,
        "observation_type": "Live Observation + Forecast",
        "obs_time": obs_time,
        "source": source,
    }


async def _fetch_open_meteo(lat: float, lon: float, resolved: bool, dist_ta: str, dist_en: str) -> dict[str, Any]:
    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code"
        "&timezone=Asia%2FKolkata&forecast_days=5"
    )
    client = get_http_client(timeout=10.0)
    resp = await client.get(url, timeout=8.0)
    resp.raise_for_status()
    data = resp.json()

    curr = data["current"]
    daily = data["daily"]
    curr_wcode = curr.get("weather_code", 0)
    daily_codes = daily.get("weather_code") or []
    five_day_summary = [
        f"{d_date}: {daily['temperature_2m_min'][idx]}–{daily['temperature_2m_max'][idx]}°C, "
        f"rain {daily['precipitation_probability_max'][idx]}% ({daily['precipitation_sum'][idx]} mm)"
        for idx, d_date in enumerate(daily.get("time", [])[:5])
    ]
    return _build_weather_result(
        resolved=resolved,
        dist_ta=dist_ta,
        dist_en=dist_en,
        curr_temp=curr["temperature_2m"],
        humidity=curr.get("relative_humidity_2m"),
        wind=curr.get("wind_speed_10m"),
        tomorrow_rain_prob=int(daily["precipitation_probability_max"][1] or 0),
        tomorrow_rain_mm=float(daily["precipitation_sum"][1] or 0.0),
        today_tmin=daily.get("temperature_2m_min", [None])[0],
        today_tmax=daily.get("temperature_2m_max", [None])[0],
        has_thunderstorm=curr_wcode in {95, 96, 99} or any(c in {95, 96, 99} for c in daily_codes[:2]),
        five_day_summary=five_day_summary,
        obs_time=curr.get("time", ""),
        source="Open-Meteo Live (All-India) | IMD Ref: mausam.imd.gov.in",
    )


async def _fetch_met_no(lat: float, lon: float, resolved: bool, dist_ta: str, dist_en: str) -> dict[str, Any]:
    url = f"https://api.met.no/weatherapi/locationforecast/2.0/compact?lat={lat:.4f}&lon={lon:.4f}"
    client = get_http_client(timeout=10.0)
    resp = await client.get(
        url,
        headers={"User-Agent": "FarmerHelpline/1.0 (github.com/Manoj-2007-03/FARMER_07)"},
        timeout=8.0,
    )
    resp.raise_for_status()
    series = resp.json()["properties"]["timeseries"]
    now_entry = series[0]
    details = now_entry["data"]["instant"]["details"]
    curr_temp = round(float(details["air_temperature"]), 1)
    humidity = round(float(details["relative_humidity"])) if details.get("relative_humidity") is not None else None
    wind = round(float(details["wind_speed"]) * 3.6, 1) if details.get("wind_speed") is not None else None

    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    today_str = now_ist.strftime("%Y-%m-%d")
    tmrw_str = (now_ist + timedelta(days=1)).strftime("%Y-%m-%d")

    day_temps: dict[str, list[float]] = {}
    day_rain: dict[str, float] = {}
    has_thunder = False
    for entry in series[:48]:
        dt_ist = datetime.fromisoformat(entry["time"].replace("Z", "+00:00")).astimezone(ist)
        d_key = dt_ist.strftime("%Y-%m-%d")
        t_val = entry["data"]["instant"]["details"].get("air_temperature")
        if t_val is not None:
            day_temps.setdefault(d_key, []).append(float(t_val))
        n1 = entry["data"].get("next_1_hours") or entry["data"].get("next_6_hours") or {}
        sym = ((n1.get("summary") or {}).get("symbol_code") or "").lower()
        if "thunder" in sym and d_key in {today_str, tmrw_str}:
            has_thunder = True
        p_amt = float((n1.get("details") or {}).get("precipitation_amount") or 0.0)
        day_rain[d_key] = round(day_rain.get(d_key, 0.0) + p_amt, 1)

    today_list = day_temps.get(today_str) or [curr_temp]
    tmrw_rain_mm = round(day_rain.get(tmrw_str, 0.0), 1)
    tmrw_rain_prob = 75 if tmrw_rain_mm >= 10 else (45 if tmrw_rain_mm >= 2 else (25 if tmrw_rain_mm > 0 else 10))
    five_day_summary = [
        f"{d_key}: {round(min(vals), 1)}–{round(max(vals), 1)}°C, rain {round(day_rain.get(d_key, 0.0), 1)} mm"
        for d_key, vals in list(day_temps.items())[:5]
    ]
    return _build_weather_result(
        resolved=resolved,
        dist_ta=dist_ta,
        dist_en=dist_en,
        curr_temp=curr_temp,
        humidity=humidity,
        wind=wind,
        tomorrow_rain_prob=tmrw_rain_prob,
        tomorrow_rain_mm=tmrw_rain_mm,
        today_tmin=round(min(today_list), 1),
        today_tmax=round(max(today_list), 1),
        has_thunderstorm=has_thunder,
        five_day_summary=five_day_summary,
        obs_time=now_ist.strftime("%Y-%m-%d %H:%M"),
        source="MET Norway Live (All-India) | IMD Ref: mausam.imd.gov.in",
    )


async def _fetch_wttr_in(lat: float, lon: float, resolved: bool, dist_ta: str, dist_en: str) -> dict[str, Any]:
    url = f"https://wttr.in/{lat:.4f},{lon:.4f}?format=j1"
    client = get_http_client(timeout=10.0)
    resp = await client.get(url, headers={"User-Agent": "FarmerHelpline/1.0"}, timeout=8.0)
    resp.raise_for_status()
    data = resp.json()
    cc = data["current_condition"][0]
    days = data.get("weather") or []
    today_d = days[0] if days else {}
    tmrw_d = days[1] if len(days) > 1 else today_d
    hourly = tmrw_d.get("hourly") or []
    tmrw_prob = max((int(h.get("chanceofrain") or 0) for h in hourly), default=0)
    tmrw_mm = round(sum(float(h.get("precipMM") or 0.0) for h in hourly), 1)
    desc = " ".join((w.get("value") or "") for w in (cc.get("weatherDesc") or [])).lower()
    five_day_summary = [
        f"{d.get('date')}: {d.get('mintempC')}–{d.get('maxtempC')}°C"
        for d in days[:5]
    ]
    return _build_weather_result(
        resolved=resolved,
        dist_ta=dist_ta,
        dist_en=dist_en,
        curr_temp=float(cc["temp_C"]),
        humidity=int(cc["humidity"]) if cc.get("humidity") is not None else None,
        wind=float(cc["windspeedKmph"]) if cc.get("windspeedKmph") is not None else None,
        tomorrow_rain_prob=tmrw_prob,
        tomorrow_rain_mm=tmrw_mm,
        today_tmin=float(today_d["mintempC"]) if today_d.get("mintempC") is not None else None,
        today_tmax=float(today_d["maxtempC"]) if today_d.get("maxtempC") is not None else None,
        has_thunderstorm="thunder" in desc,
        five_day_summary=five_day_summary,
        obs_time=cc.get("localObsDateTime", ""),
        source="wttr.in Live (All-India) | IMD Ref: mausam.imd.gov.in",
    )


async def fetch_live_weather(location_query: str) -> dict[str, Any]:
    """Fetch verified real-time weather for the exact requested district/town."""
    cleaned = location_query.strip().lower()
    if cleaned in DISTRICT_COORDS:
        lat, lon, dist_en, dist_ta = DISTRICT_COORDS[cleaned]
        resolved = True
    else:
        geo = await _geocode_place(location_query)
        if not geo:
            label = location_query.strip().title() or "Requested Location"
            return {
                "found": False,
                "live": False,
                "district_en": label,
                "district_ta": label,
                "alert_level": "UNKNOWN",
                "today_ta": f"'{label}' இடத்திற்கான நேரடி வானிலை தகவலைக் கண்டறிய முடியவில்லை.",
                "today_en": f"Could not find live weather data for '{label}'.",
                "action_ta": "சரியான நகரம் அல்லது மாவட்டப் பெயரைத் தெளிவாகக் குறிப்பிடவும் (எ.கா: Tenkasi, Madurai, Erode).",
                "action_en": "Please verify the town or district name (e.g., Tenkasi, Madurai, Erode).",
                "source": "Location Not Resolved",
            }
        lat, lon, dist_en, dist_ta = geo
        resolved = True

    weather_key = f"{lat:.4f},{lon:.4f}"
    cached = _WEATHER_CACHE.get(weather_key)
    if cached and (time.monotonic() - cached[0]) < _WEATHER_TTL_SECONDS:
        return cached[1].copy()

    errors: list[str] = []
    for provider_name, fetcher in (
        ("open-meteo", _fetch_open_meteo),
        ("met-no", _fetch_met_no),
        ("wttr-in", _fetch_wttr_in),
    ):
        try:
            result = await fetcher(lat, lon, resolved, dist_ta, dist_en)
            _WEATHER_CACHE[weather_key] = (time.monotonic(), result)
            return result.copy()
        except Exception as exc:
            errors.append(f"{provider_name}={exc!r}")

    print(f"[weather-live] ALL PROVIDERS FAILED {location_query}: {'; '.join(errors)}", flush=True)
    return {
        "found": resolved,
        "live": False,
        "district_ta": dist_ta,
        "district_en": dist_en,
        "today_ta": f"{dist_ta} பகுதிக்கான நேரடி வானிலை சேவை தற்போது கிடைக்கவில்லை. தவறான தகவலைத் தவிர்க்க பழைய கணிப்பு காட்டப்படவில்லை.",
        "today_en": f"Live weather service for {dist_en} is temporarily unavailable. To avoid wrong information, no estimated forecast is shown.",
        "action_ta": "சிறிது நேரம் கழித்து மீண்டும் முயற்சிக்கவும் அல்லது IMD (mausam.imd.gov.in) பார்க்கவும்.",
        "action_en": "Please try again shortly or check IMD (mausam.imd.gov.in).",
        "alert_level": "UNAVAILABLE",
        "source": "Live Weather Unavailable",
    }
