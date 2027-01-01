"""De vragen die het scherm stelt, los van hoe ze binnenkomen.

De NAS gebruikt dit via server.py, de deelversie rechtstreeks in de browser (deel/). SPELLEN is de map met opgeslagen spellen.
"""
import json, os, re, time
import bestuur
import jaren, live, mensen, ontwikkel, spel, zoeker

MAP = os.environ.get("SPELLEN", os.path.join(os.path.dirname(os.path.abspath(__file__)), "spellen"))
CACHE = {}
KAMERS = set()                                    # gezamenlijke competities: die bewaart de kamer, niet deze map
os.makedirs(MAP, exist_ok=True)


def pad(sid):
    if not re.fullmatch(r"[0-9a-z]{4,20}", sid or ""):
        raise spel.Fout("Onbekend spel.")
    return os.path.join(MAP, sid + ".json")


def laad(sid):
    p = pad(sid)
    if sid not in CACHE:
        if not os.path.exists(p):
            raise spel.Fout("Dit spel bestaat niet meer.")
        with open(p, encoding="utf-8") as f:
            CACHE[sid] = spel.bijwerken(json.load(f))
    return CACHE[sid]


def bewaar(sid, g):
    if sid in KAMERS:
        CACHE[sid] = g
        return
    p = pad(sid)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".tmp", p)
    CACHE[sid] = g


def lijst():
    uit = []
    for f in os.listdir(MAP):
        if f.endswith(".json"):
            g = laad(f[:-5])
            t = next(iter(g["managers"]))
            uit.append({"id": f[:-5], "team": t, "w": g["stand"][t]["w"], "v": g["stand"][t]["v"], "fase": g["fase"], "jaar": g["jaar"],
                        "kampioen": g["kampioen"], "seizoen": spel.seizoen(g["jaar"]), **{k: v for k, v in jaren.tussenstand(g)[0].items() if k in ("titels", "score", "seizoenen")}, "tijd": os.path.getmtime(os.path.join(MAP, f))})
    return sorted(uit, key=lambda x: -x["tijd"])


def beeld(g, t):
    return {**spel.beeld(g, t), "posities": zoeker.posities(g, t)}


def doe(actie, b):
    if actie == "nieuw":
        if b.get("team") not in bestuur.startteams():
            raise spel.Fout("Een groot team wil je pas als je naam hebt gemaakt. Begin bij een van de kleinere teams.")
        sid = format(int(time.time() * 1000), "x")
        bewaar(sid, spel.nieuw(b.get("team")))
        return {"id": sid}
    sid = b.get("id")
    if actie == "wis":
        if not os.path.exists(pad(sid)):
            raise spel.Fout("Dit spel bestaat niet meer.")
        os.remove(pad(sid))
        CACHE.pop(sid, None)
        return {}
    g = laad(sid)
    t = b.get("team")
    uit = {}
    if actie == "instap":
        jaren.instap(g, t, str(b.get("naam") or "Manager")[:24], int(b.get("nr")))
        bewaar(sid, g)
        return {"spel": beeld(g, t)}
    ruil = [b.get(k, []) for k in ("geef", "krijg", "pgeef", "pkrijg")]
    if actie == "speel":
        uit = {"reden": spel.speel(g, t, b.get("tot", "verder"))}
    elif actie == "verder":
        uit = {"reden": spel.verder(g, t, b.get("moment"))}
    elif actie == "nietklaar":
        spel.niet_klaar(g, t)
    elif actie == "nietwachten":
        uit = {"reden": spel.niet_wachten(g, t)}
    elif actie == "antwoord":
        spel.antwoord(g, t, b.get("voorstel"), bool(b.get("ja")))
    elif actie == "plan":
        spel.zet_plan(g, t, b.get("plan"), b.get("volgorde"))
    elif actie == "zet":
        ontwikkel.zet(g, t, *(b.get(k) for k in ("training", "routines", "doelen", "scouts", "staf")))
    elif actie == "hoofd":
        mensen.neem_aan(g, t, b.get("rol"), b.get("n"))
    elif actie == "live":
        live.schakel(g, t, b.get("aan"))
    elif actie == "koers":
        jaren.zet_koers(g, t, b.get("koers"))
    elif actie == "gunst":
        bestuur.vraag(g, t, b.get("wat"))
    elif actie == "peil":
        return spel.peil(g, t, b.get("ander"), *ruil)
    elif actie == "zoek":
        return zoeker.zoek(g, t, *(b.get(k) for k in ("weg", "pos")), b.get("let_op") or "cijfer", b.get("doel"))
    elif actie == "ruil":
        ok, tekst = spel.ruil(g, t, b.get("ander"), *ruil)
        uit = {"ok": ok, "tekst": tekst}
    elif actie == "teken":
        jaren.teken(g, t, b.get("speler"), b.get("jaren", 1))
    elif actie == "weg":
        jaren.laat_gaan(g, t, b.get("speler"))
    elif actie == "naarzomer":
        spel.naar_zomer(g, t)
    elif actie == "draft":
        jaren.draft(g, t, b.get("speler"), b.get("alles"))
    elif actie == "zomer":
        jaren.zomer(g, t)
    elif actie == "begin":
        spel.begin_seizoen(g, t)
    elif actie == "baan":
        jaren.baan(g, t, b.get("nieuw"))
        t = b["nieuw"]
    else:
        raise spel.Fout("Onbekende actie.")
    bewaar(sid, g)
    return {**uit, "spel": beeld(g, t)}


def kamer_open(sid, tekst):
    """Een gezamenlijke competitie zoals de kamer hem bewaart."""
    KAMERS.add(sid)
    CACHE[sid] = spel.bijwerken(json.loads(tekst))


def kamer_nieuw(sid, managers):
    if any(t not in bestuur.startteams() for t in managers):
        raise spel.Fout("Iedereen begint bij een van de kleinere teams.")
    KAMERS.add(sid)
    CACHE[sid] = spel.nieuw(None, samen=managers)


def inlezen(sid, tekst):
    """Een loopbaan van een ander apparaat, die deze map voortaan ook bewaart."""
    bewaar(sid, spel.bijwerken(json.loads(tekst)))


def kamer_tekst(sid):
    return json.dumps(laad(sid), ensure_ascii=False, separators=(",", ":"))


def lees(p, w):
    """p: naam van de vraag, w: wat er in het adres staat."""
    if p == "vast":
        return {**spel.vast(), "let_op": zoeker.LET_OP}
    if p == "lijst":
        return lijst()
    if p == "instap":
        g = laad(w.get("id"))
        return {"open": g["fase"] in ("seizoen", "zomer"), "fase": g["fase"], "seizoen": spel.seizoen(g["jaar"]), "teams": [{"team": t, "w": g["stand"][t]["w"], "v": g["stand"][t]["v"], "aanzien": round(g["aanzien"][t])} for t in bestuur.instapteams(g)]}
    if p not in ("spel", "speler", "duel"):
        raise spel.Fout("Onbekende vraag.")
    g = laad(w.get("id"))
    nr = int(w.get("nr_manager") or 0)
    t = next((m for m, x in g["managers"].items() if x.get("nr", 0) == nr), next(iter(g["managers"])))
    if p == "spel":
        return beeld(g, t)
    if p == "speler":
        return spel.speler(g, t, w.get("speler"))
    if w.get("nr") not in g["duels"]:
        raise spel.Fout("Die wedstrijd is er niet.")
    v = g["verslag"].get(t)
    return {**g["duels"][w["nr"]], "verslag": v["regels"] if v and v["nr"] == w["nr"] else None}
