import datetime as dt

import numpy as np

from sim.people import (BANKS, GIVEN_F, GIVEN_M, SURNAMES, TOWNS, misspell, pick, random_dob,
                        zipf_weights)

MIN = 1.0
HOUR = 60.0
DAY = 1440.0

# Calibrated background. Sources for each number are in report/ASSUMPTIONS.md.
REALISTIC = dict(
    n=5000, window=88, start=dt.date(2026, 9, 1), age="young", jan1=0.06, towns=90, town_skew=0.7, pin_mode="towns",
    ifsc_mode="branch", branches=3, amount_mode="steps", clock="diurnal", tick=1 / 60, surge=0.25,
    id_form="hex16", channel=(0.90, 0.04, 0.06), name_tie=0.8, middle=0.08,
    household=0.035, repeat=0.04, shops=9, shop_size=(6, 45), workplaces=5, passed_on=0.002, ring_share=(0.04, 0.08),
    pool=120, local=0.9, overlap=0.1,
)


def wild_style(rng, n=5000):
    # Every knob another team might have turned differently is drawn at random, so nothing can be learned about one
    # generator in particular.
    sharing = rng.choice([0.0, 0.5, 1.0, 2.0, 7.0], p=[0.2, 0.22, 0.3, 0.18, 0.1])
    return dict(
        n=n, window=int(rng.choice([7, 14, 30, 45, 60, 75, 89])), start=dt.date(2026, int(rng.integers(7, 11)), 1),
        age=str(rng.choice(["young", "flat"])), jan1=float(rng.choice([0, 0, 0.03, 0.10])),
        towns=int(rng.choice([8, 12, 20, 40, 80, 102])), town_skew=float(rng.uniform(0, 1.3)),
        pin_mode=str(rng.choice(["towns", "fixed", "any"], p=[0.4, 0.45, 0.15])),
        ifsc_mode=str(rng.choice(["branch", "pool", "any"], p=[0.35, 0.25, 0.4])),
        branches=int(rng.integers(1, 7)), amount_mode=str(rng.choice(["steps", "round", "free", "log"])),
        clock=str(rng.choice(["diurnal", "flat"])), tick=float(rng.choice([1 / 60, 1, 5])),
        surge=float(rng.choice([0, 0.2, 0.6])), id_form=str(rng.choice(["hex16", "hex12", "hex32", "num", "tag"])),
        channel=tuple(rng.dirichlet([12, 2, 2])), name_tie=float(rng.uniform(0, 1)), middle=float(rng.uniform(0, 0.2)),
        household=0.03 * sharing * float(rng.uniform(0.3, 1.5)), repeat=0.03 * sharing * float(rng.uniform(0.3, 1.5)),
        shops=int(rng.integers(0, 14)) if sharing and rng.random() < 0.75 else 0, shop_size=(3, int(rng.integers(8, 70))),
        workplaces=int(rng.integers(0, 10)) if rng.random() < 0.6 else 0,
        passed_on=float(rng.choice([0, 0.002, 0.006])), ring_share=(0.021, 0.095), pool=int(rng.choice([10, 30, 120])),
        local=float(rng.choice([1.0, 0.8, 0.2])), overlap=float(rng.choice([0, 0.1, 0.3])),
    )


class World:
    def __init__(self, seed, style=None):
        self.rng = np.random.default_rng(seed)
        self.style = style or wild_style(self.rng)
        self.rows = []
        self.used = set()
        r, s = self.rng, self.style
        region = [(k, p) for k in TOWNS for p in TOWNS[k]]
        order = r.permutation(len(region))[:s["towns"]]
        self.towns = [region[i] for i in order]
        self.town_p = zipf_weights(len(self.towns), s["town_skew"])
        self.surge_days = r.integers(0, s["window"], size=max(1, s["window"] // 20))
        self.pool = [self.any_ifsc() for _ in range(s["pool"])]
        self.branch_cache = {}

    def new_id(self, kind):
        r, form = self.rng, self.style["id_form"]
        while True:
            h = r.bytes(16).hex()
            v = {"hex16": h[:16], "hex12": h[:12], "hex32": h, "num": str(int(h[:12], 16))[:12],
                 "tag": kind[:3].upper() + "-" + h[:10].upper()}[form]
            if form == "hex16" and kind == "device":
                v = "d_" + v
            if v not in self.used:
                self.used.add(v)
                return v

    def near_id(self, value):
        # A few characters changed, as when a cloned app re-salts part of a fingerprint.
        chars = list(value)
        for i in self.rng.choice(np.arange(4, len(chars)), size=int(self.rng.integers(1, 3)), replace=False):
            chars[i] = pick(self.rng, "0123456789")
        return "".join(chars)

    def any_ifsc(self, bank=None):
        r = self.rng
        return "%s0%06d" % (bank or pick(r, BANKS), int(r.integers(1000, 999999)))

    def town(self):
        return int(self.rng.choice(len(self.towns), p=self.town_p))

    def pin(self, town):
        r, mode = self.rng, self.style["pin_mode"]
        base = self.towns[town][1]
        if mode == "fixed":
            return str(base)
        if mode == "any":
            return str(int(r.integers(110001, 855999)))
        return str(base + min(98, int(r.geometric(0.12)) - 1))

    def ifsc(self, town):
        r, s = self.rng, self.style
        if s["ifsc_mode"] == "any":
            return self.any_ifsc()
        if s["ifsc_mode"] == "pool":
            return pick(r, self.pool)
        # Branch codes near home, with some accounts kept from an earlier town.
        if r.random() < 0.15:
            town = self.town()
        bank = BANKS[int(r.choice(len(BANKS), p=zipf_weights(len(BANKS), 1.0)))]
        key = (town, bank, int(r.integers(s["branches"])))
        if key not in self.branch_cache:
            self.branch_cache[key] = self.any_ifsc(bank)
        return self.branch_cache[key]

    def person(self, town=None, surname=None):
        r, s = self.rng, self.style
        town = self.town() if town is None else town
        region = self.towns[town][0] if r.random() < s["name_tie"] else pick(r, list(SURNAMES))
        given = pick(r, GIVEN_M if r.random() < 0.62 else GIVEN_F)
        surname = surname or pick(r, SURNAMES[region])
        mid = " " + pick(r, ["Kumar", "Devi", "Lal", "Bai", "Prasad"]) if r.random() < s["middle"] else ""
        return dict(name=given + mid + " " + surname, surname=surname, dob=random_dob(r, s), town=town, pin=self.pin(town))

    def clock(self, day=None):
        r, s = self.rng, self.style
        if day is None:
            day = int(r.integers(0, s["window"]))
            if r.random() < s["surge"]:
                day = min(s["window"] - 1, max(0, int(pick(r, self.surge_days) + r.integers(0, 2))))
        if s["clock"] == "flat":
            return day * DAY + r.uniform(0, DAY)
        hour = r.normal(13, 2.6) if r.random() < 0.45 else r.normal(20, 2.0)
        return day * DAY + (hour % 24) * HOUR

    def amount(self):
        r, mode = self.rng, self.style["amount_mode"]
        if mode == "steps":
            steps = [1000, 2000, 3000, 5000, 8000, 10000, 15000, 20000, 25000, 30000, 40000, 50000]
            return pick(r, steps, [.05, .07, .09, .16, .09, .17, .10, .11, .05, .05, .03, .03])
        if mode == "round":
            return int(r.integers(1, 51)) * 1000
        if mode == "free":
            return int(r.integers(1000, 50001))
        return int(np.clip(round(float(r.lognormal(9.2, 0.75)) / 100) * 100, 1000, 50000))

    def row(self, person, t, **fixed):
        r, s = self.rng, self.style
        t = min(max(t, 0.0), s["window"] * DAY - 1)
        out = dict(t=round(t / s["tick"]) * s["tick"], name=person["name"], dob=person["dob"], pin=person["pin"],
                   device=None, sim=None, account=None, ifsc=None, amount=None,
                   channel=str(r.choice(["android", "ios", "web"], p=s["channel"])), ring="", family="", story="solo")
        out.update(fixed)
        for kind in ("device", "sim", "account"):
            out[kind] = out[kind] or self.new_id(kind)
        out["ifsc"] = out["ifsc"] or self.ifsc(person["town"])
        out["amount"] = out["amount"] or self.amount()
        return out

    # Honest people who also share things. Each one is an innocent story the detector has to respect.

    def household(self):
        r = self.rng
        head = self.person()
        device, sim = self.new_id("device"), self.new_id("sim")
        account, ifsc = self.new_id("account"), self.ifsc(head["town"])
        t0, together = self.clock(), r.random() < 0.4
        out = []
        for k in range(int(r.choice([2, 3, 4, 5], p=[.6, .25, .1, .05]))):
            p = head if k == 0 else self.person(head["town"], head["surname"] if r.random() < 0.85 else None)
            p["pin"] = head["pin"]
            t = t0 + r.uniform(5, 180) * k if together else self.clock()
            own = r.random() < 0.8 or k == 0
            out.append(self.row(p, t, device=device, sim=sim if r.random() < 0.35 or k == 0 else None,
                                account=account if k == 0 or not own else None, ifsc=ifsc if not own or k == 0 else None,
                                story="household"))
        return out

    def repeat(self):
        r = self.rng
        p = self.person()
        ids = dict(device=self.new_id("device"), sim=self.new_id("sim"), account=self.new_id("account"), ifsc=self.ifsc(p["town"]))
        t, out = self.clock(), []
        for k in range(int(r.choice([2, 3, 4, 6], p=[.65, .22, .1, .03]))):
            q = dict(p)
            if k and r.random() < 0.15:
                q["name"] = misspell(r, p["name"])
            if k and r.random() < 0.12:
                ids["device"] = self.new_id("device")
            if k and r.random() < 0.08:
                ids["sim"] = self.new_id("sim")
            out.append(self.row(q, t, story="repeat", **ids))
            t += r.choice([r.uniform(2, 90), r.uniform(1, 20) * DAY])
            if t > self.style["window"] * DAY:
                break
        return out

    def shop(self):
        # A service centre or phone shop that fills forms for walk-in customers on its own handset.
        r = self.rng
        town, device = self.town(), self.new_id("device")
        size = int(r.integers(self.style["shop_size"][0], self.style["shop_size"][1] + 1))
        camp = r.random() < 0.1
        day = int(r.integers(0, self.style["window"]))
        home = lambda: town if r.random() < self.style["local"] else None
        return [self.row(self.person(home()), self.clock(day if camp else None), device=device, story="shop")
                for _ in range(size)]

    def workplace(self):
        # A factory or hostel where everyone banks at the salary branch and hears about the app the same week.
        r = self.rng
        town = self.town()
        pin, ifsc = self.pin(town), self.any_ifsc()
        day, spread = int(r.integers(0, self.style["window"])), int(r.integers(2, 21))
        out = []
        for _ in range(int(r.integers(4, 28))):
            p = self.person(town)
            p["pin"] = pin if r.random() < 0.8 else p["pin"]
            t = self.clock(min(self.style["window"] - 1, day + int(r.integers(0, spread))))
            out.append(self.row(p, t, ifsc=ifsc if r.random() < 0.85 else None, story="workplace"))
        return out

    def passed_on_sim(self):
        # A SIM lent or handed to someone else: two strangers, one SIM.
        sim = self.new_id("sim")
        return [self.row(self.person(), self.clock(), sim=sim, story="passed-on sim") for _ in range(2)]

    def fill_honest(self, total):
        r, s, rows = self.rng, self.style, []
        for _ in range(s["shops"]):
            rows += self.shop()
        for _ in range(s["workplaces"]):
            rows += self.workplace()
        for _ in range(int(s["passed_on"] * total / 2)):
            rows += self.passed_on_sim()
        while sum(x["story"] == "household" for x in rows) < s["household"] * total:
            rows += self.household()
        while sum(x["story"] == "repeat" for x in rows) < s["repeat"] * total:
            rows += self.repeat()
        # Innocent habits overlap: families and returning customers walk into the same shops.
        desks = sorted({x["device"] for x in rows if x["story"] == "shop"})
        for x in rows:
            if desks and x["story"] in ("household", "repeat") and r.random() < s["overlap"]:
                x["device"] = pick(r, desks)
        rows = rows[:total]
        while len(rows) < total:
            rows.append(self.row(self.person(), self.clock()))
        return rows

    def build(self, crews):
        # crews: list of functions (world, honest_rows) -> ring rows. Rings are placed after the honest crowd exists,
        # because some of them hide inside it.
        s = self.style
        honest = self.fill_honest(s["n"])
        taken, k = [], 0
        for crew in crews:
            ring = crew(self, honest)
            if not ring or (k >= 3 and len(taken) + len(ring) > 0.1 * s["n"]):
                continue
            k += 1
            for x in ring:
                x["ring"] = "R%d" % k
            taken += ring
        solo = [i for i, x in enumerate(honest) if x["story"] == "solo"]
        drop = set(self.rng.choice(solo, size=len(taken), replace=False).tolist()) if taken else set()
        rows = [x for i, x in enumerate(honest) if i not in drop] + taken
        self.rng.shuffle(rows)
        rows.sort(key=lambda x: x["t"])
        return rows
