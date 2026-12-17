# makefun-maze-solver

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/QLJolly/makefun-maze-solver/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/QLJolly/makefun-maze-solver/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

A fast Python 3.13 maze shortest-path solver for the make.fun bounty: it reads the mazes from the single `.in` file in the input directory (`MAKEFUN_INPUT_DIR` or `/input`) and writes one answer per maze — the fewest 4-directional moves from `S` to `E`, or `-1` when `E` is unreachable — to the matching `.out` file in the output directory (`MAKEFUN_OUTPUT_DIR` or `/output`). Per maze it picks its search by wall density and the Manhattan distance between `S` and `E`: a whole-grid bitset BFS over a Python big integer for open mazes (abandoned for a cell BFS if the frontier stays narrow, as in a long corridor), a bidirectional BFS expanding the smaller frontier for middle densities, and a plain level-by-level BFS for dense mazes such as perfect mazes and serpentines; a maze with no walls is answered directly with the Manhattan distance. Standard library only, everything in `main.py`.

## Run it

```sh
python3 main.py
```

<sub>Built for the [make.fun](https://make.fun/?ref=qjsvexkp&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447) bounty.</sub>
