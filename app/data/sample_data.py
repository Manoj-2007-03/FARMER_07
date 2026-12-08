"""Sample Tamil Nadu agricultural data for Stage 1 Core Demo.

Note: As documented in Section 11 of the project report, live partner feeds
are represented by clearly labelled sample data for the Stage 1 prototype.
"""

WEATHER_DATA = {
    "madurai": {
        "district_ta": "மதுரை",
        "district_en": "Madurai",
        "today_ta": "இன்று வானம் மேகமூட்டத்துடன் இருக்கும் (32°C). நாளை மதியம் கனமழைக்கு வாய்ப்புள்ளது.",
        "today_en": "Partly cloudy today (32°C). Heavy rain expected tomorrow afternoon.",
        "action_ta": "பயிர் அறுவடைக்குத் தயாராக இருந்தால் இன்றே அறுவடை செய்து, அறுவடை செய்த தானியங்களைப் பாதுகாப்பாக மூடி வைக்கவும். நாளை மருந்து தெளிப்பதைத் தவிர்க்கவும்.",
        "action_en": "If your crop is ready, harvest today and cover the harvested produce. Delay spraying tomorrow.",
        "alert_level": "HIGH",
    },
    "thanjavur": {
        "district_ta": "தஞ்சாவூர்",
        "district_en": "Thanjavur",
        "today_ta": "இன்று மிதமான வெயில் (31°C). அடுத்த 3 நாட்களுக்கு மழை வாய்ப்பு குறைவு.",
        "today_en": "Mild sunshine today (31°C). Low chance of rain for the next 3 days.",
        "action_ta": "நெல் பயிருக்கு உரம் இடுவதற்கும் களை எடுப்பதற்கும் இது சிறந்த நேரம்.",
        "action_en": "Good window for top-dressing fertilizer and weeding in paddy fields.",
        "alert_level": "NORMAL",
    },
    "coimbatore": {
        "district_ta": "கோயம்புத்தூர்",
        "district_en": "Coimbatore",
        "today_ta": "இன்று மாலை இடியுடன் கூடிய மழை மற்றும் பலத்த காற்று (28°C).",
        "today_en": "Thunderstorms with gusty winds expected this evening (28°C).",
        "action_ta": "வாழை மற்றும் காய்கறிப் பயிர்களுக்கு முட்டுக் கொடுக்கவும். வயலில் நீர் தேங்காமல் வடிகால் வசதி செய்யவும்.",
        "action_en": "Provide propping support for banana plants and clear field drainage channels.",
        "alert_level": "MEDIUM",
    },
    "salem": {
        "district_ta": "சேலம்",
        "district_en": "Salem",
        "today_ta": "இன்று வறண்ட வானிலை (34°C), காற்றின் ஈரப்பதம் 45%.",
        "today_en": "Dry weather today (34°C), humidity 45%.",
        "action_ta": "காலை அல்லது மாலை வேளையில் சொட்டு நீர் பாசனம் மூலம் தண்ணீர் பாய்ச்சவும்.",
        "action_en": "Irrigate via drip in the early morning or evening to reduce evaporation.",
        "alert_level": "NORMAL",
    },
    "trichy": {
        "district_ta": "திருச்சி",
        "district_en": "Trichy",
        "today_ta": "இன்று லேசான மழைக்கு வாய்ப்பு (30°C). நாளை முதல் வெயில் அதிகரிக்கும்.",
        "today_en": "Light rain likely today (30°C). Sunny conditions from tomorrow.",
        "action_ta": "இன்று பூச்சி மருந்து தெளிக்க வேண்டாம்; நாளை காலை தெளிக்கலாம்.",
        "action_en": "Avoid pesticide spraying today; resume tomorrow morning.",
        "alert_level": "MEDIUM",
    },
    "chennai": {
        "district_ta": "சென்னை",
        "district_en": "Chennai",
        "today_ta": "இன்று கடலோரப் பகுதிகளில் பலத்த காற்று மற்றும் மழைக்கு வாய்ப்பு (30°C).",
        "today_en": "Coastal winds and moderate rain expected today (30°C).",
        "action_ta": "காய்கறிப் பந்தல்களைப் பாதுகாப்பாகக் கட்டவும்.",
        "action_en": "Secure vegetable trellises and shade nets.",
        "alert_level": "MEDIUM",
    },
}

MARKET_PRICES = {
    "tomato": {
        "crop_ta": "தக்காளி",
        "crop_en": "Tomato",
        "unit": "kg",
        "markets": [
            {"market_ta": "ஒட்டன்சத்திரம் மார்க்கெட்", "market_en": "Oddanchatram Mandi", "price": 38, "trend": "+12%"},
            {"market_ta": "மதுரை மாட்டுத்தாவணி", "market_en": "Madurai Mattuthavani", "price": 34, "trend": "+6%"},
            {"market_ta": "கோயம்புத்தூர் உழவர் சந்தை", "market_en": "Coimbatore Uzhavar Sandhai", "price": 36, "trend": "+8%"},
        ],
    },
    "paddy": {
        "crop_ta": "நெல்",
        "crop_en": "Paddy",
        "unit": "kg",
        "markets": [
            {"market_ta": "தஞ்சாவூர் நேரடி கொள்முதல் நிலையம்", "market_en": "Thanjavur DPC (MSP)", "price": 24, "trend": "Stable"},
            {"market_ta": "திருச்சி மார்க்கெட்", "market_en": "Trichy Mandi", "price": 23, "trend": "+2%"},
            {"market_ta": "மதுரை மார்க்கெட்", "market_en": "Madurai Mandi", "price": 22, "trend": "Stable"},
        ],
    },
    "onion": {
        "crop_ta": "வெங்காயம் (சின்ன வெங்காயம்)",
        "crop_en": "Small Onion",
        "unit": "kg",
        "markets": [
            {"market_ta": "திண்டுக்கல் மார்க்கெட்", "market_en": "Dindigul Mandi", "price": 62, "trend": "+15%"},
            {"market_ta": "திருச்சி காந்தி மார்க்கெட்", "market_en": "Trichy Gandhi Market", "price": 58, "trend": "+9%"},
            {"market_ta": "சேலம் மார்க்கெட்", "market_en": "Salem Mandi", "price": 55, "trend": "+4%"},
        ],
    },
    "banana": {
        "crop_ta": "வாழை (பூவன்)",
        "crop_en": "Banana (Poovan)",
        "unit": "kg",
        "markets": [
            {"market_ta": "திருச்சி வாழை மண்டி", "market_en": "Trichy Banana Mandi", "price": 42, "trend": "+7%"},
            {"market_ta": "ஈரோடு மார்க்கெட்", "market_en": "Erode Mandi", "price": 40, "trend": "+5%"},
            {"market_ta": "மதுரை மார்க்கெட்", "market_en": "Madurai Mandi", "price": 38, "trend": "Stable"},
        ],
    },
    "turmeric": {
        "crop_ta": "மஞ்சள்",
        "crop_en": "Turmeric",
        "unit": "kg",
        "markets": [
            {"market_ta": "ஈரோடு மஞ்சள் மார்க்கெட்", "market_en": "Erode Turmeric Mandi", "price": 148, "trend": "+11%"},
            {"market_ta": "சேலம் மார்க்கெட்", "market_en": "Salem Mandi", "price": 142, "trend": "+6%"},
        ],
    },
}

GOVERNMENT_SCHEMES = {
    "pm_kisan": {
        "name_ta": "பிஎம்-கிசான் சம்மான் நிதி (PM-KISAN)",
        "name_en": "PM-KISAN Samman Nidhi",
        "benefit_ta": "தகுதியுள்ள விவசாயிகளுக்கு ஆண்டுக்கு ₹6,000 (4 மாதத்திற்கு ஒருமுறை ₹2,000 வீதம் 3 தவணைகளில் நேரடியாக வங்கிக் கணக்கில் செலுத்தப்படும்).",
        "benefit_en": "₹6,000 per year for eligible landholding farmers, paid directly to bank account in 3 installments of ₹2,000 every 4 months.",
        "eligibility_ta": "சொந்த நிலம் வைத்திருக்கும் சிறு மற்றும் குறு விவசாயிகள் (பட்டா/சிட்டா உள்ளவர்கள்).",
        "eligibility_en": "Landholding farmer families with cultivable land records (Patta/Chitta).",
        "how_to_apply_ta": "அருகிலுள்ள இ-சேவை மையம் (CSC) அல்லது pmkisan.gov.in இணையதளம் மூலம் ஆதார் எண், வங்கிக் கணக்கு மற்றும் பட்டா நகலுடன் விண்ணப்பிக்கலாம். e-KYC கட்டாயம்.",
        "how_to_apply_en": "Apply at your nearest e-Sevai (CSC) center or pmkisan.gov.in with Aadhaar, bank passbook, and land Patta. e-KYC is mandatory.",
    },
    "pmfby": {
        "name_ta": "பிரதமர் பயிர் காப்பீட்டுத் திட்டம் (PMFBY)",
        "name_en": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "benefit_ta": "வெள்ளம், வறட்சி அல்லது புயலால் பயிர் சேதம் ஏற்பட்டால் காப்பீட்டு இழப்பீடு கிடைக்கும். விவசாயிகள் காரீப் பயிருக்கு 2%, ரபி பயிருக்கு 1.5% மட்டுமே பிரிமியம் செலுத்தினால் போதும்.",
        "benefit_en": "Crop loss insurance against flood, drought, or storm. Farmers pay only 2% premium for Kharif and 1.5% for Rabi crops.",
        "eligibility_ta": "பயிர் கடன் பெற்ற மற்றும் பெறாத அனைத்து விவசாயிகளும் (குத்தகை விவசாயிகள் உட்பட).",
        "eligibility_en": "All farmers including tenant farmers growing notified crops.",
        "how_to_apply_ta": "தொடக்க வேளாண்மை கூட்டுறவு கடன் சங்கம், வங்கி அல்லது இ-சேவை மையத்தில் விண்ணப்பிக்கலாம்.",
        "how_to_apply_en": "Enroll via your Primary Agricultural Cooperative Society (PACS), bank, or e-Sevai center before the cut-off date.",
    },
    "kcc": {
        "name_ta": "கிசான் கிரெடிட் கார்டு (Kisan Credit Card - KCC)",
        "name_en": "Kisan Credit Card (KCC)",
        "benefit_ta": "விதை, உரம், சாகுபடி செலவு மற்றும் கால்நடை/மீன்வளர்ப்பு தேவைகளுக்குக் குறைந்த வட்டியில் (சரியான நேரத்தில் திருப்பிச் செலுத்தினால் சுமார் 4% வட்டிச் சலுகையுடன்) பயிர்க்கடன் கிடைக்கும்.",
        "benefit_en": "Timely low-interest institutional crop and allied-activity working capital loan (effective ~4% interest with prompt repayment under interest subvention; terms depend on bank sanction).",
        "eligibility_ta": "சொந்த நிலம் உள்ள விவசாயிகள், குத்தகை விவசாயிகள் மற்றும் கால்நடை/மீன்வளர்ப்பு விவசாயிகள்.",
        "eligibility_en": "Owner cultivators, tenant/oral lessees, and eligible dairy/poultry/fisheries farmers (subject to bank KYC and verification).",
        "how_to_apply_ta": "அருகிலுள்ள தேசியமயமாக்கப்பட்ட வங்கி, கூட்டுறவு கடன் சங்கம் அல்லது இ-சேவை மையத்தில் ஆதார், பட்டா/சிட்டா, பயிர் விவரம் மற்றும் புகைப்படத்துடன் விண்ணப்பிக்கலாம்.",
        "how_to_apply_en": "Apply at your nearest bank branch or Cooperative Society (PACS) with Aadhaar, land/lease records (Patta/Chitta), and passport photo.",
    },
    "drip_subsidy": {
        "name_ta": "நுண்ணீர் பாசன மானியத் திட்டம் (PMKSY - சொட்டு நீர்/தெளிப்பு நீர்)",
        "name_en": "Micro-Irrigation Subsidy (PMKSY - Per Drop More Crop)",
        "benefit_ta": "சிறு மற்றும் குறு விவசாயிகளுக்குச் சொட்டு நீர் / தெளிப்பு நீர் பாசனம் அமைக்க அரசு விதிமுறைப்படி மானியம் (தமிழ்நாட்டில் தகுதி அடிப்படையில் 100% வரை; பிற விவசாயிகளுக்கு 75% வரை) வழங்கப்படுகிறது.",
        "benefit_en": "Subsidy for installing drip/sprinkler irrigation (in Tamil Nadu, typically up to 100% for eligible small/marginal farmers and up to 75% for others, subject to official norms and fund availability).",
        "eligibility_ta": "சொந்த நிலம் மற்றும் நீர் ஆதாரம் (கிணறு/போர்வெல்) உள்ள தமிழ்நாடு விவசாயிகள்.",
        "eligibility_en": "Tamil Nadu farmers with cultivable land records and an active irrigation source (borewell/well).",
        "how_to_apply_ta": "உழவன் (Uzhavan) செயலி, tnhorticulture.tn.gov.in இணையதளம் அல்லது வட்டார தோட்டக்கலை / வேளாண்மை அலுவலகத்தில் பட்டா, சிட்டா, அடங்கல் மற்றும் ஆதார் நகலுடன் பதிவு செய்யலாம்.",
        "how_to_apply_en": "Register on the Uzhavan app, tnhorticulture.tn.gov.in, or your block Horticulture/Agriculture office with Patta, Chitta, Adangal, and Aadhaar.",
    },
}

PLANT_DISEASE_PROFILES = [
    {
        "keywords": ["early", "blight", "spot", "tomato", "brown", "ring", "leaf"],
        "crop_name": "Tomato (தக்காளி)",
        "disease_name": "Early Blight (இலைப்புள்ளி நோய் - Alternaria solani)",
        "confidence": "92%",
        "advice_ta": (
            "கண்டறியப்பட்ட நோய்: தக்காளி இலைப்புள்ளி நோய் (Early Blight). "
            "சிகிச்சை: 1) பாதிக்கப்பட்ட கீழ் இலைகளை அகற்றி அழிக்கவும். "
            "2) மேன்கோசெப் (Mancozeb 2.5 கிராம்/லிட்டர்) அல்லது காப்பர் ஆக்ஸிகுளோரைடு (2.5 கிராம்/லிட்டர்) நீரில் கலந்து காலை அல்லது மாலை வேளையில் தெளிக்கவும். "
            "3) இலைகளில் ஈரம் தேங்காதவாறு சொட்டு நீர் பாசனம் செய்யவும். "
            "குறிப்பு: 3 நாட்களுக்குப் பிறகு பயிர் முன்னேற்றம் குறித்து மீண்டும் கேட்போம்."
        ),
        "advice_en": (
            "Detected: Tomato Early Blight (Alternaria solani). "
            "Treatment: 1) Remove and destroy heavily infected lower leaves. "
            "2) Spray Mancozeb (2.5 g/L) or Copper Oxychloride (2.5 g/L) in early morning or evening. "
            "3) Avoid overhead watering. Follow-up check scheduled in 3 days."
        ),
    },
    {
        "keywords": ["blast", "paddy", "rice", "yellow", "streak", "rust"],
        "crop_name": "Paddy / Rice (நெல்)",
        "disease_name": "Rice Blast (நெல் குலை நோய் - Magnaporthe oryzae)",
        "confidence": "89%",
        "advice_ta": (
            "கண்டறியப்பட்ட நோய்: நெல் குலை நோய் (Rice Blast). "
            "சிகிச்சை: 1) தழைச்சத்து (யூரியா) உரத்தைத் தற்காலிகமாகக் குறைக்கவும். "
            "2) டிரைசைக்ளோசோல் (Tricyclazole 75 WP - 0.6 கிராம்/லிட்டர்) தெளிக்கவும். "
            "3) வயல் வரப்புகளில் உள்ள களைகளை அகற்றவும்."
        ),
        "advice_en": (
            "Detected: Rice Blast (Magnaporthe oryzae). "
            "Treatment: 1) Reduce excess nitrogen/urea application temporarily. "
            "2) Spray Tricyclazole 75 WP (0.6 g/L). "
            "3) Keep bunds free of weeds."
        ),
    },
    {
        "keywords": ["wilt", "curl", "virus", "whitefly", "mosaic"],
        "crop_name": "Chilli / Brinjal (மிளகாய் / கத்தரி)",
        "disease_name": "Leaf Curl Virus (இலை சுருட்டல் நோய்)",
        "confidence": "87%",
        "advice_ta": (
            "கண்டறியப்பட்ட நோய்: இலை சுருட்டல் நோய் (வெள்ளை ஈ மூலம் பரவுகிறது). "
            "சிகிச்சை: 1) மஞ்சள் ஒட்டும் பொறி (Yellow Sticky Trap) ஏக்கருக்கு 5 இடங்களில் வைக்கவும். "
            "2) வேப்பெண்ணெய் (Neem Oil 3%) அல்லது இமிடாக்ளோப்ரிட் (0.5 மி.லி/லிட்டர்) தெளிக்கவும்."
        ),
        "advice_en": (
            "Detected: Leaf Curl Virus (transmitted by whiteflies). "
            "Treatment: 1) Install 5 Yellow Sticky Traps per acre. "
            "2) Spray Neem Oil 3% or Imidacloprid (0.5 ml/L) to control vectors."
        ),
    },
]
