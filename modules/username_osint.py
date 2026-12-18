import json,os,urllib.parse
from concurrent.futures import ThreadPoolExecutor,as_completed
from .net import fetch
from .ui import *
from . import profiles
DATA=os.path.join(os.path.dirname(__file__),"..","data","sites.json")
def load_sites(cat=None,limit=None):
    sites=json.load(open(DATA,encoding="utf-8"))
    if cat: sites=[s for s in sites if s.get("cat")==cat]
    pop=["GitHub","GitLab","Reddit","Twitter","Instagram","Facebook","YouTube","TikTok","LinkedIn","Pinterest","Twitch","Steam","Spotify","SoundCloud","Medium","Dev.to","HackerNews","Keybase","DockerHub","npm","PyPi","Chess","Lichess","StackOverflow","Telegram","Discord","Snapchat","Vimeo","Flickr","Behance","Dribbble","Codepen","Replit","Kaggle","LeetCode","HackerRank","Codeforces","Trello","Notion","Patreon","Ko-fi","BuyMeACoffee","ProductHunt","AngelList","Crunchbase","Goodreads","Letterboxd","Last.fm","Bandcamp","Mixcloud","DeviantArt","ArtStation","500px","Unsplash","Wikipedia","WordPress","Blogger","Tumblr","Mastodon","Bluesky","Threads","Quora","SlideShare","Scribd","Issuu","About.me","Linktree","Gravatar","Disqus","Foursquare","TripAdvisor","Airbnb","Etsy","eBay","Amazon","Fiverr","Upwork","Freelancer","Xing","VK","OK","Weibo","Zhihu","Bilibili","NicoVideo","Pixiv","Roblox","Minecraft","Fortnite","PUBG","Xbox","PlayStation","Nintendo","GOG","itch.io","GameJolt","Speedrun","Twitch","Kick","Rumble","Odysee","BitChute","Gab","Parler","Gettr","TruthSocial","Minds","MeWe","Ello","Diaspora","Friendica","Hubzilla","Pleroma"]
    rank={n.lower():i for i,n in enumerate(pop)}
    sites.sort(key=lambda s:rank.get(s["name"].lower(),999))
    return sites[:limit] if limit else sites
def check(site,user,timeout=4):
    url=site["uri_check"].replace("{account}",urllib.parse.quote(user,safe=""))
    s,body,h,final=fetch(url,timeout=timeout,limit=250000)
    if s==0: return (site,url,"error",body[:60])
    if s in (403,429,999): return (site,url,"blocked",f"HTTP {s}")
    e_ok=(s==site.get("e_code")) and (not site.get("e_string") or site["e_string"] in body)
    m_ok=(s==site.get("m_code")) and (not site.get("m_string") or site["m_string"] in body)
    if e_ok and not m_ok: return (site,url,"found","")
    if m_ok: return (site,url,"notfound","")
    if s==404: return (site,url,"notfound","")
    return (site,url,"unknown",f"HTTP {s}")
def hunt(user,cat=None,limit=None,threads=100,fast=False,enrich=True):
    sites=load_sites(cat,limit or (250 if fast else None))
    section(f"Username hunt — '{user}' across {len(sites)} platforms (dual-signal detection)")
    info("Found = status code AND presence string match (WhatsMyName method). Blocked ≠ not found.")
    prog=Progress(len(sites),"Hunting")
    found=[];blocked=[];unknown=0
    with ThreadPoolExecutor(max_workers=threads) as ex:
        futs={ex.submit(check,s,user):s for s in sites}
        for f in as_completed(futs):
            site,url,status,note=f.result(); prog.tick(site["name"])
            if status=="found": found.append((site,url))
            elif status=="blocked": blocked.append(site["name"])
            elif status=="unknown": unknown+=1
    from collections import defaultdict
    by=defaultdict(list)
    for site,url in found: by[site.get("cat","misc")].append((site["name"],url))
    print()
    ok(f"FOUND on {len(found)} platforms:")
    for c in sorted(by):
        print(f"\n  {col(c.upper(),'cyan')} ({len(by[c])})")
        for name,url in sorted(by[c]): print(f"    {col('✓','green')} {name:<26} {url}")
    if blocked: warn(f"Bot-blocked (unknown, check manually): {', '.join(blocked[:25])}{' …' if len(blocked)>25 else ''} [{len(blocked)}]")
    info(f"Unknown/ambiguous: {unknown} · Not found: {len(sites)-len(found)-len(blocked)-unknown}")
    warn("Same username ≠ same person. Cross-check photos/bios/links before concluding.")
    result={"username":user,"checked":len(sites),"found":[{"site":s["name"],"cat":s.get("cat"),"url":u} for s,u in found],"blocked":blocked}
    if enrich:
        result["profiles"]={k:str(v)[:500] for k,v in profiles.enrich_username(user).items()}
    return result
