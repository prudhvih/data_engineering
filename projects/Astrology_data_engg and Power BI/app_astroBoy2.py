"""
Planet Position Finder (High Precision) - Swiss Ephemeris
------------------------------------------------------------
Given a date and time, calculates precise positions of the Sun, Moon,
and planets using the Swiss Ephemeris - the same engine used by most
professional astrology / Panchang software (accurate to sub-arcsecond).

Library used:
    pyswisseph  -> Python bindings for the Swiss Ephemeris (C library
                   originally developed by Astrodienst). No large data
                   file download required for the default built-in
                   ephemeris (accurate ~1800-2400 AD). For maximum
                   precision (mas-level, any date range) you can
                   optionally download the official .se1 data files
                   from https://www.astro.com/ftp/swisseph/ephe/
                   and point swe.set_ephe_path() to that folder.

Install:
    pip install pyswisseph pytz

Gives you BOTH:
    - Tropical (Western astrology / standard astronomical) positions
    - Sidereal (Vedic/Lahiri ayanamsa) positions
  since these differ by ~24 degrees and are commonly confused.
"""

import swisseph as swe
from datetime import datetime
from dateutil.relativedelta import relativedelta
import astroLib
import astropack

import pytz


# Planet codes in Swiss Ephemeris
PLANETS = {
    'Sun': swe.SUN,
    'Moon': swe.MOON,
    'Mercury': swe.MERCURY,
    'Venus': swe.VENUS,
    'Mars': swe.MARS,
    'Jupiter': swe.JUPITER,
    'Saturn': swe.SATURN,
    'Uranus': swe.URANUS,
    'Neptune': swe.NEPTUNE,
    'Pluto': swe.PLUTO,
    'Rahu': swe.MEAN_NODE,   # lunar node, used heavily in Vedic astrology
}

# ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
#                 "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]


ZODIAC_SIGNS = ["Mesha", "Vrushabha", "Medhuna", "Kataka", "Simha", "Kanya",
                "Thula", "Vrushchikam", "Dhanassu", "Makara", "Khumba", "Meena"]


def zodiac_sign(longitude_deg):
    index = int(longitude_deg // 30) % 12
    deg_in_sign = longitude_deg % 30
    return ZODIAC_SIGNS[index], deg_in_sign


def get_planet_positions(date_str, time_str, timezone_str="UTC",
                          ayanamsa=swe.SIDM_LAHIRI,
                          ephe_path=None):
    """
    Parameters:
        date_str (str): 'YYYY-MM-DD'
        time_str (str): 'HH:MM:SS'
        timezone_str (str): e.g. 'Asia/Kolkata' or 'UTC'
        ayanamsa: sidereal mode, default Lahiri (most common in India).
                  Other options: swe.SIDM_RAMAN, swe.SIDM_KRISHNAMURTI, etc.
        ephe_path (str, optional): folder containing downloaded .se1 files
                  for maximum precision. If None, uses built-in Moshier/
                  Swiss ephemeris (still very precise for most uses).

    Returns:
        dict: planet -> {tropical_longitude, sidereal_longitude, sign, speed, retrograde}
    """
    if ephe_path:
        swe.set_ephe_path(ephe_path)

    swe.set_sid_mode(ayanamsa)

    # Convert local time -> UTC -> Julian Day (the time format Swiss Ephemeris needs)
    local_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    tz = pytz.timezone(timezone_str)
    local_dt = tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.utc)

    jd = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                     utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600)

    results = {}
    for name, code in PLANETS.items():
        # Tropical position (with speed, for retrograde detection)
        trop, _ = swe.calc_ut(jd, code, swe.FLG_SPEED)
        trop_lon, lat, dist, speed_lon = trop[0], trop[1], trop[2], trop[3]

        # Sidereal position (Vedic zodiac)
        sid, _ = swe.calc_ut(jd, code, swe.FLG_SPEED | swe.FLG_SIDEREAL)
        sid_lon = sid[0]

        sign, deg_in_sign = zodiac_sign(sid_lon)

        results[name] = {
            'Tropical Longitude': f"{trop_lon:.6f} deg",
            'Sidereal Longitude': f"{sid_lon:.6f} deg",
            'Sidereal Sign': f"{sign} {deg_in_sign:.2f} deg",
            'Latitude': f"{lat:.6f} deg",
            'Distance (AU)': f"{dist:.30f}",
            'Speed (deg/day)': f"{speed_lon:.6f}",
            'Retrograde': speed_lon < 0,
            # 'symbol':
        }

    return results



def get_kethu(positions):

    rahu_deg = float(positions['Rahu']['Sidereal Longitude'].split(sep = ' ')[0])
    rahu_distance = float(positions['Rahu']['Distance (AU)'])
    #print(rahu_deg)
    if rahu_deg <180:
        kethu_deg = rahu_deg + 180
    else:
        kethu_deg = rahu_deg - 180 

    #print(kethu_deg)
    sign, deg_in_sign = zodiac_sign(kethu_deg)
    #result={}
    #result[sign] = {f"Kethu {sign} {deg_in_sign:.2f} deg"}
    return {'Kethu': f"{sign} {deg_in_sign:.2f} deg {rahu_distance:.30f}"}

def get_ascendant(date_str, time_str, timezone_str, latitude, longitude,
                   ayanamsa=swe.SIDM_LAHIRI, house_system=b'P'):
    """
    Calculates the Ascendant (Lagna), Midheaven (MC), and house cusps.
    Requires the OBSERVER's location (ascendant depends on where you are,
    not just when).

    Parameters:
        latitude (float): observer latitude in degrees (+N / -S)
        longitude (float): observer longitude in degrees (+E / -W)
        house_system (bytes): b'P' = Placidus (most common in the West),
                               b'W' = Whole Sign (most common in Vedic),
                               b'E' = Equal House, b'K' = Koch, etc.

    Returns:
        dict with tropical + sidereal Ascendant, MC, and 12 house cusps.
    """
    swe.set_sid_mode(ayanamsa)

    local_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    tz = pytz.timezone(timezone_str)
    local_dt = tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.utc)

    jd = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                     utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600)

    cusps, ascmc = swe.houses(jd, latitude, longitude, house_system)

    ayanamsa_value = swe.get_ayanamsa_ut(jd)

    trop_asc = ascmc[0]
    sid_asc = (trop_asc - ayanamsa_value) % 360
    sign, deg_in_sign = zodiac_sign(sid_asc)

    trop_mc = ascmc[1]
    sid_mc = (trop_mc - ayanamsa_value) % 360

    sidereal_cusps = [(c - ayanamsa_value) % 360 for c in cusps]

    return {
        'Tropical Ascendant': f"{trop_asc:.6f} deg",
        'Sidereal Ascendant': f"{sid_asc:.6f} deg",
        'Ascendant Sign': f"{sign} {deg_in_sign:.2f} deg",
        'Tropical MC': f"{trop_mc:.6f} deg",
        'Sidereal MC': f"{sid_mc:.6f} deg",
        'Sidereal House Cusps (1-12)': [f"{c:.2f} deg" for c in sidereal_cusps],
    }


# The 27 Nakshatras ("stars") used in the Telugu / Vedic calendar.
# Each spans exactly 360/27 = 13 deg 20' of the sidereal zodiac.
# Telugu name given first (common spelling), Sanskrit equivalent in parentheses.
NAKSHATRAS = [
    "Aswini", "Bharani", "Krittika", "Rohini", "Mrigasira", "Arudra",
    "Punarvasu", "Pushyami", "Aslesha", "Makha", "Pubba (Purva Phalguni)",
    "Uttara (Uttara Phalguni)", "Hasta", "Chitta (Chitra)", "Swati",
    "Visakha", "Anuradha", "Jyeshta", "Mula", "Purvashada", "Uttarashada",
    "Sravanam", "Dhanishta", "Satabhisham", "Purvabhadra", "Uttarabhadra",
    "Revati",
]

NAKSHATRA_SPAN = 360.0 / 27.0    # 13.3333... degrees per nakshatra
PADA_SPAN = NAKSHATRA_SPAN / 4   # each nakshatra has 4 padas (quarters)

# The 9 "lords" that rule the Vimshottari Dasha cycle, repeating every
# 9 nakshatras - commonly shown alongside the star in Telugu panchangams.
#NAKSHATRA_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu",
 #                   "Jupiter", "Saturn", "Mercury"] * 3

NAKSHATRA_LORDS = ['కె', "శు", "సూ", "చం", "కు", "రా",
               "గు", "శ", "బు"]*3
#NAKSHATRA_LORDS = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu",
 #                   "Jupiter", "Saturn", "Mercury"] * 3


def get_telugu_star(date_str, time_str, timezone_str, ayanamsa=swe.SIDM_LAHIRI):
    """
    Calculates the Telugu/Vedic birth star (Nakshatra) and Pada (quarter)
    based on the Moon's sidereal longitude - this is what Telugu calendars
    and panchangams use to show the "star of the day" or a person's
    janma nakshatra (birth star).

    Returns:
        dict with nakshatra name, pada, ruling lord, and Moon's exact
        sidereal longitude.
    """
    swe.set_sid_mode(ayanamsa)

    local_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    tz = pytz.timezone(timezone_str)
    local_dt = tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.utc)

    jd = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                     utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600)

    moon, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)
    moon_lon = moon[0]

    nak_index = int(moon_lon // NAKSHATRA_SPAN)          # 0-26
    pada = int((moon_lon % NAKSHATRA_SPAN) // PADA_SPAN) + 1   # 1-4
    degrees_into_nakshatra = moon_lon % NAKSHATRA_SPAN

    return {
        'Moon Sidereal Longitude': f"{moon_lon:.6f} deg",
        'Nakshatra (Telugu Star)': NAKSHATRAS[nak_index],
        'Pada (Quarter)': pada,
        'Nakshatra Lord': NAKSHATRA_LORDS[nak_index],
        'Degrees into Nakshatra': f"{degrees_into_nakshatra:.4f} deg",
    }


def _moon_sidereal_lon(jd, ayanamsa):
    """Helper: Moon's sidereal longitude (0-360) at a given Julian Day."""
    swe.set_sid_mode(ayanamsa)
    pos, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)
    return pos[0], pos[3]   # longitude, speed (deg/day)


def _find_jd_at_moon_longitude(target_deg, jd_near, search_direction, ayanamsa,
                                max_days=2.5, tolerance_deg=0.00001):
    """
    Finds the Julian Day at which the Moon's sidereal longitude equals
    target_deg, searching forward or backward from jd_near.

    Uses an "unwrapped" longitude (extrapolated using the Moon's current
    speed) so the search stays a simple monotonic bisection even across
    the 360 -> 0 degree wrap (e.g. crossing from Revati into Aswini).
    """
    ref_lon, ref_speed = _moon_sidereal_lon(jd_near, ayanamsa)

    def unwrapped_lon(jd):
        actual, _ = _moon_sidereal_lon(jd, ayanamsa)
        expected = ref_lon + ref_speed * (jd - jd_near)
        # bring 'actual' to the branch nearest 'expected' (removes 360 deg jumps)
        diff = (actual - expected + 180) % 360 - 180
        return expected + diff

    if search_direction == 'backward':
        jd_lo, jd_hi = jd_near - max_days, jd_near
    else:
        jd_lo, jd_hi = jd_near, jd_near + max_days

    f_lo = unwrapped_lon(jd_lo) - target_deg
    f_hi = unwrapped_lon(jd_hi) - target_deg

    # Widen the window if the target wasn't bracketed (safety net)
    tries = 0
    while f_lo * f_hi > 0 and tries < 4:
        max_days *= 1.5
        if search_direction == 'backward':
            jd_lo = jd_near - max_days
            f_lo = unwrapped_lon(jd_lo) - target_deg
        else:
            jd_hi = jd_near + max_days
            f_hi = unwrapped_lon(jd_hi) - target_deg
        tries += 1

    # Bisection
    for _ in range(60):
        jd_mid = (jd_lo + jd_hi) / 2
        f_mid = unwrapped_lon(jd_mid) - target_deg
        if abs(f_mid) < tolerance_deg:
            return jd_mid
        if (f_lo < 0) == (f_mid < 0):
            jd_lo, f_lo = jd_mid, f_mid
        else:
            jd_hi, f_hi = jd_mid, f_mid

    return (jd_lo + jd_hi) / 2


def _jd_to_local_str(jd, timezone_str):
    """Convert a Julian Day (UT) back to a readable local date-time string."""
    y, m, d, h = swe.revjul(jd)
    hour = int(h)
    minute = int((h - hour) * 60)
    second = int((((h - hour) * 60) - minute) * 60)
    utc_dt = datetime(y, m, d, hour, minute, second, tzinfo=pytz.utc)
    local_dt = utc_dt.astimezone(pytz.timezone(timezone_str))
    return local_dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def days_to_ymd(total_days):
    years = int(total_days // 365.25)
    remaining = total_days - years * 365.25
    months = int(remaining // 30.4368)  # avg days/month
    days = remaining - months * 30.4368
    return years, months, round(days)




def get_nakshatra_with_timings(date_str, time_str, timezone_str,
                                ayanamsa=swe.SIDM_LAHIRI):
    """
    Same as get_telugu_star(), but also finds the exact start and end
    time of that Nakshatra (i.e. when the Moon entered / will leave it) -
    matching the "star until HH:MM" line shown in Telugu panchangams.
    """
    local_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    tz = pytz.timezone(timezone_str)
    local_dt = tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.utc)
    jd_now = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                         utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600)

    moon_lon, _ = _moon_sidereal_lon(jd_now, ayanamsa)
    nak_index = int(moon_lon // NAKSHATRA_SPAN)
    pada = int((moon_lon % NAKSHATRA_SPAN) // PADA_SPAN) + 1
    start_deg = nak_index * NAKSHATRA_SPAN
    end_deg = start_deg + NAKSHATRA_SPAN

    jd_start = _find_jd_at_moon_longitude(start_deg, jd_now, 'backward', ayanamsa)
    jd_end = _find_jd_at_moon_longitude(end_deg, jd_now, 'forward', ayanamsa)

    return {
        'Nakshatra (Telugu Star)': NAKSHATRAS[nak_index],
        'Pada (Quarter)': pada,
        'Nakshatra Lord': NAKSHATRA_LORDS[nak_index],
        'Starts At': _jd_to_local_str(jd_start, timezone_str),
        'Ends At': _jd_to_local_str(jd_end, timezone_str),
        '_jd_start': jd_start,     # kept for Vimshottari Dasha calc below
        '_jd_end': jd_end,
        '_nak_index': nak_index,
    }


# ---------------------------------------------------------------------
# Vimshottari Dasha (120-year planetary period cycle)
# ---------------------------------------------------------------------

# Fixed order the 9 Dasha lords always run in, and each one's total years.
# (Same cyclic order as NAKSHATRA_LORDS, years sum to 120.)
#DASHA_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu",
 #              "Jupiter", "Saturn", "Mercury"]

#'గు', 'కు', 'కె', 'సూ', 'చం'], 'Malefics': 'శ,శు,బు,రా'
DASHA_ORDER = ['కె', "శు", "సూ", "చం", "కు", "రా",
               "గు", "శ", "బు"]
# DASHA_YEARS = {
#     "Ketu": 7, "Venus": 20, "Sun": 6, "Moon": 10, "Mars": 7,
#     "Rahu": 18, "Jupiter": 16, "Saturn": 19, "Mercury": 17,
# }

DASHA_YEARS = {
    'కె':7, "శు":20, "సూ":6, "చం":10, "కు":7, "రా":18,
               "గు":16, "శ":19, "బు":17
}




YEAR_DAYS = 365.25636  # sidereal year, standard value used in Dasha math


def get_vimshottari_mahadashas(date_str, time_str, timezone_str,val_r,mahardasha_index,
                                ayanamsa=swe.SIDM_LAHIRI, levels=1):
    """
    Calculates the full Vimshottari Mahadasha timeline starting from the
    given date/time (normally a birth date/time), based on how far the
    Moon has travelled through its birth Nakshatra.

    Parameters:
        levels (int): 1 = Mahadasha only. 2 = also break each Mahadasha
                       into its 9 Antardashas (sub-periods).

    Returns:
        list of dicts, each: {lord, start, end, antardashas (if levels=2)}
        Covers one full 120-year cycle from the birth date.
    """
    star = get_nakshatra_with_timings(date_str, time_str, timezone_str, ayanamsa)
    nak_index = star['_nak_index']
    jd_nak_start = star['_jd_start']
    jd_nak_end = star['_jd_end']

    
    
    
    local_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
    tz = pytz.timezone(timezone_str)
    local_dt = tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.utc)
    jd_birth = swe.julday(utc_dt.year, utc_dt.month, utc_dt.day,
                           utc_dt.hour + utc_dt.minute / 60 + utc_dt.second / 3600)

   

   

    # How much of the birth nakshatra remains ahead of the birth moment
    # -> determines the balance (leftover) of the very first Mahadasha.
    fraction_elapsed = (jd_birth - jd_nak_start) / (jd_nak_end - jd_nak_start)
    fraction_remaining = 1 - fraction_elapsed

    birth_lord = NAKSHATRA_LORDS[nak_index]
    start_order_index = DASHA_ORDER.index(birth_lord)

    balance_years = DASHA_YEARS[birth_lord] * fraction_remaining

    mahadashas = []
    jd_cursor = jd_birth
    # First (partial) Mahadasha
    duration_days = balance_years * YEAR_DAYS
    jd_md_end = jd_cursor + duration_days

   


    if birth_lord in astroLib.P_N[asc_sign]["Benefics"]:
       value = 1
    else:
        value = -1
        
    
    
    days = (jd_md_end - jd_birth)
    age=days_to_ymd(days)
    value_r = value


    mahadashas.append({
        'lord': birth_lord,
        'start': _jd_to_local_str(jd_cursor, timezone_str),
        'end': _jd_to_local_str(jd_md_end, timezone_str),
        '_jd_start': jd_cursor,
        '_jd_end': jd_md_end,
        '_age':age,
        '_birth':jd_birth,
        '_value': value,
        '_value_r':value_r
       
    })
    jd_cursor = jd_md_end

    

    # Remaining 8 Mahadashas of this 120-year cycle, each running full length
    for i in range(1, 9):
        lord = DASHA_ORDER[(start_order_index + i) % 9]
        duration_days = DASHA_YEARS[lord] * YEAR_DAYS
        jd_md_end = jd_cursor + duration_days
        if lord in astroLib.P_N[asc_sign]["Benefics"]:
            value = 1
        else:
            value = -1

        days += (jd_md_end - jd_cursor)
        age = days_to_ymd(days)
        value_r += value





        mahadashas.append({
            'lord': lord,
            'start': _jd_to_local_str(jd_cursor, timezone_str),
            'end': _jd_to_local_str(jd_md_end, timezone_str),
            '_jd_start': jd_cursor,
            '_jd_end': jd_md_end,
            '_age':age,
            '_birth':jd_birth,
            '_value': value,  # added to know verdict of shubha and ashubha graha
            '_value_r':value_r  # result of verdict


        })
        jd_cursor = jd_md_end

   
    if levels >= 2:
        for md in mahadashas:
            md['antardashas'] = _get_antardashas(md['lord'], md['_jd_start'],
                                                  md['_jd_end'],md['_birth'],timezone_str,val_r,mahardasha_index)

    return mahadashas


def _get_antardashas(mahadasha_lord, jd_start, jd_end,jd_birth, timezone_str,val_r,mahardasha_index):
    """
    Sub-periods within one Mahadasha. Each Antardasha's length is
    proportional to (antardasha lord's years / 120) * mahadasha length,
    cycling through all 9 lords starting with the Mahadasha's own lord.
    jd_birth parsed to contine the anthadasha time with age value
    """

    total_days = jd_end - jd_start
    start_order_index = DASHA_ORDER.index(mahadasha_lord)
    antardashas = []
    x=jd_start - jd_birth
    jd_cursor = jd_start
    days = x
    value_r = int(val_r)
    



    for i in range(9):
        
        lord = DASHA_ORDER[(start_order_index + i) % 9]
        proportion = DASHA_YEARS[lord] / 120.0
        duration_days = total_days * proportion
        jd_ad_end = jd_cursor + duration_days
                

        days += duration_days
        age = days_to_ymd(days)
       

        if mahadasha_lord in astroLib.P_N[asc_sign]["Benefics"]:
             value_m = 1
        else:
            value_m = -1

        if lord in astroLib.P_N[asc_sign]["Benefics"]:
            if mahardasha_index.index(lord)==0 :
                value_a = 0.5
            elif mahardasha_index.index(lord) >= mahardasha_index.index(mahadasha_lord):
                value_a = 1
            else:
                value_a = 0.1

        elif  mahardasha_index.index(lord)==0 :
                value_a = -0.5
        elif  mahardasha_index.index(lord) >= mahardasha_index.index(mahadasha_lord):
            value_a = -1
        else:
            value_a = -0.1

        value = value_m + value_a
        value_r += value
    

        antardashas.append({
            'lord': lord,
            'start': _jd_to_local_str(jd_cursor, timezone_str),
            'end': _jd_to_local_str(jd_ad_end, timezone_str),
            '_age':age,
            '_value_m':value_m,
            '_value_a':value_a,
            '_value_r':value_r,
        })
        jd_cursor = jd_ad_end
    

    
    return antardashas


if __name__ == "__main__":
    name = "Shiva raj"
    date_input = "1994-10-13" #DOB in YYYY-MM-DD format
    time_input = "13:30:00"   # TOB in HH:mm:ss (24 hr) format
    tz_input = "Asia/Kolkata"

    # If you download the official .se1 ephemeris files for max precision:
    # ephe_path = "/path/to/ephe"
    # otherwise leave as None (still accurate to well under 1 arcsecond 1800-2400 AD)
    # Your location (needed only for the Ascendant/houses)17.98427111308347, 79.59951996176787
    latitude = 17.98427111308347    # + for North, - for South17.89513747943137, 79.64481534233433
    longitude = 79.59951996176787  # + for East, - for West 17.081778, 78.852861

    user_info = [["Name","Date of Birth","Time of Birth","Time Zone","Latitude","Longitude"]]
    user_info.append([name,date_input,time_input,tz_input,latitude,longitude])

    positions = get_planet_positions(date_input, time_input, tz_input, ephe_path=None)
    ascendant = get_ascendant(date_input, time_input, tz_input, latitude, longitude,
                               house_system=b'W')  # b'W' = Whole Sign (common in Vedic)
    
    planet_positions = [["Planet","Zodiac_sign", "Angle","Symbol"]]
    planet_positions_360 = [["Planet","Zodiac_sign", "Angle.360","distance_in_km","Symbol"]]
    benefice=[]

    print(f"\nPlanetary positions for {date_input} {time_input} ({tz_input})")
    print(f"Ayanamsa: Lahiri (Vedic sidereal)\n")
    print("-" * 70)
    for planet, data in positions.items():
        print(f"{planet}:")
        key = list(data)[1]
        key2= list(data)[2]
        key4= list(data)[4]
        print(f"    {key}: {data[key]}")

        planet_positions.append([planet, 
                                 data[key2].split()[0],
                                 data[key2].split()[1],
                                 astroLib.Planet_symbols[planet]])
        planet_positions_360.append([planet,
                                     data[key2].split()[0], 
                                     data[key].split()[0],
                                     data[key4],
                                     astroLib.Planet_symbols[planet]])

        for key, val in data.items():
             print(f"    {key}: {val}")
        print("-" * 70)

    kethu_positions = get_kethu(positions)
    for key, val in kethu_positions.items():
                print(f"{key} {val}")
    # adding kethu planet and its position
                
                planet_positions.append([key, val.split()[0],val.split()[1],astroLib.Planet_symbols["Kethu"]])

                rahu_deg = float(positions['Rahu']['Sidereal Longitude'].split(sep = ' ')[0])
                    
     #changing logic for kethu to fit in 360 degree format             
                if rahu_deg <180:
                    kethu_deg = rahu_deg + 180
                else:
                    kethu_deg = rahu_deg - 180 

                planet_positions_360.append([key,val.split()[0],kethu_deg,val.split()[3],astroLib.Planet_symbols["Kethu"]])


    print("\nAscendant / Houses:")
    print("-" * 70)
    for key, val in ascendant.items():
        print(f"    {key}: {val}")
        
    planet_positions.append(["ASC",
                            (ascendant["Ascendant Sign"]).split()[0],
                            (ascendant["Ascendant Sign"]).split()[1],
                            astroLib.Planet_symbols["ASC"]])

    planet_positions_360.append(["ASC",
                                (ascendant["Ascendant Sign"]).split()[0],
                                (ascendant["Sidereal Ascendant"]).split()[0],
                                " ",
                                astroLib.Planet_symbols["ASC"]])
        #break
    print("-" * 70)

    asc_sign = ascendant['Ascendant Sign'].split(sep = ' ')[0]
    print("malefies $ Benafies")
    print(astroLib.P_N[asc_sign]["Benefics"])
    # collecting benefice to csv file
    benefi = (astroLib.P_N[asc_sign]["Benefics"])
    for i in benefi:
        benefice.append([i])

    star = get_nakshatra_with_timings(date_input, time_input, tz_input)
    print("\nTelugu Star (Nakshatra) with Start/End times:")
    print("-" * 70)
    for key, val in star.items():
        if not key.startswith('_'):
            print(f"    {key}: {val}")
    print("-" * 70)

    print("\nVimshottari Mahadasha timeline (from this date/time):")
    print("-" * 70)
    val_r=0
    mahardasha_index =[]
    mahadashas_csv = [["planet","mahadasha_start","mahadasha_end","age_at_end_of_mahadasha","age","effect"]]

    mahadashas = get_vimshottari_mahadashas(date_input, time_input, tz_input,val_r,mahardasha_index, levels=1)
    for md in mahadashas:
        print(f"    {md['lord']:4s}  {md['start'][:10]}   ->   {md['end'][:10]} -- {md['_age']}   ->  {md['_value']}  --> {md['_value_r']}")

# to insert data into mahadashas_csv
        mahadashas_csv.append([md['lord'] , 
                               md['start'][:10] ,   
                               md['end'][:10] , 
                               md['_age']  ,
                               round(((md['_age'][0])+(md['_age'][1]/12 )+(md['_age'][2]/365)),3) , 
                               md['_value'] ])
        
        mahardasha_index.append(md['lord'])
    print("-" * 70)

    print("\nAntardashas (sub-periods) within the FIRST/current Mahadasha:")
    print("-" * 70)

    age_plot =[]
    verdict_plot =[]
    verdict_by_ma =[]

    antardasha_csv =[["Mplanet","Aplanet","anthardasha_start","anthardasha_end","age_at_end_of_anthardasha","age","m_effect","a_effect","net_effect"]]

    dasha_csv = [["Age" ,"current_phase" ,"Net_phase"]]


    
    for i in range(0,9):
        first_md = get_vimshottari_mahadashas(date_input, time_input, tz_input,val_r, mahardasha_index,levels=2)[i]
        print(f"  Mahadasha: {first_md['lord']}")
        for ad in first_md['antardashas']:
            print(f"  {ad['lord']}   {ad['start'][:10]} -> {ad['end'][:10]} -- {ad['_age']} -> {ad['_value_m']}  {ad['_value_a']} = {ad['_value_r']}")

            antardasha_csv.append([first_md['lord'],
                                  ad['lord'],  
                                  ad['start'][:10],
                                  ad['end'][:10],
                                  ad['_age'],
                                  round(((ad['_age'][0])+(ad['_age'][1]/12 )+(ad['_age'][2]/365)),3),
                                  ad['_value_m'],  
                                  ad['_value_a'],
                                  ad['_value_r']])
#deriving age in exacly ratio for graph purpose
            age_plot.append((ad['_age'][0])+(ad['_age'][1]/12 )+(ad['_age'][2]/365))
            verdict_plot.append(ad['_value_r'])
            verdict_by_ma.append(ad['_value_m']+ad['_value_a'])
            # age = (ad['_age'][0])/(ad['_age'][1] )/(ad['_age'][2])

            dasha_csv.append([((ad['_age'][0])+(ad['_age'][1]/12 )+(ad['_age'][2]/365)),(ad['_value_r']),((ad['_value_m']+ad['_value_a']))])

        print("-" * 70)
        val_r =(ad['_value_r'])
        #age_plot.append(ad['_age'][0])
    print(age_plot)
    print(verdict_plot)
    print(verdict_by_ma)
    print(dasha_csv)

   



    # explicitly csv passing file name eg:planetpositions.csv will be created
    astropack.createcsvfile(planet_positions,"planet_positions")
    astropack.createcsvfile(planet_positions_360,"planet_positions_360")
    astropack.createcsvfile(mahadashas_csv,"mahadashas_csv")
    astropack.createcsvfile(antardasha_csv,"antardasha_csv")
    astropack.createcsvfile(dasha_csv,"dashas")
    astropack.createcsvfile(benefice,"benefice")
    astropack.createcsvfile(user_info,"user_info")
    


astropack.create_graph(age_plot,verdict_plot,verdict_by_ma)

