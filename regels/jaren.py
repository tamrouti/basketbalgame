"""Wat er tussen de seizoenen gebeurt: bestuur, contracten, draft, vrije spelers en een nieuw seizoen."""
import random
from basis import D, MAXIMAAL, MINIMAAL, MINUTEN, RUW, TEAMS, Fout, cijfer, is_manager, leeftijd, liga, meld, seizoen, waarde, zeven, acht
import archief, bestuur, handel, mensen, ontwikkel
from bestuur import KOERS, loopbaanscore, rondes, verwacht, zet_doelen
from ontwikkel import groei, piek

PLAFOND = 165.0                                  # miljoen dollar per seizoen; spelregel, geen echte administratie
VOOR = "Marcus Jalen Tyrese Devin Isaiah Malik Andre Kofi Mateo Luka Nikola Theo Elias Jordan Caleb Darius Terrence Quincy Omar Ibrahim Moussa Pascal Emeka Tobias Rasmus Milan Bogdan Kristaps Rui Kenji Santiago Bruno Aaron Micah Xavier Dante Reggie Cole Trey Zaire Amari Kendrick Desmond Julius Owen Felix Hugo Noah Jaden Miles".split()
ACHTER = "Whitfield Okonkwo Bellamy Hargrove Petrovic Lindqvist Traore Mensah Castellano Vasquez Kowalski Dubois Ferreira Sandoval Holloway Mercer Blackwood Prescott Winslow Ashby Diallo Cisse Novak Jankovic Vrabec Moreau Lefevre Nakamura Oyelaran Adeyemi Callahan Rutledge Pemberton Stroud Vickers Langford Osei Kamara Santoro Marchetti Haugen Bakker Visser Beaumont Gaines Tolliver Rhodes Kincaid Sutter Delacroix".split()


def plafond(g):
    return g["plafond"]


def hard(g, t=None):
    """De bovenste grens. Voor een manager hangt hij ook af van zijn team en zijn afspraak met het bestuur."""
    return g["plafond"] * 1.27 * (bestuur.grens(g, t) if t else 1)


def markt(g, p):
    """Wat is deze speler per seizoen waard op de open markt, in miljoen?"""
    v, lt = waarde(p), leeftijd(g, p)
    if lt < 25:
        v += .3 * max(0, piek(g, p) - v)
    elif lt > 32:
        v -= .25 * (lt - 32)
    x = 2.3 + .82 * max(0, v + 3.4) ** 1.72
    return round(min(x, 54 if p["ervaring"] > 6 else 46 if p["ervaring"] > 3 else 40) * g["plafond"] / PLAFOND, 1)


def rookieloon(g, n):
    return round((2.4 + 11 * .9 ** (n - 1) if n <= 30 else 2.3) * g["plafond"] / PLAFOND, 1)


def loonsom(g, t):
    return round(sum(g["sp"][i]["loon"] for i in g["selectie"][t]) + sum(x["loon"] for x in g["aflopend"].get(t, {}).values())
                 + sum(b for b, _ in g["dood"].get(t, ())), 1)


def minimum(g):
    return round(2.3 * g["plafond"] / PLAFOND, 1)


def eerste_contracten(g, rng):
    for p in g["sp"].values():
        lt = leeftijd(g, p)
        if p["pick"] and p["ervaring"] < 4:
            p["loon"], p["jaren"] = rookieloon(g, p["pick"]), 4 - p["ervaring"]
        else:
            p["loon"] = max(minimum(g), round(markt(g, p) * rng.uniform(.82, 1.12), 1))
            p["jaren"] = rng.choice((1, 1, 2) if lt > 32 or waarde(p) < -2 else (1, 2, 2, 3, 3, 4))
    for t, r in g["selectie"].items():             # niemand begint boven de harde grens
        som = sum(g["sp"][i]["loon"] for i in r)
        if som > hard(g) * .97:
            f = hard(g) * .97 / som
            for i in r:
                g["sp"][i]["loon"] = max(minimum(g), round(g["sp"][i]["loon"] * f, 1))
    for i in g["vrij"]:
        g["sp"][i]["loon"], g["sp"][i]["jaren"] = 0, 0


def talent(g, rng):
    for p in g["sp"].values():
        lt = leeftijd(g, p)
        # wie jong is en nu al veel kan of hoog gekozen werd, heeft gemiddeld meer in zich
        p["tal"] = round(max(-1.8, min(2, rng.gauss(0, .75) + (.35 if 0 < p["pick"] <= 10 and lt < 24 else 0))), 2)


def lichting(g, rng):
    """Zestig verzonnen spelers voor de volgende draft, elk gemaakt naar het profiel van een bestaande speler."""
    uit, namen, model = {}, {p["naam"] for p in g["sp"].values()}, [s for s in D["spelers"] if s["mpg2"] > 14]
    diep = rng.gauss(0, .5)
    for n in range(60):
        while True:
            naam = f"{rng.choice(VOOR)} {rng.choice(ACHTER)}"
            if naam not in namen:
                break
        namen.add(naam)
        m = rng.choice(model)
        lt = rng.choice((19, 19, 19, 20, 20, 21, 22, 22)) + rng.random() * .9
        p = {"id": f"d{g['jaar'] + 1}_{n}", "naam": naam, "pos": m["pos"], "lengte": m["lengte"] + rng.randint(-2, 2),
             "geb": round(g["jaar"] + 1.5 - lt, 2), "ervaring": 0, "pick": 0, "mpg2": 0, "herkomst": None, "off": m["off"], "def": m["def"],
             "tal": round(max(-1.8, min(2.4, rng.gauss(.1, .85))), 2), "loon": 0, "jaren": 0, "loop": [], **{k: m[k] for k in RUW}}
        doel = -5.6 + diep + max(0, rng.expovariate(1 / 1.7)) + .35 * (lt - 19) + (rng.uniform(.8, 2.5) if n < 4 else 0)
        for _ in range(4):
            groei(p, (min(doel, 1.5) - waarde(p)) * .6, rng=rng)
        uit[p["id"]] = p
    return uit


def zet_koers(g, t, koers):
    bestuur.zet_koers(g, t, koers, vast(g, t), hard(g))


def vast(g, t):
    """Payroll zonder de vraagprijzen van eigen spelers die nog geen contract hebben."""
    return round(loonsom(g, t) - sum(x["loon"] for x in g["aflopend"].get(t, {}).values()), 1)


def tussenstand(g):
    """Alle managers met hun score, de beste bovenaan. Het lopende seizoen telt naar rato mee."""
    uit = []
    for t, m in g["managers"].items():
        nr, s = m.get("nr", 0), g["stand"][t]
        oud = [x for x in g["loopbaan"] if x.get("nr", 0) == nr]
        if g["fase"] in ("draft", "zomer"):              # het oordeel is al geveld en staat in de loopbaan
            nu = sum(loopbaanscore(x) for x in oud if x["jaar"] == g["jaar"])
            oud = [x for x in oud if x["jaar"] < g["jaar"]]
        else:
            nu = bestuur.lopend(g, t)
        duels = bestuur.onderling(g, t)
        uit.append({"nr": nr, "naam": m["naam"], "team": t, "w": s["w"], "v": s["v"], "seizoen": nu, "score": nu + sum(map(loopbaanscore, oud)),
                    "reputatie": m.get("reputatie", 25), "titels": sum(x["uitslag"] == "Kampioen" for x in g["loopbaan"] if x.get("nr", 0) == nr) + (g["fase"] == "klaar" and g["kampioen"] == t),
                    "seizoenen": len({x["jaar"] for x in g["loopbaan"] if x.get("nr", 0) == nr} | {g["jaar"]}), "onderling": [sum(x[k] for x in duels.values()) for k in (0, 1)], "rivaal": bestuur.rivaalpunten(g, t)})
    uit.sort(key=lambda x: (-x["score"], -x["w"], x["nr"]))
    for x in uit:
        x["plek"] = 1 + sum(y["score"] > x["score"] for y in uit)
    return uit


def _oordeel(g, t):
    x, weg = bestuur.oordeel(g, t)
    g["loopbaan"].append(x)
    voor_anderen(g, t, f"{g['managers'][t]['naam']} sluit het seizoen af met {x['w']} zeges. {x['uitslag']}.", "manager")
    if weg:
        g["ontslag"][t] = bestuur.ontslagen(g, t)
        voor_anderen(g, t, f"{g['managers'][t]['naam']} is ontslagen bij de {TEAMS[t]['naam']}.", "manager")
        meld(g, f"De {TEAMS[t]['naam']} hebben je ontslagen. Vier teams willen met je praten.", "bestuur", t)
    else:
        g["aanbod"][t] = bestuur.aanbod(g, t)
        for n in g["aanbod"][t]:
            meld(g, f"De {TEAMS[n]['naam']} willen je als manager. Beslis voor de draft begint, bij Board.", "bestuur", t)


def baan(g, t, nieuw):
    if nieuw not in g["ontslag"].get(t, []) + g["aanbod"].get(t, []) or nieuw in g["managers"]:
        raise Fout("Dat team zoekt geen manager.")
    zelf = t not in g["ontslag"]
    g.get("bod", {}).pop(t, None)
    for i in list(g["aflopend"].pop(t, {})):         # wie nog geen contract had, is vrij
        _los(g, i)
    g["managers"][nieuw] = g["managers"].pop(t)
    g["ontslag"].pop(t, None)
    g["aanbod"].pop(t, None)
    g["bestuur"].pop(t, None)
    while sum(g["staf"][t].values()) > bestuur.STAFPUNTEN:
        g["staf"][t][max(g["staf"][t], key=g["staf"][t].get)] -= 1
    g["klaar"] = [x for x in g["klaar"] if x != t]
    g["staf_draft"] = [x for x in g.get("staf_draft", []) if x != t]
    g["voorstel"] = [v for v in g.get("voorstel", []) if t not in (v["van"], v["aan"])]
    g["plan"][t]["auto"] = True
    g["bestuur"][nieuw] = bestuur.nieuw(60 if zelf else 55)
    v = verwacht(g)[nieuw]
    g["bestuur"][nieuw]["start"] = [g["jaar"] + 1, round(.85 * v + 6)]
    g["scouts"][nieuw] = ["draft", "vrij", "vrij"][:g["staf"][nieuw]["scouts"]]
    g["staf_open"][nieuw] = True
    g["plan"][nieuw]["auto"] = True
    voor_anderen(g, nieuw, f"{g['managers'][nieuw]['naam']} {"stapt over naar" if zelf else "begint opnieuw bij"} de {TEAMS[nieuw]['naam']}.", "manager")
    meld(g, f"Je begint {"" if zelf else "opnieuw "}bij de {TEAMS[nieuw]['naam']}.", "bestuur", nieuw)


def instap(g, t, naam, nr):
    """Een nieuwe manager neemt een computerteam over in een lopende competitie."""
    if any(m.get("nr", 0) == nr for m in g["managers"].values()):
        raise Fout("Je doet al mee.")
    if g["fase"] not in ("seizoen", "zomer"):
        raise Fout("Tijdens de play-offs en de draft kan er niemand instappen. Wacht tot de zomer.")
    if t not in bestuur.instapteams(g):
        raise Fout("Dat team kun je niet overnemen.")
    s, n = g["stand"][t], g["stand"][t]["w"] + g["stand"][t]["v"]
    g["managers"][t] = {"naam": naam, "nr": nr, "reputatie": 25, **({"vanaf": [g["jaar"], s["w"], s["v"], g["dag"]]} if g["fase"] == "seizoen" and n else {})}
    b = g["bestuur"][t] = bestuur.nieuw(60)
    g["scouts"][t] = ["draft", "vrij", "vrij"][:g["staf"][t]["scouts"]]
    g["staf_open"][t], g["plan"][t]["auto"] = g["fase"] == "zomer" or g["dag"] == 0, True
    while sum(g["staf"][t].values()) > bestuur.STAFPUNTEN:
        g["staf"][t][max(g["staf"][t], key=g["staf"][t].get)] -= 1
    g["voorstel"] = [v for v in g["voorstel"] if t not in (v["van"], v["aan"])]
    for m, r in g.get("bod", {}).items():             # een bod van een computerteam vervalt als een mens het overneemt
        g["bod"][m] = {i: x for i, x in r.items() if x["team"] != t}
    if g["fase"] == "zomer":
        g["aflopend"][t] = {}
        b["start"] = [g["jaar"] + 1, round(.85 * verwacht(g)[t] + 6)]
    else:
        zet_doelen(g, t)
        if n:                                          # wat al gespeeld is, staat vast; het doel gaat over de rest
            b["verwacht"] = b["roster"] = max(4, round(s["w"] + b["verwacht"] * (82 - n) / 82))
            b["start"] = [g["jaar"], b["verwacht"]]
            bestuur._doel(b)
    voor_anderen(g, t, f"{naam} stapt in en neemt de {TEAMS[t]['naam']} over.", "manager")
    meld(g, f"Welkom bij de {TEAMS[t]['naam']}. " + (f"Het bestuur verwacht dit seizoen {b['zeges']} zeges." if g["fase"] == "seizoen" else "De zomer is bezig: bouw aan je roster voor volgend seizoen."), "bestuur", t)


def einde_seizoen(g, volgorde_teams):
    """Na de finale: oordeel, statistieken bijschrijven, afscheid, zomergroei en de draftvolgorde."""
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-einde")
    waar = {i: t for t, r in g["selectie"].items() for i in r}
    for i, s in g["stat"].items():
        p = g["sp"].get(i)
        if p and s["w"]:
            p["loop"].append([g["jaar"], waar.get(i), s["w"], *(round(x / s["w"], 1) for x in (s["min"], s["pts"], s["orb"] + s["drb"], s["ast"])), cijfer(waarde(p))])
            p["mpg2"] = round(s["min"] / s["w"], 1)
    kandidaat = [i for i, s in g["stat"].items() if s["w"] > 50 and waar.get(i)]
    beste = max(kandidaat, key=lambda i: waarde(g["sp"][i]) * 2 + g["stat"][i]["pts"] / g["stat"][i]["w"] * .3 + g["stand"][waar[i]]["w"] * .12)
    g["historie"].append({"jaar": g["jaar"], "kampioen": g["kampioen"], "mvp": [g["sp"][beste]["naam"], waar[beste]], **archief.prijzen(g, kandidaat, waar, beste)})
    liga(g, f"MVP van {seizoen(g['jaar'])}: {g['sp'][beste]['naam']} ({TEAMS[waar[beste]]['naam']}).", "loopbaan")
    for t in list(g["managers"]):
        _oordeel(g, t)
    bestuur.nieuw_aanzien(g)
    g["fase"] = "draft"
    ontwikkel.ronde(g, .5, rng)
    for p in g["sp"].values():
        p["ervaring"] += 1
        p["jaren"] = max(0, p["jaren"] - 1)
    for i, p in list(g["sp"].items()):
        lt, v = leeftijd(g, p), waarde(p)
        stop = (lt > 34.5 and rng.random() < .1 + .12 * (lt - 34.5) - .05 * v) or lt > 42 or (i in g["vrij"] and (v < -5.5 or lt > 33))
        if stop:
            t = waar.get(i)
            if t:
                g["selectie"][t].remove(i)
                g["volgorde"][t].remove(i)
                g["doelen"].get(t, {}).pop(i, None)
                if t in g["managers"] or v > 3:
                    meld(g, f"{p['naam']} ({int(lt)}) stopt met basketbal.", "", t if v <= 3 else None)
            else:
                g["vrij"].remove(i)
            archief.afscheid(g, p)
            del g["sp"][i]
    # draftvolgorde: loting om de eerste vier plekken tussen de teams zonder play-offs
    po = {t for s in g["series"][0] for t in (s["a"], s["b"])}
    rij = volgorde_teams[::-1]
    los, loting = [t for t in rij if t not in po], []
    kans = {t: k for t, k in zip(los, (14, 14, 14, 12.5, 10.5, 9, 7.5, 6, 4.5, 3, 2, 1.5, 1, .5))}
    while len(loting) < 4:
        t = rng.choices(list(kans), kans.values())[0]
        loting.append(t)
        del kans[t]
    een = loting + [t for t in los if t not in loting] + [t for t in rij if t in po]
    eig = {(r, van): e for j, r, van, e in g["picks"] if j == g["jaar"] + 1}
    g["draft"] = [{"nr": n + 1, "van": t, "team": eig[(r, t)], "wie": None} for n, (r, t) in enumerate([(1, t) for t in een] + [(2, t) for t in rij])]
    g["picks"] = [x for x in g["picks"] if x[0] > g["jaar"] + 1]
    g["staf_open"] = {t: True for t in g["managers"]}
    g["dood"] = {t: [[b, j - 1] for b, j in r if j > 1] for t, r in g["dood"].items()}


def draftwaarde(g, p):
    return .35 * waarde(p) + .65 * piek(g, p)


def _pak(g, d, i):
    p = g["lichting"].pop(i)
    p.update(pick=d["nr"] if d["nr"] <= 30 else 0, loon=rookieloon(g, d["nr"]), jaren=4 if d["nr"] <= 30 else 2, herkomst=[g["jaar"] + 1, d["nr"]])
    g["sp"][i] = p
    g["selectie"][d["team"]].append(i)
    g["volgorde"][d["team"]].append(i)
    d["wie"] = p["naam"]
    d["id"] = i
    if d["team"] in g["managers"]:
        meld(g, f"Je kiest {p['naam']} als nummer {d['nr']}.", "draft", d["team"])
    if d["nr"] <= 3:
        liga(g, f"De {TEAMS[d['team']]['naam']} kiezen {p['naam']} als nummer {d['nr']} in de draft.", "draftnieuws", d["team"])


def draft(g, t, kies=None, alles=False):
    """Loop de draft door tot een manager aan de beurt is. kies: id van een speler; alles: de staf kiest."""
    is_manager(g, t)
    if g["fase"] != "draft":
        raise Fout("Er is nu geen draft.")
    g["aanbod"].pop(t, None)
    g.setdefault("staf_draft", [])
    if alles and t not in g["staf_draft"]:
        g["staf_draft"].append(t)
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-draft-{sum(bool(d['wie']) for d in g['draft'])}")
    for d in g["draft"]:
        if d["wie"]:
            continue
        rij = sorted(g["lichting"], key=lambda i: -draftwaarde(g, g["lichting"][i]) - rng.gauss(0, 1.1))
        if d["team"] in g["managers"]:
            m = d["team"]
            staf = m in g["staf_draft"]                 # deze manager laat zijn staf kiezen
            if not staf and (m != t or not kies):
                return
            keus = None if staf else kies
            if keus and keus not in g["lichting"]:
                raise Fout("Die speler is al gekozen.")
            if not keus:                            # je staf kijkt naar wat je scouts weten
                def gok(i):
                    a, b = ontwikkel.schatting(g, m, i, "piek", piek(g, g["lichting"][i]), 5)
                    c, e = ontwikkel.schatting(g, m, i, "nu", waarde(g["lichting"][i]), 3)
                    return .65 * (a + b) + .35 * (c + e)
                rij = sorted(g["lichting"], key=gok, reverse=True)
            _pak(g, d, keus or rij[0])
            if not staf:
                kies = None
        else:
            _pak(g, d, rij[0])
    _zomer(g)


def _zomer(g):
    """Contracten lopen af. Computerteams beslissen meteen, managers krijgen hun eigen spelers eerst te spreken."""
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-zomer")
    for i, p in g["lichting"].items():
        if waarde(p) > -5:
            g["sp"][i] = p
            g["vrij"].append(i)
    g["lichting"] = {}
    g["staf_draft"], g["aanbod"] = [], {}
    g["fase"], g["ronde"] = "zomer", 1
    g["blessure"] = {}
    g["plafond"] = round(g["plafond"] * 1.04, 1)
    g["aflopend"] = {t: {} for t in g["managers"]}
    for t in TEAMS:
        for i in [i for i in g["selectie"][t] if g["sp"][i]["jaren"] <= 0]:
            p = g["sp"][i]
            g["selectie"][t].remove(i)
            g["volgorde"][t].remove(i)
            if t in g["managers"] and acht(g) and mensen.sfeer(g, t, i) < mensen.WEG:
                _los(g, i)
                meld(g, f"{p['naam']} is te ontevreden om bij te tekenen en vertrekt.", "contract", t)
                continue
            if t in g["managers"]:
                g["aflopend"][t][i] = {"loon": vraagprijs(g, t, i, eigen=True), "jaren": _wens(g, p)}
                continue
            prijs = vraagprijs(g, t, i, eigen=True)
            if waarde(p) > -2.2 and loonsom(g, t) + prijs < hard(g) * .98 and rng.random() < (.93 if waarde(p) > 2.5 and leeftijd(g, p) < 27 else .72):
                _teken(g, t, i, prijs, _wens(g, p))
            else:
                _los(g, i)
    for t in g["managers"]:
        n = len(g["aflopend"][t])
        meld(g, f"De zomer begint. De salary cap is {g['plafond']:.0f} miljoen. " + (f"{n} van je spelers {'heeft' if n == 1 else 'hebben'} een nieuw contract nodig." if n else "Al je contracten lopen door."), "contract", t)
    g["bod"] = {}
    if zeven(g):
        _bieden(g)


def _los(g, i):
    g["sp"][i].update(loon=0, jaren=0)
    g["vrij"].append(i)
    g["doelen"] = {t: {a: b for a, b in d.items() if a != i} for t, d in g["doelen"].items()}


def _wens(g, p):
    lt = leeftijd(g, p)
    return 4 if lt < 29 else 3 if lt < 32 else 2 if lt < 35 else 1


def vraagprijs(g, t, i, jaren=None, eigen=False):
    p = g["sp"][i]
    x = markt(g, p)
    s = g["stand"][t]
    winst = s["w"] / max(1, s["w"] + s["v"])
    x *= 1 - .015 * (bestuur.GROOTTE[t] - 3)          # een grote markt trekt spelers
    x *= 1.12 - .24 * winst - (.04 if eigen else 0)  # liever naar een ploeg die wint, liever blijven
    if g["fase"] == "zomer" and not eigen:
        x *= {1: 1.06, 2: .95, 3: .82}.get(g["ronde"], .82)
    elif g["fase"] != "zomer":
        x *= .75
    if eigen:
        x /= mensen.tevreden(g, t, i, .1)            # wie ontevreden is, vraagt meer
    if jaren:
        x *= 1 + .05 * abs(_wens(g, p) - jaren)      # korter of langer dan hij wil, kost extra
    b = g.get("bod", {}).get(t, {}).get(i) if eigen else None
    return max(minimum(g), round(x, 1), b["loon"] if b else 0)


def _teken(g, t, i, loon, jaren):
    if i in g["vrij"]:
        g["vrij"].remove(i)
    g["sp"][i].update(loon=loon, jaren=jaren)
    g["selectie"][t].append(i)
    g["volgorde"][t].append(i)


def teken(g, t, i, jaren=1):
    """Een vrije speler of een eigen speler met een aflopend contract vastleggen."""
    is_manager(g, t)
    if g["fase"] not in ("zomer", "seizoen"):
        raise Fout("Nu kun je geen contracten sluiten.")
    if jaren not in (1, 2, 3, 4):
        raise Fout("Een contract duurt een tot vier jaar.")
    eigen = i in g["aflopend"].get(t, {})
    if not eigen and i not in g["vrij"]:
        raise Fout("Die speler is geen free agent meer.")
    if g["fase"] == "seizoen":
        jaren = 1
    ruim = 18 if g["fase"] == "zomer" else MAXIMAAL
    if len(g["selectie"][t]) >= ruim:
        raise Fout(f"Je hebt al {ruim} spelers.")
    prijs = vraagprijs(g, t, i, jaren, eigen)
    som = loonsom(g, t) - (g["aflopend"][t][i]["loon"] if eigen else 0) + prijs
    nood = len(g["selectie"][t]) < MINIMAAL and prijs <= minimum(g)      # tot 13 spelers mag je altijd aanvullen
    if som > hard(g, t) and not nood:
        raise Fout(f"Dan kom je op {som:.0f} miljoen. Je hard cap is {hard(g, t):.0f}.")
    if not eigen and som > g["plafond"] and prijs > minimum(g):
        raise Fout(f"Dan kom je op {som:.0f} miljoen. Boven de salary cap van {g['plafond']:.0f} mag je alleen eigen spelers of spelers voor het minimumsalaris vastleggen.")
    if eigen:
        del g["aflopend"][t][i]
        g.get("bod", {}).get(t, {}).pop(i, None)
    voor = verwacht(g) if g["fase"] == "seizoen" else None
    _teken(g, t, i, prijs, jaren)
    bestuur.roster_anders(g, [t], voor)
    ontwikkel._leer(g, t, i, .1)
    meld(g, f"{g['sp'][i]['naam']} tekent voor {jaren} jaar, {prijs:.1f} miljoen per seizoen.", "contract", t)
    if waarde(g["sp"][i]) > 2.5:
        voor_anderen(g, t, f"{g['sp'][i]['naam']} tekent bij de {TEAMS[t]['naam']}.", "contract")


def laat_gaan(g, t, i):
    is_manager(g, t)
    if i in g["aflopend"].get(t, {}):
        del g["aflopend"][t][i]
        g.get("bod", {}).get(t, {}).pop(i, None)
        _los(g, i)
    elif i in g["selectie"][t]:
        if g["fase"] not in ("zomer", "seizoen"):
            raise Fout("Nu ligt je roster vast.")
        if g["fase"] == "seizoen" and len(g["selectie"][t]) <= MINIMAAL:
            raise Fout(f"Je hebt minstens {MINIMAAL} spelers nodig.")
        voor = verwacht(g) if g["fase"] == "seizoen" else None
        g["selectie"][t].remove(i)
        g["volgorde"][t].remove(i)
        bestuur.roster_anders(g, [t], voor)
        p = g["sp"][i]
        if p["loon"] > minimum(g) * 1.2:            # contracten zijn gegarandeerd: het geld blijft meetellen
            g["dood"].setdefault(t, []).append([p["loon"], p["jaren"]])
        _los(g, i)
    else:
        raise Fout("Die speler zit niet bij je team.")
    meld(g, f"{g['sp'][i]['naam']} vertrekt.", "contract", t)


def voor_anderen(g, t, tekst, soort):
    for m in g["managers"]:
        if m != t and len(g["managers"]) > 1:
            meld(g, tekst, soort, m)
            g["nieuws"][0]["liga"] = []                  # telt als nieuws van anderen


def staf_regelt(g, m):
    """Een manager die er niet is: de staf houdt eigen spelers en brengt het roster op orde."""
    for i in sorted(g["aflopend"].get(m, {}), key=lambda i: -waarde(g["sp"][i])):
        if waarde(g["sp"][i]) > -2 and len(g["selectie"][m]) < MAXIMAAL:
            try:
                teken(g, m, i, 2)
            except Fout:
                pass
    _op_maat(g, m)


def _bieden(g):
    """Andere teams bieden op spelers van managers zonder contract. Evenaren kan tot het eind van de ronde."""
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-bod-{g['ronde']}")
    beloofd = {}                                     # wat een team deze ronde al bood
    for t in sorted(g["managers"]):
        n = 0
        for i in sorted(g["aflopend"].get(t, {}), key=lambda i: (-waarde(g["sp"][i]), i)):
            p = g["sp"][i]
            if n >= 3 or waarde(p) < -1.5 or rng.random() > (.65 if waarde(p) > 0 else .4):
                continue
            loon = round(vraagprijs(g, t, i, eigen=True) * rng.uniform(1.02, 1.2), 1)
            kan = [x for x in TEAMS if x not in g["managers"] and len(g["selectie"][x]) < MAXIMAAL and loonsom(g, x) + beloofd.get(x, 0) + loon <= g["plafond"]]
            if not kan:
                continue
            x = max(kan, key=lambda x: g["aanzien"][x] + rng.random() * 60)
            beloofd[x] = beloofd.get(x, 0) + loon
            g["bod"].setdefault(t, {})[i] = {"team": x, "loon": loon}
            g["aflopend"][t][i]["loon"] = loon
            n += 1
            meld(g, f"De {TEAMS[x]['naam']} bieden {p['naam']} {str(loon).replace('.', ',')} miljoen. Leg hem deze ronde vast, anders vertrekt hij.", "contract", t)


def _vertrek(g):
    """Wie een bod had en niet is vastgelegd, tekent bij het andere team."""
    for t, r in g.get("bod", {}).items():
        for i, b in r.items():
            x = b["team"]
            if i not in g["aflopend"].get(t, {}) or x in g["managers"] or len(g["selectie"][x]) >= MAXIMAAL:
                continue
            del g["aflopend"][t][i]
            _teken(g, x, i, b["loon"], _wens(g, g["sp"][i]))
            g["doelen"].get(t, {}).pop(i, None)
            meld(g, f"{g['sp'][i]['naam']} kiest voor het bod van de {TEAMS[x]['naam']} en vertrekt.", "contract", t)
            if waarde(g["sp"][i]) > 2.5:
                voor_anderen(g, t, f"{g['sp'][i]['naam']} tekent bij de {TEAMS[x]['naam']}.", "contract")
    g["bod"] = {}


def staf_houdt(g, m):
    """Een manager die er niet is: de staf evenaart het bod op zijn betere spelers."""
    for i in list(g.get("bod", {}).get(m, {})):
        try:
            teken(g, m, i, _wens(g, g["sp"][i]))
        except Fout:
            pass


def markt_ronde(g):
    """Computerteams halen vrije spelers. Elke ronde zakken de prijzen, maar de besten zijn dan weg."""
    rng = random.Random(f"{g['zaad']}-{g['jaar']}-markt-{g['ronde']}")
    laatste = g["ronde"] >= 3
    teams = [t for t in TEAMS if t not in g["managers"]]
    for x in range(12 if laatste else 3):
        rng.shuffle(teams)
        teams.sort(key=lambda t: loonsom(g, t) - rng.random() * 25)
        for t in teams:
            if len(g["selectie"][t]) >= (15 if laatste and g["vrij"] and max(waarde(g["sp"][i]) for i in g["vrij"]) > .5 else 14 if laatste else 13):
                continue
            som, pos = loonsom(g, t), {q: sum(g["sp"][i]["pos"] == q for i in g["selectie"][t]) for q in "GFC"}
            zwakst = sorted(waarde(g["sp"][i]) for i in g["selectie"][t])[-8:][:1] or [-9]
            for i in sorted(g["vrij"], key=lambda i: -waarde(g["sp"][i]) + rng.gauss(0, .8) + .8 * max(0, pos[g["sp"][i]["pos"]] - 5))[:25]:
                prijs = vraagprijs(g, t, i)
                if not laatste and waarde(g["sp"][i]) < zwakst[0]:
                    continue
                if som + prijs <= g["plafond"] or (prijs <= minimum(g) * 1.6 and som + prijs < hard(g)):
                    _teken(g, t, i, prijs, max(1, _wens(g, g["sp"][i]) - (prijs < 4)))
                    if waarde(g["sp"][i]) > 3.5:
                        liga(g, f"{g['sp'][i]['naam']} tekent bij de {TEAMS[t]['naam']} ({prijs:.0f} miljoen per seizoen).", "contract", t)
                    break


def zomer(g, t):
    """Een ronde verder in de zomer."""
    is_manager(g, t)
    if g["fase"] != "zomer":
        raise Fout("Het is geen zomer.")
    if g["ronde"] >= 4:
        raise Fout("De markt is gesloten. Begin het seizoen.")
    _vertrek(g)
    markt_ronde(g)
    handel.opruimen(g, True)
    handel.ronde(g)
    g["ronde"] += 1
    if zeven(g) and g["ronde"] < 4:
        _bieden(g)


def aanvullen(g):
    """Computerteams naar 13 tot 15 spelers."""
    for t in TEAMS:
        if t not in g["managers"]:
            _op_maat(g, t)


def _op_maat(g, t):
    r = g["selectie"][t]
    while len(r) > MAXIMAAL:
        i = min(r, key=lambda i: draftwaarde(g, g["sp"][i]) if leeftijd(g, g["sp"][i]) < 24 else waarde(g["sp"][i]))
        r.remove(i)
        g["volgorde"][t].remove(i)
        _los(g, i)
    while len(r) < MINIMAAL + 1 and g["vrij"]:
        _teken(g, t, max(g["vrij"], key=lambda i: waarde(g["sp"][i])), minimum(g), 1)
