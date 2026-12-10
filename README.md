# Shortest Path Blitz v8

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/haidildariell/shortest-path-blitz-v8/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/haidildariell/shortest-path-blitz-v8/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Bounty: https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6

A Python 3.13 solver for directed shortest-path queries with exact integer
answers. It reads the single case in `/input` and writes one answer per
query to `/output`, with `-1` for unreachable targets.

How it stays fast:

- The fixed input format (integers separated by one space, one case line
  after another) is turned into a JSON integer array and parsed by the C
  scanner behind the standard library json module, with a plain split
  fallback. Distances are exact Python integers throughout.
- Adjacency is flat per node (`[v, w, v, w, ...]`), built in one pass.
- Few sources: one Dijkstra run per distinct source, heap entries packed
  into a single integer (`dist << 15 | node`), unreached nodes marked with
  a `None` sentinel, and an early stop when queries cover only a small
  part of the graph. Tiny integer weights switch to a circular bucket
  (Dial) search whose live bucket distances are tracked in a small heap.
- Many sources on small components: queries are grouped by source, one
  distance list is reused, only touched nodes are reset, target marks are
  stamps in a shared list, and nodes without out-edges allocate nothing.
- Repeated query pairs are answered once per distinct pair and mapped back
  through a packed-key cache. A graph with no edges is answered directly.
- The process exits with `os._exit(0)` after the output file is written,
  skipping interpreter teardown.
