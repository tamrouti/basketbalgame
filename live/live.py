#!/usr/bin/env python3
"""Maakt echt.json: de nieuwste echte cijfers voor een lopend spel. Draait elke nacht op GitHub (.github/workflows/live.yml).

Bron: SportsDataverse (sportsdataverse.org), CC BY 4.0. In het resultaat staan geen namen, alleen cijfers in de volgorde van volgorde.json.
"""
import collections, csv, datetime, json, os, sys, tempfile, urllib.error, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.dirname(HIER), os.path.dirname(os.path.dirname(HIER))]
import maak_spelers

URL = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/espn_nba_player_boxscores/player_box_{}.csv"
VELD = ("off", "def", "fga", "tpa", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf", "p2", "p3", "pv")


def gebeurd(pad, volgorde):
    """Wie was wanneer afwezig, en wie wisselde van team? De bron geeft per wedstrijd de lijst van elk team.

    af:  {nummer: [[eerste gemiste dag, laatste gemiste dag of null als hij nog afwezig is], ...]}, vanaf twee gemiste wedstrijden
    weg: [[nummer, van, naar, dag], ...]
    """
    nr = {p: n for n, p in enumerate(volgorde)}
    dagen, per, minuten = collections.defaultdict(set), collections.defaultdict(dict), collections.defaultdict(list)
    with open(pad, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t, p = r["team_abbreviation"], r["athlete_id"]
            if r["season_type"] != "2" or t not in maak_spelers.TEAMS:
                continue
            m = maak_spelers.getal(r["minutes"])
            dagen[t].add(r["game_date"])
            per[p][r["game_date"]] = t, m > 0 or r["reason"] == "COACH'S DECISION"
            if m > 0:
                minuten[p].append(m)
    af, weg = {}, []
    for p, d in per.items():
        if p not in nr:
            continue
        delen = []                                   # aaneengesloten tijd bij een team: [team, eerste dag, aantal]
        for dag in sorted(d):
            if not delen or delen[-1][0] != d[dag][0]:
                delen.append([d[dag][0], dag, 0])
            delen[-1][2] += 1
        # een of twee wedstrijden ergens tussendoor is ruis in de bron
        delen = [x for n, x in enumerate(delen) if x[2] > 2 or n in (0, len(delen) - 1)]
        delen = [x for n, x in enumerate(delen) if not n or x[0] != delen[n - 1][0]]
        weg += [[nr[p], a[0], b[0], b[1]] for a, b in zip(delen, delen[1:])]
        if sum(minuten[p]) < 14 * max(1, len(minuten[p])):      # wie weinig speelt, is vaak gewoon niet opgeroepen
            continue
        reeks, rij = [], []
        for n, (t, begin, _) in enumerate(delen):
            eind = delen[n + 1][1] if n + 1 < len(delen) else "9"
            rij += [x for x in sorted(dagen[t]) if (begin <= x or not n) and x < eind]
        for dag in rij:
            if dag in d and d[dag][1]:
                if len(reeks) > 1:
                    af.setdefault(nr[p], []).append([reeks[0], reeks[-1]])
                reeks = []
            else:
                reeks.append(dag)
        if len(reeks) > 1:
            af.setdefault(nr[p], []).append([reeks[0], None])
    return {"af": af, "weg": sorted(weg, key=lambda x: (x[3], x[0]))}


def main(uit):
    nu = datetime.date.today()
    jaar = nu.year + (nu.month >= 10)               # jaartal = einde van het seizoen
    with tempfile.TemporaryDirectory() as m:
        for j in (jaar - 1, jaar):
            try:
                urllib.request.urlretrieve(URL.format(j), os.path.join(m, f"pb{j}.csv"))
            except urllib.error.HTTPError as f:
                if f.code == 404 and j == jaar:     # het nieuwe seizoen is nog niet begonnen
                    print("nog geen cijfers van dit seizoen")
                    return
                raise
        d, _ = maak_spelers.bereken(m, {jaar - 1: .5, jaar: 1.0})
        volgorde = json.load(open(os.path.join(HIER, "volgorde.json")))
        echt = gebeurd(os.path.join(m, f"pb{jaar}.csv"), volgorde)
    bij = {s["id"]: s for s in d["spelers"]}
    rij = [bij.get(i) for i in volgorde]
    if sum(x is not None for x in rij) < 200:
        raise SystemExit("te weinig spelers herkend; niets gewijzigd")
    json.dump({"bron": d["bron"], "tot": d["tot"], "seizoen": jaar - 1, **echt, "p": [s and [s["team"], s["mpg2"], *(s[k] for k in VELD)] for s in rij]}, open(uit, "w"), separators=(",", ":"))
    print(d["tot"], sum(x is not None for x in rij), "spelers,", len(echt["af"]), "afwezig geweest,", len(echt["weg"]), "van team gewisseld")


if __name__ == "__main__":
    main(sys.argv[1])
