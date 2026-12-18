import html
import re
import urllib.parse
import xml.etree.ElementTree as ET
from .ui import *
from .net import fetch, jget

if "panel" not in globals():
    def panel(title, rows):
        print("\n  " + col(str(title), "cyan"))
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 2:
                kv(row[0], row[1])
            elif row not in (None, ""):
                print("    " + str(row))

if "table" not in globals():
    def table(headers, rows):
        rows = [[str(c) for c in r] for r in rows]
        widths = [max([len(str(headers[i]))] + [len(r[i]) if i < len(r) else 0 for r in rows]) for i in range(len(headers))]
        print("  " + "  ".join(col(str(headers[i]).ljust(widths[i]), "cyan") for i in range(len(headers))))
        print("  " + "  ".join("-" * w for w in widths))
        for r in rows:
            print("  " + "  ".join((r[i] if i < len(r) else "").ljust(widths[i]) for i in range(len(headers))))

_COUNTRY_ROWS = """1|United States|10|10|1|America/New_York, America/Chicago, America/Denver, America/Los_Angeles|Washington, D.C.
1242|Bahamas|7|7|1|America/Nassau|Nassau
1246|Barbados|7|7|1|America/Barbados|Bridgetown
1268|Antigua and Barbuda|7|7|1|America/Antigua|Saint John's
1284|British Virgin Islands|7|7|1|America/Tortola|Road Town
1340|US Virgin Islands|7|7|1|America/St_Thomas|Charlotte Amalie
1345|Cayman Islands|7|7|1|America/Cayman|George Town
1441|Bermuda|7|7|1|Atlantic/Bermuda|Hamilton
1473|Grenada|7|7|1|America/Grenada|St. George's
1649|Turks and Caicos|7|7|1|America/Grand_Turk|Cockburn Town
1664|Montserrat|7|7|1|America/Montserrat|Plymouth
1670|Northern Mariana Islands|7|7|1|Pacific/Saipan|Saipan
1671|Guam|7|7|1|Pacific/Guam|Hagatna
1684|American Samoa|7|7|1|Pacific/Pago_Pago|Pago Pago
1721|Sint Maarten|7|7|1|America/Lower_Princes|Philipsburg
1758|Saint Lucia|7|7|1|America/St_Lucia|Castries
1767|Dominica|7|7|1|America/Dominica|Roseau
1784|Saint Vincent and the Grenadines|7|7|1|America/St_Vincent|Kingstown
1787|Puerto Rico|7|7|1|America/Puerto_Rico|San Juan
1809|Dominican Republic|7|7|1|America/Santo_Domingo|Santo Domingo
1868|Trinidad and Tobago|7|7|1|America/Port_of_Spain|Port of Spain
1869|Saint Kitts and Nevis|7|7|1|America/St_Kitts|Basseterre
1876|Jamaica|7|7|1|America/Jamaica|Kingston
7|Russia / Kazakhstan|10|10|8|Europe/Moscow, Asia/Almaty|Moscow / Astana
20|Egypt|9|10|0|Africa/Cairo|Cairo
27|South Africa|9|9|0|Africa/Johannesburg|Pretoria
30|Greece|10|10|-|Europe/Athens|Athens
31|Netherlands|9|9|0|Europe/Amsterdam|Amsterdam
32|Belgium|8|9|0|Europe/Brussels|Brussels
33|France|9|9|0|Europe/Paris|Paris
34|Spain|9|9|-|Europe/Madrid|Madrid
36|Hungary|8|9|06|Europe/Budapest|Budapest
39|Italy|9|10|-|Europe/Rome|Rome
40|Romania|9|9|0|Europe/Bucharest|Bucharest
41|Switzerland|9|9|0|Europe/Zurich|Bern
43|Austria|9|11|0|Europe/Vienna|Vienna
44|United Kingdom|10|10|0|Europe/London|London
45|Denmark|8|8|-|Europe/Copenhagen|Copenhagen
46|Sweden|7|9|0|Europe/Stockholm|Stockholm
47|Norway|8|8|-|Europe/Oslo|Oslo
48|Poland|9|9|0|Europe/Warsaw|Warsaw
49|Germany|10|11|0|Europe/Berlin|Berlin
51|Peru|9|9|0|America/Lima|Lima
52|Mexico|10|10|-|America/Mexico_City|Mexico City
53|Cuba|8|8|0|America/Havana|Havana
54|Argentina|10|11|0|America/Argentina/Buenos_Aires|Buenos Aires
55|Brazil|10|11|0|America/Sao_Paulo|Brasilia
56|Chile|9|9|-|America/Santiago|Santiago
57|Colombia|10|10|-|America/Bogota|Bogota
58|Venezuela|10|10|0|America/Caracas|Caracas
60|Malaysia|9|10|0|Asia/Kuala_Lumpur|Kuala Lumpur
61|Australia|9|9|0|Australia/Sydney, Australia/Perth|Canberra
62|Indonesia|9|12|0|Asia/Jakarta, Asia/Makassar, Asia/Jayapura|Jakarta
63|Philippines|10|10|0|Asia/Manila|Manila
64|New Zealand|8|10|0|Pacific/Auckland|Wellington
65|Singapore|8|8|-|Asia/Singapore|Singapore
66|Thailand|9|9|0|Asia/Bangkok|Bangkok
81|Japan|10|11|0|Asia/Tokyo|Tokyo
82|South Korea|9|10|0|Asia/Seoul|Seoul
84|Vietnam|9|10|0|Asia/Ho_Chi_Minh|Hanoi
86|China|11|11|0|Asia/Shanghai|Beijing
90|Turkey|10|10|0|Europe/Istanbul|Ankara
91|India|10|10|0|Asia/Kolkata|New Delhi
92|Pakistan|10|10|0|Asia/Karachi|Islamabad
93|Afghanistan|9|9|0|Asia/Kabul|Kabul
94|Sri Lanka|9|9|0|Asia/Colombo|Sri Jayawardenepura Kotte
95|Myanmar|8|10|0|Asia/Yangon|Naypyidaw
98|Iran|10|10|0|Asia/Tehran|Tehran
212|Morocco|9|9|0|Africa/Casablanca|Rabat
213|Algeria|9|9|0|Africa/Algiers|Algiers
216|Tunisia|8|8|-|Africa/Tunis|Tunis
218|Libya|9|9|0|Africa/Tripoli|Tripoli
220|Gambia|7|7|-|Africa/Banjul|Banjul
221|Senegal|9|9|-|Africa/Dakar|Dakar
223|Mali|8|8|-|Africa/Bamako|Bamako
225|Ivory Coast|10|10|-|Africa/Abidjan|Yamoussoukro
233|Ghana|9|9|0|Africa/Accra|Accra
234|Nigeria|10|10|0|Africa/Lagos|Abuja
237|Cameroon|9|9|-|Africa/Douala|Yaounde
254|Kenya|9|9|0|Africa/Nairobi|Nairobi
255|Tanzania|9|9|0|Africa/Dar_es_Salaam|Dodoma
256|Uganda|9|9|0|Africa/Kampala|Kampala
260|Zambia|9|9|0|Africa/Lusaka|Lusaka
263|Zimbabwe|9|9|0|Africa/Harare|Harare
351|Portugal|9|9|-|Europe/Lisbon|Lisbon
352|Luxembourg|6|9|-|Europe/Luxembourg|Luxembourg City
353|Ireland|9|9|0|Europe/Dublin|Dublin
354|Iceland|7|7|-|Atlantic/Reykjavik|Reykjavik
358|Finland|6|10|0|Europe/Helsinki|Helsinki
359|Bulgaria|8|9|0|Europe/Sofia|Sofia
370|Lithuania|8|8|0|Europe/Vilnius|Vilnius
371|Latvia|8|8|-|Europe/Riga|Riga
372|Estonia|7|8|-|Europe/Tallinn|Tallinn
380|Ukraine|9|9|0|Europe/Kyiv|Kyiv
385|Croatia|8|9|0|Europe/Zagreb|Zagreb
420|Czechia|9|9|-|Europe/Prague|Prague
421|Slovakia|9|9|0|Europe/Bratislava|Bratislava
852|Hong Kong|8|8|-|Asia/Hong_Kong|Hong Kong
855|Cambodia|8|9|0|Asia/Phnom_Penh|Phnom Penh
856|Laos|8|10|0|Asia/Vientiane|Vientiane
880|Bangladesh|10|10|0|Asia/Dhaka|Dhaka
886|Taiwan|9|9|0|Asia/Taipei|Taipei
960|Maldives|7|7|-|Indian/Maldives|Male
961|Lebanon|7|8|0|Asia/Beirut|Beirut
962|Jordan|9|9|0|Asia/Amman|Amman
963|Syria|9|9|0|Asia/Damascus|Damascus
964|Iraq|10|10|0|Asia/Baghdad|Baghdad
965|Kuwait|8|8|-|Asia/Kuwait|Kuwait City
966|Saudi Arabia|9|9|0|Asia/Riyadh|Riyadh
967|Yemen|9|9|0|Asia/Aden|Sanaa
968|Oman|8|8|-|Asia/Muscat|Muscat
970|Palestine|9|9|0|Asia/Gaza|Ramallah
971|United Arab Emirates|9|9|0|Asia/Dubai|Abu Dhabi
972|Israel|8|9|0|Asia/Jerusalem|Jerusalem
973|Bahrain|8|8|-|Asia/Bahrain|Manama
974|Qatar|8|8|-|Asia/Qatar|Doha
975|Bhutan|8|8|-|Asia/Thimphu|Thimphu
976|Mongolia|8|8|-|Asia/Ulaanbaatar|Ulaanbaatar
977|Nepal|10|10|0|Asia/Kathmandu|Kathmandu
992|Tajikistan|9|9|0|Asia/Dushanbe|Dushanbe
993|Turkmenistan|8|8|0|Asia/Ashgabat|Ashgabat
994|Azerbaijan|9|9|0|Asia/Baku|Baku
995|Georgia|9|9|0|Asia/Tbilisi|Tbilisi
996|Kyrgyzstan|9|9|0|Asia/Bishkek|Bishkek
998|Uzbekistan|9|9|0|Asia/Tashkent|Tashkent"""
COUNTRIES = {}
for _line in _COUNTRY_ROWS.splitlines():
    _p = _line.split("|")
    COUNTRIES[_p[0]] = {"name": _p[1], "min": int(_p[2]), "max": int(_p[3]), "trunk": _p[4], "timezones": _p[5], "capital": _p[6]}
PK_CARRIERS = {}
for _prefixes, _carrier in [(range(300, 310), "Jazz"), (range(320, 330), "Jazz (ex-Warid range)"), (range(310, 320), "Zong"), (range(330, 340), "Ufone"), (range(340, 350), "Telenor Pakistan"), ((355,), "SCO (AJK / Gilgit-Baltistan)"), ((370, 371), "Jazz / virtual ranges (check current allocation)"), ((372, 373, 374), "Zong / virtual ranges (check current allocation)"), ((375, 376), "Ufone / virtual ranges (check current allocation)"), ((377, 378, 379), "Telenor / virtual ranges (check current allocation)")]:
    for _prefix in _prefixes:
        PK_CARRIERS[str(_prefix)] = _carrier
PK_FIXED = {"21": "Karachi", "22": "Hyderabad region", "41": "Faisalabad", "42": "Lahore", "51": "Islamabad / Rawalpindi", "52": "Sialkot region", "53": "Gujrat region", "55": "Gujranwala", "61": "Multan", "62": "Bahawalpur region", "71": "Sukkur region", "81": "Quetta", "91": "Peshawar", "92": "Mardan region", "93": "Kohat region", "99": "Abbottabad region"}
_US_AREA_ROWS = "201:New Jersey;202:Washington DC;203:Connecticut;205:Alabama;206:Washington (Seattle);207:Maine;208:Idaho;209:California;210:Texas (San Antonio);212:New York City;213:California (Los Angeles);214:Texas (Dallas);215:Pennsylvania (Philadelphia);216:Ohio (Cleveland);217:Illinois;218:Minnesota;219:Indiana;224:Illinois;225:Louisiana;231:Michigan;239:Florida;240:Maryland;248:Michigan;253:Washington;254:Texas;256:Alabama;260:Indiana;262:Wisconsin;267:Pennsylvania;269:Michigan;270:Kentucky;281:Texas (Houston);301:Maryland;302:Delaware;303:Colorado (Denver);304:West Virginia;305:Florida (Miami);307:Wyoming;308:Nebraska;309:Illinois;310:California (Los Angeles);312:Illinois (Chicago);313:Michigan (Detroit);314:Missouri (St Louis);315:New York;316:Kansas;317:Indiana (Indianapolis);318:Louisiana;319:Iowa;320:Minnesota;321:Florida;323:California (Los Angeles);330:Ohio;331:Illinois;334:Alabama;336:North Carolina;337:Louisiana;339:Massachusetts;347:New York City;351:Massachusetts;352:Florida;360:Washington;361:Texas;385:Utah;401:Rhode Island;402:Nebraska;404:Georgia (Atlanta);405:Oklahoma;406:Montana;407:Florida (Orlando);408:California (San Jose);409:Texas;410:Maryland (Baltimore);412:Pennsylvania (Pittsburgh);413:Massachusetts;414:Wisconsin (Milwaukee);415:California (San Francisco);417:Missouri;418:Quebec Canada;419:Ohio;423:Tennessee;424:California (Los Angeles);425:Washington;430:Texas;432:Texas;434:Virginia;435:Utah;440:Ohio;443:Maryland;469:Texas (Dallas);470:Georgia (Atlanta);475:Connecticut;478:Georgia;479:Arkansas;480:Arizona;484:Pennsylvania"
_US_AREA_ROWS += ";501:Arkansas;502:Kentucky;503:Oregon;504:Louisiana (New Orleans);505:New Mexico;507:Minnesota;508:Massachusetts;509:Washington;510:California (Oakland);512:Texas (Austin);513:Ohio (Cincinnati);514:Quebec Canada (Montreal);515:Iowa;516:New York (Long Island);517:Michigan;518:New York;520:Arizona;530:California;540:Virginia;541:Oregon;551:New Jersey;559:California;561:Florida;562:California;563:Iowa;567:Ohio;570:Pennsylvania;571:Virginia;573:Missouri;574:Indiana;575:New Mexico;580:Oklahoma;585:New York;586:Michigan;601:Mississippi;602:Arizona (Phoenix);603:New Hampshire;604:British Columbia Canada;605:South Dakota;606:Kentucky;607:New York;608:Wisconsin;609:New Jersey;610:Pennsylvania;612:Minnesota (Minneapolis);613:Ontario Canada (Ottawa);614:Ohio (Columbus);615:Tennessee (Nashville);616:Michigan;617:Massachusetts (Boston);618:Illinois;619:California (San Diego);620:Kansas;623:Arizona;626:California;628:California (San Francisco);630:Illinois;631:New York (Long Island);636:Missouri;646:New York City;647:Ontario Canada (Toronto);650:California;651:Minnesota;657:California;660:Missouri;661:California;662:Mississippi;667:Maryland;669:California;678:Georgia (Atlanta);682:Texas"
_US_AREA_ROWS += ";701:North Dakota;702:Nevada (Las Vegas);703:Virginia;704:North Carolina (Charlotte);705:Ontario Canada;706:Georgia;707:California;708:Illinois;709:Newfoundland Canada;712:Iowa;713:Texas (Houston);714:California;715:Wisconsin;716:New York;717:Pennsylvania;718:New York City;719:Colorado;720:Colorado (Denver);724:Pennsylvania;727:Florida;731:Tennessee;732:New Jersey;734:Michigan;737:Texas (Austin);740:Ohio;743:North Carolina;754:Florida;757:Virginia;760:California;763:Minnesota;765:Indiana;769:Mississippi;770:Georgia;772:Florida;773:Illinois (Chicago);774:Massachusetts;775:Nevada;778:British Columbia Canada;779:Illinois;780:Alberta Canada;781:Massachusetts;785:Kansas;786:Florida (Miami);801:Utah;802:Vermont;803:South Carolina;804:Virginia;805:California;806:Texas;808:Hawaii;810:Michigan;812:Indiana;813:Florida (Tampa);814:Pennsylvania;815:Illinois;816:Missouri (Kansas City);817:Texas;818:California;828:North Carolina;830:Texas;831:California;832:Texas (Houston);843:South Carolina;845:New York;847:Illinois;848:New Jersey;850:Florida;856:New Jersey;857:Massachusetts (Boston);858:California (San Diego);859:Kentucky;860:Connecticut;862:New Jersey;863:Florida;864:South Carolina;865:Tennessee;870:Arkansas;872:Illinois (Chicago);873:Quebec Canada;878:Pennsylvania;901:Tennessee (Memphis);902:Nova Scotia Canada;903:Texas;904:Florida (Jacksonville);905:Ontario Canada;906:Michigan;907:Alaska;908:New Jersey;909:California;910:North Carolina;912:Georgia;913:Kansas;914:New York;915:Texas (El Paso);916:California (Sacramento);917:New York City;918:Oklahoma;919:North Carolina (Raleigh);920:Wisconsin;925:California;928:Arizona;929:New York City;931:Tennessee;936:Texas;937:Ohio;938:Alabama;940:Texas;941:Florida;947:Michigan;949:California;951:California;952:Minnesota;954:Florida;956:Texas;959:Connecticut;970:Colorado;971:Oregon;972:Texas (Dallas);973:New Jersey;978:Massachusetts;979:Texas;980:North Carolina;984:North Carolina;985:Louisiana;989:Michigan"
US_AREAS = dict(item.split(":", 1) for item in _US_AREA_ROWS.split(";"))
IN_CIRCLES = {"11": "Delhi circle (STD-style prefix)", "22": "Mumbai circle (STD-style prefix)", "33": "Kolkata circle (STD-style prefix)", "44": "Chennai circle (STD-style prefix)", "20": "Pune / Maharashtra circle hint", "40": "Hyderabad circle hint", "79": "Ahmedabad / Gujarat circle hint", "98": "Metro / early mobile series, circle not reliable from prefix alone", "99": "Metro / early mobile series, circle not reliable from prefix alone"}
for _p in ("97", "96", "95", "94", "93", "92", "91", "90", "88", "87", "86", "85", "84", "83", "82", "81", "80", "70", "63", "62", "61", "60"):
    IN_CIRCLES.setdefault(_p, "Widely allocated mobile series, circle not reliable from prefix alone")

def _group_national(code, national):
    if code == "1" and len(national) == 10:
        return f"({national[:3]}) {national[3:6]}-{national[6:]}"
    if code == "92" and len(national) == 10:
        return national[:3] + " " + national[3:]
    if code == "91" and len(national) == 10:
        return national[:5] + " " + national[5:]
    if code == "44" and len(national) == 10:
        return national[:4] + " " + national[4:]
    if code == "971" and len(national) == 9:
        return national[:2] + " " + national[2:5] + " " + national[5:]
    parts = []
    rest = national
    while rest:
        take = 4 if len(rest) == 4 else 3 if len(rest) > 4 else len(rest)
        parts.append(rest[:take])
        rest = rest[take:]
    return " ".join(parts)

def _line_type(code, national):
    if code == "92":
        if national.startswith("800"):
            return "Toll-free (0800 range)", None
        if national.startswith("3"):
            return "Mobile", PK_CARRIERS.get(national[:3], "Unknown mobile range")
        for ln in (2, 3):
            if national[:ln] in PK_FIXED:
                return "Fixed line", PK_FIXED[national[:ln]]
        return "Fixed / other", None
    if code == "1":
        area = national[:3]
        if area in ("800", "888", "877", "866", "855", "844", "833", "822"):
            return "Toll-free (NANP)", "North America toll-free"
        if area == "900":
            return "Premium-rate (NANP 900)", "North America"
        return "Fixed or mobile (NANP does not encode line type)", US_AREAS.get(area, "Unknown area code")
    if code == "44":
        if national.startswith(("800", "808")):
            return "Toll-free (0800/0808)", "United Kingdom"
        if national.startswith("9"):
            return "Premium-rate (09)", "United Kingdom"
        if national.startswith("7"):
            return "Mobile (07 range; some 07x are personal/pager)", "United Kingdom"
        if national.startswith(("1", "2")):
            return "Fixed line (01/02 geographic)", "United Kingdom"
        if national.startswith("3"):
            return "Non-geographic (03)", "United Kingdom"
        return "Other UK range", "United Kingdom"
    if code == "91":
        if national.startswith("1800"):
            return "Toll-free (1800)", "India"
        if national[:1] in "6789":
            return "Mobile", IN_CIRCLES.get(national[:2], "Circle not reliable from prefix")
        return "Fixed line (STD area code first)", IN_CIRCLES.get(national[:2])
    if code == "971":
        if national.startswith("5"):
            return "Mobile (05x)", "UAE"
        if national.startswith("800"):
            return "Toll-free (800)", "UAE"
        return "Fixed / other", "UAE"
    if code == "880":
        return ("Mobile (01x)", "Bangladesh") if national.startswith("1") else ("Fixed / other", "Bangladesh")
    if code == "61":
        if national.startswith("4"):
            return "Mobile (04x)", "Australia"
        if national.startswith(("1800", "1300")):
            return "Toll-free / local-rate", "Australia"
        return "Fixed / other", "Australia"
    if code == "49":
        if national.startswith(("15", "16", "17")):
            return "Mobile (015x/016x/017x)", "Germany"
        if national.startswith("800"):
            return "Toll-free (0800)", "Germany"
        return "Fixed / other", "Germany"
    return "Unknown (range table not encoded for this country)", None

def phone(num):
    raw = str(num).strip()
    section("Phone OSINT — " + raw)
    warn("Offline numbering-plan analysis plus public lookup links. Prefix carrier/region is the original allocation; number portability (MNP) can change it.")
    digits = re.sub(r"\D", "", raw)
    ext = None
    m = re.search(r"(?:ext\.?|x|extension)\s*(\d{1,6})\s*$", raw, re.I)
    if m:
        ext = m.group(1)
        digits = re.sub(r"\D", "", raw[:m.start()])
    assumed = None
    if digits.startswith("00"):
        digits = digits[2:]
    elif raw.startswith("+"):
        pass
    elif digits.startswith("0") and len(digits) == 11:
        digits = "92" + digits[1:]
        assumed = "Assumed Pakistan local format 0xxxxxxxxxx"
    elif len(digits) == 10 and digits.startswith("3"):
        digits = "92" + digits
        assumed = "Assumed Pakistan mobile without trunk 0"
    code = None
    for ln in (4, 3, 2, 1):
        if digits[:ln] in COUNTRIES:
            code = digits[:ln]
            break
    if not code:
        bad("Unknown country code — use full international format, e.g. +923001234567")
        return {"input": raw, "valid": False, "errors": ["unknown country code"]}
    meta = COUNTRIES[code]
    national = digits[len(code):]
    length_ok = meta["min"] <= len(national) <= meta["max"]
    possible = 7 <= len(digits) <= 15
    if len(code) == 4:
        line_type, region = "Fixed or mobile (NANP)", meta["name"]
    else:
        line_type, region = _line_type(code, national)
    grouped = _group_national(code, national)
    e164 = "+" + digits
    international = "+" + code + " " + grouped
    trunk = meta["trunk"]
    if code == "1" or trunk == "-":
        national_fmt = grouped
    elif trunk == "1":
        national_fmt = "1 " + grouped
    else:
        national_fmt = trunk + grouped
    rfc3966 = "tel:" + e164 + (f";ext={ext}" if ext else "")
    variants = []
    for v in (e164, international, national_fmt, digits, grouped, national, trunk + national if trunk != "-" else national, f"+{code}-{national}", f"00{digits}", f"({code}) {national}"):
        if v and v not in variants:
            variants.append(v)
    result = {"input": raw, "valid": bool(length_ok and possible), "possible_e164_length": possible, "country": meta["name"], "country_code": "+" + code, "national_number": national, "e164": e164, "international": international, "national_format": national_fmt, "rfc3966": rfc3966, "extension": ext, "line_type": line_type, "region_hint": region, "capital": meta["capital"], "timezones": meta["timezones"], "trunk_prefix": trunk, "expected_national_length": f"{meta['min']}-{meta['max']}" if meta["min"] != meta["max"] else str(meta["min"]), "variants": variants, "assumption": assumed, "carrier_hint": PK_CARRIERS.get(national[:3]) if code == "92" and national.startswith("3") else None}
    rows = [("Country", meta["name"]), ("Capital", meta["capital"]), ("Country code", "+" + code), ("National number", national), ("E.164", e164), ("International", international), ("National format", national_fmt), ("RFC 3966", rfc3966), ("Extension", ext), ("Length check", f"valid ({len(national)} digits, expected {result['expected_national_length']})" if length_ok else f"WARNING: {len(national)} digits, expected {result['expected_national_length']}"), ("E.164 possible", "yes (7-15 digits total)" if possible else "no"), ("Line type heuristic", line_type), ("Region / carrier hint", region), ("Timezone(s)", meta["timezones"]), ("Trunk prefix", trunk), ("Assumption", assumed)]
    panel("Number analysis", rows)
    if code == "92" and national.startswith("3"):
        warn("MNP warning: Pakistani numbers port between Jazz/Zong/Ufone/Telenor — prefix shows original carrier only, current carrier may differ.")
    if code == "91":
        warn("MNP warning: Indian numbers port between carriers/circles — prefix circle/carrier is a rough original-allocation hint only.")
    if code == "1":
        info("NANP note: area code shows original rate centre; VoIP/ported numbers may be anywhere.")
    q = urllib.parse.quote(e164)
    qv = urllib.parse.quote('"' + e164 + '" OR "' + national_fmt + '" OR "' + digits + '"')
    links = {}
    links["WhatsApp"] = "https://wa.me/" + digits
    links["Telegram"] = "https://t" + ".me/+" + digits
    links["Signal"] = "https://signal" + ".me/#p/" + e164
    links["Viber"] = "viber://chat?number=" + urllib.parse.quote(e164)
    links["Truecaller"] = "https://www.truecaller.com/search/" + code + "/" + national
    links["Sync.me"] = "https://sync" + ".me/search/?number=" + q
    links["WhoCallsMe"] = "https://whocallsme.com/Phone-Number.aspx/" + digits
    links["Should I Answer"] = "https://www.shouldianswer.com/phone-number/" + digits
    links["Google exact variants"] = "https://www.google.com/search?q=" + qv
    links["Bing exact variants"] = "https://www.bing.com/search?q=" + qv
    links["DuckDuckGo exact variants"] = "https://duckduckgo.com/?q=" + qv
    links["Google spam check"] = "https://www.google.com/search?q=" + urllib.parse.quote(f'"{e164}" OR "{national}" spam OR scam OR fraud')
    links["Facebook search"] = "https://www.facebook.com/search/top?q=" + q
    links["LinkedIn search"] = "https://www.linkedin.com/search/results/all/?keywords=" + q
    result["links"] = links
    panel("Messaging + lookup links", list(links.items()))
    panel("Search format variants (try each quoted)", [(f"Variant {i + 1}", v) for i, v in enumerate(variants)])
    dork_rows = []
    for label, query in [("Exact E.164", f'"{e164}"'), ("National format", f'"{national_fmt}"'), ("Digits only", f'"{digits}"'), ("With profile words", f'"{national}" (profile OR contact OR whatsapp)'), ("Documents", f'"{national}" (filetype:pdf OR filetype:xlsx OR filetype:csv)'), ("Social", f'"{national}" (site:facebook.com OR site:instagram.com OR site:linkedin.com OR site:x.com)'), ("Classifieds/jobs", f'"{national}" (site:olx.com.pk OR site:indeed.com OR site:rozee.pk)')]:
        dork_rows.append((label, "https://www.google.com/search?q=" + urllib.parse.quote(query)))
    result["search_dorks"] = dict(dork_rows)
    panel("Phone search dorks", dork_rows)
    if result["valid"]:
        ok(f"Valid-looking {meta['name']} number: {international} — {line_type}")
    else:
        warn("Number length does not match the numbering plan; links still generated for manual checking")
    return result

def _clean_text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def _bing_rss(query, limit=6):
    url = "https://www.bing.com/search?format=rss&count=10&q=" + urllib.parse.quote(query)
    s, body, h, u = fetch(url, timeout=9, headers={"Accept": "application/rss+xml, text/xml"})
    results = []
    if s != 200 or not body:
        return s, results
    try:
        root = ET.fromstring(body)
        for item in root.iter("item"):
            title = _clean_text(item.findtext("title") or "")
            link = (item.findtext("link") or "").strip()
            desc = _clean_text(item.findtext("description") or "")
            if title and link:
                results.append({"title": title, "link": link, "snippet": desc[:240]})
            if len(results) >= limit:
                break
    except Exception:
        for block in re.findall(r"<item>(.*?)</item>", body, re.S)[:limit]:
            def grab(tag, block=block):
                m = re.search(rf"<{tag}>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</{tag}>", block, re.S)
                return _clean_text(m.group(1)) if m else ""
            if grab("title"):
                results.append({"title": grab("title"), "link": grab("link"), "snippet": grab("description")[:240]})
    return s, results

def _ddg_html(query, limit=6):
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    s, body, h, u = fetch(url, timeout=9)
    results = []
    if s != 200 or not body:
        return s, results
    anchors = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', body, re.S)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', body, re.S)
    for i, (link, title) in enumerate(anchors[:limit]):
        link = html.unescape(link)
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
        if "uddg" in qs:
            link = qs["uddg"][0]
        results.append({"title": _clean_text(title), "link": link, "snippet": _clean_text(snippets[i])[:240] if i < len(snippets) else ""})
    return s, results

def _username_guesses(name):
    parts = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in re.split(r"[\s\-_]+", name) if p]
    parts = [p for p in parts if p]
    guesses = []
    if parts:
        first, last = parts[0], parts[-1]
        for c in ["".join(parts), ".".join(parts), "_".join(parts), first + last, last + first, first + "." + last, first + "_" + last, first[0] + last, first + last[0], "mr" + "".join(parts), "the" + "".join(parts), "".join(parts) + "official"]:
            if c and c not in guesses:
                guesses.append(c)
    return guesses

def person(name):
    raw = str(name).strip()
    city = None
    if "," in raw:
        left, right = [x.strip() for x in raw.split(",", 1)]
        if left and right and len(right.split()) <= 4:
            raw, city = left, right
    section("Person OSINT — " + raw + (f" ({city})" if city else ""))
    warn("Public sources only. Same name is not same person — confirm with at least two independent identifiers (city, employer, photo, linked account).")
    result = {"name": raw, "city_hint": city, "errors": [], "wikipedia": [], "bing": {}, "duckduckgo_html": [], "github_users": [], "keybase": []}
    try:
        s, d = jget("https://en.wikipedia.org/w/api.php?action=opensearch&limit=6&namespace=0&format=json&search=" + urllib.parse.quote(raw), timeout=8)
        if isinstance(d, list) and len(d) >= 4 and d[1]:
            for title, desc, url in zip(d[1], d[2], d[3]):
                result["wikipedia"].append({"title": title, "description": desc, "url": url})
            panel("Wikipedia matches", [(w["title"], (w["description"][:110] + "  " if w["description"] else "") + w["url"]) for w in result["wikipedia"]])
            try:
                title_q = urllib.parse.quote(result["wikipedia"][0]["title"].replace(" ", "_"))
                s2, summary = jget("https://en.wikipedia.org/api/rest_v1/page/summary/" + title_q, timeout=8)
                if isinstance(summary, dict) and summary.get("extract"):
                    result["wikipedia_summary"] = {"title": summary.get("title"), "description": summary.get("description"), "extract": summary["extract"][:900], "url": ((summary.get("content_urls") or {}).get("desktop") or {}).get("page")}
                    panel("Wikipedia summary — " + str(summary.get("title")), [("Description", summary.get("description")), ("Extract", summary["extract"][:650]), ("URL", result["wikipedia_summary"]["url"])])
            except Exception as e:
                result["errors"].append(f"Wikipedia summary: {e}")
        else:
            info("No Wikipedia opensearch matches (normal for private individuals)")
    except Exception as e:
        result["errors"].append(f"Wikipedia: {e}")
    try:
        s, d = jget("https://api.duckduckgo.com/?format=json&no_html=1&skip_disambig=1&q=" + urllib.parse.quote(raw), timeout=8)
        if isinstance(d, dict):
            if d.get("AbstractText"):
                result["duckduckgo_abstract"] = {"text": d["AbstractText"][:700], "source": d.get("AbstractSource"), "url": d.get("AbstractURL"), "heading": d.get("Heading")}
                panel("DuckDuckGo instant answer", [("Heading", d.get("Heading")), ("Abstract", d["AbstractText"][:550]), ("Source", f"{d.get('AbstractSource')} {d.get('AbstractURL') or ''}")])
            topics = []
            for t in d.get("RelatedTopics") or []:
                if isinstance(t, dict) and t.get("Text"):
                    topics.append({"text": t["Text"][:200], "url": t.get("FirstURL")})
                elif isinstance(t, dict):
                    for sub in t.get("Topics") or []:
                        if sub.get("Text"):
                            topics.append({"text": sub["Text"][:200], "url": sub.get("FirstURL")})
            if topics:
                result["related_topics"] = topics[:8]
                panel("Related topics", [(f"Topic {i + 1}", t["text"] + "  " + str(t["url"] or "")) for i, t in enumerate(topics[:6])])
            if not d.get("AbstractText"):
                info("DuckDuckGo instant answer: no abstract for this name")
    except Exception as e:
        result["errors"].append(f"DuckDuckGo instant: {e}")
    variants = [raw, f'"{raw}" linkedin', f'"{raw}" github', f'"{raw}" biography OR profile OR about']
    if city:
        variants.insert(1, f'"{raw}" {city}')
        variants.append(f'"{raw}" {city} linkedin OR university OR company')
    else:
        variants.append(f'"{raw}" email OR contact')
    for query in variants[:5]:
        try:
            s, rows = _bing_rss(query, limit=5 if query == raw else 3)
            result["bing"][query] = rows
            if rows:
                print("\n  " + col("Bing RSS — " + query, "cyan"))
                table(["Title", "Link"], [[r["title"][:52], r["link"][:72]] for r in rows])
                for r in rows[:3]:
                    if r["snippet"]:
                        print("    " + col(r["title"][:44] + ":", "grey") + " " + r["snippet"][:170])
            else:
                warn(f"Bing RSS returned no parsed results for {query!r} (HTTP {s})")
        except Exception as e:
            result["errors"].append(f"Bing RSS {query}: {e}")
    try:
        s, rows = _ddg_html(f'"{raw}"', limit=6)
        result["duckduckgo_html"] = rows
        if rows:
            print("\n  " + col("DuckDuckGo HTML results", "cyan"))
            table(["Title", "Link"], [[r["title"][:52], r["link"][:72]] for r in rows])
        elif s in (202, 403, 429):
            warn(f"DuckDuckGo HTML blocked/rate-limited (HTTP {s}) — instant answer and Bing above still apply; retry later")
        else:
            info(f"DuckDuckGo HTML: no parsed results (HTTP {s})")
    except Exception as e:
        result["errors"].append(f"DuckDuckGo HTML: {e}")
    try:
        gh_q = urllib.parse.quote(raw + " in:name")
        s, d = jget("https://api.github.com/search/users?per_page=8&q=" + gh_q, timeout=8, headers={"Accept": "application/vnd.github+json"})
        items = (d or {}).get("items") if isinstance(d, dict) else None
        if isinstance(items, list) and items:
            result["github_users"] = [{"login": x.get("login"), "url": x.get("html_url"), "type": x.get("type"), "score": x.get("score")} for x in items]
            print("\n  " + col("GitHub user search (name match)", "cyan"))
            table(["Login", "Type", "URL"], [[str(x["login"]), str(x["type"]), str(x["url"])] for x in result["github_users"]])
        else:
            info(f"GitHub user search: no name matches (HTTP {s})")
    except Exception as e:
        result["errors"].append(f"GitHub search: {e}")
    result["username_guesses"] = _username_guesses(raw)
    try:
        lookup_names = ",".join(result["username_guesses"][:4])
        s, d = jget("https://keybase.io/_/api/1.0/user/lookup.json?usernames=" + urllib.parse.quote(lookup_names), timeout=7)
        them = (d or {}).get("them") if isinstance(d, dict) else None
        if isinstance(them, list) and any(them):
            for entry in them:
                if not isinstance(entry, dict):
                    continue
                username = ((entry.get("basics") or {}).get("username"))
                full = ((entry.get("profile") or {}).get("full_name"))
                if username:
                    result["keybase"].append({"username": username, "full_name": full, "url": "https://keybase.io/" + str(username)})
            if result["keybase"]:
                panel("Keybase matches (guessed usernames)", [(str(k["username"]), f"{k['full_name'] or ''} {k['url'] or ''}") for k in result["keybase"]])
            else:
                info(f"Keybase lookup: no matches for guessed usernames (HTTP {s})")
        else:
            info(f"Keybase lookup: no matches for guessed usernames (HTTP {s})")
    except Exception as e:
        result["errors"].append(f"Keybase: {e}")
    q = urllib.parse.quote('"' + raw + '"')
    plain = urllib.parse.quote(raw)
    social = {}
    social["Professional"] = [("LinkedIn people", f"https://www.linkedin.com/search/results/people/?keywords={plain}"), ("Google LinkedIn", f"https://www.google.com/search?q=site:linkedin.com/in+{q}"), ("Crunchbase", f"https://www.crunchbase.com/textsearch?q={plain}"), ("Wellfound", f"https://wellfound.com/search?q={plain}")]
    social["Social"] = [("Facebook", f"https://www.facebook.com/search/people/?q={plain}"), ("Instagram via Google", f"https://www.google.com/search?q=site:instagram.com+{q}"), ("X / Twitter", f"https://x.com/search?q={plain}&f=user"), ("TikTok", f"https://www.tiktok.com/search/user?q={plain}"), ("YouTube", f"https://www.youtube.com/results?search_query={plain}")]
    social["Developer"] = [("GitHub users", f"https://github.com/search?q={plain}&type=users"), ("GitLab", f"https://gitlab.com/search?search={plain}"), ("Stack Overflow", f"https://stackoverflow.com/search?q={plain}"), ("Keybase", f"https://keybase.io/search?q={plain}")]
    social["Academic"] = [("Google Scholar", f"https://scholar.google.com/scholar?q={q}"), ("ORCID", f"https://orcid.org/orcid-search/search?searchQuery={plain}"), ("ResearchGate via Google", f"https://www.google.com/search?q=site:researchgate.net+{q}")]
    social["General web"] = [("Google exact", f"https://www.google.com/search?q={q}"), ("Bing exact", f"https://www.bing.com/search?q={q}"), ("DuckDuckGo exact", f"https://duckduckgo.com/?q={q}"), ("Google images", f"https://www.google.com/search?tbm=isch&q={q}"), ("Google news", f"https://www.google.com/search?tbm=nws&q={q}")]
    result["social_search_links"] = {cat: dict(rows) for cat, rows in social.items()}
    for cat, rows in social.items():
        panel("Search links — " + cat, rows)
    panel("Possible usernames derived from name", [(f"Guess {i + 1}", g) for i, g in enumerate(result.get("username_guesses") or [])])
    notes = ["Confidence is LOW from name alone: common names collide across countries and platforms.", "Raise confidence only when two or more independent signals agree (city + employer/university, photo reuse, linked accounts, same username + same bio).", "Wikipedia/Bing presence suggests a public figure; absence is normal for private people and proves nothing.", "Username guesses are hypotheses for the username module, not findings."]
    if city:
        notes.append(f"City hint '{city}' was used to narrow Bing variants; verify it independently.")
    result["confidence_notes"] = notes
    panel("Confidence notes", [(f"Note {i + 1}", n) for i, n in enumerate(notes)])
    for err in result["errors"]:
        warn("Source note: " + str(err))
    total_hits = len(result["wikipedia"]) + sum(len(v) for v in result["bing"].values()) + len(result["duckduckgo_html"]) + len(result["github_users"])
    result["total_parsed_results"] = total_hits
    ok(f"Person search complete: {total_hits} parsed public results across Wikipedia/Bing/DDG/GitHub")
    return result

DORK_LIBRARY = {}
DORK_LIBRARY["identity"] = [("Exact phrase", '"{q}"'), ("LinkedIn profiles", 'site:linkedin.com/in "{q}"'), ("Facebook profiles", 'site:facebook.com "{q}"'), ("Instagram profiles", 'site:instagram.com "{q}"'), ("X profiles", '(site:x.com OR site:twitter.com) "{q}"'), ("GitHub users", 'site:github.com "{q}"'), ("YouTube channels", 'site:youtube.com "{q}"'), ("About / bio pages", '"{q}" (about OR biography OR profile OR resume OR CV)'), ("People directories", '"{q}" (site:whitepages.com OR site:truepeoplesearch.com OR site:spokeo.com)'), ("Username mentions", '"{q}" (username OR handle)')]
DORK_LIBRARY["files"] = [("PDF documents", 'site:{d} filetype:pdf'), ("Office documents", 'site:{d} (filetype:doc OR filetype:docx OR filetype:xls OR filetype:xlsx OR filetype:pptx)'), ("Spreadsheets", '"{q}" (filetype:xlsx OR filetype:csv OR filetype:ods)'), ("Presentations", '"{q}" (filetype:ppt OR filetype:pptx OR filetype:key)'), ("Text / log files", 'site:{d} (filetype:txt OR filetype:log)'), ("Archives", 'site:{d} (filetype:zip OR filetype:tar OR filetype:gz OR filetype:rar OR filetype:7z)'), ("Backup files", 'site:{d} (filetype:bak OR filetype:backup OR filetype:old OR filetype:orig)'), ("SQL dumps", 'site:{d} (filetype:sql OR "dump" filetype:txt)'), ("JSON / XML data", 'site:{d} (filetype:json OR filetype:xml)'), ("Confidential marked docs", '"{q}" ("confidential" OR "internal use only" OR "do not distribute") filetype:pdf')]
DORK_LIBRARY["directories"] = [("Index of listings", 'intitle:"index of" "{q}"'), ("Parent directory", 'intitle:"index of" "parent directory" site:{d}'), ("Index of backup", 'intitle:"index of" (backup OR backups OR bak) site:{d}'), ("Index of uploads", 'intitle:"index of" (uploads OR upload OR files) site:{d}'), ("Index of private", 'intitle:"index of" (private OR secret OR hidden) "{q}"'), ("Apache directory listing", '"Index of /" "Apache" site:{d}'), ("Nginx autoindex", 'intitle:"index of" "nginx" site:{d}'), ("FTP-style listing", 'inurl:ftp intitle:"index of" "{q}"'), ("Directory of documents", 'intitle:"index of" (pdf OR docx OR xlsx) site:{d}'), ("Open directory media", 'intitle:"index of" (mp4 OR mp3 OR jpg) site:{d}')]
DORK_LIBRARY["login"] = [("Login pages", 'site:{d} (inurl:login OR inurl:signin OR inurl:sign-in)'), ("Admin panels", 'site:{d} (inurl:admin OR inurl:administrator OR inurl:wp-admin)'), ("Admin login titles", 'site:{d} intitle:"admin login" OR intitle:"administrator login"'), ("Dashboard pages", 'site:{d} (inurl:dashboard OR inurl:panel OR inurl:console)'), ("phpMyAdmin", 'site:{d} (inurl:phpmyadmin OR intitle:"phpMyAdmin")'), ("cPanel / webmail", 'site:{d} (inurl:cpanel OR inurl:webmail OR inurl:roundcube)'), ("VPN / remote access", 'site:{d} (inurl:vpn OR inurl:remote OR inurl:citrix OR inurl:fortinet)'), ("SSO / SAML endpoints", 'site:{d} (inurl:sso OR inurl:saml OR inurl:oauth OR inurl:openid)'), ("Password reset pages", 'site:{d} (inurl:"forgot-password" OR inurl:"reset-password")'), ("Default credential pages", '"{q}" ("default password" OR "default credentials")')]
DORK_LIBRARY["secrets"] = [("Env files", 'site:{d} filetype:env OR inurl:.env'), ("Config files", 'site:{d} (filetype:config OR filetype:conf OR filetype:ini OR filetype:cfg)'), ("Password mentions", '"{q}" ("password" OR "passwd" OR "credentials")'), ("API key mentions", '"{q}" ("api_key" OR "apikey" OR "api-key" OR "access_token")'), ("AWS key pattern mentions", '"{q}" ("AKIA" OR "aws_secret_access_key")'), ("Private key mentions", '"{q}" ("BEGIN RSA PRIVATE KEY" OR "BEGIN OPENSSH PRIVATE KEY")'), ("Database credentials", '"{q}" ("db_password" OR "database password" OR "mysql_connect")'), ("Git folders exposed", 'site:{d} inurl:.git OR intitle:"index of" ".git"'), ("WP config mentions", '"{q}" ("wp-config.php" OR "DB_PASSWORD")'), ("Secret / token files", 'site:{d} (inurl:secret OR inurl:token OR inurl:credentials)')]
DORK_LIBRARY["cameras"] = [("IP camera viewers", '"{q}" (intitle:"webcam" OR intitle:"IP camera" OR inurl:view/view.shtml)'), ("Axis cameras", 'intitle:"axis" "video server" "{q}"'), ("Hikvision interfaces", 'intitle:"Hikvision" "{q}"'), ("DVR / NVR logins", '(intitle:"DVR" OR intitle:"NVR" OR intitle:"network video recorder") "{q}"'), ("Webcam software", '(intitle:"webcamXP" OR intitle:"yawcam") "{q}"'), ("Printer interfaces", '(intitle:"printer" OR inurl:hp/device) "{q}"'), ("Router admin", '(intitle:"router" OR intitle:"gateway") "login" "{q}"'), ("SCADA / ICS mentions", '"{q}" (scada OR modbus OR "control system") intitle:login'), ("IoT dashboards", 'site:{d} (inurl:iot OR inurl:device OR inurl:sensor)'), ("Live view pages", 'inurl:"live/view" OR inurl:"video.cgi" "{q}"')]
DORK_LIBRARY["code"] = [("GitHub code mentions", 'site:github.com "{q}"'), ("GitHub secrets pattern", 'site:github.com "{q}" (password OR secret OR token OR api_key)'), ("GitLab mentions", 'site:gitlab.com "{q}"'), ("Pastebin mentions", 'site:pastebin.com "{q}"'), ("Paste sites", '"{q}" (site:paste.ee OR site:dpaste.com OR site:gist.github.com)'), ("Code search engines", '"{q}" (site:grep.app OR site:searchcode.com OR site:publicwww.com)'), ("Stack Overflow mentions", 'site:stackoverflow.com "{q}"'), ("Leaked source mentions", '"{q}" ("source code" OR "leaked" OR "dump") (github OR pastebin)'), ("CI config mentions", '"{q}" (".travis.yml" OR "jenkinsfile" OR ".github/workflows")'), ("Docker mentions", '"{q}" ("docker-compose" OR "Dockerfile") (password OR secret OR environment)')]
DORK_LIBRARY["contact"] = [("Email addresses", '"{q}" ("@gmail.com" OR "@outlook.com" OR "@yahoo.com")'), ("Domain emails", '"@{d}" email OR contact'), ("Contact pages", 'site:{d} (inurl:contact OR intitle:contact)'), ("Phone mentions", '"{q}" ("phone" OR "mobile" OR "whatsapp" OR "call us")'), ("WhatsApp links", '"{q}" ("wa.me" OR "api.whatsapp.com")'), ("Telegram links", '"{q}" ("t' + '.me/" OR "telegram")'), ("Address mentions", '"{q}" ("address" OR "street" OR "road" OR "office")'), ("Support / helpdesk", 'site:{d} (inurl:support OR inurl:helpdesk OR inurl:ticket)'), ("Team / staff pages", 'site:{d} (inurl:team OR inurl:staff OR inurl:people OR inurl:about)'), ("Email pattern pages", '"{q}" ("firstname.lastname" OR "first.last" OR "email format")')]
DORK_LIBRARY["domain"] = [("Subdomains indexed", 'site:{d} -www'), ("Staging / dev hosts", 'site:{d} (inurl:staging OR inurl:dev OR inurl:test OR inurl:qa OR inurl:uat)'), ("API endpoints", 'site:{d} (inurl:api OR inurl:/v1/ OR inurl:/v2/)'), ("Swagger / OpenAPI", 'site:{d} (inurl:swagger OR inurl:openapi OR intitle:"Swagger UI")'), ("GraphQL endpoints", 'site:{d} (inurl:graphql OR inurl:graphiql)'), ("Old / legacy pages", 'site:{d} (inurl:old OR inurl:legacy OR inurl:archive OR inurl:backup)'), ("Error pages", 'site:{d} (intitle:"error" OR "stack trace" OR "exception" OR "SQL syntax")'), ("Server status", 'site:{d} (inurl:server-status OR inurl:phpinfo OR intitle:"phpinfo()")'), ("Robots / sitemap", 'site:{d} (inurl:robots.txt OR inurl:sitemap.xml)'), ("URL parameters", 'site:{d} inurl:?id= OR inurl:?page= OR inurl:?file= OR inurl:?redirect=')]
DORK_LIBRARY["academic"] = [("Scholar papers", '"{q}" filetype:pdf "abstract"'), ("University pages", '"{q}" (site:edu OR site:ac.uk OR site:edu.pk)'), ("Thesis / dissertation", '"{q}" (thesis OR dissertation) filetype:pdf'), ("Research profiles", '"{q}" (site:researchgate.net OR site:academia.edu OR site:orcid.org)'), ("Conference papers", '"{q}" (conference OR proceedings OR symposium) filetype:pdf'), ("Lecture slides", '"{q}" (lecture OR slides) (filetype:pptx OR filetype:pdf)'), ("Course pages", '"{q}" (course OR syllabus OR curriculum)'), ("Student lists", '"{q}" (students OR "roll number" OR "merit list") filetype:pdf'), ("Results / gazette", '"{q}" (result OR gazette OR "date sheet") filetype:pdf'), ("Library records", '"{q}" (site:worldcat.org OR site:archive.org)')]
DORK_LIBRARY["images"] = [("Image search exact", '"{q}" photo'), ("Profile photos", '"{q}" (profile photo OR avatar OR headshot)'), ("Image files on domain", 'site:{d} (filetype:jpg OR filetype:png OR filetype:webp)'), ("Screenshots", '"{q}" (screenshot OR "screen shot")'), ("ID / document images", '"{q}" (id card OR passport OR license OR certificate) image'), ("EXIF / camera mentions", '"{q}" (exif OR geotag OR "gps coordinates")'), ("Photo sites", '"{q}" (site:flickr.com OR site:500px.com OR site:unsplash.com)'), ("Wallpaper / media", '"{q}" (wallpaper OR poster OR banner) filetype:jpg'), ("People photos", '"{q}" (photo OR picture OR portrait) -stock'), ("Reverse image candidates", '"{q}" (site:pinterest.com OR site:instagram.com OR site:facebook.com) photo')]
DORK_LIBRARY["breaches"] = [("Breach mentions", '"{q}" (breach OR leaked OR "data leak" OR compromised)'), ("Have I Been Pwned mentions", '"{q}" site:haveibeenpwned.com'), ("Combo list mentions", '"{q}" ("combo list" OR "combolist")'), ("Leak forum mentions", '"{q}" (breachforums OR nulled OR cracked) leak'), ("Ransomware leak mentions", '"{q}" (ransomware OR "leak site" OR extortion)'), ("Credential dump mentions", '"{q}" ("credential dump" OR "password dump" OR "hash dump")'), ("Dark web mentions news", '"{q}" ("dark web" OR "darknet") news'), ("Defacement mentions", '"{q}" (defaced OR "hacked by")'), ("Vulnerability disclosures", '"{q}" (CVE OR vulnerability OR exploit)'), ("Security advisories", '"{q}" (advisory OR "security update" OR patch) site:{d}')]
DORK_LIBRARY["cloud"] = [("S3 buckets", '"{q}" (site:s3.amazonaws.com OR ".s3.amazonaws.com")'), ("Azure blobs", '"{q}" (site:blob.core.windows.net OR ".blob.core.windows.net")'), ("Google storage", '"{q}" (site:storage.googleapis.com OR "storage.googleapis.com")'), ("Firebase databases", '"{q}" (site:firebaseio.com OR ".firebaseio.com" OR firestore)'), ("DigitalOcean spaces", '"{q}" (".digitaloceanspaces.com" OR site:digitaloceanspaces.com)'), ("CloudFront / CDN", '"{q}" (".cloudfront.net" OR ".azureedge.net")'), ("Heroku / Netlify / Vercel", '"{q}" (site:herokuapp.com OR site:netlify.app OR site:vercel.app)'), ("GitHub Pages", '"{q}" site:github.io'), ("Public bucket listings", '"{q}" ("ListBucketResult" OR "NoSuchBucket" OR "AccessDenied")'), ("Cloud backup mentions", '"{q}" (backup OR snapshot) (s3 OR azure OR gcs OR bucket)')]
DORK_LIBRARY["wordpress"] = [("WP admin / login", 'site:{d} (inurl:wp-admin OR inurl:wp-login.php)'), ("WP content uploads", 'site:{d} inurl:wp-content/uploads'), ("WP plugins indexed", 'site:{d} inurl:wp-content/plugins'), ("WP users API", 'site:{d} inurl:wp-json/wp/v2/users'), ("WP config backup", 'site:{d} (inurl:wp-config.php.bak OR inurl:wp-config.old)'), ("WP debug log", 'site:{d} inurl:wp-content/debug.log'), ("XML-RPC endpoint", 'site:{d} inurl:xmlrpc.php'), ("WP author archives", 'site:{d} inurl:author/'), ("WP readme / version", 'site:{d} (inurl:readme.html OR "powered by WordPress")'), ("WP backup plugins", 'site:{d} (inurl:backup OR inurl:updraft OR inurl:duplicator) wp-content')]
DORK_LIBRARY["databases"] = [("phpMyAdmin panels", '"{q}" (intitle:"phpMyAdmin" OR inurl:phpmyadmin)'), ("Adminer panels", '"{q}" (intitle:"Adminer" OR inurl:adminer.php)'), ("MongoDB mentions", '"{q}" (mongodb OR "27017")'), ("Elasticsearch mentions", '"{q}" (elasticsearch OR kibana OR "9200")'), ("Redis mentions", '"{q}" (redis OR "6379") password'), ("MySQL error pages", 'site:{d} ("mysql_fetch" OR "You have an error in your SQL syntax")'), ("Database files", 'site:{d} (filetype:sql OR filetype:db OR filetype:sqlite OR filetype:mdb)'), ("DB admin login", '"{q}" ("database login" OR "db admin" OR "sql server login")'), ("Connection strings", '"{q}" ("connection string" OR "Data Source=")'), ("Open database reports", '"{q}" ("open database" OR "unsecured database" OR "exposed database")')]
DORK_ALIASES = {"social": "identity", "people": "identity", "docs": "files", "documents": "files", "directory": "directories", "admin": "login", "config": "secrets", "iot": "cameras", "leaks": "code", "email": "contact", "phone": "contact", "recon": "domain", "education": "academic", "image": "images", "breach": "breaches", "storage": "cloud", "wp": "wordpress", "db": "databases", "database": "databases"}

def _detect_target(query):
    q = str(query).strip()
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", q):
        return "email", q, q.split("@", 1)[1].lower()
    cleaned = re.sub(r"^https?://", "", q, flags=re.I).split("/")[0].strip().lower()
    if re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", cleaned):
        return "domain", cleaned, cleaned
    if re.fullmatch(r"\+?[\d\s\-()]{7,18}", q) and sum(c.isdigit() for c in q) >= 7:
        return "phone", q, q
    if " " in q and len(q.split()) <= 5 and all(re.fullmatch(r"[A-Za-z.'-]+", w) for w in q.split()):
        return "name", q, q
    return "keyword", q, q

def dorks(query, cat=None):
    kind, target, domain = _detect_target(query)
    section(f"Dork builder — {target} ({kind})")
    warn("Authorized research only: use these queries on targets you own or have permission to assess, and on public information about yourself/your organisation. Do not use them to access private data.")
    selected = list(DORK_LIBRARY.keys())
    if cat:
        wanted = DORK_ALIASES.get(str(cat).strip().lower(), str(cat).strip().lower())
        selected = [c for c in DORK_LIBRARY if wanted in c or c in wanted]
        if not selected:
            bad(f"Unknown category {cat!r}. Available: " + ", ".join(DORK_LIBRARY.keys()))
            return {"query": target, "kind": kind, "category": cat, "count": 0, "dorks": []}
    total_templates = sum(len(v) for v in DORK_LIBRARY.values())
    info(f"Library: {total_templates} templates in {len(DORK_LIBRARY)} categories; showing {sum(len(DORK_LIBRARY[c]) for c in selected)}" + (f" for category {cat}" if cat else ""))
    if kind == "domain":
        info("Domain target: site: operators point at the domain; quoted queries use the domain too.")
    elif kind == "email":
        info(f"Email target: quoted queries use the address; site: operators point at {domain}.")
    else:
        info("Name/keyword target: site:domain templates are rewritten as quoted-phrase searches.")
    out = []
    for category in selected:
        print("\n  " + col(f"[{category}] {len(DORK_LIBRARY[category])} dorks", "cyan"))
        for label, template in DORK_LIBRARY[category]:
            rendered_template = template
            if kind not in ("domain", "email"):
                rendered_template = rendered_template.replace("site:{d}", '"{q}"').replace('"@{d}"', '"{q}"').replace("{d}", "{q}")
            rendered = rendered_template.format(q=target, d=domain)
            enc = urllib.parse.quote(rendered)
            urls = {"google": "https://www.google.com/search?q=" + enc, "bing": "https://www.bing.com/search?q=" + enc, "duckduckgo": "https://duckduckgo.com/?q=" + enc}
            out.append({"category": category, "label": label, "query": rendered, "urls": urls})
            print(f"    {col(label, 'white')}: {rendered}")
            print(f"      {col('Google', 'grey')} {urls['google']}")
            print(f"      {col('Bing  ', 'grey')} {urls['bing']}")
            print(f"      {col('DDG   ', 'grey')} {urls['duckduckgo']}")
    ok(f"Dorks generated: {len(out)} shown / {total_templates} total templates across {len(DORK_LIBRARY)} categories")
    return {"query": target, "kind": kind, "domain": domain if kind in ("domain", "email") else None, "category": cat, "count": len(out), "total_templates": total_templates, "categories": selected, "dorks": out}
