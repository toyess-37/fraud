import random

# ChatGPT's generator (chatgpt_suite.py) never makes some honest groups that real files have, so a model trained only on
# its files learns that each of these means fraud. This adds them to the honest rows of one of its built files, for
# training only. Its rings are left exactly as they were; files used for scoring are never passed through here.


def counter_cases(rows, seed):
    r = random.Random(seed)
    free = [a for a in rows if not a["ring_id"] and a["segment"] == "independent"]
    r.shuffle(free)
    pos = 0

    def take(k):
        nonlocal pos
        group = free[pos:pos + k]
        pos += k
        return group if len(group) == k else []

    # An agent or shop serving many villages: one phone, every customer keeps their own pin code and applies whenever
    # they come in. Without this, "one phone, scattered pin codes" is always a ring in that generator.
    for _ in range(r.choice([0, 1, 1, 2, 3])):
        group = take(r.randint(8, 40))
        for a in group:
            a["device_id"], a["segment"] = group[0]["device_id"], "roaming_shop"

    # Relatives paid into one account: same surname and pin code, and often one phone between them. Without this,
    # any account used by two different people is always a ring.
    for _ in range(r.randint(2, 12)):
        group = take(r.choice([2, 2, 3]))
        if not group:
            break
        head = group[0]
        share_phone = r.random() < 0.4
        for a in group:
            a["segment"] = "family_account"
            if a is head:
                continue
            a["payout_account_hash"], a["pin_code"], a["ifsc"] = head["payout_account_hash"], head["pin_code"], head["ifsc"]
            given, surname = a["name"].split()[0], head["name"].split()[-1]
            if given.isascii() == surname.isascii():
                a["name"] = given + " " + surname
            if share_phone:
                a["device_id"] = head["device_id"]
    return rows
