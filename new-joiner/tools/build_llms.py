"""Builds llms.txt and llms-full.txt for the TP New Joiner Guide from content.json.

The guide page is drawn with JavaScript, so AI assistants and crawlers that read the raw
HTML only see "Loading the guide...". These two Markdown files give them the real text.
Run it again (python3 tools/build_llms.py) whenever content.json changes.
"""
import json, os, re, urllib.parse
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = "https://tpmyandtpth.github.io/LP/new-joiner/"

D = json.load(open(os.path.join(ROOT, "content.json"), encoding="utf-8"))
M = D["meta"]
SECS = M["sections"]
WHO = {"expat": "for people moving from another country", "office": "for office-based roles",
       "cloud": "for Cloud Campus (work from home) roles"}


def fdate(s):
    try:
        y, m, d = map(int, s.split("-"))
        return date(y, m, d).strftime("%-d %B %Y")
    except Exception:
        return s or ""


def maps(q):
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def url(u):
    """Absolute URL for links; local paths become links on the live site."""
    if not u:
        return ""
    if re.match(r"^(https?:|tel:|mailto:)", u):
        return u
    return BASE + u.lstrip("./")


def clean(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def link(t, u, note=""):
    s = f"[{clean(t)}]({url(u)})"
    return s + (f" - {clean(note)}" if note else "")


def cond(b, states=None):
    bits = []
    if b.get("expat"):
        bits.append(WHO["expat"])
    if b.get("only"):
        bits.append(WHO.get(b["only"], b["only"]))
    if b.get("state"):
        bits.append("only in " + ", ".join(states.get(x, x) for x in b["state"]))
    return f" _({'; '.join(bits)})_" if bits else ""


def block(b, states, lvl="###"):
    out = []
    h = b.get("h")
    if h:
        out.append(f"{lvl} {clean(h)}{cond(b, states)}")
    elif cond(b, states):
        out.append(cond(b, states).strip())
    if b.get("p"):
        out.append(clean(b["p"]))
    for fct in b.get("facts") or []:
        out.append(f"- **{clean(fct['k'])}:** {clean(fct['v'])}")
    for i in b.get("list") or []:
        out.append(f"- {clean(i)}")
    for bd in b.get("budgets") or []:
        items = "; ".join(f"{clean(k)} {clean(v)}" for k, v in bd.get("items", []))
        out.append(f"- **{clean(bd.get('h'))}:** {items}" + (f" (total about {clean(bd['total'])} a month)" if bd.get("total") else ""))
    for t in b.get("tiles") or []:
        out.append("- " + link(t.get("n"), t.get("u"), t.get("note")))
    for l in b.get("links") or []:
        out.append("- " + link(l.get("t"), l.get("u")))
    if b.get("img") and b["img"].get("alt"):
        out.append(f"![{clean(b['img']['alt'])}]({url(b['img'].get('src'))})")
    if b.get("tip"):
        out.append(f"Tip: {clean(b['tip'])}")
    return "\n".join(out)


def steps(c):
    out = []
    for i, sp in enumerate((c["sections"].get("move") or {}).get("steps") or [], 1):
        head = f"{i}. **{clean(sp['h'])}**" + (f" ({clean(sp['when'])})" if sp.get("when") else "")
        out.append(head)
        if sp.get("p"):
            out.append(("   Important: " if sp.get("warn") else "   ") + clean(sp["p"]))
        for li in sp.get("list") or []:
            out.append(f"   - {clean(li)}")
        for n, sh in enumerate(sp.get("shots") or [], 1):
            cap = sh.get("cap") or sh.get("alt")
            if cap:
                out.append(f"   - Screen {n}: {clean(cap)}")
        for l in sp.get("links") or []:
            out.append("   - " + link(l.get("t"), l.get("u")))
        if sp.get("tip"):
            out.append(f"   Tip: {clean(sp['tip'])}")
    return "\n".join(out)


def site(s, c):
    if s.get("cloud"):
        out = [f"### {clean(s['name'])}", "Work from home in " + clean(c["name"]) + "."]
        if s.get("areasNote"):
            out.append(clean(s["areasNote"]))
        for b in s.get("wfh") or []:
            out.append(block(b, {}, "####"))
        return "\n".join(out)
    out = [f"### {clean(s['name'])}", f"- **Address:** {clean(s['address'])} ({link('Google Maps', maps(s.get('mapq') or s['address']))})"]
    if s.get("transit"):
        out.append("- **By public transport:** " + "; ".join(clean(x) for x in s["transit"]))
    if s.get("fromAirport"):
        out.append(f"- **From the airport:** {clean(s['fromAirport'])}")
    if s.get("driving"):
        out.append(f"- **By car or Grab:** {clean(s['driving'])}")
    if s.get("areas"):
        out.append("- **Areas with an easy commute:** " + "; ".join(clean(x) for x in s["areas"]))
    if s.get("nearby"):
        out.append("- **Nearby:** " + "; ".join(clean(x) for x in s["nearby"]))
    if s.get("hospitals"):
        out.append("- **Hospitals near the office:** " + "; ".join(clean(x) for x in s["hospitals"]))
    F = s.get("findUs")
    if F:
        out.append(f"- **{clean(F.get('h'))}:** " + clean(F.get("p")) + (" Steps: " + " ".join(f"{i}) {clean(x)}" for i, x in enumerate(F.get("steps") or [], 1)) if F.get("steps") else ""))
        if F.get("video"):
            out.append(f"  - Video: {url(F['video'])}")
    return "\n".join(out)


def holidays(c):
    names = c.get("holidayStates") or {}
    out = []
    for h in c.get("holidays") or []:
        y, m, d = map(int, h["d"].split("-"))
        dt = date(y, m, d)
        tags = []
        if h.get("s") and names and set(h["s"]) != set(names):
            tags.append("only " + ", ".join(names.get(x, x) for x in h["s"]))
        if h.get("t"):
            tags.append("may change")
        if h.get("r"):
            tags.append("replacement day")
        out.append(f"- {dt.strftime('%a %-d %b %Y')}: {clean(h['n'])}" + (f" ({'; '.join(tags)})" if tags else ""))
    return "\n".join(out)


def country(code):
    c = D["countries"][code]
    states = c.get("holidayStates") or {}
    q = f"{BASE}?c={code}"
    out = [f"# {clean(c['name'])}", f"Open the guide for {clean(c['name'])}: {q}", ""]
    out.append("Quick facts:")
    out += [f"- **{clean(f_['k'])}:** {clean(f_['v'])}" for f_ in c.get("facts") or []]
    out.append("")
    out.append("Emergency numbers: " + "; ".join(f"{e['n']} ({clean(e['l'])})" for e in c.get("emergency") or []))
    out.append("")
    out.append(f"## Offices in {clean(c['name'])}")
    out += [site(s, c) + "\n" for s in c["sites"]]
    for sec in SECS:
        sid = sec["id"]
        S = c["sections"].get(sid) or {}
        if sid == "faq":
            continue
        body = []
        if sid == "move":
            body.append(steps(c))
        if sid == "embassy":
            e = c.get("embassy") or {}
            body.append(clean(e.get("note")))
            if e.get("directory"):
                body.append("- " + link(e["directory"].get("t"), e["directory"].get("u")))
        if sid == "pay" and c.get("pay"):
            body.append(f"The page has a take-home pay estimator for {clean(c['name'])}: {q}#pay")
        if sid == "holidays" and c.get("holidays"):
            body.append(holidays(c))
            if S.get("note"):
                body.append(clean(S["note"]))
            if S.get("link"):
                body.append("- " + link(S["link"].get("t"), S["link"].get("u")))
        for b in S.get("blocks") or []:
            body.append(block(b, states))
        if sid == "money":
            for g in c.get("providers") or []:
                body.append(block({"h": g.get("h"), "p": g.get("p"), "tiles": g.get("items"), "expat": g.get("expat")}, states))
        body = [x for x in body if x and x.strip()]
        if not body:
            continue
        title = clean(sec.get("title"))
        out.append(f"## {title}" + (f" _({WHO['expat']})_" if sec.get("expat") else ""))
        meta = []
        if S.get("owner"):
            meta.append(f"Checked {fdate(S.get('checked') or M.get('lastChecked'))} by {clean(S['owner'])}")
        meta.append(f"Direct link: {q}#{sid}")
        out.append(" · ".join(meta))
        if S.get("intro"):
            out.append(clean(S["intro"]))
        out.append("")
        out += [x + "\n" for x in body]
    out.append(f"## TP in {clean(c['name'])} on social media")
    out += ["- " + link(l.get("t"), l.get("u")) for l in c.get("social") or []]
    return "\n".join(out)


langs = [l for l in M.get("languages", [])]
lang_names = ", ".join(l["name"] for l in langs)
summary = ("Public guide for people about to join TP (formerly Teleperformance) in Malaysia and Thailand: "
           "moving from abroad, work passes and visas, where to live, getting to the office, money and phone, "
           "pay, tax and benefits, official government links, public holidays, daily life and Day 1. "
           "Written by TP Talent Acquisition.")
notes = [
    f"- Version {clean(M.get('version'))}, information last checked {fdate(M.get('lastChecked'))}. Visa, tax, bank and rental rules change: always confirm with the official links listed.",
    f"- Languages: {lang_names}. English is the master; the other languages are translations, and the English version applies if anything differs. Add ?lang=ja, ko, zh, zh-hant or th to the page link.",
    "- Each person's recruiter is their contact until Day 1. TP policies, payroll and HR contacts after the start date are on the TP intranet, which is internal and not covered here.",
    "- Pay, tax and cost figures are estimates and examples, not tax or financial advice.",
]

# llms.txt (short index)
idx = [f"# {clean(M.get('title') or 'TP New Joiner Guide')}", "", f"> {summary}", "",
       "The guide page is drawn with JavaScript from content.json, so read llms-full.txt for the complete text.", ""]
idx += notes + ["", "## Guide",
                f"- [TP New Joiner Guide]({BASE}): interactive guide - choose country, office and language",
                f"- [Full guide as Markdown]({BASE}llms-full.txt): every section for Malaysia and Thailand in one file",
                f"- [Malaysia]({BASE}?c=MY): offices in Kuala Lumpur, Selangor, Penang and Johor, plus Cloud Campus (work from home)",
                f"- [Thailand]({BASE}?c=TH): offices and Cloud Campus in Thailand", "",
                "## Sections"]
for sec in SECS:
    idx.append(f"- [{clean(sec['title'])}]({BASE}?c=MY#{sec['id']})" + (f": {WHO['expat']}" if sec.get("expat") else ""))
idx += ["", "## Official sources"]
seen = set()
for code, c in D["countries"].items():
    for b in (c["sections"].get("official") or {}).get("blocks") or []:
        for t in b.get("tiles") or []:
            if t["u"] not in seen:
                seen.add(t["u"])
                idx.append(f"- [{clean(t['n'])} ({clean(c['name'])})]({t['u']})" + (f": {clean(t['note'])}" if t.get("note") else ""))
idx += ["", "## Optional",
        f"- [content.json]({BASE}content.json): the structured source of the guide (English)"]
for l in langs:
    if l["code"] != "en":
        idx.append(f"- [{l['name']} translations]({BASE}i18n/{l['code']}.json): English text paired with its translation")
idx += ["- [TP careers in Malaysia and Thailand](https://tpmyandtpth.github.io/LP/): job landing pages",
        "- [TP Group on LinkedIn](https://www.linkedin.com/company/wearetpgroup)"]
open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write("\n".join(idx) + "\n")

# llms-full.txt (everything)
full = [f"# {clean(M.get('title') or 'TP New Joiner Guide')} - full text", "", f"> {summary}", "", f"Source: {BASE}", ""]
full += notes + ["", "## The new joiner journey"]
for j in M.get("journey") or []:
    where = "on the TP intranet" if j.get("where") == "intranet" else "in this guide"
    full.append(f"- **{clean(j['name'])}** ({clean(j.get('when'))}, {where}): {clean(j.get('body'))}")
full.append("")
for code in D["countries"]:
    full += ["", "---", "", country(code)]
full += ["", "---", "", "# Questions"]
for q in M.get("faq") or []:
    full.append(f"**{clean(q['q'])}**{cond(q)}\n{clean(q['a'])}\n")
full += ["# TP worldwide"] + ["- " + link(l.get("t"), l.get("u")) for l in M.get("global") or []]
full.append("\n" + clean(M.get("signoff")))
txt = "\n".join(full)
txt = re.sub(r"\n{3,}", "\n\n", txt)
open(os.path.join(ROOT, "llms-full.txt"), "w", encoding="utf-8").write(txt.strip() + "\n")
print("llms.txt", os.path.getsize(os.path.join(ROOT, "llms.txt")), "bytes; llms-full.txt", os.path.getsize(os.path.join(ROOT, "llms-full.txt")), "bytes")
