"""Advanced Farmer-Friendly Visual Bilingual (EN & TA) PDF Generator for SCCGS.

Features:
- Embedded real CC/public-domain crop photographs (with attribution; educational vector fallback)
- Step-by-step colorful Crop Cultivation Flowchart
- Intelligent Disease Identification Decision Flowchart
- Healthy vs Warning vs Serious Unhealthy Comparison Cards
- Visual Growth Stage Timeline
- Color-coded Agricultural Safety Cards
- Clickable TOC, internal links, official reference links, and embedded QR Code
- Proper Tamil Unicode rendering via Headless Chrome + Nirmala UI / Noto Sans Tamil / Latha
"""

from __future__ import annotations

import base64
import html
import io
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Literal

from app.services.crop_guide_schema import BilingualText, CropGuideData

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _find_browser() -> str:
    for path in CHROME_CANDIDATES:
        if os.path.exists(path):
            return path
    raise RuntimeError("No Chromium/Edge browser found for headless PDF rendering.")


def _t(val: BilingualText, lang: Literal["en", "ta"]) -> str:
    return html.escape(val.ta if lang == "ta" else val.en)


def _nl2br(text: str) -> str:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    out: list[str] = []
    in_list = False
    for ln in lines:
        if ln.startswith("- ") or ln.startswith("• "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{ln[2:].strip()}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{ln}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def _img_to_data_uri(img_path: Path) -> str | None:
    if not img_path.exists():
        return None
    mime = "image/jpeg" if img_path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _make_qr_data_uri(url: str) -> str | None:
    try:
        import qrcode
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=4, border=2)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#1B4332", back_color="#FFFFFF")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        return None


def _load_crop_images(crop_id: str, storage_root: Path = Path("storage/crop_guides")) -> dict[str, Any]:
    crop_dir = storage_root / crop_id
    sources_path = crop_dir / "sources.json"
    out: dict[str, Any] = {"cover_uri": None, "detail_uri": None, "credits": []}
    if not sources_path.exists():
        return out
    try:
        meta = json.loads(sources_path.read_text(encoding="utf-8"))
        for slot, info in (meta.get("images") or {}).items():
            p = crop_dir / info.get("local_path", "")
            uri = _img_to_data_uri(p)
            if uri:
                if slot == "cover":
                    out["cover_uri"] = uri
                elif slot == "detail":
                    out["detail_uri"] = uri
                out["credits"].append(info)
    except Exception:
        pass
    return out


def _crop_cover_svg(crop_id: str, category_en: str) -> str:
    """Clearly labeled educational botanical illustration fallback."""
    cat = category_en.lower()
    if "vegetable" in cat or crop_id in {"tomato", "brinjal", "chilli", "okra", "onion", "potato"}:
        accent = "#D9480F" if crop_id in {"tomato", "chilli"} else "#2F9E44"
        fruit = (
            f'<circle cx="110" cy="108" r="24" fill="{accent}" />'
            f'<circle cx="102" cy="100" r="6" fill="#FFA8A8" opacity="0.55"/>'
            f'<path d="M110 82 L104 75 M110 82 L117 75 M110 82 L110 72" stroke="#2B8A3E" stroke-width="3" stroke-linecap="round"/>'
        )
    elif "fruit" in cat or crop_id in {"banana", "mango", "coconut", "grapes", "papaya"}:
        fruit = (
            '<ellipse cx="110" cy="108" rx="22" ry="28" fill="#F08C00" />'
            '<path d="M110 78 Q122 65 132 72 Q120 85 110 80Z" fill="#2B8A3E"/>'
        )
    elif "cereal" in cat or "millet" in cat:
        fruit = (
            '<path d="M110 142 L110 66" stroke="#D9A026" stroke-width="4" stroke-linecap="round"/>'
            '<ellipse cx="102" cy="76" rx="7" ry="11" transform="rotate(-25 102 76)" fill="#E9B949"/>'
            '<ellipse cx="118" cy="82" rx="7" ry="11" transform="rotate(25 118 82)" fill="#E9B949"/>'
            '<ellipse cx="102" cy="94" rx="7" ry="11" transform="rotate(-25 102 94)" fill="#E9B949"/>'
            '<ellipse cx="118" cy="100" rx="7" ry="11" transform="rotate(25 118 100)" fill="#E9B949"/>'
        )
    else:
        fruit = (
            '<path d="M110 142 Q110 98 110 72" stroke="#2B8A3E" stroke-width="4" stroke-linecap="round"/>'
            '<path d="M110 112 Q84 96 80 76 Q104 80 110 105Z" fill="#40C057"/>'
            '<path d="M110 104 Q136 88 140 68 Q116 72 110 97Z" fill="#2F9E44"/>'
        )
    return f"""
    <svg viewBox="0 0 220 180" width="210" height="170" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Educational crop illustration">
      <defs>
        <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#E6F4EA"/>
          <stop offset="100%" stop-color="#D8F3DC"/>
        </linearGradient>
      </defs>
      <circle cx="110" cy="90" r="78" fill="url(#bgGrad)" stroke="#74C69D" stroke-width="2.5"/>
      <path d="M45 142 Q110 130 175 142" stroke="#5C4033" stroke-width="5" fill="none" stroke-linecap="round"/>
      <path d="M110 138 Q90 118 75 124 Q88 138 110 138Z" fill="#52B788"/>
      <path d="M110 138 Q130 118 145 124 Q132 138 110 138Z" fill="#40916C"/>
      {fruit}
    </svg>"""


def _cultivation_flowchart_html(lang: Literal["en", "ta"], cover_uri: str | None, detail_uri: str | None) -> str:
    if lang == "ta":
        steps = [
            ("1", "நிலம் தேர்வு", "நல்ல வடிகால் & சூரிய ஒளி", "#1B4332", "🗺️"),
            ("2", "மண் & நிலம் தயாரிப்பு", "உழவு, தொழுஉரம் & மண் பரிசோதனை", "#2D6A4F", "🚜"),
            ("3", "நல்ல விதைத் தேர்வு", "சான்று விதை & விதை நேர்த்தி", "#40916C", "🌱"),
            ("4", "விதைப்பு / நடவு", "சரியான இடைவெளி & ஆழம்", "#52B788", "🌾"),
            ("5", "நீர் பாய்ச்சுதல்", "முக்கிய நிலைகளில் சீரான பாசனம்", "#0B7285", "💧"),
            ("6", "உரம் இடுதல்", "மண் வள அட்டைப்படி பிரித்து இடவும்", "#8C5E1A", "🧪"),
            ("7", "பூச்சி & நோய் கண்காணிப்பு", "பொறிகள் & IPM வழிமுறைகள்", "#D9480F", "🔍"),
            ("8", "பயிர் வளர்ச்சிப் பராமரிப்பு", "களை எடுத்தல் & மண் அணைத்தல்", "#2B8A3E", "🌿"),
            ("9", "அறுவடை செய்தல்", "சரியான முதிர்ச்சியில் அறுவடை", "#E67700", "🧺"),
            ("10", "சேமிப்பு & விற்பனை", "உலர்த்தல், தரம் பிரிப்பு & சந்தை", "#5C4033", "🏪"),
        ]
        head = "படம் வழி எளிய சாகுபடி செயல்முறை (Step-by-Step Visual Flowchart)"
        sub = "முதல் நிலை முதல் அறுவடை வரை எளிமையாகப் பின்பற்ற வேண்டிய 10 படிகள்:"
    else:
        steps = [
            ("1", "Land Selection", "Good drainage & full sunlight", "#1B4332", "🗺️"),
            ("2", "Soil Preparation", "Soil test, plough & FYM", "#2D6A4F", "🚜"),
            ("3", "Seed Selection", "Certified seed & bio-treatment", "#40916C", "🌱"),
            ("4", "Sowing / Planting", "Correct spacing & depth", "#52B788", "🌾"),
            ("5", "Irrigation", "Uniform water at critical stages", "#0B7285", "💧"),
            ("6", "Fertilizer Mgmt", "Split NPK per Soil Health Card", "#8C5E1A", "🧪"),
            ("7", "Pest & Disease Watch", "Weekly scouting & IPM traps", "#D9480F", "🔍"),
            ("8", "Crop Care & Weeding", "Weed-free first 40 days", "#2B8A3E", "🌿"),
            ("9", "Harvesting", "Pick at right maturity & PHI", "#E67700", "🧺"),
            ("10", "Storage & Marketing", "Clean, dry, grade & sell", "#5C4033", "🏪"),
        ]
        head = "Step-by-Step Crop Cultivation Flowchart"
        sub = "Follow these 10 simple colour-coded steps from land preparation to market:"

    cards = []
    for idx, (num, title, desc, color, icon) in enumerate(steps):
        arrow = '<div class="fc-arrow">➜</div>' if idx % 2 == 0 and idx < len(steps) - 1 else ""
        cards.append(
            f'<div class="fc-card" style="border-top: 4px solid {color};">'
            f'  <div class="fc-num" style="background:{color};">{num}</div>'
            f'  <div class="fc-icon">{icon}</div>'
            f'  <div class="fc-body">'
            f'    <div class="fc-title">{html.escape(title)}</div>'
            f'    <div class="fc-desc">{html.escape(desc)}</div>'
            f'  </div>'
            f'</div>{arrow}'
        )

    photo_strip = ""
    if cover_uri or detail_uri:
        imgs = []
        if cover_uri:
            imgs.append(f'<div class="fc-photo"><img src="{cover_uri}" alt="Crop Field"/><div class="cap">{"வயலில் பயிர் வளர்ச்சி" if lang=="ta" else "Crop in Field"}</div></div>')
        if detail_uri:
            imgs.append(f'<div class="fc-photo"><img src="{detail_uri}" alt="Crop Harvest Detail"/><div class="cap">{"பயிர் / விளைச்சல் விவரம்" if lang=="ta" else "Crop / Harvest Detail"}</div></div>')
        photo_strip = f'<div class="fc-photo-row">{"".join(imgs)}</div>'

    return f"""
    <div class="visual-box">
      <div class="visual-head">{html.escape(head)}</div>
      <div class="visual-sub">{html.escape(sub)}</div>
      <div class="fc-grid">{"".join(cards)}</div>
      {photo_strip}
    </div>"""


def _disease_decision_flowchart_html(guide: CropGuideData, lang: Literal["en", "ta"]) -> str:
    if lang == "ta":
        title = "நோய் & பிரச்சினை கண்டறியும் வழிகாட்டிப் படம் (Disease Decision Flowchart)"
        q1 = "பயிர் சோர்வாக அல்லது மாறுபட்ட நிறத்தில் தெரிகிறதா?"
        q2 = "இலைகள், தண்டு, காய் மற்றும் வேர்களைக் கவனமாகப் பார்க்கவும்!"
        symptoms = [
            ("🟡 மஞ்சள் இலைகள்", "தழைச்சத்து/துத்தநாகக் குறைபாடு, நீர் தேக்கம் அல்லது வைரஸ்"),
            ("🟤 பழுப்புப் புள்ளிகள்", "இலைப்புள்ளி / கருகல் பூஞ்சாண நோய்"),
            ("🕳️ இலை/காய் துளை", "காய்ப்புழு, தண்டு துளைப்பான் அல்லது இலை உண்ணும் புழு"),
            ("🥀 திடீர் வாடல்", "வாடல் நோய் (Wilt), வேர் அழுகல் அல்லது வறட்சி"),
            ("⚪ வெள்ளைப் பொடி", "சாம்பல் நோய் அல்லது மாவுப்பூச்சி / வெள்ளை ஈ"),
            ("📉 குட்டை வளர்ச்சி", "வைரஸ் நோய், நூற்புழு அல்லது சத்து குறைபாடு"),
        ]
        note = "⚠️ முக்கிய குறிப்பு: ஒரே மாதிரியான அறிகுறிகள் பல நோய்கள் அல்லது சத்து குறைபாடுகளால் தோன்றலாம். உறுதியான ஆலோசனைக்கு அருகிலுள்ள வேளாண்மை அலுவலர் (AO) அல்லது KVK நிபுணரை அணுகவும்."
        health_h = "ஆரோக்கியப் பயிர் vs எச்சரிக்கை vs தீவிர பாதிப்பு"
        c_green = ("🟢 ஆரோக்கியமான பயிர்", "அடர் பச்சை இலைகள், சீரான வளர்ச்சி, பூச்சி-புள்ளி இன்றி திடமான வேர்கள்.")
        c_orange = ("🟠 எச்சரிக்கை அறிகுறி", "சிறு மஞ்சளாதல், ஓரங்களில் கருகல், சில பூச்சிகள் — உடனே IPM & சத்துச் சரிபார்ப்பு.")
        c_red = ("🔴 தீவிர பாதிப்பு", "திடீர் வாடல், அதிகக் கருகல், வைரஸ் சுருட்டு — உடனே பாதிக்கப்பட்ட செடியை அகற்றி AO-வை அணுகவும்.")
    else:
        title = "Intelligent Disease Identification Flowchart"
        q1 = "Does the plant look unhealthy or discoloured?"
        q2 = "Inspect leaves (top & bottom), stems, fruits/grains, and roots!"
        symptoms = [
            ("🟡 Yellow Leaves", "N / Zn / Fe deficiency, waterlogging, or viral infection"),
            ("🟤 Brown Spots", "Fungal leaf spot or Early/Late Blight"),
            ("🕳️ Holes in Leaves/Fruit", "Borers, caterpillars, beetles, or leaf miners"),
            ("🥀 Sudden Wilting", "Bacterial/Fusarium Wilt, root rot, or drought"),
            ("⚪ White Powder", "Powdery mildew, whitefly, or mealybug colonies"),
            ("📉 Stunted Growth", "Virus (curl/mosaic), nematodes, or severe deficiency"),
        ]
        note = "⚠️ Important: Visual symptoms alone are not a confirmed diagnosis — similar symptoms can have different causes. Consult your local Agricultural Officer (AO) or KVK laboratory before applying chemicals."
        health_h = "Healthy vs Warning vs Serious Crop Condition"
        c_green = ("🟢 Healthy Crop", "Deep green leaves, vigorous upright growth, spotless fruits/grains, clean white roots.")
        c_orange = ("🟠 Warning Symptom", "Mild yellowing, edge scorching, scattered spots — inspect soil moisture & apply IPM.")
        c_red = ("🔴 Serious Concern", "Sudden wilting, heavy blight, virus curling — isolate/rogue affected plants & contact AO.")

    sym_cards = "".join(
        f'<div class="sym-card"><strong>{html.escape(s)}</strong><br><small>{html.escape(d)}</small></div>'
        for s, d in symptoms
    )

    return f"""
    <div class="visual-box">
      <div class="visual-head" style="background:#7C2D12;">{html.escape(title)}</div>
      <div class="df-step">{html.escape(q1)}</div>
      <div class="df-arrow">⬇</div>
      <div class="df-step" style="background:#E0F2FE; border-color:#0284C7; color:#0C4A6E;">{html.escape(q2)}</div>
      <div class="df-arrow">⬇</div>
      <div class="sym-grid">{sym_cards}</div>
      <div class="df-arrow">⬇</div>
      <div class="safety-warn">{html.escape(note)}</div>
      <h3 style="margin:12px 0 6px 0; color:#1B4332; font-size:10.5pt;">{html.escape(health_h)}</h3>
      <div class="cmp-grid">
        <div class="cmp-card cmp-green"><strong>{html.escape(c_green[0])}</strong><p>{html.escape(c_green[1])}</p></div>
        <div class="cmp-card cmp-orange"><strong>{html.escape(c_orange[0])}</strong><p>{html.escape(c_orange[1])}</p></div>
        <div class="cmp-card cmp-red"><strong>{html.escape(c_red[0])}</strong><p>{html.escape(c_red[1])}</p></div>
      </div>
    </div>"""


def _safety_cards_html(lang: Literal["en", "ta"]) -> str:
    if lang == "ta":
        cards = [
            ("🟢 பரிந்துரை முறை", "மண் பரிசோதனை (Soil Health Card) செய்து பயிருக்கு ஏற்ப உரங்களைப் பிரித்து இடவும்.", "sc-green"),
            ("🟡 முக்கியக் கவனிப்பு", "இலைகளின் அடிப்பகுதியை வாரம் ஒருமுறை பார்த்துப் பூச்சி முட்டைகளை ஆரம்பத்திலேயே கண்டறியவும்.", "sc-yellow"),
            ("🟠 முன்னெச்சரிக்கை", "பூச்சிக்கொல்லி தெளிக்கும்போது முகக்கவசம், கையுறை அணிந்து அறுவடை காத்திருப்பு காலத்தைப் (PHI) பின்பற்றவும்.", "sc-orange"),
            ("🔴 தவிர்க்க வேண்டியது", "வயலில் நீர் தேங்க விடுவது, அதிக யூரியா போடுவது மற்றும் கார்பைடு கல் பயன்படுத்துவது.", "sc-red"),
            ("🔵 விவசாயி குறிப்பு", "சொட்டுநீர் பாசனம் & மூடாக்கு 40–50% நீரைச் சேமித்து களைகளைக் குறைக்கும்.", "sc-blue"),
        ]
        head = "விவசாயப் பாதுகாப்பு & முக்கியக் குறிப்பு அட்டைகள்"
    else:
        cards = [
            ("🟢 Recommended Practice", "Always base fertilizer doses on Soil Health Card testing and split applications.", "sc-green"),
            ("🟡 Important Observation", "Scout the underside of leaves weekly to catch eggs, mites, and whiteflies early.", "sc-yellow"),
            ("🟠 Precaution Required", "Wear protective gear when spraying and strictly follow label Pre-Harvest Intervals (PHI).", "sc-orange"),
            ("🔴 Avoid This Mistake", "Do not flood-irrigate excessively, over-apply urea, or spray chemicals during peak bee bloom.", "sc-red"),
            ("🔵 Farmer Tip", "Drip irrigation combined with mulching saves 40–50% water and suppresses most weeds.", "sc-blue"),
        ]
        head = "Agricultural Safety & Smart Farmer Cards"

    items = "".join(f'<div class="safety-card {cls}"><strong>{html.escape(t)}</strong><br>{html.escape(b)}</div>' for t, b, cls in cards)
    return f'<div class="safety-grid-wrap"><h3 style="margin:6px 0; color:#1B4332; font-size:10.5pt;">{html.escape(head)}</h3><div class="safety-grid">{items}</div></div>'


def _timeline_html(guide: CropGuideData, lang: Literal["en", "ta"]) -> str:
    colors = ["#2D6A4F", "#40916C", "#52B788", "#0B7285", "#D97706", "#B45309", "#7C2D12"]
    nodes = []
    for idx, c in enumerate(guide.calendar):
        col = colors[idx % len(colors)]
        nodes.append(
            f'<div class="tl-item">'
            f'  <div class="tl-dot" style="background:{col};">{idx + 1}</div>'
            f'  <div class="tl-content">'
            f'    <div class="tl-day" style="color:{col};">{html.escape(c.day_range)}</div>'
            f'    <div class="tl-stage">{_t(c.stage, lang)}</div>'
            f'  </div>'
            f'</div>'
        )
    return f'<div class="tl-bar">{"".join(nodes)}</div>'


def _labels(lang: Literal["en", "ta"]) -> dict[str, str]:
    if lang == "ta":
        return {
            "portal": "ஸ்மார்ட் பயிர் சாகுபடி வழிகாட்டி கையேடு (SCCGS)",
            "subtitle": "படங்கள் மற்றும் எளிய செயல்முறைகளுடன் கூடிய முழுமையான விவசாயிகள் கையேடு",
            "sci": "அறிவியல் பெயர்",
            "family": "தாவரக் குடும்பம்",
            "version": "பதிப்பு",
            "reviewed": "மதிப்பாய்வு தேதி",
            "reg_names": "பகுதிப் பெயர்கள்",
            "photo_cap": "அதிகாரப்பூர்வப் பயிர் புகைப்படம்",
            "illus_cap": "கல்வி வரைபடம் (Educational Illustration)",
            "toc": "பொருளடக்கம் (கிளிக் செய்து செல்லலாம்)",
            "s1": "1. பயிர் அறிமுகம்",
            "s2": "2. தட்பவெப்ப நிலை தேவைகள்",
            "s3": "3. மண் மற்றும் pH தேவைகள்",
            "s4": "4. பரிந்துரைக்கப்பட்ட ரகங்கள்",
            "s5": "5. சிறந்த சாகுபடி பருவம்",
            "s6": "6. நிலம் தேர்வு மற்றும் தயாரிப்பு",
            "s7": "7. விதை மற்றும் நடவுப் பொருள் தேர்வு",
            "s8": "8. நாற்றங்கால் மேலாண்மை",
            "s9": "9. விதைப்பு மற்றும் நாற்று நடவு",
            "s10": "10. முழுமையான சாகுபடி அட்டவணை & காலவரிசை",
            "s11": "11. நீர்ப்பாசன மேலாண்மை",
            "s12": "12. உர மற்றும் ஊட்டச்சத்து மேலாண்மை",
            "s13": "13. களை மேலாண்மை",
            "s14": "14. பூச்சி மேலாண்மை (IPM)",
            "s15": "15. நோய் மேலாண்மை & கண்டறியும் படம்",
            "s16": "16. ஊட்டச்சத்துக் குறைபாடு கண்டறிதல்",
            "s17": "17. வானிலை சார்ந்த பயிர் பாதுகாப்பு",
            "s18": "18. இயற்கை வேளாண்மை முறைகள்",
            "s19": "19. இடைக்கால சாகுபடிப் பணிகள்",
            "s20": "20. அறுவடை மற்றும் சேமிப்பு",
            "s21": "21. மகசூல் மற்றும் பொருளாதாரம்",
            "s22": "22. பொதுவான சாகுபடி தவறுகள் (10+)",
            "s23": "23. அடிக்கடி கேட்கப்படும் கேள்விகள் (15+)",
            "s24": "24. விரைவுப் பார்வை அட்டை (Quick Reference)",
            "s25": "25. விவசாயி சரிபார்ப்புப் பட்டியல்",
            "s26": "26. அதிகாரப்பூர்வ ஆதாரங்கள் & படக் குறிப்புகள்",
            "qr_label": "அதிகாரப்பூர்வ வழிகாட்டியைப் பார்க்க ஸ்கேன் செய்க",
            "disclaimer_title": "வேளாண்மை எச்சரிக்கை & பொறுப்புத் துறப்பு",
            "disclaimer_body": (
                "இந்த வழிகாட்டி ICAR, TNAU, KVK மற்றும் இந்திய வேளாண் அமைச்சகத்தின் அதிகாரப்பூர்வ வெளியீடுகளின் அடிப்படையில் உருவாக்கப்பட்டது. "
                "மண் பரிசோதனை (Soil Health Card), உள்ளூர் வானிலை மற்றும் பயிர் ரகத்தைப் பொறுத்து உர, பாசன அளவுகள் மாறுபடலாம். "
                "ரசாயனப் பூச்சிக்கொல்லிகளைப் பயன்படுத்துவதற்கு முன் அருகிலுள்ள வேளாண்மை அலுவலர் (AO) அல்லது KVK நிபுணரை அணுகவும்."
            ),
            "day_note": "குறிப்பு: நாள்/ஆண்டு வரம்புகள் தோராயமானவை; பயிர் ரகம், மண், தட்பவெப்பம் மற்றும் நடவு முறையைப் பொறுத்து மாறுபடும்.",
            "th_variety": "ரகம் / ஒட்டு", "th_type": "வகை", "th_duration": "கால அளவு", "th_region": "பகுதிகள்",
            "th_season": "பருவம்", "th_yield": "மகசூல்", "th_features": "சிறப்பம்சம்",
            "th_day": "நாள் / நிலை", "th_stage": "வளர்ச்சி நிலை", "th_act": "செயல்பாடு", "th_irr": "நீர்ப்பாசனம்",
            "th_nut": "ஊட்டச்சத்து", "th_pest_mon": "பூச்சி/நோய்", "th_prec": "முன்னெச்சரிக்கை",
            "th_fert_stage": "நிலை", "th_fert_nut": "ஊட்டச்சத்து", "th_fert_qty": "அளவு", "th_fert_meth": "இடும் முறை", "th_fert_src": "ஆதாரம்",
            "th_pest": "பூச்சி", "th_sym": "அறிகுறி", "th_prev": "தடுப்பு", "th_mgmt": "மேலாண்மை (IPM)",
            "th_dis": "நோய்", "th_cause": "காரணி", "th_def_nut": "சத்து", "th_def_causes": "காரணம்",
            "th_def_ver": "சரிபார்ப்பு", "th_def_corr": "நிவர்த்தி", "th_mistake": "தவறு", "th_why": "காரணம்",
            "th_impact": "பாதிப்பு", "th_correct": "சரியான முறை",
        }
    return {
        "portal": "Smart Crop Cultivation Guide Handbook (SCCGS)",
        "subtitle": "Visual, Photo-Rich, Farmer-Friendly Agricultural Cultivation Handbook",
        "sci": "Scientific Name", "family": "Botanical Family", "version": "Version",
        "reviewed": "Last Reviewed", "reg_names": "Regional Names",
        "photo_cap": "Verified Crop Photograph",
        "illus_cap": "Educational Botanical Illustration",
        "toc": "Clickable Table of Contents",
        "s1": "1. Crop Introduction", "s2": "2. Climate Requirements", "s3": "3. Soil Requirements & Testing",
        "s4": "4. Suitable Crop Varieties", "s5": "5. Best Cultivation Season", "s6": "6. Land Selection and Preparation",
        "s7": "7. Seed and Planting Material Selection", "s8": "8. Nursery Management", "s9": "9. Sowing and Transplantation",
        "s10": "10. Cultivation Calendar & Visual Timeline", "s11": "11. Irrigation Management",
        "s12": "12. Fertilizer and Nutrient Management", "s13": "13. Weed Management",
        "s14": "14. Pest Management (IPM)", "s15": "15. Disease Management & Decision Flowchart",
        "s16": "16. Nutrient Deficiency Identification", "s17": "17. Weather-Based Crop Management",
        "s18": "18. Organic Cultivation Methods", "s19": "19. Intercultural Operations",
        "s20": "20. Harvesting & Post-Harvest Management", "s21": "21. Yield and Economics",
        "s22": "22. Common Cultivation Mistakes (10+)", "s23": "23. Frequently Asked Questions (15+)",
        "s24": "24. One-Page Quick Reference Guide", "s25": "25. Farmer's Cultivation Checklist",
        "s26": "26. Authoritative References & Image Credits",
        "qr_label": "Scan for official agricultural source",
        "disclaimer_title": "Agricultural Safety Notice & Disclaimer",
        "disclaimer_body": (
            "This handbook is compiled from official ICAR, TNAU, KVK, and Ministry of Agriculture publications. "
            "Exact fertilizer and irrigation quantities depend on Soil Health Card results, local weather, and variety. "
            "Consult your local Agricultural Officer (AO) or KVK before applying chemical pesticides, and strictly follow CIB&RC label dosages and Pre-Harvest Intervals (PHI)."
        ),
        "day_note": "Note: Day/year ranges are approximate and depend on variety, climate, soil type, and planting method.",
        "th_variety": "Variety / Hybrid", "th_type": "Type", "th_duration": "Duration", "th_region": "Regions",
        "th_season": "Season", "th_yield": "Yield", "th_features": "Key Traits",
        "th_day": "Day / Stage", "th_stage": "Growth Stage", "th_act": "Activities", "th_irr": "Irrigation",
        "th_nut": "Nutrients", "th_pest_mon": "Pest / Disease", "th_prec": "Precautions",
        "th_fert_stage": "Stage", "th_fert_nut": "Nutrient", "th_fert_qty": "Quantity", "th_fert_meth": "Method", "th_fert_src": "Source",
        "th_pest": "Pest", "th_sym": "Symptoms", "th_prev": "Prevention", "th_mgmt": "Management (IPM)",
        "th_dis": "Disease", "th_cause": "Cause", "th_def_nut": "Nutrient", "th_def_causes": "Causes",
        "th_def_ver": "Verification", "th_def_corr": "Corrective Action", "th_mistake": "Mistake", "th_why": "Why",
        "th_impact": "Impact", "th_correct": "Correct Practice",
    }


def render_crop_html(guide: CropGuideData, lang: Literal["en", "ta"], storage_root: Path = Path("storage/crop_guides")) -> str:
    L = _labels(lang)
    title = guide.name_ta if lang == "ta" else guide.name_en
    alt_title = guide.name_en if lang == "ta" else guide.name_ta
    imgs = _load_crop_images(guide.crop_id, storage_root)
    primary_url = guide.references[0].url if guide.references else "https://agritech.tnau.ac.in/"
    qr_uri = _make_qr_data_uri(primary_url)

    if imgs["cover_uri"]:
        cover_visual = (
            f'<div class="cover-photo-wrap">'
            f'  <img src="{imgs["cover_uri"]}" alt="{html.escape(title)}" class="cover-photo"/>'
            f'  <div class="photo-badge">{html.escape(L["photo_cap"])}</div>'
            f'</div>'
        )
    else:
        cover_visual = (
            f'<div class="cover-photo-wrap">'
            f'  {_crop_cover_svg(guide.crop_id, guide.category.en)}'
            f'  <div class="photo-badge" style="background:#5C4033;">{html.escape(L["illus_cap"])}</div>'
            f'</div>'
        )

    toc_html = "".join(f'<li><a href="#s{i}">{html.escape(L[f"s{i}"])}</a></li>' for i in range(1, 27))

    varieties_rows = "".join(
        f'<tr><td><strong>{html.escape(v.name)}</strong></td><td>{_t(v.type, lang)}</td><td>{html.escape(v.duration_days)}</td>'
        f'<td>{_t(v.regions, lang)}</td><td>{_t(v.season, lang)}</td><td>{_t(v.yield_potential, lang)}</td><td>{_t(v.features, lang)}</td></tr>'
        for v in guide.varieties
    )
    calendar_rows = "".join(
        f'<tr><td><strong>{html.escape(c.day_range)}</strong></td><td><strong>{_t(c.stage, lang)}</strong><br><small>{_t(c.expected_condition, lang)}</small></td>'
        f'<td>{_t(c.activities, lang)}</td><td>{_t(c.irrigation, lang)}</td><td>{_t(c.nutrient_mgmt, lang)}</td>'
        f'<td>{_t(c.pest_monitoring, lang)}<br><small>{_t(c.disease_monitoring, lang)}</small></td>'
        f'<td>{_t(c.precautions, lang)}<br><small>✓ {_t(c.expected_outcome, lang)}</small></td></tr>'
        for c in guide.calendar
    )
    fert_rows = "".join(
        f'<tr><td><strong>{_t(f.stage, lang)}</strong></td><td>{_t(f.nutrient, lang)}</td><td>{_t(f.quantity, lang)}</td>'
        f'<td>{_t(f.method, lang)}</td><td>{html.escape(f.source)}</td></tr>'
        for f in guide.fertilizer_table
    )
    pest_rows = "".join(
        f'<tr><td><strong>{html.escape(p.name_ta if lang=="ta" else p.name_en)}</strong><br><small><em>{html.escape(p.scientific_name)}</em></small></td>'
        f'<td>{_t(p.symptoms, lang)}<br><small><strong>Risk:</strong> {_t(p.risk_stage, lang)}</small></td>'
        f'<td>{_t(p.prevention, lang)}</td><td>{_t(p.management, lang)}</td></tr>'
        for p in guide.pests
    )
    disease_rows = "".join(
        f'<tr><td><strong>{html.escape(d.name_ta if lang=="ta" else d.name_en)}</strong><br><small>{_t(d.disease_type, lang)}</small></td>'
        f'<td>{_t(d.symptoms, lang)}</td><td><em>{html.escape(d.causal_organism)}</em></td>'
        f'<td>{_t(d.prevention, lang)}</td><td>{_t(d.management, lang)}</td></tr>'
        for d in guide.diseases
    )
    def_rows = "".join(
        f'<tr><td><strong>{_t(df.nutrient, lang)}</strong></td><td>{_t(df.symptoms, lang)}</td>'
        f'<td>{_t(df.causes, lang)}</td><td>{_t(df.verification, lang)}</td><td>{_t(df.corrective_action, lang)}</td></tr>'
        for df in guide.deficiencies
    )
    mistake_rows = "".join(
        f'<tr><td><strong>{_t(m.mistake, lang)}</strong></td><td>{_t(m.why_it_happens, lang)}</td>'
        f'<td>{_t(m.crop_impact, lang)}</td><td>{_t(m.prevention, lang)}</td><td>{_t(m.correct_practice, lang)}</td></tr>'
        for m in guide.mistakes
    )
    faq_html = "".join(
        f'<div class="faq-item"><div class="faq-q">Q{idx}. {_t(q.question, lang)}</div><div class="faq-a">{_t(q.answer, lang)}</div></div>'
        for idx, q in enumerate(guide.faqs, start=1)
    )
    qr_rows = "".join(f'<tr><th>{html.escape(k)}</th><td>{_t(v, lang)}</td></tr>' for k, v in guide.quick_reference.items())
    checklist_html = "".join(f'<li><span class="chk">☐</span> {_t(item, lang)}</li>' for item in guide.checklist)
    refs_html = "".join(
        f'<li><strong>{html.escape(r.source)}</strong> — {html.escape(r.title)} '
        f'(<a href="{html.escape(r.url)}" class="url">{html.escape(r.url)}</a>, verified {html.escape(r.verified_date)})</li>'
        for r in guide.references
    )
    credits_html = "".join(
        f'<li><strong>{html.escape(c.get("title",""))}</strong> — {html.escape(c.get("author",""))} '
        f'({html.escape(c.get("license",""))}) [<a href="{html.escape(c.get("source_page",""))}" class="url">Wikimedia Commons</a>]</li>'
        for c in imgs["credits"]
    )
    qr_block = (
        f'<div class="qr-card"><img src="{qr_uri}" width="84" height="84" alt="QR Code"/>'
        f'<div class="qr-text"><strong>{html.escape(L["qr_label"])}</strong><br><small>{html.escape(primary_url)}</small></div></div>'
        if qr_uri else ""
    )

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8" />
<title>{html.escape(title)} — {html.escape(L['portal'])}</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 12mm 16mm 12mm;
    @bottom-center {{
      content: "{html.escape(title)}  |  Page " counter(page) " of " counter(pages);
      font-family: "Nirmala UI", "Noto Sans Tamil", "Latha", "Segoe UI", sans-serif;
      font-size: 8pt;
      color: #4A5568;
    }}
  }}
  @page :first {{ @bottom-center {{ content: none; }} }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Nirmala UI", "Noto Sans Tamil", "Latha", "Segoe UI", Arial, sans-serif;
    font-size: 9.6pt;
    line-height: 1.5;
    color: #1F2937;
    background: #FFFFFF;
    margin: 0;
  }}
  .cover {{
    min-height: 258mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 15mm 13mm;
    background: linear-gradient(155deg, #ECFDF5 0%, #FFFFFF 52%, #FEF9C3 100%);
    border: 2.5px solid #1B4332;
    border-radius: 14px;
    page-break-after: always;
  }}
  .cover-badge {{
    display: inline-block; background: #1B4332; color: #FFFFFF;
    padding: 6px 14px; border-radius: 20px; font-size: 8.8pt; font-weight: 700;
  }}
  .cover-title {{ font-size: 29pt; font-weight: 800; color: #1B4332; margin: 12px 0 4px 0; line-height: 1.15; }}
  .cover-alt {{ font-size: 13.5pt; color: #2D6A4F; font-weight: 700; margin-bottom: 6px; }}
  .cover-sub {{ font-size: 10.5pt; color: #374151; }}
  .cover-photo-wrap {{ text-align: center; margin: 10px 0; }}
  .cover-photo {{
    max-width: 100%; max-height: 112mm; border-radius: 12px;
    border: 3px solid #2D6A4F; box-shadow: 0 6px 18px rgba(0,0,0,0.12); object-fit: cover;
  }}
  .photo-badge {{
    display: inline-block; margin-top: 6px; background: #2D6A4F; color: #FFF;
    font-size: 7.8pt; padding: 2px 10px; border-radius: 12px;
  }}
  .cover-meta {{
    background: #FFFFFF; border: 1px solid #B7E4C7; border-left: 5px solid #2D6A4F;
    border-radius: 8px; padding: 11px 14px; font-size: 9pt;
  }}
  .cover-meta-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px 16px; }}
  .toc-box {{
    background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 10px;
    padding: 13px 16px; margin-bottom: 12px; page-break-after: always;
  }}
  .toc-box h2 {{ margin: 0 0 8px 0; color: #1B4332; border-bottom: 2px solid #52B788; padding-bottom: 5px; font-size: 13pt; }}
  .toc-list {{ columns: 2; column-gap: 18px; list-style: none; padding: 0; margin: 0 0 12px 0; font-size: 8.8pt; }}
  .toc-list li {{ margin-bottom: 4px; break-inside: avoid; }}
  .toc-list a {{ color: #1B4332; text-decoration: none; }}
  .visual-box {{
    border: 1.5px solid #B7E4C7; border-radius: 10px; padding: 10px; margin: 10px 0 12px 0;
    background: #FAFFFA; break-inside: avoid;
  }}
  .visual-head {{
    background: #1B4332; color: #FFFFFF; padding: 6px 10px; border-radius: 6px;
    font-weight: 700; font-size: 10.2pt; margin-bottom: 6px;
  }}
  .visual-sub {{ font-size: 8.6pt; color: #374151; margin-bottom: 8px; }}
  .fc-grid {{ display: grid; grid-template-columns: 1fr auto 1fr; gap: 6px 6px; align-items: center; }}
  .fc-card {{
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 8px;
    padding: 6px 8px; display: flex; align-items: center; gap: 7px;
  }}
  .fc-num {{
    min-width: 20px; height: 20px; border-radius: 50%; color: #FFF;
    font-size: 8pt; font-weight: 700; display: flex; align-items: center; justify-content: center;
  }}
  .fc-icon {{ font-size: 14pt; }}
  .fc-title {{ font-weight: 700; font-size: 8.5pt; color: #1F2937; }}
  .fc-desc {{ font-size: 7.5pt; color: #4B5563; }}
  .fc-arrow {{ font-size: 12pt; color: #2D6A4F; font-weight: 800; text-align: center; }}
  .fc-photo-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px; }}
  .fc-photo img {{ width: 100%; height: 42mm; object-fit: cover; border-radius: 8px; border: 2px solid #74C69D; }}
  .fc-photo .cap {{ text-align: center; font-size: 7.8pt; color: #1B4332; font-weight: 600; margin-top: 2px; }}
  .df-step {{
    background: #FEF3C7; border: 1.5px solid #D97706; color: #78350F;
    border-radius: 8px; padding: 6px 10px; text-align: center; font-weight: 700; font-size: 9pt;
  }}
  .df-arrow {{ text-align: center; font-size: 12pt; color: #7C2D12; margin: 2px 0; }}
  .sym-grid {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; }}
  .sym-card {{
    background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 3.5px solid #D97706;
    border-radius: 6px; padding: 6px 7px; font-size: 7.8pt;
  }}
  .cmp-grid {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }}
  .cmp-card {{ border-radius: 8px; padding: 7px 9px; font-size: 8pt; background: #FFF; }}
  .cmp-card p {{ margin: 3px 0 0 0; }}
  .cmp-green {{ border: 2px solid #16A34A; background: #F0FDF4; }}
  .cmp-orange {{ border: 2px solid #EA580C; background: #FFF7ED; }}
  .cmp-red {{ border: 2px solid #DC2626; background: #FEF2F2; }}
  .safety-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
  .safety-card {{ border-radius: 7px; padding: 6px 9px; font-size: 8pt; break-inside: avoid; }}
  .sc-green {{ background: #ECFDF5; border-left: 4px solid #16A34A; }}
  .sc-yellow {{ background: #FEFCE8; border-left: 4px solid #CA8A04; }}
  .sc-orange {{ background: #FFF7ED; border-left: 4px solid #EA580C; }}
  .sc-red {{ background: #FEF2F2; border-left: 4px solid #DC2626; }}
  .sc-blue {{ background: #EFF6FF; border-left: 4px solid #2563EB; grid-column: span 2; }}
  .safety-warn {{
    background: #FFFBEB; border: 1px solid #F59E0B; border-radius: 6px;
    padding: 6px 9px; font-size: 7.9pt; color: #78350F;
  }}
  .tl-bar {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 10px 0; }}
  .tl-item {{
    display: flex; align-items: center; gap: 6px; background: #F8FAFC;
    border: 1px solid #CBD5E1; border-radius: 20px; padding: 3px 9px 3px 4px; font-size: 7.6pt;
  }}
  .tl-dot {{
    width: 18px; height: 18px; border-radius: 50%; color: #FFF; font-weight: 700;
    display: flex; align-items: center; justify-content: center; font-size: 7.5pt;
  }}
  .tl-day {{ font-weight: 700; }}
  h2.sec-head {{
    background: linear-gradient(90deg, #1B4332, #2D6A4F); color: #FFFFFF;
    padding: 6px 11px; border-radius: 6px; font-size: 11.4pt;
    margin: 14px 0 7px 0; page-break-after: avoid;
  }}
  p {{ margin: 4px 0 7px 0; }}
  ul {{ margin: 4px 0 8px 0; padding-left: 17px; }}
  li {{ margin-bottom: 2.5px; }}
  .callout {{
    background: #ECFDF5; border-left: 4px solid #10B981;
    padding: 7px 10px; border-radius: 4px; margin: 6px 0 10px 0; font-size: 8.8pt;
  }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0 12px 0; font-size: 8pt; line-height: 1.38; }}
  th {{ background: #D8F3DC; color: #1B4332; font-weight: 700; text-align: left; padding: 5px; border: 1px solid #95D5B2; }}
  td {{ padding: 4.5px 5px; border: 1px solid #CBD5E1; vertical-align: top; }}
  tr {{ break-inside: avoid; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  .faq-item {{
    background: #F9FAFB; border: 1px solid #E5E7EB; border-left: 4px solid #40916C;
    border-radius: 5px; padding: 6px 9px; margin-bottom: 6px; break-inside: avoid;
  }}
  .faq-q {{ font-weight: 700; color: #1B4332; margin-bottom: 2px; font-size: 9pt; }}
  .faq-a {{ font-size: 8.7pt; color: #374151; }}
  .page-break {{ page-break-before: always; }}
  .qr-table th {{ width: 32%; background: #E6F4EA; }}
  .chk-list {{ list-style: none; padding-left: 4px; columns: 2; column-gap: 16px; }}
  .chk-list li {{ margin-bottom: 5px; font-size: 8.8pt; break-inside: avoid; }}
  .chk {{ color: #1B4332; font-weight: 700; margin-right: 4px; }}
  .qr-card {{
    display: flex; align-items: center; gap: 12px; background: #F0FDF4;
    border: 1px solid #86EFAC; border-radius: 8px; padding: 8px 12px; margin: 8px 0; break-inside: avoid;
  }}
  .qr-text {{ font-size: 8.2pt; color: #1B4332; word-break: break-all; }}
  .url {{ color: #1D4ED8; word-break: break-all; font-size: 8pt; }}
  .warn-box {{
    background: #FFFBEB; border: 1px solid #F59E0B; border-left: 5px solid #D97706;
    padding: 8px 11px; border-radius: 6px; margin: 9px 0; font-size: 8.6pt; break-inside: avoid;
  }}
</style>
</head>
<body>

<div class="cover">
  <div>
    <div class="cover-badge">{html.escape(L['portal'])}</div>
    <div class="cover-title">{html.escape(title)}</div>
    <div class="cover-alt">{html.escape(alt_title)} &bull; {_t(guide.category, lang)}</div>
    <div class="cover-sub">{html.escape(L['subtitle'])}</div>
  </div>
  {cover_visual}
  <div class="cover-meta">
    <div class="cover-meta-grid">
      <div><strong>{html.escape(L['sci'])}:</strong> <em>{html.escape(guide.scientific_name)}</em></div>
      <div><strong>{html.escape(L['family'])}:</strong> {html.escape(guide.botanical_family)}</div>
      <div><strong>{html.escape(L['version'])}:</strong> v{html.escape(guide.version)}</div>
      <div><strong>{html.escape(L['reviewed'])}:</strong> {html.escape(guide.last_reviewed)}</div>
    </div>
    <div style="margin-top:6px;"><strong>{html.escape(L['reg_names'])}:</strong> {_t(guide.regional_names, lang)}</div>
  </div>
</div>

<div class="toc-box">
  <h2>{html.escape(L['toc'])}</h2>
  <ul class="toc-list">{toc_html}</ul>
  {_cultivation_flowchart_html(lang, imgs["cover_uri"], imgs["detail_uri"])}
</div>

<h2 class="sec-head" id="s1">{html.escape(L['s1'])}</h2>
{_nl2br(_t(guide.introduction, lang))}

<h2 class="sec-head" id="s2">{html.escape(L['s2'])}</h2>
{_nl2br(_t(guide.climate, lang))}

<h2 class="sec-head" id="s3">{html.escape(L['s3'])}</h2>
{_nl2br(_t(guide.soil, lang))}

<h2 class="sec-head" id="s4">{html.escape(L['s4'])}</h2>
<table>
  <thead><tr><th>{html.escape(L['th_variety'])}</th><th>{html.escape(L['th_type'])}</th><th>{html.escape(L['th_duration'])}</th><th>{html.escape(L['th_region'])}</th><th>{html.escape(L['th_season'])}</th><th>{html.escape(L['th_yield'])}</th><th>{html.escape(L['th_features'])}</th></tr></thead>
  <tbody>{varieties_rows}</tbody>
</table>

<h2 class="sec-head" id="s5">{html.escape(L['s5'])}</h2>
{_nl2br(_t(guide.seasons, lang))}

<h2 class="sec-head" id="s6">{html.escape(L['s6'])}</h2>
{_nl2br(_t(guide.land_preparation, lang))}

<h2 class="sec-head" id="s7">{html.escape(L['s7'])}</h2>
{_nl2br(_t(guide.seed_selection, lang))}

<h2 class="sec-head" id="s8">{html.escape(L['s8'])}</h2>
{_nl2br(_t(guide.nursery_management, lang))}

<h2 class="sec-head" id="s9">{html.escape(L['s9'])}</h2>
{_nl2br(_t(guide.sowing_transplanting, lang))}

<h2 class="sec-head" id="s10">{html.escape(L['s10'])}</h2>
<div class="callout"><strong>Day 1:</strong> {_t(guide.day1_definition, lang)}<br>{html.escape(L['day_note'])}</div>
{_timeline_html(guide, lang)}
<table>
  <thead><tr><th>{html.escape(L['th_day'])}</th><th>{html.escape(L['th_stage'])}</th><th>{html.escape(L['th_act'])}</th><th>{html.escape(L['th_irr'])}</th><th>{html.escape(L['th_nut'])}</th><th>{html.escape(L['th_pest_mon'])}</th><th>{html.escape(L['th_prec'])}</th></tr></thead>
  <tbody>{calendar_rows}</tbody>
</table>

<h2 class="sec-head" id="s11">{html.escape(L['s11'])}</h2>
{_nl2br(_t(guide.irrigation, lang))}

<h2 class="sec-head" id="s12">{html.escape(L['s12'])}</h2>
{_nl2br(_t(guide.fertilizer_notes, lang))}
<table>
  <thead><tr><th>{html.escape(L['th_fert_stage'])}</th><th>{html.escape(L['th_fert_nut'])}</th><th>{html.escape(L['th_fert_qty'])}</th><th>{html.escape(L['th_fert_meth'])}</th><th>{html.escape(L['th_fert_src'])}</th></tr></thead>
  <tbody>{fert_rows}</tbody>
</table>

<h2 class="sec-head" id="s13">{html.escape(L['s13'])}</h2>
{_nl2br(_t(guide.weed_management, lang))}

<h2 class="sec-head" id="s14">{html.escape(L['s14'])}</h2>
<table>
  <thead><tr><th>{html.escape(L['th_pest'])}</th><th>{html.escape(L['th_sym'])}</th><th>{html.escape(L['th_prev'])}</th><th>{html.escape(L['th_mgmt'])}</th></tr></thead>
  <tbody>{pest_rows}</tbody>
</table>

<h2 class="sec-head" id="s15">{html.escape(L['s15'])}</h2>
{_disease_decision_flowchart_html(guide, lang)}
<table>
  <thead><tr><th>{html.escape(L['th_dis'])}</th><th>{html.escape(L['th_sym'])}</th><th>{html.escape(L['th_cause'])}</th><th>{html.escape(L['th_prev'])}</th><th>{html.escape(L['th_mgmt'])}</th></tr></thead>
  <tbody>{disease_rows}</tbody>
</table>

<h2 class="sec-head" id="s16">{html.escape(L['s16'])}</h2>
<table>
  <thead><tr><th>{html.escape(L['th_def_nut'])}</th><th>{html.escape(L['th_sym'])}</th><th>{html.escape(L['th_def_causes'])}</th><th>{html.escape(L['th_def_ver'])}</th><th>{html.escape(L['th_def_corr'])}</th></tr></thead>
  <tbody>{def_rows}</tbody>
</table>

<h2 class="sec-head" id="s17">{html.escape(L['s17'])}</h2>
{_nl2br(_t(guide.weather_management, lang))}

<h2 class="sec-head" id="s18">{html.escape(L['s18'])}</h2>
{_nl2br(_t(guide.organic_cultivation, lang))}

<h2 class="sec-head" id="s19">{html.escape(L['s19'])}</h2>
{_nl2br(_t(guide.intercultural_operations, lang))}

<h2 class="sec-head" id="s20">{html.escape(L['s20'])}</h2>
{_nl2br(_t(guide.harvesting, lang))}
{_nl2br(_t(guide.post_harvest, lang))}

<h2 class="sec-head" id="s21">{html.escape(L['s21'])}</h2>
{_nl2br(_t(guide.yield_economics, lang))}

<h2 class="sec-head" id="s22">{html.escape(L['s22'])}</h2>
{_safety_cards_html(lang)}
<table>
  <thead><tr><th>{html.escape(L['th_mistake'])}</th><th>{html.escape(L['th_why'])}</th><th>{html.escape(L['th_impact'])}</th><th>{html.escape(L['th_prev'])}</th><th>{html.escape(L['th_correct'])}</th></tr></thead>
  <tbody>{mistake_rows}</tbody>
</table>

<h2 class="sec-head" id="s23">{html.escape(L['s23'])}</h2>
{faq_html}

<div class="page-break"></div>
<h2 class="sec-head" id="s24">{html.escape(L['s24'])}</h2>
<table class="qr-table"><tbody>{qr_rows}</tbody></table>

<h2 class="sec-head" id="s25">{html.escape(L['s25'])}</h2>
<ul class="chk-list">{checklist_html}</ul>

<h2 class="sec-head" id="s26">{html.escape(L['s26'])}</h2>
<ul>{refs_html}</ul>
{f'<h3 style="margin:6px 0 3px 0; font-size:9.2pt; color:#1B4332;">Image Credits (CC / Public Domain)</h3><ul>{credits_html}</ul>' if credits_html else ''}
{qr_block}

<div class="warn-box">
  <strong>⚠ {html.escape(L['disclaimer_title'])}</strong><br>
  {html.escape(L['disclaimer_body'])}
</div>

</body>
</html>"""


def generate_pdf_from_guide(guide: CropGuideData, lang: Literal["en", "ta"], output_pdf_path: Path) -> Path:
    """Render HTML for the crop guide and print to PDF via headless Chrome."""
    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    browser = _find_browser()
    html_str = render_crop_html(guide, lang)

    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_str)
        html_path = Path(tf.name)

    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            f"--print-to-pdf={output_pdf_path.resolve()}",
            "--no-pdf-header-footer",
            html_path.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if res.returncode != 0 or not output_pdf_path.exists():
            raise RuntimeError(f"PDF generation failed ({res.returncode}): {res.stderr}")
    finally:
        if html_path.exists():
            html_path.unlink(missing_ok=True)

    return output_pdf_path
