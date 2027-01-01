#!/usr/bin/env python3
"""Maakt spelers.json uit echte wedstrijdcijfers.

Bron: SportsDataverse (sportsdataverse.org), CC BY 4.0, bestanden bron/pb<jaar>.csv.
Per speler: cijfers per 36 minuten over vorig en dit seizoen (dit seizoen telt dubbel),
naar het gemiddelde van zijn positie getrokken als hij weinig speelde. De waarde van een
speler (punten per 100 aanvallen) komt uit een regressie op echte wedstrijduitslagen.

spelers.json is het vaste begin: de deelversie en de live cijfers (deel/live) gaan uit van de volgorde erin. Maak het
bestand dus niet opnieuw zolang er spellen lopen. bereken() rekent hetzelfde uit zonder iets te bewaren.
"""
import csv, json, os, collections

HIER = os.path.dirname(os.path.abspath(__file__))
SEIZOENEN = {2026: 0.5, 2027: 1.0}          # jaartal = einde van het seizoen
DIVISIES = {
    "Oost": {"Atlantic": "BOS BKN NY PHI TOR", "Central": "CHI CLE DET IND MIL", "Southeast": "ATL CHA MIA ORL WSH"},
    "West": {"Northwest": "DEN MIN OKC POR UTAH", "Pacific": "GS LAC LAL PHX SAC", "Southwest": "DAL HOU MEM NO SA"},
}
TEAMS = {t: (c, d) for c, ds in DIVISIES.items() for d, ts in ds.items() for t in ts.split()}
KOL = {"fgm": "field_goals_made", "fga": "field_goals_attempted", "tpm": "three_point_field_goals_made",
       "tpa": "three_point_field_goals_attempted", "ftm": "free_throws_made", "fta": "free_throws_attempted",
       "orb": "offensive_rebounds", "drb": "defensive_rebounds", "ast": "assists", "stl": "steals",
       "blk": "blocks", "tov": "turnovers", "pf": "fouls", "pts": "points", "pm": "plus_minus"}
FEAT = ["extra", "gebruik", "ast", "tov", "orb", "drb", "stl", "blk", "tpa", "pf"]


def getal(x):
    try:
        return float(str(x).replace("+", "") or 0)
    except ValueError:
        return 0.0


def los_op(A, b):
    """Gauss-eliminatie voor een klein stelsel."""
    n = len(b)
    M = [r[:] + [b[i]] for i, r in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                for c in range(i, n + 1):
                    M[r][c] -= f * M[i][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def bereken(map_=None, SEIZOENEN=SEIZOENEN):
    """Alles uitrekenen uit map_/pb<jaar>.csv. Geeft de inhoud van spelers.json terug."""
    map_ = map_ or os.path.join(HIER, "bron")
    som = collections.defaultdict(lambda: collections.Counter())
    info, teaminfo, duels = {}, {}, collections.defaultdict(lambda: collections.defaultdict(list))
    uitslag, laatste = {}, {}
    for jaar, gewicht in SEIZOENEN.items():
        with open(os.path.join(map_, f"pb{jaar}.csv"), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                t = r["team_abbreviation"]
                if r["season_type"] != "2" or t not in TEAMS:
                    continue
                pid = r["athlete_id"]
                if jaar == max(SEIZOENEN):
                    if pid not in laatste or r["game_date"] >= laatste[pid][0]:
                        laatste[pid] = (r["game_date"], t)
                    teaminfo[t] = {"stad": r["team_location"], "naam": r["team_name"],
                                   "kleur": "#" + r["team_color"], "kleur2": "#" + r["team_alternate_color"]}
                    info[pid] = (r["athlete_display_name"], (r["athlete_position_abbreviation"] or "F")[-1])
                m = getal(r["minutes"])
                if m <= 0:
                    continue
                s = som[pid]
                v = {k: getal(r[c]) for k, c in KOL.items()}
                for k, x in v.items():
                    s[k] += gewicht * x
                s["min"] += gewicht * m
                s["wed"] += gewicht
                if jaar == max(SEIZOENEN):
                    s["min_nu"] += m
                    s["wed_nu"] += 1
                v["min"] = m
                duels[(r["game_id"], t)]["spelers"].append((pid, m, v))
                uitslag[(r["game_id"], t)] = (r["opponent_team_abbreviation"], getal(r["team_score"]),
                                              r["home_away"] == "home", jaar)

    # gemiddelden van de competitie en per positie
    pos_van = lambda p: info.get(p, ("", "F"))[1]
    tot, per_pos = collections.Counter(), collections.defaultdict(collections.Counter)
    for p, s in som.items():
        tot.update(s)
        per_pos[pos_van(p)].update(s)
    lg = {k: tot[k] / tot["min"] * 36 for k in KOL}
    pct = lambda s, a, b: s[a] / max(1e-9, s[b])
    lg_tsa = tot["pts"] / (tot["fga"] + 0.44 * tot["fta"])

    prof = {}
    for p, s in som.items():
        q, W = per_pos[pos_van(p)], 350.0
        r = {}
        for k in ("fga", "tpa", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf"):
            # wie nauwelijks speelt, is meestal iets minder dan het gemiddelde van zijn positie
            basis = q[k] / q["min"] * 36 * (0.88 if k not in ("tov", "pf") else 1.08)
            r[k] = (s[k] * 36 + basis * W) / (s["min"] + W)
        q2 = (q["fgm"] - q["tpm"]) / (q["fga"] - q["tpa"])
        r["p2"] = (s["fgm"] - s["tpm"] + (q2 - .02) * 120) / (s["fga"] - s["tpa"] + 120)
        r["p3"] = (s["tpm"] + (pct(q, "tpm", "tpa") - .02) * 200) / (s["tpa"] + 200)
        r["pv"] = (s["ftm"] + (pct(q, "ftm", "fta") - .01) * 50) / (s["fta"] + 50)
        r["tpa"] = min(r["tpa"], r["fga"] * .97)
        pts = 2 * (r["fga"] - r["tpa"]) * r["p2"] + 3 * r["tpa"] * r["p3"] + r["fta"] * r["pv"]
        tsa = r["fga"] + .44 * r["fta"]
        r["extra"] = pts - lg_tsa * tsa
        r["gebruik"] = tsa + r["tov"]
        r["pts"] = pts
        r["pm"] = s["pm"] / (s["min"] + 900) * 36
        prof[p] = r

    # regressie: punten per 100 aanvallen = eigen vijftal + tegenstander + thuis
    def team(g, t):
        sp = duels[(g, t)]["spelers"]
        mt = sum(m for _, m, _ in sp)
        x = [sum(5 * m / mt * prof[p][f] for p, m, _ in sp) for f in FEAT]
        w = {k: sum(v[k] for _, _, v in sp) for k in ("fga", "fta", "orb", "tov")}
        return x, w["fga"] + .44 * w["fta"] - w["orb"] + w["tov"], mt
    rijen = []
    werkelijk = collections.defaultdict(list)
    tempo = []
    for (g, t), (o, score, thuis, jaar) in uitslag.items():
        if (g, o) not in uitslag:
            continue
        x, pa, mt = team(g, t)
        y, pb, _ = team(g, o)
        poss = (pa + pb) / 2
        if poss < 60:
            continue
        rijen.append((x + y + [1.0 if thuis else -1.0], score / poss * 100))
        tempo.append(poss / mt * 240)
        if jaar == max(SEIZOENEN):
            werkelijk[t].append((score, uitslag[(g, o)][1], poss))
    n = len(rijen[0][0])
    gem = [sum(r[0][i] for r in rijen) / len(rijen) for i in range(n)]
    std = [max(1e-9, (sum((r[0][i] - gem[i]) ** 2 for r in rijen) / len(rijen)) ** .5) for i in range(n)]
    ygem = sum(r[1] for r in rijen) / len(rijen)
    Z = [[(r[0][i] - gem[i]) / std[i] for i in range(n)] for r in rijen]
    Y = [r[1] - ygem for r in rijen]
    lam = 60.0
    A = [[sum(z[i] * z[j] for z in Z) + (lam if i == j else 0) for j in range(n)] for i in range(n)]
    b = [sum(z[i] * y for z, y in zip(Z, Y)) for i in range(n)]
    w = [c / s for c, s in zip(los_op(A, b), std)]
    k = len(FEAT)
    wo, wd = w[:k], w[k:2 * k]
    print("wedstrijden", len(rijen), "gem. per 100:", round(ygem, 1), "tempo", round(sum(tempo) / len(tempo), 1))
    print("aanval     ", {f: round(x, 2) for f, x in zip(FEAT, wo)})
    print("verdediging", {f: round(-x, 2) for f, x in zip(FEAT, wd)}, "thuis", round(w[-1], 2))
    mid = [gem[i] / 5 for i in range(k)]

    # gemiddelde verdedigende waarde per positie, voor twee derde weggestreept
    ruw = lambda p: -sum(wd[i] * (prof[p][f] - mid[i]) for i, f in enumerate(FEAT))
    DEMP = {}
    for q in "GFC":
        ps = [p for p in prof if pos_van(p) == q]
        DEMP[q] = .67 * sum(ruw(p) * som[p]["min"] for p in ps) / sum(som[p]["min"] for p in ps)

    # leeftijd, lengte, ervaring en draft uit dezelfde bron
    bio_ = os.path.join(map_, "kern2027.csv")          # de live cijfers hebben dit niet nodig
    kern = {r["athlete_id"]: r for r in csv.DictReader(open(bio_, encoding="utf-8"))} if os.path.exists(bio_) else {}

    def bio(p):
        k = kern.get(p, {})
        d = (k.get("date_of_birth") or "2001-01-01")[:10].split("-")
        return {"geb": round(int(d[0]) + (int(d[1]) - 1) / 12 + int(d[2]) / 365, 2), "lengte": round(getal(k.get("height") or 79) * 2.54),
                "ervaring": int(getal(k.get("experience_years"))), "pick": int(getal(k.get("draft_selection"))) if k.get("draft_round") == "1" else 0}

    spelers = []
    for p, (datum, t) in laatste.items():
        if p not in prof:
            continue
        r = prof[p]
        off = sum(wo[i] * (r[f] - mid[i]) for i, f in enumerate(FEAT))
        dfn = -sum(wd[i] * (r[f] - mid[i]) for i, f in enumerate(FEAT))
        # het plus/min-cijfer weegt licht mee, vooral voor verdedigers die weinig in de cijfers staan
        plus = r["pm"] * .30
        s = som[p]
        mpg = s["min"] / s["wed"]
        # Een regressie op teams ziet niet hoe zwaar het is om veel aanvallen zelf af te maken,
        # en overschat centers: er staat er altijd maar een. Speeltijd is het oordeel van de coach.
        off = .75 * off + .28 * (r["gebruik"] - mid[1]) + plus * .4 + .05 * (mpg - 22)
        dfn = .55 * (dfn - DEMP[pos_van(p)]) + plus * .6 + .04 * (mpg - 22)
        spelers.append({"id": p, "naam": info[p][0], "pos": info[p][1], "team": t, "laatst": datum,
                        "mpg": round(s["min_nu"] / s["wed_nu"], 1) if s["wed_nu"] else 0.0, "gp": int(s["wed_nu"]), "mpg2": round(mpg, 1),
                        "off": round(off, 2), "def": round(dfn, 2), **bio(p),
                        **{a: round(r[a], 4) for a in ("fga", "tpa", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf", "p2", "p3", "pv", "pts")}})
    spelers.sort(key=lambda s: -(s["off"] + s["def"]))
    werk = {t: {"net": round(100 * sum(a - b for a, b, _ in v) / sum(p for _, _, p in v), 2),
                "winst": sum(a > b for a, b, _ in v), "verlies": sum(a < b for a, b, _ in v)} for t, v in werkelijk.items()}
    zalen = os.path.join(map_, "zalen.json")           # Wikidata (CC0), twee zelf aangevuld
    zalen = json.load(open(zalen, encoding="utf-8")) if os.path.exists(zalen) else {}
    teams = {t: {**teaminfo[t], "conf": c, "div": d, "zaal": zalen.get(t, ""), "echt": werk[t]} for t, (c, d) in TEAMS.items()}
    lgn = {k2: round(x, 4) for k2, x in lg.items()}
    lgn.update(p2=(tot["fgm"] - tot["tpm"]) / (tot["fga"] - tot["tpa"]), p3=pct(tot, "tpm", "tpa"), pv=pct(tot, "ftm", "fta"),
               tempo=sum(tempo) / len(tempo), per100=ygem)
    return {"bron": "SportsDataverse (sportsdataverse.org), CC BY 4.0", "tot": max(d for d, _ in laatste.values()),
               "competitie": lgn, "weeg": {f: [round(wo[i], 4), round(wd[i], 4)] for i, f in enumerate(FEAT)}, "lg_tsa": lg_tsa, "teams": teams, "spelers": spelers}, werk


def main():
    d, werk = bereken()
    json.dump(d, open(os.path.join(HIER, "spelers.json"), "w"), ensure_ascii=False, indent=0)
    spelers = d["spelers"]
    print(len(spelers), "spelers")
    for s in spelers[:25]:
        print(f"{s['naam']:26}{s['team']:5}{s['pos']} {s['off']:6.1f}{s['def']:6.1f} {s['off']+s['def']:6.1f}  {s['pts']:.1f}p {s['mpg']}m")
    # klopt de som van de spelers met het echte teamresultaat?
    xs, ys = [], []
    for t in TEAMS:
        sp = [s for s in spelers if s["team"] == t]
        m = sum(s["mpg"] * s["gp"] for s in sp)
        xs.append(sum(5 * s["mpg"] * s["gp"] / m * (s["off"] + s["def"]) for s in sp)); ys.append(werk[t]["net"])
    mx, my = sum(xs) / 30, sum(ys) / 30
    cov = sum((a - mx) * (c - my) for a, c in zip(xs, ys))
    print("samenhang som spelers en echt saldo", round(cov / (sum((a - mx) ** 2 for a in xs) * sum((c - my) ** 2 for c in ys)) ** .5, 2),
          "helling", round(cov / sum((a - mx) ** 2 for a in xs), 2))


if __name__ == "__main__":
    main()
