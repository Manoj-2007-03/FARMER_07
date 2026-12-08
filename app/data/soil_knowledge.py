"""Verified Soil Intelligence database (Alluvial, Black, Red, Laterite, Sandy, Clay, Loamy, Saline, Alkaline)."""

from typing import Any

SOIL_PROFILES: dict[str, dict[str, Any]] = {
    "alluvial": {
        "aliases": ["alluvial", "வண்டல்"],
        "name_en": "Alluvial Soil",
        "name_ta": "வண்டல் மண் (Alluvial Soil)",
        "ph_range": "6.5 – 8.0",
        "suitable_crops": "Paddy, Sugarcane, Banana, Wheat, Maize, Pulses, Vegetables",
        "properties": "Deep, fertile river-deposited silt/loam with good moisture retention and potash/lime.",
        "management_ta": "வண்டல் மண்ணில் கரிம உரம் மற்றும் பசுந்தாள் உரம் இட்டு, தழைச்சத்து சமநிலையைப் பராமரிக்கவும். வயல் வடிகால் அவசியம்.",
        "management_en": "Maintain organic carbon with green manure and compost; ensure drainage during heavy monsoon rains.",
    },
    "black": {
        "aliases": ["black soil", "black cotton", "karisal", "கரிசல்"],
        "name_en": "Black Cotton Soil (Vertisol)",
        "name_ta": "கரிசல் மண் (Black Cotton Soil)",
        "ph_range": "7.5 – 8.5",
        "suitable_crops": "Cotton, Sorghum, Millets, Chickpea, Red gram, Soybean, Sunflower, Chilli, Onion",
        "properties": "High clay content, swells when wet, cracks when dry, retains moisture well for rainfed crops.",
        "management_ta": "கரிசல் மண்ணில் நீர் தேங்காமல் பராமரிக்க அகலப் பாத்தி/சால் அமைக்கவும். ஜிப்சம் மற்றும் தொழுவுரம் மண் அமைப்பை மேம்படுத்தும்.",
        "management_en": "Use broad-bed furrows to prevent waterlogging; apply FYM/compost and gypsum (based on soil test) to improve aeration.",
    },
    "red": {
        "aliases": ["red soil", "red loam", "semman", "செம்மண்"],
        "name_en": "Red Soil / Red Loam",
        "name_ta": "செம்மண் (Red Soil)",
        "ph_range": "5.5 – 7.0",
        "suitable_crops": "Groundnut, Tomato, Onion, Millets, Pulses, Mango, Coconut, Papaya, Tapioca",
        "properties": "Well-drained, porous, iron-rich, often low in nitrogen, phosphorus, and organic carbon.",
        "management_ta": "செம்மண்ணில் நீர்ப்பிடிப்பை அதிகரிக்க தொழுவுரம், மண்புழு உரம் மற்றும் சொட்டு நீர் பாசனம் மிகவும் பயனுள்ளதாக இருக்கும்.",
        "management_en": "Add compost/FYM and use drip irrigation with mulching to boost water retention and build organic matter.",
    },
    "laterite": {
        "aliases": ["laterite", "செம்புறை"],
        "name_en": "Laterite Soil",
        "name_ta": "செம்புறை மண் (Laterite Soil)",
        "ph_range": "4.8 – 6.2 (Acidic)",
        "suitable_crops": "Coconut, Mango, Cashew, Banana, Pineapple, Tapioca, Pepper",
        "properties": "Porous, acidic, leached of lime and silica; responds well to organic matter and liming.",
        "management_ta": "அமிலத்தன்மையைக் குறைக்க மண் பரிசோதனைப்படி சுண்ணாம்பு (Lime) மற்றும் கரிம உரம் இடவும்.",
        "management_en": "Apply agricultural lime based on soil pH test along with generous FYM/compost and split fertilizer doses.",
    },
    "sandy": {
        "aliases": ["sandy", "manal", "மணல்"],
        "name_en": "Sandy Soil",
        "name_ta": "மணற்பாங்கான மண் (Sandy Soil)",
        "ph_range": "6.0 – 7.5",
        "suitable_crops": "Groundnut, Watermelon, Coconut, Sesame, Millets, Carrot, Radish",
        "properties": "Fast drainage, low water and nutrient retention, warms quickly.",
        "management_ta": "மணல் மண்ணில் அதிக தடவை குறைந்த அளவு சொட்டு நீர் பாசனம் மற்றும் அதிக தொழுவுரம்/களிமண் கலவை இடுவது சிறந்தது.",
        "management_en": "Use frequent light irrigation (drip), organic mulching, and compost/vermicompost to prevent nutrient leaching.",
    },
    "clay": {
        "aliases": ["clay", "kaliman", "களிமண்"],
        "name_en": "Clay Soil",
        "name_ta": "களிமண் (Clay Soil)",
        "ph_range": "6.5 – 8.0",
        "suitable_crops": "Paddy, Sugarcane, Cotton, Wheat (with drainage)",
        "properties": "Very fine particles, high water retention, slow drainage, compacts easily if worked wet.",
        "management_ta": "களிமண்ணை இளக்க மண்புழு உரம், தொழுவுரம், பசுந்தாள் உரம் மற்றும் உயரப் பாத்திகள் அமைத்து வடிகால் மேம்படுத்தவும்.",
        "management_en": "Incorporate coarse organic matter/compost, avoid tilling when overly wet, and create raised beds/drainage channels.",
    },
    "loamy": {
        "aliases": ["loam", "loamy"],
        "name_en": "Loamy Soil",
        "name_ta": "வண்டல் கலந்த செம்மண் (Loamy Soil)",
        "ph_range": "6.0 – 7.5",
        "suitable_crops": "Tomato, Onion, Vegetables, Banana, Paddy, Maize, Pulses, Fruits",
        "properties": "Balanced mix of sand, silt, and clay; ideal aeration, drainage, and nutrient holding.",
        "management_ta": "வளமான மண்ணில் தொடர்ந்து பயிர் சுழற்சி மற்றும் கரிம உரம் இட்டு மண் உயிர்ச்சத்தைப் பாதுகாக்கவும்.",
        "management_en": "Maintain fertility with crop rotation, biofertilizers, and annual organic compost additions.",
    },
    "saline": {
        "aliases": ["saline", "உவர்"],
        "name_en": "Saline Soil",
        "name_ta": "உவர் மண் (Saline Soil)",
        "ph_range": "7.5 – 8.5 (EC > 4 dS/m)",
        "suitable_crops": "Salt-tolerant Paddy varieties, Barley, Cotton, Sugarbeet, Coconut (with management)",
        "properties": "Excess soluble salts restrict root water uptake.",
        "management_ta": "நல்ல நீரால் வயலைக் கழுவி (Leaching) வடிகால் அமைக்கவும். பசுந்தாள் உரம் (தக்கைப்பூண்டு) இடுவது உவர் தன்மையைக் குறைக்கும்.",
        "management_en": "Leach excess salts with good-quality irrigation water + subsurface/open drainage, and incorporate daincha green manure.",
    },
    "alkaline": {
        "aliases": ["alkaline", "sodic", "kalari", "களர்"],
        "name_en": "Alkaline / Sodic Soil",
        "name_ta": "களர் மண் (Alkaline/Sodic Soil)",
        "ph_range": "> 8.5",
        "suitable_crops": "Tolerant Paddy, Dhaincha, Karnal grass (after reclamation)",
        "properties": "High exchangeable sodium, poor infiltration, crusting, micronutrient (Zn, Fe) lockup.",
        "management_ta": "மண் பரிசோதனை அடிப்படையில் ஜிப்சம் (Gypsum) இட்டு, தண்ணீர் தேக்கி வடிகால் செய்து தக்கைப்பூண்டு மடக்கி உழவும்.",
        "management_en": "Reclaim using soil-test-based gypsum, green manuring (Dhaincha), and proper drainage before planting.",
    },
}


def answer_soil_question(text: str, active_soil: str | None = None) -> dict[str, str] | None:
    """Answer soil types, pH, fertility, low nitrogen, and clay/saline improvement questions."""
    lowered = text.lower()
    if not any(k in lowered for k in [
        "soil", "ph", "nitrogen", "clay", "sandy", "alluvial", "laterite", "saline", "alkaline",
        "black cotton", "karisal", "semman", "fertility", "organic carbon", "மண்", "உவர்", "களர்",
    ]):
        return None

    # Check specific soil type mentioned or in farmer profile
    matched_soil = None
    for key, s in SOIL_PROFILES.items():
        if any(a in lowered for a in s["aliases"]):
            matched_soil = s
            break
    if not matched_soil and active_soil:
        for key, s in SOIL_PROFILES.items():
            if key in active_soil.lower():
                matched_soil = s
                break

    if "low nitrogen" in lowered or "nitrogen" in lowered:
        return {
            "reply_ta": (
                "மண்ணில் தழைச்சத்து (Nitrogen) குறைவாக இருந்தால்:\n"
                "1. பசுந்தாள் உரம் (சணப்பை / தக்கைப்பூண்டு) பயிரிட்டு மடக்கி உழவும்.\n"
                "2. உளுந்து, பாசிப்பயறு போன்ற பயறு வகைகளைப் பயிர் சுழற்சியில் சேர்க்கவும்.\n"
                "3. ரைசோபியம் / அசோஸ்பைரில்லம் உயிர் உரங்கள் மற்றும் நன்கு மக்கிய தொழுவுரம் இடவும்.\n"
                "4. மண் பரிசோதனை (Soil Health Card) அளவின்படியே யூரியா போன்ற உரங்களைப் பிரித்து இடவும்."
            ),
            "reply_en": (
                "To correct low soil Nitrogen safely:\n"
                "1. Grow and incorporate green manure crops (Dhaincha / Sunhemp) before planting.\n"
                "2. Include nitrogen-fixing pulses (Blackgram/Greengram) in crop rotation.\n"
                "3. Apply well-decomposed FYM/compost with Azospirillum or Rhizobium biofertilizers.\n"
                "4. Apply split nitrogen doses strictly per your Soil Health Card test—never guess excess urea."
            ),
        }

    if "ph" in lowered and "tomato" in lowered:
        return {
            "reply_ta": (
                "தக்காளி சாகுபடிக்கு ஏற்ற மண் pH: *6.0 முதல் 7.0* வரை (லேசான அமிலம் முதல் நடுநிலை).\n"
                "• pH 5.5-க்கு கீழ் இருந்தால் மண் பரிசோதனைப்படி சுண்ணாம்பு இடவும்; 8.0-க்கு மேல் இருந்தால் ஜிப்சம் + தொழுவுரம் உதவும்."
            ),
            "reply_en": (
                "Ideal soil pH for Tomato cultivation is *6.0 to 7.0* (slightly acidic to neutral).\n"
                "• Below 5.5 reduces calcium/phosphorus uptake (blossom-end rot risk); above 8.0 locks micronutrients. Test soil before adding lime or gypsum."
            ),
        }

    if matched_soil:
        return {
            "reply_ta": (
                f"*{matched_soil['name_ta']}*\n"
                f"• ஏற்ற மண் pH: {matched_soil['ph_range']}\n"
                f"• ஏற்ற பயிர்கள்: {matched_soil['suitable_crops']}\n"
                f"• மேலாண்மை: {matched_soil['management_ta']}"
            ),
            "reply_en": (
                f"*{matched_soil['name_en']}*\n"
                f"• Typical Soil pH: {matched_soil['ph_range']}\n"
                f"• Properties: {matched_soil['properties']}\n"
                f"• Suitable Crops: {matched_soil['suitable_crops']}\n"
                f"• Soil Management: {matched_soil['management_en']}\n"
                "• Note: Always verify exact NPK/pH via a Soil Health Card test rather than assuming from district alone."
            ),
        }

    return {
        "reply_ta": (
            "மண் வளம் மற்றும் pH மேலாண்மை:\n"
            "1. உங்கள் மாவட்டத்தின் அடிப்படையில் மட்டும் மண் வகையைக் கணிக்காமல், அருகிலுள்ள வேளாண் மையத்தில் மண் பரிசோதனை (Soil Health Card) செய்யுங்கள்.\n"
            "2. கரிம கார்பனை (Organic Carbon) உயர்த்த தொழுவுரம், மண்புழு உரம், பசுந்தாள் உரம் மற்றும் உயிர் உரங்கள் இடவும்."
        ),
        "reply_en": (
            "Soil Fertility & Health Guidance:\n"
            "1. Never assume soil nutrients from district name alone—get a Soil Health Card test (checks pH, EC, Organic Carbon, N, P, K, Zn, B, Fe).\n"
            "2. Build organic carbon using compost, vermicompost, green manure, and biofertilizers.\n"
            "3. Share your soil type (Alluvial, Black, Red, Clay, Sandy, Saline, Alkaline) and crop for tailored advice."
        ),
    }
