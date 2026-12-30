# tn_sapcchh_data.py

# Chapter 7 (Page 28): 18 Priority Heatwave Districts + Chennai (Urban Heat Island)
PRIORITY_HEAT_DISTRICTS = {
    "Vellore", "Thiruvannamalai", "Krishnagiri", "Dharmapuri", "Salem",
    "Namakkal", "Tiruppur", "Coimbatore", "Erode", "Karur",
    "Tiruchirapalli", "Ariyalur", "Perambalur", "Sivagangai",
    "Virudhunagar", "Theni", "Dindigul", "Madurai", "Chennai"
}

# Chapter 7 (Page 29): Station Geography & IMD Heatwave Thresholds (°C)
COASTAL_DISTRICTS = {
    "Chennai", "Thiruvallur", "Chengalpattu", "Villupuram", "Cuddalore",
    "Mayiladuthurai", "Nagapattinam", "Tiruvarur", "Thanjavur",
    "Pudukkottai", "Ramanathapuram", "Thoothukudi", "Tirunelveli", "Kanyakumari"
}
HILLY_DISTRICTS = {"Nilgiris"}

# Annexure 1 (Pages 54-55): Deputy Directors of Health Services (DDHS) / DNO-CC
# Maps District / Health Unit District (HUD) -> DDHS Nodal Officer
TN_HUD_DDHS_MAP = {
    "Athur": ("Salem", "Dr. B.R. Jemini"),
    "Aranthangi": ("Pudukkottai", "Dr. B. Kalaivani"),
    "Ariyalur": ("Ariyalur", "Dr. M. Geetharani"),
    "Cheyyar": ("Thiruvannamalai", "Dr. P. Priya Raj"),
    "Chengalpattu": ("Chengalpattu", "Dr. Bharanidharan"),
    "Chengelpattu": ("Chengalpattu", "Dr. Bharanidharan"),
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
    "Mayiladudurai": ("Mayiladuthurai", "Dr. P. Prathapkumar"),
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
    "Thirupatur": ("Tirupathur", "Dr. T.R. Senthil"),
    "Thoothukudi": ("Thoothukudi", "Dr. S. Porchelvan"),
    "Tuticorin": ("Thoothukudi", "Dr. S. Porchelvan"),
    "Tirunelveli": ("Tirunelveli", "Dr. G. Krishnaleela"),
    "Tiruppur": ("Tiruppur", "Dr. K. Jegadeesh Kumar"),
    "Tiruvallur": ("Tiruvallur", "Dr. K.R. Jawaharlal"),
    "Thiruvallur": ("Tiruvallur", "Dr. K.R. Jawaharlal"),
    "Tiruvannamalai": ("Thiruvannamalai", "Dr. R. Selvakumar"),
    "Thiruvannamalai": ("Thiruvannamalai", "Dr. R. Selvakumar"),
    "Tiruvarur": ("Tiruvarur", "Dr. V.C. Hemachand Gandhi"),
    "Thiruvarur": ("Tiruvarur", "Dr. V.C. Hemachand Gandhi"),
    "Vellore": ("Vellore", "Dr. P.G. Bhanumathi"),
    "Villupuram": ("Villupuram", "Dr. S. Porkodi"),
    "Virudhunagar": ("Virudhunagar", "Dr. V. Shanmugasundaram"),
}

# Common media aliases & sub-locations -> HUD/District key
LOCATION_ALIASES = {
    "kovai": "Coimbatore",
    "nellai": "Tirunelveli",
    "tanjore": "Thanjavur",
    "vellore": "Vellore",
    "ambattur": "Poonamallee",
    "avadi": "Poonamallee",
    "tambaram": "Chengalpattu",
    "pollachi": "Coimbatore",
    "mettupalayam": "Coimbatore",
    "kumbakonam": "Thanjavur",
    "dindigul": "Dindigul",
    "madurai": "Madurai",
    "salem": "Salem",
    "erode": "Erode",
}

def map_tn_location(raw_location: str) -> dict:
    """Maps an extracted location string to TN District, HUD, DDHS Officer & IMD Threshold."""
    if not raw_location:
        return {"matched": False}
    
    tokens = [t.strip() for t in raw_location.replace("district", "").replace("District", "").split(",")]
    for token in tokens:
        key_title = token.title()
        key_lower = token.lower()
        
        hud_key = None
        if key_title in TN_HUD_DDHS_MAP:
            hud_key = key_title
        elif key_lower in LOCATION_ALIASES:
            hud_key = LOCATION_ALIASES[key_lower]
            
        if hud_key:
            district, ddhs = TN_HUD_DDHS_MAP[hud_key]
            if district in HILLY_DISTRICTS:
                zone, threshold = "Hilly", 30.0
            elif district in COASTAL_DISTRICTS:
                zone, threshold = "Coastal", 37.0
            else:
                zone, threshold = "Plains", 40.0
                
            return {
                "matched": True,
                "hud": hud_key,
                "district": district,
                "ddhs_officer": ddhs,
                "is_priority_district": district in PRIORITY_HEAT_DISTRICTS,
                "geo_zone": zone,
                "imd_heatwave_threshold_c": threshold,
            }
    return {"matched": False}
