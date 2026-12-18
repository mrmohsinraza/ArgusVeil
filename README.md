<div align="center">

# 👁 ARGUSVEIL

### See everything public. Reveal nothing private.

**A powerful multi-feature OSINT CLI tool in pure Python — username hunt across 610 platforms, email OSINT, domain reconnaissance, IP intelligence, phone lookup, person search, ExifTool-style image EXIF & GPS analysis, crypto wallet tracking, GitHub deep profile, and a 150-template dork builder. One terminal. No installs. No API keys required.**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-00e676?style=for-the-badge)](LICENSE)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(stdlib%20only)-00bfa5?style=for-the-badge)](#installation)
[![Platforms](https://img.shields.io/badge/Username%20Platforms-610-7c4dff?style=for-the-badge)](#features)
[![Author](https://img.shields.io/badge/Author-Mr%20Mohsin%20Raza-0d1117?style=for-the-badge&logo=github)](https://github.com/mrmohsinraza)

![ArgusVeil terminal menu](screenshots/output.png)

*ArgusVeil — OSINT tool by [Mr Mohsin Raza](https://mrmohsinraza.github.io), BS Cyber Security student at University of Central Punjab (UCP), Lahore, Pakistan.*

</div>

---

## What is ArgusVeil?

**ArgusVeil** is an all-in-one **open-source intelligence (OSINT) command-line tool** for security researchers, bug bounty hunters, CTF players, and anyone who wants to audit their own digital footprint. Named after **Argus**, the many-eyed giant of Greek mythology who saw everything, and the **veil** of privacy — ArgusVeil finds what is already public and never touches private data.

Instead of installing ten different tools (a username checker here, an EXIF reader there, a domain recon script somewhere else), ArgusVeil combines the most-used OSINT workflows — researched from the [OSINT Framework](https://osintframework.com/) (33 categories, 1,423 tools), OSINT4ALL (78 categories), Sherlock, Maigret, Holehe, WhatsMyName, and ExifTool — into **one fast, animated, premium terminal interface** written in **pure Python standard library**. If Python runs on your machine, ArgusVeil runs. Nothing to `pip install`, ever.

## Features

| # | Module | What it does |
|---|--------|--------------|
| 1 | 👤 **Username Hunt** | Checks a username across **610 platforms** with dual-signal detection (HTTP status **and** presence string, the WhatsMyName method) to cut false positives. Concurrent scanning with live progress, category filters, `--fast` top-250 mode, and real profile extraction from GitHub, Keybase (cryptographic proofs), Hacker News, GitLab, Docker Hub, npm, Chess.com, Lichess, and Stack Overflow. Bot-blocked sites are reported as *blocked*, never as "not found". |
| 2 | 📧 **Email OSINT** | Searches the **exact address you type** — dots and plus-tags preserved. Validation, disposable-domain detection (~600 domains), provider identification, MX fingerprinting, SPF / DMARC / DKIM (20 selectors) / MTA-STS / TLS-RPT / BIMI checks, domain age, Gravatar profile, GitHub public-email search, Keybase, PGP keyservers, Have I Been Pwned domain breaches, username pivots, and an exposure score. |
| 3 | 🌐 **Domain OSINT** | Full DNS (all record types + DNSSEC), WHOIS/RDAP age & expiry, hosting ASN, subdomain discovery (crt.sh + passive + common names) with wildcard detection, **subdomain takeover fingerprints for 50+ services**, WAF/CDN detection, 50-technology fingerprinting, security-header grade A–F, cookie/CORS checks, TLS certificate & SANs, favicon MD5 + Shodan mmh3 hash, robots.txt / security.txt / sitemap, Wayback Machine, urlscan, and Common Crawl history. |
| 4 | 📍 **IP OSINT** | IPv4/IPv6 classification, geolocation + ASN from two sources, RDAP, BGP prefixes, **Shodan InternetDB open ports & CVEs**, GreyNoise classification, 8 DNS blocklists, Tor exit-node check, reverse/forward DNS, and an authorized-use port check with banner grabbing. |
| 5 | 📱 **Phone OSINT** | 125 country codes, number validation, E.164 / international / national formats, carrier & line-type heuristics (including 61 Pakistani carrier prefixes — Jazz, Zong, Ufone, Telenor — and 292 US area codes), timezone, and WhatsApp / Telegram / Signal links. |
| 6 | 🔎 **Person Search** | Real results from Wikipedia, DuckDuckGo, and Bing, plus GitHub/Keybase lookup, username guesses, and categorized social-media search links — with honest confidence notes. |
| 7 | 🖼 **Image EXIF** | An **ExifTool-style metadata engine** (2,000+ lines): grouped output `[File] [EXIF] [GPS] [XMP] [IPTC] [MakerNotes] [ICC] [Thumbnail] [Composite]` for JPEG, TIFF, PNG, WebP, GIF, BMP, HEIC, and MP4. **GPS location panel** with decimal + DMS coordinates, altitude, and Google Maps / OpenStreetMap links, embedded-thumbnail extraction, edit-detection hints, privacy-risk scoring, and reverse-image-search links. |
| 8 | ₿ **Crypto Wallet** | BTC, ETH, LTC, DOGE, TRON, SOL, and XRP with checksum validation (base58check, bech32, EIP-55), live balance + USD value, total received/sent, recent transactions with fees, UTXO analysis, first/last activity, dormancy & whale analysis, ENS names, and explorer links. Multiple explorer fallbacks per chain. |
| 9 | 🐙 **GitHub Deep Profile** | Identity, stats, repositories with stars/languages, organizations, recent activity, public SSH/GPG keys, commit emails from public events, and contribution count. **Asks if you want to add a GitHub API token** (optional — 5,000 calls/hour instead of 60; saved locally, never printed). Works without one via automatic public-web fallback. |
| 10 | ⚡ **Full Sweep** | Email analysis, then an automatic username hunt on the exact local part of the address. |
| 11 | 🎯 **Dork Builder** | **150 categorized search dorks** across 15 categories (identity, files, exposed directories, login/admin panels, config mentions, cameras, code leaks, cloud buckets, domain recon…) with ready Google / Bing / DuckDuckGo URLs and `--cat` filtering. |

Plus: **HTML + JSON reports** (`--report`), search history (`h` in the menu), disk caching, graceful error handling everywhere, and a clean premium cyan/white terminal UI with braille spinners and thin progress bars — no rainbow mess.

## Installation

Requirements: **Python 3.8+**. That is all. ArgusVeil uses only the Python standard library.

```bash
git clone https://github.com/mrmohsinraza/ArgusVeil.git
cd ArgusVeil
python argusveil.py
```

Windows users: `py argusveil.py` works too. No `pip install`, no virtualenv, no API keys required.

## Usage

Interactive menu (recommended — every option shows a description and example):

```bash
python argusveil.py
```

Direct commands:

```bash
python argusveil.py username mrmohsinraza --fast        # 610 platforms, top-250 fast mode
python argusveil.py email ali.raza66@gmail.com --report # exact address, dots preserved
python argusveil.py domain example.com                  # DNS, subdomains, takeover, TLS
python argusveil.py ip 8.8.8.8                          # geo, ASN, Shodan CVEs, Tor check
python argusveil.py phone +923001234567                 # country, carrier, formats
python argusveil.py person "Linus Torvalds"             # Wikipedia + web results
python argusveil.py image photo.jpg                     # EXIF + GPS location panel
python argusveil.py crypto 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa
python argusveil.py github torvalds                     # asks about optional API token
python argusveil.py github torvalds --token YOUR_TOKEN  # saved locally, never printed
python argusveil.py github torvalds --no-token          # skip the token question
python argusveil.py sweep name@example.com --report     # email → username hunt
python argusveil.py dorks example.com                   # 150 categorized dorks
```

Useful flags: `--report` saves HTML+JSON, `--fast` limits username hunt to the top 250 platforms, `--cat <category>` filters username/dork categories, `--limit N` caps platforms checked, `--no-anim` disables animation.

### GitHub API token (optional)

GitHub results come via the GitHub API. Without a token you get 60 API calls/hour per IP; ArgusVeil then falls back to public github.com pages automatically, so nothing breaks. When you run the GitHub option, ArgusVeil **asks** whether you want to add a free personal access token (5,000 calls/hour, more complete results). Press Enter to skip. If you paste one, it is saved only in a local `.argusveil_config.json` file (permissions `600`), never printed and never shared. Create a token with **no scopes** for public data at <https://github.com/settings/tokens>. You can also pass `--token` once, set the `GITHUB_TOKEN` environment variable, or use `--no-token` to never be asked.

## Screenshots

![ArgusVeil main menu](screenshots/output.png)

*Main menu — clean premium terminal design, every module one keypress away.*

## How it compares

| Capability | ArgusVeil | Sherlock | Holehe | ExifTool |
|---|:---:|:---:|:---:|:---:|
| Username platforms | **610** | 481 | — | — |
| Dual-signal detection | ✅ | partial | — | — |
| Email OSINT (exact address) | ✅ | — | reset-probing | — |
| Domain / IP / phone / person | ✅ | — | — | — |
| EXIF + GPS location panel | ✅ | — | — | ✅ |
| Crypto wallet tracking | ✅ | — | — | — |
| GitHub deep profile | ✅ | — | — | — |
| Dork builder (150) | ✅ | — | — | — |
| Zero dependencies | ✅ | ❌ | ❌ | ❌ |
| HTML + JSON reports | ✅ | partial | — | — |

ArgusVeil deliberately does **not** do password-reset probing, leaked-password lookups, or private-data aggregation. Public data only.

## Ethics & responsible use

ArgusVeil is built for **authorized research**: checking your own digital footprint, CTFs, bug bounty programs, security awareness, and investigations you have permission to perform.

- Public data only — no leaked passwords, no private personal data, no account probing.
- Same username ≠ same person. Always cross-check photos, bios, and links before concluding anything.
- Some sites bot-block datacenter IPs; those results are labeled *blocked*, never *not found*.
- Only port-check IPs you own or are authorized to test.
- GPS data in photos is powerful: strip metadata before sharing your own images (`exiftool -all= photo.jpg`).

You are responsible for how you use this tool. Respect privacy, platform terms, and the law in your country.

## Author

**Mr Mohsin Raza** — BS Cyber Security student at University of Central Punjab (UCP), Lahore, Pakistan. Building red-team and OSINT tools in public: network reconnaissance, Linux, Python, and web security.

- 🌐 Portfolio: <https://mrmohsinraza.github.io>
- 🐙 GitHub: <https://github.com/mrmohsinraza>
- 💼 LinkedIn: <https://www.linkedin.com/in/mr-mohsinraza/>
- 📧 Email: sheikhmohsinraza.11@gmail.com

Also by the author: [NetVanguard](https://github.com/mrmohsinraza/netvanguard) — Python network reconnaissance & vulnerability scanner.

If ArgusVeil helped you, a ⭐ on the repo means a lot.

## License

MIT © Mohsin Raza — see [LICENSE](LICENSE).

---

<sub>Keywords: OSINT tool, open source intelligence, username checker, Sherlock alternative, email OSINT, reverse email lookup, domain reconnaissance, subdomain enumeration, IP lookup, phone number lookup, EXIF viewer, GPS metadata, crypto wallet tracker, GitHub OSINT, Google dorks, Python CLI, cyber security tool, bug bounty, CTF, digital footprint, Mr Mohsin Raza, UCP Lahore.</sub>
