"""Holt täglich passende Stellen aus der Jobsuche der Arbeitsagentur und schreibt data.js. Nur Python-Standardbibliothek."""
import datetime as dt, json, re, sys, time, urllib.error, urllib.parse, urllib.request

BASE = "https://www.arbeitsagentur.de/jobsuche/"
QUERIES = ["Kindheitspädagoge", "Sozialpädagoge Jugendamt", "Allgemeiner Sozialer Dienst", "Pflegekinderdienst", "Kinderschutz",
           "Wohngruppe Kinder", "Inobhutnahme", "Kinder- und Jugendpsychiatrie Pädagoge", "Kinderklinik Erzieher", "Frühförderung Pädagoge",
           "Frühe Hilfen", "Schulsozialarbeit", "Tagesgruppe", "Fachberatung Kindertagespflege", "Mutter-Kind", "Sozialpädagogische Familienhilfe"]
SKIP = re.compile(r"reinig|hauswirt|logop|ergoth|physio|psycholog|psychother|pflegefach|gesundheits- und|praktik|anerkennungsjahr|ausbild|dual|koch|küche|hausmeister|techni|arzt|ärzt|buchhalt|minijob|ehrenamt|aushilf|student|alltagshelf|kinderpfleg|vertrieb|freiwillig|\bfsj\b|sekret|fahrer|hebamme|lehrer|lehrkraft|jurist|helfer|altenpfleg|musikther|autismustherapeut|geschäftsführ|straßen|geschwindigkeit|verwaltungsfach", re.I)
WANT = re.compile(r"pädagog|erzieher|sozialarbeit|jugend|kinder|kita|asd|familie|vormund|wohngruppe|inobhut|frühförder|tagesgruppe|schulsozial", re.I)
CATS = [("tg", r"tagesgruppe"), ("klinik", r"klinik|psychiatrie"), ("ff", r"frühförder|autismus|psychomotor"),
        ("wg", r"wohngruppe|wohnform|inobhut|stationär|schutzgruppe|mutter|vater|eltern-kind|betreutes wohnen|intensivgruppe"),
        ("schule", r"schul|ganztag|\bogs\b"), ("kita", r"kita|kindergarten|kindertages(?!pflege)|familienzentrum|u3|ü3|krippe"),
        ("amt", r"\basd\b|allgemeinen? sozial|pflegekinderdienst|vormund|jugendamt"), ("amb", r"ambulant|familienhilfe|spfh|begleiteter umgang"),
        ("ber", r"fachberat|beratung|kindertagespflege|kinderschutz|frühe hilfen")]
MONTHS = {m: i + 1 for i, m in enumerate("januar februar märz april mai juni juli august september oktober november dezember".split())}


class Gone(Exception):
    pass


def state(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (privater Stellenmonitor, 1x taeglich)", "Accept-Language": "de"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                page = r.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):
                raise Gone(url)
            if attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
        time.sleep(5 * (attempt + 1))
    m = re.search(r'<script[^>]*id="ng-state"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise RuntimeError("Seite ohne Daten: " + url)
    return json.loads(m.group(1))


def clean(title):
    title = re.sub(r"\s*[(\[]\s*[mwdfx]\s*[/|,*]\s*[mwdfx](\s*[/|,*]\s*[mwdfxo])*\s*[)\]]", "", title or "", flags=re.I)
    return re.sub(r"\s+", " ", title).strip(" -–|")[:110]


def category(title, text, employer):
    for source in (title, text[:700]):
        for c, rx in CATS:
            if re.search(rx, source, re.I):
                return c
    return "amt" if re.search(r"\b(stadt|kreis|gemeinde)", employer, re.I) else "wg"


def deadline(text, published):
    for m in re.finditer(r"(\d{1,2})\. ?(\d{1,2}|[A-Za-zä]{3,9})\.? ?(20\d\d)?", text):
        before = text[max(0, m.start() - 70):m.start()].lower()
        if not re.search(r"frist|bewerbungsschluss|bewerb[^.]*\bbis\b|bis (zum|spätestens)[^.]*$", before) or re.search(r"\b(ab|befristet[^.]*)( dem| zum)? ?$", before):
            continue
        mon = int(m[2]) if m[2].isdigit() else MONTHS.get(m[2].lower())
        try:
            start = dt.date.fromisoformat(published)
            d = dt.date(int(m[3] or start.year), mon, int(m[1]))
            if d < start:  # Jahr fehlt oder ist vertippt
                d = d.replace(year=d.year + 1)
        except (TypeError, ValueError):
            continue
        if start <= d <= start + dt.timedelta(days=200):
            return d.isoformat()
    return ""


def convert(ref, d, km, today):
    text = re.sub(r"[\s*#•\\]+", " ", d.get("stellenangebotsBeschreibung") or "")
    raw = d.get("stellenangebotsTitel") or d.get("hauptberuf") or ""
    employer = re.sub(r"\s+", " ", d.get("firma") or "")
    full = raw + " " + text
    loc = (d.get("stellenlokationen") or [{}])[0]
    published = (d.get("datumErsteVeroeffentlichung") or today)[:10]
    lo, hi = d.get("gehaltsspanneVon") or d.get("festgehalt"), d.get("gehaltsspanneBis") or d.get("festgehalt")
    div = 12 if d.get("verguetungsangabe") == "JAHRESGEHALT" else 1
    try:
        lo, hi = round(float(lo) / div), round(float(hi) / div)
    except (TypeError, ValueError):
        lo = hi = None
    if lo and not 1500 <= lo <= 10000:
        lo = hi = None
    groups = []
    for kind, num in re.findall(r"\b(SD|SuE|S) ?(8 ?a|8 ?b|08b|9|11 ?a|11 ?b|1[2-7])\b", full):
        g = ("SD " if kind == "SD" else "S ") + num.replace(" ", "").lstrip("0")
        if g not in groups:
            groups.append(g)
    groups.sort(key=lambda g: (int(re.search(r"\d+", g)[0]), g))
    tariff = next((n for n, rx in [("BAT-KF", r"BAT-KF"), ("AVR Caritas", r"AVR[^.]{0,15}Caritas|Caritas[^.]{0,40}AVR"), ("AVR Diakonie", r"AVR[ -]?(DD|Diakonie)"),
                                   ("AVR", r"\bAVR\b"), ("TV AWO", r"TV AWO"), ("TVöD", r"TVöD"), ("Haustarif", r"Haustarif")] if re.search(rx, text, re.I)), "")
    if re.search(r"kindheitsp|frühkindliche\w* pädagogik", full, re.I):
        fit = "A"
    elif re.search(r"soziale\w* arbeit|sozialarbeit|sozialpädagogik", text, re.I) and not re.search(r"vergleichbar|erzieher|ähnlich|pädagogische[sn]? (studium|abschluss|ausbildung|fachkr)", full, re.I):
        fit = "C"
    else:
        fit = "B"
    unb = d.get("vertragsdauer") == "UNBEFRISTET"
    return dict(id=re.sub(r"[^A-Za-z0-9_-]", "_", re.sub(r"-S$", "", ref)), cat=category(clean(raw), text, employer), fit=fit, title=clean(raw), employer=employer[:70],
                city=((loc.get("adresse") or {}).get("ort") or "").split(",")[0], km=km, lat=round(loc.get("breite") or 0, 2), lng=round(loc.get("laenge") or 0, 2),
                published=published, salMin=lo, salMax=hi,
                shift=bool(d.get("arbeitszeitSchichtNachtWochenende") or re.search(r"schichtdienst|wechselschicht|nachtdienst|nachtbereit|wochenenddienst|rund um die uhr", text, re.I)),
                full=bool(d.get("arbeitszeitVollzeit")), part=any(d.get("arbeitszeitTeilzeit" + x) for x in ("Vormittag", "Nachmittag", "Abend", "Flexibel")),
                contract="unbefristet" if unb else "befristet" if d.get("vertragsdauer") == "BEFRISTET" else "",
                lead=bool(re.search(r"leitung|leiter", raw, re.I)), experience=bool(re.search(r"mehrjährige|einschlägige berufserf", text, re.I)),
                deadline=deadline(text, published), group="/".join(groups[:2]), tariff=tariff, hint="", url=BASE + "jobdetail/" + urllib.parse.quote(ref),
                source="Arbeitsagentur", firstSeen=today, lastSeen=today, active=True)


def main():
    today = dt.date.today().isoformat()
    with open("data.js", encoding="utf-8") as f:
        data = json.loads(f.read().split("=", 1)[1].strip().rstrip(";"))
    jobs = {j["id"]: j for j in data["jobs"]}
    found, ok = {}, 0
    for q in QUERIES:
        for page in (1, 2):
            try:
                res = state(BASE + "suche?" + urllib.parse.urlencode(dict(angebotsart=1, was=q, wo="Dortmund", umkreis=100, zeitarbeit="false", veroeffentlichtseit=14, page=page)))
            except (Gone, RuntimeError, OSError, ValueError) as e:
                print("Suche fehlgeschlagen:", q, page, e)
                break
            ok += page == 1
            hits = (res.get("suchergebnis") or {}).get("ergebnisliste") or []
            for h in hits:
                found[h["referenznummer"]] = h
            time.sleep(1)
            if len(hits) < 25:
                break
    if ok < len(QUERIES) / 2:
        sys.exit("Arbeitsagentur nicht erreichbar, data.js bleibt unverändert.")

    added = removed = 0
    seen = {(j["title"], j["employer"], j["city"]) for j in jobs.values() if j["active"]}
    for ref, h in found.items():
        id_ = re.sub(r"[^A-Za-z0-9_-]", "_", re.sub(r"-S$", "", ref))
        title = h.get("stellenangebotsTitel") or h.get("hauptberuf") or ""
        if id_ in jobs or SKIP.search(title) or not WANT.search(title):
            continue
        try:
            j = convert(ref, state(BASE + "jobdetail/" + urllib.parse.quote(ref))["jobdetail"], h.get("entfernung") or 0, today)
        except (Gone, RuntimeError, OSError, ValueError, KeyError) as e:
            print("Übersprungen:", ref, e)
            continue
        time.sleep(1)
        key = (j["title"], j["employer"], j["city"])
        if key not in seen:
            seen.add(key)
            jobs[j["id"]] = j
            added += 1

    # Bestehende Stellen prüfen: die am längsten nicht geprüften zuerst
    for j in sorted((j for j in jobs.values() if j["active"] and j["lastSeen"] < today), key=lambda j: j["lastSeen"])[:60]:
        if j["deadline"] and j["deadline"] < today:
            j["active"] = False
            removed += 1
            continue
        try:
            if not state(j["url"]).get("jobdetail"):
                raise RuntimeError("keine Angaben")
            j["lastSeen"] = today
        except Gone:
            j["active"] = False
            removed += 1
        except (RuntimeError, OSError, ValueError) as e:
            print("Nicht prüfbar:", j["id"], e)
        time.sleep(1)

    limit = (dt.date.today() - dt.timedelta(days=90)).isoformat()
    keep = [j for j in jobs.values() if j["active"] or j["lastSeen"] > limit]
    feed = dict(updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), count=sum(j["active"] for j in keep), added=added, removed=removed)
    with open("data.js", "w", encoding="utf-8") as f:
        f.write("window.STELLEN = " + json.dumps(dict(feed=feed, jobs=keep), ensure_ascii=False, indent=0).replace("<", "\\u003c") + ";\n")
    print(feed)


if __name__ == "__main__":
    main()
