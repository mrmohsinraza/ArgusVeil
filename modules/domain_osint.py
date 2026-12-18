import re, urllib.parse, ssl, socket, hashlib, base64, datetime, json
from concurrent.futures import ThreadPoolExecutor
from .net import jget, fetch, doh
from .ui import *
TECH = [("WordPress", r"wp-content|wp-includes"),("Shopify", r"cdn\.shopify"),("React", r"react|__NEXT_DATA__"),("Next.js", r"__NEXT_DATA__"),("Nuxt", r"__NUXT__"),("Vue", r"vue\.|__vue__"),("Angular", r"ng-version"),("Svelte", r"svelte"),("jQuery", r"jquery"),("Bootstrap", r"bootstrap"),("Tailwind", r"tailwind"),("Cloudflare", r"cloudflare"),("Google Analytics", r"gtag|google-analytics"),("Google Tag Manager", r"googletagmanager"),("Meta Pixel", r"fbevents"),("reCAPTCHA", r"recaptcha"),("hCaptcha", r"hcaptcha"),("Turnstile", r"turnstile"),("Stripe", r"js\.stripe"),("PayPal", r"paypal"),("Intercom", r"intercom"),("Crisp", r"crisp\.chat"),("Hotjar", r"hotjar"),("Sentry", r"sentry"),("Vercel", r"vercel"),("Netlify", r"netlify"),("GitHub Pages", r"github\.io"),("Laravel", r"laravel"),("Django", r"csrfmiddlewaretoken"),("Ruby on Rails", r"authenticity_token|rails"),("ASP.NET", r"__VIEWSTATE|asp\.net"),("PHP", r"\.php"),("Wix", r"wix\.com"),("Squarespace", r"squarespace"),("Webflow", r"webflow"),("Framer", r"framer"),("Ghost", r"ghost"),("Drupal", r"drupal"),("Joomla", r"joomla"),("Magento", r"magento"),("WooCommerce", r"woocommerce"),("HubSpot", r"hs-scripts|hubspot"),("Mailchimp", r"mailchimp"),("Segment", r"segment\.com"),("Mixpanel", r"mixpanel"),("Amplitude", r"amplitude"),("FullStory", r"fullstory"),("LogRocket", r"logrocket"),("OneTrust", r"onetrust"),("Cookiebot", r"cookiebot")]
WAF = [("Cloudflare", ["cf-ray", "cloudflare"]),("Akamai", ["akamai", "akamaighost"]),("Sucuri", ["sucuri", "x-sucuri"]),("Imperva/Incapsula", ["incapsula", "imperva", "x-iinfo"]),("AWS CloudFront/WAF", ["cloudfront", "x-amz-cf"]),("Fastly", ["fastly", "x-served-by"]),("Wordfence", ["wordfence"]),("ModSecurity", ["mod_security", "modsecurity"]),("F5 BIG-IP", ["bigip", "f5"]),("Barracuda", ["barracuda"]),("Azure Front Door", ["azurefd", "x-azure"]),("Google Cloud Armor", ["gws", "google frontend"]),("Vercel Edge", ["x-vercel"]),("Netlify Edge", ["x-nf-request-id"])]
TAKEOVER = [("github.io", "GitHub Pages", "There isn't a GitHub Pages site here"),("herokuapp.com", "Heroku", "No such app"),("herokudns.com", "Heroku", "No such app"),("s3.amazonaws.com", "AWS S3", "NoSuchBucket"),("s3-website", "AWS S3 website", "NoSuchBucket"),("azurewebsites.net", "Azure", "404 Web Site not found"),("cloudapp.net", "Azure", ""),("trafficmanager.net", "Azure Traffic Manager", ""),("shopify.com", "Shopify", "Sorry, this shop is currently unavailable"),("myshopify.com", "Shopify", "Sorry, this shop is currently unavailable"),("fastly.net", "Fastly", "Fastly error: unknown domain"),("pantheonsite.io", "Pantheon", "The gods are wise"),("tumblr.com", "Tumblr", "There's nothing here"),("wordpress.com", "WordPress.com", "Do you want to register"),("ghost.io", "Ghost", "The thing you were looking for is no longer here"),("surge.sh", "Surge", "project not found"),("bitbucket.io", "Bitbucket", "Repository not found"),("gitlab.io", "GitLab Pages", ""),("netlify.app", "Netlify", "Not Found - Request ID"),("vercel.app", "Vercel", "The deployment could not be found"),("webflow.io", "Webflow", "The page you are looking for doesn't exist"),("zendesk.com", "Zendesk", "Help Center Closed"),("freshdesk.com", "Freshdesk", "May be this is still fresh"),("uservoice.com", "UserVoice", "This UserVoice subdomain is currently available"),("helpscoutdocs.com", "Help Scout", "No settings were found"),("readme.io", "ReadMe", "Project doesnt exist"),("gitbook.io", "GitBook", ""),("carrd.co", "Carrd", ""),("firebaseapp.com", "Firebase", ""),("web.app", "Firebase", "Site Not Found"),("pages.dev", "Cloudflare Pages", ""),("workers.dev", "Cloudflare Workers", ""),("fly.dev", "Fly.io", ""),("render.com", "Render", ""),("railway.app", "Railway", ""),("glitch.me", "Glitch", ""),("replit.app", "Replit", ""),("repl.co", "Replit", ""),("ngrok.io", "ngrok", "Tunnel .* not found"),("azureedge.net", "Azure CDN", ""),("cloudfront.net", "CloudFront", "Bad Request"),("elasticbeanstalk.com", "Elastic Beanstalk", ""),("squarespace.com", "Squarespace", "No Such Account"),("strikingly.com", "Strikingly", "PAGE NOT FOUND"),("unbouncepages.com", "Unbounce", "The requested URL was not found"),("campaignmonitor.com", "Campaign Monitor", ""),("mailchimp.com", "Mailchimp", "The page you were looking for doesn't exist"),("intercom.help", "Intercom", "Uh oh. That page doesn't exist"),("statuspage.io", "Statuspage", "You are being redirected"),("atlassian.net", "Atlassian", ""),("aha.io", "Aha!", "There is no portal here"),("tilda.ws", "Tilda", "Please renew your subscription"),("smugmug.com", "SmugMug", ""),("cargo.site", "Cargo", "404 Not Found"),("framer.website", "Framer", ""),("bubbleapps.io", "Bubble", "")]
COMMON_SUBS = "www mail ftp smtp pop imap webmail admin portal api dev staging stage test beta app blog shop store support help docs cdn static assets media img images files download uploads git gitlab jenkins ci cd vpn remote secure login auth account accounts dashboard panel cp cpanel whm ns1 ns2 mx autodiscover autoconfig mta relay gateway proxy cache origin backend internal intranet extranet crm erp hr finance billing pay payment checkout cart search analytics stats status monitor grafana kibana elastic redis db database mysql postgres mongo backup old new v1 v2 mobile m www2 web server host cloud aws azure gcp demo sandbox qa uat preprod prod production live".split()
def clean(d):
    return re.sub(r"^https?://", "", str(d).strip().lower()).split("/")[0].split(":")[0].strip(".")
def murmur3(data, seed=0):
    length = len(data)
    h = seed
    c1 = 0xcc9e2d51
    c2 = 0x1b873593
    rounded = length & ~3
    for i in range(0, rounded, 4):
        k = int.from_bytes(data[i:i+4], "little")
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        k = (k * c2) & 0xffffffff
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xffffffff
        h = (h * 5 + 0xe6546b64) & 0xffffffff
    k = 0
    tail = data[rounded:]
    if len(tail) == 3:
        k ^= tail[2] << 16
    if len(tail) >= 2:
        k ^= tail[1] << 8
    if len(tail) >= 1:
        k ^= tail[0]
        k = (k * c1) & 0xffffffff
        k = ((k << 15) | (k >> 17)) & 0xffffffff
        k = (k * c2) & 0xffffffff
        h ^= k
    h ^= length
    h ^= h >> 16
    h = (h * 0x85ebca6b) & 0xffffffff
    h ^= h >> 13
    h = (h * 0xc2b2ae35) & 0xffffffff
    h ^= h >> 16
    return h - 0x100000000 if h >= 0x80000000 else h
def analyze(domain):
    domain = clean(domain)
    section(f"Domain OSINT — {domain}")
    if not re.match(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$", domain):
        bad("Invalid domain. Example: example.com")
        return {}
    result = {"domain": domain}
    with spinner("Querying DNS (all record types)"):
        types = ("A", "AAAA", "NS", "MX", "TXT", "CAA", "SOA", "DS", "DNSKEY", "SRV", "HTTPS")
        with ThreadPoolExecutor(max_workers=11) as ex:
            dnsres = dict(zip(types, ex.map(lambda t: doh(domain, t), types)))
    panel("DNS records", [(t, ", ".join(r[:130] for r in recs[:5])) for t, recs in dnsres.items() if recs])
    result["dns"] = {k: v for k, v in dnsres.items() if v}
    if dnsres.get("DS") or dnsres.get("DNSKEY"):
        ok("DNSSEC: signed (DS/DNSKEY present)")
    else:
        info("DNSSEC: not detected")
    ips = [r for r in dnsres.get("A", []) if re.match(r"^\d+\.\d+\.\d+\.\d+$", r)]
    if ips:
        s, d = jget(f"http://ip-api.com/json/{ips[0]}?fields=status,country,city,isp,org,as,hosting,proxy", cache=600)
        if d and d.get("status") == "success":
            panel("Hosting / ASN", [("IP", ips[0]), ("ASN", d.get("as")), ("ISP", d.get("isp")), ("Org", d.get("org")), ("Location", f"{d.get('city')}, {d.get('country')}"), ("Hosting/DC", d.get("hosting")), ("Proxy/VPN", d.get("proxy"))])
            result["hosting"] = d
    with spinner("WHOIS / RDAP"):
        s, d = jget(f"https://rdap.org/domain/{urllib.parse.quote(domain)}", timeout=9, cache=3600)
    if d and s == 200:
        rows = [("Handle", d.get("handle")), ("Status", ", ".join(d.get("status") or []))]
        events = {}
        for ev in d.get("events") or []:
            events[ev.get("eventAction")] = ev.get("eventDate")
            rows.append((str(ev.get("eventAction")).title(), str(ev.get("eventDate"))[:10]))
        if events.get("registration"):
            try:
                reg = datetime.datetime.fromisoformat(events["registration"].replace("Z", "+00:00")).date()
                rows.append(("Domain age", f"{(datetime.date.today() - reg).days} days ({(datetime.date.today() - reg).days // 365} years)"))
            except Exception:
                pass
        if events.get("expiration"):
            try:
                exp = datetime.datetime.fromisoformat(events["expiration"].replace("Z", "+00:00")).date()
                rows.append(("Expires in", f"{(exp - datetime.date.today()).days} days"))
            except Exception:
                pass
        for ent in d.get("entities") or []:
            roles = ",".join(ent.get("roles") or [])
            vcard = ent.get("vcardArray", [None, []])[1] if ent.get("vcardArray") else []
            fn = [x[3] for x in vcard if x and x[0] == "fn"]
            email = [x[3] for x in vcard if x and x[0] == "email"]
            if fn:
                rows.append((roles or "entity", fn[0] + (f" · {email[0]}" if email else "")))
        panel("WHOIS / RDAP", rows)
        result["rdap_events"] = events
    section("Subdomain discovery")
    subs = set()
    with spinner("Certificate transparency + passive sources"):
        s, d = jget(f"https://crt.sh/?q=%25.{urllib.parse.quote(domain)}&output=json", timeout=12, cache=3600, retries=0)
        if isinstance(d, list):
            for c in d:
                for n in (c.get("name_value") or "").split("\n"):
                    n = n.strip().lower().lstrip("*.")
                    if n.endswith(domain) and n != domain:
                        subs.add(n)
        s, body, h, u = fetch(f"https://api.hackertarget.com/hostsearch/?q={urllib.parse.quote(domain)}", timeout=10, cache=3600)
        if s == 200 and "," in body and "error" not in body.lower()[:40]:
            for line in body.splitlines():
                host = line.split(",")[0].strip().lower()
                if host.endswith(domain):
                    subs.add(host)
    if subs:
        ok(f"Passive sources found {len(subs)} subdomains")
    else:
        warn("Passive sources returned nothing (crt.sh slow/rate-limited)")
    wildcard = False
    try:
        socket.gethostbyname(f"argusveil-nonexistent-xyz123.{domain}")
        wildcard = True
        warn("Wildcard DNS detected — random subdomains resolve, so common-name results are filtered by IP comparison")
    except Exception:
        pass
    with spinner(f"Brute-checking {len(COMMON_SUBS)} common subdomains"):
        def check_sub(name):
            host = f"{name}.{domain}"
            try:
                a = [socket.gethostbyname(host)]
            except Exception:
                a = []
            return host, a, []
        with ThreadPoolExecutor(max_workers=60) as ex:
            brute = list(ex.map(check_sub, COMMON_SUBS))
    brute_live = [(host, a, c) for host, a, c in brute if a or c]
    if wildcard and ips:
        brute_live = [(host, a, c) for host, a, c in brute_live if a and a[0] not in ips]
        if not brute_live:
            info("Common-name check: all results matched wildcard IP — none confirmed as real subdomains")
    for host, a, c in brute_live:
        subs.add(host)
    if brute_live:
        ok(f"Common-name check found {len(brute_live)}: " + ", ".join(h.split('.')[0] for h, a, c in brute_live[:30]))
    all_subs = sorted(subs)[:250]
    live = []
    cnames = {}
    if all_subs:
        with spinner(f"Resolving {len(all_subs)} subdomains + CNAME takeover check"):
            def resolve(host):
                try:
                    a = [socket.gethostbyname(host)]
                except Exception:
                    a = []
                return host, a, doh(host, "CNAME") if a and not wildcard else []
            with ThreadPoolExecutor(max_workers=60) as ex:
                resolved = list(ex.map(resolve, all_subs))
        live = [host for host, a, c in resolved if a]
        cnames = {host: c for host, a, c in resolved if c}
        ok(f"Resolving now: {len(live)}/{len(all_subs)}")
        for host in live[:45]:
            extra = f"  CNAME → {cnames[host][0]}" if host in cnames else ""
            print(f"    {col('▸', 'green')} {host}{col(extra, 'grey')}")
        if len(live) > 45:
            info(f"…and {len(live) - 45} more (full list in report)")
        result["subdomains"] = sorted(subs)
        result["live_subdomains"] = live
        result["cnames"] = cnames
    takeover_hits = []
    candidates = []
    for host, c in cnames.items():
        target = c[0].lower().rstrip(".")
        for needle, service, fingerprint in TAKEOVER:
            if needle in target:
                candidates.append((host, target, service, fingerprint))
                break
    if candidates:
        section("Subdomain takeover check")
        def probe(item):
            host, target, service, fingerprint = item
            s, body, h, u = fetch(f"https://{host}", timeout=7)
            if s == 0:
                s, body, h, u = fetch(f"http://{host}", timeout=7)
            hit = bool(fingerprint and re.search(fingerprint, body or "", re.I))
            return host, target, service, s, hit
        with ThreadPoolExecutor(max_workers=12) as ex:
            checks = list(ex.map(probe, candidates[:40]))
        for host, target, service, status, hit in checks:
            if hit:
                warn(f"POSSIBLE TAKEOVER: {host} → {target} ({service}) shows unclaimed fingerprint")
                takeover_hits.append(host)
            else:
                info(f"{host} → {service} ({target}) HTTP {status} — no unclaimed fingerprint")
        result["takeover_candidates"] = [list(c) for c in candidates]
        result["takeover_hits"] = takeover_hits
    section("Website fingerprint")
    with spinner("Fetching website"):
        s, body, h, final = fetch(f"https://{domain}", timeout=10, cache=300)
        if s == 0:
            s, body, h, final = fetch(f"http://{domain}", timeout=10)
    rows = [("HTTP status", s), ("Final URL", final), ("Server", h.get("Server")), ("Powered by", h.get("X-Powered-By")), ("Content type", h.get("Content-Type"))]
    m = re.search(r"<title[^>]*>(.*?)</title>", body or "", re.I | re.S)
    if m:
        rows.append(("Title", re.sub(r"\s+", " ", m.group(1)).strip()[:130]))
    md = re.search(r'name=["\']description["\'][^>]*content=["\']([^"\']+)', body or "", re.I)
    if md:
        rows.append(("Meta description", md.group(1)[:170]))
    gen = re.search(r'name=["\']generator["\'][^>]*content=["\']([^"\']+)', body or "", re.I)
    if gen:
        rows.append(("Generator", gen.group(1)[:100]))
    panel("Website", rows)
    haystack = ((body or "") + str(h)).lower()
    wafs = [name for name, needles in WAF if any(n in haystack for n in needles)]
    if wafs:
        ok("WAF / CDN detected: " + ", ".join(wafs))
        result["waf_cdn"] = wafs
    tech = [name for name, pat in TECH if re.search(pat, (body or "") + str(h), re.I)]
    if tech:
        ok("Tech detected: " + ", ".join(tech))
        result["tech"] = tech
    checks = {"Strict-Transport-Security": "HSTS", "Content-Security-Policy": "CSP", "X-Frame-Options": "Clickjacking", "X-Content-Type-Options": "MIME sniff", "Referrer-Policy": "Referrer", "Permissions-Policy": "Permissions", "Cross-Origin-Opener-Policy": "COOP", "Cross-Origin-Resource-Policy": "CORP"}
    present = [v for k, v in checks.items() if k in h]
    missing = [v for k, v in checks.items() if k not in h]
    grade = "ABCDEF"[min(5, len(missing) * 5 // max(len(checks), 1) + (0 if len(missing) < 3 else 1))]
    if len(missing) == 0:
        grade = "A+"
    elif len(missing) == 1:
        grade = "A"
    elif len(missing) == 2:
        grade = "B"
    elif len(missing) == 3:
        grade = "C"
    elif len(missing) <= 5:
        grade = "D"
    elif len(missing) <= 7:
        grade = "E"
    else:
        grade = "F"
    kv("Security headers", f"Grade {grade} — present: {', '.join(present) or 'none'} | missing: {', '.join(missing) or 'none'}")
    result["header_grade"] = grade
    cookie = h.get("Set-Cookie", "")
    if cookie:
        flags = [f for f in ("Secure", "HttpOnly", "SameSite") if f.lower() in cookie.lower()]
        kv("Cookie flags", ", ".join(flags) or "none — session cookie hardening missing")
    if h.get("Access-Control-Allow-Origin"):
        kv("CORS", h.get("Access-Control-Allow-Origin") + (" (wildcard!)" if h.get("Access-Control-Allow-Origin") == "*" else ""))
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", body or "")))
    emails = [e for e in emails if not e.lower().endswith((".png", ".jpg", ".svg", ".gif", ".webp"))]
    if emails:
        ok("Emails on homepage: " + ", ".join(emails[:12]))
        result["emails"] = emails
    socials = sorted(set(re.findall(r"https?://(?:www\.)?(?:facebook|twitter|x|instagram|linkedin|youtube|github|tiktok|telegram|discord|reddit|pinterest)\.com/[A-Za-z0-9_./-]+", body or "")))
    if socials:
        info("Social links:")
        for link in socials[:12]:
            print("    " + link)
        result["socials"] = socials
    s2, fav, h2, u2 = fetch(f"https://{domain}/favicon.ico", timeout=8, raw=True)
    if s2 == 200 and fav:
        mmh = murmur3(base64.encodebytes(fav))
        kv("Favicon MD5", hashlib.md5(fav).hexdigest() + f" ({len(fav)} bytes)")
        kv("Favicon Shodan hash", f"{mmh}  →  shodan search: http.favicon.hash:{mmh}")
        result["favicon_mmh3"] = mmh
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=8) as sock:
            with ctx.wrap_socket(sock, server_hostname=domain) as ss:
                cert = ss.getpeercert()
                cipher = ss.cipher()
                version = ss.version()
        section("TLS certificate")
        issuer = dict(x[0] for x in cert.get("issuer", []))
        subject = dict(x[0] for x in cert.get("subject", []))
        rows = [("Issuer", issuer.get("organizationName") or issuer.get("commonName")), ("Subject", subject.get("commonName")), ("TLS version", version), ("Cipher", cipher[0] if cipher else None), ("Valid from", cert.get("notBefore")), ("Valid until", cert.get("notAfter"))]
        try:
            expiry = datetime.datetime.strptime(cert.get("notAfter"), "%b %d %H:%M:%S %Y %Z").date()
            rows.append(("Expires in", f"{(expiry - datetime.date.today()).days} days"))
        except Exception:
            pass
        sans = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]
        rows.append(("SANs", ", ".join(sans[:12])))
        panel("Certificate", rows)
        result["tls_sans"] = sans
    except Exception as e:
        warn(f"TLS check: {e}")
    for path in ("robots.txt", ".well-known/security.txt", "sitemap.xml", "humans.txt", ".well-known/change-password"):
        s3, b3, h3, u3 = fetch(f"https://{domain}/{path}", timeout=8, cache=900)
        if s3 == 200 and b3:
            if path == "robots.txt":
                disallowed = re.findall(r"(?im)^Disallow:\s*(\S+)", b3)
                ok(f"/robots.txt exists — {len(disallowed)} disallowed path(s): " + ", ".join(disallowed[:10]))
                result["robots_disallow"] = disallowed
            elif path == "sitemap.xml":
                ok(f"/sitemap.xml exists — {b3.count('<url>')} URLs")
            elif "security.txt" in path:
                ok("/.well-known/security.txt: " + " · ".join(b3.strip().splitlines()[:4])[:180])
            else:
                ok(f"/{path} exists ({len(b3)} bytes)")
    section("History & passive intel")
    with spinner("Wayback / urlscan / Common Crawl"):
        s, d = jget("https://archive.org/wayback/available?url=" + urllib.parse.quote(domain), timeout=9, cache=3600)
        snap = ((d or {}).get("archived_snapshots") or {}).get("closest") or {}
        if snap:
            kv("Wayback closest", f"{snap.get('timestamp')} → {snap.get('url')}")
        s, body, h, u = fetch(f"https://web.archive.org/cdx/search/cdx?url={urllib.parse.quote(domain)}&output=json&limit=3&from=1996&filter=statuscode:200", timeout=12, cache=3600)
        try:
            rows_cdx = json.loads(body)
            if len(rows_cdx) > 1:
                kv("Wayback earliest", rows_cdx[1][1])
                result["wayback_earliest"] = rows_cdx[1][1]
        except Exception:
            info("Wayback CDX unavailable right now — web.archive.org/web/*/" + domain)
        s, d = jget("https://urlscan.io/api/v1/search/?q=domain:" + urllib.parse.quote(domain), timeout=9, cache=3600)
        if d and d.get("results") is not None:
            kv("urlscan scans", d.get("total"))
            for item in (d.get("results") or [])[:3]:
                task = item.get("task") or {}
                page = item.get("page") or {}
                print(f"    {str(task.get('time', ''))[:10]}  {page.get('url', '')[:80]}  IP {page.get('ip', '')}")
        else:
            info("urlscan: rate-limited/no data — urlscan.io/search/#domain:" + domain)
        s, d = jget("https://index.commoncrawl.org/collinfo.json", timeout=10, cache=86400)
        if isinstance(d, list) and d:
            idx = d[0]["id"]
            s2, body, h, u = fetch(f"https://index.commoncrawl.org/{idx}-index?url={urllib.parse.quote(domain)}&output=json&limit=5", timeout=11)
            n = len([line for line in (body or "").splitlines() if line.strip()]) if s2 == 200 else 0
            kv("Common Crawl", f"index {idx}, sample captures: {n}" if s2 == 200 else "query unavailable")
    info(f"More: securitytrails.com/domain/{domain} · censys.io · shodan.io/search?query={domain} · virustotal.com/gui/domain/{domain}")
    return result
