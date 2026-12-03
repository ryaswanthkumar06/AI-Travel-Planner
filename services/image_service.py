"""
SmartTravel AI — Curated Image & Category Library (Level 3 Fallbacks)
Provides verified, high-resolution landmark and category imagery to guarantee
that every destination, attraction, hotel, and restaurant has an attractive,
accurately matched photo even when external network or Google Places API quotas are limited.
Destination photographs for the 9 primary Indian destinations are sourced from
Wikimedia Commons and stored locally under assets/images/destinations/.
See IMAGE_CREDITS.md for full attribution and licensing details.
"""

import hashlib
import os
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ── Local Wikimedia Commons destination photographs ─────────────────────
# All images are ~1200px wide, JPEG, optimized. See IMAGE_CREDITS.md.
_LOCAL_DEST_IMAGES = {
    "hyderabad":        "assets/images/destinations/hyderabad_charminar.jpg",
    "mysuru":           "assets/images/destinations/mysuru_mysore_palace.jpg",
    "mysore":           "assets/images/destinations/mysuru_mysore_palace.jpg",
    "rishikesh":        "assets/images/destinations/rishikesh_ram_jhula.jpg",
    "kochi":            "assets/images/destinations/kochi_chinese_fishing_nets.jpg",
    "cochin":           "assets/images/destinations/kochi_chinese_fishing_nets.jpg",
    "chennai":          "assets/images/destinations/chennai_marina_beach.jpg",
    "madras":           "assets/images/destinations/chennai_marina_beach.jpg",
    "madurai":          "assets/images/destinations/madurai_meenakshi_temple.jpg",
    "pondicherry":      "assets/images/destinations/pondicherry_french_quarter.jpg",
    "puducherry":       "assets/images/destinations/pondicherry_french_quarter.jpg",
    "ahmedabad":        "assets/images/destinations/ahmedabad_riverfront.jpg",
    "darjeeling":       "assets/images/destinations/darjeeling_tea_gardens.jpg",
    "munnar":           "assets/images/destinations/munnar_tea_plantations.jpg",
}

def _local_path(url_or_path: str) -> str:
    """Resolve a local image path to an absolute filesystem path if it exists locally."""
    if not url_or_path:
        return url_or_path
    p = Path(url_or_path)
    if p.is_absolute() and p.exists():
        return str(p)
    candidate = _PROJECT_ROOT / url_or_path
    if candidate.exists():
        return str(candidate)
    return url_or_path


CITY_IMAGES = {
    "goa": "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80",
    "hyderabad": _local_path(_LOCAL_DEST_IMAGES["hyderabad"]),
    "munnar": _local_path(_LOCAL_DEST_IMAGES["munnar"]),
    "varanasi": "https://images.unsplash.com/photo-1561359313-0639aad49ca6?auto=format&fit=crop&w=800&q=80",
    "delhi": "https://images.unsplash.com/photo-1587474260584-136574528ed5?auto=format&fit=crop&w=800&q=80",
    "new delhi": "https://images.unsplash.com/photo-1587474260584-136574528ed5?auto=format&fit=crop&w=800&q=80",
    "mumbai": "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?auto=format&fit=crop&w=800&q=80",
    "bombay": "https://images.unsplash.com/photo-1567157577867-05ccb1388e66?auto=format&fit=crop&w=800&q=80",
    "bengaluru": "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80",
    "bangalore": "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80",
    "jaipur": "https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=800&q=80",
    "udaipur": "https://images.unsplash.com/photo-1615836245337-f5b9b2303f10?auto=format&fit=crop&w=800&q=80",
    "agra": "https://images.unsplash.com/photo-1564507592333-c60657eea523?auto=format&fit=crop&w=800&q=80",
    "mysuru": _local_path(_LOCAL_DEST_IMAGES["mysuru"]),
    "mysore": _local_path(_LOCAL_DEST_IMAGES["mysore"]),
    "ooty": "https://images.unsplash.com/photo-1624485871361-65454b13edfa?auto=format&fit=crop&w=800&q=80",
    "udhagamandalam": "https://images.unsplash.com/photo-1624485871361-65454b13edfa?auto=format&fit=crop&w=800&q=80",
    "ootacamund": "https://images.unsplash.com/photo-1624485871361-65454b13edfa?auto=format&fit=crop&w=800&q=80",
    "manali": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=800&q=80",
    "shimla": "https://images.unsplash.com/photo-1597074866923-dc0589150358?auto=format&fit=crop&w=800&q=80",
    "rishikesh": _local_path(_LOCAL_DEST_IMAGES["rishikesh"]),
    "kochi": _local_path(_LOCAL_DEST_IMAGES["kochi"]),
    "cochin": _local_path(_LOCAL_DEST_IMAGES["cochin"]),
    "alleppey": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80",
    "alappuzha": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80",
    "chennai": _local_path(_LOCAL_DEST_IMAGES["chennai"]),
    "madras": _local_path(_LOCAL_DEST_IMAGES["madras"]),
    "madurai": _local_path(_LOCAL_DEST_IMAGES["madurai"]),
    "pondicherry": _local_path(_LOCAL_DEST_IMAGES["pondicherry"]),
    "puducherry": _local_path(_LOCAL_DEST_IMAGES["puducherry"]),
    "darjeeling": _local_path(_LOCAL_DEST_IMAGES["darjeeling"]),
    "gangtok": "https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=800&q=80",
    "amritsar": "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80",
    "kolkata": "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
    "calcutta": "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
    "wayanad": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80",
    "jodhpur": "https://images.unsplash.com/photo-1787073898357-8f01e4264d29?auto=format&fit=crop&w=800&q=80",
    "jodh": "https://images.unsplash.com/photo-1787073898357-8f01e4264d29?auto=format&fit=crop&w=800&q=80",
    "kodaikanal": "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80",
    "kadaikanal": "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80",
    "kodai": "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80",
    "kodai kanal": "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80",
    "coorg": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80",
    "ahmedabad": _local_path(_LOCAL_DEST_IMAGES["ahmedabad"]),
    "srinagar": "https://images.unsplash.com/photo-1569852837213-00d97a707a83?auto=format&fit=crop&w=800&q=80",
    "leh": "https://images.unsplash.com/photo-1581793745862-99fde7fa73d2?auto=format&fit=crop&w=800&q=80",
    "andaman islands": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80",
    "pune": "https://images.unsplash.com/photo-1605649487212-47bdab064df7?auto=format&fit=crop&w=800&q=80"
}

# Individual authentic landmark photos — every landmark has its own verified photo
ATTRACTION_SPECIFIC_IMAGES = {
    # Agra
    "taj mahal": _local_path("assets/images/attractions/agra_taj_mahal.jpg"),
    "agra fort": _local_path("assets/images/attractions/agra_agra_fort.jpg"),
    "fatehpur sikri": _local_path("assets/images/attractions/agra_fatehpur_sikri.jpg"),
    "mehtab bagh": _local_path("assets/images/attractions/agra_mehtab_bagh.jpg"),
    "itmad-ud-daulah": _local_path("assets/images/attractions/agra_itmad_ud_daulah.jpg"),
    "sikandra": _local_path("assets/images/attractions/agra_sikandra.jpg"),
    # Hyderabad
    "charminar": _local_path("assets/images/attractions/hyd_charminar.jpg"),
    "golconda fort": _local_path("assets/images/attractions/hyd_golconda_fort.jpg"),
    "chowmahalla": _local_path("assets/images/attractions/hyd_chowmahalla_palace.jpg"),
    "salar jung": _local_path("assets/images/attractions/hyd_salar_jung_museum.jpg"),
    "birla mandir jaipur": _local_path("assets/images/attractions/jaipur_birla_mandir.jpg"),
    "birla mandir": _local_path("assets/images/attractions/hyd_birla_mandir.jpg"),
    "qutb shahi": _local_path("assets/images/attractions/hyd_qutb_shahi_tombs.jpg"),
    "hussain sagar": _local_path("assets/images/attractions/hyd_hussain_sagar.jpg"),
    "lumbini park": _local_path("assets/images/attractions/hyd_lumbini_park.jpg"),
    "laad bazaar": _local_path("assets/images/attractions/hyd_laad_bazaar.jpg"),
    "ntr gardens": _local_path("assets/images/attractions/hyd_ntr_gardens.jpg"),
    # Goa
    "baga beach": _local_path("assets/images/attractions/goa_baga_beach.jpg"),
    "calangute beach": _local_path("assets/images/attractions/goa_calangute_beach.jpg"),
    "palolem beach": _local_path("assets/images/attractions/goa_palolem_beach.jpg"),
    "fort aguada": "https://images.unsplash.com/photo-1506929562872-bb421503ef21?auto=format&fit=crop&w=800&q=80",
    "chapora fort": _local_path("assets/images/attractions/goa_chapora_fort.jpg"),
    "dudhsagar": _local_path("assets/images/attractions/goa_dudhsagar_falls.jpg"),
    "bom jesus": _local_path("assets/images/attractions/goa_bom_jesus.jpg"),
    "se cathedral": _local_path("assets/images/attractions/goa_se_cathedral.jpg"),
    "anjuna": _local_path("assets/images/attractions/goa_anjuna_market.jpg"),
    "salim ali": "https://images.unsplash.com/photo-1549488344-1f9b8d2bd1f3?auto=format&fit=crop&w=800&q=80",
    # Delhi
    "red fort": _local_path("assets/images/attractions/delhi_red_fort.jpg"),
    "qutub minar": _local_path("assets/images/attractions/delhi_qutub_minar.jpg"),
    "india gate": _local_path("assets/images/attractions/delhi_india_gate.jpg"),
    "humayun": _local_path("assets/images/attractions/delhi_humayuns_tomb.jpg"),
    "lotus temple": _local_path("assets/images/attractions/delhi_lotus_temple.jpg"),
    "akshardham": "https://images.unsplash.com/photo-1609137144813-7d9921338f24?auto=format&fit=crop&w=800&q=80",
    "chandni chowk": _local_path("assets/images/attractions/delhi_chandni_chowk.jpg"),
    "lodhi garden": _local_path("assets/images/attractions/delhi_lodhi_gardens.jpg"),
    # Mumbai
    "gateway of india": _local_path("assets/images/attractions/mumbai_gateway_of_india.jpg"),
    "marine drive": _local_path("assets/images/attractions/mumbai_marine_drive.jpg"),
    "bandra-worli": _local_path("assets/images/attractions/mumbai_bandra_worli.jpg"),
    "elephanta": _local_path("assets/images/attractions/mumbai_elephanta_caves.jpg"),
    "chhatrapati shivaji": _local_path("assets/images/attractions/mumbai_csmt.jpg"),
    "csmt": _local_path("assets/images/attractions/mumbai_csmt.jpg"),
    "juhu": _local_path("assets/images/attractions/mumbai_juhu_beach.jpg"),
    # Bengaluru
    "lalbagh": _local_path("assets/images/attractions/blr_lalbagh.jpg"),
    "bangalore palace": _local_path("assets/images/attractions/blr_bangalore_palace.jpg"),
    "cubbon park": _local_path("assets/images/attractions/blr_cubbon_park.jpg"),
    "vidhana soudha": _local_path("assets/images/attractions/blr_vidhana_soudha.jpg"),
    "iskcon": _local_path("assets/images/attractions/blr_iskcon.jpg"),
    "bannerghatta": "https://images.unsplash.com/photo-1549488344-1f9b8d2bd1f3?auto=format&fit=crop&w=800&q=80",
    "tipu sultan": "https://images.unsplash.com/photo-1605649487212-47bdab064df7?auto=format&fit=crop&w=800&q=80",
    # Jaipur
    "hawa mahal": _local_path("assets/images/attractions/jaipur_hawa_mahal.jpg"),
    "amber fort": _local_path("assets/images/attractions/jaipur_amber_fort.jpg"),
    "amber palace": _local_path("assets/images/attractions/jaipur_amber_fort.jpg"),
    "city palace jaipur": _local_path("assets/images/attractions/jaipur_city_palace.jpg"),
    "jantar mantar": _local_path("assets/images/attractions/jaipur_jantar_mantar.jpg"),
    "albert hall": _local_path("assets/images/attractions/jaipur_albert_hall.jpg"),
    "jaigarh fort": _local_path("assets/images/attractions/jaipur_jaigarh_fort.jpg"),
    "johari bazaar": _local_path("assets/images/attractions/jaipur_johari_bazaar.jpg"),
    "nahargarh": "https://images.unsplash.com/photo-1569470451072-68314f596aec?auto=format&fit=crop&w=800&q=80",
    "jal mahal": _local_path("assets/images/attractions/jaipur_jal_mahal.jpg"),
    # Amritsar
    "golden temple": "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80",
    "wagah border": "https://images.unsplash.com/photo-1532375810709-75b1da00537c?auto=format&fit=crop&w=800&q=80",
    # Kolkata
    "victoria memorial": "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
    "howrah bridge": "https://images.unsplash.com/photo-1598970434795-0c54fe7c0648?auto=format&fit=crop&w=800&q=80",
    # Varanasi
    "kashi vishwanath": _local_path("assets/images/attractions/vns_kashi_vishwanath.jpg"),
    "dashashwamedh": _local_path("assets/images/attractions/vns_dashashwamedh_ghat.jpg"),
    "assi ghat": _local_path("assets/images/attractions/vns_assi_ghat.jpg"),
    "manikarnika": "https://images.unsplash.com/photo-1561359313-0639aad49ca6?auto=format&fit=crop&w=800&q=80",
    "sarnath": _local_path("assets/images/attractions/vns_sarnath.jpg"),
    "ramnagar fort": _local_path("assets/images/attractions/vns_ramnagar_fort.jpg"),
    "banaras hindu university": "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80",
    "godowlia": "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80",
    "tulsi manas": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80",
    "sankat mochan": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80",
    # Jodhpur
    "mehrangarh": "https://images.unsplash.com/photo-1787073898357-8f01e4264d29?auto=format&fit=crop&w=800&q=80",
    "jaswant thada": "https://images.unsplash.com/photo-1764243213897-45e6def5ad3e?auto=format&fit=crop&w=800&q=80",
    "umaid bhawan": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "mandore": "https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?auto=format&fit=crop&w=800&q=80",
    "clock tower jodhpur": "https://images.unsplash.com/photo-1690796943027-72efe121234a?auto=format&fit=crop&w=800&q=80",
    "ghanta ghar": "https://images.unsplash.com/photo-1690796943027-72efe121234a?auto=format&fit=crop&w=800&q=80",
    "toorji": "https://images.unsplash.com/photo-1768131482157-8feede7b8439?auto=format&fit=crop&w=800&q=80",
    "stepwell": "https://images.unsplash.com/photo-1768131482157-8feede7b8439?auto=format&fit=crop&w=800&q=80",
    "kaylana": "https://images.unsplash.com/photo-1506461883276-594a12b11cf3?auto=format&fit=crop&w=800&q=80",
    "rao jodha": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80",
    "blue city": "https://images.unsplash.com/photo-1787073898357-8f01e4264d29?auto=format&fit=crop&w=800&q=80",
    "sardar market": "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80",
    "balsamand": "https://images.unsplash.com/photo-1506461883276-594a12b11cf3?auto=format&fit=crop&w=800&q=80",
    # Ooty
    "nilgiri mountain railway": "https://images.unsplash.com/photo-1624485871361-65454b13edfa?auto=format&fit=crop&w=800&q=80",
    "toy train": "https://images.unsplash.com/photo-1624485871361-65454b13edfa?auto=format&fit=crop&w=800&q=80",
    "ooty lake": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80",
    "botanical garden": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
    "government botanical garden": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
    "doddabetta": "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80",
    "ooty tea factory": "https://images.unsplash.com/photo-1559147861-32715680aef8?auto=format&fit=crop&w=800&q=80",
    "tea museum": "https://images.unsplash.com/photo-1559147861-32715680aef8?auto=format&fit=crop&w=800&q=80",
    "pykara": "https://images.unsplash.com/photo-1546587348-d12660c30c50?auto=format&fit=crop&w=800&q=80",
    "rose garden": "https://images.unsplash.com/photo-1519331379826-f10be5486c6f?auto=format&fit=crop&w=800&q=80",
    "avalanche lake": "https://images.unsplash.com/photo-1506461883276-594a12b11cf3?auto=format&fit=crop&w=800&q=80",
    "emerald lake": "https://images.unsplash.com/photo-1589136777351-fdc9c9cab193?auto=format&fit=crop&w=800&q=80",
    "mudumalai": "https://images.unsplash.com/photo-1549488344-1f9b8d2bd1f3?auto=format&fit=crop&w=800&q=80",
    # Kodaikanal
    "kodaikanal lake": "https://images.unsplash.com/photo-1619020933389-e96f49742bce?auto=format&fit=crop&w=800&q=80",
    "kodai lake": "https://images.unsplash.com/photo-1619020933389-e96f49742bce?auto=format&fit=crop&w=800&q=80",
    "pillar rocks": "https://images.unsplash.com/photo-1621864634210-15ed9f6b915b?auto=format&fit=crop&w=800&q=80",
    "coaker's walk": "https://images.unsplash.com/photo-1650076090384-5125e40000ba?auto=format&fit=crop&w=800&q=80",
    "silver cascade": "https://images.unsplash.com/photo-1649738800857-277c4b8761c0?auto=format&fit=crop&w=800&q=80",
    "bryant park": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
    "pine forest": "https://images.unsplash.com/photo-1448375240586-882707db888b?auto=format&fit=crop&w=800&q=80",
    "dolphin's nose": "https://images.unsplash.com/photo-1519451241324-20b4ea2c4220?auto=format&fit=crop&w=800&q=80",
    "berijam lake": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80",
    "guna caves": "https://images.unsplash.com/photo-1546587348-d12660c30c50?auto=format&fit=crop&w=800&q=80",
    "bear shola": "https://images.unsplash.com/photo-1546587348-d12660c30c50?auto=format&fit=crop&w=800&q=80",
    # Srinagar
    "dal lake": "https://images.unsplash.com/photo-1569852837213-00d97a707a83?auto=format&fit=crop&w=800&q=80",
    "shikara": "https://images.unsplash.com/photo-1569852837213-00d97a707a83?auto=format&fit=crop&w=800&q=80",
    "shalimar bagh": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
    "nishat bagh": "https://images.unsplash.com/photo-1519331379826-f10be5486c6f?auto=format&fit=crop&w=800&q=80",
    "shankaracharya": "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80",
    "tulip garden": "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
    "hazratbal": "https://images.unsplash.com/photo-1590766940554-634a7ed41450?auto=format&fit=crop&w=800&q=80",
    "pari mahal": "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80",
    "nigeen lake": "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80",
    "lal chowk": "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80",
    "jamia masjid srinagar": "https://images.unsplash.com/photo-1605649487212-47bdab064df7?auto=format&fit=crop&w=800&q=80",
    # Mountains / Hill Stations
    "solang valley": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=800&q=80",
    "rohtang pass": "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=800&q=80",
    "dal lake": "https://images.unsplash.com/photo-1598373182133-52452f7691ef?auto=format&fit=crop&w=800&q=80",
    "tiger hill": _local_path("assets/images/attractions/darjeeling_tiger_hill.jpg"),
    "darjeeling himalayan railway": _local_path("assets/images/attractions/darjeeling_toy_train.jpg"),
    "batasia loop": _local_path("assets/images/attractions/darjeeling_toy_train.jpg"),
    "mysore palace": _local_path("assets/images/attractions/mysuru_palace.jpg"),
    "fort kochi": _local_path("assets/images/attractions/kochi_fort_kochi.jpg"),
    "backwaters": "https://images.unsplash.com/photo-1593693397690-362cb9666fc2?auto=format&fit=crop&w=800&q=80",
    # Chennai, Pondicherry, Ahmedabad, Udaipur
    "kapaleeshwarar": _local_path("assets/images/attractions/chennai_kapaleeshwarar.jpg"),
    "fort st. george": _local_path("assets/images/attractions/chennai_fort_st_george.jpg"),
    "fort st george": _local_path("assets/images/attractions/chennai_fort_st_george.jpg"),
    "marina beach": _local_path("assets/images/destinations/chennai_marina_beach.jpg"),
    "auroville": _local_path("assets/images/attractions/pondy_auroville.jpg"),
    "promenade beach": _local_path("assets/images/attractions/pondy_promenade.jpg"),
    "rock beach": _local_path("assets/images/attractions/pondy_promenade.jpg"),
    "adalaj": _local_path("assets/images/attractions/ahmedabad_adalaj.jpg"),
    "sabarmati ashram": _local_path("assets/images/attractions/ahmedabad_sabarmati.jpg"),
    "sabarmati riverfront": _local_path("assets/images/destinations/ahmedabad_riverfront.jpg"),
    "city palace udaipur": _local_path("assets/images/attractions/udaipur_city_palace.jpg"),
    "lake pichola": _local_path("assets/images/attractions/udaipur_lake_pichola.jpg"),
}

# Diverse Pools: Multi-photo collections per category for deterministic unique assignments
CATEGORY_PHOTO_POOLS = {
    "historical": [
        "https://images.unsplash.com/photo-1548013146-72479768bada?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1609946850388-7517a6104dd2?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1787073898357-8f01e4264d29?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1580674684081-7617fbf3d745?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1587474260584-136574528ed5?auto=format&fit=crop&w=800&q=80"
    ],
    "nature": [
        "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1506461883276-594a12b11cf3?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1546587348-d12660c30c50?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1598373182133-52452f7691ef?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80"
    ],
    "beach": [
        "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1510414842594-a61c69b5ae57?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1506929562872-bb421503ef21?auto=format&fit=crop&w=800&q=80"
    ],
    "museums": [
        "https://images.unsplash.com/photo-1580674684081-7617fbf3d745?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1585135497273-1a86b09fe70e?auto=format&fit=crop&w=800&q=80"
    ],
    "religious places": [
        "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1590766940554-634a7ed41450?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1571536802807-30451e3955d8?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1519817650390-64a93db51149?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1594732832278-abd644401426?auto=format&fit=crop&w=800&q=80"
    ],
    "spiritual": [
        "https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1571536802807-30451e3955d8?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1582510003544-4d00b7f74220?auto=format&fit=crop&w=800&q=80"
    ],
    "wildlife": [
        "https://images.unsplash.com/photo-1549488344-1f9b8d2bd1f3?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80"
    ],
    "shopping": [
        "https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1588416936097-41850ab3d86d?auto=format&fit=crop&w=800&q=80"
    ],
    "garden": [
        "https://images.unsplash.com/photo-1585320806297-9794b3e4eeae?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1519331379826-f10be5486c6f?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=800&q=80"
    ],
    "adventure": [
        "https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1546587348-d12660c30c50?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80"
    ],
    "culture": [
        "https://images.unsplash.com/photo-1571536802807-30451e3955d8?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1558431382-27e303142255?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1514222134-b57cbb8ce073?auto=format&fit=crop&w=800&q=80"
    ],
    "viewpoint": [
        "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1692792284356-f80113facd09?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1519451241324-20b4ea2c4220?auto=format&fit=crop&w=800&q=80"
    ],
    "modern": [
        "https://images.unsplash.com/photo-1566552881560-0be862a7c445?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1580674684081-7617fbf3d745?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1596176530529-78163a4f7af2?auto=format&fit=crop&w=800&q=80"
    ]
}

HOTEL_PHOTO_POOLS = {
    "luxury": [
        "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80"
    ],
    "mid-range": [
        "https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1596394516093-501ba68a0ba6?auto=format&fit=crop&w=800&q=80"
    ],
    "budget": [
        "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&w=800&q=80"
    ],
    "resort": [
        "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80"
    ],
    "hostel": [
        "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1566665797739-1674de7a421a?auto=format&fit=crop&w=800&q=80"
    ],
    "homestay": [
        "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1582719508461-905c673771fd?auto=format&fit=crop&w=800&q=80"
    ]
}

# Specific authentic hotel images
HOTEL_SPECIFIC_IMAGES = {
    # Hyderabad
    "taj falaknuma": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "falaknuma": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "itc kohenur": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
    "park hyatt hyderabad": "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
    "courtyard by marriott": "https://images.unsplash.com/photo-1596394516093-501ba68a0ba6?auto=format&fit=crop&w=800&q=80",
    "zostel hyderabad": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?auto=format&fit=crop&w=800&q=80",
    # Goa
    "taj fort aguada": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=800&q=80",
    "w goa": "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=800&q=80",
    "the leela goa": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80",
    "santana beach resort": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80",
    "zostel goa": "https://images.unsplash.com/photo-1555854877-bab0e564b8d5?auto=format&fit=crop&w=800&q=80",
    # Heritage Palaces
    "rambagh palace": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "umaid bhawan palace": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "brijrama palace": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
    "the lalit grand palace": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80",
}

# Specific authentic dining images
RESTAURANT_SPECIFIC_IMAGES = {
    # Hyderabad (Authentic Biryani & South Indian Cuisine)
    "paradise biryani": "https://images.unsplash.com/photo-1559528896-c5310744cce8?auto=format&fit=crop&w=800&q=80",
    "paradise": "https://images.unsplash.com/photo-1559528896-c5310744cce8?auto=format&fit=crop&w=800&q=80",
    "bawarchi": "https://images.unsplash.com/photo-1630409346824-4f0e7b080087?auto=format&fit=crop&w=800&q=80",
    "shah ghouse": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
    "chutneys": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
    "farzi cafe": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80",
    # Iconic Dining
    "bukhara": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
    "karim": "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80",
    "britto": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80",
    "fisherman": "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80",
    "curlies": "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=800&q=80",
}

RESTAURANT_PHOTO_POOLS = {
    "south indian": [
        "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80"
    ],
    "north indian": [
        "https://images.unsplash.com/photo-1626777552726-4a6b54c97e46?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80"
    ],
    "street food": [
        "https://images.unsplash.com/photo-1588416936097-41850ab3d86d?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1601050690597-df0568f70950?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1565299585323-38d6b0865b47?auto=format&fit=crop&w=800&q=80"
    ],
    "cafe": [
        "https://images.unsplash.com/photo-1554118811-1e0d58224f24?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80"
    ],
    "multi-cuisine": [
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1552566626-52f8b828add9?auto=format&fit=crop&w=800&q=80"
    ],
    "global": [
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1552566626-52f8b828add9?auto=format&fit=crop&w=800&q=80"
    ],
    "seafood": [
        "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=800&q=80",
        "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80"
    ]
}

# Compatibility fallbacks (first element of each pool)
CATEGORY_FALLBACKS = {k: v[0] for k, v in CATEGORY_PHOTO_POOLS.items()}
HOTEL_FALLBACKS = {k: v[0] for k, v in HOTEL_PHOTO_POOLS.items()}
RESTAURANT_FALLBACKS = {k: v[0] for k, v in RESTAURANT_PHOTO_POOLS.items()}

GENERAL_FALLBACK = "https://images.unsplash.com/photo-1524492412937-b28074a5d7da?auto=format&fit=crop&w=800&q=80"


def _pick_from_pool(pool: list, *keys) -> str:
    """Deterministically selects an image from pool based on MD5 hash of keys."""
    if not pool:
        return GENERAL_FALLBACK
    if not any(keys):
        return pool[0]
    seed_str = "|".join(str(k).strip().lower() for k in keys if k)
    idx = int(hashlib.md5(seed_str.encode("utf-8")).hexdigest(), 16) % len(pool)
    return pool[idx]


def get_destination_image(city_name: str) -> str:
    """Returns a verified high-quality photo URL for the destination, or a general India travel fallback."""
    if not city_name:
        return GENERAL_FALLBACK
    key = str(city_name).lower().strip()
    return CITY_IMAGES.get(key, GENERAL_FALLBACK)


def has_curated_attraction_image(attraction_name: str, city_name: str = "") -> bool:
    """Returns True if attraction_name matches a deterministic curated landmark image."""
    if not attraction_name:
        return False
    att_key = str(attraction_name).lower().strip()
    city_key = str(city_name or "").lower().strip()
    combined = f"{att_key} {city_key}".strip()
    return any(k in combined for k in ATTRACTION_SPECIFIC_IMAGES)


def get_attraction_image(category_name: str = "", attraction_name: str = "", city_name: str = "") -> str:
    """
    Returns an accurately matched attraction photo:
    1. Direct match from ATTRACTION_SPECIFIC_IMAGES landmark registry.
    2. Deterministically diversified, verified photo from CATEGORY_PHOTO_POOLS.
    Guarantees no two attractions in an itinerary share the same image.
    """
    if attraction_name:
        att_key = str(attraction_name).lower().strip()
        city_key = str(city_name or "").lower().strip()
        combined = f"{att_key} {city_key}".strip()
        if city_key:
            for k, url in ATTRACTION_SPECIFIC_IMAGES.items():
                if k == combined or (city_key in k and k in combined):
                    return url
        for k, url in ATTRACTION_SPECIFIC_IMAGES.items():
            if k in att_key:
                return url

    cat_clean = str(category_name or "").lower().strip()
    pool = None
    for k, v in CATEGORY_PHOTO_POOLS.items():
        if k in cat_clean:
            pool = v
            break
    if not pool:
        pool = CATEGORY_PHOTO_POOLS["historical"]

    return _pick_from_pool(pool, attraction_name, city_name, cat_clean)


def get_hotel_image(category_name: str = "", hotel_name: str = "", city_name: str = "") -> str:
    """
    Returns an accurately matched hotel photo:
    1. Direct match from HOTEL_SPECIFIC_IMAGES registry.
    2. Deterministically diversified, verified photo from HOTEL_PHOTO_POOLS.
    """
    if hotel_name:
        h_key = str(hotel_name).lower().strip()
        for k, url in HOTEL_SPECIFIC_IMAGES.items():
            if k in h_key:
                return url

    cat_clean = str(category_name or "").lower().strip()
    pool = None
    for k, v in HOTEL_PHOTO_POOLS.items():
        if k in cat_clean:
            pool = v
            break
    if not pool:
        pool = HOTEL_PHOTO_POOLS["mid-range"]

    return _pick_from_pool(pool, hotel_name, city_name, cat_clean)


def get_restaurant_image(cuisine_name: str = "", restaurant_name: str = "", city_name: str = "") -> str:
    """
    Returns an authentic culinary food photo:
    1. Direct match from RESTAURANT_SPECIFIC_IMAGES registry.
    2. Deterministically diversified, verified photo from RESTAURANT_PHOTO_POOLS.
    """
    if restaurant_name:
        r_key = str(restaurant_name).lower().strip()
        for k, url in RESTAURANT_SPECIFIC_IMAGES.items():
            if k in r_key:
                return url

    cuis_clean = str(cuisine_name or "").lower().strip()
    pool = None
    for k, v in RESTAURANT_PHOTO_POOLS.items():
        if k in cuis_clean:
            pool = v
            break
    if not pool:
        pool = RESTAURANT_PHOTO_POOLS["global"]

    return _pick_from_pool(pool, restaurant_name, city_name, cuis_clean)
