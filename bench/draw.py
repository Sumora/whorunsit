#!/usr/bin/env python3
"""Draw 370 companies from two open lists, so that anybody can repeat it (the rule in words: RULE.md).
Standard library only (Python 3.10 or newer), no account, no key.

  python3 -I draw.py seed ROUND                                                  (the seed: one round of the public randomness beacon drand)
  python3 -I draw.py world-queue SEED > queue_world.csv                          (reads 2.4 GB as a stream, stores only the queue)
  python3 -I draw.py europe-queue SEED 20260901 20261130 > queue_europe.csv      (asks the open EU tender search)
  python3 -I draw.py pick queue_world.csv queue_europe.csv thrown_out.csv > picked.csv

thrown_out.csv has the columns website,reason and holds what a language model removed after it had read the front page (may
be an empty file); each removed row is replaced by the next in its cell.
World:  People Data Labs "Free Company Dataset" (CC BY 4.0), copy of 28 July 2025
Europe: TED, award notices of the EU, "European Commission reuse notice" (Decision 2011/833/EU)"""
import collections
import csv
import gzip
import hashlib
import heapq
import http.client
import io
import json
import re
import sys
import time
import urllib.request

URL_WORLD = "https://huggingface.co/datasets/andreaaltomani/company-dataset/resolve/0689a4c96cd3156b43d298860d5b6f29e82432bd/free_company_dataset.json.gz"
SIZE_WORLD, SHA_WORLD = 2378824357, "2d529f107b1b592d942c01dfbf696061fc33e646fcbfe92db547ae930706cfc2"
AGENT = "Mozilla/5.0 (compatible; dataset-check/1.0)"
QUOTA = {"world": {"small": 25, "middle": 15, "large": 10}, "europe": {"small": 60, "middle": 36, "large": 24}}   # world: per country group
TRADE_CAP = {"world": 3, "europe": 8}      # rows with the same trade in one size class
COUNTRY_CAP = {"small": 5, "middle": 3, "large": 2}   # world, groups C D E: rows of one country in one cell
COUNTRY_CAP_EUROPE = 8                     # Europe: rows of one country
QUEUE = 600                                # rows kept per cell
SIZE = {"1-10": "small", "11-50": "small", "51-200": "middle", "201-500": "large", "501-1000": "large", "1001-5000": "large", "5001-10000": "large", "10001+": "large",
        "micro": "small", "medium": "middle"}
A = {"united states", "canada"}; B = {"united kingdom", "ireland", "australia", "new zealand"}
C = set("austria belgium bulgaria croatia cyprus czechia denmark estonia finland france germany greece hungary italy latvia lithuania luxembourg malta netherlands poland portugal romania slovakia slovenia spain sweden switzerland norway iceland liechtenstein".split())
D = set("afghanistan,armenia,azerbaijan,bahrain,bangladesh,bhutan,brunei,cambodia,china,georgia,hong kong,india,indonesia,iran,iraq,israel,japan,jordan,kazakhstan,kuwait,kyrgyzstan,laos,lebanon,macau,malaysia,maldives,mongolia,myanmar,nepal,north korea,oman,pakistan,palestine,philippines,qatar,saudi arabia,singapore,south korea,sri lanka,syria,taiwan,tajikistan,thailand,timor-leste,turkey,turkmenistan,united arab emirates,uzbekistan,vietnam,yemen".split(","))
NOT_FIRMS = set("government administration;government relations;legislative office;executive office;judiciary;law enforcement;military;public policy;public safety;political organization;international affairs;primary/secondary education;higher education;education management;libraries;museums and institutions;non-profit organization management;philanthropy;fund-raising;civic & social organization;religious institutions;think tanks;program development".split(";"))
FREE_PAGES = re.compile(r"(^|\.)(facebook|fb|instagram|linkedin|twitter|x|youtube|youtu|tiktok|linktr|pinterest|vk|wa|whatsapp|t|telegram|bit|yelp|tripadvisor|booking|airbnb|etsy|ebay|amazon|alibaba|made-in-china|indiamart|tradeindia|wixsite|wix|wordpress|weebly|blogspot|blogger|webs|webflow|godaddysites|carrd|squarespace|jimdo|jimdofree|jimdosite|strikingly|shopify|myshopify|tumblr|medium|substack|github|gitlab|behance|fiverr|upwork|meetup|spotify|google|goo|apple|business|negocio|about|beacons|notion|calendly|vimeo|soundcloud|canva|gmail|yahoo|hotmail|outlook|discord|eventbrite|issuu)\.(com|net|org|io|ee|me|be|co|site|gl|ly|page|app|cz|de|bio|to|gg|cn)(\.[a-z]{2})?$")
PUBLIC = re.compile(r"(^|\.)(gov|gob|gouv|govt|gub|gv|mil|edu|ac|sch|k12|int|nhs|kommune|gmina|europa)(\.[a-z]{2,3})?$")
def group(c): return "A" if c in A else "B" if c in B else "C" if c in C else "D" if c in D else "E"
def clean(site):
    """bare domain, or None if it is no address, a page on somebody else's site, a free page or a public body"""
    s = re.sub(r"^(https?:/*)+", "", site.strip().lower()); s = re.sub(r"^www\.", "", s)
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.[a-z0-9-]{2,}", s) or FREE_PAGES.search(s) or PUBLIC.search(s): return None
    return s
key = lambda seed, site: hashlib.sha256((seed + "|" + site).encode()).hexdigest()
HEAD = ["list", "class", "group", "name", "website", "country", "trade", "size", "source_id", "key"]
def write(rows): w = csv.writer(sys.stdout); w.writerow(HEAD); w.writerows(rows)
class Web(io.RawIOBase):
    """a file on the web, read as a stream; if the connection breaks, it goes on where it stopped"""
    def __init__(self, url, size): self.url, self.size, self.pos, self.r, self.h, self.fails = url, size, 0, None, hashlib.sha256(), 0
    def readable(self): return True
    def readinto(self, b):
        while self.pos < self.size:
            try:
                if self.r is None: self.r = urllib.request.urlopen(urllib.request.Request(self.url, headers={"User-Agent": AGENT, "Range": f"bytes={self.pos}-"}), timeout=60)
                d = self.r.read(len(b))
                if d: b[:len(d)] = d; self.pos += len(d); self.h.update(d); self.fails = 0; return len(d)
            except (OSError, http.client.HTTPException) as e: print("connection lost at byte", self.pos, repr(e)[:90], file=sys.stderr)
            self.r = None; self.fails += 1
            if self.fails > 20: raise OSError("gave up")
            time.sleep(5 * self.fails)
        return 0
def world_queue(seed):
    cells = collections.defaultdict(list); n = 0; src = Web(URL_WORLD, SIZE_WORLD)
    for line in gzip.GzipFile(fileobj=io.BufferedReader(src, 1 << 20)):
        n += 1
        if b'"website": null' in line or b'"industry": null' in line or b'"country": null' in line: continue
        x = json.loads(line); site, trade, size = x["website"], x["industry"], x["size"]
        if not (site and trade and size and x["country"] and x["name"]) or "/" in site or trade in NOT_FIRMS: continue
        s = clean(site)
        if not s: continue
        cell = cells[SIZE[size], group(x["country"])]; k = key(seed, s); neg = -int(k, 16)
        if len(cell) < QUEUE: heapq.heappush(cell, (neg, x["id"], [x["name"], s, x["country"], trade, size, x["id"], k]))
        elif neg > cell[0][0]: heapq.heapreplace(cell, (neg, x["id"], [x["name"], s, x["country"], trade, size, x["id"], k]))
    if src.h.hexdigest() != SHA_WORLD: print("WARNING: not the file the rule names", file=sys.stderr)
    print(n, "rows read, file", src.h.hexdigest(), file=sys.stderr)
    write(["world", *c, *r[2]] for c in sorted(cells) for r in sorted(cells[c], key=lambda r: -r[0]))
def europe_queue(seed, a, b):
    ask = {"query": f"winner-internet-address=* AND winner-size IN (micro small medium large) AND publication-date>={a} AND publication-date<={b}", "limit": 250, "scope": "ALL", "paginationMode": "ITERATION",
           "fields": ["publication-number", "winner-name", "winner-size", "winner-country", "winner-internet-address", "winner-identifier", "main-classification-proc", "classification-cpv"]}
    first, names, n = {}, collections.defaultdict(set), 0
    while True:
        q = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", json.dumps(ask).encode(), {"Content-Type": "application/json", "User-Agent": AGENT})
        d = json.load(urllib.request.urlopen(q, timeout=120))
        for x in d["notices"]:
            n += 1; nm = {v.strip() for l in x["winner-name"].values() for v in l}; one = lambda f: len(set(x.get(f) or [])) == 1
            if len(nm) != 1 or len(x["winner-size"]) != 1 or not one("winner-country") or not one("winner-internet-address") or len(set(x.get("winner-identifier") or [])) > 1: continue
            s = clean(re.split(r"[/?#:]", re.sub(r"^(https?:/*)+", "", x["winner-internet-address"][0].strip().lower()))[0]); cpv = (x.get("main-classification-proc") or x.get("classification-cpv") or [""])[0][:2]
            if not s or not cpv: continue
            name = nm.pop(); names[s].add(re.sub(r"\W+", "", name.lower())); row = [name, s, x["winner-country"][0], cpv, x["winner-size"][0], x["publication-number"], key(seed, s)]
            if s not in first or tuple(map(int, row[5].split("-")[::-1])) < tuple(map(int, first[s][5].split("-")[::-1])): first[s] = row
        ask["iterationNextToken"] = d.get("iterationNextToken")
        if not d["notices"] or not ask["iterationNextToken"]: break
        time.sleep(1.5)
    rows = sorted((r for s, r in first.items() if len(names[s]) == 1), key=lambda r: r[6]); print(n, "notices read,", len(rows), "companies", file=sys.stderr)
    write(["europe", SIZE.get(r[4], r[4]), "EU", *r] for r in rows)
def pick(*files):
    out = {r["website"].strip().lower() for r in csv.DictReader(open(files[2], encoding="utf-8"))}; res = []; used = set()
    for lst, path in (("europe", files[1]), ("world", files[0])):       # Europe first: a company in both lists counts there
        got, trade, land = collections.Counter(), collections.Counter(), collections.Counter()
        for r in sorted(csv.DictReader(open(path, encoding="utf-8")), key=lambda r: r["key"]):
            c, g = r["class"], r["group"]; place = (g, r["country"]) + ((c,) if lst == "world" else ())
            if r["website"] in out or "sha256:" + hashlib.sha256(r["website"].encode()).hexdigest()[:16] in out or r["website"] in used or got[c, g] >= QUOTA[lst][c] or trade[c, r["trade"]] >= TRADE_CAP[lst]: continue
            if (g in "CDE" and land[place] >= COUNTRY_CAP[c]) if lst == "world" else land[place] >= COUNTRY_CAP_EUROPE: continue
            got[c, g] += 1; trade[c, r["trade"]] += 1; land[place] += 1; used.add(r["website"]); res.append([r[h] for h in HEAD])
        short = {k: QUOTA[lst][k[0]] - v for k, v in got.items() if v < QUOTA[lst][k[0]]}; print(lst, sum(got.values()), "drawn; cells not full:", short or "none", file=sys.stderr)
    write(res)
def seed(number):
    """The randomness of one drand round: sha256 of its signature. The round is named in public before it exists."""
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.drand.sh/public/{int(number)}", headers={"User-Agent": AGENT}), timeout=60))
    if d["round"] != int(number) or hashlib.sha256(bytes.fromhex(d["signature"])).hexdigest() != d["randomness"]: sys.exit("this is not the round that was named")
    print(d["randomness"])
if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    {"seed": seed, "world-queue": world_queue, "europe-queue": europe_queue, "pick": pick}[sys.argv[1]](*sys.argv[2:])
