"""All 38 Tamil Nadu Districts -> Bilingual Villages/Blocks -> Markets mapping."""

from typing import Any


def _v(en: str, ta: str) -> dict[str, str]:
    return {"en": en, "ta": ta}


DISTRICTS_CATALOG: list[dict[str, Any]] = [
    {
        "key": "ariyalur", "name_en": "Ariyalur", "name_ta": "அரியலூர்",
        "villages": [_v("Ariyalur", "அரியலூர்"), _v("Sendurai", "செந்துறை"), _v("Jayankondam", "ஜெயங்கொண்டம்"), _v("Udayarpalayam", "உடையார்பாளையம்"), _v("Andimadam", "ஆண்டிமடம்")],
        "markets": [{"id": "ariyalur_reg", "name_en": "Ariyalur Regulated Market", "name_ta": "அரியலூர் ஒழுங்குமுறை சந்தை", "slug": "tiruchirappalli"}],
    },
    {
        "key": "chengalpattu", "name_en": "Chengalpattu", "name_ta": "செங்கல்பட்டு",
        "villages": [_v("Chengalpattu", "செங்கல்பட்டு"), _v("Madurantakam", "மதுராந்தகம்"), _v("Tambaram", "தாம்பரம்"), _v("Thiruporur", "திருப்போரூர்"), _v("Cheyyur", "செய்யூர்")],
        "markets": [{"id": "chengalpattu_reg", "name_en": "Chengalpattu Market", "name_ta": "செங்கல்பட்டு சந்தை", "slug": "chennai"}],
    },
    {
        "key": "chennai", "name_en": "Chennai", "name_ta": "சென்னை",
        "villages": [_v("Koyambedu", "கோயம்பேடு"), _v("Madhavaram", "மாதவரம்"), _v("Thiruvottiyur", "திருவொற்றியூர்"), _v("Ambattur", "அம்பத்தூர்"), _v("Sholinganallur", "சோழிங்கநல்லூர்")],
        "markets": [{"id": "koyambedu", "name_en": "Koyambedu Wholesale Market", "name_ta": "கோயம்பேடு மொத்த சந்தை", "slug": "koyambedu"}, {"id": "madhavaram", "name_en": "Madhavaram Market", "name_ta": "மாதவரம் சந்தை", "slug": "chennai"}],
    },
    {
        "key": "coimbatore", "name_en": "Coimbatore", "name_ta": "கோயம்புத்தூர்",
        "villages": [_v("Pollachi", "பொள்ளாச்சி"), _v("Sulur", "சூலூர்"), _v("Kinathukadavu", "கிணத்துக்கடவு"), _v("Mettupalayam", "மேட்டுப்பாளையம்"), _v("Annur", "அன்னூர்"), _v("Thondamuthur", "தொண்டாமுத்தூர்")],
        "markets": [{"id": "coimbatore_mgr", "name_en": "MGR Wholesale Market", "name_ta": "எம்.ஜி.ஆர் மொத்த சந்தை", "slug": "coimbatore"}, {"id": "coimbatore_uzhavar", "name_en": "Coimbatore Uzhavar Sandhai", "name_ta": "கோவை உழவர் சந்தை", "slug": "coimbatore"}],
    },
    {
        "key": "cuddalore", "name_en": "Cuddalore", "name_ta": "கடலூர்",
        "villages": [_v("Chidambaram", "சிதம்பரம்"), _v("Panruti", "பண்ருட்டி"), _v("Vriddhachalam", "விருத்தாசலம்"), _v("Neyveli", "நெய்வேலி"), _v("Kurinjipadi", "குறிஞ்சிப்பாடி")],
        "markets": [{"id": "panruti_reg", "name_en": "Panruti Cashew & Veg Market", "name_ta": "பண்ருட்டி சந்தை", "slug": "tamilnadu"}],
    },
    {
        "key": "dharmapuri", "name_en": "Dharmapuri", "name_ta": "தருமபுரி",
        "villages": [_v("Harur", "அரூர்"), _v("Palacode", "பாலக்கோடு"), _v("Pennagaram", "பென்னாகரம்"), _v("Pappireddipatti", "பாப்பிரெட்டிப்பட்டி"), _v("Karimangalam", "காரிமங்கலம்")],
        "markets": [{"id": "dharmapuri_reg", "name_en": "Dharmapuri Market", "name_ta": "தருமபுரி சந்தை", "slug": "dharmapuri"}],
    },
    {
        "key": "dindigul", "name_en": "Dindigul", "name_ta": "திண்டுக்கல்",
        "villages": [_v("Oddanchatram", "ஒட்டன்சத்திரம்"), _v("Nilakottai", "நிலக்கோட்டை"), _v("Palani", "பழனி"), _v("Natham", "நத்தம்"), _v("Batlagundu", "வத்தலகுண்டு"), _v("Vedasandur", "வேடசந்தூர்")],
        "markets": [{"id": "oddanchatram", "name_en": "Oddanchatram Market", "name_ta": "ஒட்டன்சத்திரம் மார்க்கெட்", "slug": "dindigul"}],
    },
    {
        "key": "erode", "name_en": "Erode", "name_ta": "ஈரோடு",
        "villages": [_v("Gobichettipalayam", "கோபிச்செட்டிபாளையம்"), _v("Bhavani", "பவானி"), _v("Sathyamangalam", "சத்தியமங்கலம்"), _v("Perundurai", "பெருந்துறை"), _v("Kodumudi", "கொடுமுடி")],
        "markets": [{"id": "erode_reg", "name_en": "Erode Turmeric & Veg Market", "name_ta": "ஈரோடு சந்தை", "slug": "erode"}],
    },
    {
        "key": "kallakurichi", "name_en": "Kallakurichi", "name_ta": "கள்ளக்குறிச்சி",
        "villages": [_v("Kallakurichi", "கள்ளக்குறிச்சி"), _v("Sankarapuram", "சங்கராபுரம்"), _v("Chinnasalem", "சின்னசேலம்"), _v("Ulundurpet", "உளுந்தூர்பேட்டை"), _v("Tirukoilur", "திருக்கோவிலூர்")],
        "markets": [{"id": "kallakurichi_reg", "name_en": "Kallakurichi Regulated Market", "name_ta": "கள்ளக்குறிச்சி சந்தை", "slug": "tamilnadu"}],
    },
    {
        "key": "kanchipuram", "name_en": "Kanchipuram", "name_ta": "காஞ்சிபுரம்",
        "villages": [_v("Uthiramerur", "உத்திரமேரூர்"), _v("Sriperumbudur", "ஸ்ரீபெரும்புதூர்"), _v("Walajabad", "வாலாஜாபாத்"), _v("Kundrathur", "குன்றத்தூர்")],
        "markets": [{"id": "kanchipuram_reg", "name_en": "Kanchipuram Regulated Market", "name_ta": "காஞ்சிபுரம் சந்தை", "slug": "chennai"}],
    },
    {
        "key": "kanyakumari", "name_en": "Kanyakumari", "name_ta": "கன்னியாகுமரி",
        "villages": [_v("Nagercoil", "நாகர்கோவில்"), _v("Marthandam", "மார்த்தாண்டம்"), _v("Thuckalay", "தக்கலை"), _v("Colachel", "குளச்சல்"), _v("Agastheeswaram", "அகஸ்தீஸ்வரம்")],
        "markets": [{"id": "vadasery", "name_en": "Vadasery Market (Nagercoil)", "name_ta": "வடசேரி சந்தை", "slug": "tirunelveli"}],
    },
    {
        "key": "karur", "name_en": "Karur", "name_ta": "கரூர்",
        "villages": [_v("Kulithalai", "குளித்தலை"), _v("Aravakurichi", "அரவக்குறிச்சி"), _v("Krishnarayapuram", "கிருஷ்ணராயபுரம்"), _v("Pugalur", "புகளூர்")],
        "markets": [{"id": "karur_uzhavar", "name_en": "Karur Uzhavar Sandhai", "name_ta": "கரூர் உழவர் சந்தை", "slug": "tiruchirappalli"}],
    },
    {
        "key": "krishnagiri", "name_en": "Krishnagiri", "name_ta": "கிருஷ்ணகிரி",
        "villages": [_v("Hosur", "ஓசூர்"), _v("Pochampalli", "போச்சம்பள்ளி"), _v("Denkanikottai", "தென்கனிக்கோட்டை"), _v("Bargur", "பர்கூர்"), _v("Uthangarai", "ஊத்தங்கரை")],
        "markets": [{"id": "hosur_reg", "name_en": "Hosur Vegetable Market", "name_ta": "ஓசூர் காய்கறி சந்தை", "slug": "hosur"}],
    },
    {
        "key": "madurai", "name_en": "Madurai", "name_ta": "மதுரை",
        "villages": [_v("Keelavalavu", "கீழவளவு"), _v("Melur", "மேலூர்"), _v("Alanganallur", "அலங்காநல்லூர்"), _v("Vadipatti", "வாடிப்பட்டி"), _v("Usilampatti", "உசிலம்பட்டி"), _v("Vellalur", "வெள்ளலூர்"), _v("Thirumangalam", "திருமங்கலம்")],
        "markets": [{"id": "madurai_mattuthavani", "name_en": "Mattuthavani Market", "name_ta": "மாட்டுத்தாவணி சந்தை", "slug": "madurai"}, {"id": "madurai_paravai", "name_en": "Paravai Wholesale Market", "name_ta": "பரவாய் மொத்த சந்தை", "slug": "madurai"}],
    },
    {
        "key": "mayiladuthurai", "name_en": "Mayiladuthurai", "name_ta": "மயிலாடுதுறை",
        "villages": [_v("Sirkazhi", "சீர்காழி"), _v("Kuthalam", "குத்தாலம்"), _v("Tharangambadi", "தரங்கம்பாடி"), _v("Sembanarkoil", "செம்பனார்கோவில்")],
        "markets": [{"id": "mayiladuthurai_reg", "name_en": "Mayiladuthurai Regulated Market", "name_ta": "மயிலாடுதுறை சந்தை", "slug": "thanjavur"}],
    },
    {
        "key": "nagapattinam", "name_en": "Nagapattinam", "name_ta": "நாகப்பட்டினம்",
        "villages": [_v("Kilvelur", "கீழ்வேளூர்"), _v("Thirukkuvalai", "திருக்குவளை"), _v("Vedaranyam", "வேதாரண்யம்"), _v("Thalainayar", "தலைஞாயிறு")],
        "markets": [{"id": "nagapattinam_reg", "name_en": "Nagapattinam Regulated Market", "name_ta": "நாகப்பட்டினம் சந்தை", "slug": "thanjavur"}],
    },
    {
        "key": "namakkal", "name_en": "Namakkal", "name_ta": "நாமக்கல்",
        "villages": [_v("Rasipuram", "ராசிபுரம்"), _v("Tiruchengode", "திருச்செங்கோடு"), _v("Paramathi Velur", "பரமத்தி வேலூர்"), _v("Kolli Hills", "கொல்லிமலை"), _v("Sendamangalam", "சேந்தமங்கலம்")],
        "markets": [{"id": "namakkal_reg", "name_en": "Namakkal Market", "name_ta": "நாமக்கல் சந்தை", "slug": "salem"}],
    },
    {
        "key": "nilgiris", "name_en": "Nilgiris", "name_ta": "நீலகிரி",
        "villages": [_v("Ooty", "ஊட்டி"), _v("Coonoor", "குன்னூர்"), _v("Kotagiri", "கோத்தகிரி"), _v("Gudalur", "கூடலூர்"), _v("Kundah", "குந்தா")],
        "markets": [{"id": "ooty_mkt", "name_en": "Ooty Municipal Market", "name_ta": "ஊட்டி சந்தை", "slug": "coimbatore"}],
    },
    {
        "key": "perambalur", "name_en": "Perambalur", "name_ta": "பெரம்பலூர்",
        "villages": [_v("Kunnam", "குன்னம்"), _v("Veppanthattai", "வேப்பந்தட்டை"), _v("Alathur", "ஆலத்தூர்"), _v("Veppur", "வேப்பூர்")],
        "markets": [{"id": "perambalur_reg", "name_en": "Perambalur Onion & Maize Market", "name_ta": "பெரம்பலூர் சந்தை", "slug": "tiruchirappalli"}],
    },
    {
        "key": "pudukkottai", "name_en": "Pudukkottai", "name_ta": "புதுக்கோட்டை",
        "villages": [_v("Aranthangi", "அறந்தாங்கி"), _v("Alangudi", "ஆலங்குடி"), _v("Iluppur", "இலுப்பூர்"), _v("Gandarvakottai", "கந்தர்வக்கோட்டை"), _v("Thirumayam", "திருமயம்")],
        "markets": [{"id": "pudukkottai_reg", "name_en": "Pudukkottai Regulated Market", "name_ta": "புதுக்கோட்டை சந்தை", "slug": "tiruchirappalli"}],
    },
    {
        "key": "ramanathapuram", "name_en": "Ramanathapuram", "name_ta": "ராமநாதபுரம்",
        "villages": [_v("Paramakudi", "பரமக்குடி"), _v("Mudukulathur", "முதுகுளத்தூர்"), _v("Kamuthi", "கமுதி"), _v("Rameswaram", "ராமேஸ்வரம்"), _v("Kadaladi", "கடலாடி")],
        "markets": [{"id": "ramnad_chilli", "name_en": "Ramanathapuram Chilli Market", "name_ta": "ராமநாதபுரம் மிளகாய் சந்தை", "slug": "madurai"}],
    },
    {
        "key": "ranipet", "name_en": "Ranipet", "name_ta": "ராணிப்பேட்டை",
        "villages": [_v("Arakkonam", "அரக்கோணம்"), _v("Walajapet", "வாலாஜாபேட்டை"), _v("Arcot", "ஆற்காடு"), _v("Sholinghur", "சோளிங்கர்")],
        "markets": [{"id": "ranipet_reg", "name_en": "Ranipet Regulated Market", "name_ta": "ராணிப்பேட்டை சந்தை", "slug": "vellore"}],
    },
    {
        "key": "salem", "name_en": "Salem", "name_ta": "சேலம்",
        "villages": [_v("Attur", "ஆத்தூர்"), _v("Omalur", "ஓமலூர்"), _v("Mettur", "மேட்டூர்"), _v("Edappadi", "எடப்பாடி"), _v("Sankari", "சங்ககிரி"), _v("Vazhapadi", "வாழப்பாடி")],
        "markets": [{"id": "salem_leebazaar", "name_en": "Salem Leigh Bazaar Market", "name_ta": "சேலம் லீ பஜார் சந்தை", "slug": "salem"}],
    },
    {
        "key": "sivaganga", "name_en": "Sivaganga", "name_ta": "சிவகங்கை",
        "villages": [_v("Karaikudi", "காரைக்குடி"), _v("Devakottai", "தேவகோட்டை"), _v("Manamadurai", "மானாமதுரை"), _v("Ilayangudi", "இளையான்குடி"), _v("Tiruppuvanam", "திருப்புவனம்")],
        "markets": [{"id": "karaikudi_reg", "name_en": "Karaikudi Market", "name_ta": "காரைக்குடி சந்தை", "slug": "madurai"}],
    },
    {
        "key": "tenkasi", "name_en": "Tenkasi", "name_ta": "தென்காசி",
        "villages": [_v("Alangulam", "ஆலங்குளம்"), _v("Sankarankovil", "சங்கரன்கோவில்"), _v("Shencottai", "செங்கோட்டை"), _v("Kadayanallur", "கடையநல்லூர்"), _v("Pavoorchatram", "பாவூர்சத்திரம்")],
        "markets": [{"id": "pavoorchatram", "name_en": "Pavoorchatram Market", "name_ta": "பாவூர்சத்திரம் சந்தை", "slug": "tenkasi"}],
    },
    {
        "key": "thanjavur", "name_en": "Thanjavur", "name_ta": "தஞ்சாவூர்",
        "villages": [_v("Pappanadu", "பாப்பாநாடு"), _v("Orathanadu", "ஒரத்தநாடு"), _v("Kumbakonam", "கும்பகோணம்"), _v("Pattukkottai", "பட்டுக்கோட்டை"), _v("Thiruvaiyaru", "திருவையாறு"), _v("Peravurani", "பேராவூரணி")],
        "markets": [{"id": "thanjavur_reg", "name_en": "Thanjavur Regulated Market", "name_ta": "தஞ்சாவூர் ஒழுங்குமுறை சந்தை", "slug": "thanjavur"}],
    },
    {
        "key": "theni", "name_en": "Theni", "name_ta": "தேனி",
        "villages": [_v("Bodinayakanur", "போடிநாயக்கனூர்"), _v("Periyakulam", "பெரியகுளம்"), _v("Uthamapalayam", "உத்தமபாளையம்"), _v("Cumbum", "கம்பம்"), _v("Andipatti", "ஆண்டிபட்டி")],
        "markets": [{"id": "theni_reg", "name_en": "Theni Cardamom & Veg Market", "name_ta": "தேனி சந்தை", "slug": "theni"}],
    },
    {
        "key": "thoothukudi", "name_en": "Thoothukudi", "name_ta": "தூத்துக்குடி",
        "villages": [_v("Kovilpatti", "கோவில்பட்டி"), _v("Tiruchendur", "திருச்செந்தூர்"), _v("Srivaikuntam", "ஸ்ரீவைகுண்டம்"), _v("Ottapidaram", "ஓட்டப்பிடாரம்"), _v("Vilathikulam", "விளாத்திகுளம்")],
        "markets": [{"id": "thoothukudi_reg", "name_en": "Thoothukudi Market", "name_ta": "தூத்துக்குடி சந்தை", "slug": "thoothukudi"}],
    },
    {
        "key": "tiruchirappalli", "name_en": "Tiruchirappalli", "name_ta": "திருச்சி",
        "villages": [_v("Manapparai", "மணப்பாறை"), _v("Lalgudi", "லால்குடி"), _v("Musiri", "முசிறி"), _v("Thuraiyur", "துறையூர்"), _v("Srirangam", "ஸ்ரீரங்கம்")],
        "markets": [{"id": "trichy_gandhi", "name_en": "Trichy Gandhi Market", "name_ta": "திருச்சி காந்தி மார்க்கெட்", "slug": "tiruchirappalli"}],
    },
    {
        "key": "tirunelveli", "name_en": "Tirunelveli", "name_ta": "திருநெல்வேலி",
        "villages": [_v("Ambasamudram", "அம்பாசமுத்திரம்"), _v("Nanguneri", "நாங்குநேரி"), _v("Valliyoor", "வள்ளியூர்"), _v("Cheranmahadevi", "சேரன்மகாதேவி"), _v("Tisayanvilai", "திசையன்விளை")],
        "markets": [{"id": "tirunelveli_reg", "name_en": "Tirunelveli Nainarkulam", "name_ta": "நயினார்குளம் சந்தை", "slug": "tirunelveli"}],
    },
    {
        "key": "tirupattur", "name_en": "Tirupattur", "name_ta": "திருப்பத்தூர்",
        "villages": [_v("Vaniyambadi", "வாணியம்பாடி"), _v("Ambur", "ஆம்பூர்"), _v("Natrampalli", "நாட்டறம்பள்ளி"), _v("Jolarpet", "ஜோலார்பேட்டை")],
        "markets": [{"id": "tirupattur_reg", "name_en": "Tirupattur Regulated Market", "name_ta": "திருப்பத்தூர் சந்தை", "slug": "vellore"}],
    },
    {
        "key": "tiruppur", "name_en": "Tiruppur", "name_ta": "திருப்பூர்",
        "villages": [_v("Udumalaipettai", "உடுமலைப்பேட்டை"), _v("Dharapuram", "தாராபுரம்"), _v("Avinashi", "அவிநாசி"), _v("Kangeyam", "காங்கேயம்"), _v("Palladam", "பல்லடம்")],
        "markets": [{"id": "tiruppur_reg", "name_en": "Tiruppur Market", "name_ta": "திருப்பூர் சந்தை", "slug": "tiruppur"}],
    },
    {
        "key": "tiruvallur", "name_en": "Tiruvallur", "name_ta": "திருவள்ளூர்",
        "villages": [_v("Nemam", "நேமம்"), _v("Poonamallee", "பூந்தமல்லி"), _v("Gummidipoondi", "கும்மிடிப்பூண்டி"), _v("Avadi", "ஆவடி"), _v("Tiruttani", "திருத்தணி"), _v("Ponneri", "பொன்னேரி")],
        "markets": [{"id": "tiruvallur_reg", "name_en": "Tiruvallur Regulated Market", "name_ta": "திருவள்ளூர் ஒழுங்குமுறை சந்தை", "slug": "chennai"}],
    },
    {
        "key": "tiruvannamalai", "name_en": "Tiruvannamalai", "name_ta": "திருவண்ணாமலை",
        "villages": [_v("Arani", "ஆரணி"), _v("Cheyyar", "செய்யாறு"), _v("Polur", "போளூர்"), _v("Vandavasi", "வந்தவாசி"), _v("Chengam", "செங்கம்")],
        "markets": [{"id": "tv_malai_reg", "name_en": "Tiruvannamalai Market", "name_ta": "திருவண்ணாமலை சந்தை", "slug": "tamilnadu"}],
    },
    {
        "key": "tiruvarur", "name_en": "Tiruvarur", "name_ta": "திருவாரூர்",
        "villages": [_v("Mannargudi", "மன்னார்குடி"), _v("Nannilam", "நன்னிலம்"), _v("Thiruthuraipoondi", "திருத்துறைப்பூண்டி"), _v("Needamangalam", "நீடாமங்கலம்")],
        "markets": [{"id": "tiruvarur_reg", "name_en": "Tiruvarur Regulated Market", "name_ta": "திருவாரூர் சந்தை", "slug": "thanjavur"}],
    },
    {
        "key": "vellore", "name_en": "Vellore", "name_ta": "வேலூர்",
        "villages": [_v("Gudiyatham", "குடியாத்தம்"), _v("Katpadi", "காட்பாடி"), _v("Anaicut", "அணைக்கட்டு"), _v("Pernambut", "பேர்ணாம்பட்டு")],
        "markets": [{"id": "vellore_netaji", "name_en": "Vellore Netaji Market", "name_ta": "வேலூர் நேதாஜி மார்க்கெட்", "slug": "vellore"}],
    },
    {
        "key": "viluppuram", "name_en": "Viluppuram", "name_ta": "விழுப்புரம்",
        "villages": [_v("Tindivanam", "திண்டிவனம்"), _v("Gingee", "செஞ்சி"), _v("Vikravandi", "விக்கிரவாண்டி"), _v("Vanur", "வானூர்"), _v("Marakkanam", "மரக்காணம்")],
        "markets": [{"id": "viluppuram_reg", "name_en": "Viluppuram Regulated Market", "name_ta": "விழுப்புரம் சந்தை", "slug": "tamilnadu"}],
    },
    {
        "key": "virudhunagar", "name_en": "Virudhunagar", "name_ta": "விருதுநகர்",
        "villages": [_v("Sivakasi", "சிவகாசி"), _v("Rajapalayam", "ராஜபாளையம்"), _v("Srivilliputhur", "ஸ்ரீவில்லிபுத்தூர்"), _v("Aruppukkottai", "அருப்புக்கோட்டை"), _v("Sattur", "சாத்தூர்")],
        "markets": [{"id": "virudhunagar_reg", "name_en": "Virudhunagar Regulated Market", "name_ta": "விருதுநகர் சந்தை", "slug": "madurai"}],
    },
]

MARKET_CROPS: list[dict[str, str]] = [
    {"key": "tomato", "name_en": "Tomato", "name_ta": "தக்காளி"},
    {"key": "onion", "name_en": "Onion", "name_ta": "வெங்காயம்"},
    {"key": "paddy", "name_en": "Paddy", "name_ta": "நெல்"},
    {"key": "brinjal", "name_en": "Brinjal", "name_ta": "கத்தரிக்காய்"},
    {"key": "chilli", "name_en": "Green Chilli", "name_ta": "பச்சை மிளகாய்"},
    {"key": "banana", "name_en": "Banana", "name_ta": "வாழை"},
    {"key": "groundnut", "name_en": "Groundnut", "name_ta": "நிலக்கடலை"},
    {"key": "coconut", "name_en": "Coconut", "name_ta": "தேங்காய்"},
    {"key": "potato", "name_en": "Potato", "name_ta": "உருளைக்கிழங்கு"},
    {"key": "turmeric", "name_en": "Turmeric", "name_ta": "மஞ்சள்"},
]


def get_district_by_key(key: str) -> dict[str, Any] | None:
    return next((d for d in DISTRICTS_CATALOG if d["key"] == key), None)
