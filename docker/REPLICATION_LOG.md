---
venue: ICRA
year: 2023
repo: UMich-BipedLab__IMOMD-RRTStar
url: https://github.com/UMich-BipedLab/IMOMD-RRTStar
commit: 4a4a3bd
paper: "Informable Multi-Objective and Multi-Directional RRT* System for Robot Path Planning"
languages: C++
ros: none (a separate branch has a ROS 1 Noetic wrapper with RViz)
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/run_benchmark.py, docker/prepare_maps.sh, docker/nearest_nodes.cpp, docker/maps/
base_image: ubuntu:20.04
gpu_required: "no"
data: "authors' maps offline; rebuilt from Geofabrik's OpenStreetMap extracts of 2022-01-01 (0.7 GB download), destinations read from the paper's figures"
demo: Table 1 benchmark, first solution of IMOMD-RRT*, Bi-A* and ANA* on Seattle (25 destinations) and the San Francisco bug trap, 5 runs of 60 s each
run_command: docker build -t osrr/umich-bipedlab__imomd-rrtstar:demo . && docker run --rm -v "$PWD/maps:/maps" osrr/umich-bipedlab__imomd-rrtstar:demo bash docker/prepare_maps.sh && docker run --rm -v "$PWD/maps:/maps:ro" -v "$PWD/results:/results" osrr/umich-bipedlab__imomd-rrtstar:demo
result: partial
result_detail: "Table 1 on rebuilt maps, preset criterion FAIL: Seattle first costs 417/787/1089 km vs 501/808/1090 and IMOMD-RRT* first, but only 3.4x sooner than Bi-A* (paper 10x) and 2.4x than ANA* (3.9x), with 50x and 6.0x fewer nodes (65x, 4.7x); San Francisco 1.7x sooner and 25x fewer nodes than Bi-A* (9x, 59x), Bi-A* first path 133 vs 315 km, ANA* fails as in the paper"
fixes: "Google Drive maps gone: rebuilt from OpenStreetMap within 2.1 % of the paper's node and edge counts; node ids of the config valid only for the lost files: destinations located by registering the authors' figures; goal_bias 0.3 truncated to 0 by std::stoi: extra build that reads the fraction"
image_size: 528 MB
build_minutes: 2
work_minutes: 115
date: "2026-12-22"
---

## Summary

IMOMD-RRT* grows one RRT* tree per destination on a road graph and solves the visiting order with an insertion and genetic
solver. The repository has the method, both baselines (Bi-A*, ANA*), the configuration of the paper's experiments and the
authors' result files, but the two maps are no longer online. I rebuilt the maps and ran Table 1.

The method works and its main ordering holds: on both maps IMOMD-RRT* finds a first path before Bi-A* and
ANA*, with far fewer explored nodes, and ANA* fails on the bug trap. (Against ANA* on Seattle this depends on the order of the
objectives, see Result.) The speed advantage over Bi-A* is much smaller
here (3.4x and 1.7x, paper 10x and 9x), so the criterion fails and the result is **partial**.

## Repository

- Branch `lib_isrr_release` (default, used here): C++ without dependencies. `ros_wrapper_isrr_release`: the same planners in ROS 1.
- `main` reads `config/algorithm_config.yaml`; `general/system` selects IMOMD-RRT*, Bi-A* or ANA*.
- `experiments/*/*/*.csv` are the authors' runs. Their first finite rows are exactly Table 1, so the column "Final Memory
  Usage" is the tree size at the *first* solution, and the path costs headed "kilometers" are metres.
- The three issues (all closed) have no other link to the data; #1 explains that destination ids are positions in the loaded node list, not OSM ids. In the code that list follows the iteration order of an `unordered_map` (`OSMParser::createNodes_`), not the order in the file.

## Steps

1. **Data.** The Google Drive folder of the README returns 404, has no Wayback Machine copy, and no fork or repository found by code search has the files.
2. **Maps rebuilt.** `Seattle.osm` looks like BBBike's Seattle extract. Its box applied to Geofabrik's
   `washington-220101` gives the paper's map almost exactly. For San Francisco I registered the authors' figure to the
   road network (scale 22 px/km, rotated 36 degrees, 92 % of the sampled road pixels within 40 m of a road, one pixel is
   about 45 m) and traced its outline as the cutting polygon, which leaves out the bridges as the figure does.

   Map data © OpenStreetMap contributors, ODbL (https://www.openstreetmap.org/copyright); extracts by Geofabrik.

   | Map | Nodes, paper | Nodes, ours | Edges, paper | Edges, ours |
   | --- | --- | --- | --- | --- |
   | Seattle | 1,054,372 | 1,033,875 (-1.9 %) | 1,173,514 | 1,148,672 (-2.1 %) |
   | San Francisco | 1,277,702 | 1,273,857 (-0.3 %) | 1,437,713 | 1,430,673 (-0.5 %) |

3. **Destinations.** The ids in the config are positions in an `unordered_map` and mean nothing on another file. I took the
   25 and 10 marker centres from `graphics/seattle.png` and `graphics/bugtrap_pseudo.png`, converted them with the
   registration, and used the nearest node of the largest connected component (5 to 171 m away). The *order* of the objectives in the
   config cannot be recovered; I used the order found in the image, top to bottom.
4. **Criterion**, below, written before the first planner run on these maps.
5. **Quick check** first used the bundled `sanf.osm` and failed: that file is a town in Ecuador, not San Francisco. It now uses `quincy.osm`. This is a plumbing check only.
6. **Main run**, then two extras not covered by the criterion: 10 shuffled orders of the objectives, and `goal_bias` read as 0.3.

### Pass criterion (written before the first planner run, 2026-12-22 10:54)

Target: Table 1 of the paper. First solution of each planner, median of 5 runs, 60 s per run, all else as in
`config/algorithm_config.yaml` and the README. Paper's time and tree-size *ratios* are compared, not absolute seconds.

- Seattle: (a) IMOMD-RRT* gives the first solution soonest, with the lowest first cost and the fewest explored nodes;
  (b) ratios to Bi-A* and ANA* within a factor 2 of the paper's: time 9.9x and 3.8x, explored nodes 65.1x and 4.7x;
  (c) each planner's first path cost within 25 % of Table 1 (501.3, 808.4, 1089.9 km).
- San Francisco bug trap: (a) IMOMD-RRT* sooner and smaller than Bi-A*, ratios within a factor 2 of 9.1x (time) and
  58.9x (nodes); (b) first path cost within 25 % of 156.8 km (IMOMD) and 315.1 km (Bi-A*); (c) ANA* finds no path in 60 s.
  Released `main` with the README settings decides (it truncates goal_bias 0.3 to 0); a build that reads 0.3 is reported as an extra.

PASS only if all hold.

## Result

Median of 5 runs. Costs and node counts of the first solution are identical in the 5 runs because the authors' seeds are fixed; only the time varies.

| Map | Planner | First solution, s: paper / ours (range) | First cost, km: paper / ours | Explored nodes: paper / ours |
| --- | --- | --- | --- | --- |
| Seattle | IMOMD-RRT* | 0.44 / 0.61 (0.58-0.65) | 501.3 / 416.9 | 49,768 / 58,206 |
| Seattle | Bi-A* | 4.40 / 2.05 (1.98-2.11) | 808.4 / 787.2 | 3,240,515 / 2,929,191 |
| Seattle | ANA* | 1.70 / 1.45 (1.43-1.52) | 1089.9 / 1089.4 | 234,457 / 350,779 |
| San Francisco | IMOMD-RRT* | 1.10 / 0.85 (0.81-0.86) | 156.8 / 167.2 | 61,785 / 67,827 |
| San Francisco | Bi-A* | 9.93 / 1.48 (1.42-1.51) | 315.1 / 133.1 | 3,640,863 / 1,728,138 |
| San Francisco | ANA* | failed / failed (5 of 5) | - | - |

| Ratio to IMOMD-RRT* | Paper | Ours | Within factor 2 |
| --- | --- | --- | --- |
| Seattle, Bi-A*: time / nodes | 10.0 / 65.1 | 3.4 / 50.3 | no / yes |
| Seattle, ANA*: time / nodes | 3.9 / 4.7 | 2.4 / 6.0 | yes / yes |
| San Francisco, Bi-A*: time / nodes | 9.0 / 58.9 | 1.7 / 25.5 | no / no |

```
[check] seattle Bi-A* / IMOMD-RRT* time ratio 3.38, paper 10.00 (above 1, factor 2): NO
[check] sanfrancisco Bi-A* first cost 133.1 km, paper 315.1 (25 %): NO
[check] sanfrancisco Bi-A* / IMOMD-RRT* time ratio 1.75, paper 9.03 (above 1, factor 2): NO
[check] sanfrancisco Bi-A* / IMOMD-RRT* nodes ratio 25.48, paper 58.93 (above 1, factor 2): NO
[demo] RESULT: FAIL
```

**Later solutions agree well with the authors' files.** IMOMD-RRT* on Seattle ends at 297.2 km (authors 297.9 km at 60 s), and Bi-A* on San
Francisco ends at 130.909 km (authors 130.913 km), which supports the rebuilt maps. Bi-A* ends with the shorter
path on both maps, here and in the authors' files. On Seattle it overtakes IMOMD-RRT* after 16 s here and after 61 s in the authors' files,
just past the 60 s shown in Fig. 9 (248.0 against 297.2 km at 60 s here).

**The first solution depends on the order of the objectives** (10 random orders, min/median/max):

| Map | Planner | First solution, s | First cost, km | Explored nodes, thousands |
| --- | --- | --- | --- | --- |
| Seattle | IMOMD-RRT* | 0.58 / 0.78 / 1.09 | 389 / 433 / 482 | 58 / 68 / 74 |
| Seattle | Bi-A* | 1.64 / 1.82 / 2.62 | 638 / 720 / 834 | 2349 / 2717 / 3484 |
| Seattle | ANA* | 0.36 / 0.73 / 1.80 | 800 / 893 / 1071 | 165 / 189 / 251 |
| San Francisco | IMOMD-RRT* | 0.25 / 0.78 / 1.21 | 159 / 163 / 170 | 55 / 67 / 70 |
| San Francisco | Bi-A* | 1.25 / 1.88 / 2.67 | 132 / 157 / 246 | 1552 / 2301 / 3113 |

IMOMD-RRT* needs fewer nodes than both baselines in every order, and its first Seattle path is always the cheapest. In 5 of the 10
orders ANA* is faster than IMOMD-RRT* on Seattle. No order brings Bi-A* near the paper's 4.4 s or 9.9 s.

**goal_bias.** The README asks for 0.3 on San Francisco, but `main.cpp:187` uses `std::stoi`, which gives 0. Reading 0.3 with
`std::stod` gives, in the image order, a first path after 0.32 s (3 runs) of 165.0 km with 50,755 nodes: 4.6x sooner than Bi-A*, still below 9x.
Over the 10 shuffled orders it is not faster than the truncated 0: median 1.23 s (0.66-1.97) against 0.78 s.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/UMich-BipedLab__IMOMD-RRTStar.git
cd UMich-BipedLab__IMOMD-RRTStar
docker build -t osrr/umich-bipedlab__imomd-rrtstar:demo .
mkdir -p maps results && chmod a+w maps results
docker run --rm -v "$PWD/maps:/maps" osrr/umich-bipedlab__imomd-rrtstar:demo bash docker/prepare_maps.sh
docker run --rm -v "$PWD/maps:/maps:ro" -v "$PWD/results:/results" osrr/umich-bipedlab__imomd-rrtstar:demo
# extras
docker run --rm -v "$PWD/maps:/maps:ro" -v "$PWD/results:/results" osrr/umich-bipedlab__imomd-rrtstar:demo \
  python3 docker/run_benchmark.py --shuffle --tag shuf --repeats 10 --seconds 8 --maps seattle
```

The main run takes about an hour, half of it ANA* on San Francisco: the time limit is only checked between searches, so it runs for more than five minutes.
`docker run ... python3 docker/run_benchmark.py --quick` needs no download.

## Limitations / notes

- The maps are close reconstructions, not the authors' files, and the destinations are accurate to tens of metres. The order of the objectives is unknown.
- Times are indicative: one container with 3 CPUs on an i7-11700KF shared with other jobs (paper: laptop i7-1185G7). The logged "CPU_time" is wall time.
- Why is Bi-A* so much faster here than in Table 1 while IMOMD-RRT* is about as fast? CPU, memory speed, compiler or the authors' order of the objectives could each matter. Not confirmed.
- Built and run with at most 3 CPUs; the upstream script compiles in a single job. No upstream file was edited.
- The ROS wrapper branch was read but not run.

## Reviewer note (main session, 2026-12-22)

- Medians of the first solutions and final costs were recomputed from the CSV files of the 5 runs per planner: all agree. The first finite rows of the authors' own CSV files are the values of Table 1. The Google Drive folder returns 404 (checked again). `main.cpp:187` reads `goal_bias` with `std::stoi`.
- The authors' files also show that Bi-A* ends with the shorter path: on San Francisco from 15.2 s on (130.9 against 156 km), on Seattle from 60.9 s on (245.1 km at 64 s, against 264.6 km for IMOMD-RRT* at 326 s). The paper's claim is about the first solution and about memory, and that part holds here in direction.
- `partial`: rebuilt maps, destinations read from figures, an unknown order of the objectives, and a speed advantage over Bi-A* well below the paper's.
- Added during the PR preparation (recomputed by the main session): over the 10 random orders IMOMD-RRT\* is always sooner than Bi-A\*, 1.5 to 3.8 times on Seattle and 1.04 to 10.8 times on San Francisco, so one of the orders reaches the ratio of the paper there. The ids of the objectives are positions in the iteration order of an `unordered_map`, not in the order of loading.
