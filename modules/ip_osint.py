import socket, urllib.parse, ipaddress, re
from concurrent.futures import ThreadPoolExecutor
from .net import jget, fetch, doh
from .ui import *
PORTS = {21:"FTP",22:"SSH",23:"Telnet",25:"SMTP",53:"DNS",80:"HTTP",110:"POP3",111:"RPC",135:"MSRPC",139:"NetBIOS",143:"IMAP",389:"LDAP",443:"HTTPS",445:"SMB",465:"SMTPS",587:"Submission",631:"IPP",993:"IMAPS",995:"POP3S",1433:"MSSQL",1723:"PPTP",2049:"NFS",3306:"MySQL",3389:"RDP",5432:"PostgreSQL",5900:"VNC",6379:"Redis",8080:"HTTP-alt",8443:"HTTPS-alt",8888:"HTTP-alt",9200:"Elasticsearch",11211:"Memcached",27017:"MongoDB"}
DNSBL = [("zen.spamhaus.org", "Spamhaus ZEN"), ("bl.spamcop.net", "SpamCop"), ("dnsbl.sorbs.net", "SORBS"), ("b.barracudacentral.org", "Barracuda"), ("dnsbl-1.uceprotect.net", "UCEPROTECT"), ("psbl.surriel.com", "PSBL"), ("dnsbl.dronebl.org", "DroneBL"), ("all.s5h.net", "s5h")]
def analyze(ip, ports=True):
    ip = str(ip).strip()
    section(f"IP OSINT — {ip}")
    try:
        addr = ipaddress.ip_address(ip)
    except Exception:
        try:
            resolved = socket.gethostbyname(ip)
            info(f"Hostname resolved: {ip} → {resolved}")
            ip = resolved
            addr = ipaddress.ip_address(ip)
        except Exception:
            bad("Invalid IP or hostname. Example: 8.8.8.8")
            return {}
    result = {"ip": ip, "version": addr.version}
    panel("Classification", [("Version", f"IPv{addr.version}"), ("Private", addr.is_private), ("Reserved", addr.is_reserved), ("Loopback", addr.is_loopback), ("Multicast", addr.is_multicast), ("Global", addr.is_global), ("Reverse pointer", addr.reverse_pointer)])
    if addr.is_private or addr.is_loopback:
        warn("Private/loopback address — public intel sources will have no data")
    with spinner("Geo / ASN lookup (two sources)"):
        s, d = jget(f"http://ip-api.com/json/{ip}?fields=status,country,countryCode,regionName,city,zip,lat,lon,timezone,isp,org,as,asname,reverse,mobile,proxy,hosting,query", cache=900)
        s2, d2 = jget(f"https://ipwho.is/{ip}", timeout=9, cache=900)
    if d and d.get("status") == "success":
        panel("Location & network (ip-api)", [("Country", f"{d.get('country')} ({d.get('countryCode')})"), ("Region", d.get("regionName")), ("City", d.get("city")), ("ZIP", d.get("zip")), ("Timezone", d.get("timezone")), ("ISP", d.get("isp")), ("Org", d.get("org")), ("ASN", d.get("as")), ("AS name", d.get("asname")), ("Coordinates", f"{d.get('lat')}, {d.get('lon')}"), ("Maps", f"https://www.google.com/maps?q={d.get('lat')},{d.get('lon')}"), ("Mobile", d.get("mobile")), ("Proxy/VPN", d.get("proxy")), ("Hosting/DC", d.get("hosting"))])
        result.update({k: v for k, v in d.items() if k != "status"})
        if d.get("proxy"):
            warn("Flagged as proxy/VPN")
        if d.get("hosting"):
            info("Hosting/datacenter IP — likely server, not a home user")
    else:
        warn("ip-api lookup failed")
    if d2 and d2.get("success"):
        conn = d2.get("connection") or {}
        sec = d2.get("security") or {}
        panel("Cross-check (ipwho.is)", [("Country", d2.get("country")), ("City", d2.get("city")), ("ASN", conn.get("asn")), ("ISP", conn.get("isp")), ("Org", conn.get("org")), ("Domain", conn.get("domain")), ("Proxy", sec.get("proxy")), ("VPN", sec.get("vpn")), ("Tor", sec.get("tor")), ("Hosting", sec.get("hosting"))])
        result["ipwho"] = {"asn": conn.get("asn"), "isp": conn.get("isp"), "security": sec}
    try:
        host = socket.gethostbyaddr(ip)[0]
        kv("Reverse DNS", host)
        try:
            forward = socket.gethostbyname(host)
            kv("Forward confirm", forward + (" ✓ matches" if forward == ip else " (different IP)"))
        except Exception:
            pass
        result["reverse_dns"] = host
    except Exception:
        info("Reverse DNS: none")
    with spinner("RDAP / BGP / Shodan / GreyNoise"):
        s, d = jget(f"https://rdap.org/ip/{ip}", timeout=9, cache=3600)
        if d and s == 200:
            rows = [("Network", d.get("name")), ("Handle", d.get("handle")), ("Country", d.get("country")), ("Range", f"{d.get('startAddress')} – {d.get('endAddress')}"), ("Type", d.get("type"))]
            for ent in d.get("entities") or []:
                vcard = ent.get("vcardArray", [None, []])[1] if ent.get("vcardArray") else []
                fn = [x[3] for x in vcard if x and x[0] == "fn"]
                email = [x[3] for x in vcard if x and x[0] == "email"]
                if fn:
                    rows.append((", ".join(ent.get("roles") or ["entity"]), fn[0] + (f" · {email[0]}" if email else "")))
            panel("RDAP registration", rows)
        s, d = jget(f"https://api.bgpview.io/ip/{ip}", timeout=9, cache=3600)
        prefixes = ((d or {}).get("data") or {}).get("prefixes") or []
        if prefixes:
            section("BGP routing")
            for p in prefixes[:4]:
                asn = p.get("asn") or {}
                print(f"    {p.get('prefix')}  AS{asn.get('asn')} {asn.get('name')} ({asn.get('country_code')})  {p.get('name') or ''}")
            result["bgp_prefixes"] = [p.get("prefix") for p in prefixes]
        s, d = jget(f"https://internetdb.shodan.io/{ip}", timeout=9, cache=1800)
        if d and s == 200:
            panel("Shodan InternetDB (passive, no scan sent)", [("Open ports", ", ".join(map(str, d.get("ports") or [])) or "none known"), ("Hostnames", ", ".join(d.get("hostnames") or [])), ("Tags", ", ".join(d.get("tags") or [])), ("Known CVEs", ", ".join((d.get("vulns") or [])[:18]) or "none listed"), ("CPEs", ", ".join((d.get("cpes") or [])[:6]))])
            result["shodan"] = d
            if d.get("vulns"):
                warn(f"{len(d['vulns'])} known CVE(s) associated by Shodan")
        else:
            info("Shodan InternetDB: no passive data")
        s, d = jget(f"https://api.greynoise.io/v3/community/{ip}", timeout=9, cache=3600)
        if d and s == 200:
            panel("GreyNoise community", [("Noise (internet scanner)", d.get("noise")), ("RIOT (known benign service)", d.get("riot")), ("Classification", d.get("classification")), ("Name", d.get("name")), ("Last seen", d.get("last_seen"))])
            result["greynoise"] = d
        elif s == 429:
            info("GreyNoise: community rate limit — greynoise.io/viz/ip/" + ip)
        else:
            info("GreyNoise: no data")
    if addr.version == 4 and addr.is_global:
        section("DNS blocklists (spam/abuse reputation)")
        reversed_ip = ".".join(reversed(ip.split(".")))
        def check_bl(item):
            zone, name = item
            answers = doh(f"{reversed_ip}.{zone}", "A")
            return name, answers
        with ThreadPoolExecutor(max_workers=8) as ex:
            bl_results = list(ex.map(check_bl, DNSBL))
        listed = [(name, ans) for name, ans in bl_results if ans]
        if listed:
            for name, ans in listed:
                warn(f"Listed on {name}: {', '.join(ans)}")
            result["dnsbl_listed"] = [name for name, ans in listed]
        else:
            ok(f"Not listed on {len(DNSBL)} checked blocklists")
    s, body, h, u = fetch("https://check.torproject.org/torbulkexitlist", timeout=12, cache=3600)
    if s == 200:
        is_tor = ip in body.split()
        kv("Tor exit node", "YES" if is_tor else "No")
        result["tor_exit"] = is_tor
        if is_tor:
            warn("This is a Tor exit node — traffic origin is anonymized")
    info(f"Threat intel: abuseipdb.com/check/{ip} · censys.io/hosts/{ip} · shodan.io/host/{ip} · virustotal.com/gui/ip-address/{ip} · bgp.he.net/ip/{ip}")
    if ports and not addr.is_loopback:
        section("Port check with banner grab (only IPs you own / are authorized for)")
        def chk(port):
            try:
                with socket.create_connection((ip, port), timeout=2.2) as sock:
                    banner = ""
                    if port in (21, 22, 25, 110, 143, 3306):
                        sock.settimeout(1.2)
                        try:
                            banner = sock.recv(160).decode("utf-8", "ignore").strip().splitlines()[0][:90]
                        except Exception:
                            banner = ""
                    elif port in (80, 8080, 8888):
                        try:
                            sock.sendall(b"HEAD / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
                            sock.settimeout(1.5)
                            data = sock.recv(600).decode("utf-8", "ignore")
                            first = data.splitlines()[0] if data else ""
                            server = re.search(r"(?im)^Server:\s*(.+)$", data)
                            banner = first + (f" · {server.group(1).strip()}" if server else "")
                        except Exception:
                            banner = ""
                    return port, True, banner
            except Exception:
                return port, False, ""
        with ThreadPoolExecutor(max_workers=24) as ex:
            res = list(ex.map(chk, PORTS.keys()))
        open_ports = [(p, b) for p, o, b in res if o]
        if open_ports:
            table(["Port", "Service", "Banner"], [[p, PORTS[p], b] for p, b in open_ports])
            risky = [p for p, b in open_ports if p in (23, 445, 3389, 6379, 9200, 11211, 27017, 5900)]
            if risky:
                warn("Sensitive services exposed: " + ", ".join(f"{p}/{PORTS[p]}" for p in risky))
        else:
            info("No common ports open (or filtered by firewall)")
        result["open_ports"] = [p for p, b in open_ports]
    return result
