"""Python copy of the rule of results/wp4_kinds/RULE.md, used for speed; checked against the library by check_rule.py.
record: {kind: [(right, total), ...] one pair per history}.  Returns (yes, n) for (Counted yes n)."""
def _between(rates, sizes, p):
    m = sum(rates) / len(rates)
    return max(0., sum((r - m)**2 for r in rates) / (len(rates) - 1) - sum(p * (1 - p) / n for n in sizes) / len(sizes))
def one_kind(h):
    k, n = sum(a for a, _ in h), float(sum(b for _, b in h)); p = k / n; pq = p * (1 - p)
    if len(h) == 1: return p, 1.
    if pq <= 0: return p * n, n
    w = pq / (pq / n + _between([a / b for a, b in h], [b for _, b in h], p) / len(h)); return p * w, w
def all_kinds(record):
    x = [y for h in record.values() for y in h]; return sum(a for a, _ in x), sum(b for _, b in x)
def by_kind(kind, record):
    if len(record) < 2: return all_kinds(record)
    own = [one_kind(h) for k, h in record.items() if k == kind]; oth = [one_kind(h) for k, h in record.items() if k != kind]
    al = own + oth; q = sum(k for k, _ in al) / sum(n for _, n in al); pq = q * (1 - q)
    N = sum(n for _, n in oth); p0 = sum(k for k, _ in oth) / N
    t = _between([k / n for k, n in al], [n for _, n in al], q)
    n0 = N if pq <= 0 else pq / (pq / N + t / len(oth) + t)
    return sum(k for k, _ in own) + p0 * n0, sum(n for _, n in own) + n0
