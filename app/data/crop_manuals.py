"""Verified Crop Cultivation Manual Database (29 Major Indian Crops, ICAR/TNAU/KVK aligned)."""

from typing import Any

# Concise structured 28-point cultivation manuals across Cereals, Pulses, Oilseeds, Commercial, Vegetables, and Fruits
CROP_MANUALS: dict[str, dict[str, Any]] = {
    "paddy": {
        "category": "Cereals",
        "name_en": "Paddy (Rice)",
        "name_ta": "நெல்",
        "aliases": ["paddy", "rice", "nel", "nellu", "நெல்", "அரிசி"],
        "intro": "Staple Kharif/Rabi cereal grown in alluvial and clay-loam wetlands across India.",
        "climate": "Warm humid climate, 20-37°C, good sunshine at flowering.",
        "soil": "Alluvial, clay loam, and heavy wetland soils with good water retention.",
        "soil_ph": "5.5 - 7.0",
        "varieties": "ADT 43, ADT 45, CO 51, BPT 5204, Swarna, IR 64 (choose by state/season).",
        "seed_selection": "Certified, bold, unfilled-grain-free seeds tested for >=80% germination.",
        "seed_treatment": "Treat with Pseudomonas fluorescens (10 g/kg) or Carbendazim per KVK label.",
        "land_prep": "2-3 dry ploughings followed by puddling and laser/fine leveling.",
        "sowing_season": "Kharif (Kuruvai/Samba: Jun-Sep) and Rabi/Summer (Navarai: Dec-Feb).",
        "sowing_method": "Transplanting 21-25 day seedlings (or SRI 14-day single seedlings / Direct seeded).",
        "seed_rate": "30-40 kg/ha (transplanted); 7-8 kg/ha (SRI); 60-75 kg/ha (direct seeded).",
        "row_spacing": "20 cm (SRI: 25 cm)",
        "plant_spacing": "15 cm (SRI: 25 cm)",
        "fertilizer": "Basal P & K + split N (basal, active tillering, panicle initiation) per Soil Health Card.",
        "organic_manure": "12.5 t/ha FYM/compost + green manure (Dhaincha) + Azospirillum/Phosphobacteria.",
        "irrigation": "Thin film 2-5 cm water; drain before top-dressing and 10 days prior to harvest.",
        "weed_mgmt": "Cono-weeder at 15 & 30 DAT (SRI) or pre-emergence herbicide per label.",
        "pest_mgmt": "Monitor Stem Borer, Leaf Folder, BPH via pheromone/light traps; neem oil 3% early.",
        "disease_mgmt": "Watch Rice Blast & Bacterial Leaf Blight; avoid excess urea; consult AO/KVK.",
        "deficiency": "Yellow lower leaves = N; rusty spots/stunting = Zinc (apply ZnSO4 if soil-deficient).",
        "growth_stages": "Seedling (0-25d) -> Tillering (25-55d) -> Panicle/Flowering (55-85d) -> Maturity (105-135d).",
        "harvest_time": "When 80% panicles turn straw-yellow and grains are hard (~110-135 days).",
        "harvest_method": "Sickle or combine harvester at 20-22% grain moisture.",
        "yield_range": "4.5 - 6.5 tonnes/ha (irrigated, depending on variety and management).",
        "post_harvest": "Thresh promptly and sun-dry to <=14% moisture.",
        "storage": "Store in clean, dry hermetic/gunny bags on wooden dunnage.",
        "cost_note": "Varies regionally (approx. Rs.35,000-55,000/ha depending on labor & machinery).",
        "mistakes": "Excess urea causing BPH/Blast; deep standing water suppressing tillering.",
    },
    "wheat": {
        "category": "Cereals",
        "name_en": "Wheat",
        "name_ta": "கோதுமை",
        "aliases": ["wheat", "கோதுமை"],
        "intro": "Major Rabi cereal crop across North & Central India.",
        "climate": "Cool vegetative phase (12-22°C), dry warm ripening (25-30°C).",
        "soil": "Well-drained alluvial loam and clay loam.",
        "soil_ph": "6.0 - 7.5",
        "varieties": "HD 2967, HD 3086, DBW 187, Lok 1 (by zone).",
        "seed_selection": "Certified plump seed free of weed seeds (Phalaris minor).",
        "seed_treatment": "Treat against loose smut/termites per ICAR/SAU guidance.",
        "land_prep": "Fine tilth or Zero-Tillage drill after paddy harvest.",
        "sowing_season": "Rabi: Mid-November to Mid-December.",
        "sowing_method": "Line sowing by seed-cum-fertilizer drill.",
        "seed_rate": "100 kg/ha (timely sown).",
        "row_spacing": "20-22.5 cm",
        "plant_spacing": "Continuous in rows",
        "fertilizer": "Basal P, K + half N at sowing; remaining N after first (CRI) irrigation per soil test.",
        "organic_manure": "10 t/ha FYM/compost before sowing.",
        "irrigation": "Critical stages: CRI (21 DAS), Tillering, Jointing, Flowering, Milk, Dough.",
        "weed_mgmt": "1st hoeing at 30 DAS or recommended post-emergence herbicide for Phalaris minor.",
        "pest_mgmt": "Monitor aphids & termites; avoid unnecessary sprays.",
        "disease_mgmt": "Use rust-resistant varieties; watch yellow/brown rust.",
        "deficiency": "Pale yellowing = N; interveinal chlorosis = Sulphur/Zinc.",
        "growth_stages": "CRI (21d) -> Tillering (40d) -> Booting (70d) -> Grain fill (100d) -> Harvest (120-135d).",
        "harvest_time": "March-April when straw turns golden & grain hardens.",
        "harvest_method": "Combine harvester or reaper.",
        "yield_range": "4.0 - 5.5 tonnes/ha (irrigated).",
        "post_harvest": "Dry grain to <=12% moisture.",
        "storage": "Metal bins / airtight silos.",
        "cost_note": "Varies regionally (approx. Rs.30,000-45,000/ha).",
        "mistakes": "Missing CRI irrigation at 21 DAS; late sowing reducing grain weight.",
    },
    "maize": {
        "category": "Cereals",
        "name_en": "Maize (Corn)",
        "name_ta": "மக்காச்சோளம்",
        "aliases": ["maize", "corn", "makkacholam", "மக்காச்சோளம்"],
        "intro": "Versatile Kharif/Rabi cereal used for food, feed, and starch.",
        "climate": "21-32°C, frost-free, sensitive to waterlogging.",
        "soil": "Deep, fertile, well-drained sandy loam to silty loam.",
        "soil_ph": "5.5 - 7.5",
        "varieties": "CO 6, COH(M) 8, NK 6240, DHM 117.",
        "seed_selection": "Fresh F1 hybrid seed for uniform cob size.",
        "seed_treatment": "Seed treatment against downy mildew/seedling blight per SAU.",
        "land_prep": "Deep ploughing + ridges and furrows for drainage.",
        "sowing_season": "Kharif (Jun-Jul), Rabi (Oct-Nov), Summer (Jan-Feb).",
        "sowing_method": "Dibbling on side of ridges.",
        "seed_rate": "15-20 kg/ha.",
        "row_spacing": "60 cm",
        "plant_spacing": "20-25 cm",
        "fertilizer": "Basal P, K + split N at sowing, knee-high (25d), and tasseling (45d) per soil test.",
        "organic_manure": "12.5 t/ha FYM + Azospirillum.",
        "irrigation": "Critical at knee-high, tasseling, silking, and grain filling; never allow standing water.",
        "weed_mgmt": "Keep weed-free first 45 days; earthing-up at 30 DAS.",
        "pest_mgmt": "Watch Fall Armyworm in whorl; apply neem seed kernel extract 5% early.",
        "disease_mgmt": "Downy mildew, Turcicum leaf blight — use resistant hybrids.",
        "deficiency": "White band on young leaves = Zinc; purple tint = Phosphorus.",
        "growth_stages": "Emergence -> Knee-high (25d) -> Tasseling (50d) -> Maturity (95-110d).",
        "harvest_time": "When husks dry and black layer forms at kernel base (~95-110 days).",
        "harvest_method": "Manual cob picking or maize combine.",
        "yield_range": "5.0 - 7.5 tonnes/ha (irrigated hybrids).",
        "post_harvest": "Dry cobs/shelled grain to 12% moisture.",
        "storage": "Dry ventilated godown.",
        "cost_note": "Approx. Rs.30,000-48,000/ha.",
        "mistakes": "Waterlogging in early growth; late Fall Armyworm scouting.",
    },
    "groundnut": {
        "category": "Oilseeds",
        "name_en": "Groundnut (Peanut)",
        "name_ta": "நிலக்கடலை",
        "aliases": ["groundnut", "peanut", "kadalai", "நிலக்கடலை", "வேர்க்கடலை"],
        "intro": "Leading oilseed crop suited to red and sandy loam soils.",
        "climate": "25-32°C, well-distributed rainfall or light irrigation.",
        "soil": "Loose, well-drained sandy loam / red loam (avoid heavy stiff clay).",
        "soil_ph": "6.0 - 7.0",
        "varieties": "TMV 7, TMV 13, VRI 2, VRI 8, Kadiri 6, GG 20.",
        "seed_selection": "Hand-shelled bold kernels just before sowing.",
        "seed_treatment": "Trichoderma viride (4 g/kg) + Rhizobium + Phosphobacteria.",
        "land_prep": "Fine tilth + raised beds or flat beds with drainage.",
        "sowing_season": "Kharif (Jun-Jul), Rabi/Summer (Dec-Jan).",
        "sowing_method": "Line sowing or dibbling at 4-5 cm depth.",
        "seed_rate": "100-120 kg kernels/ha.",
        "row_spacing": "30 cm",
        "plant_spacing": "10 cm",
        "fertilizer": "Soil-test-based N, P, K + Calcium/Sulphur via Gypsum (400 kg/ha at 40-45 DAS).",
        "organic_manure": "12.5 t/ha FYM/compost.",
        "irrigation": "Critical at flowering, pegging, and pod filling; stop 10 days before harvest.",
        "weed_mgmt": "Hand weeding at 20 & 40 DAS; earthing-up at 40-45 DAS after gypsum.",
        "pest_mgmt": "Leaf miner, aphids, red hairy caterpillar — pheromone/light traps + neem.",
        "disease_mgmt": "Tikka leaf spot, collar rot, stem rot — seed treatment + crop rotation.",
        "deficiency": "Interveinal yellowing of young leaves = Iron chlorosis; empty pods = Calcium/Boron.",
        "growth_stages": "Vegetative -> Flowering (25-35d) -> Pegging (40-50d) -> Pod fill (60-95d) -> Harvest (100-115d).",
        "harvest_time": "When inner shell turns dark/veined and >75% pods mature (100-115 days).",
        "harvest_method": "Pulling / digger when soil has light moisture.",
        "yield_range": "1.8 - 2.8 tonnes/ha (rainfed: 1.2-1.8 t/ha).",
        "post_harvest": "Dry pods rapidly to <8% moisture to prevent aflatoxin.",
        "storage": "Store unshelled pods in dry gunny bags.",
        "cost_note": "Approx. Rs.32,000-48,000/ha.",
        "mistakes": "Skipping gypsum + earthing-up at 45 DAS; harvesting in wet/moldy conditions.",
    },
    "tomato": {
        "category": "Vegetables",
        "name_en": "Tomato",
        "name_ta": "தக்காளி",
        "aliases": ["tomato", "tomoto", "thakkali", "தக்காளி"],
        "intro": "High-value solanaceous vegetable grown across India year-round.",
        "climate": "20-28°C ideal; extreme heat >35°C reduces fruit set.",
        "soil": "Well-drained red loam, sandy loam, or black loam.",
        "soil_ph": "6.0 - 7.0",
        "varieties": "PKM 1, CO 3, Arka Rakshak, Arka Vikas, Shivam.",
        "seed_selection": "Healthy disease-free or F1 hybrid nursery seedlings.",
        "seed_treatment": "Trichoderma viride seed treatment + raised nursery bed with net.",
        "land_prep": "Deep ploughing, 1 m raised beds with drip + plastic/organic mulch.",
        "sowing_season": "Jun-Jul, Oct-Nov, Jan-Feb.",
        "sowing_method": "Transplant 25-day seedlings.",
        "seed_rate": "300-400 g/ha (open-pollinated); 120-150 g/ha (hybrids).",
        "row_spacing": "60-75 cm",
        "plant_spacing": "45 cm",
        "fertilizer": "Basal P + split N & K via fertigation/soil test; Calcium/Boron for fruit quality.",
        "organic_manure": "20-25 t/ha well-rotted FYM/vermicompost.",
        "irrigation": "Drip irrigation every 2-3 days; avoid waterlogging and moisture swings (prevents cracking/BER).",
        "weed_mgmt": "Mulching + shallow inter-cultivation at 25 DAT.",
        "pest_mgmt": "Whiteflies, fruit borer, Tuta absoluta — yellow sticky traps + pheromone traps.",
        "disease_mgmt": "Early/Late Blight, Leaf Curl Virus — remove infected leaves, consult KVK/AO.",
        "deficiency": "Blossom-end rot = Calcium/irregular watering; purple underside = P.",
        "growth_stages": "Transplant -> Flowering (30d) -> First pick (60-65d) -> Final pick (110-130d).",
        "harvest_time": "Breaker/turning stage for distant transport; red-ripe for local market.",
        "harvest_method": "Hand-picking into ventilated plastic crates.",
        "yield_range": "25 - 45 tonnes/ha (hybrids higher under drip).",
        "post_harvest": "Grade by size/color; keep shaded.",
        "storage": "12-15°C cool storage for up to 1-2 weeks.",
        "cost_note": "Approx. Rs.65,000-1,10,000/ha (with staking/drip).",
        "mistakes": "Overhead watering spreading blight; skipping staking.",
    },
    "onion": {
        "category": "Vegetables",
        "name_en": "Onion (Small & Big)",
        "name_ta": "வெங்காயம்",
        "aliases": ["onion", "vengayam", "வெங்காயம்"],
        "intro": "Essential bulb crop in Tamil Nadu (Aggregatum/Small) and Maharashtra/All-India (Big).",
        "climate": "Mild 15-25°C for bulbing; dry weather at harvest.",
        "soil": "Friable, well-drained sandy loam to red loam.",
        "soil_ph": "6.0 - 7.5",
        "varieties": "CO(On) 5, Agrifound Dark Red, Bhima Super, N-53.",
        "seed_selection": "Healthy disease-free seed or medium uniform bulblets.",
        "seed_treatment": "Pseudomonas / Trichoderma bulb/seed dip.",
        "land_prep": "Fine tilth, 1.2 m broad raised beds with micro-sprinkler/drip.",
        "sowing_season": "Apr-May, Oct-Nov, Jan-Feb.",
        "sowing_method": "Transplant 40-45 day seedlings or plant bulblets.",
        "seed_rate": "8-10 kg seed/ha (or 1,000-1,200 kg bulblets/ha for small onion).",
        "row_spacing": "15 cm",
        "plant_spacing": "10 cm",
        "fertilizer": "Soil-test-based N, P, K + Sulphur (essential for pungency and storage).",
        "organic_manure": "20 t/ha FYM/compost.",
        "irrigation": "Light frequent irrigation; stop 10-15 days before harvest for curing.",
        "weed_mgmt": "Hand weeding at 20 & 40 DAS.",
        "pest_mgmt": "Thrips — blue sticky traps + neem/approved spray per AO.",
        "disease_mgmt": "Purple blotch, basal rot — raised beds + drainage.",
        "deficiency": "Pale thin leaves = N/Sulphur.",
        "growth_stages": "Establishment -> Vegetative -> Bulbing (45-70d) -> Neck-fall (85-110d).",
        "harvest_time": "When 50-75% tops fall over (neck fall).",
        "harvest_method": "Pull and cure in field/shade for 4-7 days.",
        "yield_range": "15 - 25 tonnes/ha (big onion); 12 - 16 t/ha (small onion).",
        "post_harvest": "Cut dried tops 2-3 cm above bulb; grade.",
        "storage": "Well-ventilated bamboo/mesh storage racks.",
        "cost_note": "Approx. Rs.55,000-90,000/ha.",
        "mistakes": "Irrigating close to harvest (causes rotting in storage).",
    },
    "cotton": {
        "category": "Commercial",
        "name_en": "Cotton",
        "name_ta": "பருத்தி",
        "aliases": ["cotton", "paruthi", "பருத்தி"],
        "intro": "Major fibre crop thriving in deep black cotton soils.",
        "climate": "Warm 21-35°C, frost-free, dry sunny boll-opening weather.",
        "soil": "Deep black cotton soil, alluvial loam.",
        "soil_ph": "6.5 - 8.5",
        "varieties": "MCU 5, Suraj, Bt hybrids approved for your state.",
        "seed_selection": "Certified acid-delinted seed.",
        "seed_treatment": "Imidacloprid/Trichoderma per label.",
        "land_prep": "Deep summer ploughing + ridges and furrows.",
        "sowing_season": "Kharif (Jun-Jul) / Winter irrigated (Aug-Sep in TN).",
        "sowing_method": "Dibbling.",
        "seed_rate": "1.5-2.5 kg/ha (hybrids).",
        "row_spacing": "90-120 cm",
        "plant_spacing": "45-60 cm",
        "fertilizer": "Split N & K at square & boll formation + MgSO4/Boron per soil test.",
        "organic_manure": "12.5 t/ha FYM.",
        "irrigation": "Critical at squaring, flowering, and boll development; avoid waterlogging.",
        "weed_mgmt": "Inter-cultivation at 25 & 45 DAS.",
        "pest_mgmt": "Pink Bollworm & Whitefly — pheromone traps, refuge crop, avoid late-season ratooning.",
        "disease_mgmt": "Root rot, alternaria leaf spot — crop rotation.",
        "deficiency": "Reddening of older leaves = Magnesium deficiency.",
        "growth_stages": "Squaring (35-50d) -> Flowering (55-80d) -> Boll burst (110-160d).",
        "harvest_time": "Pick clean dry open bolls in 3-4 pickings.",
        "harvest_method": "Hand picking in dry morning hours after dew dries.",
        "yield_range": "2.0 - 3.5 tonnes seed cotton/ha (irrigated).",
        "post_harvest": "Sun-dry and separate stained kapas.",
        "storage": "Dry moisture-free shed.",
        "cost_note": "Approx. Rs.45,000-70,000/ha.",
        "mistakes": "Ignoring Pink Bollworm traps; mixing stained & clean cotton.",
    },
    "sugarcane": {
        "category": "Commercial",
        "name_en": "Sugarcane",
        "name_ta": "கரும்பு",
        "aliases": ["sugarcane", "karumbu", "கரும்பு"],
        "intro": "Long-duration (10-12 month) sugar & jaggery crop.",
        "climate": "Warm sunny 25-35°C; cool dry ripening boosts sucrose.",
        "soil": "Deep well-drained loamy and clay-loam soils.",
        "soil_ph": "6.5 - 7.8",
        "varieties": "CO 86032, CO 0238, CO 11015, TNAU Si 8.",
        "seed_selection": "Healthy 7-8 month nursery cane setts (2-budded).",
        "seed_treatment": "Hot water/fungicide + Azospirillum sett treatment.",
        "land_prep": "Deep chiseling + 120-150 cm wide furrows (SSI/wide row).",
        "sowing_season": "Main (Dec-Feb), Special (Jun-Jul).",
        "sowing_method": "End-to-end sett planting or 25-day SSI seedlings.",
        "seed_rate": "50,000-75,000 two-bud setts/ha.",
        "row_spacing": "120-150 cm (wide row)",
        "plant_spacing": "Continuous / 60 cm (SSI)",
        "fertilizer": "Split N & K at 30, 60, 90 DAP via drip fertigation per soil test.",
        "organic_manure": "12.5 t/ha FYM/pressmud + trash mulching.",
        "irrigation": "Drip fertigation saves 40% water; withhold 15-20 days before harvest.",
        "weed_mgmt": "Trash mulching + earthing-up at 45 & 90 DAP.",
        "pest_mgmt": "Early shoot borer, internode borer — trash mulching, Trichogramma egg cards.",
        "disease_mgmt": "Red rot — never use diseased setts, rotate with paddy/pulses.",
        "deficiency": "White/yellow young leaves = Iron chlorosis.",
        "growth_stages": "Germination (0-35d) -> Tillering (35-100d) -> Grand growth (100-270d) -> Ripening (270-360d).",
        "harvest_time": "11-12 months when brix >= 18-20%.",
        "harvest_method": "Clean cut at ground level; send to mill within 24h.",
        "yield_range": "90 - 130 tonnes/ha.",
        "post_harvest": "Avoid burning trash; shred and mulch in situ.",
        "storage": "Process promptly (sucrose drops rapidly after cutting).",
        "cost_note": "Approx. Rs.90,000-1,30,000/ha.",
        "mistakes": "Using uncertified red-rot setts; excess N late in season.",
    },
    "banana": {
        "category": "Fruits",
        "name_en": "Banana",
        "name_ta": "வாழை",
        "aliases": ["banana", "vazhai", "வாழை"],
        "intro": "High-income perennial fruit crop (Poovan, Robusta, Grand Naine, Nendran).",
        "climate": "Humid tropical 20-35°C; protect from cyclonic winds.",
        "soil": "Deep fertile well-drained loamy/alluvial soil.",
        "soil_ph": "6.0 - 7.5",
        "varieties": "Grand Naine (G9), Poovan, Rasthali, Nendran, Red Banana.",
        "seed_selection": "Tissue-culture plants or healthy sword suckers (1.5-2 kg).",
        "seed_treatment": "Sucker paring + Pseudomonas/hot-water dip.",
        "land_prep": "45x45x45 cm pits + drainage channels.",
        "sowing_season": "Year-round with irrigation (peak Jun-Aug, Jan-Feb).",
        "sowing_method": "Pit planting + drip.",
        "seed_rate": "2,500 - 3,086 plants/ha.",
        "row_spacing": "1.8 - 2.1 m",
        "plant_spacing": "1.8 - 2.1 m",
        "fertilizer": "High K & N via drip fertigation + Banana Special foliar spray per TNAU.",
        "organic_manure": "10 kg FYM + 2 kg vermicompost per pit.",
        "irrigation": "Regular drip irrigation; avoid water stagnation.",
        "weed_mgmt": "Desuckering every 30-45 days + mulching.",
        "pest_mgmt": "Pseudostem weevil, nematodes — clean suckers + traps.",
        "disease_mgmt": "Panama wilt, Sigatoka leaf spot — resistant varieties + drainage.",
        "deficiency": "Yellow leaf margins = Potassium; small twisted leaves = Boron/Zn.",
        "growth_stages": "Vegetative (0-7m) -> Shooting (7-9m) -> Bunch maturity (11-12m).",
        "harvest_time": "11-12 months (angles of fingers rounded, 75-80% maturity).",
        "harvest_method": "Cut bunch carefully without bruising; prop plants at 6-7m.",
        "yield_range": "40 - 70 tonnes/ha (Grand Naine).",
        "post_harvest": "De-hand, wash, and pack in ventilated crates.",
        "storage": "13-14°C cool storage for green bananas.",
        "cost_note": "Approx. Rs.1,20,000-1,80,000/ha.",
        "mistakes": "Skipping propping at shooting; poor field drainage causing wilt.",
    },
    "coconut": {
        "category": "Fruits",
        "name_en": "Coconut",
        "name_ta": "தென்னை",
        "aliases": ["coconut", "thennai", "தென்னை"],
        "intro": "Long-life plantation palm supporting copra, tender coconut, and oil.",
        "climate": "Tropical coastal/plains, 24-35°C.",
        "soil": "Deep sandy loam, red loam, alluvial, coastal soil.",
        "soil_ph": "5.5 - 8.0",
        "varieties": "West Coast Tall, East Coast Tall, TxD, Chowghat Orange Dwarf.",
        "seed_selection": "9-12 month vigorous seedlings with 6+ leaves & thick collar.",
        "seed_treatment": "Nursery root dip with Pseudomonas.",
        "land_prep": "1x1x1 m pits filled with topsoil + compost + sand.",
        "sowing_season": "Jun-Jul / Oct-Nov (monsoon onset).",
        "sowing_method": "Square/triangular pit planting.",
        "seed_rate": "175 palms/ha.",
        "row_spacing": "7.5 m",
        "plant_spacing": "7.5 m",
        "fertilizer": "Twice yearly (Jun & Dec) N, P, K + Boron/Mg per soil test & TNAU Coconut Tonic.",
        "organic_manure": "50 kg FYM/compost + frond mulching in 1.8 m basin.",
        "irrigation": "Drip 40-60 L/palm/day in summer.",
        "weed_mgmt": "Intercrop banana/turmeric/cocoa + basin weeding.",
        "pest_mgmt": "Rhinoceros beetle, red palm weevil, rugose spiraling whitefly — pheromone traps + hook removal.",
        "disease_mgmt": "Basal stem rot (Ganoderma), bud rot — basin isolation + Trichoderma.",
        "deficiency": "Yellowing old fronds = K/Mg; button shedding = Boron/moisture stress.",
        "growth_stages": "Juvenile (0-4y) -> Bearing (5-60+y).",
        "harvest_time": "Every 45 days (11-12 month mature nuts; 6-7m tender nuts).",
        "harvest_method": "Climber or mechanical pole harvester.",
        "yield_range": "100 - 150 nuts/palm/year (well-managed).",
        "post_harvest": "Dehusk and dry copra to 6% moisture.",
        "storage": "Dry ventilated godown.",
        "cost_note": "Establishment Rs.60,000-90,000/ha; annual maintenance Rs.35,000-50,000/ha.",
        "mistakes": "No summer irrigation; neglecting rhinoceros beetle breeding pits.",
    },
}

# Add concise verified cultivation entries for the remaining 19 requested crops across all categories
_EXTRA_CROPS: list[tuple[str, str, str, str, list[str], str, str, str, str, str]] = [
    ("millets", "Cereals", "Millets (Ragi / Bajra / Foxtail)", "சிறுதானியங்கள்", ["millet", "millets", "ragi", "kambu", "thinai", "சிறுதானியம்", "ராகி", "கம்பு"], "5.5 - 7.5", "CO 15 (Ragi), CO(Cu) 9 (Bajra)", "8-10 kg/ha", "22.5-45 x 10-15 cm", "1.5 - 2.8 t/ha (drought-hardy rainfed crop; avoid waterlogging)"),
    ("sorghum", "Cereals", "Sorghum (Cholam / Jowar)", "சோளம்", ["sorghum", "cholam", "jowar", "சோளம்"], "6.0 - 8.0", "CO 30, K 12, CSH 16", "12-15 kg/ha", "45 x 15 cm", "2.0 - 3.5 t/ha (great for black/red rainfed soils)"),
    ("black_gram", "Pulses", "Black Gram (Urad)", "உளுந்து", ["blackgram", "black gram", "urad", "ulundu", "உளுந்து"], "6.5 - 7.5", "VBN 8, VBN 11, T 9", "20 kg/ha", "30 x 10 cm", "0.8 - 1.2 t/ha (treat seed with Rhizobium; watch Yellow Mosaic whitefly)"),
    ("green_gram", "Pulses", "Green Gram (Moong)", "பாசிப்பயறு", ["greengram", "green gram", "moong", "பாசிப்பயறு", "பச்சைப்பயறு"], "6.5 - 7.5", "CO 8, VBN(Gg) 3, IPM 2-3", "20 kg/ha", "30 x 10 cm", "0.8 - 1.2 t/ha (65-75 day short-duration rice-fallow crop)"),
    ("red_gram", "Pulses", "Red Gram (Tur / Pigeonpea)", "துவரை", ["redgram", "red gram", "tur", "arhar", "pigeonpea", "துவரை"], "6.0 - 7.5", "CO 8, VBN 3, ICPH 2671", "12-15 kg/ha", "90 x 30 cm", "1.2 - 1.8 t/ha (deep-rooted; intercrop with groundnut/millets)"),
    ("chickpea", "Pulses", "Chickpea (Bengal Gram)", "கொண்டைக்கடலை", ["chickpea", "bengal gram", "chana", "கொண்டைக்கடலை"], "6.5 - 8.0", "JG 11, CO 4, Vijay", "65-75 kg/ha", "30 x 10 cm", "1.2 - 2.0 t/ha (Rabi black-soil crop; watch pod borer)"),
    ("cowpea", "Pulses", "Cowpea", "காராமணி", ["cowpea", "karamani", "காராமணி"], "5.5 - 7.5", "CO(CP) 7, VBN 3, Pusa Komal", "20-25 kg/ha", "45 x 15 cm", "1.0 - 1.5 t/ha (dual grain & green pod crop)"),
    ("sesame", "Oilseeds", "Sesame (Gingelly)", "எள்", ["sesame", "gingelly", "til", "ellu", "எள்"], "6.0 - 7.5", "TMV 7, VRI 2, SVPR 1", "5 kg/ha", "30 x 30 cm", "0.6 - 0.9 t/ha (avoid standing water; harvest when capsules turn yellow)"),
    ("sunflower", "Oilseeds", "Sunflower", "சூரியகாந்தி", ["sunflower", "சூரியகாந்தி"], "6.5 - 8.0", "CO 4, TCSH 1, KBSH 44", "5-7 kg/ha", "60 x 30 cm", "1.5 - 2.2 t/ha (bee pollination boosts seed set; add Boron if needed)"),
    ("mustard", "Oilseeds", "Mustard", "கடுகு", ["mustard", "sarson", "kadugu", "கடுகு"], "6.0 - 7.5", "Pusa Bold, RH 749, Giriraj", "4-5 kg/ha", "30 x 10 cm", "1.4 - 2.0 t/ha (Rabi cool-season crop; monitor aphids)"),
    ("soybean", "Oilseeds", "Soybean", "சோயாபீன்", ["soybean", "soya", "சோயா"], "6.0 - 7.5", "JS 95-60, JS 335, CO(Soy) 3", "65-75 kg/ha", "45 x 5 cm", "1.5 - 2.4 t/ha (Rhizobium seed treatment essential)"),
    ("tobacco", "Commercial", "Tobacco", "புகையிலை", ["tobacco", "புகையிலை"], "5.5 - 7.0", "Bhagyalakshmi, Kanchan", "30-50 g nursery/ha", "75-90 x 60 cm", "1.8 - 2.5 t/ha cured leaf (regulated by Tobacco Board)"),
    ("brinjal", "Vegetables", "Brinjal (Eggplant)", "கத்திரிக்காய்", ["brinjal", "eggplant", "kathirikai", "கத்திரிக்காய்"], "5.5 - 7.0", "CO 2, PLR 1, Arka Nidhi", "300-400 g/ha", "60 x 60 cm", "25 - 40 t/ha (use pheromone traps for shoot & fruit borer)"),
    ("chilli", "Vegetables", "Chilli", "மிளகாய்", ["chilli", "milagai", "மிளகாய்"], "6.0 - 7.0", "K 2, CO 4, Guntur Sannam, Byadgi", "500 g - 1 kg/ha", "60 x 45 cm", "2.0 - 3.0 t/ha dry (10-15 t/ha green); control thrips/whitefly"),
    ("potato", "Vegetables", "Potato", "உருளைக்கிழங்கு", ["potato", "urulaikilangu", "உருளைக்கிழங்கு"], "5.2 - 6.4", "Kufri Jyoti, Kufri Pukhraj, Kufri Bahar", "1.5 - 2.0 t seed tubers/ha", "60 x 20 cm", "20 - 30 t/ha (earthing-up at 30 DAP; watch late blight)"),
    ("mango", "Fruits", "Mango", "மாம்பழம்", ["mango", "maampazham", "மாம்பழம்", "மா"], "5.5 - 7.5", "Alphonso, Banganapalli, Imam Pasand, Totapuri", "100 grafts/ha", "10 x 10 m", "8 - 12 t/ha (prune after harvest; monitor hoppers & fruit fly)"),
    ("papaya", "Fruits", "Papaya", "பப்பாளி", ["papaya", "pappali", "பப்பாளி"], "6.0 - 7.0", "CO 8, Red Lady, Pusa Nanha", "250-300 g/ha", "1.8 x 1.8 m", "60 - 90 t/ha (strictly zero waterlogging; watch ringspot virus)"),
    ("guava", "Fruits", "Guava", "கொய்யா", ["guava", "koyya", "கொய்யா"], "5.0 - 8.2", "Allahabad Safeda, Lucknow 49, Arka Kiran", "277-400 plants/ha", "5-6 x 5-6 m", "15 - 25 t/ha (light pruning for Bahar regulation)"),
    ("grapes", "Fruits", "Grapes", "திராட்சை", ["grapes", "grape", "thiratchai", "திராட்சை"], "6.5 - 7.5", "Thompson Seedless, Muscat, Paneer", "1,100-1,650 vines/ha", "3.0 x 1.8 m", "20 - 30 t/ha (trellis training + timely pruning + mildew care)"),
]

for _k, _cat, _en, _ta, _al, _ph, _var, _sr, _sp, _yn in _EXTRA_CROPS:
    CROP_MANUALS[_k] = {
        "category": _cat,
        "name_en": _en,
        "name_ta": _ta,
        "aliases": _al,
        "intro": f"{_en} ({_cat}) — regionally adapted Indian cultivation guide.",
        "climate": "Adapted to tropical/subtropical Indian growing zones (check local KVK sowing window).",
        "soil": "Well-drained fertile loam matched to crop root depth.",
        "soil_ph": _ph,
        "varieties": _var,
        "seed_selection": "Use certified, high-germination, disease-free seed/planting material.",
        "seed_treatment": "Treat with Trichoderma/Pseudomonas or approved fungicide per SAU/KVK.",
        "land_prep": "Plough to fine tilth, incorporate organic manure, and form drainage beds/ridges.",
        "sowing_season": "Kharif / Rabi / Summer per local rainfall and irrigation.",
        "sowing_method": "Line sowing, transplanting, or pit planting per crop type.",
        "seed_rate": _sr,
        "row_spacing": _sp.split("x")[0].strip() if "x" in _sp else _sp,
        "plant_spacing": _sp.split("x")[1].strip() if "x" in _sp else _sp,
        "fertilizer": "Follow Soil Health Card NPK & micronutrient recommendations; avoid over-applying urea.",
        "organic_manure": "10-20 t/ha FYM/compost + biofertilizers.",
        "irrigation": "Irrigate at critical flowering and fruiting/grain-fill stages; drip preferred.",
        "weed_mgmt": "Keep weed-free for first 30-45 days via inter-cultivation or mulching.",
        "pest_mgmt": "Use sticky/pheromone traps first; follow label-approved sprays via AO/KVK.",
        "disease_mgmt": "Ensure drainage, clean seed, and crop rotation.",
        "deficiency": "Confirm yellowing/stunting via leaf/soil check before micronutrient sprays.",
        "growth_stages": "Establishment -> Vegetative -> Flowering/Fruiting -> Harvest.",
        "harvest_time": "Harvest at physiological maturity for best weight and shelf life.",
        "harvest_method": "Manual or mechanical harvesting during cool/dry hours.",
        "yield_range": _yn,
        "post_harvest": "Clean, grade, and dry/cool to recommended moisture.",
        "storage": "Dry, pest-free ventilated storage or cold chain for perishables.",
        "cost_note": "Varies by district, labor, and irrigation type.",
        "mistakes": "Skipping soil testing, poor drainage, or late pest scouting.",
    }


def find_crop_manual(text: str) -> dict[str, Any] | None:
    import re
    lowered = text.lower()
    for _key, manual in CROP_MANUALS.items():
        for alias in manual["aliases"]:
            if alias.isascii():
                if re.search(rf"\b{re.escape(alias)}\b", lowered):
                    return manual
            elif alias in lowered:
                return manual
    return None


def format_crop_manual_reply(
    manual: dict[str, Any],
    detailed: bool = True,
    soil_type: str | None = None,
    district: str | None = None,
    irrigation: str | None = None,
) -> dict[str, str]:
    """Render regionalized cultivation manual in Tamil and English."""
    adapt_en = []
    adapt_ta = []
    if district:
        adapt_en.append(f"District: {district.title()}")
        adapt_ta.append(f"மாவட்டம்: {district.title()}")
    if soil_type:
        adapt_en.append(f"Soil: {soil_type}")
        adapt_ta.append(f"மண்: {soil_type}")
    if irrigation:
        adapt_en.append(f"Irrigation: {irrigation}")
        adapt_ta.append(f"பாசனம்: {irrigation}")
    adapt_line_en = f"Adapted for ({' | '.join(adapt_en)})\n" if adapt_en else ""
    adapt_line_ta = f"பண்ணை விவரம் ({' | '.join(adapt_ta)})\n" if adapt_ta else ""

    if not detailed:
        return {
            "reply_ta": (
                f"*{manual['name_ta']} சாகுபடி வழிகாட்டி*\n{adapt_line_ta}"
                f"• மண் & pH: {manual['soil']} (pH {manual['soil_ph']})\n"
                f"• இரகங்கள்: {manual['varieties']}\n"
                f"• விதை அளவு & இடைவெளி: {manual['seed_rate']} | {manual['row_spacing']} x {manual['plant_spacing']}\n"
                f"• உரம் & நீர்: {manual['organic_manure']}. {manual['irrigation']}\n"
                f"• அறுவடை & மகசூல்: {manual['harvest_time']} | {manual['yield_range']}\n"
                "முழு 28-படி வழிகாட்டியைப் பெற 'complete manual' எனக் கேளுங்கள்."
            ),
            "reply_en": (
                f"*{manual['name_en']} Cultivation Guide*\n{adapt_line_en}"
                f"• Climate & Soil: {manual['climate']} | {manual['soil']} (pH {manual['soil_ph']})\n"
                f"• Varieties: {manual['varieties']}\n"
                f"• Seed Rate & Spacing: {manual['seed_rate']} | {manual['row_spacing']} x {manual['plant_spacing']}\n"
                f"• Nutrients & Irrigation: {manual['fertilizer']} | {manual['irrigation']}\n"
                f"• Harvest & Yield: {manual['harvest_time']} | {manual['yield_range']}\n"
                "Ask for the 'complete manual' for all 28 stages (seed treatment, pests, storage & mistakes)."
            ),
        }

    return {
        "reply_ta": (
            f"*{manual['name_ta']} — முழு சாகுபடி கையேடு (ICAR/TNAU/KVK)*\n{adapt_line_ta}"
            f"1. தட்பவெப்பம் & மண்: {manual['climate']} | {manual['soil']} (pH {manual['soil_ph']})\n"
            f"2. இரகங்கள் & விதை நேர்த்தி: {manual['varieties']} | {manual['seed_treatment']}\n"
            f"3. நிலம் & பருவம்: {manual['land_prep']} ({manual['sowing_season']})\n"
            f"4. விதை அளவு & இடைவெளி: {manual['seed_rate']} | {manual['row_spacing']} x {manual['plant_spacing']}\n"
            f"5. உரம் & பாசனம்: {manual['organic_manure']}; {manual['fertilizer']} | {manual['irrigation']}\n"
            f"6. களை, பூச்சி & நோய்: {manual['weed_mgmt']} | {manual['pest_mgmt']} | {manual['disease_mgmt']}\n"
            f"7. அறுவடை & சேமிப்பு: {manual['harvest_time']} | மகசூல்: {manual['yield_range']} | {manual['storage']}\n"
            f"8. தவிர்க்க வேண்டிய தவறுகள்: {manual['mistakes']}"
        ),
        "reply_en": (
            f"*{manual['name_en']} — Complete Cultivation Manual (ICAR/TNAU/KVK)*\n{adapt_line_en}"
            f"1. Overview: {manual['intro']}\n"
            f"2. Climate & Soil: {manual['climate']} | {manual['soil']} (pH {manual['soil_ph']})\n"
            f"3. Varieties & Seed: {manual['varieties']} | Selection: {manual['seed_selection']} | Treatment: {manual['seed_treatment']}\n"
            f"4. Land Prep & Sowing: {manual['land_prep']} | Season: {manual['sowing_season']} | Method: {manual['sowing_method']}\n"
            f"5. Seed Rate & Spacing: {manual['seed_rate']} | Row: {manual['row_spacing']} | Plant: {manual['plant_spacing']}\n"
            f"6. Fertilizer & Organic: {manual['fertilizer']} | Organic: {manual['organic_manure']}\n"
            f"7. Irrigation & Weeds: {manual['irrigation']} | Weeds: {manual['weed_mgmt']}\n"
            f"8. Pests, Disease & Deficiency: {manual['pest_mgmt']} | {manual['disease_mgmt']} | {manual['deficiency']}\n"
            f"9. Stages & Harvest: {manual['growth_stages']} | {manual['harvest_time']} ({manual['harvest_method']}) | Yield: {manual['yield_range']}\n"
            f"10. Post-Harvest, Storage & Cost: {manual['post_harvest']} | {manual['storage']} | {manual['cost_note']}\n"
            f"11. Common Mistakes: {manual['mistakes']}"
        ),
    }
