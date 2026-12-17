"""Fastest maze shortest-path solver.

Reads the single ``<id>.in`` file in the input directory (env
``MAKEFUN_INPUT_DIR`` or ``/input``), which holds one or more mazes
separated by exactly one empty line, and writes one answer per maze
(fewest 4-directional moves from S to E, or -1) to ``<id>.out`` in the
output directory (env ``MAKEFUN_OUTPUT_DIR`` or ``/output``).

Strategy, chosen per maze from its wall density and the Manhattan
distance between S and E:

* No walls at all: the answer is the Manhattan distance.
* Open mazes (few walls, S and E not too far apart): breadth-first
  search over a whole-grid bitset held in a Python big integer.  One
  BFS layer is a handful of big-int shifts/ors/ands, which run in C
  and widen the whole frontier at once.  The grid keeps its newline
  column and gains a wall row top and bottom, so a shift can never
  wrap from one row into the next: those bits are simply never in
  the open-cell mask.  If the frontier stays tiny for many layers
  (a long winding corridor, where layer-at-a-time widening of the
  whole grid would be wasteful), the bitset search is abandoned and
  a plain cell BFS is run instead.
* Middle densities (random walls near the percolation share, looped
  mazes): bidirectional BFS, expanding the smaller frontier a level
  at a time, with distances kept so a meeting of the two searches
  gives the exact total.
* Dense mazes (perfect mazes, one-cell serpentines): plain level-by-
  level BFS, whose per-cell cost is the lowest of the three when the
  frontier is narrow and almost every open cell is visited anyway.

All cell searches run on a byte grid padded with a wall row above and
below and keeping the newline column, so the four neighbours of a
cell ``u`` are always ``u-1``, ``u+1``, ``u-W`` and ``u+W`` with no
bounds checks; walls and newlines are pre-marked in the visited array
by a C-speed ``bytes.translate``.
"""

import os

# Byte translation tables, built once.
# _VIS: '#' and '\n' become 3 (blocked), everything else 0 (unseen).
_VIS = bytes(3 if i in (35, 10) else 0 for i in range(256))
# _BIT: '#' and '\n' become '0', everything else '1', for int(..., 2).
_BIT = bytes(48 if i in (35, 10) else 49 for i in range(256))


def _plain(grid, width, start, goal):
    """Level-by-level BFS from start; returns distance or -1."""
    vis = bytearray(grid.translate(_VIS))
    vis[start] = 1
    frontier = [start]
    dist = 0
    w = width
    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for u in frontier:
            v = u - 1
            if vis[v] == 0:
                if v == goal:
                    return dist
                vis[v] = 1
                append(v)
            v = u + 1
            if vis[v] == 0:
                if v == goal:
                    return dist
                vis[v] = 1
                append(v)
            v = u - w
            if vis[v] == 0:
                if v == goal:
                    return dist
                vis[v] = 1
                append(v)
            v = u + w
            if vis[v] == 0:
                if v == goal:
                    return dist
                vis[v] = 1
                append(v)
        frontier = nxt
    return -1


def _bidir(grid, width, start, goal):
    """Bidirectional BFS expanding the smaller frontier each level.

    Cells reached from the start are marked 1, from the goal 2, walls
    3.  ``depth`` records the distance of every reached cell from its
    own side, so when an expansion generates a cell already reached
    from the other side the sum of the two depths is a candidate
    answer.  The first level that produces a candidate is finished
    (taking the minimum), and the search stops once the two frontier
    depths can no longer beat the best candidate.
    """
    vis = bytearray(grid.translate(_VIS))
    depth = [0] * len(grid)
    vis[start] = 1
    vis[goal] = 2
    front_a = [start]
    front_b = [goal]
    da = 0
    db = 0
    best = 1 << 30
    w = width
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            da += 1
            nxt = []
            append = nxt.append
            for u in front_a:
                v = u - 1
                m = vis[v]
                if m == 0:
                    vis[v] = 1
                    depth[v] = da
                    append(v)
                elif m == 2:
                    cand = da + depth[v]
                    if cand < best:
                        best = cand
                v = u + 1
                m = vis[v]
                if m == 0:
                    vis[v] = 1
                    depth[v] = da
                    append(v)
                elif m == 2:
                    cand = da + depth[v]
                    if cand < best:
                        best = cand
                v = u - w
                m = vis[v]
                if m == 0:
                    vis[v] = 1
                    depth[v] = da
                    append(v)
                elif m == 2:
                    cand = da + depth[v]
                    if cand < best:
                        best = cand
                v = u + w
                m = vis[v]
                if m == 0:
                    vis[v] = 1
                    depth[v] = da
                    append(v)
                elif m == 2:
                    cand = da + depth[v]
                    if cand < best:
                        best = cand
            front_a = nxt
        else:
            db += 1
            nxt = []
            append = nxt.append
            for u in front_b:
                v = u - 1
                m = vis[v]
                if m == 0:
                    vis[v] = 2
                    depth[v] = db
                    append(v)
                elif m == 1:
                    cand = db + depth[v]
                    if cand < best:
                        best = cand
                v = u + 1
                m = vis[v]
                if m == 0:
                    vis[v] = 2
                    depth[v] = db
                    append(v)
                elif m == 1:
                    cand = db + depth[v]
                    if cand < best:
                        best = cand
                v = u - w
                m = vis[v]
                if m == 0:
                    vis[v] = 2
                    depth[v] = db
                    append(v)
                elif m == 1:
                    cand = db + depth[v]
                    if cand < best:
                        best = cand
                v = u + w
                m = vis[v]
                if m == 0:
                    vis[v] = 2
                    depth[v] = db
                    append(v)
                elif m == 1:
                    cand = db + depth[v]
                    if cand < best:
                        best = cand
            front_b = nxt
        if da + db + 1 >= best:
            return best
    return best if best < (1 << 30) else -1


def _bitset(grid, width, start, goal):
    """Whole-grid bitset BFS; returns distance, -1, or None.

    ``None`` means the frontier stayed so narrow for so many layers
    that widening the whole grid each layer is the wrong tool (a
    long corridor); the caller then falls back to a cell BFS.
    Bit ``i`` of every mask is cell ``i`` of the padded grid, hence
    the reversed byte string fed to ``int(..., 2)``.
    """
    open_mask = int(grid.translate(_BIT)[::-1], 2)
    unvisited = open_mask ^ (1 << start)
    frontier = 1 << start
    goal_bit = 1 << goal
    w = width
    dist = 0
    next_check = 64
    while frontier:
        dist += 1
        frontier = ((frontier << 1) | (frontier >> 1)
                    | (frontier << w) | (frontier >> w)) & unvisited
        if frontier & goal_bit:
            return dist
        unvisited ^= frontier
        if dist == next_check:
            # A frontier that is still narrow after this many layers
            # means a corridor: each further layer widens the whole
            # grid to gain only a few cells, so hand over to a cell
            # BFS.  The wider thresholds at 384/1024 also catch
            # corridors a few dozen cells wide, using the unvisited
            # count to estimate how many layers are still to come;
            # an open maze near its goal has few unvisited cells
            # left and is not handed over.
            size = frontier.bit_count()
            if dist == 64:
                if size <= 24:
                    return None
                next_check = 384
            elif dist == 384:
                if size <= 40 or (size <= 80
                                  and unvisited.bit_count() > size * 1500):
                    return None
                next_check = 1024
            elif size <= 80 and unvisited.bit_count() > size * 1200:
                return None
    return -1


def solve_maze(block):
    """Answer for one maze given as bytes, rows joined by b'\\n'."""
    cols = block.find(b"\n")
    if cols < 0:
        cols = len(block)
    rows = (len(block) + 1) // (cols + 1)
    cells = rows * cols
    walls = block.count(35)  # '#'

    width = cols + 1
    pad = b"#" * width
    grid = pad + block + b"\n" + pad
    start = grid.find(b"S")
    goal = grid.find(b"E")
    sr, sc = divmod(start, width)
    gr, gc = divmod(goal, width)
    manhattan = abs(sr - gr) + abs(sc - gc)

    if manhattan == 1 or walls == 0:
        return manhattan
    if cells < 6000:
        return _plain(grid, width, start, goal)
    if walls * 100 < 36 * cells and manhattan <= 1700:
        answer = _bitset(grid, width, start, goal)
        if answer is not None:
            return answer
        return _plain(grid, width, start, goal)
    if walls * 100 < 49 * cells:
        return _bidir(grid, width, start, goal)
    return _plain(grid, width, start, goal)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in os.listdir(in_dir):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        raise FileNotFoundError("no .in file in " + in_dir)
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    if data.endswith(b"\n"):
        data = data[:-1]
    answers = [solve_maze(block) for block in data.split(b"\n\n")]
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(map(str, answers)))
        fh.write("\n")


if __name__ == "__main__":
    main()
