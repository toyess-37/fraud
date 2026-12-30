import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from rings.data import IDS

# Every comparison between two applications is turned into bits: how rarely does a random pair in this same file look
# at least this alike? The file sets its own scale, so a file with ten pin codes and a file with nineteen thousand
# are both read correctly, and no threshold is carried over from training data.


def tail_bits(code, levels):
    # code[i, j] = 0 for "most alike". Returns bits per level, centred so that a random pair scores zero on average.
    hist = np.bincount(code.ravel(), minlength=levels).astype(float)
    hist[code[0, 0]] -= len(code)
    hist = np.maximum(hist, 0) / 2
    total = hist.sum()
    tail = (np.cumsum(hist) + 1) / (total + 1)
    bits = -np.log2(np.minimum(tail, 1.0))
    return (bits - (bits * hist).sum() / max(total, 1)).astype(np.float32)


def same_value_bits(code, count, n):
    # Agreement on a rare value says more than agreement on a common one.
    share = count[code] / n
    return -np.log2(np.maximum(share, (share.mean())))


def letters(values):
    # One row of character codes per id, padded with zeros.
    width = max(1, max(len(v) for v in values))
    return np.array(values, dtype="U%d" % width).view(np.uint32).reshape(len(values), width)


def hamming(values):
    # Opaque ids are compared position by position; 16 hex characters do not come within 3 of each other by chance.
    chars = letters(values)
    width = chars.shape[1]
    hot = [chars[:, k, None] == np.unique(chars[:, k])[None, :] for k in range(width)]
    hot = np.concatenate(hot, axis=1).astype(np.float32)
    return (width - np.rint(hot @ hot.T)).astype(np.int32)


def trigram_matrix(words):
    grams = {}
    rows, cols = [], []
    for i, ws in enumerate(words):
        for w in ws:
            p = "^" + w + "$"
            for k in range(len(p) - 1):
                for g in (p[k:k + 2], p[k:k + 3]):
                    rows.append(i)
                    cols.append(grams.setdefault(g, len(grams)))
    n = len(words)
    m = csr_matrix((np.ones(len(rows), np.float32), (rows, cols)), shape=(n, max(1, len(grams))))
    df = np.asarray((m > 0).sum(0)).ravel()
    m = m.multiply(np.log((n + 1) / (df + 1)) + 0.2).tocsr()
    norm = np.sqrt(np.asarray(m.multiply(m).sum(1)).ravel())
    norm[norm == 0] = 1
    return csr_matrix(m.multiply(1 / norm[:, None])).astype(np.float32)


def merge_entities(code, pairs):
    # Union of "the same thing under two spellings".
    n = len(code)
    _, first = np.unique(code, return_index=True)
    a = np.concatenate([np.arange(n), pairs[0]])
    b = np.concatenate([first[code], pairs[1]])
    return connected_components(csr_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1]


class Evidence:
    def __init__(self, table):
        self.table = t = table
        n = t.n
        soft = np.zeros((n, n), dtype=np.float32)
        hard = np.zeros((n, n), dtype=np.float32)

        # Same device, SIM or account: exact, or so close that chance cannot explain it.
        for kind in IDS:
            near = self.near_limit(t.raw[kind])
            if near:
                d = hamming(t.raw[kind])
                i, j = np.nonzero(np.triu((d > 0) & (d <= near), 1))
                if len(i):
                    t.code[kind] = merge_entities(t.code[kind], (i, j))
            same = t.code[kind][:, None] == t.code[kind][None, :]
            pairs = (same.sum() - n) / 2
            hard += same * np.float32(np.clip(np.log2(n * (n - 1) / 2 / (pairs + 1)), 0, 20))
            del same
        t.recount()

        soft += self.time_bits()
        soft += self.name_and_birth_bits()
        for fine, coarse in (("ifsc", "bank"), ("pin", "district"), ("amount", None)):
            soft += self.value_bits(fine, coarse)
        np.fill_diagonal(soft, 0)
        np.fill_diagonal(hard, 0)
        self.soft, self.hard = soft, hard
        self.total = soft + hard

    def near_limit(self, values):
        # Largest distance at which chance alone would produce fewer than 0.05 pairs in this file. Each position has
        # its own collision rate, so a fixed prefix such as "dev_" adds nothing and running numbers are never merged.
        chars = letters(values)
        n, width = chars.shape
        chance = np.zeros(width + 1)
        chance[0] = 1
        for k in range(width):
            same = ((np.unique(chars[:, k], return_counts=True)[1] / n) ** 2).sum()
            chance[1:] = chance[1:] * same + chance[:-1] * (1 - same)
            chance[0] *= same
        expected = np.cumsum(chance)[1:4] * n * (n - 1) / 2
        return int((expected < 0.05).sum())

    def time_bits(self):
        # Two readings of "close in time": by the clock, and by how many other people applied in between. The smaller
        # one counts, so a festival rush does not look like a burst and a quiet night does not either.
        t = self.table.t
        n = len(t)
        gap = np.abs(t[:, None] - t[None, :]).astype(np.float32)
        code = np.clip(np.log2(gap + 0.5) * 3 + 3, 0, 63).astype(np.uint8)
        by_clock = tail_bits(code, 64)[code]
        rank = np.arange(n, dtype=np.float32)
        code = np.clip(np.log2(np.abs(rank[:, None] - rank[None, :]) + 1) * 4, 0, 63).astype(np.uint8)
        by_queue = tail_bits(code, 64)[code]
        return np.minimum(by_clock, by_queue)

    def name_and_birth_bits(self):
        t = self.table
        n = t.n
        g = trigram_matrix(t.words)
        sim = np.asarray((g @ g.T).todense(), dtype=np.float32)
        code = np.clip((1 - sim) * 40, 0, 40).astype(np.uint8)
        np.fill_diagonal(code, 0)
        name = tail_bits(code, 41)[code]

        y, m, d = t.dob.T
        gap = np.abs(t.dob_day[:, None] - t.dob_day[None, :])
        dy = np.abs(y[:, None] - y[None, :])
        dm, dd = m[:, None] == m[None, :], d[:, None] == d[None, :]
        swapped = (m[:, None] == d[None, :]) & (d[:, None] == m[None, :]) & (dy == 0)
        typo = (gap <= 5) | swapped | ((dy == 0) & (dm | dd)) | (dm & dd & (dy <= 1))
        code = np.full((n, n), 3, dtype=np.uint8)
        code[dy <= 3] = 2
        code[typo] = 1
        code[gap == 0] = 0
        birth = tail_bits(code, 4)[code]
        both = same_value_bits(t.code["dob"], t.count["dob"], n).astype(np.float32)
        birth = np.where(code == 0, np.minimum(birth, both[:, None]), birth)

        # One person under several spellings: the name nearly matches and so does the birth date.
        i, j = np.nonzero(np.triu(((sim > 0.55) & (code == 0)) | ((sim > 0.75) & (code == 1)), 1))
        common = t.count["dob"][t.code["dob"]] > max(4, 0.002 * n)
        keep = ~((common[i] | common[j]) & (sim[i, j] < 0.95))
        t.code["person"] = merge_entities(np.arange(n), (i[keep], j[keep]))
        t.count["person"] = np.bincount(t.code["person"])
        self.name_bits = name
        return name + birth

    def value_bits(self, fine, coarse):
        t = self.table
        n = t.n
        c = t.code[fine]
        code = np.full((n, n), 2, dtype=np.uint8)
        if coarse:
            k = t.code[coarse]
            code[k[:, None] == k[None, :]] = 1
        else:
            a = np.log(t.amount).astype(np.float32)
            code[np.abs(a[:, None] - a[None, :]) < 0.03] = 1
        code[c[:, None] == c[None, :]] = 0
        bits = tail_bits(code, 3)[code]
        rare = same_value_bits(c, t.count[fine], n).astype(np.float32)
        return np.where(code == 0, np.minimum(bits, rare[:, None]), bits)
