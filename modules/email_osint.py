import re, urllib.parse, hashlib, datetime
from concurrent.futures import ThreadPoolExecutor
from .net import jget, fetch, gh_headers, doh
from .ui import *
from . import profiles
DISPOSABLE = {"mailinator.com","tempmail.com","10minutemail.com","guerrillamail.com","yopmail.com","throwaway.email","getnada.com","temp-mail.org","fakeinbox.com","sharklasers.com","trashmail.com","dispostable.com","maildrop.cc","mintemail.com","mohmal.com","emailondeck.com","tempr.email","discard.email","spamgourmet.com","mytemp.email","tempail.com","burnermail.io","anonaddy.me","simplelogin.co","duck.com","relay.firefox.com","33mail.com","spam4.me","grr.la","pokemail.net","tempinbox.com","mailnesia.com","inboxkitten.com","moakt.com","luxusmail.org","tmpmail.org","tmpmail.net","tmpeml.com","emltmp.com","mailcatch.com","mailexpire.com","tempemail.co","crazymailing.com","armyspy.com","cuvox.de","dayrep.com","einrot.com","fleckens.hu","gustr.com","jourrapide.com","rhyta.com","superrito.com","teleworm.us","yopmail.fr","cool.fr.nf","jetable.fr.nf","nospam.ze.tc","nomail.xl.cx","mega.zik.dj","speed.1s.fr","courriel.fr.nf","moncourrier.fr.nf","monemail.fr.nf","monmail.fr.nf","sharklasers.com","guerrillamailblock.com","spam4.me","bccto.me","chacuo.net","dispostable.com","emkei.cz","fakeinbox.com","filzmail.com","getairmail.com","hidemail.de","incognitomail.org","kasmail.com","mailbidon.com","mailcatch.com","mailforspam.com","mailinater.com","mailinator2.com","mailinator.net","mailme.lv","mailmetrash.com","mailnull.com","mailshell.com","mailtemp.info","mailtothis.com","mailzilla.com","messagebeamer.de","mt2009.com","mytrashmail.com","nobulk.com","noclickemail.com","nogmailspam.info","nomail2me.com","nospamfor.us","nowmymail.com","odaymail.com","oneoffemail.com","pookmail.com","proxymail.eu","rcpt.at","recode.me","regbypass.com","safetymail.info","sendspamhere.com","sharklasers.com","shieldedmail.com","sneakemail.com","snkmail.com","sofort-mail.de","sogetthis.com","spamavert.com","spambob.com","spambog.com","spambox.us","spamcero.com","spamcorptastic.com","spamcowboy.com","spamday.com","spamex.com","spamfree24.com","spamgob.com","spamherelots.com","spamhereplease.com","spamhole.com","spamify.com","spaminator.de","spamkill.info","spaml.com","spaml.de","spammotel.com","spamobox.com","spamoff.de","spamspot.com","spamthis.co.uk","spamthisplease.com","spamtrail.com","spamwc.de","spamwc.ga","spamwc.gq","spamwc.ml","spamwc.tk","speed.1s.fr","spoofmail.de","stuffmail.de","super-auswahl.de","supergreatmail.com","supermailer.jp","suremail.info","talkinator.com","teewars.org","teleworm.com","teleworm.us","temp-mail.com","temp-mail.de","temp-mail.io","temp-mail.net","temp-mail.ru","temp-mailer.com","tempemail.biz","tempemail.co.za","tempemail.com","tempemail.net","tempinbox.co.uk","tempinbox.com","tempmail.eu","tempmail.it","tempmail2.com","tempmaildemo.com","tempmailer.com","tempmailer.de","tempomail.fr","temporarily.de","temporaryemail.net","temporaryforwarding.com","temporaryinbox.com","temporarymailaddress.com","tempsky.com","tempthe.net","tempymail.com","thanksnospam.info","thankyou2010.com","thisisnotmyrealemail.com","throwam.com","throwawayemailaddress.com","tilien.com","tittbit.in","tizi.com","tmail.com","tmailinator.com","toiea.com","tokenmail.de","topranklist.de","tradermail.info","trash-amil.com","trash-mail.at","trash-mail.cf","trash-mail.com","trash-mail.de","trash-mail.ga","trash-mail.gq","trash-mail.ml","trash-mail.tk","trash2009.com","trash2010.com","trash2011.com","trashdevil.com","trashdevil.de","trashemail.de","trashinbox.com","trashmail.at","trashmail.com","trashmail.de","trashmail.me","trashmail.net","trashmail.org","trashmail.ws","trashmailer.com","trashymail.com","trashymail.net","trbvm.com","trbvn.com","trbvo.com","trbvx.com","trbvy.com","trbwc.com","trbwg.com","trbwi.com","trbwj.com","trbwk.com","trbwl.com","trbwm.com","trbwn.com","trbwo.com","trbwp.com","trbwq.com","trbwr.com","trbws.com","trbwt.com","trbwu.com","trbwv.com","trbww.com","trbwx.com","trbwy.com","trbwz.com","trialmail.de","trickmail.net","trillianpro.com","trollmail.de","trungtamthoitrang.com","tryalert.com","ttirv.org","turual.com","twinmail.de","twoweirdtricks.com","tyldd.com","uacg.com","ubismail.net","umail.net","uroid.com","us.af","venompen.com","veryrealemail.com","vidchart.com","viditag.com","viewcastmedia.com","viewcastmedia.net","viewcastmedia.org","viralplays.com","vomoto.com","vpn.st","vsimcard.com","vubby.com","vzlom4ik.ru","wasteland.rfc822.org","webemail.me","webinbox.com","webmail.bid","webm4il.info","webuser.in","wegwerf-email-addressen.de","wegwerf-email-adressen.de","wegwerf-email.de","wegwerf-emails.de","wegwerfadresse.de","wegwerfemail.com","wegwerfemail.de","wegwerfemail.info","wegwerfemail.net","wegwerfemail.org","wegwerfmail.de","wegwerfmail.info","wegwerfmail.net","wegwerfmail.org","wegwrfmail.de","wegwrfmail.net","wegwrfmail.org","weprof.com","wetrainbayarea.com","wetrainbayarea.org","wh4f.org","whatiaas.com","whatpaas.com","whatsaas.com","whopy.com","whyspam.me","wickmail.net","wilemail.com","willhackforfood.biz","willselfdestruct.com","winemaven.info","wolfsmail.tk","wollan.info","wosaddict.com","wowmail.com","writeme.us","wronghead.com","wuzup.net","wuzupmail.net","wwwnew.eu","xagloo.com","xemaps.com","xents.com","xmaily.com","xoxy.net","xwaretech.com","xwaretech.info","xwaretech.net","xwaretech.org","xy9ce.tk","xyzfree.net","yapped.net","yeah.net","yep.it","yogamaven.com","yomail.info","yopmail.com","yopmail.fr","yopmail.net","yopmail.org","yopmail.pp.ua","yourdomain.com","youremail.cf","youremail.ga","youremail.gq","youremail.ml","youremail.tk","youspam.5u.com","youspam.7u.com","youspam.com","youspam.net","youspam.org","ytnhy.com","yuurok.com","z1p.biz","za.com","zehnminutenmail.de","zehnminutenmail.net","zehnminutenmail.org","zippymail.info","zoaxe.com","zoemail.com","zoemail.net","zoemail.org","zombie-hive.com","zomg.info"}
PROVIDERS = {"gmail.com":"Google Gmail","googlemail.com":"Google Gmail","yahoo.com":"Yahoo","ymail.com":"Yahoo","outlook.com":"Microsoft Outlook","hotmail.com":"Microsoft Hotmail","live.com":"Microsoft Live","msn.com":"Microsoft","icloud.com":"Apple iCloud","me.com":"Apple","proton.me":"Proton Mail (privacy)","protonmail.com":"Proton Mail (privacy)","tutanota.com":"Tuta (privacy)","tuta.io":"Tuta (privacy)","gmx.com":"GMX","mail.com":"Mail.com","aol.com":"AOL","zoho.com":"Zoho","yandex.com":"Yandex","yandex.ru":"Yandex","qq.com":"Tencent QQ","163.com":"NetEase","126.com":"NetEase","naver.com":"Naver","rediffmail.com":"Rediff","fastmail.com":"Fastmail","hey.com":"HEY","duck.com":"DuckDuckGo Email Protection","simplelogin.com":"SimpleLogin alias","anonaddy.com":"Addy alias"}
ROLE = {"admin","administrator","support","info","sales","contact","hello","team","office","billing","abuse","postmaster","webmaster","noreply","no-reply","help","service","enquiries","inquiries","careers","jobs","hr","marketing","press","security","privacy","legal","root","system","mail","newsletter","notifications","alerts","orders","shop","store"}
MX_FINGERPRINT = [("google","Google Workspace"),("googlemail","Google Workspace"),("outlook","Microsoft 365"),("protection.outlook","Microsoft 365"),("zoho","Zoho Mail"),("protonmail","Proton Mail"),("mxroute","MXroute"),("mailgun","Mailgun"),("sendgrid","SendGrid"),("amazonses","Amazon SES"),("pphosted","Proofpoint"),("mimecast","Mimecast"),("barracuda","Barracuda"),("yandex","Yandex"),("icloud","Apple iCloud"),("fastmail","Fastmail"),("tutanota","Tuta"),("gmx","GMX"),("yahoo","Yahoo"),("aol","AOL"),("qq.com","Tencent"),("163","NetEase"),("secureserver","GoDaddy"),("hostinger","Hostinger"),("namecheap","Namecheap"),("cloudflare","Cloudflare Email Routing"),("improvmx","ImprovMX forwarding"),("forwardemail","Forward Email"),("simplelogin","SimpleLogin"),("anonaddy","Addy")]
def parse_spf(txt):
    parts = txt.strip('"').split()
    mech = []
    for p in parts:
        if p.startswith("include:"):
            mech.append("include " + p[8:])
        elif p.startswith("ip4:") or p.startswith("ip6:"):
            mech.append(p)
        elif p in ("-all", "~all", "?all", "+all"):
            mech.append({"-all":"hard fail (-all)", "~all":"soft fail (~all)", "?all":"neutral (?all)", "+all":"ALLOW ALL (+all) — dangerous"}[p])
        elif p.startswith("redirect="):
            mech.append("redirect " + p[9:])
    return ", ".join(mech)
def analyze(email, deep=True):
    email = str(email).strip().strip("<>")
    exact_email = email
    section(f"Email OSINT — {email}")
    if not re.match(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$", email):
        bad("Invalid email format. Example: name@example.com")
        return {}
    local, domain = email.rsplit("@", 1)
    domain = domain.lower()
    local_l = local.lower()
    score = 0
    findings = []
    panel("Address analysis", [("Exact searched", exact_email), ("Local part", local), ("Domain", domain), ("Provider", PROVIDERS.get(domain, "Custom / corporate domain")), ("MD5 (Gravatar)", hashlib.md5(email.lower().encode()).hexdigest()), ("SHA-256", hashlib.sha256(email.lower().encode()).hexdigest()[:32] + "…")])
    if domain in DISPOSABLE or any(w in domain for w in ("tempmail", "throwaway", "disposable", "fakeinbox", "trashmail")):
        warn("DISPOSABLE / temp-mail domain — likely throwaway identity")
        score += 35
        findings.append("disposable domain")
    else:
        ok("Not a known disposable domain")
    if local_l.split("+")[0] in ROLE:
        info("Role account (admin/support/info…) — usually a team inbox, not a person")
        findings.append("role account")
    if "+" in local:
        info(f"Plus-addressing — base address: {local.split('+')[0]}@{domain}, tag: {local.split('+',1)[1]}")
    if "." in local:
        ok(f"Dots preserved — every search uses the exact address: {exact_email}")
    if re.search(r"\d{4,}$", local):
        info("Long number suffix — often auto-generated or birth-year pattern")
    with spinner("Checking mail DNS (MX/SPF/DMARC/DKIM/MTA-STS/BIMI)"):
        with ThreadPoolExecutor(max_workers=10) as ex:
            jobs = {"mx": ex.submit(doh, domain, "MX"), "txt": ex.submit(doh, domain, "TXT"), "dmarc": ex.submit(doh, f"_dmarc.{domain}", "TXT"), "mtasts": ex.submit(doh, f"_mta-sts.{domain}", "TXT"), "tlsrpt": ex.submit(doh, f"_smtp._tls.{domain}", "TXT"), "bimi": ex.submit(doh, f"default._bimi.{domain}", "TXT"), "a": ex.submit(doh, domain, "A")}
            dns = {k: v.result() for k, v in jobs.items()}
        selectors = ("google", "default", "selector1", "selector2", "k1", "k2", "mail", "dkim", "s1", "s2", "smtp", "mandrill", "sendgrid", "mailjet", "zoho", "protonmail", "pm", "fm1", "hs1", "everlytickey1")
        with ThreadPoolExecutor(max_workers=10) as ex:
            dkim_results = list(ex.map(lambda sel: doh(f"{sel}._domainkey.{domain}", "TXT"), selectors))
    mx = sorted(dns["mx"])
    section("Mail infrastructure")
    if mx:
        for rec in mx[:6]:
            kv("MX", rec)
        joined = " ".join(mx).lower()
        for needle, name in MX_FINGERPRINT:
            if needle in joined:
                ok(f"Mail provider fingerprint: {name}")
                break
        if any(rec.strip().endswith(" .") or rec.strip() == "0 ." for rec in mx):
            warn("Null MX — domain explicitly accepts NO email")
            score += 20
    else:
        warn("No MX records — domain cannot receive mail (or uses A-record fallback)")
        score += 15
    spf = [t.strip('"') for t in dns["txt"] if "v=spf1" in t]
    if spf:
        kv("SPF", spf[0][:160])
        info("SPF meaning: " + parse_spf(spf[0]))
        if "+all" in spf[0]:
            score += 10
    else:
        warn("SPF missing — spoofing protection weak")
    dmarc = [t.strip('"') for t in dns["dmarc"] if "v=DMARC1" in t]
    if dmarc:
        kv("DMARC", dmarc[0][:160])
        policy = re.search(r"p=(\w+)", dmarc[0])
        if policy:
            info(f"DMARC policy: {policy.group(1)}" + (" (monitoring only)" if policy.group(1) == "none" else " (enforced)"))
    else:
        warn("DMARC missing")
    found_dkim = [(sel, rec[0]) for sel, rec in zip(selectors, dkim_results) if rec]
    if found_dkim:
        for sel, rec in found_dkim[:4]:
            kv(f"DKIM ({sel})", rec.strip('"')[:110])
    else:
        info("DKIM: no common selector found (custom selector possible)")
    if dns["mtasts"]:
        ok("MTA-STS published: " + dns["mtasts"][0].strip('"')[:90])
    if dns["tlsrpt"]:
        ok("TLS-RPT published")
    if dns["bimi"]:
        ok("BIMI logo record published — brand logo in inbox")
    result = {"email": exact_email, "exact_email": exact_email, "domain": domain, "provider": PROVIDERS.get(domain), "disposable": domain in DISPOSABLE, "mx": mx, "findings": findings}
    with spinner("Checking domain registration"):
        s, d = jget(f"https://rdap.org/domain/{urllib.parse.quote(domain)}", timeout=8, cache=3600)
    if d and s == 200:
        events = {e.get("eventAction"): e.get("eventDate") for e in d.get("events") or []}
        if events.get("registration"):
            try:
                reg = datetime.datetime.fromisoformat(events["registration"].replace("Z", "+00:00")).date()
                age_days = (datetime.date.today() - reg).days
                kv("Domain registered", f"{reg} ({age_days} days old)")
                if age_days < 90:
                    warn("Very new domain — higher scam/throwaway risk")
                    score += 20
            except Exception:
                kv("Domain registered", events["registration"])
        if events.get("expiration"):
            kv("Domain expires", events["expiration"][:10])
    if not deep:
        result["exposure_score"] = score
        return result
    grav = profiles.gravatar_email(exact_email)
    if grav:
        score += 10
        result["gravatar"] = grav.get("displayName")
    section("Linked public accounts")
    with spinner("Searching GitHub / Keybase / PGP"):
        s, d = jget("https://api.github.com/search/users?q=" + urllib.parse.quote(email + " in:email"), headers=gh_headers(), cache=900)
        items = (d or {}).get("items") or []
        if items:
            for u in items:
                ok(f"GitHub: {u['login']}  {u['html_url']}")
            result["github"] = [u["login"] for u in items]
            score += 15
        elif s in (403, 429):
            warn("GitHub search rate-limited — check manually: github.com/search?q=" + urllib.parse.quote(email) + "&type=users")
        else:
            info("GitHub: no public-email match (most users hide email)")
        info(f"Keybase username pivot (variant of exact local part '{local.split('+')[0]}'):")
        profiles.keybase(local.split("+")[0])
        s, body, h, u = fetch("https://keyserver.ubuntu.com/pks/lookup?op=index&options=mr&search=" + urllib.parse.quote(email), timeout=7)
        keys = re.findall(r"pub:([0-9A-Fa-f]+):(\d+):(\d+):(\d+):", body or "")
        if keys:
            for keyid, algo, bits, created in keys[:3]:
                when = datetime.datetime.fromtimestamp(int(created), datetime.timezone.utc).date() if created.isdigit() else created
                ok(f"PGP (Ubuntu keyserver): …{keyid[-16:]} · {bits}-bit · created {when}")
            score += 10
        else:
            info("PGP Ubuntu keyserver: no key")
        s, body, h, u = fetch("https://keys.openpgp.org/vks/v1/by-email/" + urllib.parse.quote(email), timeout=7)
        if s == 200:
            ok("PGP keys.openpgp.org: verified key exists")
        else:
            info("PGP keys.openpgp.org: no verified key")
    section("Breach exposure")
    s, d = jget("https://haveibeenpwned.com/api/v3/breaches?domain=" + urllib.parse.quote(domain), timeout=7, cache=86400)
    if isinstance(d, list) and d:
        warn(f"Domain {domain} appears in {len(d)} known breach(es):")
        for b in d[:8]:
            print(f"    {b.get('Name')} · {b.get('BreachDate')} · {b.get('PwnCount', 0):,} accounts · {', '.join((b.get('DataClasses') or [])[:4])}")
        score += 15
    else:
        info("No HIBP breach where this domain is the breached site (exact-email check needs HIBP key/site)")
    kv("Check exact email", "https://haveibeenpwned.com/account/" + urllib.parse.quote(email))
    kv("Firefox Monitor", "https://monitor.mozilla.org/")
    base = local.split("+")[0]
    variants = sorted({base.replace(".", ""), base.replace(".", "_"), base.replace(".", "-"), base.replace("_", ""), base.replace("_", "."), re.sub(r"\d+$", "", base), base.split(".")[0]} - {base})
    perms = [base] + variants
    section("Username pivots")
    ok(f"Primary username (exact local part): {base}")
    if variants:
        info("Variants to try separately: " + ", ".join(variants))
    info(f"Run option 1 / sweep to hunt exact '{base}' across 610 platforms")
    result["permutations"] = perms
    if domain not in PROVIDERS and domain not in DISPOSABLE:
        section("Corporate email patterns (for this domain)")
        info("Common formats: first.last@ · firstlast@ · f.last@ · first@ · flast@ · last.first@")
        kv("Verify format", "https://hunter.io/domain-search/" + domain)
    q = urllib.parse.quote(f'"{email}"')
    section("Search links")
    for label, url in [("Google exact", f"https://www.google.com/search?q={q}"), ("Bing exact", f"https://www.bing.com/search?q={q}"), ("DuckDuckGo", f"https://duckduckgo.com/?q={q}"), ("GitHub code", "https://github.com/search?q=" + urllib.parse.quote(email) + "&type=code"), ("Pastebin dork", "https://www.google.com/search?q=" + urllib.parse.quote(f'site:pastebin.com "{email}"'))]:
        print(f"    {label:<16} {url}")
    score = min(score, 100)
    section("Exposure score")
    bar = "━" * (score // 4) + "─" * (25 - score // 4)
    print(f"  {col(bar, 'yellow' if score >= 40 else 'cyan')}  {score}/100")
    info("Higher = more public footprint / risk signals found. Not a verdict on the person.")
    result["exposure_score"] = score
    return result
