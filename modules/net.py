import urllib.request, urllib.error, json, ssl, gzip, os, time, hashlib
UA = "ArgusVeil (OSINT CLI by Mr Mohsin Raza; public-data research; +https://mrmohsinraza.github.io)"
_cache = {}
CACHE_FILE = os.path.join(os.path.dirname(__file__), "..", ".argusveil_cache.json")
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "..", ".argusveil_config.json")
_RUNTIME_TOKEN = None
def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}
def save_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            os.chmod(CONFIG_FILE, 0o600)
        except Exception:
            pass
        return True
    except Exception:
        return False
def set_github_token(token, save=False):
    global _RUNTIME_TOKEN
    token = str(token).strip() if token else None
    _RUNTIME_TOKEN = token or None
    if save:
        data = load_config()
        if token:
            data["github_token"] = token
        else:
            data.pop("github_token", None)
        return save_config(data)
    return True
def github_token():
    return _RUNTIME_TOKEN or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or load_config().get("github_token")
def _disk_load():
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _disk_save(store):
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(store, f)
    except Exception:
        pass
def fetch(url, timeout=10, headers=None, data=None, method=None, raw=False, cache=0, limit=4000000, retries=1):
    auth = (headers or {}).get("Authorization", "")
    key = hashlib.sha256((url + str(data) + hashlib.sha256(auth.encode()).hexdigest()).encode()).hexdigest()
    if cache and key in _cache and time.time() - _cache[key][0] < cache:
        return _cache[key][1]
    if cache and not raw and data is None:
        store = _disk_load()
        hit = store.get(key)
        if hit and time.time() - hit[0] < cache:
            result = (hit[1], hit[2], hit[3], hit[4])
            _cache[key] = (time.time(), result)
            return result
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "gzip"}
    if headers:
        h.update(headers)
    result = (0, "not attempted", {}, url)
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
                body = r.read(limit)
                if r.headers.get("Content-Encoding") == "gzip":
                    try:
                        body = gzip.decompress(body)
                    except Exception:
                        pass
                result = (r.status, body if raw else body.decode("utf-8", "ignore"), dict(r.headers), r.geturl())
        except urllib.error.HTTPError as e:
            try:
                body = e.read(600000)
            except Exception:
                body = b""
            if e.headers and e.headers.get("Content-Encoding") == "gzip":
                try:
                    body = gzip.decompress(body)
                except Exception:
                    pass
            result = (e.code, body if raw else body.decode("utf-8", "ignore"), dict(e.headers or {}), url)
        except Exception as e:
            result = (0, str(e), {}, url)
        if result[0] in (429, 502, 503) and attempt < retries:
            time.sleep(1.2 * (attempt + 1))
            continue
        break
    if cache and result[0] == 200:
        _cache[key] = (time.time(), result)
        if not raw and data is None and len(str(result[1])) < 900000:
            store = _disk_load()
            store[key] = [time.time(), result[0], result[1], result[2], result[3]]
            if len(store) > 300:
                for old in sorted(store, key=lambda k: store[k][0])[:80]:
                    store.pop(old, None)
            _disk_save(store)
    return result
def jget(url, timeout=10, headers=None, cache=300, retries=1):
    s, b, h, u = fetch(url, timeout, headers, cache=cache, retries=retries)
    try:
        return s, json.loads(b)
    except Exception:
        return s, None
def gh_headers():
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    token = github_token()
    if token:
        h["Authorization"] = "Bearer " + token
    return h
def doh(name, rtype):
    import urllib.parse
    from concurrent.futures import ThreadPoolExecutor, as_completed
    qname = urllib.parse.quote(name)
    providers = [
        (f"https://cloudflare-dns.com/dns-query?name={qname}&type={rtype}", {"Accept": "application/dns-json"}),
        (f"https://dns.google/resolve?name={qname}&type={rtype}", None),
        (f"https://dns.sb/dns-query?name={qname}&type={rtype}", {"Accept": "application/dns-json"}),
        (f"https://dns.nextdns.io/dns-query?name={qname}&type={rtype}", {"Accept": "application/dns-json"}),
    ]
    def ask(provider):
        url, headers = provider
        s, d = jget(url, timeout=6, headers=headers, cache=600, retries=0)
        if d and isinstance(d, dict) and "Answer" in d:
            return [a.get("data", "") for a in d.get("Answer", [])]
        if d and isinstance(d, dict) and d.get("Status") == 0:
            return []
        return None
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(ask, provider) for provider in providers]
        for future in as_completed(futures):
            try:
                answer = future.result()
            except Exception:
                answer = None
            if answer:
                return answer
    return []
