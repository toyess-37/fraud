import datetime as dt
import random
import uuid

# Test files written the way other people might write them. Nothing here shares code, name lists, id formats or ring
# logic with sim/world.py and sim/crews.py, and nothing here is ever used for training. They answer one question:
# does the detector still work when somebody else made the data?

FIRST = ("Rajesh Suresh Amit Priya Sunita Anil Vijay Pooja Ravi Neha Arjun Kavita Manoj Deepa Sanjay Rina Kiran "
         "Lakshmi Mohan Gita Harsh Isha Nitin Tara Varun Bhavna Gaurav Hema Om Leela Farhan Zoya Joseph Mary").split()
LAST = ("Sharma Patel Singh Kumar Das Reddy Nair Gupta Yadav Khan Joshi Mehta Iyer Bose Chopra Malhotra Pillai Rao "
        "Sinha Thakur Dutta George Fernandes Lal Bhatt Kaur").split()
PINS = ["781001", "785001", "302012", "226010", "800020", "851101", "452010", "641002", "530016", "751024", "834002",
        "474011", "342005", "560037", "403001"]
BANK = ["SBIN", "HDFC", "ICIC", "PUNB", "BARB", "CNRB", "UTIB", "KKBK", "IDIB", "UBIN"]


class Maker:
    def __init__(self, seed, days=60, id_kind="sha", total=5000):
        self.r = random.Random(seed)
        self.start = dt.datetime(2026, 9, 5)
        self.days, self.id_kind, self.total = days, id_kind, total
        self.rows, self.ring_no = [], 0

    def id(self, tag):
        u = uuid.UUID(int=self.r.getrandbits(128)).hex
        return {"sha": u[:16], "long": u + u[:8], "pre": tag + "_" + u[:8], "uuid": str(uuid.UUID(u))}[self.id_kind]

    def who(self):
        r = self.r
        return (r.choice(FIRST) + " " + r.choice(LAST),
                (dt.date(1965, 1, 1) + dt.timedelta(days=r.randrange(0, 40 * 365))).isoformat())

    def when(self):
        return self.start + dt.timedelta(seconds=self.r.randrange(self.days * 86400))

    def bank(self, code=None):
        return (code or self.r.choice(BANK)) + "0" + "%06d" % self.r.randrange(1000000)

    def add(self, ring="", family="", **k):
        r = self.r
        name, dob = self.who()
        row = dict(ts=self.when(), name=name, dob=dob, pin_code=r.choice(PINS), device_id=self.id("dev"),
                   sim_hash=self.id("sim"), payout_account_hash=self.id("acc"), ifsc=self.bank(),
                   amount=r.choice([1000, 2000, 5000, 10000, 15000, 20000, 25000, 50000]),
                   channel=r.choices(["android", "ios", "web"], [8, 1, 1])[0])
        row.update({a: b for a, b in k.items() if b is not None})
        row.update(ring=ring, family=family)
        self.rows.append(row)

    def ring(self):
        self.ring_no += 1
        return "RING-%02d" % self.ring_no

    def finish(self):
        while len(self.rows) < self.total:
            self.add()
        self.rows.sort(key=lambda x: x["ts"])
        records, rings, family = [], {}, {}
        for i, x in enumerate(self.rows):
            aid = "APP-%06d" % (100000 + i)
            if x["ring"]:
                rings[aid], family[aid] = x["ring"], x["family"]
            out = {k: v for k, v in x.items() if k not in ("ring", "family")}
            out.update(application_id=aid, ts=x["ts"].isoformat(timespec="seconds"), amount=str(x["amount"]))
            records.append(out)
        return records, rings, family


def tweak(r, name):
    a, b = name.split(" ", 1)
    return r.choice([a + " " + b, a[0] + " " + b, a + " " + b[0], a + a[-1] + " " + b, a + " " + b[:-1], b + " " + a])


def textbook(seed):
    # The four rings everybody draws first, on an otherwise clean file.
    m = Maker(seed)
    r = m.r
    for _ in range(r.randint(5, 9)):
        g, acc, t, code = m.ring(), m.id("acc"), m.when(), m.bank()
        for k in range(r.randint(5, 20)):
            m.add(g, "shared account", payout_account_hash=acc, ifsc=code, ts=t + dt.timedelta(minutes=37 * k))
    for _ in range(r.randint(5, 9)):
        g, dev, t, (name, dob) = m.ring(), m.id("dev"), m.when(), m.who()
        for k in range(r.randint(4, 15)):
            m.add(g, "device farm", device_id=dev, name=tweak(r, name), dob=dob, ts=t + dt.timedelta(hours=2 * k))
    for _ in range(r.randint(2, 4)):
        g, sims, t = m.ring(), [m.id("sim") for _ in range(3)], m.when()
        for k in range(r.randint(6, 18)):
            m.add(g, "sim rotation", sim_hash=r.choice(sims), ts=t + dt.timedelta(minutes=r.randrange(3000)))
    return m.finish()


def crowded(seed):
    # The same rings, with many honest families, cyber cafes and repeat borrowers who share things too.
    m = Maker(seed, days=80, id_kind="long")
    r = m.r
    for _ in range(90):
        dev, pin, last = m.id("dev"), r.choice(PINS), r.choice(LAST)
        for _ in range(r.randint(2, 4)):
            m.add(device_id=dev, pin_code=pin, name=r.choice(FIRST) + " " + last)
    for _ in range(8):
        dev, pin = m.id("dev"), r.choice(PINS)
        for _ in range(r.randint(10, 50)):
            m.add(device_id=dev, pin_code=pin, channel="web")
    for _ in range(80):
        name, dob = m.who()
        same = dict(name=name, dob=dob, device_id=m.id("dev"), sim_hash=m.id("sim"), payout_account_hash=m.id("acc"),
                    ifsc=m.bank(), pin_code=r.choice(PINS))
        for _ in range(r.randint(2, 4)):
            m.add(**same)
    for _ in range(10):
        g, acc, t = m.ring(), [m.id("acc") for _ in range(r.randint(1, 4))], m.when()
        code = m.bank()
        for k in range(r.randint(6, 24)):
            m.add(g, "mule accounts", payout_account_hash=r.choice(acc), ifsc=code, ts=t + dt.timedelta(minutes=r.randrange(4000)))
    for _ in range(6):
        g, devs, t, (name, dob) = m.ring(), [m.id("dev") for _ in range(r.randint(1, 3))], m.when(), m.who()
        for k in range(r.randint(5, 18)):
            m.add(g, "device farm", device_id=r.choice(devs), name=tweak(r, name), dob=dob, ts=t + dt.timedelta(hours=k))
    return m.finish()


def quiet(seed):
    # Rings that never reuse an identifier at all.
    m = Maker(seed, days=45, id_kind="uuid")
    r = m.r
    for _ in range(6):
        g, t, code, pin = m.ring(), m.when(), m.bank(), r.choice(PINS)
        for k in range(r.randint(8, 30)):
            m.add(g, "one branch burst", ifsc=code, pin_code=pin, ts=t + dt.timedelta(minutes=r.randint(3, 15) * k), amount=50000)
    for _ in range(6):
        g, t, (name, dob) = m.ring(), m.when(), m.who()
        for k in range(r.randint(6, 20)):
            day = (dt.date.fromisoformat(dob) + dt.timedelta(days=r.choice([0, 0, 1, -1, 30]))).isoformat()
            m.add(g, "synthetic identity", name=tweak(r, name), dob=day, ts=t + dt.timedelta(hours=r.randrange(400)))
    for _ in range(4):
        g, t, pin = m.ring(), m.when(), r.choice(PINS)
        for k in range(r.randint(10, 30)):
            m.add(g, "velocity burst", pin_code=pin, ts=t + dt.timedelta(seconds=90 * k), amount=r.choice([20000, 25000]))
    return m.finish()


def chained(seed):
    # Every identifier is used at most twice; rings are long thin chains, and honest pairs look the same up close.
    m = Maker(seed, days=88, id_kind="pre")
    r = m.r
    for _ in range(150):
        kind, v = r.choice(["device_id", "sim_hash"]), m.id("x")
        for _ in range(2):
            m.add(**{kind: v})
    for _ in range(12):
        g, t, prev = m.ring(), m.when(), None
        for k in range(r.randint(8, 25)):
            new = dict(device_id=m.id("dev"), sim_hash=m.id("sim"), payout_account_hash=m.id("acc"))
            if prev:
                kind = r.choice(list(new))
                new[kind] = prev[kind]
            m.add(g, "chain", ts=min(t + dt.timedelta(hours=r.randint(5, 30) * k), m.start + dt.timedelta(days=88)), **new)
            prev = new
    for _ in range(4):
        g, acc = m.ring(), [m.id("acc") for _ in range(8)]
        for k in range(r.randint(12, 24)):
            m.add(g, "slow mule pool", payout_account_hash=acc[k % 8])
    return m.finish()


def cloned(seed):
    # Device fingerprints that differ in one or two characters, plus a ring hiding on a busy cafe's computer.
    m = Maker(seed, days=30, id_kind="sha")
    r = m.r
    for _ in range(8):
        g, base, t = m.ring(), m.id("dev"), m.when()
        for k in range(r.randint(6, 20)):
            d = list(base)
            for i in r.sample(range(16), r.randint(0, 2)):
                d[i] = r.choice("0123456789abcdef")
            m.add(g, "cloned fingerprint", device_id="".join(d), ts=t + dt.timedelta(minutes=r.randrange(2880)))
    for _ in range(6):
        g, dev, pin, t = m.ring(), m.id("dev"), r.choice(PINS), m.when()
        for _ in range(r.randint(15, 45)):
            m.add(device_id=dev, pin_code=pin)
        acc, code = [m.id("acc") for _ in range(3)], m.bank()
        for k in range(r.randint(6, 15)):
            m.add(g, "cafe cover", device_id=dev, payout_account_hash=r.choice(acc), ifsc=code, ts=t + dt.timedelta(hours=k))
    return m.finish()


STYLES = {"textbook": textbook, "crowded": crowded, "quiet": quiet, "chained": chained, "cloned": cloned}
