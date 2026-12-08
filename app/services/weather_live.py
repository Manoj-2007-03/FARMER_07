"""Live Tamil Nadu & India weather via Open-Meteo Forecast + Geocoding (free, no API key required).

Never fabricates forecasts or substitutes a wrong district when a location is unknown or unreachable.
"""

import asyncio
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
    except Exception:
        return None

    if not results:
        return None

    # Prefer Tamil Nadu, India -> India -> top result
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

    url = (
        f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code"
        "&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code"
        "&timezone=Asia%2FKolkata&forecast_days=5"
    )
    try:
        client = get_http_client(timeout=10.0)
        data = None
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                resp = await client.get(url, timeout=10.0)
                resp.raise_for_status()
                data = resp.json()
                break
            except Exception as exc:
                last_exc = exc
                if attempt == 0:
                    await asyncio.sleep(0.4)
        if data is None:
            raise last_exc or RuntimeError("Weather request failed")

        curr = data["current"]
        daily = data["daily"]
        curr_temp = curr["temperature_2m"]
        humidity = curr.get("relative_humidity_2m")
        wind = curr.get("wind_speed_10m")
        curr_wcode = curr.get("weather_code", 0)
        tomorrow_rain_prob = daily["precipitation_probability_max"][1]
        tomorrow_rain_mm = daily["precipitation_sum"][1]
        today_tmax = daily.get("temperature_2m_max", [None])[0]
        today_tmin = daily.get("temperature_2m_min", [None])[0]
        daily_codes = daily.get("weather_code") or []
        obs_time = curr.get("time", "")

        has_thunderstorm = curr_wcode in {95, 96, 99} or any(c in {95, 96, 99} for c in daily_codes[:2])
        high_wind = wind is not None and wind >= 30
        heat_stress = today_tmax is not None and today_tmax >= 38

        humidity_ta = f", ஈரப்பதம் {humidity}%" if humidity is not None else ""
        humidity_en = f", humidity {humidity}%" if humidity is not None else ""
        wind_en = f", wind {wind} km/h" if wind is not None else ""
        minmax_en = f" (Min {today_tmin}°C / Max {today_tmax}°C)" if today_tmin is not None and today_tmax is not None else ""

        five_day_summary = []
        for idx, d_date in enumerate(daily.get("time", [])[:5]):
            five_day_summary.append(
                f"{d_date}: {daily['temperature_2m_min'][idx]}–{daily['temperature_2m_max'][idx]}°C, "
                f"rain {daily['precipitation_probability_max'][idx]}% ({daily['precipitation_sum'][idx]} mm)"
            )

        if has_thunderstorm:
            alert_level = "HIGH"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. இடி, மின்னல் மற்றும் மழை எச்சரிக்கை ({tomorrow_rain_prob}%)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). Thunderstorm/lightning risk; tomorrow rain {tomorrow_rain_prob}% ({tomorrow_rain_mm} mm)."
            action_ta = "இடி மின்னலின்போது திறந்தவெளி வயல் வேலைகளைத் தவிர்க்கவும். அறுவடை செய்த பயிர்களைப் பாதுகாப்பாக மூடி வைக்கவும்."
            action_en = "Avoid exposed outdoor fieldwork during lightning/thunderstorms. Protect harvested produce and clear drainage."
        elif tomorrow_rain_prob >= 60 or tomorrow_rain_mm >= 10:
            alert_level = "HIGH"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை மழை வாய்ப்பு {tomorrow_rain_prob}% ({tomorrow_rain_mm} மி.மீ)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). Tomorrow rain probability is {tomorrow_rain_prob}% ({tomorrow_rain_mm} mm)."
            action_ta = "பயிர் அறுவடைக்குத் தயாராக இருந்தால் இன்றே அறுவடை செய்து பாதுகாப்பாக மூடி வைக்கவும். நாளை மருந்து தெளிக்க வேண்டாம்."
            action_en = "If crop is ready, harvest today and cover produce. Delay spraying tomorrow and check field drainage."
        elif high_wind:
            alert_level = "MEDIUM"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}, பலத்த காற்று ({wind} கி.மீ/மணி)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). Strong winds expected."
            action_ta = "வாழை மற்றும் உயரப் பயிர்களுக்கு முட்டுக் கொடுக்கவும்; காற்றில் மருந்து தெளிப்பதைத் தவிர்க்கவும்."
            action_en = "Provide propping support for banana/tall crops and avoid foliar spraying in high winds."
        elif heat_stress:
            alert_level = "MEDIUM"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. அதிக வெப்பநிலை ({today_tmax}°C)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). High heat conditions."
            action_ta = "அதிக வெப்பத்திலிருந்து பயிரைக் காக்க காலை/மாலை வேளையில் சொட்டு நீர் பாசனம் மற்றும் மூடாக்கு (Mulching) செய்யவும்."
            action_en = "Irrigate early morning or evening and apply crop mulching to reduce heat and evaporation stress."
        elif tomorrow_rain_prob >= 30:
            alert_level = "MEDIUM"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை லேசான மழைக்கு வாய்ப்பு ({tomorrow_rain_prob}%)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). Light rain possible tomorrow ({tomorrow_rain_prob}%)."
            action_ta = "வயல் வடிகால் வசதியைச் சரிபார்க்கவும். மருந்து தெளிப்பைக் காலை வேளையில் செய்யவும்."
            action_en = "Check field drainage. Schedule spraying for early morning."
        else:
            alert_level = "NORMAL"
            today_ta = f"தற்போது {curr_temp}°C{humidity_ta}. நாளை வறண்ட வானிலை (மழை வாய்ப்பு {tomorrow_rain_prob}%)."
            today_en = f"Currently {curr_temp}°C{minmax_en}{humidity_en}{wind_en} (at {obs_time} IST). Dry weather expected tomorrow ({tomorrow_rain_prob}% rain chance)."
            action_ta = "உரம் இடுதல், களை எடுத்தல் மற்றும் சொட்டு நீர் பாசனத்திற்கு ஏற்ற நாள்."
            action_en = "Good conditions for fertilizing, weeding, and scheduled irrigation."

        result = {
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
            "observation_type": "Live Observation + 5-Day Forecast",
            "obs_time": obs_time,
            "source": "Open-Meteo Live (All-India) | IMD Ref: mausam.imd.gov.in",
        }
        _WEATHER_CACHE[weather_key] = (time.monotonic(), result)
        return result.copy()
    except Exception as exc:
        print(f"[weather-live] FAILED {location_query}: {exc!r}", flush=True)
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
