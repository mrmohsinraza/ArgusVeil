#!/usr/bin/env python3
import sys, os, argparse, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modules.ui import *
from modules import username_osint, email_osint, domain_osint, ip_osint, profiles, report
from modules.github_osint import github
from modules.exif_osint import image
from modules.crypto_osint import crypto
from modules.phone_person import phone, person, dorks
HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".argusveil_history.json")
OPTIONS = [
    ("1", "Username hunt", "610 platforms, dual-signal detection + profile extraction", "mrmohsinraza"),
    ("2", "Email OSINT", "Provider, disposable, MX/SPF/DMARC/DKIM, Gravatar, GitHub, PGP, breaches", "name@example.com"),
    ("3", "Domain OSINT", "DNS, WHOIS, subdomains, takeover check, WAF, tech, TLS, history", "example.com"),
    ("4", "IP OSINT", "Geo, ASN/BGP, Shodan CVEs, GreyNoise, blocklists, Tor, ports+banners", "8.8.8.8"),
    ("5", "Phone OSINT", "Country, carrier, line type, timezone, formats, messaging links", "+923001234567"),
    ("6", "Person search", "Wikipedia, web results, GitHub/Keybase, social search links", "Linus Torvalds"),
    ("7", "Image EXIF", "ExifTool-style groups: EXIF/GPS/XMP/IPTC/MakerNotes, thumbnail, edit hints", "photo.jpg"),
    ("8", "Crypto wallet", "BTC/ETH/LTC/DOGE/TRON/SOL/XRP: balance, USD, txs, UTXOs, activity", "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"),
    ("9", "GitHub deep profile", "Repos, languages, stars, orgs, activity, SSH/GPG keys, commit emails", "torvalds"),
    ("10", "Full sweep", "Email analysis then username hunt on the local part", "name@example.com"),
    ("11", "Dork builder", "120+ categorized search dorks for names, domains, emails", "example.com"),
]
PROMPTS = {"1": "Username", "2": "Email", "3": "Domain", "4": "IP address", "5": "Phone (+92…)", "6": "Full name", "7": "Image path or URL", "8": "Wallet address", "9": "GitHub username", "10": "Email", "11": "Name / domain / email"}
def load_history():
    try:
        with open(HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []
def save_history(entry):
    history = load_history()
    history.append(entry)
    history = history[-50:]
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f)
    except Exception:
        pass
def sweep(email, fast=False, limit=None):
    result = email_osint.analyze(email)
    local = str(email).strip().split("@")[0].split("+")[0]
    info(f"Sweep username hunt uses exact local part: {local}")
    result["username_hunt"] = username_osint.hunt(local, fast=fast, limit=limit)
    return result
def validate(choice, target):
    target = target.strip().strip('"').strip("'")
    if not target:
        return None, "Empty input."
    if choice in ("2", "10") and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", target):
        return None, "That does not look like an email. Example: name@example.com"
    if choice == "3" and "." not in target:
        return None, "Enter a domain like example.com"
    if choice == "5" and len(re.sub(r"\D", "", target)) < 7:
        return None, "Enter phone with country code, example +923001234567"
    if choice == "1":
        target = target.lstrip("@").split("/")[-1]
    return target, None
def run(choice, target, fast=False, cat=None, limit=None, token=None, ask_token=False):
    actions = {
        "1": lambda: username_osint.hunt(target, cat=cat, limit=limit, fast=fast),
        "2": lambda: email_osint.analyze(target),
        "3": lambda: domain_osint.analyze(target),
        "4": lambda: ip_osint.analyze(target),
        "5": lambda: phone(target),
        "6": lambda: person(target),
        "7": lambda: image(target),
        "8": lambda: crypto(target),
        "9": lambda: github(target, token=token, ask_token=ask_token),
        "10": lambda: sweep(target, fast, limit),
        "11": lambda: dorks(target, cat=cat),
    }
    return actions[choice]()
def menu():
    banner()
    while True:
        print()
        for key, name, desc, example in OPTIONS:
            print(f"  {col('[' + key + ']', 'cyan')} {col(name, 'white'):<34} {col(desc, 'grey')}")
        print(f"  {col('[h]', 'cyan')} {col('History', 'white'):<34} {col('Your recent searches in this tool', 'grey')}")
        print(f"  {col('[0]', 'cyan')} {col('Exit', 'white')}")
        try:
            choice = input(col("\n  argusveil ❯ ", "cyan")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if choice == "0":
            break
        if choice == "h":
            history = load_history()
            section("Recent searches")
            if history:
                for item in reversed(history[-15:]):
                    print(f"    {col(item.get('option', ''), 'cyan')}  {item.get('target', '')}")
            else:
                info("No history yet.")
            continue
        if choice not in PROMPTS:
            warn("Invalid choice — pick a number from the menu.")
            continue
        option = [o for o in OPTIONS if o[0] == choice][0]
        info(f"{option[1]} — example: {option[3]}")
        try:
            target = input(f"  {PROMPTS[choice]}: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            continue
        target, error = validate(choice, target)
        if error:
            warn(error)
            continue
        save_history({"option": option[1], "target": target})
        try:
            result = run(choice, target, ask_token=(choice == "9"))
            if result:
                answer = input(col("\n  Save HTML+JSON report? [y/N] ", "grey")).strip().lower()
                if answer == "y":
                    j, h = report.save(result, f"{option[1]} {target}")
                    ok(f"Reports saved: {j} · {h}")
        except KeyboardInterrupt:
            warn("Interrupted — back to menu.")
        except Exception as e:
            bad(f"Error: {e}")
def main():
    parser = argparse.ArgumentParser(description="ArgusVeil — public-data OSINT CLI by Mr Mohsin Raza")
    parser.add_argument("cmd", nargs="?", choices=["username", "email", "domain", "ip", "phone", "person", "image", "crypto", "github", "sweep", "dorks", "menu"])
    parser.add_argument("target", nargs="*")
    parser.add_argument("--report", action="store_true", help="save HTML+JSON report")
    parser.add_argument("--fast", action="store_true", help="username: top 250 platforms")
    parser.add_argument("--cat", help="category filter (username / dorks)")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--no-anim", action="store_true")
    parser.add_argument("--token", help="GitHub API token for github option; saved locally, never printed")
    parser.add_argument("--no-token", action="store_true", help="github: do not ask for an API token")
    args = parser.parse_args()
    if not args.cmd or args.cmd == "menu":
        menu()
        return
    if not args.target:
        parser.error("target required, example: python argusveil.py github torvalds")
    target = " ".join(args.target)
    mapping = {"username": "1", "email": "2", "domain": "3", "ip": "4", "phone": "5", "person": "6", "image": "7", "crypto": "8", "github": "9", "sweep": "10", "dorks": "11"}
    choice = mapping[args.cmd]
    target, error = validate(choice, target)
    if error:
        bad(error)
        sys.exit(2)
    banner(animate=not args.no_anim)
    typing(f"  ❯ {args.cmd} {target}")
    save_history({"option": args.cmd, "target": target})
    result = run(choice, target, fast=args.fast, cat=args.cat, limit=args.limit, token=args.token, ask_token=(choice == "9" and not args.no_token and not args.token))
    if args.report and result:
        j, h = report.save(result, f"{args.cmd} {target}")
        ok(f"Reports saved: {j} · {h}")
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n  Bye.")
