"""Modular Tamil Nadu Agricultural Knowledge & Context Engine.

Provides intelligent, farmer-friendly bilingual responses (Tamil + English) with
per-farmer conversation memory and safe TNAU/ICAR-aligned guidance even when
external LLM keys are not configured.
"""

import re
from typing import Any

from app.data.crop_manuals import find_crop_manual, format_crop_manual_reply
from app.data.soil_knowledge import answer_soil_question

CROP_KEYWORDS: dict[str, dict[str, Any]] = {
    "tomato": {
        "aliases": ["tomato", "tomoto", "thakkali", "தக்காளி"],
        "ta": "தக்காளி",
        "en": "Tomato",
        "cultivation_ta": "தக்காளிக்கு நல்ல வடிகால் வசதியுள்ள செம்மண்/கரிசல் மண் சிறந்தது. சொட்டு நீர் பாசனம், 45x60 செ.மீ இடைவெளி மற்றும் முட்டுக் கம்பு கொடுப்பது மகசூலை அதிகரிக்கும்.",
        "cultivation_en": "Tomato grows well in well-drained loamy/red soil. Use 45x60 cm spacing, drip irrigation, mulching, and staking to boost fruit quality and yield.",
        "yellow_leaf_ta": "தக்காளி இலை மஞ்சளாவதற்கு 1) நைட்ரஜன்/மெக்னீசியம் சத்துக் குறைபாடு, 2) அதிக ஈரம்/வேர் அழுகல், 3) வெள்ளை ஈ மூலம் பரவும் இலை சுருட்டல் வைரஸ் ஆகியவை காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing in tomato leaves is commonly caused by: 1) Nitrogen/Magnesium deficiency, 2) Over-watering/root stress, or 3) Whitefly-transmitted Leaf Curl Virus.",
    },
    "paddy": {
        "aliases": ["paddy", "rice", "nel", "nellu", "nelluku", "நெல்", "அரிசி"],
        "ta": "நெல்",
        "en": "Paddy",
        "cultivation_ta": "நெல் சாகுபடிக்கு சகதி உழவு செய்து, 20x15 செ.மீ (அல்லது SRI 25x25 செ.மீ) இடைவெளியில் நடவு செய்யவும். வயலில் 2-5 செ.மீ நீர் மட்டம் பராமரிப்பது அவசியம்.",
        "cultivation_en": "For paddy, prepare a well-puddled field and transplant at 20x15 cm (or 25x25 cm for SRI). Maintain shallow 2-5 cm standing water during vegetative growth.",
        "yellow_leaf_ta": "நெல் இலை மஞ்சளாவதற்கு தழைச்சத்து/துத்தநாக (Zinc) குறைபாடு, இலை மடக்குப் புழு அல்லது பாக்டீரியா இலைக் கருகல் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing in paddy leaves often points to Nitrogen or Zinc deficiency, leaf folder/stem borer stress, or bacterial leaf blight.",
    },
    "banana": {
        "aliases": ["banana", "vazhai", "வாழை"],
        "ta": "வாழை",
        "en": "Banana",
        "cultivation_ta": "வாழைக்கு ஆழமான வடிகால் உள்ள மண், கன்று நேர்த்தி (சூடோமோனாஸ்) மற்றும் 6-7 மாதத்தில் காற்றுக்குத் தாங்க முட்டுக் கொடுத்தல் மிக அவசியம்.",
        "cultivation_en": "Banana needs deep well-drained soil, sucker treatment before planting, regular desuckering, and propping around 6-7 months to prevent wind damage.",
        "yellow_leaf_ta": "வாழையில் இலை மஞ்சளாவதற்கு பனாமா வாடல் நோய் (Panama wilt), பொட்டாஷ் குறைபாடு அல்லது வேர் நூற்புழு தாக்குதல் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing banana leaves may indicate Panama wilt, Potassium deficiency, or root nematode damage.",
    },
    "onion": {
        "aliases": ["onion", "vengayam", "வெங்காயம்"],
        "ta": "வெங்காயம்",
        "en": "Onion",
        "cultivation_ta": "சின்ன வெங்காயத்திற்கு நீர் தேங்காத செம்மண் சிறந்தது. உயரப் பாத்திகள் அமைத்து, அறுவடைக்கு 10-15 நாட்களுக்கு முன் நீர் பாய்ச்சுவதை நிறுத்த வேண்டும்.",
        "cultivation_en": "Small onion prefers well-drained sandy loam on raised beds. Stop irrigation 10-15 days before harvest for better curing and storage life.",
        "yellow_leaf_ta": "வெங்காய இலை நுனி கருகல்/மஞ்சள் நிறம் ஊதாப் புள்ளி நோய் (Purple blotch) அல்லது இலைப்பேன் (Thrips) தாக்குதலாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing or tip drying in onion can be due to Purple blotch fungus or Thrips attack.",
    },
    "sugarcane": {
        "aliases": ["sugarcane", "karumbu", "கரும்பு"],
        "ta": "கரும்பு",
        "en": "Sugarcane",
        "cultivation_ta": "கரும்பில் 5 அடி அகலப் பார் சால் முறையில் விதைக்கரணை நேர்த்தி செய்து நடவு செய்வது, மண் அணைப்பது மற்றும் சொட்டு நீர் உரப்பாசனம் (Fertigation) சிறந்த மகசூல் தரும்.",
        "cultivation_en": "Plant treated sugarcane setts in 5-ft wide furrows, do timely earthing-up, trash mulching, and drip fertigation for strong tillering.",
        "yellow_leaf_ta": "கரும்பு இலை மஞ்சளாவதற்கு இரும்புச்சத்து (Iron) குறைபாடு அல்லது சிவப்பு அழுகல் நோய் (Red rot) காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing sugarcane leaves often result from Iron chlorosis (especially in calcareous soil) or early Red rot stress.",
    },
    "coconut": {
        "aliases": ["coconut", "thennai", "தென்னை"],
        "ta": "தென்னை",
        "en": "Coconut",
        "cultivation_ta": "தென்னை மரத்தைச் சுற்றி 1.8 மீட்டர் வட்டப் பாத்தி எடுத்து மட்டைகளை மூடாக்கு (Mulching) போடவும். 6 மாதத்திற்கு ஒருமுறை தொழுவுரம் மற்றும் நுண்ணூட்டக் கலவை இடுவது நல்லது.",
        "cultivation_en": "Maintain a 1.8 m basin around coconut palms, mulch with dried fronds/husks, and apply organic manure with TNAU coconut tonic/micronutrients twice a year.",
        "yellow_leaf_ta": "தென்னை ஓலை மஞ்சளாவதற்கு பொட்டாஷ்/போரான்/மெக்னீசியம் குறைபாடு, வறட்சி அல்லது காண்டாமிருக வண்டு/வேர் அழுகல் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing coconut fronds can indicate Potassium/Magnesium/Boron deficiency, moisture stress, or Ganoderma/basal stem rot.",
    },
    "groundnut": {
        "aliases": ["groundnut", "peanut", "kadalai", "நிலக்கடலை", "வேர்க்கடலை"],
        "ta": "நிலக்கடலை",
        "en": "Groundnut",
        "cultivation_ta": "நிலக்கடலைக்கு மணற்பாங்கான செம்மண் ஏற்றது. பூக்கும் மற்றும் விழுது இறங்கும் பருவத்தில் (40-45வது நாள்) ஜிப்சம் (Gypsum) இட்டு மண் அணைப்பது பருப்பு பிடிக்க உதவும்.",
        "cultivation_en": "Groundnut thrives in sandy loam soil. Apply Gypsum at 40-45 days (pegging stage) and do earthing-up for well-filled pods.",
        "yellow_leaf_ta": "நிலக்கடலை இலை மஞ்சளாவதற்கு இரும்புச்சத்து குறைபாடு அல்லது டிக்கா இலைப்புள்ளி நோய் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing in groundnut leaves is often due to Iron deficiency or early Tikka leaf spot.",
    },
    "cotton": {
        "aliases": ["cotton", "paruthi", "பருத்தி"],
        "ta": "பருத்தி",
        "en": "Cotton",
        "cultivation_ta": "பருத்திக்கு ஆழமான கரிசல் மண் சிறந்தது. காய் புழு (Bollworm) மற்றும் சாறு உறிஞ்சும் பூச்சிகளைக் கண்காணிக்க இனக்கவர்ச்சிப் பொறி (Pheromone trap) வைக்கவும்.",
        "cultivation_en": "Cotton grows best in deep black soil. Install pheromone traps and yellow sticky traps early to monitor bollworms and sucking pests.",
        "yellow_leaf_ta": "பருத்தி இலை மஞ்சள்/சிவப்பாவதற்கு மெக்னீசியம் குறைபாடு, நீர் தேக்கம் அல்லது தத்துப்பூச்சி (Jassids) தாக்குதல் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing/reddening of cotton leaves commonly stems from Magnesium deficiency, waterlogging, or Jassids.",
    },
    "maize": {
        "aliases": ["maize", "corn", "makkacholam", "மக்காச்சோளம்"],
        "ta": "மக்காச்சோளம்",
        "en": "Maize",
        "cultivation_ta": "மக்காச்சோளத்திற்கு நீர் தேங்காத வளமான மண் அவசியம். படைப்புழு (Fall Armyworm) தாக்குதலை ஆரம்பத்திலேயே கவனித்து வேப்பங்கொட்டை சாறு தெளிக்கலாம்.",
        "cultivation_en": "Maize requires well-drained fertile soil. Watch early for Fall Armyworm in the whorl and apply neem seed kernel extract as a safe first line.",
        "yellow_leaf_ta": "மக்காச்சோளம் இலை மஞ்சளாவதற்கு நைட்ரஜன்/துத்தநாக குறைபாடு அல்லது மழை நீர் தேக்கம் காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing maize leaves usually indicate Nitrogen/Zinc deficiency or poor root aeration from waterlogging.",
    },
    "turmeric": {
        "aliases": ["turmeric", "manjal", "மஞ்சள்"],
        "ta": "மஞ்சள்",
        "en": "Turmeric",
        "cultivation_ta": "மஞ்சளுக்கு உயரப் பாத்திகள், மூடாக்கு மற்றும் விதைக்கிழங்கு நேர்த்தி (டிரைக்கோடெர்மா விரிடி) செய்வது கிழங்கு அழுகலைத் தடுக்கும்.",
        "cultivation_en": "Grow turmeric on raised beds with organic mulching and Trichoderma viride rhizome treatment to prevent rhizome rot.",
        "yellow_leaf_ta": "மஞ்சள் இலை மஞ்சளாவதற்கு இரும்புச்சத்து குறைபாடு அல்லது கிழங்கு அழுகல் (Rhizome rot) காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing in turmeric can indicate Iron deficiency or early Rhizome rot if soil stays overly wet.",
    },
    "chilli": {
        "aliases": ["chilli", "milagai", "மிளகாய்"],
        "ta": "மிளகாய்",
        "en": "Chilli",
        "cultivation_ta": "மிளகாய்க்கு வடிகால் வசதியுள்ள மண் மற்றும் மஞ்சள்/நீல ஒட்டும் பொறிகள் வைப்பது இலை சுருட்டல், இலைப்பேன் தாக்குதலைக் குறைக்கும்.",
        "cultivation_en": "Chilli needs well-drained soil; place yellow and blue sticky traps to manage whiteflies and thrips that cause leaf curl.",
        "yellow_leaf_ta": "மிளகாய் இலை மஞ்சள் மற்றும் சுருட்டலுக்கு வெள்ளை ஈ/இலைப்பேன் தாக்குதல் அல்லது ஊட்டச்சத்து குறைபாடு காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellowing and curling in chilli is typically linked to whiteflies/thrips (leaf curl virus) or micronutrient stress.",
    },
    "millets": {
        "aliases": ["millet", "millets", "ragi", "cholam", "kambu", "thinai", "சிறுதானியம்", "ராகி", "கம்பு", "சோளம்"],
        "ta": "சிறுதானியங்கள்",
        "en": "Millets",
        "cultivation_ta": "சிறுதானியங்கள் (கம்பு, ராகி, சோளம், தினை) குறைந்த மழை மற்றும் வறட்சியைத் தாங்கி வளரும். மானாவாரி நிலங்களுக்கு மிகச் சிறந்த பயிராகும்.",
        "cultivation_en": "Millets (Ragi, Bajra/Kambu, Sorghum, Foxtail millet) are drought-hardy, low-water crops ideal for rainfed and dryland tracts in Tamil Nadu.",
        "yellow_leaf_ta": "சிறுதானிய இலை மஞ்சளாவது பொதுவாக மண் ஈரப்பதக் குறைவு அல்லது நைட்ரஜன் பற்றாக்குறையால் ஏற்படும்.",
        "yellow_leaf_en": "Yellowing in millets is commonly due to moisture stress or mild Nitrogen deficiency.",
    },
    "pulses": {
        "aliases": ["pulse", "pulses", "blackgram", "greengram", "ulundu", "pachai payiru", "உளுந்து", "பச்சைப்பயறு", "துவரை"],
        "ta": "பயறு வகைகள் (உளுந்து/பாசிப்பயறு)",
        "en": "Pulses (Blackgram / Greengram)",
        "cultivation_ta": "பயறு வகைப் பயிர்கள் மண்ணில் தழைச்சத்தை நிலைநிறுத்தும். விதைப்பதற்கு முன் ரைசோபியம் (Rhizobium) உயிர் உர நேர்த்தி செய்வது நல்லது.",
        "cultivation_en": "Pulses fix atmospheric nitrogen and improve soil fertility. Treat seeds with Rhizobium biofertilizer before sowing.",
        "yellow_leaf_ta": "உளுந்து/பயறு இலைகள் மஞ்சளாவதற்கு மஞ்சள் தேமல் நோய் (Yellow Mosaic Virus - வெள்ளை ஈ மூலம் பரவும்) காரணமாக இருக்கலாம்.",
        "yellow_leaf_en": "Yellow patches on pulse leaves are often Yellow Mosaic Virus spread by whiteflies.",
    },
}


def detect_language_style(text: str) -> str:
    """Identify farmer's primary language style: tamil, tanglish, or english."""
    if re.search(r"[\u0b80-\u0bff]", text):
        return "tamil"
    tanglish_markers = [
        "enna", "evlo", "epdi", "eppadi", "podanum", "potta", "nalla", "kidaikkum",
        "mazhai", "varuma", "thakkali", "nellu", "nelluku", "uramm", "uram", "vilai",
        "payir", "vivasayam", "tanni", "thanni", "marundu", "poochi", "manjal", "pachai",
        "la", "iruku", "irukku", "sollunga", "pannanum", "valarala", "kudunga",
    ]
    lowered = text.lower()
    if any(re.search(rf"\b{re.escape(m)}\b", lowered) for m in tanglish_markers):
        return "tanglish"
    return "english"


def extract_crop_from_text(text: str) -> str | None:
    lowered = text.lower()
    for crop_key, meta in CROP_KEYWORDS.items():
        if any(
            (bool(re.search(rf"\b{re.escape(alias)}\b", lowered)) if alias.isascii() else alias in lowered)
            for alias in meta["aliases"]
        ):
            return crop_key
    return None


def infer_crop_from_history(text: str, history: list[dict[str, Any]]) -> str | None:
    """Check current message first, then this farmer's recent history only."""
    direct = extract_crop_from_text(text)
    if direct:
        return direct
    for turn in history:
        prev_crop = extract_crop_from_text(f"{turn.get('user_input', '')} {turn.get('reply_en', '')}")
        if prev_crop:
            return prev_crop
    return None


def _bilingual(ta: str, en: str, tanglish_hint: str | None = None, lang_style: str = "english") -> dict[str, str]:
    if lang_style == "tanglish" and tanglish_hint:
        en_out = f"{tanglish_hint}\n\n{en}"
    else:
        en_out = en
    return {"reply_ta": ta, "reply_en": en_out}


_SIMPLE_KNOWLEDGE_CARDS: dict[str, tuple[tuple[str, ...], str, str]] = {
    "greeting": (
        ("hi", "hello", "hey", "vanakkam", "வணக்கம்", "namaste", "good morning", "good evening"),
        (
            "வணக்கம்! நான் உங்கள் தமிழ்நாடு வேளாண் உதவி மைய AI ஆலோசகர்.\n"
            "• இன்றைய சந்தை விலை (உதா: Koyambedu Market price)\n"
            "• உள்ளூர் வானிலை (உதா: Weather in Tenkasi)\n"
            "• பயிர் சாகுபடி, உரம், பூச்சி நோய் (புகைப்படம் அனுப்பலாம்)\n"
            "• அரசு திட்டங்கள் (PM-KISAN, PMFBY, KCC)\n"
            "எதைப் பற்றித் தெரிந்து கொள்ள விரும்புகிறீர்கள்?"
        ),
        (
            "Vanakkam! I am your Tamil Nadu Farmer Helpline AI Assistant.\n"
            "Ask me about today's market prices, live local weather, crop cultivation, plant disease diagnosis (send a photo), fertilizers, or government schemes (PM-KISAN, PMFBY, KCC)."
        ),
    ),
    "thanks": (
        ("thanks", "thank you", "nandri", "நன்றி", "ok thanks", "okay"),
        "நன்றி! வேறேனும் விவசாய உதவி தேவைப்பட்டால் எப்போது வேண்டுமானாலும் கேட்கலாம்.",
        "You're welcome! Feel free to ask anytime you need agricultural guidance.",
    ),
    "vermicompost": (
        ("what is vermicompost", "vermicompost", "மண்புழு உரம் என்றால் என்ன"),
        (
            "மண்புழு உரம் (Vermicompost) என்பது மண்புழுக்கள் உதவியுடன் பண்ணைக் கழிவுகளை மக்க வைத்துத் தயாரிக்கப்படும் இயற்கை உரமாகும்.\n"
            "• பயன்கள்: மண் வளம் மற்றும் நீர்ப்பிடிப்புத் திறனை அதிகரிக்கும்.\n"
            "• நன்மை செய்யும் நுண்ணுயிரிகளை வளர்க்கும்.\n"
            "• தக்காளி, காய்கறி மற்றும் தோட்டப் பயிர்களுக்கு மிகவும் உகந்தது."
        ),
        (
            "Vermicompost is a nutrient-rich organic fertilizer produced by earthworms decomposing farm organic waste.\n"
            "• Benefits: Improves soil fertility, water retention, and soil structure.\n"
            "• Supports beneficial soil microbes.\n"
            "• Ideal for vegetables, nurseries, and fruit crops."
        ),
    ),
    "drip_irrigation_def": (
        ("what is drip irrigation", "சொட்டு நீர் பாசனம் என்றால் என்ன"),
        (
            "சொட்டு நீர் பாசனம் (Drip Irrigation) என்பது பயிரின் வேர்ப்பகுதிக்குச் சொட்டுச் சொட்டாக நேரடியாகத் தண்ணீர் மற்றும் உரம் (Fertigation) வழங்கும் முறையாகும்.\n"
            "• 40–50% வரை தண்ணீரைச் சேமிக்கும்.\n"
            "• களை வளர்ச்சியைக் குறைத்து மகசூலை அதிகரிக்கும்."
        ),
        (
            "Drip irrigation delivers water slowly and directly to each plant's root zone.\n"
            "• Saves 40–50% water compared to flood irrigation.\n"
            "• Reduces weed growth and enables drip fertigation."
        ),
    ),
    "crop_rotation": (
        ("what is crop rotation", "பயிர் சுழற்சி என்றால் என்ன"),
        (
            "பயிர் சுழற்சி (Crop Rotation) என்பது ஒரே நிலத்தில் தொடர்ந்து ஒரே பயிரைப் பயிரிடாமல், பருவத்திற்கு ஏற்ப வேறு பயிர்களை (உதா: நெல்லுக்குப் பிறகு உளுந்து/பாசிப்பயறு) மாற்றிப் பயிரிடுவதாகும்.\n"
            "• மண்ணில் தழைச்சத்து இயற்கையாக உயரும்; பூச்சி மற்றும் நோய் சுழற்சி உடையும்."
        ),
        (
            "Crop rotation means growing different crop families sequentially on the same field (e.g., paddy followed by blackgram/pulses).\n"
            "• Breaks pest/disease cycles and restores soil nitrogen naturally."
        ),
    ),
}


def try_simple_fast_reply(text: str) -> dict[str, str] | None:
    """Instant zero-latency response for greetings and common definitions."""
    lowered = re.sub(r"[?!.,]+$", "", text.lower().strip())
    for _key, (triggers, ta, en) in _SIMPLE_KNOWLEDGE_CARDS.items():
        if lowered in triggers or (len(lowered.split()) <= 5 and any(re.search(rf"\b{re.escape(t)}\b", lowered) if t.isascii() else t in lowered for t in triggers if len(t) > 4)):
            return {"reply_ta": ta, "reply_en": en}
    return None


def generate_intelligent_agri_reply(
    text: str,
    district: str = "madurai",
    history: list[dict[str, Any]] | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Handle broad agricultural advisory, manuals, soil intelligence, and follow-ups offline."""
    history = history or []
    profile = profile or {}
    lowered = text.lower().strip()
    lang_style = detect_language_style(text)
    crop_key = infer_crop_from_history(text, history)
    crop_meta = CROP_KEYWORDS.get(crop_key) if crop_key else None
    crop_ta = crop_meta["ta"] if crop_meta else "உங்கள் பயிர்"
    crop_en = crop_meta["en"] if crop_meta else "your crop"

    # 0A. Soil Intelligence (9 Indian soil types, pH, fertility, low N, clay/saline reclamation)
    soil_ans = answer_soil_question(text, active_soil=profile.get("soil_type"))
    if soil_ans:
        return soil_ans

    # 0B. Complete / Regionalized Crop Cultivation Manual (29 major Indian crops)
    is_manual_query = any(k in lowered for k in [
        "manual", "cultivation", "how to grow", "seed rate", "spacing", "varieties", "sowing",
        "land preparation", "harvesting", "yield", "சாகுபடி", "வளர்ப்பு", "விதை அளவு", "இடைவெளி",
    ])
    if is_manual_query:
        manual = find_crop_manual(text)
        if manual:
            detailed = any(k in lowered for k in ["complete", "full", "manual", "all", "detailed", "முழு"])
            return format_crop_manual_reply(
                manual,
                detailed=detailed,
                soil_type=profile.get("soil_type"),
                district=profile.get("district") or (district if district != "madurai" else None),
                irrigation=profile.get("irrigation_type"),
            )

    # 1. Livestock & Allied Agriculture -> always advise qualified vet for illness/medication
    if any(k in lowered for k in [
        "cow", "cattle", "dairy", "buffalo", "goat", "sheep", "poultry", "hen", "chicken", "fish", "fishery",
        "மாடு", "ஆடு", "கோழி", "மீன்", "கால்நடை", "maadu", "aadu", "kozhi",
    ]):
        sick = any(k in lowered for k in ["sick", "fever", "disease", "not eating", "milk drop", "wound", "நோய்", "காய்ச்சல்"])
        if sick:
            return _bilingual(
                ta=(
                    "கால்நடைக்கு காய்ச்சல், தீவனம் உண்ணாமை அல்லது நோய் அறிகுறி இருந்தால் நீங்களாக மருந்து கொடுக்க வேண்டாம். "
                    "1) உடனடியாக அருகிலுள்ள கால்நடை மருத்துவர் (Veterinary Doctor) அல்லது கால்நடை மருத்துவமனையை அணுகவும் (அவசர உதவி: 1962). "
                    "2) பாதிக்கப்பட்ட மாடு/ஆட்டைத் தனியாகப் பிரித்து சுத்தமான குடிநீர் மற்றும் நிழல் வசதி அளிக்கவும்."
                ),
                en=(
                    "For fever, loss of appetite, or disease symptoms in livestock, do not self-medicate:\n"
                    "1. Consult a qualified Veterinarian immediately (or call Animal Husbandry Helpline 1962).\n"
                    "2. Isolate the sick animal in a clean, shaded area with fresh drinking water until examined."
                ),
                lang_style=lang_style,
            )
        return _bilingual(
            ta=(
                "கால்நடை மற்றும் பண்ணை வளர்ப்பில் (பால் மாடு, ஆடு, கோழி, மீன்) வெற்றி பெற: "
                "1) சுத்தமான காற்றோட்டமான கொட்டகை மற்றும் கொசு/உண்ணி கட்டுப்பாடு அவசியம். "
                "2) பசுந்தீவனம், உலர் தீவனம், தாது உப்புக் கலவை மற்றும் சுத்தமான குடிநீர் வழங்கவும். "
                "3) குறிப்பிட்ட கால இடைவெளியில் குடற்புழு நீக்கம் மற்றும் தடுப்பூசி போட கால்நடை மருத்துவரை அணுகவும்."
            ),
            en=(
                "For healthy dairy, goat, poultry, or fishery management:\n"
                "1. Keep housing clean, dry, and well-ventilated.\n"
                "2. Balance green fodder, dry fodder, mineral mixture, and clean drinking water.\n"
                "3. Follow timely deworming and vaccination schedules through a qualified veterinarian."
            ),
            lang_style=lang_style,
        )

    # 2. Land / Crop selection questions ("I have 2 acres of land. What crop should I cultivate?" / "Enna payir potta...")
    if any(k in lowered for k in [
        "what crop", "which crop", "acres", "acre", "cultivate", "grow on my land",
        "enna payir", "என்ன பயிர்", "ஏக்கர்", "எது பயிரிட", "profit",
    ]):
        return _bilingual(
            ta=(
                f"{district.title()} பகுதியில் எந்தப் பயிர் சிறந்தது என்பதைச் சரியாகச் சொல்ல, இந்த 4 தகவல்கள் தேவை:\n"
                "1) உங்கள் மண் வகை (செம்மண் / கரிசல் / மணற்பாங்கான மண்)\n"
                "2) நீர் வசதி (போர்வெல் / சொட்டு நீர் / கிணறு / மானாவாரி)\n"
                "3) பயிரிட உள்ள பருவம்\n"
                "4) குறுகிய காலப் பயிர் (காய்கறிகள்/உளுந்து) வேண்டுமா அல்லது நீண்ட காலப் பயிரா?\n"
                "பொதுவாக: நீர் வசதி இருந்தால் தக்காளி, சின்ன வெங்காயம், வாழை, மஞ்சள் நன்கு வளரும்; மானாவாரி என்றால் சிறுதானியங்கள், நிலக்கடலை, உளுந்து பாதுகாப்பான தேர்வாகும். லாபம் சந்தை விலையைப் பொறுத்து மாறுபடும்."
            ),
            en=(
                f"To recommend the right crop for {district.title()}, please share 4 details:\n"
                "1. Soil type (red loam, black soil, or sandy loam)\n"
                "2. Water availability (drip/borewell, canal, or rainfed)\n"
                "3. Target planting month/season\n"
                "4. Short-duration (3-4 months) vs long-duration crop preference\n"
                "General options: With irrigation—tomato, small onion, banana, or pulses; for rainfed land—millets, groundnut, or blackgram. Note: Market returns vary by season and cannot be guaranteed."
            ),
            tanglish_hint="Unga nilathuku sariyana payir solla: 1) Mann vagai (semman/karisal), 2) Thanni vasadhi (drip/borewell/rainfed), 3) Season sollunga.",
            lang_style=lang_style,
        )

    # 3. Plant symptoms / Yellow leaves / Spots / Not growing / Pests
    if any(k in lowered for k in [
        "yellow", "spot", "spots", "curl", "wilt", "rot", "pest", "worm", "insect", "whitefly", "fungus",
        "not growing", "stunted", "dying", "leaf", "leaves", "root", "stem", "fruit",
        "மஞ்சள்", "புள்ளி", "பூச்சி", "புழு", "வளர", "இலை", "கருகல்", "வாடல்", "valarala", "poochi", "manjal",
    ]):
        if crop_meta:
            if any(k in lowered for k in ["yellow", "மஞ்சள்", "manjal"]):
                cause_ta = crop_meta["yellow_leaf_ta"]
                cause_en = crop_meta["yellow_leaf_en"]
            else:
                cause_ta = (
                    f"{crop_ta} பயிரில் வளர்ச்சி குறைவு அல்லது இலை/தண்டு பாதிப்புக்கு மண் ஈரப்பதம் (அதிக நீர் அல்லது வறட்சி), "
                    "ஊட்டச்சத்து குறைபாடு (NPK / நுண்ணூட்டம்), சாறு உறிஞ்சும் பூச்சிகள் அல்லது வேர் அழுகல் காரணமாக இருக்கலாம்."
                )
                cause_en = (
                    f"Poor growth or leaf/stem symptoms in {crop_en} can result from soil moisture stress (over-watering or drought), "
                    "nutrient deficiency, sucking pests, or fungal/root infection."
                )
            return _bilingual(
                ta=(
                    f"{cause_ta}\n"
                    "இப்போது செய்ய வேண்டியவை:\n"
                    "1) பாதிக்கப்பட்ட செடியின் வயது, இலைகளின் அடிப்பகுதியில் பூச்சி உள்ளதா, மற்றும் மண் அதிக ஈரமாக உள்ளதா எனச் சரிபார்க்கவும்.\n"
                    "2) அதிக நீர் தேங்காமல் வடிகால் சரிசெய்யவும்; பாதிக்கப்பட்ட இலைகளை அகற்றி அழிக்கவும்.\n"
                    "3) முதற்கட்டப் பாதுகாப்பாக வேப்பெண்ணெய் (3% Neem oil) அல்லது மஞ்சள் ஒட்டும் பொறி பயன்படுத்தலாம்.\n"
                    "4) அறிகுறி உறுதி செய்யப் புகைப்படம் அனுப்புங்கள் அல்லது தீவிரப் பாதிப்புக்கு அருகிலுள்ள வேளாண் அலுவலர் / KVK மையத்தை அணுகவும்."
                ),
                en=(
                    f"{cause_en}\n"
                    "Practical next steps (symptoms alone cannot confirm a single disease):\n"
                    "1. Check plant age, moisture at the root zone, and undersides of leaves for whiteflies/aphids.\n"
                    "2. Remove heavily affected leaves and ensure good field drainage.\n"
                    "3. You can share a clear close-up photo of the affected leaf here for visual check.\n"
                    "4. For severe spread or before spraying chemical fungicides/pesticides, consult your local Agricultural Officer or KVK."
                ),
                tanglish_hint=f"{crop_ta} ilai/chedi prachanai sari seiya: 1) Chedi vayasu & ilai adiyil poochi irukka nu paarunga, 2) Thanni thengama pathukonga, 3) Photo anupunga.",
                lang_style=lang_style,
            )

        return _bilingual(
            ta=(
                "உங்கள் பயிரில் உள்ள பாதிப்பைச் சரியாகக் கண்டறிய தயவுசெய்து இந்தத் தகவல்களைப் பகிருங்கள்:\n"
                "1) எந்தப் பயிர் மற்றும் செடியின் வயது என்ன?\n"
                "2) அறிகுறி பழைய கீழ் இலைகளில் உள்ளதா அல்லது புதிய மேல் குருத்தில் உள்ளதா?\n"
                "3) முடிந்தால் பாதிக்கப்பட்ட இலையின் தெளிவான புகைப்படத்தை WhatsApp-ல் அனுப்புங்கள்."
            ),
            en=(
                "To diagnose the plant problem accurately without guessing, please share:\n"
                "1. Which crop is this and how old are the plants?\n"
                "2. Are the symptoms on older lower leaves or new upper shoots?\n"
                "3. If on WhatsApp, send a clear close-up photo of the leaf/stem."
            ),
            lang_style=lang_style,
        )

    # 4. Fertilizers & Soil Management
    if any(k in lowered for k in [
        "fertilizer", "urea", "dap", "potash", "npk", "manure", "compost", "vermicompost", "soil", "ph", "nutrient",
        "உரம்", "மண்", "மண்புழு", "uramm", "uram", "mann",
    ]):
        return _bilingual(
            ta=(
                f"{crop_ta} பயிருக்கு உரம் மற்றும் மண் மேலாண்மை:\n"
                "1) துல்லியமான ரசாயன உர அளவை மண் பரிசோதனை (Soil Health Card) மற்றும் பயிரின் வயது/வளர்ச்சி நிலை பார்த்து மட்டுமே முடிவு செய்ய வேண்டும்.\n"
                "2) மண் வளத்தை அதிகரிக்க தொழுவுரம், மண்புழு உரம், பசுந்தாள் உரம் மற்றும் உயிர் உரங்கள் (Azospirillum, Phosphobacteria) பயன்படுத்துவது மிகச் சிறந்தது.\n"
                "3) உங்கள் பயிரின் தற்போதைய வயது (நாட்கள்) மற்றும் மண் பரிசோதனை விவரம் இருந்தால் பகிருங்கள் — TNAU பரிந்துரைப்படி வழிகாட்டுகிறேன்."
            ),
            en=(
                f"Safe fertilizer & soil guidance for {crop_en}:\n"
                "1. Exact NPK doses depend on crop stage, variety, and soil nutrient status—avoid guessing high urea doses, which attract pests.\n"
                "2. Prioritize a Soil Health Card test and build soil organic matter using compost, vermicompost, green manure, and biofertilizers (Azospirillum/Phosphobacteria).\n"
                "3. Share your crop's age (days after planting) and soil type for tailored TNAU-aligned stage advice."
            ),
            tanglish_hint=f"{crop_ta}-ku sariyana uram podurathuku munnaadi chedi vayasu (days) sollunga; Mann parisotanai (Soil Test) & compost/biofertilizer romba mukkiyam.",
            lang_style=lang_style,
        )

    # 5. Irrigation & Water Management
    if any(k in lowered for k in [
        "irrigat", "drip", "sprinkler", "water", "drought", "borewell", "rainwater",
        "தண்ணீர்", "பாசனம்", "சொட்டு", "வறட்சி", "thanni", "paasanam",
    ]):
        return _bilingual(
            ta=(
                f"{crop_ta} நீர் மேலாண்மை ஆலோசனை:\n"
                "1) சொட்டு நீர் பாசனம் (Drip Irrigation) மூலம் 40-50% தண்ணீரைச் சேமித்து, களை வளர்ச்சியைக் குறைக்கலாம்.\n"
                "2) வெயில் காலத்தில் காலை 6-9 மணி அல்லது மாலை 4-6 மணிக்குப் பாசனம் செய்வது நீர் ஆவியாவதைத் தடுக்கும்.\n"
                "3) காய்ந்த இலை, வைக்கோல் அல்லது பிளாஸ்டிக் மூடாக்கு (Mulching) போட்டு மண் ஈரப்பதத்தைத் தக்க வைக்கவும்."
            ),
            en=(
                f"Irrigation & water-saving guidance for {crop_en}:\n"
                "1. Drip irrigation saves 40-50% water and improves fertilizer efficiency via fertigation.\n"
                "2. Water in early morning or late evening to reduce evaporation loss.\n"
                "3. Use organic crop-residue mulching to conserve soil moisture during dry spells."
            ),
            lang_style=lang_style,
        )

    # 6. Modern Agri Tech (Drones, IoT, Polyhouse, Hydroponics, Organic/Natural farming)
    if any(k in lowered for k in [
        "drone", "iot", "sensor", "polyhouse", "greenhouse", "hydroponic", "precision", "organic farming", "natural farming",
        "ட்ரோன்", "பசுமைக்குடில்", "இயற்கை விவசாயம்",
    ]):
        return _bilingual(
            ta=(
                "நவீன வேளாண் தொழில்நுட்பங்கள்:\n"
                "1) வேளாண் ட்ரோன்கள் (Agri Drones): குறைந்த நேரத்தில், குறைந்த தண்ணீரில் சீராக உரம்/நுண்ணூட்டம் தெளிக்க உதவும் (TN வேளாண் பொறியியல் துறை/FPO மூலம் வாடகைக்குப் பெறலாம்).\n"
                "2) மண் ஈரப்பத சென்சார் & தானியங்கி சொட்டு நீர் பாசனம்: தேவைப்படும்போது மட்டும் நீர் பாய்ச்ச உதவும்.\n"
                "3) பசுமைக்குடில் (Polyhouse) மற்றும் இயற்கை விவசாயம் (பஞ்சகவ்யா, ஜீவாமிர்தம்) அதிக மதிப்புடைய காய்கறிகளுக்குப் பயனளிக்கும்."
            ),
            en=(
                "Modern agricultural technologies for small and medium farms:\n"
                "1. Agri Drones: Uniform foliar/micronutrient spraying with less water and labor (check custom hiring via FPOs or TN Agri Engineering Dept).\n"
                "2. Soil moisture sensors & automated drip valves: Prevent both drought stress and over-watering.\n"
                "3. Protected cultivation (Polyhouse/Shade net) and natural/organic inputs (Panchagavya, Jeevamrutham) for high-value crops."
            ),
            lang_style=lang_style,
        )

    # 7. Agri Business, Storage, FPOs, Budgeting
    if any(k in lowered for k in [
        "storage", "cold storage", "fpo", "budget", "cost", "loan", "sell", "transport", "value add", "processing",
        "சேமிப்பு", "குளிர்பதன", "செலவு", "விற்பனை",
    ]):
        return _bilingual(
            ta=(
                "வேளாண் வணிகம் மற்றும் அறுவடைப் பின் மேலாண்மை:\n"
                "1) அறுவடை செய்த விளைபொருட்களைத் தரம் பிரித்து (Grading) உழவர் சந்தை அல்லது FPO (உழவர் உற்பத்தியாளர் நிறுவனம்) மூலம் விற்பனை செய்தால் இடைத்தரகர் செலவு குறையும்.\n"
                "2) விலை குறைவாக இருக்கும்போது அருகிலுள்ள ஒழுங்குமுறை விற்பனைக் கூட (Regulated Market) கிடங்குகள் / குளிர்பதனக் கிடங்கில் சேமித்துப் பொருட்கடனும் (Pledge loan) பெறலாம்.\n"
                "3) சாகுபடி செலவு மதிப்பீடு என்பது விதை, உரம், கூலி ஆகியவற்றைப் பொறுத்து மாவட்டத்திற்கு மாவட்டம் மாறுபடும்."
            ),
            en=(
                "Agri-business, storage & marketing guidance:\n"
                "1. Grade produce before sale and market through Farmer Producer Organizations (FPOs) or Uzhavar Sandhai to reduce middleman margins.\n"
                "2. Use Tamil Nadu Regulated Market godowns / cold storage and pledge loans when prices dip at harvest.\n"
                "3. Cost estimates vary by district, labor rates, and input choices—track seed, fertilizer, irrigation, and harvest costs separately."
            ),
            lang_style=lang_style,
        )

    # 8. Specific crop cultivation / general crop mention ("I am cultivating tomatoes", "Sugarcane cultivation", etc.)
    if crop_meta:
        return _bilingual(
            ta=(
                f"{crop_ta} சாகுபடி குறிப்பு: {crop_meta['cultivation_ta']}\n"
                f"உங்கள் {crop_ta} பயிரில் இலை மாற்றம், உரம், நீர் மேலாண்மை அல்லது இன்றைய விலை பற்றி எதைத் தெரிந்து கொள்ள விரும்புகிறீர்கள்?"
            ),
            en=(
                f"{crop_en} cultivation guidance: {crop_meta['cultivation_en']}\n"
                f"What specific help do you need for your {crop_en} crop today (plant symptoms, fertilizer stage, irrigation, or market prices)?"
            ),
            lang_style=lang_style,
        )

    # 9. Follow-up phrases like "what should I do?", "tell me more" without explicit crop
    if any(k in lowered for k in ["what should i do", "what to do", "enna pannanum", "epdi", "how", "more details", "என்ன செய்ய"]):
        return _bilingual(
            ta="உங்கள் கேள்விக்குச் சரியான ஆலோசனை தர, எந்தப் பயிர் மற்றும் என்ன பிரச்சனை (அல்லது மாவட்டம்) என்பதைக் குறிப்பிடுங்கள்.",
            en="To give you the exact next steps, please tell me which crop, district, or farming issue you are asking about.",
            lang_style=lang_style,
        )

    # 10. Default helpful scope + polite guidance (never pretend expertise on unrelated topics)
    return _bilingual(
        ta=(
            "வணக்கம்! நான் உங்கள் தமிழ்நாடு வேளாண் உதவி மைய AI ஆலோசகர்.\n"
            "பயிர் சாகுபடி, மஞ்சள் இலை/பூச்சி நோய்கள் (புகைப்படம் அனுப்பலாம்), உரம் & மண் வளம், சொட்டு நீர் பாசனம், "
            "இன்றைய வானிலை, மார்க்கெட் விலை, PM-KISAN / PMFBY / KCC திட்டங்கள் மற்றும் கால்நடை பராமரிப்பு குறித்துத் தமிழ், English அல்லது Tanglish-ல் கேட்கலாம்.\n"
            "தயவுசெய்து உங்கள் பயிர் அல்லது கேள்வியைச் சற்றுத் தெளிவாகக் கூறுங்கள்."
        ),
        en=(
            "Vanakkam! I am your Tamil Nadu Agricultural Assistant.\n"
            "Ask me in Tamil, English, or Tanglish about:\n"
            "• Crop cultivation, seeds & seasonal selection\n"
            "• Plant diseases, yellow leaves & pests (or send a plant photo)\n"
            "• Fertilizers, soil testing & irrigation\n"
            "• Live weather, market prices & government schemes (PM-KISAN, PMFBY, KCC)\n"
            "• Dairy/goat/poultry & agri-business guidance\n"
            "Please share your crop and specific question so I can help."
        ),
        lang_style=lang_style,
    )
