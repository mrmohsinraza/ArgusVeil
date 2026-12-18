import re, urllib.parse, collections, datetime, getpass, sys
from .net import jget, fetch, gh_headers, github_token, set_github_token
from .ui import *
def normalize(user):
    user = str(user).strip()
    user = re.sub(r"^https?://(www\.)?github\.com/", "", user, flags=re.I)
    user = user.strip("/@ ").split("/")[0].split("?")[0]
    return user
def q(s):
    return urllib.parse.quote(str(s), safe="")
def clean_html(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", text).strip()
def scrape_profile(user):
    s, body, h, final = fetch(f"https://github.com/{q(user)}", timeout=12, cache=900, headers={"Accept": "text/html"})
    if s == 404:
        return None, 404
    if s != 200 or not body:
        return None, s
    if "Sign in to GitHub" in body and 'itemprop="name"' not in body and "vcard-fullname" not in body:
        return None, s
    d = {"login": user, "html_url": f"https://github.com/{user}", "_source": "html"}
    m = re.search(r'itemprop="name"[^>]*>(.*?)</span>', body, re.S) or re.search(r'class="p-name vcard-fullname[^"]*"[^>]*>(.*?)</span>', body, re.S)
    if m:
        d["name"] = clean_html(m.group(1))
    m = re.search(r'data-bio-text="([^"]*)"', body) or re.search(r'class="p-note user-profile-bio[^"]*"[^>]*>(.*?)</div>', body, re.S)
    if m:
        d["bio"] = clean_html(m.group(1))
    for prop, key in [("worksFor", "company"), ("homeLocation", "location")]:
        m = re.search(r'itemprop="' + prop + r'"[^>]*aria-label="[^:]*: ([^"]+)"', body)
        if not m:
            m = re.search(r'itemprop="' + prop + r'".*?<span class="p-label">(.*?)</span>', body, re.S)
        if m:
            d[key] = clean_html(m.group(1))
    m = re.search(r'itemprop="url".*?<a[^>]*href="([^"]+)"', body, re.S)
    if m:
        d["blog"] = m.group(1)
    m = re.search(r'href="https://twitter\.com/([A-Za-z0-9_]+)"', body) or re.search(r'href="https://x\.com/([A-Za-z0-9_]+)"', body)
    if m:
        d["twitter_username"] = m.group(1)
    for label, key in [("followers", "followers"), ("following", "following")]:
        m = re.search(r'href="(?:https://github\.com)?/' + re.escape(user) + r'\?tab=' + label + r'"[^>]*>.*?<span[^>]*>([\d.,k]+)</span>', body, re.S | re.I)
        if m:
            d[key] = m.group(1)
    m = re.search(r'Repositories\s*<span[^>]*>([\d,]+)</span>', body) or re.search(r'itemprop="name"[^>]*>Repositories', body)
    if m and m.lastindex:
        d["public_repos"] = m.group(1)
    m = re.search(r'avatars\.githubusercontent\.com/u/(\d+)', body)
    if m:
        d["id"] = int(m.group(1))
        d["avatar_url"] = f"https://avatars.githubusercontent.com/u/{m.group(1)}?v=4"
    m = re.search(r'Joined GitHub on ([A-Za-z]+ \d+, \d+)', body)
    if m:
        d["created_at"] = m.group(1)
    orgs = sorted(set(re.findall(r'href="/orgs/([A-Za-z0-9-]+)/people"', body)))
    if orgs:
        d["orgs"] = orgs
    return d, 200
def scrape_repos(user):
    s, body, h, final = fetch(f"https://github.com/{q(user)}?tab=repositories", timeout=12, cache=900, headers={"Accept": "text/html"})
    repos = []
    if s != 200:
        return repos
    for block in re.findall(r'<li[^>]*itemprop="owns".*?</li>', body, re.S):
        m = re.search(r'href="/' + re.escape(user) + r'/([A-Za-z0-9_.-]+)" itemprop="name codeRepository"', block)
        if not m:
            m = re.search(r'itemprop="name codeRepository"[^>]*>\s*([A-Za-z0-9_.-]+)', block)
        if not m:
            continue
        name = m.group(1)
        desc = re.search(r'itemprop="description"[^>]*>(.*?)</p>', block, re.S)
        lang = re.search(r'itemprop="programmingLanguage"[^>]*>([^<]+)<', block)
        stars = re.search(r'octicon-star.*?</svg>\s*([\d,]+)', block, re.S)
        forks = re.search(r'/' + re.escape(name) + r'/forks"[^>]*>.*?</svg>\s*([\d,]+)', block, re.S)
        updated = re.search(r'Updated <relative-time[^>]*datetime="([^"]+)"', block)
        repos.append({"name": name, "description": clean_html(desc.group(1)) if desc else "", "language": lang.group(1) if lang else "", "stargazers_count": stars.group(1) if stars else "0", "forks_count": forks.group(1) if forks else "0", "updated_at": updated.group(1)[:10] if updated else "", "html_url": f"https://github.com/{user}/{name}", "fork": "Forked from" in block})
    return repos
def atom_activity(user):
    s, body, h, final = fetch(f"https://github.com/{q(user)}.atom", timeout=10, cache=900)
    events = []
    if s != 200:
        return events
    for entry in re.findall(r"<entry>(.*?)</entry>", body, re.S)[:10]:
        title = re.search(r"<title[^>]*>(.*?)</title>", entry, re.S)
        updated = re.search(r"<updated>([^<]+)</updated>", entry)
        link = re.search(r'<link[^>]*href="([^"]+)"', entry)
        events.append({"date": (updated.group(1)[:10] if updated else ""), "title": clean_html(title.group(1)) if title else "", "url": link.group(1) if link else ""})
    return events
def ensure_token(cli_token=None, interactive=True):
    if cli_token:
        set_github_token(cli_token, save=True)
        ok("GitHub API token saved locally in .argusveil_config.json (never printed). Results will come via the GitHub API at the higher rate limit.")
        return True
    existing = github_token()
    if not interactive or not sys.stdin.isatty():
        return bool(existing)
    section("GitHub API token (optional)")
    info("GitHub results come via the GitHub API. Without a token: 60 API calls/hour per IP.")
    info("With a free personal access token: 5,000 calls/hour and more complete results.")
    info("Create one (no scopes needed for public data): https://github.com/settings/tokens")
    try:
        if existing:
            info("A saved token was found. Press Enter to keep using it, paste a new token to replace it, or type 'none' to remove it.")
            entered = getpass.getpass("  GitHub API token [Enter = keep saved]: ").strip()
            if not entered:
                ok("Using saved GitHub API token.")
                return True
            if entered.lower() == "none":
                set_github_token(None, save=True)
                warn("Saved token removed. Continuing without a token; web fallback stays available.")
                return False
        else:
            entered = getpass.getpass("  Paste GitHub API token, or press Enter to skip: ").strip()
            if not entered:
                info("Skipped. Continuing without a token; if the API limit is hit, public web fallback is used.")
                return False
    except (EOFError, KeyboardInterrupt):
        print()
        info("Skipped. Continuing without a token.")
        return bool(existing)
    set_github_token(entered, save=True)
    ok("Token saved locally in .argusveil_config.json (never printed, never shared).")
    return True
def github(user, token=None, ask_token=False):
    user = normalize(user)
    if ask_token or token:
        ensure_token(cli_token=token, interactive=ask_token)
    section(f"GitHub deep profile — {user}")
    if not re.match(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$", user):
        bad("Invalid GitHub username. Example: torvalds or https://github.com/torvalds")
        return {}
    result = {"username": user}
    with spinner("Contacting GitHub"):
        s, d = jget(f"https://api.github.com/users/{q(user)}", headers=gh_headers(), cache=900)
        rate_limited = s in (403, 429) and (not d or "rate limit" in str(d.get("message", "")).lower() or s == 429)
        if s != 200 or not isinstance(d, dict) or "login" not in d:
            if rate_limited:
                warn("GitHub API rate limit reached (60/hr per IP without token). Switching to public web profile — no data lost.")
                info("Tip: add a GitHub API token when prompted (or use --token) for 5,000 API calls/hr.")
            elif s == 404:
                scraped, ss = scrape_profile(user)
                if not scraped:
                    bad(f"No GitHub user named '{user}' (API and web both 404). Check spelling — GitHub names are exact.")
                    return {}
                d = scraped
            else:
                warn(f"GitHub API returned HTTP {s}. Switching to public web profile.")
                scraped, ss = scrape_profile(user)
                if not scraped:
                    bad(f"Could not load GitHub profile (web HTTP {ss}). Check connection and username.")
                    return {}
                d = scraped
            if rate_limited or s not in (200, 404):
                scraped, ss = scrape_profile(user)
                if scraped:
                    d = scraped
                elif ss == 404:
                    bad(f"No GitHub user named '{user}'. Check spelling.")
                    return {}
                else:
                    bad(f"GitHub web profile unavailable (HTTP {ss}). Try again in a few minutes.")
                    return {}
    source = "GitHub API" if d.get("_source") != "html" else "github.com public page (API fallback)"
    info(f"Source: {source}")
    joined = str(d.get("created_at") or "")
    age = ""
    try:
        created = datetime.datetime.strptime(joined[:10], "%Y-%m-%d").date()
        age = f" ({(datetime.date.today() - created).days // 365} years on GitHub)"
    except Exception:
        pass
    panel("Identity", [("Name", d.get("name")), ("Username", "@" + str(d.get("login", user))), ("Bio", d.get("bio")), ("Company", d.get("company")), ("Location", d.get("location")), ("Website", d.get("blog")), ("Twitter/X", ("@" + d["twitter_username"]) if d.get("twitter_username") else None), ("Email (public)", d.get("email")), ("Joined", joined[:10] + age if joined else None), ("Profile", d.get("html_url")), ("Avatar", d.get("avatar_url")), ("User ID", d.get("id")), ("Type", d.get("type")), ("Hireable", d.get("hireable"))])
    panel("Stats", [("Public repos", d.get("public_repos")), ("Followers", d.get("followers")), ("Following", d.get("following")), ("Public gists", d.get("public_gists")), ("Organizations", ", ".join(d.get("orgs") or []))])
    result["profile"] = {k: v for k, v in d.items() if k != "_source"}
    repos = []
    orgs = d.get("orgs") or []
    events = []
    emails = set()
    if d.get("_source") != "html":
        with spinner("Loading repositories, organizations, activity"):
            s, repo_data = jget(f"https://api.github.com/users/{q(user)}/repos?sort=pushed&per_page=100", headers=gh_headers(), cache=900)
            if isinstance(repo_data, list):
                repos = repo_data
            s, org_data = jget(f"https://api.github.com/users/{q(user)}/orgs", headers=gh_headers(), cache=900)
            if isinstance(org_data, list) and org_data:
                orgs = [o.get("login") for o in org_data]
            s, event_data = jget(f"https://api.github.com/users/{q(user)}/events/public?per_page=30", headers=gh_headers(), cache=600)
            if isinstance(event_data, list):
                for e in event_data:
                    payload = e.get("payload") or {}
                    for commit in payload.get("commits") or []:
                        author = commit.get("author") or {}
                        if author.get("email"):
                            emails.add(author["email"])
                    events.append({"date": str(e.get("created_at", ""))[:10], "title": f"{e.get('type')} · {(e.get('repo') or {}).get('name', '')}", "url": ""})
    if not repos:
        with spinner("Loading repositories from public page"):
            repos = scrape_repos(user)
    if orgs:
        info("Organizations: " + ", ".join(orgs))
        result["orgs"] = orgs
    if repos:
        def stars_of(r):
            try:
                return int(str(r.get("stargazers_count") or 0).replace(",", ""))
            except Exception:
                return 0
        own = [r for r in repos if not r.get("fork")]
        langs = collections.Counter(r.get("language") for r in own if r.get("language"))
        total_stars = sum(stars_of(r) for r in own)
        section(f"Repositories ({len(repos)} loaded · {len(own)} original · {total_stars} total stars)")
        if langs:
            info("Languages: " + " · ".join(f"{k} ×{v}" for k, v in langs.most_common(8)))
        top = sorted(repos, key=stars_of, reverse=True)[:12]
        table(["Repository", "Stars", "Forks", "Language", "Updated", "Description"], [[r.get("name"), stars_of(r), r.get("forks_count", 0), r.get("language") or "-", str(r.get("pushed_at") or r.get("updated_at") or "")[:10], (r.get("description") or "")[:64]] for r in top])
        result["repositories"] = [{"name": r.get("name"), "stars": stars_of(r), "language": r.get("language"), "url": r.get("html_url"), "description": r.get("description")} for r in repos]
        result["languages"] = dict(langs)
    else:
        info("No public repositories listed.")
    s, keys, h, final = fetch(f"https://github.com/{q(user)}.keys", timeout=8, cache=3600)
    if s == 200 and keys.strip():
        lines = [line for line in keys.strip().splitlines() if line.strip()]
        section("Public SSH keys")
        for line in lines:
            parts = line.split()
            ok(f"{parts[0]} · {len(line)} chars · fingerprint material {parts[1][:24]}…" if len(parts) > 1 else line[:60])
        result["ssh_keys"] = len(lines)
    s, gpg, h, final = fetch(f"https://github.com/{q(user)}.gpg", timeout=8, cache=3600)
    if s == 200 and "PGP PUBLIC KEY" in gpg:
        ok("Public GPG key published on GitHub")
        result["gpg_key"] = True
    if not events:
        events = atom_activity(user)
    if events:
        section("Recent public activity")
        for e in events[:10]:
            print(f"  {col(e['date'], 'grey')}  {e['title'][:96]}")
        result["activity"] = events[:10]
    if emails:
        section("Commit emails seen in public events")
        for email in sorted(emails):
            if "noreply.github.com" in email:
                info(email + " (GitHub privacy relay)")
            else:
                warn(email)
        result["commit_emails"] = sorted(emails)
    s, contrib, h, final = fetch(f"https://github.com/users/{q(user)}/contributions", timeout=10, cache=900, headers={"Accept": "text/html"})
    if s == 200:
        m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", contrib)
        if m:
            kv("Contributions (last year)", m.group(1))
            result["contributions_last_year"] = m.group(1)
    return result
