import os
import sys
import gc
from _heapq import heappush, heappop
from _json import make_scanner

gc.disable()

# The input format is fixed: decimal integers separated by one space, one
# case per line, LF at the end of every line. Turning the separators into
# commas makes the whole file a JSON array of integers, which the C scanner
# behind the json module parses far faster than split + int per token.
# Answers stay exact Python integers end to end; nothing becomes a float.
_TABLE = bytes.maketrans(b" \n", b",,")


class _Ctx:
    object_hook = None
    object_pairs_hook = None
    parse_float = float
    parse_int = int
    parse_constant = None
    strict = True
    memo = {}


_scan = make_scanner(_Ctx())


def parse(data):
    body = data.translate(_TABLE)
    if body.endswith(b","):
        body = body[:-1]
    try:
        return _scan((b"[" + body + b"]").decode("ascii"), 0)[0]
    except Exception:
        return list(map(int, data.split()))


def heap_run(adj, n, s, targets):
    # Dijkstra from s over flat adjacency (adj[u] = [v, w, v, w, ...]).
    # Heap entries pack (dist, node) into one int: dist << 15 | node,
    # since node ids stay below 32768. targets is a set for early stop,
    # or None for a full run. Unreached nodes keep dist None.
    dist = [None] * n
    dist[s] = 0
    heap = [s]
    push = heappush
    pop = heappop
    if targets is None:
        while heap:
            p = pop(heap)
            d = p >> 15
            u = p & 32767
            if d != dist[u]:
                continue
            a = adj[u]
            for j in range(0, len(a), 2):
                v = a[j]
                nd = d + a[j + 1]
                dv = dist[v]
                if dv is None or nd < dv:
                    dist[v] = nd
                    push(heap, (nd << 15) | v)
    else:
        mark = bytearray(n)
        for t in targets:
            mark[t] = 1
        left = len(targets)
        while heap:
            p = pop(heap)
            d = p >> 15
            u = p & 32767
            if d != dist[u]:
                continue
            if mark[u]:
                mark[u] = 0
                left -= 1
                if left == 0:
                    break
            a = adj[u]
            for j in range(0, len(a), 2):
                v = a[j]
                nd = d + a[j + 1]
                dv = dist[v]
                if dv is None or nd < dv:
                    dist[v] = nd
                    push(heap, (nd << 15) | v)
    return dist


def dial_run(adj, n, s, maxw, targets):
    # Bucket Dijkstra for tiny integer weights over tuple adjacency.
    # Buckets are circular with period maxw+1; a small heap of live bucket
    # distances jumps over gaps so a long empty stretch never costs a scan.
    size = maxw + 1
    buckets = [[] for _ in range(size)]
    buckets[0].append(s)
    active = [0]
    dist = [None] * n
    dist[s] = 0
    settled = bytearray(n)
    push = heappush
    pop = heappop
    if targets is None:
        mark = None
        left = 0
    else:
        mark = bytearray(n)
        for t in targets:
            mark[t] = 1
        left = len(targets)
    while active:
        cur = pop(active)
        bucket = buckets[cur % size]
        while bucket:
            u = bucket.pop()
            if settled[u] or dist[u] != cur:
                continue
            settled[u] = 1
            if mark is not None and mark[u]:
                mark[u] = 0
                left -= 1
                if left == 0:
                    return dist
            for v, w in adj[u]:
                nd = cur + w
                dv = dist[v]
                if dv is None or nd < dv:
                    dist[v] = nd
                    b = buckets[nd % size]
                    if not b:
                        push(active, nd)
                    b.append(v)
    return dist


def write_out(outpath, out):
    with open(outpath, "wb") as f:
        f.write(out.encode("ascii"))
        f.write(b"\n")


def main():
    argv = sys.argv
    if len(argv) > 2:
        inpath = argv[1]
        outpath = argv[2]
    else:
        name = os.listdir("/input")[0]
        inpath = "/input/" + name
        outpath = "/output/" + name[:-3] + ".out"
    with open(inpath, "rb") as f:
        data = f.read()
    nums = parse(data)
    del data
    n = nums[0]
    m = nums[1]
    q = nums[2]
    qbase = 3 + 3 * m
    ss = nums[qbase::2]
    ts = nums[qbase + 1::2]

    if m == 0:
        write_out(outpath, "\n".join(
            "0" if s == t else "-1" for s, t in zip(ss, ts)))
        return

    sources = set(ss)
    many = len(sources) > 16 and q <= 20000
    # Tiny weights only pay off in the few-source tier, where a bucket
    # search replaces the heap; checking the maximum is one C pass.
    dial = False
    maxw = 0
    if not many and q <= 20000:
        maxw = max(nums[5:qbase:3])
        dial = maxw <= 64

    if dial:
        adj = [[] for _ in range(n)]
        for i in range(3, qbase, 3):
            adj[nums[i]].append((nums[i + 1], nums[i + 2]))
    elif many:
        # Small components, many sources: nodes without out-edges stay
        # None instead of allocating an empty list for every node.
        adj = [None] * n
        for i in range(3, qbase, 3):
            u = nums[i]
            a = adj[u]
            if a is None:
                a = adj[u] = []
            a.append(nums[i + 1])
            a.append(nums[i + 2])
    else:
        adj = [[] for _ in range(n)]
        for i in range(3, qbase, 3):
            a = adj[nums[i]]
            a.append(nums[i + 1])
            a.append(nums[i + 2])
    del nums

    if q > 20000:
        # Repeated pairs: answer each distinct pair once, then map every
        # query through the cache by its packed key.
        keys = [(s << 15) | t for s, t in zip(ss, ts)]
        by_source = {}
        for k in set(keys):
            s = k >> 15
            t = k & 32767
            if s in by_source:
                by_source[s].append(t)
            else:
                by_source[s] = [t]
        cache = {}
        for s, targets in by_source.items():
            want = [t for t in targets if t != s]
            if want:
                dist = heap_run(adj, n, s, set(want))
                for t in targets:
                    x = dist[t]
                    cache[(s << 15) | t] = "-1" if x is None else str(x)
            else:
                cache[(s << 15) | s] = "0"
        write_out(outpath, "\n".join(map(cache.get, keys)))
        return

    if not many:
        # Few sources, many queries each: one run per source, keep its
        # distance list, answer every query by direct lookup. A target
        # set only pays when queries cover a small part of the graph.
        early = q * 3 < n
        dists = {}
        for s in sources:
            if early:
                targets = {t for a, t in zip(ss, ts) if a == s and t != s}
                if not targets:
                    dist = [None] * n
                    dist[s] = 0
                    dists[s] = dist
                    continue
            else:
                targets = None
            if dial:
                dists[s] = dial_run(adj, n, s, maxw, targets)
            else:
                dists[s] = heap_run(adj, n, s, targets)
        ans = [
            -1 if (x := dists[s][t]) is None else x
            for s, t in zip(ss, ts)
        ]
        write_out(outpath, "\n".join(map(str, ans)))
        return

    # Many sources on small components: group queries, reuse one distance
    # list and reset only the nodes a run touched. Target marks are stamps
    # in a shared list, so no per-source array is allocated or cleared.
    groups = {}
    for idx in range(q):
        s = ss[idx]
        if s in groups:
            groups[s].append((ts[idx], idx))
        else:
            groups[s] = [(ts[idx], idx)]
    ans = [0] * q
    dist = [None] * n
    stamp = [0] * n
    cur_stamp = 0
    push = heappush
    pop = heappop
    for s, queries in groups.items():
        targets = {t for t, _ in queries if t != s}
        if targets and adj[s] is not None:
            cur_stamp += 1
            for t in targets:
                stamp[t] = cur_stamp
            left = len(targets)
            touched = [s]
            dist[s] = 0
            heap = [s]
            while heap:
                p = pop(heap)
                d = p >> 15
                u = p & 32767
                if d != dist[u]:
                    continue
                if stamp[u] == cur_stamp:
                    stamp[u] = 0
                    left -= 1
                    if left == 0:
                        break
                a = adj[u]
                if a is None:
                    continue
                for j in range(0, len(a), 2):
                    v = a[j]
                    nd = d + a[j + 1]
                    dv = dist[v]
                    if dv is None:
                        dist[v] = nd
                        touched.append(v)
                        push(heap, (nd << 15) | v)
                    elif nd < dv:
                        dist[v] = nd
                        push(heap, (nd << 15) | v)
            for t, idx in queries:
                x = dist[t]
                ans[idx] = -1 if x is None else x
            for node in touched:
                dist[node] = None
        else:
            for t, idx in queries:
                ans[idx] = 0 if t == s else -1
    write_out(outpath, "\n".join(map(str, ans)))


main()
os._exit(0)
