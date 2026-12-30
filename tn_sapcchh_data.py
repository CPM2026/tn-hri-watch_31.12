# tn_sapcchh_data.py

PRIORITY_HEAT_DISTRICTS = {
    "Vellore", "Thiruvannamalai", "Krishnagiri", "Dharmapuri", "Salem",
    "Namakkal", "Tiruppur", "Coimbatore", "Erode", "Karur",
    "Tiruchirapalli", "Ariyalur", "Perambalur", "Sivagangai",
    "Virudhunagar", "Theni", "Dindigul", "Madurai", "Chennai"
}

COASTAL_DISTRICTS = {
    "Chennai", "Thiruvallur", "Chengalpattu", "Villupuram", "Cuddalore",
    "Mayiladuthurai", "Nagapattinam", "Tiruvarur", "Thanjavur",
    "Pudukkottai", "Ramanathapuram", "Thoothukudi", "Tirunelveli", "Kanyakumari"
}
HILLY_DISTRICTS = {"Nilgiris"}

# District Coordinates (Lat, Lon) for Weather API & Folium Map
DISTRICT_COORDS = {
    "Chennai": (13.0827, 80.2707), "Thiruvallur": (13.1439, 79.9089),
    "Chengalpattu": (12.6921, 79.9756), "Kancheepuram": (12.8342, 79.7036),
    "Vellore": (12.9165, 79.1325), "Ranipet": (12.9275, 79.3330),
    "Tirupathur": (12.4950, 78.5678), "Thiruvannamalai": (12.2253, 79.0747),
    "Krishnagiri": (12.5186, 78.2137), "Dharmapuri": (12.1211, 78.1582),
    "Salem": (11.6643, 78.1460), "Namakkal": (11.2189, 78.1674),
    "Erode": (11.3410, 77.7172), "Coimbatore": (11.0168, 76.9558),
    "Tiruppur": (11.1085, 77.3411), "Nilgiris": (11.4102, 76.6950),
    "Karur": (10.9601, 78.0766), "Tiruchirapalli": (10.7905, 78.7047),
    "Ariyalur": (11.1401, 79.0786), "Perambalur": (11.2342, 78.8807),
    "Cuddalore": (11.7480, 79.7714), "Villupuram": (11.9401, 79.4861),
    "Kallakurichi": (11.7384, 78.9639), "Mayiladuthurai": (11.1018, 79.6526),
    "Nagapattinam": (10.7672, 79.8449), "Tiruvarur": (10.7661, 79.6344),
    "Thanjavur": (10.7870, 79.1378), "Pudukkottai": (10.3797, 78.8208),
    "Sivagangai": (9.8433, 78.4809), "Madurai": (9.9252, 78.1198),
    "Dindigul": (10.3624, 77.9695), "Theni": (10.0104, 77.4768),
    "Virudhunagar": (9.5680, 77.9624), "Ramanathapuram": (9.3639, 78.8395),
    "Thoothukudi": (8.7642, 78.1348), "Tirunelveli": (8.7139, 77.7567),
    "Tenkasi": (8.9594, 77.3161), "Kanyakumari": (8.0883, 77.5385)
}

# Annexure 1: HUD -> (Parent District, DDHS Nodal Officer)
TN_HUD_DDHS_MAP = {
    "Athur": ("Salem", "Dr. B.R. Jemini"),
    "Aranthangi": ("Pudukkottai", "Dr. B. Kalaivani"),
    "Ariyalur": ("Ariyalur", "Dr. M. Geetharani"),
    "Cheyyar": ("Thiruvannamalai", "Dr. P. Priya Raj"),
    "Chengalpattu": ("Chengalpattu", "Dr. Bharanidharan"),
    "Chennai": ("Chennai", "City Health Officer (GCC)"),
    "Coimbatore": ("Coimbatore", "Dr. P. Aruna"),
    "Cuddalore": ("Cuddalore", "Dr. R. Meera"),
    "Dharmapuri": ("Dharmapuri", "Dr. S. Soundammal"),
    "Dindigul": ("Dindigul", "Dr. Varadharajan"),
    "Hosur": ("Krishnagiri", "Dr. Vijayalakshmi"),
    "Erode": ("Erode", "Dr. S. Somasundaram"),
    "Kallakurichi": ("Kallakurichi", "Dr. K. Poonkodi"),
    "Kancheepuram": ("Kancheepuram", "Dr. V.K. Palani"),
    "Kanyakumari": ("Kanyakumari", "Dr. Meenatchi"),
    "Nagercoil": ("Kanyakumari", "Dr. S. Meenachi"),
    "Karur": ("Karur", "Dr. K. Santhosh Kumar"),
    "Kovilpatti": ("Thoothukudi", "Dr. A.D. Bosco Raja"),
    "Krishnagiri": ("Krishnagiri", "Dr. V. Govindan"),
    "Madurai": ("Madurai", "Dr. S. Senthil Kumar"),
    "Mayiladuthurai": ("Mayiladuthurai", "Dr. P. Prathapkumar"),
    "Nagapattinam": ("Nagapattinam", "Dr. P. Vijayakumar"),
    "Namakkal": ("Namakkal", "Dr. J. Prabhakaran"),
    "Nilgiris": ("Nilgiris", "Dr. P. Balusamy"),
    "Palani": ("Dindigul", "Dr. V. Yasodhamani"),
    "Perambalur": ("Perambalur", "Dr. S. Senthil Kumar"),
    "Pudukkottai": ("Pudukkottai", "Dr. K.V. Arjunkumar"),
    "Poonamallee": ("Thiruvallur", "Dr. M. Senthil Kumar"),
    "Ramanathapuram": ("Ramanathapuram", "Dr. P. Kumaragurubaran"),
    "Ranipet": ("Ranipet", "Dr. V. Manimaran"),
    "Salem": ("Salem", "Dr. V. Nalini"),
    "Sivagangai": ("Sivagangai", "Dr. S. Ramganesh"),
    "Sivakasi": ("Virudhunagar", "Dr. N. Kalusivalingam"),
    "Tenkasi": ("Tenkasi", "Dr. M. Anitha"),
    "Thanjavur": ("Thanjavur", "Dr. Ramesh"),
    "Theni": ("Theni", "Dr. Jegaveerapandian Gunasekaran"),
    "Tiruchirapalli": ("Tiruchirapalli", "Dr. A. Subramani"),
    "Trichy": ("Tiruchirapalli", "Dr. A. Subramani"),
    "Tirupathur": ("Tirupathur", "Dr. T.R. Senthil"),
    "Thoothukudi": ("Thoothukudi", "Dr. S. Porchelvan"),
    "Tuticorin": ("Thoothukudi", "Dr. S. Porchelvan"),
    "Tirunelveli": ("Tirunelveli", "Dr. G. Krishnaleela"),
    "Tiruppur": ("Tiruppur", "Dr. K. Jegadeesh Kumar"),
    "Tiruvallur": ("Thiruvallur", "Dr. K.R. Jawaharlal"),
    "Thiruvallur": ("Thiruvallur", "Dr. K.R. Jawaharlal"),
    "Tiruvannamalai": ("Thiruvannamalai", "Dr. R. Selvakumar"),
    "Thiruvannamalai": ("Thiruvannamalai", "Dr. R. Selvakumar"),
    "Tiruvarur": ("Tiruvarur", "Dr. V.C. Hemachand Gandhi"),
    "Vellore": ("Vellore", "Dr. P.G. Bhanumathi"),
    "Villupuram": ("Villupuram", "Dr. S. Porkodi"),
    "Virudhunagar": ("Virudhunagar", "Dr. V. Shanmugasundaram"),
}

LOCATION_ALIASES = {
    "kovai": "Coimbatore", "nellai": "Tirunelveli", "tanjore": "Thanjavur",
    "ambattur": "Poonamallee", "avadi": "Poonamallee", "tambaram": "Chengalpattu",
    "pollachi": "Coimbatore", "mettupalayam": "Coimbatore", "kumbakonam": "Thanjavur",
}

def get_district_threshold(district: str) -> tuple[str, float]:
    if district in HILLY_DISTRICTS:
        return "Hilly", 30.0
    if district in COASTAL_DISTRICTS:
        return "Coastal", 37.0
    return "Plains", 40.0

def map_tn_location(raw_location: str) -> dict:
    if not raw_location:
        return {"matched": False}

    tokens = [t.strip() for t in raw_location.replace("district", "").replace("District", "").split(",")]
    for token in tokens:
        key_title = token.title()
        key_lower = token.lower()
        hud_key = key_title if key_title in TN_HUD_DDHS_MAP else LOCATION_ALIASES.get(key_lower)

        if hud_key:
            district, ddhs = TN_HUD_DDHS_MAP[hud_key]
            zone, threshold = get_district_threshold(district)
            lat, lon = DISTRICT_COORDS.get(district, (11.1271, 78.6569))
            return {
                "matched": True,
                "hud": hud_key,
                "district": district,
                "ddhs_officer": ddhs,
                "is_priority_district": district in PRIORITY_HEAT_DISTRICTS,
                "geo_zone": zone,
                "imd_heatwave_threshold_c": threshold,
                "lat": lat,
                "lon": lon,
            }
    return {"matched": False}
