"""De transfermarkt leeft: computerteams ruilen onderling en doen managers voorstellen. Vanaf de spelregels van versie 8."""
import random
from basis import TEAMS, acht, meld, waarde
import jaren, live, spel

KOERS = {"winnen": "winnen", "meedoen": "midden", "opbouwen": "opbouwen"}
GELDIG = 14                                      # zoveel speeldagen blijft een voorstel liggen


def _over(g, x, koers, krijgt, geeft, pk, pg, verw):
    """Wat houdt dit team volgens zichzelf aan de trade over? Zelfde rekensom als wanneer jij iets voorstelt."""
    w, pw = spel.taxatie(g, x, geeft, koers, verw)
    stuk = [w(i, False) for i in krijgt] + [pw(p) for p in pk]
    bod = sum(stuk) + spel.PIJN[koers] * min(0, spel.zeges_erbij(g, x, geeft, krijgt))
    return bod - spel.vraagprijs([w(i, True) for i in geeft], sum(map(pw, pg)), max(stuk))


def _pakketten(g, a, b, ka, kb, verw, rng):
    """Mogelijke trades tussen a en b die op papier voor allebei kunnen: (geeft a, geeft b, keuzes a, keuzes b)."""
    sp, som = g["sp"], {x: jaren.loonsom(g, x) for x in (a, b)}
    weg = set(g.get("geruild", ()))
    top = lambda x: [i for i in sorted(g["selectie"][x], key=lambda i: -waarde(sp[i]))[:10] if i not in weg and g["blessure"].get(i, 0) < 15]
    A, B = top(a), top(b)
    va, vb = ({i: spel.ruilwaarde(g, i, k) for i in A + B} for k in (ka, kb))
    keus = lambda x: min((p for p in g["picks"] if p[3] == x and p[1] == 1), key=lambda p: spel.pickwaarde(g, p, verw), default=None)
    pa, pb = keus(a), keus(b)
    paren = [((i,), (j,)) for i in A for j in B] + [((i, k), (j,)) for j in B[:4] for n, i in enumerate(A[1:], 1) for k in A[n + 1:]]
    uit = []
    for ga, gb in paren:
        ua, ub = sum(sp[i]["loon"] for i in ga), sum(sp[i]["loon"] for i in gb)
        if ub > spel.mag_erin(g, som[a], ua, a) or ua > spel.mag_erin(g, som[b], ub, b):
            continue
        da, db = sum(va[i] for i in gb) - sum(va[i] for i in ga), sum(vb[i] for i in ga) - sum(vb[i] for i in gb)
        for ka_, kb_ in ((None, None), (pa, None), (None, pb)):
            x = (spel.pickwaarde(g, kb_, verw) if kb_ else 0) - (spel.pickwaarde(g, ka_, verw) if ka_ else 0)
            if (ka_ or kb_ or ga) and da + x > 0 and db - x > 0:
                uit.append((min(da + x, db - x), rng.random(), ga, gb, [ka_] if ka_ else [], [kb_] if kb_ else []))
    return [x[2:] for x in sorted(uit, reverse=True)[:25]]


def _code(r):
    return [f"{j}-{n}-{van}" for j, n, van, _ in r]


def _mag(g, a, b, ga, gb):
    return not any(x["fout"] for x in spel.rekening(g, a, b, ga, gb))


def _onderling(g, verw, rng):
    """Twee computerteams die er allebei beter van worden."""
    vrij = [t for t in TEAMS if t not in g["managers"]]
    a = rng.choice(vrij)
    ka = spel.stand_van(g, a, verw)
    ander = sorted((t for t in vrij if t != a), key=lambda t: (spel.stand_van(g, t, verw) == ka) + rng.random())[:3]
    beste = None
    for b in ander:
        kb = spel.stand_van(g, b, verw)
        for ga, gb, pa, pb in _pakketten(g, a, b, ka, kb, verw, rng):
            if not _mag(g, a, b, ga, gb):
                continue
            x = min(_over(g, a, ka, gb, ga, pb, pa, verw), _over(g, b, kb, ga, gb, pa, pb, verw))
            if x >= 0 and (not beste or x > beste[0]):
                beste = x, a, b, ga, gb, pa, pb
    if beste:
        _, a, b, ga, gb, pa, pb = beste
        spel._wissel(g, a, b, list(ga), list(gb), _code(pa), _code(pb))
        g.setdefault("geruild", []).extend(ga + gb)
        return True


def _voorstel(g, t, verw, rng):
    """Een computerteam wil iemand van deze manager. Het voorstel is voor allebei redelijk; jij beslist."""
    mijn = KOERS[g["bestuur"][t]["koers"]]
    teams = [x for x in TEAMS if x not in g["managers"]]
    rng.shuffle(teams)
    for x in teams[:7]:
        kx = spel.stand_van(g, x, verw)
        goed = []
        for gx, gt, px, pt in _pakketten(g, x, t, kx, mijn, verw, rng):
            if _mag(g, x, t, gx, gt) and _over(g, x, kx, gt, gx, pt, px, verw) >= 0:
                goed.append((_over(g, t, mijn, gx, gt, px, pt, verw), rng.random(), gx, gt, px, pt))
        goed = [y for y in sorted(goed, reverse=True)[:3] if y[0] > -9]
        if goed:
            _, _, gx, gt, px, pt = rng.choice(goed)
            g["teller"] = g.get("teller", 0) + 1
            g["voorstel"].append({"id": g["teller"], "van": x, "aan": t, "geef": list(gx), "krijg": list(gt), "pgeef": _code(px), "pkrijg": _code(pt), "tot": g["dag"] + GELDIG})
            meld(g, f"De {TEAMS[x]['naam']} stellen een trade voor: zij willen {', '.join(g['sp'][i]['naam'] for i in gt)}. Bekijk het bij Overzicht.", "voorstel", t)
            return True


def opruimen(g, alles=False):
    """Voorstellen van computerteams verlopen vanzelf."""
    g["voorstel"] = [v for v in g["voorstel"] if "tot" not in v or (not alles and v["tot"] > g["dag"])]


def ronde(g):
    """Elke zeven speeldagen, en elke ronde in de zomer. Vlak voor de trade deadline is het drukker."""
    if not acht(g) or (g["fase"] == "seizoen" and g["dag"] > spel.DEADLINE) or g["fase"] not in ("seizoen", "zomer"):
        return
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-{g['fase']}-{g['dag']}-{g['ronde']}-handel")
    verw, druk = jaren.verwacht(g), g["fase"] == "zomer" or g["dag"] >= 84
    echt = live.volgt(g)                         # dan ruilen de computerteams zoals in de echte NBA
    for _ in range(5 if druk else 2):
        if rng.random() < (.85 if druk else .6) and not echt and _onderling(g, verw, rng):
            verw = jaren.verwacht(g)
    for t in list(g["managers"]):
        if t not in g["ontslag"] and not any("tot" in v and v["aan"] == t for v in g["voorstel"]) and rng.random() < (.7 if druk else .45):
            _voorstel(g, t, verw, rng)
