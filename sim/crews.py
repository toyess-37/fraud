import numpy as np

from sim.people import misspell, nudge_dob, pick
from sim.world import DAY, HOUR

# A crew is described by how it treats each thing it cannot avoid leaving behind. Six named families are fixed points
# of this grammar; training also samples arbitrary combinations.


def plan_times(w, n, when):
    r, span = w.rng, w.style["window"] * DAY
    kind, x = when
    if kind == "burst":
        t0 = r.uniform(0, max(1, span - x * HOUR))
        return np.sort(t0 + r.uniform(0, x * HOUR, n))
    if kind == "cadence":
        gaps = x * r.uniform(0.8, 1.2, n)
        return r.uniform(0, max(1, span - gaps.sum())) + np.cumsum(gaps)
    if kind == "nights":
        nights = np.sort(r.integers(0, w.style["window"], size=max(1, int(x))))
        return np.sort([pick(r, nights) * DAY + (r.uniform(22, 28) % 24) * HOUR for _ in range(n)])
    if kind == "drip":
        gaps = x * DAY * r.uniform(0.5, 1.5, n)
        total = gaps.sum()
        if total > span * 0.95:
            gaps *= span * 0.95 / total
        return r.uniform(0, max(1, span - gaps.sum())) + np.cumsum(gaps)
    return np.sort([w.clock() for _ in range(n)])


def plan_ids(w, n, kind, how):
    r = w.rng
    if how == "fresh":
        return [w.new_id(kind) for _ in range(n)]
    if how == "one":
        v = w.new_id(kind)
        return [v] * n
    if how == "near":
        v = w.new_id(kind)
        return [v] + [w.near_id(v) for _ in range(n - 1)]
    k = max(1, int(np.ceil(n / how)))
    pool = [w.new_id(kind) for _ in range(k)]
    return [pool[i] for i in r.permutation(np.arange(n) % k)]


def plan_people(w, n, who, where):
    r = w.rng
    town = w.town()
    base = w.person(town)
    cast = [w.person(town) for _ in range(max(2, n // 5))]
    out = []
    for i in range(n):
        if who == "edits":
            p = dict(base)
            p["name"] = misspell(r, base["name"]) if i else base["name"]
            p["dob"] = nudge_dob(r, base["dob"]) if r.random() < 0.7 else base["dob"]
        elif who == "cast":
            p = dict(pick(r, cast))
            p["name"] = misspell(r, p["name"]) if r.random() < 0.6 else p["name"]
            p["dob"] = nudge_dob(r, p["dob"]) if r.random() < 0.3 else p["dob"]
        else:
            p = w.person(town)
        if where == "pin":
            p["pin"] = base["pin"]
        elif where == "anywhere":
            p["town"] = w.town()
            p["pin"] = w.pin(p["town"])
        out.append(p)
    return out


def run_crew(w, honest, spec):
    r, n = w.rng, int(spec["size"])
    times = plan_times(w, n, spec["when"])
    people = plan_people(w, n, spec["who"], spec["where"])
    ids = {k: plan_ids(w, n, k, spec[k]) for k in ("device", "sim", "account")}
    if spec.get("relay"):
        # Each application shares exactly one thing with the one before it, and never the same kind twice running.
        last = None
        for i in range(1, n):
            kind = pick(r, [k for k in ("device", "sim", "account") if k != last])
            ids[kind][i] = ids[kind][i - 1]
            last = kind
    if spec.get("cover"):
        shops = {}
        for x in honest:
            if x["story"] == "shop":
                shops.setdefault(x["device"], []).append(x)
        if shops:
            host = shops[pick(r, sorted(shops))]
            ids["device"] = [host[0]["device"] if r.random() < 0.85 else d for d in ids["device"]]
            for p in people:
                p["pin"] = host[0]["pin"] if r.random() < 0.5 else p["pin"]

    bank = w.any_ifsc()
    mules = [w.any_ifsc(bank[:4] if spec["branch"] == "bank" else None) for _ in range(3)]
    top = int(pick(r, [20000, 25000, 30000, 40000, 50000]))
    branch_of = {}
    rows = []
    for i in range(n):
        acct = ids["account"][i]
        ifsc = {"one": bank, "bank": w.any_ifsc(bank[:4]), "few": pick(r, mules)}.get(spec["branch"])
        if spec["branch"] in ("one", "few") and r.random() < 0.08:
            ifsc = None
        ifsc = branch_of.setdefault(acct, ifsc or w.ifsc(people[i]["town"]))
        amount = {"fixed": top, "band": top - int(r.integers(0, 5)) * 500}.get(spec["amount"])
        rows.append(w.row(people[i], times[i], device=ids["device"][i], sim=ids["sim"][i], account=acct, ifsc=ifsc,
                          amount=amount, family=spec["family"], story="ring"))
    return rows


def _u(r, a, b):
    return float(np.exp(r.uniform(np.log(a), np.log(b))))


FAMILIES = {
    "one till": lambda r: dict(
        size=r.integers(6, 30), device="fresh", sim="fresh", account=int(r.choice([2, 3, 5])), who="strangers",
        where="town", branch="few", amount="band", when=("burst", _u(r, 12, 240))),
    "reset farm": lambda r: dict(
        size=r.integers(5, 25), device="fresh", sim="fresh", account=int(r.choice([1, 1, 2])), who="edits",
        where="town", branch="few", amount="band", when=("cadence", _u(r, 20, 600))),
    "relay": lambda r: dict(
        size=r.integers(8, 28), device="fresh", sim="fresh", account="fresh", relay=True, who="strangers",
        where="town", branch="any", amount="honest", when=("drip", _u(r, 0.1, 1.5))),
    "branch camp": lambda r: dict(
        size=r.integers(12, 40), device="fresh", sim="fresh", account="fresh", who="strangers",
        where="town", branch="one", amount="band", when=("cadence", _u(r, 5, 60))),
    "shop cover": lambda r: dict(
        size=r.integers(6, 20), device="fresh", sim=int(r.choice([1, 2])), account=2, cover=True, who="strangers",
        where="town", branch="one", amount="band", when=("nights", r.integers(1, 5))),
    "slow drip": lambda r: dict(
        size=r.integers(8, 24), device=int(r.choice([2, 3])), sim=2, account="fresh", who="cast",
        where="anywhere", branch="bank", amount="fixed", when=("drip", _u(r, 1, 4))),
}


def named(family, size=None):
    def crew(w, honest):
        spec = dict(FAMILIES[family](w.rng), family=family)
        if size:
            spec["size"] = size
        return run_crew(w, honest, spec)
    return crew


def one_trick(w, honest):
    # A crew that is careful about everything except one thing.
    r = w.rng
    spec = dict(size=int(_u(r, 3, 40)), family="one trick", device="fresh", sim="fresh", account="fresh",
                who="strangers", where=pick(r, ["town", "anywhere"], [.3, .7]), branch="any", amount="honest",
                when=pick(r, [("burst", _u(r, 0.5, 96)), ("cadence", _u(r, 2, 400)), ("any", 0)], [.45, .35, .2]))
    slip = pick(r, ["device", "sim", "account", "relay", "edits", "branch", "pin", "cover"],
                [.2, .16, .2, .08, .12, .08, .08, .08])
    if slip in ("device", "sim", "account"):
        spec[slip] = pick(r, ["one", 2, 3, 5, "near"], [.4, .1, .2, .15, .15])
    elif slip in ("relay", "cover"):
        spec[slip] = True
        spec["account"] = "fresh" if slip == "relay" else 3
    elif slip == "edits":
        spec["who"] = "edits"
    else:
        spec.update({"branch": dict(branch="one"), "pin": dict(where="pin")}[slip])
        spec["when"] = ("cadence", _u(r, 1, 40))
    return run_crew(w, honest, spec)


def plain_recipes(r):
    # What most people write first: a ring is N applications on one phone, or one account, or one name with edits, or
    # one branch on one day. A file made this way repeats a few recipes, so one file draws two to five and reuses them.
    out = []
    for _ in range(int(r.integers(2, 6))):
        spec = dict(family="plain", device="fresh", sim="fresh", account="fresh", who="strangers",
                    where=pick(r, ["town", "anywhere"], [.35, .65]), branch="any", amount=pick(r, ["honest", "band"], [.75, .25]),
                    when=pick(r, [("burst", _u(r, 1, 300)), ("any", 0), ("drip", _u(r, 0.1, 3)), ("cadence", _u(r, 3, 400))],
                              [.4, .2, .15, .25]))
        kind = pick(r, ["device", "sim", "account", "two", "edits", "branch"], [.3, .12, .2, .12, .14, .12])
        if kind == "two":
            for k in r.permutation(["device", "sim", "account"])[:2]:
                spec[str(k)] = pick(r, ["one", 5])
        elif kind == "edits":
            spec["who"] = "edits"
        elif kind == "branch":
            spec.update(branch="one", when=("burst", _u(r, 1, 48)))
        else:
            spec[kind] = pick(r, ["one", 5, 3], [.7, .2, .1])
        lo = int(_u(r, 3, 21))
        out.append((spec, lo, lo + int(_u(r, 1, 25))))
    return out


def plain(recipes):
    turn = iter(range(10 ** 6))

    def choose(size):
        spec, lo, hi = recipes[next(turn) % len(recipes)]
        return lambda w, honest: run_crew(w, honest, dict(spec, size=int(w.rng.integers(lo, hi))))
    return choose


def improvised(w, honest):
    # Any combination of habits, as long as at least one of them leaves a trace.
    r = w.rng
    if r.random() < 0.4:
        return one_trick(w, honest)
    while True:
        idp = lambda p: pick(r, ["fresh", "one", 2, 3, 5, "near"], p)
        spec = dict(
            size=int(_u(r, 3, 60)), family="improvised",
            device=idp([.45, .2, .12, .1, .08, .05]), sim=idp([.6, .12, .12, .07, .05, .04]),
            account=idp([.45, .22, .12, .1, .07, .04]), relay=r.random() < 0.15, cover=r.random() < 0.12,
            who=pick(r, ["strangers", "edits", "cast"], [.55, .25, .2]), where=pick(r, ["town", "pin", "anywhere"]),
            branch=pick(r, ["any", "one", "few", "bank"], [.45, .25, .15, .15]),
            amount=pick(r, ["honest", "fixed", "band"], [.45, .3, .25]),
            when=pick(r, [("burst", _u(r, 0.2, 72)), ("cadence", _u(r, 1, 600)), ("nights", int(r.integers(1, 8))),
                          ("drip", _u(r, 0.1, 4)), ("any", 0)], [.3, .25, .1, .2, .15]))
        tight = spec["when"][0] in ("burst", "cadence", "nights")
        linked = any(spec[k] != "fresh" for k in ("device", "sim", "account")) or spec["relay"]
        if linked or spec["who"] == "edits" or (tight and (spec["branch"] == "one" or spec["where"] == "pin")):
            return run_crew(w, honest, spec)


def fill(w, choose):
    # Draw crews until the target share of rows is reached, with at least three rings.
    lo, hi = w.style["ring_share"]
    target, total, crews, n = w.rng.uniform(lo, hi) * w.style["n"], 0, [], w.style["n"]
    while total < target or len(crews) < 3:
        size = int(min(_u(w.rng, 3, 60), max(4, 0.099 * n - total)))
        crews.append(choose(size))
        total += size
        if total > 0.093 * n:
            break
    return crews
