import urllib.parse, hashlib
from .net import jget,fetch,gh_headers
from .ui import *
def q(s): return urllib.parse.quote(str(s),safe="")
from .github_osint import github
def keybase(user):
    s,d=jget(f"https://keybase.io/_/api/1.0/user/lookup.json?usernames={q(user)}")
    if not d or not d.get("them") or not d["them"][0]: return None
    u=d["them"][0]; section(f" {user}")
    prof=u.get("profile") or {}
    kv("Full name",prof.get("full_name")); kv("Location",prof.get("location")); kv("Bio",prof.get("bio"))
    proofs=(u.get("proofs_summary") or {}).get("all") or []
    if proofs:
        info("Cryptographically linked accounts (proofs):")
        for p in proofs: print(f"    {col('✓','green')} {p.get('proof_type')}: {p.get('nametag')}  {p.get('service_url') or ''}")
    return u
def hackernews(user):
    s,d=jget(f"https://hacker-news.firebaseio.com/v0/user/{q(user)}.json")
    if not d: return None
    section(f" {user}")
    kv("Karma",d.get("karma")); kv("About",(d.get("about") or "")[:200]); kv("Submissions",len(d.get("submitted") or []))
    return d
def gitlab(user):
    s,d=jget(f"https://gitlab.com/api/v4/users?username={q(user)}")
    if not isinstance(d,list) or not d: return None
    u=d[0]; section(f" {user}")
    for k,l in [("name","Name"),("state","State"),("created_at","Joined"),("web_url","Profile")]: kv(l,u.get(k))
    return u
def dockerhub(user):
    s,d=jget(f"https://hub.docker.com/v2/users/{q(user)}/")
    if s!=200 or not d: return None
    section(f" {user}")
    for k,l in [("full_name","Name"),("company","Company"),("location","Location"),("date_joined","Joined")]: kv(l,d.get(k))
    s,r=jget(f"https://hub.docker.com/v2/repositories/{q(user)}/?page_size=5")
    if r and r.get("results"):
        info("Images: "+", ".join(x["name"]+f" (⬇{x.get('pull_count',0)})" for x in r["results"]))
    return d
def npm(user):
    s,d=jget(f"https://registry.npmjs.org/-/v1/search?text=maintainer:{q(user)}&size=10")
    objs=(d or {}).get("objects") or []
    if not objs: return None
    section(f"📦 npm packages by maintainer:{user} ({d.get('total')})")
    for o in objs:
        p=o["package"]; print(f"    {col('▸','green')} {p['name']:<30} v{p.get('version')}  {(p.get('description') or '')[:55]}")
    return d
def chess(user):
    s,d=jget(f"https://api.chess.com/pub/player/{q(user.lower())}")
    if s!=200 or not d: return None
    section(f" {user}")
    for k,l in [("name","Name"),("location","Location"),("followers","Followers"),("status","Status"),("url","Profile")]: kv(l,d.get(k))
    s,st=jget(f"https://api.chess.com/pub/player/{q(user.lower())}/stats")
    if st:
        for mode in ("chess_rapid","chess_blitz","chess_bullet"):
            m=st.get(mode) or {}; last=(m.get("last") or {}).get("rating")
            if last: kv(mode.replace("chess_","").title()+" rating",last)
    return d
def lichess(user):
    s,d=jget(f"https://lichess.org/api/user/{q(user)}")
    if s!=200 or not d or d.get("disabled"): return None
    section(f" {user}")
    kv("Title",d.get("title")); kv("Online",d.get("online"))
    perfs=d.get("perfs") or {}
    for mode in ("rapid","blitz","bullet","puzzle"):
        if perfs.get(mode): kv(mode.title(),perfs[mode].get("rating"))
    prof=d.get("profile") or {}; kv("Location",prof.get("location")); kv("Bio",(prof.get("bio") or "")[:150])
    return d
def stackexchange(user):
    s,d=jget(f"https://api.stackexchange.com/2.3/users?inname={q(user)}&site=stackoverflow&pagesize=5")
    items=(d or {}).get("items") or []
    if not items: return None
    section(f"📚 Stack Overflow users matching '{user}'")
    for u in items: print(f"    {col('▸','green')} {u.get('display_name'):<24} rep {u.get('reputation')}  {u.get('location') or ''}  {u.get('link')}")
    return d
def gravatar_email(email):
    h=hashlib.md5(email.strip().lower().encode()).hexdigest()
    s,d=jget(f"https://gravatar.com/{h}.json")
    if s!=200 or not d: return None
    e=(d.get("entry") or [{}])[0]
    section("Gravatar profile")
    kv("Display name",e.get("displayName")); kv("Username",e.get("preferredUsername"))
    kv("About",(e.get("aboutMe") or "")[:200]); kv("Location",e.get("currentLocation"))
    for a in e.get("accounts") or []: print(f"    {col('✓','green')} {a.get('shortname')}: {a.get('url')}")
    kv("Avatar",f"https://gravatar.com/avatar/{h}?s=400")
    return e
def enrich_username(user):
    out={}
    for fn in (keybase,hackernews,gitlab,dockerhub,npm,chess,lichess,stackexchange):
        try:
            r=fn(user)
            if r: out[fn.__name__]=r
        except Exception as e: warn(f"{fn.__name__}: {e}")
    return out
