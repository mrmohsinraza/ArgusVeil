import json, html, datetime
def flatten(data, prefix=""):
    rows = []
    if isinstance(data, dict):
        for k, v in data.items():
            rows.extend(flatten(v, f"{prefix}{k}."))
    elif isinstance(data, list):
        if not data:
            rows.append((prefix.rstrip("."), "—"))
        elif all(not isinstance(x, (dict, list)) for x in data):
            rows.append((prefix.rstrip("."), ", ".join(str(x) for x in data[:60])))
        else:
            for i, item in enumerate(data[:60]):
                rows.extend(flatten(item, f"{prefix}{i}."))
    else:
        rows.append((prefix.rstrip("."), str(data)))
    return rows
def save(data, title):
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    j = f"argusveil-{ts}.json"
    h = f"argusveil-{ts}.html"
    with open(j, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{html.escape(v)}</td></tr>" for k, v in flatten(data))
    css = "body{background:#05090f;color:#e6edf3;font-family:ui-monospace,Menlo,Consolas,monospace;margin:0;padding:36px}h1{color:#67e8f9;font-size:24px;letter-spacing:2px;margin:0}.sub{color:#8b98a5;margin:8px 0 26px}table{border-collapse:collapse;width:100%;font-size:13px}td{border-bottom:1px solid #16202c;padding:8px 10px;vertical-align:top;word-break:break-word}td:first-child{color:#67e8f9;width:32%}tr:hover td{background:#0a121c}.note{color:#8b98a5;font-size:12px;margin-top:22px}"
    page = "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>ArgusVeil — " + html.escape(title) + "</title><style>" + css + "</style></head><body><h1>ARGUSVEIL</h1><p class=\"sub\">" + html.escape(title) + " · " + ts + " · by Mr Mohsin Raza</p><table>" + rows + "</table><p class=\"note\">Public-data OSINT for authorized research. Same username ≠ same person. Verify findings manually before acting.</p></body></html>"
    with open(h, "w", encoding="utf-8") as f:
        f.write(page)
    return j, h
