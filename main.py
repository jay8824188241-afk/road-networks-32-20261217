"""Multi-source Dijkstra over up to 32 directed road maps.

Reads the single .in file in MAKEFUN_INPUT_DIR (default /input) and writes
the matching .out file in MAKEFUN_OUTPUT_DIR (default /output): one line per
map with the reachable-node count and the sum of shortest distances.

Speed choices, since this bounty is scored on CPU time:
- Parsing dominates, so the input (digits, spaces, newlines only) is turned
  into a JSON array by a C-level bytes.translate and parsed with the C
  scanner behind the json module, imported directly as _json to skip
  compiling json.py. A plain split/map parse is the fallback.
- Roads live in per-node lists of (weight, target) tuples, built from
  strided slices of the flat integer list.
- Heap entries are packed into one int (distance << 13 | node; a map has at
  most 5000 < 8192 nodes), so heap comparisons are plain int compares, and
  the C accelerator _heapq is imported directly to skip compiling heapq.py.
- All hubs seed one Dijkstra per map; stale heap entries are skipped by
  comparing against the settled distance array.
"""

import os
from _heapq import heappop, heappush

try:
    from _json import make_scanner
except ImportError:  # pragma: no cover - CPython always ships _json
    make_scanner = None

_TABLE = bytes.maketrans(b" \n", b",,")


class _ScanContext:
    """The attributes _json's scanner reads from a JSONDecoder."""

    object_hook = None
    object_pairs_hook = None
    parse_float = float
    parse_int = int
    strict = True
    memo = {}

    @staticmethod
    def parse_constant(_s):
        return 0


def parse_ints(data):
    if make_scanner is not None and data:
        try:
            body = data.translate(_TABLE)
            if body.endswith(b","):
                text = b"[" + body + b"0]"
            else:
                text = b"[" + body + b"]"
            return make_scanner(_ScanContext())(text.decode(), 0)[0]
        except Exception:
            pass
    return list(map(int, data.split()))


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = next(f for f in os.listdir(in_dir) if f.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = parse_ints(fh.read())

    lines = []
    if nums:
        p = 1
        inf = 1 << 62
        push = heappush
        pop = heappop
        for _ in range(nums[0]):
            n = nums[p]
            m = nums[p + 1]
            s = nums[p + 2]
            p += 3
            hubs = nums[p:p + s]
            p += s
            adj = [[] for _ in range(n)]
            end = p + 3 * m
            for u, v, w in zip(nums[p:end:3], nums[p + 1:end:3],
                               nums[p + 2:end:3]):
                adj[u].append((w, v))
            p = end

            dist = [inf] * n
            heap = []
            for h in hubs:
                dist[h] = 0
                push(heap, h)
            count = 0
            total = 0
            while heap:
                code = pop(heap)
                d = code >> 13
                u = code & 8191
                if d != dist[u]:
                    continue
                count += 1
                total += d
                if count == n:
                    break
                for w, v in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
            lines.append(f"{count} {total}")

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w",
              encoding="utf-8") as fh:
        if lines:
            fh.write("\n".join(lines))
            fh.write("\n")


if __name__ == "__main__":
    main()
