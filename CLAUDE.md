# CLAUDE.md

## What this is
C++11 library and `main` program for IMOMD-RRT* (ICRA 2023): an anytime multi-objective, multi-directional RRT* on
road graphs, plus the ECI-Gen solver for the visiting order. Bi-A* and ANA* baselines are in the same program.
Branch `lib_isrr_release` is standalone; `ros_wrapper_isrr_release` is a ROS 1 (Noetic) wrapper with RViz.

## Build and run
- `bash build.sh` (g++ only) writes `./main`. The tracked `main` binary is overwritten by it, so build in Docker.
- `./main` takes no arguments. It reads `config/algorithm_config.yaml` and `config/osm_way_config.yaml` from the
  current directory and writes `experiments/<planner>_<date>_command_history.csv` there.
- `general/system`: 0 IMOMD-RRT*, 1 Bi-A*, 2 ANA*. `general/pseudo: 1` treats objectives as a prior path (bug trap).

## Architecture
- `src/osm_parser.cpp`: OSM XML to node list and adjacency. Destination ids are indices in `unordered_map` iteration
  order, so they are valid for one exact map file only.
- `src/imomd_rrt_star.cpp`: tree growth, jumping points, rewiring, connection nodes, pseudo-tree merge.
- `src/eci_gen_tsp_solver.cpp`: enhanced cheapest insertion, swapping, genetic refinement.
- `src/baseline/`: `bi_a_star.cpp`, `ana_star.cpp`, one search per pair of destinations.

## Docker
See the header of `Dockerfile`. `docker/prepare_maps.sh` rebuilds the paper's maps from OpenStreetMap,
`docker/maps/` holds the destinations and the San Francisco polygon, `docker/nearest_nodes.cpp` turns coordinates into
node indices, `docker/run_benchmark.py` runs Table 1 (`--quick`: small check on a bundled map).

## Known issue
`main.cpp` reads `rrt_params/goal_bias` with `std::stoi`, so the README's 0.3 becomes 0. The image also builds
`main_goal_bias`, which reads the fraction.
