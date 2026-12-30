"""De wedstrijdberekening: aanval voor aanval, met echte spelerscijfers als basis.

Eigen ontwerp. Drie ideeen komen uit wat de maker van Basketball GM over zijn spel schrijft:
aanval voor aanval rekenen, ploegen die achterstaan spelen iets beter, kortere rotaties in
de play-offs. Er is geen code overgenomen.
"""
import random
from bisect import bisect
from itertools import accumulate

from basis import MINUTEN, MINUTEN_PO, posities
from plannen import AANVAL, TEGEN, VERD

STAT = ("min", "pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "orb", "drb", "ast", "stl", "blk", "tov", "pf", "pm")
# de stijl van een systeem mag op zichzelf geen punten opleveren; gemeten met toets_plannen.py
NEUTRAAL = {'motion': -0.22, 'pnr': -0.06, 'vijfuit': -1.43, 'princeton': -0.26, 'triangle': 0.05, 'post': 1.02, 'iso': 1.39, 'snel': -1.23, 
            'man': -0.06, 'switch': -1.07, 'drop': -0.31, 'blitz': 0.68, 'zone23': -0.57, 'zone32': -0.09, 'boxone': 0.32, 
            'press': 1.6}


def kies(rng, spelers, gewichten):
    c = list(accumulate(gewichten))
    return spelers[min(bisect(c, rng.random() * c[-1]), len(spelers) - 1)]


class Ploeg:
    def __init__(self, code, spelers, aanval="pnr", verd="man", tempo="gewoon", rebound="gewoon", pa=0.0, pd=0.0,
                 schema=None, spil=None, schot=0.0, kracht=1.0, playoffs=False):
        """spelers: op volgorde van de rotatie, alleen wie fit is. pa en pd: voordeel van het speelplan per 100 aanvallen."""
        self.code, self.aanval, self.verd_, self.spil = code, aanval, verd, spil
        self.sa, self.sv = AANVAL[aanval][2], VERD[verd][2]
        self.pa, self.pd = pa - NEUTRAAL.get(aanval, 0), pd - NEUTRAAL.get(verd, 0)
        self.schot, self.kracht = schot, kracht
        self.tempo = {"rustig": .975, "gewoon": 1, "snel": 1.025}[tempo] * self.sa[3] * self.sv[3]
        # vol op de aanvallende rebound betekent minder mensen terug in de verdediging
        self.orb, risico = {"terug": (.86, .75), "gewoon": (1, 0), "aanval": (1.15, -.85)}[rebound]
        self.pd += risico
        self.orb *= self.sa[4]
        schema = schema or (MINUTEN_PO if playoffs else MINUTEN)
        doel = [schema[i] if i < len(schema) else 0 for i in range(len(spelers))]
        # altijd acht man beschikbaar en samen 240 minuten, niemand boven de 44
        for i in range(min(8, len(doel))):
            doel[i] = max(doel[i], 0.5)
        for _ in range(6):
            som = sum(doel)
            doel = [min(44, d * 240 / som) for d in doel]
        self.sp = spelers
        self.doel = {s["id"]: d for s, d in zip(spelers, doel)}
        self.stat = {s["id"]: dict.fromkeys(STAT, 0) for s in spelers}
        self.punten, self.veld, self.uit = 0, [], set()
        self.basis = [s["id"] for s in spelers[:5]]

    def wissel(self, gespeeld, slot):
        """Kies vijf man: wie het verst achterloopt op zijn speeltijd. Aan het begin de basis, in de slotfase de besten."""
        fit = [s for s in self.sp if s["id"] not in self.uit]
        if gespeeld < 5 or slot:
            keus = fit[:5]
        else:
            def achter(s):
                i = s["id"]
                blijft = 1.6 if any(v is s for v in self.veld) else 0
                if self.stat[i]["pf"] >= 2 + gespeeld // 12 and gespeeld < 42:
                    blijft -= 7               # foutenlast: even op de bank
                return self.doel[i] * min(1, gespeeld / 48 + .06) - self.stat[i]["min"] + blijft
            rij = sorted((s for s in fit if self.doel[s["id"]] > 0) or fit, key=achter, reverse=True)
            keus = rij[:5]
            if len(keus) < 5:
                keus += [s for s in fit if s not in keus][:5 - len(keus)]
            # niet vijf kleintjes en niet meer dan twee centers
            if not any("C" in posities(s) for s in keus):
                c = [s for s in rij[5:8] if "C" in posities(s)]
                if c:
                    keus[4] = c[0]
        self.veld = keus
        self.meng()

    def fouten(self):
        """Wie maakt de fout? Met vier of vijf fouten speel je voorzichtiger."""
        rem = (1, 1, 1, .8, .45, .2, .1)
        return [(s["pf"] + .5) * rem[min(6, self.stat[s["id"]]["pf"])] for s in self.veld]

    def meng(self):
        v = self.veld
        gem = lambda k: sum(s[k] for s in v) / 5
        self.last = [(s["fga"] + .44 * s["fta"] + s["tov"]) ** 1.12 * (1.18 if s["id"] == self.spil else 1) for s in v]
        # samen te weinig scorend vermogen: ieder moet meer dan hij kan. Te veel: er is maar een bal.
        self.gebruik = sum(s["fga"] + .44 * s["fta"] + s["tov"] for s in v)
        self.verd = sum(s["def"] for s in v)
        self.g = {k: gem(k) for k in ("ast", "orb", "drb", "stl", "blk", "tov", "pf")}


class Wedstrijd:
    def __init__(self, thuis, uit, lg, rng=None, verslag=False, thuisvoordeel=1.6):
        self.p, self.lg, self.rng = (thuis, uit), lg, rng or random.Random()
        self.verslag = [] if verslag else None
        self.kwart = [[], []]
        self.tv = thuisvoordeel
        self.norm = (lg["fga"] + .44 * lg["fta"] + lg["tov"]) * 5

    def speel(self):
        tempo = self.lg["tempo"]
        for q in self.p:
            tempo *= q.tempo
        tempo *= self.rng.gauss(1, .035)
        duur, periode = 48 / (2 * tempo), 0
        bal, aanvallen, over = self.rng.randrange(2), [0, 0], False
        while True:
            lengte = 12 if periode < 4 else 5
            begin = 48 + 5 * (periode - 4) if periode >= 4 else 12 * periode
            voor = [q.punten for q in self.p]
            klok, n = 0.0, 0
            while klok < lengte - duur / 2:
                nu = begin + klok
                if n % 7 == 0:
                    verschil = abs(self.p[0].punten - self.p[1].punten)
                    slot = (periode == 3 and klok > 7 and verschil < 14) or periode > 3
                    for q in self.p:
                        q.wissel(nu, slot)
                d = min(duur * self.rng.uniform(.55, 1.45), lengte - klok)
                self.aanval(bal, nu + d)
                for q in self.p:
                    for s in q.veld:
                        q.stat[s["id"]]["min"] += d
                aanvallen[bal] += 1
                bal, klok, n = 1 - bal, klok + d, n + 1
            for i in (0, 1):
                self.kwart[i].append(self.p[i].punten - voor[i])
            periode += 1
            bal = periode % 2
            if periode >= 4 and self.p[0].punten != self.p[1].punten:
                break
        self.aanvallen = sum(aanvallen) / 2
        return self

    def meld(self, t, i, tekst):
        if self.verslag is not None:
            self.verslag.append([round(t, 2), i, tekst, self.p[0].punten, self.p[1].punten])

    def scoor(self, i, n):
        self.p[i].punten += n
        for j, teken in ((i, n), (1 - i, -n)):
            for s in self.p[j].veld:
                self.p[j].stat[s["id"]]["pm"] += teken

    def aanval(self, i, t, diep=0):
        rng, a, v, lg = self.rng, self.p[i], self.p[1 - i], self.lg
        r = rng.random
        s = kies(rng, a.veld, a.last)
        st = a.stat[s["id"]]
        eind = s["fga"] + .44 * s["fta"] + s["tov"]
        # verdediging, thuisvoordeel en stand, omgerekend naar punten per 100 aanvallen
        marge = max(-25, min(25, a.punten - v.punten))
        p100 = -v.verd + self.tv * (1.1 if i == 0 else -1.1) - marge * .20
        # vijf mensen die samen meer willen dan er te schieten valt, kiezen betere schoten uit
        p100 += 38 * max(-.25, min(.25, a.gebruik / self.norm - 1))
        p100 += (a.g["ast"] - lg["ast"]) * .9
        p100 += a.pa - v.pd + TEGEN[a.aanval][v.verd_]
        moe = st["min"] - 36
        if moe > 0:
            p100 -= moe * .5
        d = p100 / 100 / 2.05                    # verandering van de kans op raak

        # balverlies
        p_tov = s["tov"] / eind * (1 + .22 * (v.g["stl"] / lg["stl"] - 1)) - d * .12
        p_tov *= a.sa[2] * v.sv[2]
        if r() < p_tov:
            st["tov"] += 1
            if r() < .56 * v.g["stl"] / lg["stl"]:
                dief = kies(rng, v.veld, [x["stl"] + .1 for x in v.veld])
                v.stat[dief["id"]]["stl"] += 1
                self.meld(t, 1 - i, f"{dief['naam']} onderschept de bal van {s['naam']}")
            else:
                self.meld(t, i, f"Balverlies van {s['naam']}")
            return

        rest = s["fga"] + .44 * s["fta"]
        p_vrij = .435 * s["fta"] / rest
        p_drie = s["tpa"] / s["fga"]
        p_drie = min(.96, p_drie * a.sa[0] * v.sv[0])
        p_vrij *= a.sa[1] * v.sv[1]

        if r() < p_vrij:                          # fout op een schot
            f = kies(rng, v.veld, v.fouten())
            self.fout(1 - i, f, t)
            n = 3 if r() < p_drie * .12 else 2
            raak = sum(r() < s["pv"] + a.schot for _ in range(n))
            st["fta"] += n
            st["ftm"] += raak
            st["pts"] += raak
            if raak:
                self.scoor(i, raak)
            self.meld(t, i, f"{s['naam']} raakt {raak} van {n} vrije worpen")
            if raak < n and r() < .12:
                self.rebound(i, t, diep)
            return

        drie = r() < p_drie
        p = (s["p3"] + .009 + d * .8) if drie else (s["p2"] + .011 + d * 1.1)
        if drie:
            p += a.schot
        st["fga"] += 1
        if drie:
            st["tpa"] += 1
        if r() < p:
            n = 3 if drie else 2
            st["fgm"] += 1
            st["tpm"] += drie
            st["pts"] += n
            tekst = f"{s['naam']} scoort " + ("een driepunter" if drie else "twee punten")
            if r() < (.83 if drie else .52) * (.58 + .45 * a.g["ast"] / lg["ast"]):
                m = [x for x in a.veld if x is not s]
                g = kies(rng, m, [x["ast"] ** 1.1 + .1 for x in m])
                a.stat[g["id"]]["ast"] += 1
                tekst += f", op aangeven van {g['naam']}"
            self.scoor(i, n)
            if not drie and r() < .055 * s["fta"] / max(1, lg["fta"]):
                self.fout(1 - i, kies(rng, v.veld, v.fouten()), t)
                st["fta"] += 1
                if r() < s["pv"] + a.schot:
                    st["ftm"] += 1
                    st["pts"] += 1
                    self.scoor(i, 1)
                    tekst += " en maakt de bonusworp"
            self.meld(t, i, tekst)
            return
        if r() < (.03 if drie else .155) * v.g["blk"] / lg["blk"]:
            b = kies(rng, v.veld, [x["blk"] ** 1.1 + .02 for x in v.veld])
            v.stat[b["id"]]["blk"] += 1
            self.meld(t, 1 - i, f"{b['naam']} blokt {s['naam']}")
        else:
            self.meld(t, i, f"{s['naam']} mist " + ("van drie" if drie else "van twee"))
        self.rebound(i, t, diep)

    def rebound(self, i, t, diep):
        a, v, lg, rng = self.p[i], self.p[1 - i], self.lg, self.rng
        aan = a.g["orb"] / lg["orb"] * a.orb * v.sv[4] * a.kracht
        ver = v.g["drb"] / lg["drb"] * v.kracht
        if rng.random() < .09:                    # bal uit: rebound voor de ploeg, niet voor een speler
            return
        if rng.random() < .268 * aan / (.268 * aan + .732 * ver):
            x = kies(rng, a.veld, [y["orb"] + .1 for y in a.veld])
            a.stat[x["id"]]["orb"] += 1
            if diep < 3:
                self.aanval(i, t, diep + 1)
        else:
            x = kies(rng, v.veld, [y["drb"] ** 1.08 + .3 for y in v.veld])
            v.stat[x["id"]]["drb"] += 1

    def fout(self, j, s, t):
        q = self.p[j]
        q.stat[s["id"]]["pf"] += 1
        # overige fouten (geen schot) tellen mee zonder gevolgen voor de bal
        if self.rng.random() < .75:
            x = kies(self.rng, q.veld, q.fouten())
            q.stat[x["id"]]["pf"] += 1
        for x in list(q.veld):
            if q.stat[x["id"]]["pf"] >= 6 and x["id"] not in q.uit and len(q.sp) - len(q.uit) > 5:
                q.uit.add(x["id"])
                self.meld(t, j, f"{x['naam']} moet eraf met zes fouten")
                q.wissel(max(6, t), False)
