import streamlit as st
import re
import json
import os
DEMO_DIR = os.path.dirname(os.path.abspath(__file__))
DUMMY_FACILITY_RULES = os.path.join(DEMO_DIR, "sample_data", "dummy_facility_rules.csv")
DUMMY_SHIPPING_RULES = os.path.join(DEMO_DIR, "sample_data", "dummy_shipping_rules.csv")
DUMMY_VALIDATOR_EXAMPLE = "#{#saleOrder.channel.code == 'DEMO_STORE' and #saleOrder.paymentMethod.code == 'COD' or #saleOrder.channel.code == 'DEMO_MARKET'}"
DUMMY_DECODER_EXAMPLE = ("#{T(com.orderhub.core.utils.StringUtils).equalsAny(#saleOrder.channel.code, 'DEMO_STORE', 'DEMO_MARKET') and "
                         "#allocationCriteria.hasCompleteShortTermInventory() and "
                         "!T(com.orderhub.core.utils.StringUtils).equalsAny(#saleOrderItem.shippingAddress.stateCode, 'GA') and "
                         "#saleOrder.saleOrderItems.^[itemType.hasAnyTag('Premium')] != null}")
DUMMY_CF_CHECK_EXAMPLE = """[
  {"Gift Note ": "#{T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, 'note')}"},
  {"Region_Code": "WEST"},
  {"Order_Tag": "#{T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, 'Tags')}"},
  {"Courier_Preference": "#{#saleOrderJson.get('note_attributes').^[get('name').equals('Courier')]?.get('value')?.getAsString()}"}
]"""
DUMMY_CF_EXISTING_EXAMPLE = """[{"Order_Tag": "#{T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, 'tags')}"}]"""
DUMMY_OC_CHECK_EXAMPLE = """{
  "SALEORDER.PRIORITY": "high",
  "SALEORDER.NDDSDD": "x",
  "SALEORDER.TOTALSTORECREDIT": "#{#saleOrderJson.get('note') != null ? '1' : ''}"
}"""
DUMMY_OC_EXISTING_EXAMPLE = """{"SALEORDER.VERIFICATIONREQUIRED": "false"}"""
DEMO_ABOUT = """**What this is.** A portfolio demo of an order-routing rule builder: it turns point-and-click choices into allocation rules,
custom-field mappings and order customisations, and it checks rules for common mistakes.

**About the data.** Everything here is **dummy data**. The platform name *OrderHub*, the channels (`DEMO_STORE`, `DEMO_MARKET`, `DEMO_B2B`),
tags, rules, pincodes, orders and customisations are all invented. No real company, customer, order or rule data is used, and the rules generated here are
illustrative only — they are not meant for any real system.

**Try it.** Build a rule in *Facility* or *Shipping*, or open *Tools* and use **Load a dummy example** / **Use the built-in dummy rules file**.
The sample files are in the repository's `sample_data/` folder."""

# =====================================================================
# COUNTRY / STATE / CITY DATA
# =====================================================================

COUNTRY_STATE_DATA = {
    "AE": {"name": "United Arab Emirates", "states": [("AJ","Ajman"),("AZ","Abu Dhabi"),("DU","Dubai"),("FU","Fujairah"),("RK","Ras al-Khaimah"),("SH","Sharjah"),("UQ","Umm Al Quwain")]},
    "BH": {"name": "Bahrain", "states": [("13","Al 'Asimah"),("14","Al Janubiyah"),("15","Al Muharraq"),("17","Ash Shamaliyah")]},
    "IN": {"name": "India", "states": [
        ("AN","Andaman & Nicobar Islands"),("AP","Andhra Pradesh (Old)"),("AD","Andhra Pradesh"),
        ("AR","Arunachal Pradesh"),("AS","Assam"),("BR","Bihar"),("CH","Chandigarh"),
        ("CT","Chhattisgarh"),("DN","Dadra and Nagar Haveli and Daman and Diu"),
        ("DD","Daman & Diu"),("DL","Delhi"),("GA","Goa"),("GJ","Gujarat"),
        ("HR","Haryana"),("HP","Himachal Pradesh"),("JK","Jammu & Kashmir"),
        ("JH","Jharkhand"),("KA","Karnataka"),("KL","Kerala"),("LA","Ladakh"),
        ("LD","Lakshadweep"),("MP","Madhya Pradesh"),("MH","Maharashtra"),
        ("MN","Manipur"),("ML","Meghalaya"),("MZ","Mizoram"),("NL","Nagaland"),
        ("OR","Odisha"),("PB","Punjab"),("PY","Puducherry"),("RJ","Rajasthan"),
        ("SK","Sikkim"),("TN","Tamil Nadu"),("TL","Telangana"),("TR","Tripura"),
        ("UP","Uttar Pradesh"),("UT","Uttarakhand"),("WB","West Bengal"),
    ]},
    "KW": {"name": "Kuwait", "states": [("AH","Al Ahmadi"),("FA","Al Farwaniyah"),("JA","Al Jahra"),("KU","Al Kuwayt"),("HA","Hawalli"),("MU","Mubarak Al-Kabeer")]},
    "LK": {"name": "Sri Lanka", "states": [
        ("11","Colombo"),("12","Gampaha"),("13","Kalutara"),("21","Kandy"),
        ("22","Matale"),("23","Nuwara Eliya"),("31","Galle"),("32","Matara"),
        ("33","Hambantota"),("41","Jaffna"),("42","Kilinochchi"),("43","Mannar"),
        ("44","Mullaitivu"),("45","Vavuniya"),("51","Batticaloa"),("52","Ampara"),
        ("53","Trincomalee"),("61","Kurunegala"),("62","Puttalam"),("71","Anuradhapura"),
        ("72","Polonnaruwa"),("81","Badulla"),("82","Monaragala"),("91","Ratnapura"),("92","Kegalle"),
    ]},
    "OM": {"name": "Oman", "states": [("BA","Al Batinah North"),("BJ","Janub al Batinah"),("BS","Shamal al Batinah"),("BU","Al Buraymi"),("DA","Ad Dakhiliyah"),("MA","Masqat"),("MU","Musandam"),("SH","Ash Sharqiyah North"),("SS","Ash Sharqiyah South"),("WU","Al Wusta"),("ZA","Az Zahirah")]},
    "QA": {"name": "Qatar", "states": [("DA","Ad Dawhah"),("KH","Al Khawr"),("MS","Ash Shahaniyah"),("RA","Ar Rayyan"),("SH","Ash Shihaniyah"),("US","Umm Salal"),("WA","Al Wakrah"),("ZA","Az Za'ayin")]},
    "SA": {"name": "Saudi Arabia", "states": [("01","Ar Riyad"),("02","Makkah al Mukarramah"),("03","Al Madinah al Munawwarah"),("04","Ash Sharqiyah"),("05","Al Qasim"),("06","Ha'il"),("07","Tabuk"),("08","Al Hudud ash Shamaliyah"),("09","Jizan"),("10","Najran"),("11","Al Bahah"),("12","Al Jawf"),("14","Asir")]},
    "US": {"name": "United States", "states": [
        ("AL","Alabama"),("AK","Alaska"),("AZ","Arizona"),("AR","Arkansas"),("CA","California"),
        ("CO","Colorado"),("CT","Connecticut"),("DE","Delaware"),("FL","Florida"),("GA","Georgia"),
        ("HI","Hawaii"),("ID","Idaho"),("IL","Illinois"),("IN","Indiana"),("IA","Iowa"),
        ("KS","Kansas"),("KY","Kentucky"),("LA","Louisiana"),("ME","Maine"),("MD","Maryland"),
        ("MA","Massachusetts"),("MI","Michigan"),("MN","Minnesota"),("MS","Mississippi"),
        ("MO","Missouri"),("MT","Montana"),("NE","Nebraska"),("NV","Nevada"),("NH","New Hampshire"),
        ("NJ","New Jersey"),("NM","New Mexico"),("NY","New York"),("NC","North Carolina"),
        ("ND","North Dakota"),("OH","Ohio"),("OK","Oklahoma"),("OR","Oregon"),("PA","Pennsylvania"),
        ("RI","Rhode Island"),("SC","South Carolina"),("SD","South Dakota"),("TN","Tennessee"),
        ("TX","Texas"),("UT","Utah"),("VT","Vermont"),("VA","Virginia"),("WA","Washington"),
        ("WV","West Virginia"),("WI","Wisconsin"),("WY","Wyoming"),("DC","District of Columbia"),
        ("AS","American Samoa"),("GU","Guam"),("MP","Northern Mariana Islands"),
        ("PR","Puerto Rico"),("VI","U.S. Virgin Islands"),
    ]},
}

# Major Indian cities for multiselect
INDIA_CITIES = sorted([
    "Agra","Ahmedabad","Ajmer","Aligarh","Allahabad","Amritsar","Aurangabad",
    "Bangalore","Bareilly","Bhopal","Bhubaneswar","Chandigarh","Chennai","Coimbatore",
    "Delhi","Dehradun","Dhanbad","Durgapur","Faridabad","Ghaziabad","Gurgaon",
    "Guwahati","Gwalior","Hubli","Hyderabad","Indore","Jabalpur","Jaipur",
    "Jalandhar","Jammu","Jodhpur","Kanpur","Kochi","Kolkata","Kozhikode",
    "Lucknow","Ludhiana","Madurai","Mangalore","Meerut","Mumbai","Mysore",
    "Nagpur","Nashik","Noida","Patna","Pune","Raipur","Rajkot","Ranchi",
    "Srinagar","Surat","Thiruvananthapuram","Tiruchirappalli","Udaipur",
    "Vadodara","Varanasi","Vijayawada","Visakhapatnam",
])

COUNTRY_OPTIONS = {cc: f"{cc} — {data['name']}" for cc, data in COUNTRY_STATE_DATA.items()}
ALL_COUNTRY_OPTIONS = [""] + list(COUNTRY_OPTIONS.keys())

def get_state_options(country_code):
    if not country_code or country_code not in COUNTRY_STATE_DATA:
        return []
    return [f"{code} — {name}" for code, name in COUNTRY_STATE_DATA[country_code]["states"]]

def extract_state_codes(selected_states):
    return [s.split(" — ")[0].strip() for s in selected_states if s]


def parse_code_list(raw, upper=False, split_spaces=True):
    """Turn typed / pasted text into a clean list: split on commas, semicolons, new lines (and spaces), drop blanks and repeats."""
    if not raw:
        return []
    parts = re.split(r"[,;\n\r\t ]+" if split_spaces else r"[,;\n\r\t]+", raw)
    out = []
    for p in parts:
        p = p.strip().upper() if upper else p.strip()
        if p and p not in out:
            out.append(p)
    return out


def state_input(prefix):
    """State codes: choose from a list, or type / paste them. Returns the codes as one comma-separated string."""
    mode = st.radio("Enter states by", ["list", "type"], horizontal=True, key=f"{prefix}_state_mode",
        format_func=lambda x: "Choose from list" if x == "list" else "Type or paste codes",
        help="Choose from list: pick states one by one.\n\nType or paste codes: enter the codes yourself, separated by commas, spaces or new lines — quicker for a long list.")
    country = st.selectbox("Country (to load states)" if mode == "list" else "Country (optional — only used to check your codes)",
        options=ALL_COUNTRY_OPTIONS, format_func=lambda x: "— Select country —" if x == "" else COUNTRY_OPTIONS[x], key=f"{prefix}_state_cc")
    if mode == "list":
        selected = []
        if country:
            selected = st.multiselect("State(s)", options=get_state_options(country), key=f"{prefix}_state_multi",
                help="Type to search. Select one or multiple states.")
        return ",".join(extract_state_codes(selected))
    raw = st.text_area("State code(s)", key=f"{prefix}_state_manual", height=80,
        placeholder="e.g. MH, KA, GJ, DL   (commas, spaces or new lines)")
    codes = parse_code_list(raw, upper=True)
    if country in COUNTRY_STATE_DATA:
        known, where = {c for c, _ in COUNTRY_STATE_DATA[country]["states"]}, "the selected country"
    else:
        known, where = {c for d in COUNTRY_STATE_DATA.values() for c, _ in d["states"]}, "any known country"
    if codes:
        st.caption(f"{len(codes)} state code(s) entered (capital letters applied).")
    unknown = [c for c in codes if c not in known]
    if unknown:
        st.warning(f"Not found in {where}: {', '.join(unknown)}. Check for typos — the rule uses the codes exactly as typed.")
    return ",".join(codes)

# =====================================================================
# PAGE CONFIG
# =====================================================================

st.set_page_config(
    page_title="Order Rule Engine · Demo",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Blue Eclipse Premium UI ───────────────────────────────────────────
st.markdown("""
<style>
/* ═══════════════════════════════════════════════════
   BLUE ECLIPSE — Premium Design System
   Palette: #0F0E47 · #272757 · #505081 · #8686AC
   ═══════════════════════════════════════════════════ */

@import url('https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,300;0,14..32,400;0,14..32,500;0,14..32,600;0,14..32,700;0,14..32,800&display=swap');

/* ── CSS Variables ── */
:root {
  --navy:       #0F0E47;
  --navy-mid:   #272757;
  --slate:      #505081;
  --lavender:   #8686AC;
  --surface:    #F8F8FC;
  --white:      #FFFFFF;
  --border:     rgba(80,80,129,0.18);
  --border-soft: rgba(80,80,129,0.10);
  --text-main:  #1a1a3e;
  --text-sub:   #505081;
  --text-muted: #8686AC;
  --accent:     #272757;
  --accent-glow: rgba(39,39,87,0.12);
}

/* ── Base Reset ── */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    -webkit-font-smoothing: antialiased !important;
    color: var(--text-main) !important;
}

/* ── Hide Streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden !important; }

/* ── Page container ── */
.block-container {
    padding-top: 0 !important;
    padding-bottom: 4rem !important;
    max-width: 1080px !important;
}

/* ─────────────────────────────────────────────────
   ANIMATIONS & TRANSITIONS
   ───────────────────────────────────────────────── */

@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}

@keyframes fadeIn {
    from { opacity: 0; }
    to   { opacity: 1; }
}

@keyframes shimmer {
    0%   { background-position: -200% center; }
    100% { background-position: 200% center; }
}

@keyframes pulseGlow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(39,39,87,0); }
    50%       { box-shadow: 0 0 0 6px rgba(39,39,87,0.08); }
}

/* Apply entrance animation to main content blocks */
.element-container {
    animation: fadeSlideIn 0.4s cubic-bezier(0.22,0.61,0.36,1) both;
    animation-delay: 0.03s;
    transition: opacity 0.3s ease;
}

/* ─────────────────────────────────────────────────
   APP HEADER
   ───────────────────────────────────────────────── */

.app-header {
    background: linear-gradient(135deg, var(--navy) 0%, var(--navy-mid) 60%, #3a3a7a 100%);
    border-radius: 18px;
    padding: 2rem 2.2rem;
    margin-bottom: 2rem;
    margin-top: 1rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    animation: fadeSlideIn 0.5s cubic-bezier(0.22,0.61,0.36,1) both;
    position: relative;
    overflow: hidden;
}

.app-header::before {
    content: '';
    position: absolute;
    top: -40%;
    right: -10%;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(134,134,172,0.15) 0%, transparent 70%);
    pointer-events: none;
}

.app-header::after {
    content: '';
    position: absolute;
    bottom: -60%;
    left: 15%;
    width: 200px;
    height: 200px;
    background: radial-gradient(circle, rgba(80,80,129,0.2) 0%, transparent 70%);
    pointer-events: none;
}

.header-left { display: flex; align-items: center; gap: 16px; z-index: 1; }

.header-logo {
    width: 48px; height: 48px;
    background: rgba(255,255,255,0.12);
    border: 1px solid rgba(255,255,255,0.2);
    border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px;
    backdrop-filter: blur(8px);
    flex-shrink: 0;
    transition: transform 0.25s ease;
}
.header-logo:hover { transform: rotate(-5deg) scale(1.05); }

.header-title {
    color: #ffffff !important;
    font-size: 1.35rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    margin: 0 !important;
    line-height: 1.2 !important;
}

.header-sub {
    color: rgba(255,255,255,0.55) !important;
    font-size: 0.72rem !important;
    font-weight: 400 !important;
    letter-spacing: 0.04em !important;
    margin-top: 3px !important;
    text-transform: uppercase !important;
}

.header-badge {
    z-index: 1;
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.18);
    border-radius: 20px;
    padding: 5px 14px;
    color: rgba(255,255,255,0.7) !important;
    font-size: 0.68rem !important;
    font-weight: 500 !important;
    letter-spacing: 0.06em !important;
    text-transform: uppercase !important;
    backdrop-filter: blur(6px);
}

/* ─────────────────────────────────────────────────
   MODULE SELECTOR
   ───────────────────────────────────────────────── */

.module-selector-wrap {
    background: var(--white);
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 1px 4px rgba(15,14,71,0.05);
    animation: fadeSlideIn 0.4s 0.1s cubic-bezier(0.22,0.61,0.36,1) both;
}

/* ─────────────────────────────────────────────────
   SECTION BOXES  — the D2 group containers
   ───────────────────────────────────────────────── */

/* ── Page tint background ── */
.stApp { background: #eeeef6 !important; }
[data-testid="stAppViewContainer"] { background: #eeeef6 !important; }

/* ── Section boxes ── */
.section-box {
    background: #ffffff;
    border: 1px solid rgba(39,39,87,0.10);
    border-radius: 16px;
    padding: 1.6rem 1.8rem 1.2rem;
    margin-bottom: 1.4rem;
    box-shadow: 0 2px 16px rgba(15,14,71,0.05);
    transition: box-shadow 0.3s cubic-bezier(0.22,0.61,0.36,1), transform 0.3s cubic-bezier(0.22,0.61,0.36,1);
    animation: fadeSlideIn 0.5s cubic-bezier(0.22,0.61,0.36,1) both;
    position: relative;
    overflow: visible;
}
.section-box::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 4px; height: 100%;
    background: linear-gradient(180deg, #0F0E47, #505081);
    border-radius: 16px 0 0 16px;
}
.section-box:hover {
    box-shadow: 0 8px 32px rgba(15,14,71,0.11);
    transform: translateY(-2px);
}

.section-box-grey {
    background: #f5f5fb;
    border: 1px solid rgba(39,39,87,0.08);
    border-radius: 16px;
    padding: 1.6rem 1.8rem 1.2rem;
    margin-bottom: 1.4rem;
    box-shadow: 0 1px 8px rgba(15,14,71,0.03);
    transition: box-shadow 0.3s ease;
    animation: fadeSlideIn 0.5s cubic-bezier(0.22,0.61,0.36,1) both;
    position: relative;
}
.section-box-grey::before {
    content: '';
    position: absolute;
    top: 0; left: 0;
    width: 4px; height: 100%;
    background: linear-gradient(180deg, #505081, #8686AC);
    border-radius: 16px 0 0 16px;
}

/* ── Section heading — large & prominent ── */
.sec-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin: 0 0 1rem 0;
    padding-bottom: 0.7rem;
    border-bottom: 2px solid rgba(39,39,87,0.10);
}
.sec-title {
    font-size: 1.1rem !important;
    font-weight: 900 !important;
    letter-spacing: 0.05em !important;
    color: #0F0E47 !important;
    text-transform: uppercase !important;
    line-height: 1 !important;
}
.sec-heading {
    font-size: 1.1rem !important;
    font-weight: 900 !important;
    letter-spacing: 0.05em !important;
    color: #0F0E47 !important;
    margin: 0 0 0.1rem 0 !important;
    padding: 0 !important;
    display: block;
    text-transform: uppercase;
}
.sec-line {
    border: none !important;
    border-top: 2px solid rgba(39,39,87,0.09) !important;
    margin: 0.3rem 0 1.1rem 0 !important;
}

/* ── h4 fallback ── */
h4 {
    font-size: 1.0rem !important;
    font-weight: 800 !important;
    letter-spacing: 0.03em !important;
    text-transform: uppercase !important;
    color: #0F0E47 !important;
    margin-bottom: 0 !important;
    margin-top: 0 !important;
}

/* ─────────────────────────────────────────────────
   DIVIDER
   ───────────────────────────────────────────────── */

hr {
    border: none !important;
    border-top: 1px solid var(--border-soft) !important;
    margin: 0.5rem 0 1.1rem 0 !important;
}

/* ─────────────────────────────────────────────────
   TYPOGRAPHY
   ───────────────────────────────────────────────── */

.stCaption, [data-testid="stCaptionContainer"] p {
    font-size: 0.71rem !important;
    color: var(--text-muted) !important;
    margin-bottom: 0.6rem !important;
    font-weight: 400 !important;
    letter-spacing: 0.01em !important;
}

.stMarkdown p strong {
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    color: var(--text-main) !important;
    letter-spacing: 0.01em !important;
}

/* ─────────────────────────────────────────────────
   INPUTS
   ───────────────────────────────────────────────── */

input[type="text"], textarea {
    border-radius: 9px !important;
    border: 1px solid var(--border) !important;
    font-size: 0.82rem !important;
    font-family: 'Inter', sans-serif !important;
    color: var(--text-main) !important;
    background: var(--white) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}
input[type="text"]:focus, textarea:focus {
    border-color: var(--navy-mid) !important;
    box-shadow: 0 0 0 3px rgba(39,39,87,0.08) !important;
    outline: none !important;
}
input[type="text"]::placeholder, textarea::placeholder {
    color: var(--lavender) !important;
    font-size: 0.78rem !important;
}

/* ─────────────────────────────────────────────────
   SELECTBOX & MULTISELECT
   ───────────────────────────────────────────────── */

.stSelectbox > div > div {
    border-radius: 9px !important;
    border: 1px solid var(--border) !important;
    font-size: 0.82rem !important;
    background: var(--white) !important;
    transition: border-color 0.2s ease !important;
}
.stSelectbox > div > div:focus-within {
    border-color: var(--navy-mid) !important;
    box-shadow: 0 0 0 3px rgba(39,39,87,0.08) !important;
}

.stMultiSelect > div > div {
    border-radius: 9px !important;
    border: 1px solid var(--border) !important;
    font-size: 0.82rem !important;
    background: var(--white) !important;
}
.stMultiSelect [data-baseweb="tag"] {
    border-radius: 6px !important;
    background: rgba(39,39,87,0.09) !important;
    color: var(--navy-mid) !important;
    font-size: 0.74rem !important;
    font-weight: 500 !important;
    border: 1px solid rgba(39,39,87,0.15) !important;
}

/* ─────────────────────────────────────────────────
   CHECKBOX
   ───────────────────────────────────────────────── */

.stCheckbox label {
    font-size: 0.81rem !important;
    font-weight: 500 !important;
    color: var(--text-main) !important;
    gap: 9px !important;
    transition: color 0.15s ease !important;
}
.stCheckbox label:hover { color: var(--navy-mid) !important; }
.stCheckbox label span { font-size: 0.81rem !important; }

/* ─────────────────────────────────────────────────
   RADIO
   ───────────────────────────────────────────────── */

.stRadio label {
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    color: var(--text-main) !important;
    transition: color 0.15s ease !important;
}
.stRadio [data-testid="stMarkdownContainer"] p {
    font-size: 0.8rem !important;
}

/* ─────────────────────────────────────────────────
   BUTTONS
   ───────────────────────────────────────────────── */

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--navy) 0%, var(--navy-mid) 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.8rem !important;
    letter-spacing: 0.02em !important;
    box-shadow: 0 3px 14px rgba(15,14,71,0.25) !important;
    transition: all 0.22s cubic-bezier(0.22,0.61,0.36,1) !important;
    position: relative !important;
    overflow: hidden !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 6px 24px rgba(15,14,71,0.35) !important;
    transform: translateY(-2px) !important;
}
.stButton > button[kind="primary"]:active {
    transform: translateY(0) !important;
    box-shadow: 0 2px 8px rgba(15,14,71,0.2) !important;
}

.stButton > button:not([kind="primary"]) {
    border-radius: 9px !important;
    font-size: 0.81rem !important;
    font-weight: 500 !important;
    border: 1px solid var(--border) !important;
    transition: all 0.18s ease !important;
    color: var(--text-main) !important;
}
.stButton > button:not([kind="primary"]):hover {
    border-color: var(--navy-mid) !important;
    color: var(--navy-mid) !important;
    background: rgba(39,39,87,0.04) !important;
    transform: translateY(-1px) !important;
}

.stDownloadButton > button {
    border-radius: 9px !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    border: 1px solid var(--border) !important;
    transition: all 0.18s ease !important;
}
.stDownloadButton > button:hover {
    border-color: var(--navy-mid) !important;
    color: var(--navy-mid) !important;
    transform: translateY(-1px) !important;
}

/* ─────────────────────────────────────────────────
   CODE BLOCK
   ───────────────────────────────────────────────── */

.stCode, [data-testid="stCode"] {
    border-radius: 12px !important;
    border: 1px solid var(--border-soft) !important;
    font-size: 0.8rem !important;
    animation: fadeIn 0.3s ease both !important;
}
[data-testid="stCode"] pre {
    border-radius: 12px !important;
    background: #f0f0f8 !important;
}
[data-testid="stCode"] code {
    color: #0F0E47 !important;
    font-size: 0.8rem !important;
}

/* ─────────────────────────────────────────────────
   EXPANDER
   ───────────────────────────────────────────────── */

.streamlit-expanderHeader {
    border-radius: 9px !important;
    font-size: 0.79rem !important;
    font-weight: 500 !important;
    background: rgba(39,39,87,0.04) !important;
    border: 1px solid var(--border-soft) !important;
    color: var(--text-sub) !important;
    transition: background 0.18s ease !important;
}
.streamlit-expanderHeader:hover {
    background: rgba(39,39,87,0.07) !important;
}
.streamlit-expanderContent {
    border-radius: 0 0 9px 9px !important;
    border: 1px solid var(--border-soft) !important;
    border-top: none !important;
    background: var(--surface) !important;
}

/* ─────────────────────────────────────────────────
   ALERT / INFO / SUCCESS / ERROR BOXES
   ───────────────────────────────────────────────── */

.stAlert {
    border-radius: 11px !important;
    font-size: 0.8rem !important;
    border: none !important;
    animation: fadeSlideIn 0.3s ease both !important;
}
[data-testid="stNotification"] {
    border-radius: 11px !important;
    font-size: 0.8rem !important;
}

/* ─────────────────────────────────────────────────
   TABS
   ───────────────────────────────────────────────── */

.stTabs [data-baseweb="tab-list"] {
    gap: 3px !important;
    background: rgba(39,39,87,0.06) !important;
    border-radius: 11px !important;
    padding: 4px !important;
    border-bottom: none !important;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px !important;
    font-size: 0.79rem !important;
    font-weight: 500 !important;
    padding: 7px 16px !important;
    color: var(--text-muted) !important;
    border: none !important;
    transition: all 0.18s ease !important;
    letter-spacing: 0.01em !important;
}
.stTabs [data-baseweb="tab"]:hover {
    color: var(--navy-mid) !important;
    background: rgba(39,39,87,0.06) !important;
}
.stTabs [aria-selected="true"] {
    background: var(--white) !important;
    color: var(--navy-mid) !important;
    font-weight: 600 !important;
    box-shadow: 0 1px 8px rgba(15,14,71,0.10) !important;
}

/* ─────────────────────────────────────────────────
   SELECTBOX LABEL
   ───────────────────────────────────────────────── */

.stSelectbox label {
    font-size: 0.8rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    color: var(--text-main) !important;
}

/* ─────────────────────────────────────────────────
   METRICS
   ───────────────────────────────────────────────── */

[data-testid="metric-container"] {
    background: var(--white) !important;
    border: 1px solid var(--border-soft) !important;
    border-radius: 12px !important;
    padding: 14px 18px !important;
    box-shadow: 0 1px 4px rgba(15,14,71,0.05) !important;
    transition: box-shadow 0.2s ease !important;
}
[data-testid="metric-container"]:hover {
    box-shadow: 0 3px 12px rgba(15,14,71,0.10) !important;
}
[data-testid="metric-container"] label {
    font-size: 0.7rem !important;
    font-weight: 600 !important;
    color: var(--text-muted) !important;
    letter-spacing: 0.05em !important;
    text-transform: uppercase !important;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 1.8rem !important;
    font-weight: 700 !important;
    color: var(--navy-mid) !important;
    letter-spacing: -0.02em !important;
}

/* ─────────────────────────────────────────────────
   DATAFRAME
   ───────────────────────────────────────────────── */

.stDataFrame {
    border-radius: 12px !important;
    border: 1px solid var(--border-soft) !important;
    overflow: hidden !important;
    box-shadow: 0 1px 4px rgba(15,14,71,0.05) !important;
}

/* ─────────────────────────────────────────────────
   FILE UPLOADER
   ───────────────────────────────────────────────── */

[data-testid="stFileUploader"] { border-radius: 12px !important; }
[data-testid="stFileUploadDropzone"] {
    border-radius: 12px !important;
    border: 1.5px dashed var(--border) !important;
    background: var(--surface) !important;
    transition: all 0.2s ease !important;
}
[data-testid="stFileUploadDropzone"]:hover {
    border-color: var(--navy-mid) !important;
    background: rgba(39,39,87,0.03) !important;
}

/* ─────────────────────────────────────────────────
   RULE TYPE TOGGLE (Forward / Reverse)
   ───────────────────────────────────────────────── */

.rule-type-bar {
    display: flex;
    gap: 10px;
    margin-bottom: 1.4rem;
}
.rule-type-option {
    flex: 1;
    padding: 12px 16px;
    border-radius: 12px;
    border: 1.5px solid var(--border);
    background: var(--white);
    cursor: pointer;
    transition: all 0.22s cubic-bezier(0.22,0.61,0.36,1);
    text-align: center;
}
.rule-type-option.active-fwd {
    border-color: var(--navy-mid);
    background: rgba(39,39,87,0.05);
    box-shadow: 0 2px 10px rgba(15,14,71,0.10);
}
.rule-type-option.active-rev {
    border-color: #7c3aed;
    background: rgba(124,58,237,0.05);
    box-shadow: 0 2px 10px rgba(124,58,237,0.12);
}
.rule-type-option .rt-icon { font-size: 1.3rem; margin-bottom: 4px; }
.rule-type-option .rt-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--text-main);
    letter-spacing: 0.01em;
}
.rule-type-option .rt-sub {
    font-size: 0.68rem;
    color: var(--text-muted);
    margin-top: 2px;
}

/* ─────────────────────────────────────────────────
   STATUS BANNERS (Forward / Reverse active)
   ───────────────────────────────────────────────── */

.banner-fwd {
    background: rgba(39,39,87,0.05);
    border: 1px solid rgba(39,39,87,0.15);
    border-left: 3px solid var(--navy-mid);
    border-radius: 9px;
    padding: 9px 14px;
    margin-bottom: 1.2rem;
    font-size: 0.78rem;
    color: var(--navy-mid);
    font-weight: 500;
    animation: fadeSlideIn 0.3s ease both;
}
.banner-rev {
    background: rgba(124,58,237,0.05);
    border: 1px solid rgba(124,58,237,0.18);
    border-left: 3px solid #7c3aed;
    border-radius: 9px;
    padding: 9px 14px;
    margin-bottom: 1.2rem;
    font-size: 0.78rem;
    color: #7c3aed;
    font-weight: 500;
    animation: fadeSlideIn 0.3s ease both;
}

/* ─────────────────────────────────────────────────
   FOOTER / CREATOR CREDIT
   ───────────────────────────────────────────────── */

.app-footer {
    margin-top: 3rem;
    padding: 1.4rem 0 0.6rem;
    border-top: 1px solid var(--border-soft);
    display: flex;
    align-items: center;
    justify-content: space-between;
    animation: fadeIn 0.5s 0.3s ease both;
}
.footer-credit {
    font-size: 0.7rem;
    color: var(--text-muted);
    letter-spacing: 0.02em;
}
.footer-credit span {
    color: var(--navy-mid);
    font-weight: 600;
}
.footer-version {
    font-size: 0.65rem;
    color: var(--lavender);
    letter-spacing: 0.04em;
    text-transform: uppercase;
}

/* ─────────────────────────────────────────────────
   SIDEBAR HIDDEN
   ───────────────────────────────────────────────── */

section[data-testid="stSidebar"] { display: none !important; }

</style>
""", unsafe_allow_html=True)

# ── App Header ────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <div class="header-left">
    <div class="header-logo">⚡</div>
    <div>
      <div class="header-title">Order Rule Engine</div>
      <div class="header-sub">Facility &nbsp;·&nbsp; Shipping &nbsp;·&nbsp; Customization &nbsp;·&nbsp; Inventory &nbsp;·&nbsp; Tools &nbsp;·&nbsp; Demo</div>
    </div>
  </div>
  <div class="header-badge">DEMO</div>
</div>
""", unsafe_allow_html=True)
st.markdown("""
<style>
/* ===== UI v2: readable on phones and in dark mode, no flicker on tap ===== */
/* 'only light' also stops a phone browser's own dark mode from re-colouring the page */
:root { color-scheme: only light !important; }
.stApp { color-scheme: only light; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: #eeeef6 !important; }
.block-container { animation: fadeIn 0.35s ease both; }
.element-container, [data-testid="stElementContainer"], .stAlert, [data-testid="stAlert"], [data-testid="stCode"], .section-box, .section-box-grey { animation: none !important; }
[data-stale="true"] { opacity: 0.8 !important; }

/* text is always dark on the light page */
.stApp [data-testid="stWidgetLabel"], .stApp [data-testid="stWidgetLabel"] *, .stApp [data-testid="stCheckbox"] label, .stApp [data-testid="stCheckbox"] label *,
.stApp [data-testid="stRadio"] label, .stApp [data-testid="stRadio"] label * { color: #1a1a3e !important; }
.stApp [data-testid="stMarkdownContainer"] p, .stApp [data-testid="stMarkdownContainer"] li { color: #1a1a3e; }

/* expander headers (such as 'About this demo') stay readable */
.stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary *, .stApp details summary, .stApp details summary * { color: #272757 !important; }
.stApp [data-testid="stExpander"] summary svg, .stApp details summary svg { fill: #272757 !important; color: #272757 !important; }

/* tick boxes and radio options: bigger tap area */
.stApp [data-testid="stCheckbox"] label, .stApp [data-testid="stRadio"] label { min-height: 44px; align-items: center; cursor: pointer; }
.stApp [data-testid="stCheckbox"] label p { font-size: 0.88rem !important; font-weight: 500 !important; }

/* buttons are visible in every state */
button[data-testid="stBaseButton-secondary"] { background: #ffffff !important; color: #272757 !important; border: 1.5px solid rgba(80,80,129,0.4) !important; border-radius: 10px !important; font-weight: 600 !important; }
button[data-testid="stBaseButton-primary"] { background: linear-gradient(135deg, #0F0E47, #272757) !important; color: #ffffff !important; border: none !important; border-radius: 10px !important; font-weight: 600 !important; box-shadow: 0 3px 14px rgba(15,14,71,0.25) !important; }
button[data-testid="stBaseButton-secondary"] *, button[data-testid="stBaseButton-primary"] * { color: inherit !important; }

/* main navigation cards: keyed widgets carry an st-key-... class in current Streamlit */
[class*="st-key-nav_"] button { width: 100% !important; min-height: 104px !important; border-radius: 16px !important; white-space: pre-line !important; line-height: 1.45 !important; font-size: 0.8rem !important; font-weight: 700 !important; box-shadow: 0 2px 8px rgba(15,14,71,0.08) !important; transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease !important; }
[class*="st-key-nav_"] button p { white-space: pre-line !important; margin: 0 !important; }
[class*="st-key-nav_"] button:hover { transform: translateY(-2px); box-shadow: 0 8px 22px rgba(15,14,71,0.16) !important; border-color: #272757 !important; }
[class*="st-key-nav_"] button[data-testid="stBaseButton-primary"] { box-shadow: 0 8px 24px rgba(15,14,71,0.28) !important; }

/* sub tabs: Forward / Reverse and the two Customization tabs */
[class*="st-key-sp_tab_"] button, [class*="st-key-cm_tab_"] button { min-height: 46px !important; border-radius: 12px !important; }

/* phones: tabs sit side by side instead of one tall stack */
@media (max-width: 640px) {
  div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_"]), div[data-testid="stHorizontalBlock"]:has([class*="st-key-cm_tab_"]), div[data-testid="stHorizontalBlock"]:has([class*="st-key-sp_tab_"]) { flex-direction: row !important; flex-wrap: wrap !important; gap: 0.5rem !important; }
  div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_"]) > div[data-testid="stColumn"], div[data-testid="stHorizontalBlock"]:has([class*="st-key-cm_tab_"]) > div[data-testid="stColumn"], div[data-testid="stHorizontalBlock"]:has([class*="st-key-sp_tab_"]) > div[data-testid="stColumn"] { flex: 1 1 calc(50% - 0.5rem) !important; min-width: calc(50% - 0.5rem) !important; width: auto !important; }
  div[data-testid="stHorizontalBlock"]:has([class*="st-key-nav_"]) > div[data-testid="stColumn"]:last-child { flex-basis: 100% !important; }
  [class*="st-key-nav_"] button { min-height: 84px !important; }
}
</style>
""", unsafe_allow_html=True)
st.markdown("""
<style>
.demo-banner { background: linear-gradient(90deg, #fff7e0, #ffeccc); border: 1px solid #f2c26b; border-left: 6px solid #e8912d; border-radius: 12px;
  padding: 12px 16px; margin: 0 0 0.9rem 0; color: #5a3b00; font-size: 0.86rem; line-height: 1.45; }
.demo-banner b { color: #3d2800; }
</style>
<div class="demo-banner">🧪 <b>DEMO VERSION — dummy data only.</b> Every channel, rule, pincode, order and customisation shown or generated here is fictional.
No real company, customer or order data is used. Built by Saqib Khan as a portfolio project.</div>
""", unsafe_allow_html=True)
with st.expander("About this demo and its dummy data", expanded=False):
    st.markdown(DEMO_ABOUT)

# =====================================================================
# HELPER METHODS
# =====================================================================

def sq(v):
    """Escape a value for a single-quoted SpEL literal: a single quote becomes two."""
    return str(v).replace("'", "''")

PIN_LIMIT_HELP = ("How many pincodes go into each rule. A longer list is split into several rules of this size, "
                  "so you can copy them one by one. It starts at 40, the size we used before. "
                  "Enter 0 for no limit: every pincode goes into ONE rule. "
                  "A very long single rule may be rejected by OrderHub, so check it saves.")
DEFAULT_PINS_PER_RULE = 40   # only the pre-filled value shown in the UI; the user can change it

def effective_pin_limit(limit):
    """Return the per-rule pincode limit as an int, or None when there is no limit (0, empty or invalid)."""
    try:
        n = int(limit)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None

def split_pincodes(pins, limit):
    """Split a pincode list into groups of at most `limit`. 0 / empty means no limit: one group."""
    n = effective_pin_limit(limit)
    if n is None:
        return [list(pins)] if pins else []
    return [pins[i:i + n] for i in range(0, len(pins), n)]

def csv_items(raw_input):
    return [sq(x.strip()) for x in raw_input.split(",") if x.strip()]

# ---- value conditions: "is" / "is not" -------------------------------------------------------------
# The platform's static helper for case-insensitive "equals any" matching.
PLATFORM_EQUALS_ANY = "equalsAny"
PLATFORM_EQUALS_ANY_IGNORE_CASE = "equalsAnyIgnoreCase"


def eq_any(var_name, items, ignore_case=False, negate=False):
    """var equals any of `items` (values already escaped). With negate: var equals none of them."""
    if not items:
        return ""
    if len(items) == 1 and not ignore_case:
        return "%s %s '%s'" % (var_name, "!=" if negate else "==", items[0])
    if len(items) == 1 and not negate:
        return "%s.equalsIgnoreCase('%s')" % (var_name, items[0])
    method = PLATFORM_EQUALS_ANY_IGNORE_CASE if ignore_case else PLATFORM_EQUALS_ANY
    call = "T(com.orderhub.core.utils.StringUtils).%s(%s, %s)" % (method, var_name, ", ".join("'%s'" % v for v in items))
    return ("!" + call) if negate else call


def smart_format_string(raw_input, var_name, use_ignore_case=False, strip_spaces=False, negate=False):
    if not raw_input or not raw_input.strip():
        return ""
    items = csv_items(raw_input)
    if not items:
        return ""
    eff = f'{var_name}.replace(" ", "")' if strip_spaces else var_name
    return eq_any(eff, items, use_ignore_case, negate)


def format_multi_value_condition(raw_input, var_name, negate=False):
    if not raw_input or not raw_input.strip():
        return ""
    return eq_any(var_name, csv_items(raw_input), False, negate)


def format_not_equals_condition(raw_input, var_name):
    return format_multi_value_condition(raw_input, var_name, negate=True)


def _neg_radio(key, is_label="Is", not_label="Is not"):
    """The Is / Is not choice. Returns True when 'Is not' is selected."""
    return st.radio("Condition", ["is", "not"], horizontal=True, key=key,
                    format_func=lambda x: is_label if x == "is" else not_label,
                    help="Is: the rule applies when the value matches.\n\nIs not: the rule applies when the value does NOT match.") == "not"


# ---- conditions over the items of an order / package -----------------------------------------------
def sku_condition(items_expr, skus, mode="any", style="first"):
    """mode: any = contains at least one of the SKUs | none = contains none of them | only = every item is one of them."""
    call = "T(com.orderhub.core.utils.StringUtils).equalsAny(itemType.skuCode, %s)" % ", ".join("'%s'" % s for s in skus)
    if mode == "none":
        return "%s.^[%s] == null" % (items_expr, call)
    if mode == "only":
        return "%s.^[!%s] == null" % (items_expr, call)
    return ("%s.?[%s].size() > 0" if style == "size" else "%s.^[%s] != null") % (items_expr, call)


def bundle_condition(items_expr, codes, mode="any", any_bundle=False):
    inner = "bundleSkuCode != null" if any_bundle else (
        "bundleSkuCode != null and T(com.orderhub.core.utils.StringUtils).equalsAny(bundleSkuCode, %s)" % ", ".join("'%s'" % c for c in codes))
    return "%s.^[%s] %s null" % (items_expr, inner, "==" if mode == "none" else "!=")


def tag_condition(items_expr, tags, negate=False, combine="any"):
    """Order level. positive: some item has any / every tag. negate: NO item has any of the tags."""
    if not negate and combine == "all" and len(tags) > 1:
        return " and ".join("%s.^[itemType.hasAnyTag('%s')] != null" % (items_expr, t) for t in tags)
    sel = "%s.^[itemType.hasAnyTag(%s)]" % (items_expr, ", ".join("'%s'" % t for t in tags))
    return "%s %s null" % (sel, "==" if negate else "!=")


def item_tag_condition(tags, negate=False):
    """Item level: this item has any of the tags (or, with negate, none of them)."""
    call = "#saleOrderItem.itemType.hasAnyTag(%s)" % ", ".join("'%s'" % t for t in tags)
    return ("!" + call) if negate else call


def brand_condition(items_expr, brands, negate=False):
    tests = " or ".join("itemType.brand.contains('%s')" % b for b in brands)
    inner = "itemType.brand != null and %s" % (("(%s)" % tests) if len(brands) > 1 else tests)
    return "%s.^[%s] %s null" % (items_expr, inner, "==" if negate else "!=")


# ---- custom field conditions ------------------------------------------------------------------------
def cf_getter(context, name):
    return "T(com.orderhub.services.utils.CustomFieldUtils).getCustomFieldValue(%s, '%s')" % (context, sq(name))


def cf_condition(context, name, match, values, negate=False, combine="any", strip_spaces=False, ignore_case=False, exact=False):
    """Condition on a custom field. match: contains | equals | exists. values: escaped strings.
    negate = 'is not'. combine (contains, positive, several values): any | all. A missing field counts as 'not containing / not equal'."""
    g = cf_getter(context, name)
    if match == "exists":
        return "%s %s null" % (g, "==" if negate else "!=")
    values = [v for v in values if v != ""]
    if not values:
        return ""
    base = g
    if match == "contains" and ignore_case:
        base += ".toString().toLowerCase()"
        values = [v.lower() for v in values]
    if strip_spaces:
        base += '.replace(" ", "")'
        values = [v.replace(" ", "") for v in values]
    if match == "contains":
        tests = ["%s.contains('%s')" % (base, v) for v in values]
        if negate:
            neg = " and ".join("!" + t for t in tests)
            return "(%s == null or %s)" % (g, neg if len(tests) == 1 else "(%s)" % neg)
        if len(tests) == 1:
            return "%s != null and %s" % (g, tests[0])
        joiner = " and " if combine == "all" else " or "
        return "%s != null and (%s)" % (g, joiner.join(tests))
    if match == "equals":
        if exact:
            pos = ("%s.equals('%s')" % (base, values[0])) if len(values) == 1 else \
                  "T(com.orderhub.core.utils.StringUtils).equalsAny(%s, %s)" % (base, ", ".join("'%s'" % v for v in values))
        else:
            pos = ("%s.equalsIgnoreCase('%s')" % (base, values[0])) if len(values) == 1 else \
                  "T(com.orderhub.core.utils.StringUtils).%s(%s, %s)" % (PLATFORM_EQUALS_ANY_IGNORE_CASE, base, ", ".join("'%s'" % v for v in values))
        return ("(%s == null or !%s)" % (g, pos)) if negate else ("%s != null and %s" % (g, pos))
    return ""


def validate_inputs(warnings_list, field_label, raw_input, field_type="generic"):
    if not raw_input or not raw_input.strip():
        return
    items = [x.strip() for x in raw_input.split(",")]
    if any(i == "" for i in items):
        warnings_list.append(f"**{field_label}:** Contains an empty entry — check for a trailing or double comma.")
    clean = [i for i in items if i]
    seen, dups = set(), set()
    for i in clean:
        if i.lower() in seen: dups.add(i)
        seen.add(i.lower())
    if dups:
        warnings_list.append(f"**{field_label}:** Duplicate value(s) — `{'`, `'.join(dups)}`.")
    if field_type == "pincode":
        bad = [p for p in clean if not re.match(r'^\d{6}$', p)]
        if bad:
            warnings_list.append(f"**{field_label}:** `{'`, `'.join(bad)}` — pincodes must be exactly 6 digits.")
    elif field_type == "channel":
        for c in clean:
            if ' ' in c:
                warnings_list.append(f"**{field_label}:** `{c}` contains a space — channel codes should not have spaces.")
            elif c != c.upper():
                warnings_list.append(f"**{field_label}:** `{c}` has mixed casing — channel codes are typically uppercase.")
    elif field_type == "number":
        bad = [n for n in clean if not re.match(r'^\d+(\.\d+)?$', n)]
        if bad:
            warnings_list.append(f"**{field_label}:** `{'`, `'.join(bad)}` — must be a numeric value.")

# =====================================================================
# RULE CHECKS (shared by Validator + Audit)
# =====================================================================

def check_rule_for_issues(expr):
    issues = []
    s = str(expr)

    if re.search(r'(?<![#\w.])(shippingPackage|saleOrder|reversePickup|allocationCriteria|inventorySnapshot)\.', s):
        issues.append({"severity":"🔴 Critical","message":"Variable reference missing `#` prefix (e.g. `shippingPackage.x` instead of `#shippingPackage.x`). Causes `Property or field cannot be found on null` at runtime — crashes entire allocation.","fix":"Add `#` before every variable: `#shippingPackage`, `#saleOrder`, `#reversePickup`."})

    if re.search(r'equalsIngoreCase\s*\(', s):
        issues.append({"severity":"🔴 Critical","message":"`equalsIngoreCase` is a typo — correct method is `equalsIgnoreCase`. Rule silently never matches.","fix":"Replace `equalsIngoreCase` with `equalsIgnoreCase`."})


    has_and = bool(re.search(r'\band\b', s, re.IGNORECASE))
    has_or  = bool(re.search(r'\bor\b',  s, re.IGNORECASE))
    if has_and and has_or:
        stripped = s
        prev = None
        while prev != stripped:
            prev = stripped
            stripped = re.sub(r'\([^()]*\)', '', stripped)
        if bool(re.search(r'\bor\b', stripped, re.IGNORECASE)):
            issues.append({"severity":"🟠 High","message":"Rule mixes `and` and `or` without enclosing the `or` in parentheses. In SpEL, `and` binds tighter than `or` — without brackets the rule can match far more orders than intended.","fix":"Wrap the `or` clause: `... and (conditionA or conditionB)`."})

    m = re.findall(r'equalsAny\([^,)]+,\s*\'[^\']+\'\s*\)', s)
    if m:
        issues.append({"severity":"🟡 Medium","message":f"`equalsAny()` used with only one value: `{m[0][:80]}`. Use `== 'VALUE'` for a single value.","fix":"Replace `equalsAny(field, 'VALUE')` with `field == 'VALUE'`."})

    if re.search(r'equalsAny\([^)]*,\s*\d+\s*[,)]', s):
        issues.append({"severity":"🔴 Critical","message":"Unquoted integer inside `equalsAny()` — type mismatch, will never match.","fix":"Quote all values: `equalsAny(field, '110001', '110002')`."})

    if re.search(r'#shippingPackage\.channel\.code', s):
        issues.append({
            "severity": "🔴 Critical",
            "message": "`#shippingPackage.channel.code` is missing `.saleOrder` in the path. This causes a `Property or field 'channel' cannot be found` error at runtime and crashes allocation.",
            "fix": "Change to `#shippingPackage.saleOrder.channel.code`."
        })

    if re.search(r'paymetmethod', s, re.IGNORECASE):
        issues.append({
            "severity": "🔴 Critical",
            "message": "`paymetmethod` is a typo — the correct field is `paymentMethod` (missing the letter 'n'). Rule will never evaluate correctly.",
            "fix": "Change `paymetmethod` to `paymentMethod`."
        })

    if re.search(r'#shippingPackage\.shippingMethod\.paymentMethod', s):
        issues.append({
            "severity": "🔴 Critical",
            "message": "`#shippingPackage.shippingMethod.paymentMethod.code` is the wrong path — `paymentMethod` is not on `shippingMethod`.",
            "fix": "Change to `#shippingPackage.saleOrder.paymentMethod.code`."
        })

    if re.search(r'#reversePickup\.SaleOrder', s):
        issues.append({
            "severity": "🔴 Critical",
            "message": "`#reversePickup.SaleOrder` has wrong casing — `SaleOrder` should be `saleOrder` (lowercase s). SpEL is case-sensitive.",
            "fix": "Change `SaleOrder` to `saleOrder`."
        })

    if re.search(r'#saleOrder\.shippingAddress', s):
        issues.append({
            "severity": "🔴 Critical",
            "message": "`#saleOrder.shippingAddress` is not a valid path — `shippingAddress` is not directly on `saleOrder`. This causes `Property or field 'shippingAddress' cannot be found` at runtime.",
            "fix": "Use `#saleOrderItem.shippingAddress.stateCode` / `.pincode` / `.city` / `.countryCode` instead."
        })

    if re.search(r'hasliveInventory', s):
        issues.append({
            "severity": "🟠 High",
            "message": "`hasliveInventory` has wrong casing — the correct method is `hasLiveInventory` (capital L). Rule may not match as expected.",
            "fix": "Change `hasliveInventory` to `hasLiveInventory`."
        })

    if re.search(r',\s*\)', s):
        issues.append({"severity":"🟡 Medium","message":"Trailing comma before `)`. Spring ignores it, so the rule usually still works, but it often means a value was left out.","fix":"Check the list, then remove the trailing comma."})

    if '.contains(' in s and '!= null' not in s and 'CustomFieldUtils' in s:
        issues.append({"severity":"🟠 High","message":"`getCustomFieldValue(...).contains(...)` without a prior `!= null` check. If the field is absent, this throws NullPointerException.","fix":"Add: `getCustomFieldValue(...) != null and getCustomFieldValue(...).contains('value')`."})

    stripped2 = s.strip()
    if stripped2 and not stripped2.startswith('#{') and not stripped2.startswith('#'):
        issues.append({"severity":"🔴 Critical","message":"Expression does not start with `#{` — plain text, not SpEL. Throws type-conversion error.","fix":"Wrap in `#{...}`: e.g. `#{#shippingPackage.totalPrice <= 6000}`."})

    return issues

# =====================================================================
# REVERSE COMPILER HELPER
# =====================================================================

def decode_spel(expr):
    s = str(expr).strip()
    if s.startswith("#{") and s.endswith("}"):
        s = s[2:-1].strip()
    results = []

    def split_and(text):
        parts, depth, current = [], 0, []
        i = 0
        while i < len(text):
            c = text[i]
            if c == '(': depth += 1; current.append(c)
            elif c == ')': depth -= 1; current.append(c)
            elif depth == 0 and text[i:i+4].lower() == ' and':
                parts.append(''.join(current).strip())
                current = []; i += 4; continue
            else: current.append(c)
            i += 1
        if current: parts.append(''.join(current).strip())
        return [p for p in parts if p]

    VAR_MAP = {
        "#saleOrder.channel.code": "Channel Code (Facility)",
        "#shippingPackage.saleOrder.channel.code": "Channel Code (Shipping)",
        "#reversePickup.saleOrder.channel.code": "Return Channel Code",
        "#saleOrderItem.shippingAddress.stateCode": "State Code (Facility)",
        "#shippingPackage.shippingAddress.stateCode": "State Code (Shipping)",
        "#reversePickup.shippingAddress.stateCode": "State Code (Return)",
        "#saleOrderItem.shippingAddress.pincode": "Pincode (Facility)",
        "#shippingPackage.shippingAddress.pincode": "Pincode (Shipping)",
        "#saleOrderItem.shippingAddress.city": "City (Facility)",
        "#shippingPackage.shippingAddress.city": "City (Shipping)",
        "#saleOrderItem.shippingAddress.countryCode": "Country Code (Facility)",
        "#shippingPackage.shippingAddress.countryCode": "Country Code (Shipping)",
        "#saleOrder.paymentMethod.code": "Payment Method (Facility)",
        "#shippingPackage.saleOrder.paymentMethod.code": "Payment Method (Shipping)",
        "#reversePickup.saleOrder.paymentMethod.code": "Payment Method (Return)",
        "#saleOrderItem.skuCode": "SKU Code",
        "#shippingPackage.actualWeight": "Package Weight (g)",
        "#shippingPackage.totalPrice": "Total Price",
        "#reversePickup.boxWeight": "Box Weight (g)",
    }

    for cond in split_and(s):
        cond = cond.strip()
        m = re.match(r'(!?)T\(com\.orderhub\.core\.utils\.StringUtils\)\.(equalsAny|equalsAnyIgnoreCase|equalsIgnoreCaseAny)\(([^,]+),\s*(.+)\)', cond)
        if m:
            neg, func, var, vals_raw = m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()
            vals = re.findall(r"'([^']*)'", vals_raw)
            results.append((VAR_MAP.get(var, var), ("does NOT equal any of: " if neg else "equals any of: ") + f"{', '.join(vals)}" + (" (case-insensitive)" if func != "equalsAny" else ""))); continue
        m = re.match(r'(#[\w.]+)\.equalsIgnoreCase\(\'([^\']+)\'\)', cond)
        if m: results.append((VAR_MAP.get(m.group(1), m.group(1)), f"equals (case-insensitive): {m.group(2)}")); continue
        m = re.match(r"(#[\w.]+)\s*==\s*'([^']*)'", cond)
        if m: results.append((VAR_MAP.get(m.group(1), m.group(1)), f"equals: {m.group(2)}")); continue
        m = re.match(r"(#[\w.]+)\s*!=\s*'([^']*)'", cond)
        if m: results.append((VAR_MAP.get(m.group(1), m.group(1)), f"does NOT equal: {m.group(2)}")); continue
        m = re.match(r"(#[\w.]+)\s*!=\s*null", cond)
        if m: results.append((VAR_MAP.get(m.group(1), m.group(1)), "must exist (not null)")); continue
        m = re.match(r'(#[\w.]+)\s*([><=!]+)\s*(\d+(?:\.\d+)?)', cond)
        if m: results.append((VAR_MAP.get(m.group(1), m.group(1)), f"{m.group(2)} {m.group(3)}")); continue
        m = re.match(r'#allocationCriteria\.(\w+)\(\)', cond)
        if m: results.append(("Inventory Criteria", m.group(1))); continue
        m = re.search(r"hasAnyTag\('([^']+)'\)", cond)
        if m: results.append(("Item Tag", m.group(1))); continue
        m = re.search(r"brand\.contains\('([^']+)'\)", cond)
        if m: results.append(("Brand (contains)", m.group(1))); continue
        m = re.search(r'saleOrderItems\.size\(\)\s*([><=!]+)\s*(\d+)', cond)
        if m: results.append(("Item Count", f"{m.group(1)} {m.group(2)}")); continue
        m = re.search(r"getCustomFieldValue\([^,]+,\s*'([^']+)'\)[^)]*\.contains\('([^']+)'\)", cond)
        if m: results.append((f"Custom Field '{m.group(1)}'", f"contains: {m.group(2)}")); continue
        m = re.search(r"getCustomFieldValue\([^,]+,\s*'([^']+)'\)\.equalsIgnoreCase\('([^']+)'\)", cond)
        if m: results.append((f"Custom Field '{m.group(1)}'", f"equals (case-insensitive): {m.group(2)}")); continue
        m = re.search(r"getCustomFieldValue\([^,]+,\s*'([^']+)'\)\s*!=\s*null", cond)
        if m: results.append((f"Custom Field '{m.group(1)}'", "must exist (not null)")); continue
        if "inventorySnapshot" in cond: results.append(("Inventory Formula", cond[:120])); continue
        results.append(("Condition", cond[:120]))
    return results

# =====================================================================
# CITY UI HELPER
# =====================================================================

def city_multiselect(key_prefix, label="City / Cities"):
    """
    Renders a multiselect for cities.
    Returns comma-separated city string for use in compiler.
    """
    st.markdown(f"**{label}**")
    use_city = st.checkbox("Apply City Filter", key=f"{key_prefix}_use_city",
        help="Select one or more cities from the dropdown (searchable).\n\nCity matching is exact — the value must match exactly what is stored in your OrderHub tenant's order data.\n\nSingle city → `== 'Mumbai'` | Multiple → `equalsAny('Mumbai','Delhi')`")
    city_val = ""
    if use_city:
        city_mode = st.radio("Enter cities by", ["list", "type"], horizontal=True, key=f"{key_prefix}_city_mode",
            format_func=lambda x: "Choose from list" if x == "list" else "Type or paste names",
            help="Choose from list: pick cities from the searchable dropdown.\n\nType or paste names: enter the names yourself, separated by commas or new lines — quicker for a long list.")
        if city_mode == "type":
            raw_cities = st.text_area("City name(s)", key=f"{key_prefix}_city_manual", height=80,
                placeholder="e.g. Mumbai, Delhi, Pune   (commas or new lines)")
            typed = parse_code_list(raw_cities, split_spaces=False)
            if typed:
                st.caption(f"{len(typed)} city name(s) entered. City matching is exact — the spelling must match your order data.")
            return use_city, ",".join(typed)
        selected = st.multiselect(
            "Select City / Cities",
            options=INDIA_CITIES,
            key=f"{key_prefix}_city_multi",
            help="Type to search. Select one or more cities. If your city is not in the list, tick 'Enter custom city' below."
        )
        use_custom = st.checkbox("Enter custom city not in list", key=f"{key_prefix}_city_custom_toggle",
            help="Use this if the city you need is not in the dropdown above.")
        custom_city = ""
        if use_custom:
            custom_city = st.text_input("Custom City / Cities (comma-separated)", key=f"{key_prefix}_city_custom_input",
                placeholder="e.g. Pathanamthitta, Alappuzha")
        all_cities = list(selected)
        if custom_city:
            all_cities += [c.strip() for c in custom_city.split(",") if c.strip()]
        city_val = ",".join(all_cities)
    return use_city, city_val

def country_selectbox(key_prefix, label="Country Code"):
    """
    Renders a searchable single-select for country code.
    Returns (use_country, country_val, country_mode).
    """
    st.markdown(f"**{label}**")
    use_country = st.checkbox("Apply Country Code Filter", key=f"{key_prefix}_use_country",
        help="Select a country from the dropdown.\n\n• Equals — order IS from this country\n• Not Equals — order is NOT from this country (e.g. all non-India orders)\n\nSingle country → `== 'IN'`")
    country_val = ""
    country_mode = "equals"
    if use_country:
        country_mode = st.radio("Match Type", ["equals", "not_equals"],
            format_func=lambda x: {"equals": "✅ Equals — order IS from this country", "not_equals": "🚫 Not Equals — order is NOT from this country"}[x],
            horizontal=True, key=f"{key_prefix}_country_mode",
            help="Equals: matches orders shipping TO this country.\nNot Equals: matches orders shipping ANYWHERE EXCEPT this country.")
        country_entry = st.radio("Enter country by", ["list", "type"], horizontal=True, key=f"{key_prefix}_country_entry",
            format_func=lambda x: "Choose from list" if x == "list" else "Type or paste codes",
            help="Choose from list: pick one country.\n\nType or paste codes: enter one or several 2-letter country codes, e.g. IN, US, AE.")
        if country_entry == "type":
            raw_cc = st.text_input("Country code(s)", key=f"{key_prefix}_country_manual", placeholder="e.g. IN, US, AE")
            typed_cc = parse_code_list(raw_cc, upper=True)
            bad_cc = [c for c in typed_cc if not re.fullmatch(r"[A-Z]{2}", c)]
            if bad_cc:
                st.warning(f"Country codes are 2 letters. Check: {', '.join(bad_cc)}")
            return use_country, ",".join(typed_cc), country_mode
        selected_cc = st.selectbox(
            "Select Country",
            options=ALL_COUNTRY_OPTIONS,
            format_func=lambda x: "— Select country —" if x == "" else COUNTRY_OPTIONS[x],
            key=f"{key_prefix}_country_select",
            help="Type to search. Select the destination country."
        )
        country_val = selected_cc
    return use_country, country_val, country_mode

# =====================================================================
# ⚙️ RULE COMPILER — FACILITY
# =====================================================================

def render_facility_compiler():
    st.caption("Fill in only the conditions your rule needs. Every filled condition is joined with AND.")
    st.write("")

    # ═══════════════════════════════════════
    # ORDER
    # ═══════════════════════════════════════
    st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📦 Order</span></div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Channel Code**")
        fac_use_channel = st.checkbox("Apply Channel Code Filter", key="fac_use_channel",
            help="The sales channel this order came from — e.g. SHOPIFY, FLIPKART, AMAZON_IN.\n\nSingle → matches one channel exactly.\nMultiple (comma-separated) → matches any of them.\nCase-insensitive option → use if casing varies in your tenant.")
        fac_channel_val = ""; fac_channel_icase = False; fac_channel_strip = False
        fac_channel_neg = False
        if fac_use_channel:
            fac_channel_neg = _neg_radio("fac_channel_neg", "Is (equals)", "Is not (does not equal)")
            fac_channel_val = st.text_input("Channel Code(s)", key="fac_channel_val",
                placeholder="Single: SHOPIFY  |  Multiple: FLIPKART, AMAZON_IN")
            fac_channel_icase = st.checkbox("Case-Insensitive Match", key="fac_channel_icase",
                help="Tick this if the channel code sometimes comes in different casing — e.g. 'Shopify' vs 'SHOPIFY'.")
            fac_channel_strip = st.checkbox("Strip Spaces", key="fac_channel_strip",
                help="Removes spaces from the channel code before matching. Use if your channel code sometimes has accidental spaces.")

    with col2:
        st.markdown("**Payment Method**")
        fac_use_payment = st.checkbox("Apply Payment Method Filter", key="fac_use_payment",
            help="Filter by how the order was paid.\n\nPREPAID — customer paid online (card, UPI, net banking).\nCOD — cash on delivery. Useful for routing COD orders to facilities with cash-handling setup.")
        fac_payment_val = ""
        fac_payment_neg = False
        if fac_use_payment:
            fac_payment_neg = _neg_radio("fac_payment_neg", "Is", "Is not")
            fac_payment_val = st.selectbox("Payment Method", ["PREPAID", "COD"], key="fac_payment_val",
                help="PREPAID = online/card/UPI | COD = cash on delivery")

    st.write("")
    col3, col4 = st.columns(2)
    with col3:
        fac_inv = st.selectbox("Inventory Criteria ❓ (Not sure which? hover here)", [
            "NONE","hasShortTermInventory","hasCompleteShortTermInventory","hasCompleteLongTermInventory",
            "hasCompleteInventory","hasFulfillableInventory","hasInventory","hasLiveInventory",
            "hasLongTermInventory","hasCompleteMidTermInventory","hasAllocationWithinMaxOrderCapacity"],
            format_func=lambda x: {
                "NONE":                                "— No Inventory Filter —",
                "hasShortTermInventory":               "Has Short Term Inventory",
                "hasCompleteShortTermInventory":       "Has Complete Short Term Inventory ⭐",
                "hasCompleteLongTermInventory":        "Has Complete Long Term Inventory",
                "hasCompleteInventory":                "Has Complete Inventory",
                "hasFulfillableInventory":             "Has Fulfillable Inventory",
                "hasInventory":                        "Has Inventory",
                "hasLiveInventory":                    "Has Live Inventory",
                "hasLongTermInventory":                "Has Long Term Inventory",
                "hasCompleteMidTermInventory":         "Has Complete Mid Term Inventory",
                "hasAllocationWithinMaxOrderCapacity": "Has Allocation Within Max Order Capacity",
            }.get(x, x), key="fac_inv",
            help=(
                "Checks stock availability before allocating the order to this facility.\n\n"
                "NO FILTER — No stock check. Order goes here regardless.\n\n"
                "SHORT TERM — At least 1 item is in stock and ready to ship now.\n\n"
                "COMPLETE SHORT TERM ⭐ — Every item in the order is in stock and ready to ship now. Most commonly used for day-to-day routing.\n\n"
                "COMPLETE MID TERM — Every item will be available soon (stock arriving in the next few days).\n\n"
                "COMPLETE LONG TERM — Every item has reserved/planned stock (not available now, available later).\n\n"
                "COMPLETE INVENTORY — Every item has stock in any state — now, soon, or later.\n\n"
                "FULFILLABLE — Every item has stock that is clean, sellable, not blocked or on hold.\n\n"
                "HAS INVENTORY — Some stock exists. Very loose check — use only as a last-resort fallback.\n\n"
                "LIVE INVENTORY — Stock is live and actively synced to channels. ⚠️ Common typo: 'hasliveInventory' (small l) — correct is 'hasLiveInventory' (capital L).\n\n"
                "LONG TERM — At least 1 item has reserve/long-term stock.\n\n"
                "MAX ORDER CAPACITY — Facility has not hit its daily order processing limit."
            )
        )

    with col4:
        st.markdown("**Third Party Shipping**")
        fac_use_tps = st.checkbox("Apply Third Party Shipping Filter", key="fac_use_tps",
            help="Third Party Shipping means the customer or channel has arranged their own courier — e.g. Shopify-managed shipping — instead of going through OrderHub's standard courier allocation.\n\nUse this to route or exclude such orders from specific facilities.")
        fac_tps_value = "true"
        if fac_use_tps:
            fac_tps_value = st.radio("Condition", ["true", "false"],
                format_func=lambda x: {
                    "true":  "✅ Order IS using third-party shipping",
                    "false": "🚫 Order is NOT using third-party shipping"
                }[x], horizontal=True, key="fac_tps_value",
                help="True: order is being shipped by a third-party courier the customer arranged.\nFalse: order goes through OrderHub's normal courier allocation flow.")

    # ═══════════════════════════════════════
    # LOCATION
    # ═══════════════════════════════════════
    st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📍 Delivery Location</span></div>', unsafe_allow_html=True)

    col5, col6 = st.columns(2)
    with col5:
        st.markdown("**State Code**")
        fac_use_state = st.checkbox("Apply State Code Filter", key="fac_use_state",
            help="Restrict this rule to orders going to specific states.\n\nSelect the country first to load its state list, then pick one or more states.")
        fac_state_val = ""
        fac_state_neg = False
        if fac_use_state:
            fac_state_neg = _neg_radio("fac_state_neg", "Is one of these states", "Is NOT one of these states")
            fac_state_val = state_input("fac")

    with col6:
        st.markdown("**Pincode**")
        fac_use_pincode = st.checkbox("Apply Pincode Filter", key="fac_use_pincode",
            help="Restrict this rule to orders going to specific delivery pincodes.\n\nUseful for hyper-local routing — e.g. send orders in certain pincodes to a nearby dark store.\n\nLong lists are split into several rules automatically. You choose how many pincodes go in each rule.")
        fac_pincode_val = ""; fac_pincode_rules = []; fac_pin_limit = DEFAULT_PINS_PER_RULE; fac_pin_neg = False
        if fac_use_pincode:
            fac_pin_neg = _neg_radio("fac_pin_neg", "Is in the list", "Is NOT in the list")
            if fac_pin_neg:
                fac_pin_limit = 0
                st.caption("Excluding pincodes: the whole list goes into ONE rule. Splitting it would change the meaning, "
                           "because a pincode excluded in one group would still match another group's rule.")
            else:
                fac_pin_limit = st.number_input("Pincodes per rule (0 = no limit)", min_value=0, value=DEFAULT_PINS_PER_RULE, step=1,
                    key="fac_pin_limit", help=PIN_LIMIT_HELP)
            fac_pin_mode = st.radio("Entry method", ["Type manually", "Upload file (large lists)"],
                horizontal=True, key="fac_pin_mode")
            if fac_pin_mode == "Type manually":
                fac_pincode_val = st.text_area("Pincode(s)", key="fac_pincode_val",
                    placeholder="Single: 560001  |  Multiple: 560001, 560002, 400001", height=80)
            else:
                with st.expander("📄 How to prepare your file", expanded=False):
                    st.markdown("One pincode per line, or comma-separated. Must be exactly 6 digits. No headers needed.")
                    import io as _io
                    _t = _io.StringIO(); _t.write("pincode\n")
                    for p in ["560001","560002","560003","400001","400002","110001","110002"]: _t.write(f"{p}\n")
                    st.download_button("⬇️ Download Template", data=_t.getvalue(), file_name="pincode_template.csv", mime="text/csv", key="fac_pin_template_dl")
                pin_file = st.file_uploader("Upload pincode file", type=["csv","txt"], key="fac_pin_file")
                if pin_file:
                    raw = pin_file.read().decode("utf-8-sig", errors="ignore")
                    all_pins = list(dict.fromkeys(p.strip() for p in re.split(r'[\n,]+', raw) if re.match(r'^\d{6}$', p.strip())))
                    bad_pins = [p.strip() for p in re.split(r'[\n,]+', raw) if p.strip() and not re.match(r'^\d{6}$', p.strip())]
                    if bad_pins: st.warning(f"⚠️ Skipped {len(bad_pins)} invalid: {', '.join(bad_pins[:10])}")
                    if all_pins:
                        chunks = split_pincodes(all_pins, fac_pin_limit)
                        fac_pincode_rules = chunks
                        st.success(f"✅ {len(all_pins)} pincodes → {len(chunks)} rule(s)")
                        fac_pincode_val = ",".join(all_pins)

    st.write("")
    col7, col8 = st.columns(2)
    with col7:
        fac_use_city, fac_city_val = city_multiselect("fac")
        fac_city_neg = _neg_radio("fac_city_neg", "Is in the list", "Is NOT in the list") if fac_use_city else False
    with col8:
        fac_use_country, fac_country_val, fac_country_mode = country_selectbox("fac")

    # ═══════════════════════════════════════
    # PRODUCT
    # ═══════════════════════════════════════
    st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">🏷️ Product</span></div>', unsafe_allow_html=True)

    col9, col10 = st.columns(2)
    with col9:
        st.markdown("**SKU Code**")
        fac_use_sku = st.checkbox("Apply SKU Code Filter", key="fac_use_sku",
            help="Filter by the product's SKU code from the OrderHub item master.\n\nChecks if at least one item in the order matches the given SKU(s). Uses itemType.skuCode.")
        fac_sku_val = ""
        fac_sku_mode = "any"
        if fac_use_sku:
            fac_sku_mode = st.radio("Match", ["any", "none", "only"], key="fac_sku_mode", horizontal=True,
                format_func=lambda x: {"any": "Order contains any of these", "none": "Order contains none of these", "only": "Every item is one of these"}[x],
                help="Contains any: at least one item has one of the SKUs.\n\nContains none: no item has any of the SKUs.\n\nEvery item is one of these: the order has no other SKU.")
            fac_sku_val = st.text_area("SKU Code(s)", key="fac_sku_val",
                placeholder="Single: SKU001  |  Multiple: SKU001, SKU002, SKU003", height=80)

    with col10:
        st.markdown("**Bundle SKU Code**")
        fac_use_bundle = st.checkbox("Apply Bundle SKU Code Filter", key="fac_use_bundle",
            help="Filter by the bundle/combo product's SKU code.\n\nDifferent from regular SKU — bundle SKU is the parent code and is only present on items that are part of a bundle. A null check is always applied first.")
        fac_bundle_val = ""; fac_bundle_notnull_only = False; fac_bundle_mode = "any"
        if fac_use_bundle:
            fac_bundle_mode = st.radio("Match", ["any", "none"], key="fac_bundle_mode", horizontal=True,
                format_func=lambda x: "Order contains" if x == "any" else "Order contains none of")
            fac_bundle_notnull_only = st.checkbox("Just check if any bundle exists (no specific code)", key="fac_bundle_notnull_only")
            if not fac_bundle_notnull_only:
                fac_bundle_val = st.text_area("Bundle SKU Code(s)", key="fac_bundle_val",
                    placeholder="Single: BUNDLE001  |  Multiple: BUNDLE001, BUNDLE002", height=80)

    st.write("")
    col11, col12 = st.columns(2)
    with col11:
        st.markdown("**Item Tag**")
        fac_use_tag = st.checkbox("Apply Item Tag Filter", key="fac_use_tag",
            help="Tags are labels attached to products in the OrderHub item master — e.g. 'Premium', 'Fragile', 'Clearance'.\n\nOrder level: if ANY item has this tag, the whole order goes to this facility.\nSKU level: each item is checked individually — enables splitting mixed-tag orders across multiple facilities.\n\n⚠️ SKU-level splitting requires 'Allow Splitting' to be enabled in facility settings.")
        fac_tag_val = ""; fac_tag_level = "order"; fac_tag_mode = "single"; fac_tag_neg = False; fac_tag_combine = "all"; fac_tag_split = True
        if fac_use_tag:
            fac_tag_neg = _neg_radio("fac_tag_neg", "Has the tag", "Does NOT have the tag")
            fac_tag_level = st.radio("Tag is applied at:", ["order", "sku"],
                format_func=lambda x: {"order": "📦 Order level", "sku": "🔖 SKU level (enables splitting)"}[x],
                key="fac_tag_level", horizontal=True)
            if fac_tag_level == "order":
                fac_tag_val = st.text_input("Tag Value(s)", key="fac_tag_val",
                    placeholder="Single: Premium  |  Multiple: Premium, Bulk, Sample")
                fac_tag_mode = "single" if len([sq(t.strip()) for t in fac_tag_val.split(",") if t.strip()]) <= 1 else "multi"
                if fac_tag_neg:
                    st.caption("No item in the order has any of these tags.")
                elif fac_tag_mode == "multi":
                    fac_tag_combine = st.radio("When several tags are given", ["all", "any"], key="fac_tag_combine", horizontal=True,
                        format_func=lambda x: "Order must have ALL of the tags" if x == "all" else "Order must have ANY of the tags")
            else:
                fac_tag_val = st.text_input("Tag Value(s) — one rule per tag", key="fac_tag_val",
                    placeholder="Single: Premium  |  Multiple: Premium, Bulk, Sample")
                fac_tag_mode = "single" if len([sq(t.strip()) for t in fac_tag_val.split(",") if t.strip()]) <= 1 else "multi"
                if fac_tag_neg:
                    st.caption("Each item is checked: the item has none of these tags. One rule is generated.")
                elif fac_tag_mode == "multi":
                    fac_tag_split = st.radio("When several tags are given", [True, False], key="fac_tag_split", horizontal=True,
                        format_func=lambda x: "One rule per tag (each tag can go to its own facility)" if x else "One rule matching ANY of the tags")
                if fac_tag_mode == "multi" and fac_tag_split and not fac_tag_neg:
                    tag_list_preview = [sq(t.strip()) for t in fac_tag_val.split(",") if t.strip()]
                    st.info(f"✅ {len(tag_list_preview)} tags — will generate {len(tag_list_preview)} rules.")

    with col12:
        st.markdown("**Brand**")
        fac_use_brand = st.checkbox("Apply Brand Filter", key="fac_use_brand",
            help="Filter by brand name — partial/contains match.\n\nChecks if any item in the order belongs to a brand whose name contains the text you enter.")
        fac_brand_val = ""; fac_brand_neg = False
        if fac_use_brand:
            fac_brand_neg = _neg_radio("fac_brand_neg", "Brand contains", "Brand does NOT contain")
            fac_brand_val = st.text_input("Brand Name(s) (contains match)", key="fac_brand_val",
                placeholder="One: Acme Sports  |  Several, separated by commas: Acme, Zenith")

    # ═══════════════════════════════════════
    # ADVANCED
    # ═══════════════════════════════════════
    st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">⚙️ Advanced</span></div>', unsafe_allow_html=True)

    col13, col14 = st.columns(2)
    with col13:
        st.markdown("**Custom Field — Order Level**")
        fac_use_cf = st.checkbox("Apply Order-Level Custom Field Filter", key="fac_use_cf",
            help="Extra fields that come with an order from your sales channel — e.g. Shopify tags, delivery flags, on-hold markers.\n\nThe field name must match exactly what is configured in OrderHub for your tenant (case-sensitive).")
        fac_cf_field = ""; fac_cf_match = "contains"; fac_cf_value = ""; fac_cf_strip = False
        fac_cf_neg = False; fac_cf_combine = "any"; fac_cf_icase = False
        if fac_use_cf:
            fac_cf_field = st.text_input("Custom Field Name", key="fac_cf_field", placeholder="e.g. Tags  or  GiftNote  or  PriorityFlag")
            fac_cf_match = st.selectbox("Match type", ["contains", "equalsIgnoreCase", "not_null"],
                format_func=lambda x: {"contains": "🔍 Contains — the field has this word somewhere",
                                       "equalsIgnoreCase": "✅ Equals — the field is exactly this value (capital letters ignored)",
                                       "not_null": "📌 Exists — any value is enough"}[x],
                key="fac_cf_match")
            fac_cf_neg = _neg_radio("fac_cf_neg", "Is (matches)", "Is NOT (does not match / does not exist)")
            if fac_cf_match != "not_null":
                fac_cf_value = st.text_input("Value(s) to match", key="fac_cf_value",
                    placeholder="One: express  |  Several, separated by commas: SDD, NEXTDAY")
                _cf_n = len(csv_items(fac_cf_value))
                if _cf_n > 1 and fac_cf_neg:
                    st.caption("Is NOT + several values: the field must contain none of them (a missing field passes).")
                elif _cf_n > 1 and fac_cf_match == "contains":
                    fac_cf_combine = st.radio("When several values are given", ["any", "all"], key="fac_cf_combine", horizontal=True,
                        format_func=lambda x: "Field has ANY of the values" if x == "any" else "Field has ALL of the values")
            if fac_cf_match in ("contains", "equalsIgnoreCase"):
                fac_cf_strip = st.checkbox("Ignore spaces in field value", key="fac_cf_strip")
            if fac_cf_match == "contains":
                fac_cf_icase = st.checkbox("Ignore capital letters", key="fac_cf_icase")
    with col14:
        st.markdown("**Custom Field — Order Item Level**")
        fac_use_soi_cf = st.checkbox("Apply Order Item-Level Custom Field Filter", key="fac_use_soi_cf",
            help="Same as order-level custom field but applied to each individual product in the order.\n\nThis uses properties passed at the item level from the channel.\n\n⚠️ Requires an additional mapping in the Channel Configuration — see the note that appears below when you enable this.")
        fac_soi_cf_field = ""; fac_soi_cf_value = ""; fac_soi_cf_neg = False
        if fac_use_soi_cf:
            fac_soi_cf_neg = _neg_radio("fac_soi_cf_neg", "Is (equals)", "Is NOT (does not equal)")
            fac_soi_cf_field = st.text_input("Custom Field Name (item level)", key="fac_soi_cf_field",
                placeholder="e.g. custom  or  product_type  or  delivery_tag")
            fac_soi_cf_value = st.text_input("Value(s) to match (exact) — several separated by commas", key="fac_soi_cf_value",
                placeholder="e.g. giftbox3  or  express  or  fragile")
            _soi_name = fac_soi_cf_field.strip() or "custom"
            st.info(
                "⚙️ **Channel Configuration Required**\n\n"
                "Add the following in the channel's **Additional Custom Field Mapping** in OrderHub. "
                "Replace `custom` with your field name (`%s`):\n\n" % (fac_soi_cf_field.strip() or "your_field_name")
                + "```json\n%s\n```" % json.dumps([{_soi_name: cm_expr_item_property(_soi_name)}], indent=2, ensure_ascii=False)
            )
    st.write("")

    if st.button("⚙️ Compile Facility Rule", type="primary", key="fac_compile"):
        if fac_use_pincode and fac_pin_mode == "Type manually" and fac_pincode_val.strip():
            _m = list(dict.fromkeys(csv_items(fac_pincode_val)))
            _lim = effective_pin_limit(fac_pin_limit)
            if _lim and len(_m) > _lim:
                fac_pincode_rules = split_pincodes(_m, _lim)
        warnings_list = []
        if fac_use_channel and fac_channel_val.strip():
            validate_inputs(warnings_list, "Channel Code", fac_channel_val, "channel")
        if fac_use_pincode and fac_pincode_val.strip():
            validate_inputs(warnings_list, "Pincode", fac_pincode_val, "pincode")
        if warnings_list:
            st.warning("⚠️ Please review before using this rule:")
            for w in warnings_list: st.markdown(f"- {w}")

        parts = []
        if fac_use_channel and fac_channel_val.strip():
            e = smart_format_string(fac_channel_val, "#saleOrder.channel.code", fac_channel_icase, fac_channel_strip, negate=fac_channel_neg)
            if e: parts.append(e)
        if fac_inv != "NONE":
            parts.append(f"#allocationCriteria.{fac_inv}()")
        if fac_use_payment and fac_payment_val:
            parts.append(eq_any("#saleOrder.paymentMethod.code", [fac_payment_val], negate=fac_payment_neg))
        if fac_use_tps:
            parts.append("#saleOrder.thirdPartyShipping" if fac_tps_value == "true" else "!#saleOrder.thirdPartyShipping")
        if fac_use_state and fac_state_val.strip():
            e = format_multi_value_condition(fac_state_val, "#saleOrderItem.shippingAddress.stateCode", negate=fac_state_neg)
            if e: parts.append(e)
        if fac_use_pincode and fac_pincode_val.strip() and not (len(fac_pincode_rules) > 1):
            # With bulk upload and several rules, each rule gets its own pincode group instead (below).
            e = format_multi_value_condition(fac_pincode_val, "#saleOrderItem.shippingAddress.pincode", negate=fac_pin_neg)
            if e: parts.append(e)
        if fac_use_city and fac_city_val.strip():
            e = format_multi_value_condition(fac_city_val, "#saleOrderItem.shippingAddress.city", negate=fac_city_neg)
            if e: parts.append(e)
        if fac_use_country and fac_country_val.strip():
            e = format_not_equals_condition(fac_country_val, "#saleOrderItem.shippingAddress.countryCode") if fac_country_mode == "not_equals" else format_multi_value_condition(fac_country_val, "#saleOrderItem.shippingAddress.countryCode")
            if e: parts.append(e)
        if fac_use_sku and fac_sku_val.strip():
            sku_items = csv_items(fac_sku_val)
            if sku_items:
                parts.append(sku_condition("#saleOrder.saleOrderItems", sku_items, fac_sku_mode, "size"))
        if fac_use_bundle:
            if fac_bundle_notnull_only:
                parts.append(bundle_condition("#saleOrder.saleOrderItems", [], fac_bundle_mode, any_bundle=True))
            elif fac_bundle_val.strip():
                bundle_items = csv_items(fac_bundle_val)
                if bundle_items:
                    parts.append(bundle_condition("#saleOrder.saleOrderItems", bundle_items, fac_bundle_mode))
        tag_items = [sq(t.strip()) for t in fac_tag_val.split(",") if t.strip()] if (fac_use_tag and fac_tag_val.strip()) else []
        sku_tag_items = []
        if tag_items:
            if fac_tag_level == "order":
                if not fac_tag_neg and fac_tag_combine == "all":
                    for _t in tag_items:
                        parts.append(tag_condition("#saleOrder.saleOrderItems", [_t]))
                else:
                    parts.append(tag_condition("#saleOrder.saleOrderItems", tag_items, fac_tag_neg))
            elif fac_tag_neg or not fac_tag_split:
                parts.append(item_tag_condition(tag_items, fac_tag_neg))
            else:
                sku_tag_items = tag_items
        if fac_use_brand and fac_brand_val.strip():
            _brands = csv_items(fac_brand_val)
            if _brands:
                parts.append(brand_condition("#saleOrder.saleOrderItems", _brands, fac_brand_neg))
        if fac_use_cf and fac_cf_field.strip():
            _cf_kind = {"contains": "contains", "equalsIgnoreCase": "equals", "not_null": "exists"}.get(fac_cf_match, "contains")
            e = cf_condition("#saleOrder", fac_cf_field.strip(), _cf_kind, csv_items(fac_cf_value) if fac_cf_value else [],
                             fac_cf_neg, fac_cf_combine, fac_cf_strip, fac_cf_icase)
            if e: parts.append(e)
        if fac_use_soi_cf and fac_soi_cf_field.strip() and fac_soi_cf_value.strip():
            _soi_vals = csv_items(fac_soi_cf_value)
            if len(_soi_vals) == 1 and not fac_soi_cf_neg:
                soi_g = cf_getter("#saleOrderItem", fac_soi_cf_field.strip())
                parts.append(f"{soi_g} != null"); parts.append(f"{soi_g}.equals('{_soi_vals[0]}')")
            else:
                e = cf_condition("#saleOrderItem", fac_soi_cf_field.strip(), "equals", _soi_vals, fac_soi_cf_neg, exact=True)
                if e: parts.append(e)

        if not parts and not fac_pincode_rules and not sku_tag_items:
            st.error("Please fill in at least one condition.")
        else:

            if sku_tag_items:
                if fac_pincode_rules and len(fac_pincode_rules) > 1:
                    st.success(f"✅ Generated {len(sku_tag_items) * len(fac_pincode_rules)} rule(s)")
                    for tag in sku_tag_items:
                        st.markdown(f"##### 🏷️ Tag: `{tag}`")
                        for i, chunk in enumerate(fac_pincode_rules, 1):
                            tag_parts = list(parts)
                            quoted = ", ".join(f"'{p}'" for p in chunk)
                            tag_parts.append(f"#saleOrderItem.shippingAddress.pincode == '{chunk[0]}'" if len(chunk)==1 else f"T(com.orderhub.core.utils.StringUtils).equalsAny(#saleOrderItem.shippingAddress.pincode, {quoted})")
                            tag_parts.append(f"#saleOrderItem.itemType.hasAnyTag('{sq(tag)}')")
                            with st.expander(f"{tag} — Group {i} ({len(chunk)} pincodes)", expanded=(i==1)):
                                st.code("#{\n  " + " and\n  ".join(tag_parts) + "\n}", language="java")
                else:
                    st.success(f"✅ Generated {len(sku_tag_items)} rule(s) — one per tag")
                    st.info("🔖 SKU-level rules — orders with mixed tags will split across facilities if splitting is enabled.")
                    for tag in sku_tag_items:
                        tag_parts = list(parts) + [f"#saleOrderItem.itemType.hasAnyTag('{sq(tag)}')"]
                        with st.expander(f"🏷️ Rule for tag: {tag}", expanded=True):
                            st.caption(f"Point this rule to the **{tag} facility** in OrderHub.")
                            st.code("#{\n  " + " and\n  ".join(tag_parts) + "\n}", language="java")
            elif fac_pincode_rules and len(fac_pincode_rules) > 1:
                st.success(f"✅ Generated {len(fac_pincode_rules)} rule(s)")
                for i, chunk in enumerate(fac_pincode_rules, 1):
                    chunk_parts = list(parts)
                    quoted = ", ".join(f"'{p}'" for p in chunk)
                    chunk_parts.append(f"#saleOrderItem.shippingAddress.pincode == '{chunk[0]}'" if len(chunk)==1 else f"T(com.orderhub.core.utils.StringUtils).equalsAny(#saleOrderItem.shippingAddress.pincode, {quoted})")
                    with st.expander(f"Rule {i} of {len(fac_pincode_rules)} — {len(chunk)} pincodes", expanded=(i==1)):
                        st.code("#{\n  " + " and\n  ".join(chunk_parts) + "\n}", language="java")
            else:
                st.success("✅ Rule compiled")
                st.code("#{\n  " + " and\n  ".join(parts) + "\n}", language="java")
                st.caption("📋 **What this rule does:** Allocates the order to this facility only when all the conditions above are met.")


# =====================================================================
# ⚙️ RULE COMPILER — SHIPPING PROVIDER
# =====================================================================

def render_shipping_compiler():
    st.caption("Select Forward for standard outbound orders, or Reverse for returns and RTOs.")
    st.write("")

    # ── Forward / Reverse mini tab ────────────────────────────────
    if "sp_rule_type" not in st.session_state:
        st.session_state.sp_rule_type = "forward"

    st.markdown("""
<style>
div.sp-tab-row { display: flex; gap: 8px; margin-bottom: 1.2rem; }
</style>
""", unsafe_allow_html=True)

    sp_col1, sp_col2, sp_col3 = st.columns([2, 2, 8])
    with sp_col1:
        fwd_active = st.session_state.sp_rule_type == "forward"
        if st.button(
            "🚚  Forward",
            key="sp_tab_forward",
            use_container_width=True,
            type="primary" if fwd_active else "secondary"
        ):
            st.session_state.sp_rule_type = "forward"
            st.rerun()
    with sp_col2:
        rev_active = st.session_state.sp_rule_type == "reverse"
        if st.button(
            "🔄  Reverse",
            key="sp_tab_reverse",
            use_container_width=True,
            type="primary" if rev_active else "secondary"
        ):
            st.session_state.sp_rule_type = "reverse"
            st.rerun()
    with sp_col3:
        st.write("")

    is_reverse = st.session_state.sp_rule_type == "reverse"

    if is_reverse:
        st.markdown('<div class="banner-rev">🔄 <strong>Reverse Pickup mode</strong> — fields below use <code>#reversePickup</code> context</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="banner-fwd">🚚 <strong>Forward Shipment mode</strong> — fields below use <code>#shippingPackage</code> context</div>', unsafe_allow_html=True)

    st.write("")

    # ════════════════════════════════════════════════════════════
    # REVERSE PICKUP
    # ════════════════════════════════════════════════════════════
    if is_reverse:

        # ORDER
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📦 Order</span></div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Return Channel Code**")
            rev_channel_neg = _neg_radio("rev_channel_neg", "Is (equals)", "Is not (does not equal)")
            rev_channel_val = st.text_input("Channel Code(s)", key="rev_channel_val",
                placeholder="Single: SHOPIFY  |  Multiple: SHOPIFY, CUSTOM",
                help="Channel code of the original order being returned. Always uses case-insensitive matching for reverse pickup.")
        with col2:
            st.markdown("**Box Weight (grams)**")
            rev_use_weight = st.checkbox("Apply Box Weight Filter", key="rev_use_weight",
                help="Filters by the physical weight of the return package.\n\nUses #reversePickup.boxWeight — both bounds are exclusive (> min, < max).")
            rev_weight_min = rev_weight_max = ""
            if rev_use_weight:
                rev_weight_min = st.text_input("Min weight — exclusive > (blank = no lower bound)", key="rev_weight_min", placeholder="e.g. 0").strip()
                rev_weight_max = st.text_input("Max weight — exclusive < (blank = no upper bound)", key="rev_weight_max", placeholder="e.g. 4999").strip()

        st.write("")
        col3, col4 = st.columns(2)
        with col3:
            st.markdown("**Payment Method**")
            rev_use_payment = st.checkbox("Apply Payment Method Filter", key="rev_use_payment",
                help="Filters by the original order's payment type.")
            rev_payment_val = ""
            rev_payment_neg = False
            if rev_use_payment:
                rev_payment_neg = _neg_radio("rev_payment_neg", "Is", "Is not")
                rev_payment_val = st.selectbox("Payment Method", ["COD","PREPAID"], key="rev_payment_val")
        with col4:
            st.write("")

        # PICKUP LOCATION (no pincode for reverse — not supported)
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📍 Pickup Location</span></div>', unsafe_allow_html=True)

        col5, col6 = st.columns(2)
        with col5:
            st.markdown("**State Code**")
            rev_use_state = st.checkbox("Apply State Code Filter", key="rev_use_state",
                help="Restrict this rule to returns being picked up from specific states.")
            rev_state_val = ""
            rev_state_neg = False
            if rev_use_state:
                rev_state_neg = _neg_radio("rev_state_neg", "Is one of these states", "Is NOT one of these states")
                rev_state_val = state_input("rev")
        with col6:
            rev_use_city, rev_city_val = city_multiselect("rev", label="City")
            rev_city_neg = _neg_radio("rev_city_neg", "Is in the list", "Is NOT in the list") if rev_use_city else False
        st.write("")

        if st.button("⚙️ Compile Reverse Pickup Rule", type="primary", key="rev_compile"):
            if rev_use_weight and rev_weight_min and rev_weight_max and re.match(r'^\d+(\.\d+)?$', rev_weight_min) and re.match(r'^\d+(\.\d+)?$', rev_weight_max) and float(rev_weight_min) >= float(rev_weight_max):
                st.warning("⚠️ Box weight: minimum must be less than maximum — this rule can never match.")
            rev_parts = []
            if rev_channel_val.strip():
                e = smart_format_string(rev_channel_val, "#reversePickup.saleOrder.channel.code", use_ignore_case=True, negate=rev_channel_neg)
                if e: rev_parts.append(e)
            if rev_use_payment and rev_payment_val:
                rev_parts.append(eq_any("#reversePickup.saleOrder.paymentMethod.code", [rev_payment_val], negate=rev_payment_neg))
            if rev_use_weight:
                if rev_weight_min and rev_weight_max:
                    rev_parts.append(f"(#reversePickup.boxWeight > {rev_weight_min} and #reversePickup.boxWeight < {rev_weight_max})")
                elif rev_weight_min: rev_parts.append(f"#reversePickup.boxWeight > {rev_weight_min}")
                elif rev_weight_max: rev_parts.append(f"#reversePickup.boxWeight < {rev_weight_max}")
            if rev_use_state and rev_state_val.strip():
                e = format_multi_value_condition(rev_state_val, "#reversePickup.shippingAddress.stateCode", negate=rev_state_neg)
                if e: rev_parts.append(e)
            if rev_use_city and rev_city_val.strip():
                e = format_multi_value_condition(rev_city_val, "#reversePickup.shippingAddress.city", negate=rev_city_neg)
                if e: rev_parts.append(e)
            if not rev_parts:
                st.error("Please fill in at least one condition.")
            else:
                st.success("✅ Rule compiled")
                st.code("#{\n  " + " and\n  ".join(rev_parts) + "\n}", language="java")
                st.caption("📋 **What this rule does:** Assigns this reverse pickup courier when all the conditions above are matched for the return.")

    # ════════════════════════════════════════════════════════════
    # FORWARD SHIPPING
    # ════════════════════════════════════════════════════════════
    else:

        # ORDER
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📦 Order</span></div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Channel Code**")
            sp_use_channel = st.checkbox("Apply Channel Code Filter", key="sp_use_channel",
                help="The sales channel this order came from.\n\nSingle → matches one channel.\nMultiple (comma-separated) → matches any of them.")
            sp_channel_val = ""; sp_channel_icase = False; sp_channel_strip = False; sp_channel_neg = False
            if sp_use_channel:
                sp_channel_neg = _neg_radio("sp_channel_neg", "Is (equals)", "Is not (does not equal)")
                sp_channel_val = st.text_input("Channel Code(s)", key="sp_channel_val",
                    placeholder="Single: SHOPIFY  |  Multiple: FLIPKART, AMAZON_IN")
                sp_channel_icase = st.checkbox("Case-Insensitive Match", key="sp_channel_icase")
                sp_channel_strip = st.checkbox("Strip Spaces", key="sp_channel_strip")
        with col2:
            st.markdown("**Payment Method**")
            sp_use_payment = st.checkbox("Apply Payment Method Filter", key="sp_use_payment",
                help="COD: cash on delivery.\nPREPAID: paid online.\n\nUseful for assigning dedicated COD couriers.")
            sp_payment_val = ""
            sp_payment_neg = False
            if sp_use_payment:
                sp_payment_neg = _neg_radio("sp_payment_neg", "Is", "Is not")
                sp_payment_val = st.selectbox("Payment Method", ["COD","PREPAID"], key="sp_payment_val")

        st.write("")
        col3, col4 = st.columns(2)
        with col3:
            st.markdown("**Package Weight (grams)**")
            sp_use_weight = st.checkbox("Apply Weight Filter", key="sp_use_weight",
                help="Filter by actual package weight.\n\nMin bound is exclusive (>), max bound is inclusive (<=).\n\nThis ensures adjacent weight slabs don't overlap.")
            sp_weight_min = sp_weight_max = ""
            if sp_use_weight:
                sp_weight_min = st.text_input("Min weight — exclusive > (blank = no lower bound)", key="sp_weight_min", placeholder="e.g. 500").strip()
                sp_weight_max = st.text_input("Max weight — inclusive <= (blank = no upper bound)", key="sp_weight_max", placeholder="e.g. 1000").strip()
        with col4:
            st.markdown("**Total Order Price**")
            sp_use_price = st.checkbox("Apply Price Filter", key="sp_use_price",
                help="Filter by total declared order value.\n\nMin bound exclusive (>), max bound inclusive (<=).\n\nUseful for routing high-value orders to insured couriers.")
            sp_price_min = sp_price_max = ""
            if sp_use_price:
                sp_price_min = st.text_input("Min price — exclusive > (blank = no lower bound)", key="sp_price_min", placeholder="e.g. 0").strip()
                sp_price_max = st.text_input("Max price — inclusive <= (blank = no upper bound)", key="sp_price_max", placeholder="e.g. 6000").strip()

        # DELIVERY LOCATION
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">📍 Delivery Location</span></div>', unsafe_allow_html=True)

        col5, col6 = st.columns(2)
        with col5:
            st.markdown("**State Code**")
            sp_use_state = st.checkbox("Apply State Code Filter", key="sp_use_state",
                help="Restrict courier selection to shipments going to specific states.")
            sp_state_val = ""
            sp_state_neg = False
            if sp_use_state:
                sp_state_neg = _neg_radio("sp_state_neg", "Is one of these states", "Is NOT one of these states")
                sp_state_val = state_input("sp")
        with col6:
            st.markdown("**Pincode**")
            sp_use_pincode = st.checkbox("Apply Pincode Filter", key="sp_use_pincode",
                help="Restrict courier selection to specific delivery pincodes.\n\nLong lists are split into several rules automatically. You choose how many pincodes go in each rule.")
            sp_pincode_val = ""; sp_pincode_rules = []; sp_pin_limit = DEFAULT_PINS_PER_RULE; sp_pin_neg = False
            if sp_use_pincode:
                sp_pin_neg = _neg_radio("sp_pin_neg", "Is in the list", "Is NOT in the list")
                if sp_pin_neg:
                    sp_pin_limit = 0
                    st.caption("Excluding pincodes: the whole list goes into ONE rule. Splitting it would change the meaning, "
                               "because a pincode excluded in one group would still match another group's rule.")
                else:
                    sp_pin_limit = st.number_input("Pincodes per rule (0 = no limit)", min_value=0, value=DEFAULT_PINS_PER_RULE, step=1,
                        key="sp_pin_limit", help=PIN_LIMIT_HELP)
                sp_pin_mode = st.radio("Entry method", ["Type manually","Upload file (large lists)"], horizontal=True, key="sp_pin_mode")
                if sp_pin_mode == "Type manually":
                    sp_pincode_val = st.text_area("Pincode(s)", key="sp_pincode_val",
                        placeholder="Single: 560001  |  Multiple: 560001, 560002", height=80)
                else:
                    with st.expander("📄 How to prepare your file", expanded=False):
                        st.markdown("One pincode per line, or comma-separated. Must be exactly 6 digits.")
                        import io as _io2
                        _t2 = _io2.StringIO(); _t2.write("pincode\n")
                        for p in ["560001","560002","560003","400001","110001"]: _t2.write(f"{p}\n")
                        st.download_button("⬇️ Download Template", data=_t2.getvalue(), file_name="pincode_template.csv", mime="text/csv", key="sp_pin_template_dl")
                    sp_pin_file = st.file_uploader("Upload pincode file", type=["csv","txt"], key="sp_pin_file")
                    if sp_pin_file:
                        raw_sp = sp_pin_file.read().decode("utf-8-sig", errors="ignore")
                        all_sp_pins = list(dict.fromkeys(p.strip() for p in re.split(r'[\n,]+', raw_sp) if re.match(r'^\d{6}$', p.strip())))
                        bad_sp = [p.strip() for p in re.split(r'[\n,]+', raw_sp) if p.strip() and not re.match(r'^\d{6}$', p.strip())]
                        if bad_sp: st.warning(f"⚠️ Skipped {len(bad_sp)} invalid")
                        if all_sp_pins:
                            sp_chunks = split_pincodes(all_sp_pins, sp_pin_limit)
                            sp_pincode_rules = sp_chunks
                            st.success(f"✅ {len(all_sp_pins)} pincodes → {len(sp_chunks)} rule(s)")
                            sp_pincode_val = ",".join(all_sp_pins)

        st.write("")
        col7, col8 = st.columns(2)
        with col7:
            sp_use_city, sp_city_val = city_multiselect("sp")
            sp_city_neg = _neg_radio("sp_city_neg", "Is in the list", "Is NOT in the list") if sp_use_city else False
        with col8:
            sp_use_country, sp_country_val, sp_country_mode = country_selectbox("sp")

        # PRODUCT
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">🏷️ Product</span></div>', unsafe_allow_html=True)

        col9, col10 = st.columns(2)
        with col9:
            st.markdown("**Number of Items**")
            sp_use_items = st.checkbox("Apply Item Count Filter", key="sp_use_items",
                help="Filter by how many line items are in the shipping package.\n\nUseful for assigning different couriers for single-item vs bulk shipments.")
            sp_items_op = "<="; sp_items_val = ""
            if sp_use_items:
                sp_items_op = st.selectbox("Operator", ["<=","<",">=",">","==","!="],
                    format_func=lambda x: {"<=":"<= Up to N items","<":"< Fewer than N",">=":">= At least N",">":"> More than N","==":"== Exactly N","!=":"!= Not exactly N"}[x],
                    key="sp_items_op")
                sp_items_val = st.text_input("Item count", key="sp_items_val", placeholder="e.g. 12").strip()
        with col10:
            st.markdown("**Item Tag**")
            sp_use_tag = st.checkbox("Apply Item Tag Filter", key="sp_use_tag",
                help="Filter by product tags from the OrderHub item master.\n\nChecks if at least one item in the package has this tag.")
            sp_tag_val = ""; sp_tag_neg = False; sp_tag_combine = "any"
            if sp_use_tag:
                sp_tag_neg = _neg_radio("sp_tag_neg", "Has the tag", "Does NOT have the tag")
                sp_tag_val = st.text_input("Tag Value(s)", key="sp_tag_val",
                    placeholder="One: sofa  |  Several, separated by commas: sofa, Furniture")
                if sp_tag_neg:
                    st.caption("No item in the package has any of these tags.")
                elif len(csv_items(sp_tag_val)) > 1:
                    sp_tag_combine = st.radio("When several tags are given", ["any", "all"], key="sp_tag_combine", horizontal=True,
                        format_func=lambda x: "Package must have ANY of the tags" if x == "any" else "Package must have ALL of the tags")

        st.write("")
        col11, col12 = st.columns(2)
        with col11:
            st.markdown("**SKU Code**")
            sp_use_sku = st.checkbox("Apply SKU Code Filter", key="sp_use_sku",
                help="Filter by product SKU code.\n\nChecks if at least one item in the package matches the given SKU(s). Uses itemType.skuCode.")
            sp_sku_val = ""; sp_sku_mode = "any"
            if sp_use_sku:
                sp_sku_mode = st.radio("Match", ["any", "none", "only"], key="sp_sku_mode", horizontal=True,
                    format_func=lambda x: {"any": "Package contains any of these", "none": "Package contains none of these", "only": "Every item is one of these"}[x])
                sp_sku_val = st.text_area("SKU Code(s)", key="sp_sku_val",
                    placeholder="Single: SKU001  |  Multiple: SKU001, SKU002", height=80)
        with col12:
            st.markdown("**Bundle SKU Code**")
            sp_use_bundle = st.checkbox("Apply Bundle SKU Code Filter", key="sp_use_bundle",
                help="Filter by bundle/combo product SKU.")
            sp_bundle_val = ""; sp_bundle_notnull_only = False; sp_bundle_mode = "any"
            if sp_use_bundle:
                sp_bundle_mode = st.radio("Match", ["any", "none"], key="sp_bundle_mode", horizontal=True,
                    format_func=lambda x: "Package contains" if x == "any" else "Package contains none of")
                sp_bundle_notnull_only = st.checkbox("Just check if any bundle exists", key="sp_bundle_notnull_only")
                if not sp_bundle_notnull_only:
                    sp_bundle_val = st.text_area("Bundle SKU Code(s)", key="sp_bundle_val",
                        placeholder="Single: BUNDLE001  |  Multiple: BUNDLE001, BUNDLE002", height=80)

        st.write("")
        col13, col14 = st.columns(2)
        with col13:
            st.markdown("**Shipping Package Type**")
            sp_use_spt = st.checkbox("Apply Package Type Filter", key="sp_use_spt",
                help="Filter by the type/category code assigned to the shipping package in OrderHub.\n\nThe code must match exactly as configured in your OrderHub shipping package type master.")
            sp_spt_val = ""; sp_spt_neg = False
            if sp_use_spt:
                sp_spt_neg = _neg_radio("sp_spt_neg", "Is", "Is not")
                sp_spt_val = st.text_input("Package Type Code", key="sp_spt_val", placeholder="e.g. A15  or  T-R1").strip()
        with col14:
            st.write("")

        # ADVANCED
        st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">⚙️ Advanced</span></div>', unsafe_allow_html=True)

        col15, col16 = st.columns(2)
        with col15:
            st.markdown("**Custom Field**")
            sp_use_cf = st.checkbox("Apply Custom Field Filter", key="sp_use_cf",
                help="Extra fields from the sales channel — e.g. Tags, Courier_Preference, GiftNote.\n\nField name must match exactly as configured in OrderHub.")
            sp_cf_field = ""; sp_cf_match = "contains"; sp_cf_value = ""; sp_cf_strip = False
            sp_cf_neg = False; sp_cf_combine = "any"; sp_cf_icase = False; sp_cf_scope = "order"
            if sp_use_cf:
                sp_cf_scope = st.radio("Where is the custom field stored?", ["order", "package"], key="sp_cf_scope", horizontal=True,
                    format_func=lambda x: "On the order" if x == "order" else "On the shipping package",
                    help="On the order: the custom field belongs to the sale order (the usual case).\n\n"
                         "On the shipping package: the custom field belongs to the shipping package itself. "
                         "This is less common, so confirm the field is defined on the Shipping Package in OrderHub.")
                if sp_cf_scope == "package":
                    st.caption("Package-level custom fields are less common — confirm the field is defined on the Shipping Package in OrderHub and test the rule.")
                sp_cf_field = st.text_input("Custom Field Name", key="sp_cf_field", placeholder="e.g. Tags  or  Courier_Preference")
                sp_cf_match = st.selectbox("Match type", ["contains", "equalsIgnoreCase", "not_null"],
                    format_func=lambda x: {"contains": "🔍 Contains — the field has this word somewhere",
                                           "equalsIgnoreCase": "✅ Equals — the field is exactly this value (capital letters ignored)",
                                           "not_null": "📌 Exists — any value is enough"}[x],
                    key="sp_cf_match")
                sp_cf_neg = _neg_radio("sp_cf_neg", "Is (matches)", "Is NOT (does not match / does not exist)")
                if sp_cf_match != "not_null":
                    sp_cf_value = st.text_input("Value(s) to match", key="sp_cf_value",
                        placeholder="One: Express  |  Several, separated by commas: Express, COURIER_A_5KG")
                    _spcf_n = len(csv_items(sp_cf_value))
                    if _spcf_n > 1 and sp_cf_neg:
                        st.caption("Is NOT + several values: the field must contain none of them (a missing field passes).")
                    elif _spcf_n > 1 and sp_cf_match == "contains":
                        sp_cf_combine = st.radio("When several values are given", ["any", "all"], key="sp_cf_combine", horizontal=True,
                            format_func=lambda x: "Field has ANY of the values" if x == "any" else "Field has ALL of the values")
                if sp_cf_match in ("contains", "equalsIgnoreCase"):
                    sp_cf_strip = st.checkbox("Ignore spaces in field value", key="sp_cf_strip")
                if sp_cf_match == "contains":
                    sp_cf_icase = st.checkbox("Ignore capital letters", key="sp_cf_icase")
        with col16:
            st.write("")
        st.write("")

        if st.button("⚙️ Compile Shipping Provider Rule", type="primary", key="sp_compile"):
            warnings_list = []
            if sp_use_pincode and sp_pin_mode == "Type manually" and sp_pincode_val.strip():
                _m = list(dict.fromkeys(csv_items(sp_pincode_val)))
                _lim = effective_pin_limit(sp_pin_limit)
                if _lim and len(_m) > _lim:
                    sp_pincode_rules = split_pincodes(_m, _lim)
            for _lo, _hi, _lbl in [(sp_weight_min, sp_weight_max, "Weight"), (sp_price_min, sp_price_max, "Price")]:
                if _lo and _hi and re.match(r'^\d+(\.\d+)?$', _lo) and re.match(r'^\d+(\.\d+)?$', _hi) and float(_lo) >= float(_hi):
                    warnings_list.append(f"**{_lbl}:** minimum ({_lo}) must be less than maximum ({_hi}) — this rule can never match.")
            if sp_use_channel and sp_channel_val.strip(): validate_inputs(warnings_list, "Channel Code", sp_channel_val, "channel")
            if sp_use_pincode and sp_pincode_val.strip(): validate_inputs(warnings_list, "Pincode", sp_pincode_val, "pincode")
            if sp_use_weight:
                if sp_weight_min: validate_inputs(warnings_list, "Min Weight", sp_weight_min, "number")
                if sp_weight_max: validate_inputs(warnings_list, "Max Weight", sp_weight_max, "number")
            if sp_use_price:
                if sp_price_min: validate_inputs(warnings_list, "Min Price", sp_price_min, "number")
                if sp_price_max: validate_inputs(warnings_list, "Max Price", sp_price_max, "number")
            if warnings_list:
                st.warning("⚠️ Please review:")
                for w in warnings_list: st.markdown(f"- {w}")

            parts = []
            if sp_use_channel and sp_channel_val.strip():
                e = smart_format_string(sp_channel_val, "#shippingPackage.saleOrder.channel.code", sp_channel_icase, sp_channel_strip, negate=sp_channel_neg)
                if e: parts.append(e)
            if sp_use_payment and sp_payment_val:
                parts.append(eq_any("#shippingPackage.saleOrder.paymentMethod.code", [sp_payment_val], negate=sp_payment_neg))
            if sp_use_weight:
                if sp_weight_min: parts.append(f"#shippingPackage.actualWeight > {sp_weight_min}")
                if sp_weight_max: parts.append(f"#shippingPackage.actualWeight <= {sp_weight_max}")
            if sp_use_price:
                if sp_price_min: parts.append(f"#shippingPackage.totalPrice > {sp_price_min}")
                if sp_price_max: parts.append(f"#shippingPackage.totalPrice <= {sp_price_max}")
            if sp_use_state and sp_state_val.strip():
                e = format_multi_value_condition(sp_state_val, "#shippingPackage.shippingAddress.stateCode", negate=sp_state_neg)
                if e: parts.append(e)
            if sp_use_pincode and sp_pincode_val.strip() and not (len(sp_pincode_rules) > 1):
                # With bulk upload and several rules, each rule gets its own pincode group instead (below).
                e = format_multi_value_condition(sp_pincode_val, "#shippingPackage.shippingAddress.pincode", negate=sp_pin_neg)
                if e: parts.append(e)
            if sp_use_city and sp_city_val.strip():
                e = format_multi_value_condition(sp_city_val, "#shippingPackage.shippingAddress.city", negate=sp_city_neg)
                if e: parts.append(e)
            if sp_use_country and sp_country_val.strip():
                e = format_not_equals_condition(sp_country_val, "#shippingPackage.shippingAddress.countryCode") if sp_country_mode == "not_equals" else format_multi_value_condition(sp_country_val, "#shippingPackage.shippingAddress.countryCode")
                if e: parts.append(e)
            if sp_use_items and sp_items_val:
                parts.append(f"#shippingPackage.saleOrderItems.size() {sp_items_op} {sp_items_val}")
            if sp_use_tag and sp_tag_val.strip():
                _sp_tags = csv_items(sp_tag_val)
                if _sp_tags:
                    parts.append(tag_condition("#shippingPackage.saleOrderItems", _sp_tags, sp_tag_neg, sp_tag_combine))
            if sp_use_sku and sp_sku_val.strip():
                sku_items = csv_items(sp_sku_val)
                if sku_items:
                    parts.append(sku_condition("#shippingPackage.saleOrderItems", sku_items, sp_sku_mode, "first"))
            if sp_use_bundle:
                if sp_bundle_notnull_only:
                    parts.append(bundle_condition("#shippingPackage.saleOrderItems", [], sp_bundle_mode, any_bundle=True))
                elif sp_bundle_val.strip():
                    bundle_items = csv_items(sp_bundle_val)
                    if bundle_items:
                        parts.append(bundle_condition("#shippingPackage.saleOrderItems", bundle_items, sp_bundle_mode))
            if sp_use_spt and sp_spt_val:
                parts.append(eq_any("#shippingPackage.shippingPackageType.code", [sq(sp_spt_val)], negate=sp_spt_neg))
            if sp_use_cf and sp_cf_field.strip():
                _spcf_kind = {"contains": "contains", "equalsIgnoreCase": "equals", "not_null": "exists"}.get(sp_cf_match, "contains")
                _spcf_ctx = "#shippingPackage" if sp_cf_scope == "package" else "#shippingPackage.saleOrder"
                e = cf_condition(_spcf_ctx, sp_cf_field.strip(), _spcf_kind, csv_items(sp_cf_value) if sp_cf_value else [],
                                 sp_cf_neg, sp_cf_combine, sp_cf_strip, sp_cf_icase)
                if e: parts.append(e)

            if not parts and not sp_pincode_rules:
                st.error("Please fill in at least one condition.")
            elif sp_pincode_rules and len(sp_pincode_rules) > 1:
                st.success(f"✅ Generated {len(sp_pincode_rules)} rule(s)")
                for i, chunk in enumerate(sp_pincode_rules, 1):
                    chunk_parts = list(parts)
                    quoted = ", ".join(f"'{p}'" for p in chunk)
                    chunk_parts.append(f"#shippingPackage.shippingAddress.pincode == '{chunk[0]}'" if len(chunk)==1 else f"T(com.orderhub.core.utils.StringUtils).equalsAny(#shippingPackage.shippingAddress.pincode, {quoted})")
                    with st.expander(f"Rule {i} of {len(sp_pincode_rules)} — {len(chunk)} pincodes", expanded=(i==1)):
                        st.code("#{\n  " + " and\n  ".join(chunk_parts) + "\n}", language="java")
            else:
                st.success("✅ Rule compiled")
                st.code("#{\n  " + " and\n  ".join(parts) + "\n}", language="java")
                st.caption("📋 **What this rule does:** Assigns this shipping provider/courier when all the conditions above are matched for the outbound shipment.")


def render_inventory_compiler():
    st.caption("Check the stock pools to include. Base deductions (open sales, pendency, blocked stock) are always applied.")
    st.write("")

    sub_type = st.selectbox("Formula Variant",
        ["DEFAULT","BUFFER_3","BUFFER_1","ZERO_SYNC"],
        format_func=lambda x: {
            "DEFAULT":"Standard — push actual calculated stock",
            "BUFFER_3":"Buffer 3 — push 0 if stock ≤ 3 units",
            "BUFFER_1":"Buffer 1 — push 0 if stock ≤ 1 unit",
            "ZERO_SYNC":"Zero Sync — always push 0 (suppress SKU on channel)"
        }[x], key="inv_sub_type",
        help="• Standard: pushes real available stock\n• Buffer 3/1: safety guard — syncs 0 when stock critically low, avoids overselling\n• Zero Sync: always syncs 0 — used to temporarily delist a SKU without touching actual inventory")

    v_inv = st.checkbox("Include Virtual Inventory", key="calc_v_inv",
        help="Adds `#inventorySnapshot.virtualInventory`.\n\nEnable when channel sync should count virtual/buffer reservation stock in addition to physical stock.")
    v_nd = st.checkbox("Include Vendor / Drop-Ship Inventory", key="calc_v_nd",
        help="Adds `#inventorySnapshot.vendorInventory`.\n\nEnable for channels/SKUs that can be fulfilled from vendor or drop-ship warehouses.")
    unproc = st.checkbox("Deduct Unprocessed Orders (Amazon Flex / Slab Channels)", key="calc_unproc",
        help="Subtracts `#unprocessedOrderInventory`.\n\nUnprocessed orders are placed on the channel but haven't entered OrderHub's pipeline — they still consume stock and must be deducted.\n\nCritical for Amazon Flex and batch/slab channel integrations.")

    st.write("")
    if st.button("⚙️ Compile Inventory Formula", type="primary", key="inv_compile"):
        inv_part = "#inventorySnapshot.inventory"
        if v_inv: inv_part += " + #inventorySnapshot.virtualInventory"
        if v_nd:  inv_part += " + #inventorySnapshot.vendorInventory"
        deduct = ("- #inventorySnapshot.openSale - #pendency - (#failedOrderInventory?:0) "
                  "- #inventoryBlockedOnOtherChannels - #inventorySnapshot.pendingInventoryAssessment")
        if unproc: deduct += " - #unprocessedOrderInventory"
        core = f"{inv_part} {deduct}"
        if sub_type == "DEFAULT":    out = f"#{{{core}}}"
        elif sub_type == "BUFFER_3": out = f"#{{({core})<=3?0:({core})}}"
        elif sub_type == "BUFFER_1": out = f"#{{({core})<=1?0:({core})}}"
        else:                        out = f"#{{({core})*0}}"
        st.success("✅ Formula compiled successfully")
        st.code(out, language="java")

# =====================================================================
# MAIN LAYOUT — MODULE SELECTOR → TABS
# =====================================================================

# =====================================================================
# 🧩 CUSTOMIZATION — Additional Custom Field Mapping · Order Customization
# =====================================================================

CM_OTHER = "__other__"
CM_MAX_FIELDS = 30          # the largest mapping in existing channel configurations has 16 fields

# Common fields on the incoming Shopify order. Labels are plain-language; the key is the real field name.
CM_ORDER_FIELDS = [
    ("tags",                  "Order tags"),
    ("note",                  "Order note"),
    ("payment_gateway_names", "Payment gateway names (a list)"),
    ("source_name",           "Order source"),
    ("location_id",           "Sales location ID"),
    ("gateway",               "Payment gateway"),
    ("total_price",           "Total price"),
    ("financial_status",      "Payment status"),
]

CM_SOURCES = {
    "order_field":   ("A field on the order",
                      "Reads one field straight from the incoming order — for example its tags, note or payment gateway. "
                      "This is the most common choice."),
    "attribute":     ("A named entry in the order's additional details",
                      "Some orders carry extra name/value details (Shopify 'note attributes'). Use this to pick one by its name."),
    "item_property": ("A named property on each product line (item level)",
                      "Reads a name/value property attached to each product in the order. "
                      "Use it with the item-level custom field condition in Facility rules."),
    "section_field": ("A field inside a section of the order",
                      "Reads a field from a section of the order, for example a customer field such as accepts_marketing."),
    "custom":        ("Write the expression myself (advanced)",
                      "For anything the options above cannot do. The tool adds the #{ } wrapper and checks the brackets and quotes."),
}

CM_ROOT_VARS = ("saleOrderJson", "saleOrderItem", "receiptJson")
CM_BUILTIN_VARS = ("this", "root")            # SpEL's own variables, valid inside a selection
# Methods used by existing mappings, plus common String / Gson methods. Anything else is probably a typo.
CM_KNOWN_METHODS = frozenset({
    "contains", "defaultIfBlank", "equals", "equalsIgnoreCase", "get", "getAsJsonArray", "getAsJsonObject", "getAsString",
    "getTime", "isEmpty", "isJsonNull", "isNotBlank", "join", "size", "split", "stringToDate", "substring", "toLowerCase",
    "toUpperCase", "valueOf", "trim", "startsWith", "endsWith", "length", "has", "getAsInt", "getAsLong", "getAsDouble",
    "getAsBoolean", "getAsJsonPrimitive", "getAsBigDecimal", "isJsonObject", "isJsonArray", "isJsonPrimitive", "matches",
    "indexOf", "concat", "toString", "replace", "format", "isBlank", "isNotEmpty", "equalsAny", "entrySet", "keySet",
    "dateToString", "addToDate", "add", "subtract", "multiply", "divide", "equalsAnyIgnoreCase",
})




def _cm_entry_filter(name, ignore_case=False):
    """Selection test for a {name, value} list entry: matches by name. Entries whose name or value is missing or null are skipped."""
    method = "equalsIgnoreCase" if ignore_case else "equals"
    return ("get('name') != null and !get('name').isJsonNull() and get('value') != null and !get('value').isJsonNull() "
            "and get('name').getAsString().%s('%s')" % (method, sq(name)))




def cm_expr_item_property(name):
    """Pick one property of each product line by its name (same structure as the Facility item-level custom field)."""
    props = "#saleOrderItem.get('properties')"
    pick = "%s.^[ %s ]" % (props, _cm_entry_filter(name, False))
    return ("#{#saleOrderItem?.get('properties')!=null and !%s.isJsonNull() ? ( %s != null ? %s.get('value').getAsString() : '') : ''}"
            % (props, pick, pick))




def cm_wrap_expression(text):
    """Add the #{ } wrapper to a hand-written expression when it is missing."""
    t = (text or "").strip()
    return t if t.startswith("#{") else "#{" + t + "}"


# ---- a small SpEL syntax checker (reads the expression; nothing is evaluated) ----
_CM_TOKEN = re.compile(r"""\s*(?:
    (?P<str>'(?:[^']|'')*'|"(?:[^"]|"")*")|
    (?P<num>\d+(?:\.\d+)?)|
    (?P<var>\#[A-Za-z_]\w*)|
    (?P<op>\?\.\^\[|\?\.\?\[|\?\.!\[|\.!\[|\?\.|\?:|\.\^\[|\.\?\[|\.\$\[|!=|==|>=|<=|&&|\|\||[().,\[\]?:!<>+\-*/%])|
    (?P<id>[A-Za-z_][A-Za-z0-9_]*)
)""", re.X)
_CM_WORDS = frozenset({"ge", "gt", "le", "lt", "eq", "ne", "div", "mod", "not", "and", "or", "matches", "instanceof", "between"})


def _cm_tokens(src):
    pos, out, src = 0, [], src.rstrip()
    while pos < len(src):
        m = _CM_TOKEN.match(src, pos)
        if not m or m.end() == pos:
            raise ValueError("unexpected text near '%s'" % src[pos:pos + 12])
        pos = m.end()
        out.append((m.lastgroup, m.group(m.lastgroup)))
    return out


class _CmSyntax:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def next(self):
        tok = self.peek()
        self.i += 1
        return tok

    def accept(self, val):
        kind, v = self.peek()
        if v == val and kind in ("op", "id"):
            self.i += 1
            return True
        return False

    def expect(self, val):
        if not self.accept(val):
            raise ValueError("expected '%s' but found '%s'" % (val, self.peek()[1]))

    def parse(self):
        self.expression()
        if self.i != len(self.t):
            raise ValueError("unexpected '%s'" % (self.peek()[1],))

    def expression(self):
        self.logical_or()
        if self.accept("?:"):
            self.logical_or()
        elif self.accept("?"):
            self.expression()
            self.expect(":")
            self.expression()

    def logical_or(self):
        self.logical_and()
        while self.peek()[1] in ("or", "||"):
            self.next()
            self.logical_and()

    def logical_and(self):
        self.relational()
        while self.peek()[1] in ("and", "&&"):
            self.next()
            self.relational()

    def relational(self):
        self.arith(("+", "-"), self.term)
        if self.peek()[0] == "op" and self.peek()[1] in ("==", "!=", "<", ">", "<=", ">="):
            self.next()
            self.arith(("+", "-"), self.term)

    def term(self):
        self.arith(("*", "/", "%"), self.unary)

    def arith(self, ops, operand):
        operand()
        while self.peek()[0] == "op" and self.peek()[1] in ops:
            self.next()
            operand()

    def unary(self):
        kind, val = self.peek()
        if kind == "op" and val in ("!", "-", "+"):
            self.next()
            return self.unary()
        if (kind, val) == ("id", "not"):
            self.next()
            return self.unary()
        self.chain()

    def args(self):
        """Argument list. Like Spring, a trailing comma before ')' is tolerated."""
        self.expect("(")
        while True:
            if self.accept(")"):
                return
            self.expression()
            if self.accept(","):
                continue
            self.expect(")")
            return

    def chain(self):
        self.start()
        while True:
            kind, val = self.peek()
            if kind == "op" and val in (".^[", "?.^[", ".?[", "?.?[", ".![", "?.!["):
                self.next()
                self.expression()
                self.expect("]")
            elif kind == "op" and val == ".$[":
                raise ValueError("'.$[' is not supported here")
            elif kind == "op" and val in (".", "?."):
                self.next()
                nk, name = self.next()
                if nk != "id" or name.lower() in _CM_WORDS:
                    raise ValueError("expected a name after '%s' but found '%s'" % (val, name))
                if self.peek()[1] == "(":
                    self.args()
            elif kind == "op" and val == "[":
                self.next()
                self.expression()
                self.expect("]")
            else:
                return

    def start(self):
        kind, val = self.next()
        if kind in ("str", "num"):
            return
        if kind == "var":
            if self.peek()[1] == "(":
                self.args()
            return
        if kind == "op" and val == "(":
            self.expression()
            self.expect(")")
            return
        if kind == "id":
            if val in ("null", "true", "false"):
                return
            if val == "new":
                self.next()
                while self.accept("."):
                    self.next()
                self.args()
                return
            if val == "T" and self.peek()[1] == "(":
                self.next()
                self.next()
                while self.accept("."):
                    self.next()
                self.expect(")")
                return
            if val.lower() in _CM_WORDS:
                raise ValueError("'%s' is a reserved word" % val)
            if self.peek()[1] == "(":
                self.args()
            return
        raise ValueError("unexpected '%s'" % (val,))


def cm_syntax_problem(inner):
    """Return a short description of a syntax problem in the expression body, or None when it reads as valid SpEL."""
    try:
        _CmSyntax(_cm_tokens(inner)).parse()
        return None
    except ValueError as exc:
        return str(exc)


def _cm_scan(expr):
    """Scan an expression. Returns (quote_left_open, bracket_problem_or_None, text_outside_quotes)."""
    stack, outside, quote, problem = [], [], None, None
    closers = {")": "(", "]": "[", "}": "{"}
    for ch in expr:
        if quote is None and ch in ("'", '"'):
            quote = ch                               # a string starts (single or double quotes)
            outside.append(" ")
            continue
        if quote is not None:
            if ch == quote:
                quote = None                         # the same quote character ends it
            outside.append(" ")
            continue
        outside.append(ch)
        if ch in "([{":
            stack.append(ch)
        elif ch in closers:
            if not stack or stack[-1] != closers[ch]:
                problem = problem or "a '%s' has no matching opening bracket" % ch
            else:
                stack.pop()
    if stack and not problem:
        problem = "a '%s' is never closed" % stack[-1]
    return quote is not None, problem, "".join(outside)








def cm_describe_source(r):
    """One plain-language phrase saying where a field's value comes from."""
    src = r.get("source")
    if src == "order_field":
        key = (r.get("field_other") or "").strip() if r.get("field") == CM_OTHER else (r.get("field") or "")
        return "the order's '%s' field" % key
    if src == "attribute":
        return "the order detail named '%s'" % (r.get("attr") or "").strip()
    if src == "item_property":
        return "the product-line property '%s'" % (r.get("prop") or "").strip()
    if src == "section_field":
        sect = (r.get("sect_other") or "").strip() if r.get("sect") == CM_OTHER else (r.get("sect") or "")
        return "'%s' inside the order's '%s' section" % ((r.get("sfield") or "").strip(), sect)
    return "your own expression"




# Shopify order fields that hold LISTS (so .getAsJsonObject() on them fails) and names that are NOT Shopify order fields (Shopify customisation guide)
CM_ARRAY_FIELDS = ("shipping_lines", "line_items", "discount_codes", "note_attributes", "tax_lines", "fulfillments", "refunds", "payment_gateway_names", "properties")
CM_NOT_ORDER_FIELDS = ("ShopifyTags", "paymentMode", "orderType")
CM_CREATE_VARS = ("saleOrderJson", "saleOrderItemJson", "prepaid", "discount", "sellingPrice")
CM_WRONG_VARS = ("OrderJson", "orderJson", "itemJson", "orderDetail", "saleorderjson")


def cm_expr_order_field(field, fallback=None):
    """Read one field of the order JSON. JsonUtils returns an empty text when the field is missing, so with a fallback
    the fallback is used when the field is missing, null or blank."""
    read = "T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, '%s')" % sq(field)
    if fallback is None:
        return "#{%s}" % read
    return "#{T(com.orderhub.core.utils.StringUtils).isNotBlank(%s) ? %s : '%s'}" % (read, read, sq(fallback))


def cm_expr_attribute(name, ignore_case=True, fallback=None):
    """Pick one entry of the order's additional details (note_attributes) by its name. Missing list, null list or no entry
    with that name all give the fallback (default: empty text, as the guide recommends)."""
    lst = "#saleOrderJson.get('note_attributes')"
    pick = "%s.^[%s]" % (lst, _cm_entry_filter(name, ignore_case))
    miss = "''" if fallback is None else "'%s'" % sq(fallback)
    return "#{%s != null and !%s.isJsonNull() and %s != null ? %s.get('value').getAsString() : %s}" % (lst, lst, pick, pick, miss)


def cm_expr_section_field(section, field):
    """Read one field from a section (object) of the order, e.g. customer. A missing or null section gives empty text."""
    sect = "#saleOrderJson.get('%s')" % sq(section)
    return ("#{%s != null and !%s.isJsonNull() ? T(com.orderhub.core.utils.JsonUtils).getAsString(%s, '%s') : ''}"
            % (sect, sect, sect, sq(field)))


def _cm_check_field_name(key, out, via_jsonutils=False):
    if via_jsonutils and re.search(r"[\[\].]", key):
        out.append(("error", "'%s' is a path, but JsonUtils reads one field name only — a path is always empty. Use .get('list').get(0) instead" % key))
    if key in CM_NOT_ORDER_FIELDS:
        out.append(("error", "'%s' is not a field of the Shopify order, so it is always empty" % key))
    elif key != key.lower():
        out.append(("warning", "Shopify order fields are lowercase (for example 'tags', not 'Tags'), so '%s' is probably always empty" % key))


def cm_check_expression(expr, kind="field"):
    """Check one expression. kind: 'field' (custom field mapping) or 'create' (order-create customisation).
    Returns a list of (level, message); level is 'error' or 'warning'."""
    out = []
    if not isinstance(expr, str):
        return [("error", "the value must be text starting with #{ and ending with }")]
    e = expr.strip()
    if not e:
        return [("error", "the expression is empty")]
    allowed = CM_ROOT_VARS if kind == "field" else CM_CREATE_VARS
    starts, ends = e.startswith("#{"), e.endswith("}")
    if not starts and not ends and not re.search(r"#|\.get\(|T\(", e):
        if kind == "field":
            return [("error", "this is plain text, so it is skipped and never saved — a custom field needs an expression (#{...}) that reads "
                              "#saleOrderJson, #receiptJson or #saleOrderItem")]
        return []                                   # constants are allowed in an order-create customisation
    if not starts:
        out.append(("error", "the expression must start with #{"))
    if not ends:
        out.append(("error", "the expression must end with }"))
    quote_open, bracket_problem, outside = _cm_scan(e)
    if quote_open:
        out.append(("error", "a quote (') is opened but never closed"))
    if bracket_problem:
        out.append(("error", "brackets do not match: " + bracket_problem))
    lowered = {v.lower(): v for v in allowed}
    used = list(dict.fromkeys(re.findall(r"#([A-Za-z_]\w*)", outside)))
    for var in used:
        if var in allowed or var in CM_BUILTIN_VARS:
            continue
        if var.lower() in lowered:
            out.append(("error", "'#%s' has the wrong capital letters — use '#%s'" % (var, lowered[var.lower()])))
        elif var in CM_WRONG_VARS:
            out.append(("error", "'#%s' is not a variable that exists here, so the expression fails — use '#%s'" % (var, allowed[0])))
        elif any(var.lower().startswith(v.lower()) for v in allowed):
            out.append(("warning", "'#%s' is not a known variable — a '.' may be missing after the variable name" % var))
        else:
            out.append(("warning", "'#%s' is not a variable used in other customisations" % var))
    if kind == "field" and starts and ends and not any(v in used for v in allowed):
        out.append(("error", "the expression does not read #saleOrderJson, #receiptJson or #saleOrderItem, so it is skipped and never saved"))
    if kind == "field" and "saleOrderItem" in used and "saleOrderJson" in used:
        out.append(("warning", "#saleOrderJson is not available in an item-level field, so a field that uses #saleOrderItem must not use it"))
    for m in re.finditer(r"JsonUtils\)\.getAsString\(\s*#saleOrderJson\s*,\s*'([^']*)'", e):
        _cm_check_field_name(m.group(1), out, via_jsonutils=True)
    for m in re.finditer(r"#saleOrderJson\??\.get\('([^']*)'\)", e):
        _cm_check_field_name(m.group(1), out)
    for m in dict.fromkeys(re.findall(r"get\('(%s)'\)\s*\??\.getAsJsonObject\(" % "|".join(CM_ARRAY_FIELDS), e)):
        out.append(("error", "'%s' is a list, not an object, so .getAsJsonObject() fails — use .get('%s').get(0)" % (m, m)))
    if re.search(r"get\(\s*\)\s*\??\.(equals|equalsIgnoreCase)\(", outside):
        out.append(("error", "a JSON element is compared to text without .getAsString(), so it never matches — use get('name').getAsString().equals(...)"))
    for meth in dict.fromkeys(re.findall(r"\.\??\s*([A-Za-z_]\w*)\s*\(", re.sub(r"\bnew\s+[\w.]+", "new", outside))):
        if meth not in CM_KNOWN_METHODS:
            out.append(("warning", "'%s' is not a method used in other customisations — is it a typo?" % meth))
    if "'namae'" in e:
        out.append(("warning", "'namae' looks like a typo of 'name'"))
    if starts and ends and not quote_open and not bracket_problem:
        problem = cm_syntax_problem(e[2:-1])
        if problem:
            out.append(("warning", "this does not read as valid SpEL (%s)" % problem))
    trap = re.search(r"\]\s*\??\.get\('[^']*'\)\s*\??\.getAsString\(\)\s*:\s*'([^']+)'\s*\}\s*$", e)
    if trap and "^[" not in e[2:].partition(" ? ")[0]:
        out.append(("warning", "the fallback '%s' is used only when the order has no additional details at all; "
                               "if it has other details but not this one, the field stays empty" % trap.group(1)))
    return out


def cm_check_mapping(text):
    """Check a pasted customFieldsCustomization. Returns a list of (level, message)."""
    out = []
    t = (text or "").strip()
    if not t:
        return [("error", "Nothing to check — paste a mapping first.")]
    try:
        data = json.loads(t)
    except json.JSONDecodeError as exc:
        out.append(("error", "This is not valid JSON (%s, line %d, column %d), so nothing is saved. It should look like "
                             "[{\"FieldName\": \"#{...}\"}]." % (exc.msg, exc.lineno, exc.colno)))
        if re.search("[\u201c\u201d\u2018\u2019]", t):
            out.append(("error", "It contains curly quotes (\u201c \u201d \u2018 \u2019), usually from copying out of a document or chat. Replace them with straight quotes."))
        if not t.startswith(("[", "{")):
            out.append(("error", "It does not look like a mapping at all — it is plain text."))
        elif re.match(r'^\[\s*\{?\s*[A-Za-z_]\w*\s*:', t):
            out.append(("error", "A field name is not in double quotes. Write \"FieldName\": \"#{...}\"."))
        elif re.match(r'^\[\s*"[^"]*"\s*:', t):
            out.append(("error", "The list holds name/value pairs directly. Wrap each pair in braces: [ {\"Name\": \"#{...}\"} ]."))
        elif re.match(r'^\[\s*\{\s*"[^"]*"\s*,', t):
            out.append(("error", "A field name is followed by a comma instead of a colon."))
        return out
    if isinstance(data, dict):
        out.append(("error", "The customisation must be a JSON array, [ {...} ]. A single object is not saved."))
        data = [data]
    elif not isinstance(data, list):
        return out + [("error", "The customisation must be a JSON array of objects, [ {\"FieldName\": \"#{...}\"} ].")]
    if not data:
        return out + [("error", "The list is empty — nothing is mapped.")]
    seen = set()
    for i, item in enumerate(data, 1):
        if not isinstance(item, dict) or not item:
            out.append(("error", "Entry %d must be an object like {\"FieldName\": \"#{...}\"}." % i))
            continue
        for name, expr in item.items():
            label = "'%s'" % name.strip() if name.strip() else "Entry %d" % i
            if not name.strip():
                out.append(("error", "Entry %d has an empty field name." % i))
            elif name != name.strip():
                out.append(("error", "Field name '%s' has a space at the start or end, so it does not match the OrderHub custom field name." % name))
            if name.strip() == "ShopifyTags":
                if isinstance(expr, str) and re.search(r"'tags'", expr):
                    out.append(("warning", "ShopifyTags is saved automatically with the order tags, so this entry is not needed."))
                else:
                    out.append(("error", "ShopifyTags is saved automatically with the order tags — do not map another value to it."))
            odd = sorted(set(re.findall(r"[^\w .]", name)))
            if odd:
                out.append(("warning", "Field name '%s' contains characters not used in existing customisations (%s)." % (name, " ".join(odd))))
            if name in seen:
                out.append(("warning", "Field name '%s' appears more than once." % name))
            seen.add(name)
            for level, msg in cm_check_expression(expr):
                out.append((level, "%s: %s." % (label, msg)))
    return out


def cm_row_expression(r):
    """Build the expression for one field row. Returns (expression_or_None, [(level, message)])."""
    src, probs = r.get("source"), []
    if src == "order_field":
        field = (r.get("field_other") or "").strip() if r.get("field") == CM_OTHER else (r.get("field") or "")
        if not field:
            return None, [("error", "choose or type the order field")]
        _cm_check_field_name(field, probs, via_jsonutils=True)
        fallback = (r.get("fallback") or "") if r.get("fb_on") else None
        return cm_expr_order_field(field, fallback), probs
    if src == "attribute":
        name = r.get("attr") or ""
        if not name.strip():
            return None, [("error", "type the name of the order detail")]
        if name != name.strip():
            probs.append(("warning", "the detail name has a space at the start or end — correct only if the name in Shopify has it too"))
        fallback = (r.get("fallback") or "") if r.get("fb_on") else None
        return cm_expr_attribute(name, r.get("match", "ignore") == "ignore", fallback), probs
    if src == "item_property":
        name = r.get("prop") or ""
        if not name.strip():
            return None, [("error", "type the property name")]
        if name != name.strip():
            probs.append(("warning", "the property name has a space at the start or end — correct only if the name in Shopify has it too"))
        return cm_expr_item_property(name), probs
    if src == "section_field":
        section = (r.get("sect_other") or "").strip() if r.get("sect") == CM_OTHER else (r.get("sect") or "")
        field = (r.get("sfield") or "").strip()
        if not section or not field:
            return None, [("error", "choose the section and type the field inside it")]
        return cm_expr_section_field(section, field), probs
    if src == "custom":
        text = (r.get("expr") or "").strip()
        if not text:
            return None, [("error", "write the expression")]
        expr = cm_wrap_expression(text)
        for level, msg in cm_check_expression(expr):
            probs.append((level, msg))
        return expr, probs
    return None, [("error", "choose where the value comes from")]


def cm_generate(rows, existing="", replace=False):
    """Turn the field rows into the mapping JSON. With `existing`, the new entries are ADDED to it and nothing is removed.
    Returns {'json', 'problems', 'explain'}."""
    pairs, problems, explain, seen, seen_lower = [], [], [], {}, {}
    for idx, r in enumerate(rows, 1):
        label = "Field %d" % idx
        raw = r.get("name") or ""
        name = raw.strip()
        if not name:
            problems.append(("error", "%s: give the custom field a name." % label))
            continue
        if name != raw:
            problems.append(("warning", "%s: spaces at the start or end of the name were removed. Rules must use exactly '%s'." % (label, name)))
        if name == "ShopifyTags":
            problems.append(("error", "%s: ShopifyTags is saved automatically with the order tags — do not map another value to it." % label))
        if " " in name:
            problems.append(("warning", "%s: the name contains a space. Rules must use exactly '%s'." % (label, name)))
        odd = sorted(set(re.findall(r"[^\w .]", name)))
        if odd:
            problems.append(("warning", "%s: the name contains characters not used in existing customisations (%s). Rules must use exactly '%s'."
                             % (label, " ".join(odd), name)))
        expr, probs = cm_row_expression(r)
        for level, msg in probs:
            problems.append((level, "%s: %s." % (label, msg)))
        if name in seen:
            problems.append(("error", "%s uses the same name as Field %d. Each custom field needs its own name." % (label, seen[name])))
        elif name.lower() in seen_lower:
            problems.append(("warning", "%s: the name differs from Field %d only by capital letters. Use one spelling." % (label, seen_lower[name.lower()])))
        seen.setdefault(name, idx)
        seen_lower.setdefault(name.lower(), idx)
        if expr is not None:
            pairs.append((name, expr))
            explain.append("**%s** ← %s" % (name, cm_describe_source(r)))
    merged, new_entries, kept, replaced = [], list(pairs), 0, []
    if existing and existing.strip():
        try:
            data = json.loads(existing)
        except json.JSONDecodeError:
            problems.append(("error", "The existing customisation is not valid JSON, so nothing was merged. Fix it first with the checker below."))
        else:
            if isinstance(data, dict):
                data = [{k: v} for k, v in data.items()]
                problems.append(("warning", "The existing customisation was a single object, which OrderHub does not save. It has been converted to the proper list format."))
            if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
                problems.append(("error", "The existing customisation must be a JSON array of objects, [ {...} ]."))
            else:
                merged = [dict(d) for d in data]
                kept = sum(len(d) for d in merged)
                for _level, msg in cm_check_mapping(json.dumps(merged)):
                    problems.append(("warning", "Existing customisation — " + msg))
                old_names = {k for d in merged for k in d}
                new_entries = []
                for n, e in pairs:
                    if n not in old_names:
                        new_entries.append((n, e))
                    elif replace:
                        for d in merged:
                            if n in d:
                                d[n] = e
                        replaced.append(n)
                        problems.append(("warning", "'%s' already existed and was replaced with the new definition." % n))
                    else:
                        problems.append(("error", "'%s' already exists in the existing customisation. Tick 'Replace an existing entry that has the same name' to update it, or use another name." % n))
    has_error = any(level == "error" for level, _ in problems)
    text = "" if has_error or not (pairs or merged) else json.dumps(merged + [{n: e} for n, e in new_entries], indent=2, ensure_ascii=False)
    return {"json": text, "problems": problems, "explain": explain, "kept": kept - len(replaced), "added": len(new_entries), "replaced": replaced}


# ============== Order Customization: orderCreateCustomization (overrides standard order fields at order creation) ==============
_ADDR = ("NAME", "ADDRESSLINE1", "ADDRESSLINE2", "CITY", "DISTRICT", "STATE", "COUNTRY", "PINCODE", "PHONE", "EMAIL", "LATITUDE", "LONGITUDE")
OC_KEYS = {}
for _k in ("CODE", "DISPLAYORDERCODE", "DISPLAYORDERDATETIME", "NOTIFICATIONEMAIL", "NOTIFICATIONMOBILE", "ADDITIONALINFO", "CURRENCYCODE", "FULFILLMENTTAT",
           "CUSTOMERGSTIN", "TRANSACTIONID", "TRANSACTIONDATE", "PAYMENTMODE", "TRANSACTIONNOTE", "CHANNELPROCESSINGTIME"):
    OC_KEYS["SALEORDER." + _k] = ("text", "order")
for _k in ("CASHONDELIVERY", "VERIFICATIONREQUIRED"):
    OC_KEYS["SALEORDER." + _k] = ("boolean", "order")
OC_KEYS["SALEORDER.PRIORITY"] = ("integer", "order")
for _k in ("TOTALDISCOUNT", "TOTALSHIPPINGCHARGES", "TOTALCASHONDELIVERYCHARGES", "TOTALSTORECREDIT", "TOTALPREPAIDAMOUNT", "TOTALGIFTWRAPCHARGES"):
    OC_KEYS["SALEORDER." + _k] = ("number", "order")
for _side in ("SHIPPINGADDRESS", "BILLINGADDRESS"):
    for _k in _ADDR:
        OC_KEYS["SALEORDER.%s.%s" % (_side, _k)] = ("text", "order")
for _k in ("ITEMNAME", "CHANNELSALEORDERITEMCODE", "GIFTMESSAGE", "VOUCHERCODE", "TYPE", "CHANNELVENDORBATCHNUMBER", "COUNTRYOFORIGIN", "FACILITYCODE", "ITEMTAG", "ITEMDETAILFIELDS"):
    OC_KEYS["SALEORDER.SALEORDERITEM." + _k] = ("text", "item")
for _k in ("GIFTWRAP", "REQUIRESCUSTOMIZATION", "ONHOLD"):
    OC_KEYS["SALEORDER.SALEORDERITEM." + _k] = ("boolean", "item")
for _k in ("TOTALPRICE", "SELLINGPRICE", "PREPAIDAMOUNT", "DISCOUNT", "SHIPPINGCHARGES", "SHIPPINGMETHODCHARGES", "CASHONDELIVERYCHARGES", "GIFTWRAPCHARGES",
           "VOUCHERVALUE", "STORECREDIT", "CHANNELTRANSFERPRICE", "TRANSFERPRICE", "CHANNELMRP"):
    OC_KEYS["SALEORDER.SALEORDERITEM." + _k] = ("number", "item")
OC_KEYS["SALEORDER.SALEORDERITEM.PACKETNUMBER"] = ("integer", "item")
for _k in ("CHANNELEXPIRYDATE", "CHANNELMFD", "EXPECTEDDELIVERYDATE"):
    OC_KEYS["SALEORDER.SALEORDERITEM." + _k] = ("date", "item")
OC_NO_ORDER_JSON = ("SALEORDER.SALEORDERITEM.DISCOUNT", "SALEORDER.SALEORDERITEM.SELLINGPRICE")   # these two get only #saleOrderItemJson, #discount, #sellingPrice
OC_TYPE_WORDS = {"text": "text", "number": "number", "integer": "whole number", "boolean": "true / false", "date": "date-time"}
OC_SOURCES = {
    "fixed":       ("A fixed value", "The same value for every order. Constants are allowed here."),
    "order_field": ("A field on the Shopify order", "Reads one field of the Shopify order, for example its note or order name."),
    "attribute":   ("A named entry in the order's additional details", "Picks one entry from the Shopify order's name/value additional details."),
    "item_property": ("A named property on the line item", "Picks one name/value property attached to each product line. Item-level fields only."),
    "tag_flag":    ("A true / false flag from the order tags", "Becomes true when the order tags contain any of the words you give."),
    "status_flag": ("A true / false flag from the payment status", "Becomes true when the payment status (paid, pending ...) is one of the values you give."),
    "custom":      ("Write the expression myself (advanced)", "For anything the options above cannot do. Must return text."),
}


def oc_sources_for(key):
    typ, level = OC_KEYS[key]
    out = ["fixed"]
    if key not in OC_NO_ORDER_JSON:
        out += ["order_field", "attribute"]
    if level == "item":
        out.append("item_property")
    if typ == "boolean" and key not in OC_NO_ORDER_JSON:
        out += ["tag_flag", "status_flag"]
    return out + ["custom"]


def oc_default_for(typ, key=""):
    """The value used when the source has nothing: None means null (OrderHub then uses its own default)."""
    if typ == "number" or key == "SALEORDER.SALEORDERITEM.PACKETNUMBER":
        return "0"
    if typ == "boolean":
        return "false"
    return None


def oc_validate_value(typ, value):
    """Return a problem description when `value` does not fit the key's type, else None."""
    if typ == "number" and not re.fullmatch(r"-?\d+(\.\d+)?", value):
        return "must be a number such as 0 or 12.5 (text or blank fails order creation)"
    if typ == "integer" and not re.fullmatch(r"-?\d+", value):
        return "must be a whole number such as 1 (text or blank fails order creation)"
    if typ == "boolean" and value not in ("true", "false"):
        return "must be the text true or false"
    if typ == "date" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", value):
        return "must look like 2026-12-31T10:30:00 (yyyy-MM-dd'T'HH:mm:ss)"
    return None


def _oc_lit(value):
    return "null" if value is None else "'%s'" % sq(value)


def _oc_list_pick(lst_expr, name, ignore_case, default):
    """Value of the entry called `name` in a {name, value} list, or the default. Blank values count as missing."""
    val = "%s.^[%s]?.get('value')?.getAsString()" % (lst_expr, _cm_entry_filter(name, ignore_case))
    d = _oc_lit(default)
    return ("#{%s != null and !%s.isJsonNull() ? (T(com.orderhub.core.utils.StringUtils).isNotBlank(%s) ? %s : %s) : %s}"
            % (lst_expr, lst_expr, val, val, d, d))


def oc_expr_order_field(field, default):
    read = "T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, '%s')" % sq(field)
    return "#{T(com.orderhub.core.utils.StringUtils).isNotBlank(%s) ? %s : %s}" % (read, read, _oc_lit(default))


def oc_expr_attribute(name, ignore_case, default):
    return _oc_list_pick("#saleOrderJson.get('note_attributes')", name, ignore_case, default)


def oc_expr_item_property(name, ignore_case, default):
    return _oc_list_pick("#saleOrderItemJson.get('properties')", name, ignore_case, default)


def oc_expr_tag_flag(tags, negate=False, default="false"):
    tests = " or ".join("#saleOrderJson.get('tags').getAsString().contains('%s')" % t for t in tags)
    yes, no = ("'false'", "'true'") if negate else ("'true'", "'false'")
    return ("#{#saleOrderJson?.get('tags') != null and !#saleOrderJson.get('tags').isJsonNull() ? ((%s) ? %s : %s) : '%s'}" % (tests, yes, no, default))


def oc_expr_status_flag(statuses, negate=False, default="false"):
    cur = "#saleOrderJson.get('financial_status').getAsString()"
    test = ("%s.equalsIgnoreCase('%s')" % (cur, statuses[0])) if len(statuses) == 1 else \
           "T(com.orderhub.core.utils.StringUtils).equalsAnyIgnoreCase(%s, %s)" % (cur, ", ".join("'%s'" % s for s in statuses))
    yes, no = ("'false'", "'true'") if negate else ("'true'", "'false'")
    return ("#{#saleOrderJson?.get('financial_status') != null and !#saleOrderJson.get('financial_status').isJsonNull() ? (%s ? %s : %s) : '%s'}"
            % (test, yes, no, default))


def oc_row_expression(r):
    """Build the value for one entry. Returns (value_or_None, [(level, message)])."""
    key, src, probs = r.get("key"), r.get("source"), []
    if key not in OC_KEYS:
        return None, [("error", "choose a field to override")]
    typ, level = OC_KEYS[key]
    if src not in oc_sources_for(key):
        return None, [("error", "this source cannot be used for %s" % key.replace("SALEORDER.", ""))]
    dflt = (r.get("default") or "").strip()
    if dflt == "":
        dflt = oc_default_for(typ, key)
    if src in ("order_field", "attribute", "item_property") and dflt is not None:
        bad = oc_validate_value(typ, dflt)
        if bad:
            return None, [("error", "the 'if missing' value %s" % bad)]
    if src == "fixed":
        value = (r.get("value") or "").strip()
        if value == "":
            return None, [("error", "type the fixed value")]
        bad = oc_validate_value(typ, value)
        return (None, [("error", "the fixed value %s" % bad)]) if bad else (value, probs)
    if src == "order_field":
        field = (r.get("field") or "").strip()
        if not field:
            return None, [("error", "type the Shopify order field")]
        _cm_check_field_name(field, probs, via_jsonutils=True)
        return oc_expr_order_field(field, dflt), probs
    if src == "attribute":
        name = r.get("attr") or ""
        if not name.strip():
            return None, [("error", "type the name of the order detail")]
        return oc_expr_attribute(name, r.get("match", "ignore") == "ignore", dflt), probs
    if src == "item_property":
        name = r.get("prop") or ""
        if not name.strip():
            return None, [("error", "type the property name")]
        return oc_expr_item_property(name, r.get("match", "ignore") == "ignore", dflt), probs
    if src in ("tag_flag", "status_flag"):
        words = [sq(w.strip()) for w in (r.get("words") or "").split(",") if w.strip()]
        if not words:
            return None, [("error", "type at least one %s" % ("tag" if src == "tag_flag" else "payment status"))]
        flag_default = r.get("flag_default") or "false"
        build = oc_expr_tag_flag if src == "tag_flag" else oc_expr_status_flag
        return build(words, bool(r.get("negate")), flag_default), probs
    if src == "custom":
        text = (r.get("expr") or "").strip()
        if not text:
            return None, [("error", "write the expression")]
        expr = text if text.startswith("#{") else "#{" + text + "}"
        for lvl, msg in cm_check_expression(expr, kind="create"):
            probs.append((lvl, msg))
        return expr, probs
    return None, [("error", "choose where the value comes from")]


def oc_describe_source(r):
    src = r.get("source")
    if src == "fixed":
        return "always '%s'" % (r.get("value") or "").strip()
    if src == "order_field":
        return "the order's '%s' field" % (r.get("field") or "").strip()
    if src == "attribute":
        return "the order detail named '%s'" % (r.get("attr") or "").strip()
    if src == "item_property":
        return "the line-item property '%s'" % (r.get("prop") or "").strip()
    if src == "tag_flag":
        return "%s when the order tags contain %s" % ("false" if r.get("negate") else "true", (r.get("words") or "").strip())
    if src == "status_flag":
        return "%s when the payment status is %s" % ("false" if r.get("negate") else "true", (r.get("words") or "").strip())
    return "your own expression"


def oc_generate(rows, existing="", replace=False):
    """Turn the rows into the orderCreateCustomization JSON object. With `existing`, new keys are ADDED and nothing is removed."""
    pairs, problems, explain, seen = [], [], [], {}
    for idx, r in enumerate(rows, 1):
        label = "Entry %d" % idx
        key = r.get("key")
        value, probs = oc_row_expression(r)
        for level, msg in probs:
            problems.append((level, "%s: %s." % (label, msg)))
        if key in seen:
            problems.append(("error", "%s overrides %s again — each field can be overridden once (see Entry %d)." % (label, key, seen[key])))
        seen.setdefault(key, idx)
        if value is not None:
            pairs.append((key, value))
            explain.append("**%s** ← %s" % (key.replace("SALEORDER.", ""), oc_describe_source(r)))
    merged, replaced, added = {}, [], len(pairs)
    if existing and existing.strip():
        try:
            data = json.loads(existing)
        except json.JSONDecodeError:
            problems.append(("error", "The existing customisation is not valid JSON, so nothing was merged. Fix it first with the checker below."))
        else:
            if not isinstance(data, dict):
                problems.append(("error", "The existing orderCreateCustomization must be a JSON object { \"SALEORDER...\": ... }, not a list."))
            else:
                merged = dict(data)
                for _level, msg in oc_check_mapping(json.dumps(merged)):
                    problems.append(("warning", "Existing customisation — " + msg))
                added = 0
                for k, _v in pairs:
                    if k not in merged:
                        added += 1
                    elif replace:
                        replaced.append(k)
                        problems.append(("warning", "%s already existed and was replaced with the new definition." % k))
                    else:
                        problems.append(("error", "%s already exists in the existing customisation. Tick 'Replace an existing entry that has the same name' to update it." % k))
    has_error = any(level == "error" for level, _ in problems)
    out = dict(merged)
    out.update(dict(pairs))
    text = "" if has_error or not (pairs or merged) else json.dumps(out, indent=2, ensure_ascii=False)
    return {"json": text, "problems": problems, "explain": explain, "kept": len(merged) - len(replaced), "added": added, "replaced": replaced}


def oc_check_mapping(text):
    """Check a pasted orderCreateCustomization. Returns a list of (level, message)."""
    out = []
    t = (text or "").strip()
    if not t:
        return [("error", "Nothing to check — paste a customisation first.")]
    try:
        data = json.loads(t)
    except json.JSONDecodeError as exc:
        out.append(("error", "This is not valid JSON (%s, line %d, column %d). It should look like {\"SALEORDER.PRIORITY\": \"1\"}." % (exc.msg, exc.lineno, exc.colno)))
        if re.search("[\u201c\u201d\u2018\u2019]", t):
            out.append(("error", "It contains curly quotes (\u201c \u201d \u2018 \u2019). Replace them with straight quotes."))
        return out
    if not isinstance(data, dict):
        return [("error", "An orderCreateCustomization must be a JSON object { \"SALEORDER...\": ... }, not a list.")]
    if not data:
        return [("error", "The object is empty — nothing is overridden.")]
    for key, val in data.items():
        label = "'%s'" % key
        info = OC_KEYS.get(key)
        if info is None:
            out.append(("warning", "%s is not a supported key, so it is ignored." % label))
        if not isinstance(val, str):
            out.append(("error", "%s: the value must be text." % label))
            continue
        v = val.strip()
        for level, msg in cm_check_expression(v, kind="create"):
            out.append((level, "%s: %s." % (label, msg)))
        if info is None:
            continue
        typ, level_ = info
        if not v.startswith("#{"):
            bad = oc_validate_value(typ, v)
            if bad:
                out.append(("error", "%s: the fixed value %s." % (label, bad)))
        if typ in ("number", "integer") and re.search(r":\s*''\s*\)?\s*\}?\s*$", v):
            out.append(("error", "%s: a number key returns blank when the value is missing, and blank fails order creation — return a number such as '0'." % label))
        if typ == "boolean" and re.search(r"\?\s*true\s*:\s*false", v):
            out.append(("error", "%s: a true / false key must return the text 'true' or 'false' (in quotes), not a Boolean." % label))
        if level_ == "order" and "#saleOrderItemJson" in v:
            out.append(("error", "%s: #saleOrderItemJson is an item-level variable and is null in an order-level key." % label))
        if key in OC_NO_ORDER_JSON and re.search(r"#saleOrderJson\b", v):
            out.append(("error", "%s: #saleOrderJson is not available here — only #saleOrderItemJson, #discount and #sellingPrice are." % label))
        if key != "SALEORDER.TOTALPREPAIDAMOUNT" and re.search(r"#prepaid\b", v):
            out.append(("error", "%s: #prepaid exists only for SALEORDER.TOTALPREPAIDAMOUNT." % label))
        if key not in OC_NO_ORDER_JSON and re.search(r"#(discount|sellingPrice)\b", v):
            out.append(("error", "%s: #discount and #sellingPrice exist only for SALEORDER.SALEORDERITEM.DISCOUNT and SELLINGPRICE." % label))
    return out


def _cm_section(title):
    st.markdown('<div class="sec-header"><span class="sec-icon"></span><span class="sec-title">%s</span></div>' % title,
                unsafe_allow_html=True)


def _cm_show_problems(problems):
    for level, msg in problems:
        (st.error if level == "error" else st.warning)(msg)


def render_custom_field_mapping():
    st.caption("Build the “Additional Custom Field Mapping” for a sales channel. It tells OrderHub which piece of each "
               "incoming order to save in a custom field, so you can use that field in allocation rules.")
    st.write("")

    _cm_section("🧩 Custom fields to create")
    st.caption("Each custom field is filled from one piece of the incoming order.")
    count = st.number_input("How many custom fields do you need?", min_value=1, max_value=CM_MAX_FIELDS, value=1, step=1,
                            key="cm_count", help="One mapping can create several custom fields at once. Choose how many.")
    rows = []
    for i in range(1, int(count) + 1):
        st.markdown("**Field %d**" % i)
        col_a, col_b = st.columns(2)
        with col_a:
            name = st.text_input("Custom field name", key="cm_%d_name" % i, placeholder="e.g. Tags  or  Gateway",
                                 help="The name this custom field will have in OrderHub. Rules must use exactly this name, "
                                      "including capital letters and spaces.")
        with col_b:
            src = st.selectbox("Where does the value come from?", list(CM_SOURCES), key="cm_%d_src" % i,
                               format_func=lambda x: CM_SOURCES[x][0],
                               help="\n\n".join("%s — %s" % (v[0], v[1]) for v in CM_SOURCES.values()))
        row = {"name": name, "source": src}

        if src == "order_field":
            col_c, col_d = st.columns(2)
            with col_c:
                labels = dict(CM_ORDER_FIELDS)
                row["field"] = st.selectbox("Order field", [k for k, _ in CM_ORDER_FIELDS] + [CM_OTHER], key="cm_%d_field" % i,
                                            format_func=lambda x: "Other — type the field name" if x == CM_OTHER else "%s  (%s)" % (labels[x], x))
            with col_d:
                if row["field"] == CM_OTHER:
                    row["field_other"] = st.text_input("Field name on the order", key="cm_%d_field_other" % i,
                                                       placeholder="e.g. reference")
            if row["field"] == "payment_gateway_names":
                st.caption("This field is a list. If an order can have more than one payment gateway, check the result with such an order.")
            row["fb_on"] = st.checkbox("Use a fallback value if the field is missing or empty", key="cm_%d_fb_on" % i,
                                       help="Adds a safety check. If the order has no such field, or it is empty or blank, the fallback you type is used.")
            if row["fb_on"]:
                row["fallback"] = st.text_input("Fallback value", key="cm_%d_fb" % i, placeholder="Leave blank for an empty value")
        elif src == "attribute":
            col_c, col_d = st.columns(2)
            with col_c:
                row["attr"] = st.text_input("Name of the detail", key="cm_%d_attr" % i, placeholder="e.g. Estimated Delivery Date",
                                            help="The name exactly as it appears in the order's additional details.")
            with col_d:
                row["match"] = st.selectbox("Match the name", ["ignore", "exact"], key="cm_%d_match" % i,
                                            format_func=lambda x: "Ignore capital letters (recommended)" if x == "ignore" else "Exactly as typed",
                                            help="Ignore capital letters: 'sdd' also finds 'SDD'. Exactly as typed: capital letters must match.")
            row["fb_on"] = st.checkbox("Use a fallback value if the order has no detail with this name", key="cm_%d_fb_on" % i,
                                       help="Without a fallback, the field is left empty when the order has no detail with this name.")
            if row["fb_on"]:
                row["fallback"] = st.text_input("Fallback value", key="cm_%d_fb" % i, placeholder="Leave blank for an empty value")
        elif src == "item_property":
            row["prop"] = st.text_input("Property name", key="cm_%d_prop" % i, placeholder="e.g. custom",
                                        help="The name exactly as it appears on the product line. Capital letters must match.")
            st.caption("Item level: OrderHub reads this from each product line.")
        elif src == "section_field":
            col_c, col_d = st.columns(2)
            with col_c:
                row["sect"] = st.selectbox("Section of the order", ["customer", CM_OTHER], key="cm_%d_sect" % i,
                                           format_func=lambda x: "Other — type the section name" if x == CM_OTHER else x)
                if row["sect"] == CM_OTHER:
                    row["sect_other"] = st.text_input("Section name", key="cm_%d_sect_other" % i, placeholder="e.g. billing_address")
            with col_d:
                row["sfield"] = st.text_input("Field inside the section", key="cm_%d_sfield" % i, placeholder="e.g. accepts_marketing")
        else:
            row["expr"] = st.text_area("Expression", key="cm_%d_expr" % i, height=90,
                                       placeholder="#{#saleOrderJson.get('tags') != null ? #saleOrderJson.get('tags').getAsString() : ''}")
        rows.append(row)
        if i < int(count):
            st.divider()

    st.write("")
    with st.expander("Add to an existing customisation (optional)", expanded=False):
        if st.button("🧪 Load a dummy example", key="cm_existing_demo"):
            st.session_state["cm_existing"] = DUMMY_CF_EXISTING_EXAMPLE
        existing_cf = st.text_area("Existing customFieldsCustomization on the channel", key="cm_existing", height=120,
                                   help="Paste what is already on the channel. The result is the COMPLETE customisation: your existing entries plus the new ones, in one properly formatted JSON.")
        replace_cf = st.checkbox("Replace an existing entry that has the same name", key="cm_replace",
                                 help="Off (default): existing entries are never changed — a clash is reported. On: an existing entry with the same field name is replaced by the new one.")
    if st.button("⚙️ Generate Mapping", type="primary", key="cm_generate"):
        result = cm_generate(rows, existing_cf, replace_cf)
        _cm_show_problems(result["problems"])
        if result["json"]:
            st.success("✅ Mapping generated" + (" — complete customisation: %d existing + %d new" % (result["kept"], result["added"]) if (existing_cf or "").strip() else ""))
            st.code(result["json"], language="json")
            st.caption("📋 **What this mapping does:** it fills these custom fields from the channel's order data — "
                       + "; ".join(result["explain"]) + ". You can then use them in allocation rules.")
            st.caption("Paste this into the channel's **Additional Custom Field Mapping** in the OrderHub channel configuration.")
            st.caption("Before applying it, test it with an order where the value exists and one where it is missing.")

    st.write("")
    _cm_section("✅ Check an existing mapping")
    st.caption("Paste a mapping that is already on a channel to find mistakes before you save it.")
    if st.button("🧪 Load a dummy example", key="cm_check_demo"):
        st.session_state["cm_check_input"] = DUMMY_CF_CHECK_EXAMPLE
    existing = st.text_area("Mapping to check", key="cm_check_input", height=150,
                            placeholder='[{"Tags": "#{T(com.orderhub.core.utils.JsonUtils).getAsString(#saleOrderJson, \'tags\')}"}]')
    if st.button("🔍 Check Mapping", type="primary", key="cm_check"):
        found = cm_check_mapping(existing)
        if not found:
            st.success("✅ No problems found.")
            st.caption("This checks the format, brackets, quotes and common typos. It cannot confirm that a field exists in your order data.")
        else:
            _cm_show_problems(found)




def render_order_customization():
    st.caption("Build the “orderCreateCustomization” for a Shopify channel. It replaces what OrderHub would normally fill in on an order when "
               "the order is created. Every value is text, and a missing value must fall back to a safe default.")
    st.write("")
    _cm_section("🧾 Order fields to override")
    st.caption("Each entry overrides one standard order field.")
    count = st.number_input("How many fields do you want to override?", min_value=1, max_value=CM_MAX_FIELDS, value=1, step=1, key="oc_count")
    rows = []
    for i in range(1, int(count) + 1):
        st.markdown("**Entry %d**" % i)
        key = st.selectbox("Field to override", list(OC_KEYS), key="oc_%d_key" % i,
                           format_func=lambda k: "%s  —  %s" % (k.replace("SALEORDER.", ""), OC_TYPE_WORDS[OC_KEYS[k][0]]),
                           help="The standard order field to override. 'whole number' and 'number' fields must always get a number; "
                                "'true / false' fields must get the text true or false.")
        typ, level = OC_KEYS[key]
        srcs = oc_sources_for(key)
        sig = "%d%s%d" % (typ == "boolean", level[0], key in OC_NO_ORDER_JSON)
        col_a, col_b = st.columns(2)
        with col_a:
            src = st.selectbox("Where does the value come from?", srcs, key="oc_%d_src_%s" % (i, sig),
                               format_func=lambda s: OC_SOURCES[s][0],
                               help="\n\n".join("%s — %s" % (OC_SOURCES[s][0], OC_SOURCES[s][1]) for s in srcs))
        row = {"key": key, "source": src}
        with col_b:
            if src == "fixed":
                if typ == "boolean":
                    row["value"] = st.selectbox("Value", ["true", "false"], key="oc_%d_value" % i)
                else:
                    row["value"] = st.text_input("Value", key="oc_%d_value" % i,
                        placeholder={"number": "e.g. 0", "integer": "e.g. 1", "date": "e.g. 2026-12-31T10:30:00"}.get(typ, "e.g. EXPRESS"))
            elif src == "order_field":
                row["field"] = st.text_input("Shopify order field", key="oc_%d_field" % i, placeholder="e.g. note  or  name",
                                             help="Shopify order field names are lowercase, for example 'note', not 'Note'.")
            elif src == "attribute":
                row["attr"] = st.text_input("Name of the detail", key="oc_%d_attr" % i, placeholder="e.g. Estimated Delivery Date")
            elif src == "item_property":
                row["prop"] = st.text_input("Property name", key="oc_%d_prop" % i, placeholder="e.g. facility")
            elif src in ("tag_flag", "status_flag"):
                row["words"] = st.text_input("Tag(s)" if src == "tag_flag" else "Payment status value(s)", key="oc_%d_words" % i,
                    placeholder="e.g. VERIFY, HOLD" if src == "tag_flag" else "e.g. paid")
        if src in ("order_field", "attribute", "item_property"):
            cm_a, cm_b = st.columns(2)
            with cm_a:
                row["default"] = st.text_input("If the value is missing, use", key="oc_%d_default" % i,
                    placeholder={"number": "Leave blank for 0", "integer": "Leave blank for OrderHub's own value", "boolean": "Leave blank for false"}.get(typ, "Leave blank to keep OrderHub's own value"))
            with cm_b:
                if src in ("attribute", "item_property"):
                    row["match"] = st.selectbox("Match the name", ["ignore", "exact"], key="oc_%d_match" % i,
                        format_func=lambda x: "Ignore capital letters (recommended)" if x == "ignore" else "Exactly as typed")
        elif src in ("tag_flag", "status_flag"):
            cm_a, cm_b = st.columns(2)
            with cm_a:
                row["negate"] = st.checkbox("Flip it (true when none of them match)", key="oc_%d_negate" % i)
            with cm_b:
                row["flag_default"] = st.selectbox("If the order has no %s" % ("tags" if src == "tag_flag" else "payment status"), ["false", "true"], key="oc_%d_flagdef" % i)
        elif src == "custom":
            row["expr"] = st.text_area("Expression", key="oc_%d_expr" % i, height=90,
                                       placeholder="#{#saleOrderJson.get('note') != null ? #saleOrderJson.get('note').getAsString() : null}")
        rows.append(row)
        if i < int(count):
            st.divider()

    st.write("")
    with st.expander("Add to an existing customisation (optional)", expanded=False):
        if st.button("🧪 Load a dummy example", key="oc_existing_demo"):
            st.session_state["oc_existing"] = DUMMY_OC_EXISTING_EXAMPLE
        existing_oc = st.text_area("Existing orderCreateCustomization on the channel", key="oc_existing", height=120,
                                   help="Paste what is already on the channel. The result is the COMPLETE customisation: your existing entries plus the new ones, in one properly formatted JSON.")
        replace_oc = st.checkbox("Replace an existing entry that has the same name", key="oc_replace",
                                 help="Off (default): existing entries are never changed — a clash is reported. On: an existing entry with the same key is replaced by the new one.")
    if st.button("⚙️ Generate Customisation", type="primary", key="oc_generate"):
        result = oc_generate(rows, existing_oc, replace_oc)
        _cm_show_problems(result["problems"])
        if result["json"]:
            st.success("✅ Customisation generated" + (" — complete customisation: %d existing + %d new" % (result["kept"], result["added"]) if (existing_oc or "").strip() else ""))
            st.code(result["json"], language="json")
            st.caption("📋 **What this customisation does:** when the order is created it overrides these fields — " + "; ".join(result["explain"]) + ".")
            st.caption("Paste this into the channel's **orderCreateCustomization** setting in OrderHub.")
            st.caption("Before applying it, test it with an order where the value exists and one where it is missing.")

    st.write("")
    _cm_section("✅ Check an existing customisation")
    st.caption("Paste an orderCreateCustomization that is already on a channel to find mistakes before you save it.")
    if st.button("🧪 Load a dummy example", key="oc_check_demo"):
        st.session_state["oc_check_input"] = DUMMY_OC_CHECK_EXAMPLE
    existing = st.text_area("Customisation to check", key="oc_check_input", height=150, placeholder='{"SALEORDER.PRIORITY": "1"}')
    if st.button("🔍 Check Customisation", type="primary", key="oc_check"):
        found = oc_check_mapping(existing)
        if not found:
            st.success("✅ No problems found.")
            st.caption("This checks the format, keys, variables and value types. It cannot confirm that a field exists in your order data.")
        else:
            _cm_show_problems(found)


def render_customization():
    if "cm_tab" not in st.session_state:
        st.session_state.cm_tab = "mapping"
    col_a, col_b, col_c = st.columns([4, 3, 5])
    with col_a:
        if st.button("🧩  Additional Custom Field Mapping", key="cm_tab_mapping", use_container_width=True,
                     type="primary" if st.session_state.cm_tab == "mapping" else "secondary"):
            st.session_state.cm_tab = "mapping"
            st.rerun()
    with col_b:
        if st.button("🧾  Order Customization", key="cm_tab_order", use_container_width=True,
                     type="primary" if st.session_state.cm_tab == "order" else "secondary"):
            st.session_state.cm_tab = "order"
            st.rerun()
    with col_c:
        st.write("")
    st.write("")
    if st.session_state.cm_tab == "order":
        render_order_customization()
    else:
        render_custom_field_mapping()


# ── Module Tab Switcher ───────────────────────────────────────────────
if "module" not in st.session_state:
    st.session_state.module = "FACILITY"

# Pure Streamlit buttons styled as nav cards — no overlay hack
st.markdown("""
<style>
/* ── Nav card buttons — pure Streamlit ── */
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container > div.stButton > button {
    width: 100% !important;
    height: 110px !important;
    border-radius: 16px !important;
    border: 1.5px solid rgba(80,80,129,0.16) !important;
    background: #ffffff !important;
    color: #272757 !important;
    font-size: 0.78rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.04em !important;
    box-shadow: 0 2px 8px rgba(15,14,71,0.05) !important;
    transition: all 0.22s cubic-bezier(0.22,0.61,0.36,1) !important;
    padding: 0 !important;
    white-space: pre-line !important;
    line-height: 1.5 !important;
    cursor: pointer !important;
    animation: fadeSlideIn 0.4s cubic-bezier(0.22,0.61,0.36,1) both !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container > div.stButton > button:hover {
    border-color: rgba(39,39,87,0.35) !important;
    box-shadow: 0 6px 24px rgba(15,14,71,0.13) !important;
    transform: translateY(-3px) !important;
    background: #f8f8fd !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container > div.stButton > button:active {
    transform: translateY(-1px) !important;
}

/* ── Active nav card — set via st.button kind hack using CSS class on parent ── */
/* Active nav card = primary button type */
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container > div.stButton > button[kind="primary"] {
    background: linear-gradient(145deg, #0F0E47 0%, #272757 100%) !important;
    color: rgba(255,255,255,0.95) !important;
    border-color: #0F0E47 !important;
    box-shadow: 0 8px 32px rgba(15,14,71,0.28) !important;
    transform: translateY(-3px) !important;
    height: 110px !important;
    font-size: 0.78rem !important;
    font-weight: 700 !important;
    white-space: pre-line !important;
    line-height: 1.5 !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div[data-testid="stVerticalBlock"] > div.element-container > div.stButton > button[kind="primary"]:hover {
    background: linear-gradient(145deg, #0F0E47 0%, #272757 100%) !important;
    box-shadow: 0 10px 36px rgba(15,14,71,0.32) !important;
    transform: translateY(-4px) !important;
}


/* ── Forward/Reverse mini tabs ── */
button[data-testid*="sp_tab"] {
    border-radius: 10px !important;
    font-size: 0.82rem !important;
    font-weight: 600 !important;
    height: 44px !important;
    transition: all 0.2s ease !important;
}

/* ── Forward/Reverse mini tabs legacy ── */
.fwd-rev-tabs {
    display: flex;
    gap: 0;
    background: rgba(39,39,87,0.06);
    border-radius: 12px;
    padding: 4px;
    margin-bottom: 1.4rem;
    width: fit-content;
}
</style>
""", unsafe_allow_html=True)

MODULES = {
    "FACILITY":       ("🏭", "Facility",  "Warehouse routing"),
    "SHIPPING_FWD":   ("🚚", "Shipping",  "Courier selection"),
    "CUSTOMIZATION":  ("🧩", "Customization", "Field mapping"),
    "INVENTORY_CALC": ("📦", "Inventory", "Stock sync"),
    "TOOLS":          ("🔧", "Tools",     "Validator · Audit"),
}

cols = st.columns(len(MODULES))
keys = list(MODULES.keys())

for col, key in zip(cols, keys):
    icon, label, sub = MODULES[key]
    is_active = st.session_state.module == key
    with col:
        clicked = st.button(
            f"{icon}\n{label}\n{sub}",
            key=f"nav_{key}",
            use_container_width=True,
            type="primary" if is_active else "secondary"
        )
        if clicked:
            st.session_state.module = key
            st.rerun()

module = st.session_state.module
st.write("")

# ── Compiler modules ──────────────────────────────────────────────
if module == "FACILITY":
    render_facility_compiler()
elif module == "SHIPPING_FWD":
    render_shipping_compiler()
elif module == "CUSTOMIZATION":
    render_customization()
elif module == "INVENTORY_CALC":
    render_inventory_compiler()

# ── Tools ─────────────────────────────────────────────────────────
elif module == "TOOLS":

    tab_validator, tab_reverse, tab_audit, tab_anomaly = st.tabs([
        "🔍  Rule Validator",
        "🔄  Reverse Compiler",
        "📋  Rule Audit",
        "💡  Anomaly Suggester",
    ])

    # ── Tab 1: Validator ──────────────────────────────────────────
    with tab_validator:
        st.write("")
        st.subheader("🔍 Rule Validator")
        st.caption("Paste any existing OrderHub rule and the tool will check it for common mistakes before you use it.")
        st.info(
            "**What it checks:** Missing # on variable names · Spelling mistake in method names · "
            "OR condition not properly wrapped in brackets · "
            "equalsAny used for a single value · Numbers not quoted · Trailing comma · "
            "Custom field check without null safety · Plain text instead of a rule expression"
        )
        if st.button("🧪 Load a dummy example", key="val_demo"):
            st.session_state["val_input"] = DUMMY_VALIDATOR_EXAMPLE
        rule_input = st.text_area("Paste your rule here", height=150, key="val_input",
            placeholder="#{#shippingPackage.saleOrder.channel.code == 'SHOPIFY' and #shippingPackage.totalPrice <= 6000}",
            help="Paste the complete rule including the #{ and } at the start and end.")
        if st.button("🔍 Check Rule", type="primary", key="val_btn"):
            if not rule_input.strip():
                st.error("Please paste a rule to check.")
            else:
                issues = check_rule_for_issues(rule_input.strip())
                if not issues:
                    st.success("✅ No issues found. Rule looks good.")
                    st.caption("This check covers common structural mistakes. It cannot verify whether your business conditions are correct or whether values like channel codes exist in your OrderHub tenant.")
                else:
                    st.error(f"❌ Found {len(issues)} issue(s):")
                    for i, issue in enumerate(issues, 1):
                        with st.expander(f"{issue['severity']} — Issue {i}", expanded=True):
                            st.markdown(f"**What's wrong:** {issue['message']}")
                            st.markdown(f"**How to fix it:** {issue['fix']}")

    # ── Tab 2: Reverse Compiler ───────────────────────────────────
    with tab_reverse:
        st.write("")
        st.subheader("🔄 Reverse Compiler")
        st.caption("Paste any existing OrderHub rule and get a plain-English breakdown of what it does — no technical knowledge needed.")
        if st.button("🧪 Load a dummy example", key="rev_demo"):
            st.session_state["rev_input"] = DUMMY_DECODER_EXAMPLE
        rule_input2 = st.text_area("Paste rule to decode", height=150, key="rev_input",
            placeholder="#{T(com.orderhub.core.utils.StringUtils).equalsAny(#saleOrder.channel.code, 'FLIPKART', 'AMAZON_IN') and #allocationCriteria.hasCompleteShortTermInventory()}",
            help="Paste the complete rule. The tool will break it down condition by condition.")
        if st.button("🔄 Decode Rule", type="primary", key="rev_btn"):
            if not rule_input2.strip():
                st.error("Please paste a rule to decode.")
            else:
                decoded = decode_spel(rule_input2.strip())
                if not decoded:
                    st.warning("Could not decode this rule. Please check it is a valid OrderHub rule expression.")
                else:
                    st.success(f"✅ This rule has {len(decoded)} condition(s):")
                    for label, value in decoded:
                        c1, c2 = st.columns([1, 2])
                        with c1: st.markdown(f"**{label}**")
                        with c2: st.markdown(f"`{value}`")
                    st.caption("Any condition shown as 'Condition: ...' uses a pattern the decoder doesn't recognise — shown as-is.")

    # ── Tab 3: Rule Audit ─────────────────────────────────────────
    with tab_audit:
        st.write("")
        st.subheader("📋 Rule Audit — Bulk Scanner")
        st.caption("Upload a rule dump CSV from OrderHub and scan every rule at once for mistakes — instead of checking them one by one.")

        with st.expander("📄 How to get and prepare the file", expanded=False):
            st.markdown(
                "**Step 1 — Export from OrderHub:**\n"
                "- Go to **Facility Allocation** or **Shipping Provider Allocation** in OrderHub\n"
                "- Click **Export** → download as CSV\n\n"
                "**Step 2 — What the file must contain:**\n"
                "- A column called exactly `condition_expression` — this is where the rules are stored\n"
                "- Other columns like `name`, `preference`, `enabled` are optional but help identify rules in results\n\n"
                "**Alternatively — build your own CSV:**\n"
                "Download the template below, fill in your rules in the `condition_expression` column, and upload it."
            )
            import io
            template_audit = io.StringIO()
            template_audit.write("name,preference,enabled,condition_expression\n")
            template_audit.write("My Rule 1,1,true,\"#{#saleOrder.channel.code == 'SHOPIFY'}\"\n")
            template_audit.write("My Rule 2,2,true,\"#{#shippingPackage.totalPrice <= 6000}\"\n")
            st.download_button(
                label="⬇️ Download Template CSV",
                data=template_audit.getvalue(),
                file_name="rule_audit_template.csv",
                mime="text/csv",
                help="Download this template, fill in your rules in the condition_expression column, then upload it below."
            )

        uploaded = st.file_uploader("Upload rule dump CSV", type=["csv"], key="audit_upload",
            help="Export from OrderHub's Facility or Shipping Provider Allocation screen, or use the template above.")
        if not uploaded and st.checkbox("🧪 Use the built-in dummy rules file (no upload needed)", key="audit_use_dummy"):
            uploaded = DUMMY_FACILITY_RULES
        if uploaded:
            try:
                import pandas as pd
                df = pd.read_csv(uploaded)
                if 'condition_expression' not in df.columns:
                    st.error("❌ This file doesn't have a `condition_expression` column. Please upload a valid OrderHub rule dump.")
                else:
                    st.success(f"✅ Loaded {len(df)} rules. Scanning now...")
                    all_issues = []
                    for idx, row in df.iterrows():
                        expr = str(row.get('condition_expression', ''))
                        if not expr or expr.lower() in ('nan', 'true', ''):
                            continue
                        rule_issues = check_rule_for_issues(expr)
                        if rule_issues:
                            rule_name = str(row.get('name', f'Row {idx+2}'))
                            for issue in rule_issues:
                                all_issues.append({
                                    "Rule": rule_name,
                                    "Severity": issue['severity'],
                                    "Issue": issue['message'][:120],
                                    "Fix": issue['fix'][:100],
                                    "Expression": expr[:100] + "..." if len(expr) > 100 else expr
                                })
                    if not all_issues:
                        st.success("🎉 All rules look clean — no known issues found!")
                    else:
                        critical = sum(1 for i in all_issues if "Critical" in i['Severity'])
                        high     = sum(1 for i in all_issues if "High" in i['Severity'])
                        medium   = sum(1 for i in all_issues if "Medium" in i['Severity'])
                        st.error(f"❌ Found {len(all_issues)} issue(s) across {len(set(i['Rule'] for i in all_issues))} rule(s):")
                        c1, c2, c3 = st.columns(3)
                        c1.metric("🔴 Critical", critical)
                        c2.metric("🟠 High", high)
                        c3.metric("🟡 Medium", medium)
                        st.write("")
                        st.dataframe(pd.DataFrame(all_issues), use_container_width=True)
            except Exception as e:
                st.error(f"Error reading file: {e}")

    # ── Tab 4: Anomaly Suggester ──────────────────────────────────
    with tab_anomaly:
        st.write("")
        st.subheader("💡 Anomaly Suggester")
        st.caption("Upload a rule dump CSV and the tool will flag things that look wrong or incomplete — duplicate rules, missing states, catch-alls in the wrong place, and more.")

        with st.expander("📄 How to get and prepare the file", expanded=False):
            st.markdown(
                "**This tool uses the same file as Rule Audit.**\n\n"
                "**Step 1 — Export from OrderHub:**\n"
                "- Go to **Facility Allocation** or **Shipping Provider Allocation** in OrderHub\n"
                "- Click **Export** → download as CSV\n\n"
                "**Step 2 — What the file must contain:**\n"
                "- `condition_expression` — required (the rule itself)\n"
                "- `name` — optional but recommended (helps identify which rule has the issue)\n"
                "- `preference` — optional (used to detect priority gaps)\n"
                "- `enabled` — optional\n\n"
                "**Or use the template below:**"
            )
            import io
            template_anomaly = io.StringIO()
            template_anomaly.write("name,preference,enabled,condition_expression\n")
            template_anomaly.write("Shopify Rule,1,true,\"#{#saleOrder.channel.code == 'SHOPIFY' and #saleOrderItem.shippingAddress.stateCode == 'MH'}\"\n")
            template_anomaly.write("Catch All,99,true,\"true\"\n")
            st.download_button(
                label="⬇️ Download Template CSV",
                data=template_anomaly.getvalue(),
                file_name="anomaly_suggester_template.csv",
                mime="text/csv",
                help="Download this template, fill in your rules, then upload it below."
            )

        uploaded2 = st.file_uploader("Upload rule dump CSV", type=["csv"], key="anomaly_upload",
            help="Same format as Rule Audit — exported from OrderHub or built using the template above.")
        if not uploaded2 and st.checkbox("🧪 Use the built-in dummy rules file (no upload needed)", key="anomaly_use_dummy"):
            uploaded2 = DUMMY_SHIPPING_RULES
        if uploaded2:
            try:
                import pandas as pd
                df2 = pd.read_csv(uploaded2)
                if 'condition_expression' not in df2.columns:
                    st.error("❌ This file doesn't have a `condition_expression` column.")
                else:
                    st.success(f"✅ Loaded {len(df2)} rules. Analysing...")
                    exprs2 = df2['condition_expression'].dropna().astype(str).tolist()
                    anomalies = []

                    # Duplicates
                    seen_e = {}
                    for idx, row in df2.iterrows():
                        expr = str(row.get('condition_expression', '')).strip()
                        if expr in seen_e:
                            anomalies.append({
                                "Type": "🔁 Duplicate Rule",
                                "Detail": f"Rule '{row.get('name', idx)}' has the exact same condition as '{seen_e[expr]}'. Only the one with higher priority will ever be used — the other is wasted.",
                                "Suggestion": "Delete or merge the duplicate rule."
                            })
                        else:
                            seen_e[expr] = row.get('name', str(idx))

                    # Multiple catch-all true rules
                    true_rules = df2[df2['condition_expression'].astype(str).str.strip().str.lower() == 'true']
                    if len(true_rules) > 1:
                        anomalies.append({
                            "Type": "⚠️ Multiple Always-Match Rules",
                            "Detail": f"{len(true_rules)} rules use `true` as their condition — meaning they match every single order. Only the one with the highest priority will ever be reached.",
                            "Suggestion": "Keep only one catch-all rule and place it last (lowest preference number)."
                        })

                    # Uncovered Indian states
                    all_states = set()
                    for expr in exprs2:
                        found = re.findall(r"'([A-Z]{2})'", expr)
                        india_codes = {code for code, _ in COUNTRY_STATE_DATA['IN']['states']}
                        all_states.update(s for s in found if s in india_codes)
                    india_all = {code for code, _ in COUNTRY_STATE_DATA['IN']['states']}
                    missing = india_all - all_states
                    if missing and len(all_states) > 3:
                        missing_names = [f"{code} ({name})" for code, name in COUNTRY_STATE_DATA['IN']['states'] if code in missing]
                        anomalies.append({
                            "Type": "📍 Indian States Not Covered",
                            "Detail": f"{len(missing)} Indian state(s) are not mentioned in any rule: {', '.join(sorted(missing_names)[:10])}{'...' if len(missing_names) > 10 else ''}.",
                            "Suggestion": "If you use state-based routing, check whether these states need a dedicated rule or a catch-all to handle them."
                        })

                    # Catch-all rules
                    catchall = df2[df2['condition_expression'].astype(str).str.strip().str.lower().isin(['true', '#{true}'])]
                    if not catchall.empty:
                        anomalies.append({
                            "Type": "📋 Catch-All Rule(s) Present",
                            "Detail": f"{len(catchall)} rule(s) match every order that reaches them: {', '.join(catchall['name'].astype(str).tolist()[:5])}.",
                            "Suggestion": "Make sure these are intentional and placed last in the priority order — otherwise they will block more specific rules below them."
                        })

                    # Preference gaps
                    if 'preference' in df2.columns:
                        prefs = sorted(df2['preference'].dropna().astype(int).tolist())
                        gaps = [prefs[i+1]-prefs[i] for i in range(len(prefs)-1) if prefs[i+1]-prefs[i] > 10]
                        if gaps:
                            anomalies.append({
                                "Type": "🔢 Gaps in Priority Order",
                                "Detail": f"Found {len(gaps)} large gap(s) between rule priority numbers — this usually means some rules were deleted but the numbers weren't cleaned up.",
                                "Suggestion": "Review the priority order to make sure rules evaluate in the right sequence."
                            })

                    if not anomalies:
                        st.success("🎉 No anomalies found!")
                    else:
                        st.warning(f"💡 Found {len(anomalies)} thing(s) to review:")
                        for a in anomalies:
                            with st.expander(a['Type'], expanded=True):
                                st.markdown(f"**What we found:** {a['Detail']}")
                                st.markdown(f"**What to do:** {a['Suggestion']}")
            except Exception as e:
                st.error(f"Error reading file: {e}")

# ── Footer ────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-footer">
  <div class="footer-credit">Built by <span>Saqib Khan</span> &nbsp;·&nbsp; demo app, dummy data only</div>
  <div class="footer-version">Demo &nbsp;·&nbsp; dummy data</div>
</div>
""", unsafe_allow_html=True)
