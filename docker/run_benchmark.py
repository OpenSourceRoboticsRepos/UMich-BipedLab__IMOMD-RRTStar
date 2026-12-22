"""Run the paper's Table 1 benchmark: IMOMD-RRT* against Bi-A* and ANA* (first solution of each planner).

Reads /maps/<map>.osm and /maps/<map>.nodes (see prepare_maps.sh), or the bundled quincy.osm with --quick.
Environment: MAPS_DIR, RESULTS_DIR.
"""
import argparse
import csv
import os
import pathlib
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAPS = pathlib.Path(os.environ.get("MAPS_DIR", "/maps"))
PLANNERS = ("IMOMD-RRT*", "Bi-A*", "ANA*")
# Table 1: seconds, path cost in metres (the table says "kilometers"), explored nodes at the first solution.
PAPER = {
    "seattle": {"IMOMD-RRT*": (0.44, 501342, 49768), "Bi-A*": (4.40, 808416, 3240515), "ANA*": (1.70, 1089873, 234457)},
    "sanfrancisco": {"IMOMD-RRT*": (1.10, 156807, 61785), "Bi-A*": (9.93, 315061, 3640863), "ANA*": None},
}
SETTINGS = {"seattle": {"pseudo": 0, "goal_bias": 1.0}, "sanfrancisco": {"pseudo": 1, "goal_bias": 0.3}}


def write_config(folder, map_file, nodes, system, options, seconds, seed):
    """Copy the authors' configuration with the README's changes and the node indices of this map."""
    text = (ROOT / "config" / "algorithm_config.yaml").read_text()
    head, rest = text.split("destinations:", 1)
    tail = rest[rest.index("\nmap:"):]
    block = "destinations:\n  source_id: {}\n  objective_ids: [{}]\n  target_id: {}\n".format(
        nodes[0], ", ".join(str(n) for n in nodes[1:-1]), nodes[-1])
    text = head + block + tail
    for key, value in (("system", system), ("pseudo", options["pseudo"]), ("max_time", seconds),
                       ("goal_bias", options["goal_bias"]), ("path", str(map_file.parent) + "/"),
                       ("name", map_file.name)):
        text = re.sub(r"(?m)^(  {}:) *[^#\n]*".format(key), lambda m, v=value: "{} {} ".format(m.group(1), v),
                      text, count=1)
    text = re.sub(r"(?m)^(  random_seed:) *\d", r"\g<1> {}".format(seed), text, count=1)
    (folder / "config").mkdir()
    (folder / "experiments").mkdir()
    (folder / "config" / "algorithm_config.yaml").write_text(text)
    shutil.copy(str(ROOT / "config" / "osm_way_config.yaml"), str(folder / "config"))


def run_planner(binary, map_file, nodes, system, options, seconds, seed, save_as):
    """Run one planner and return the rows (seconds, cost, explored nodes) with a finite cost."""
    with tempfile.TemporaryDirectory() as name:
        folder = pathlib.Path(name)
        write_config(folder, map_file, nodes, system, options, seconds, seed)
        with open(str(save_as) + ".log", "w") as log:
            code = subprocess.run([str(binary)], cwd=name, stdout=log, stderr=subprocess.STDOUT, check=False).returncode
        history = next((folder / "experiments").glob("*_command_history.csv"), None)
        if history is None:
            return code, []
        shutil.copy(str(history), str(save_as) + ".csv")
        with open(str(history)) as handle:
            rows = [[float(v) for v in row[:3]] for row in list(csv.reader(handle, delimiter=";"))[1:] if len(row) >= 3]
    return code, [row for row in rows if row[1] != float("inf")]


def load_nodes(name):
    """Read the node indices written by nearest_nodes: source, objectives, target."""
    lines = (MAPS / (name + ".nodes")).read_text().splitlines()
    return [int(line.split()[1]) for line in lines if line.startswith("node ")]


def benchmark(name, args, results):
    """Run all planners on one map; return the median first solution of each."""
    medians = {}
    for system, planner in enumerate(PLANNERS):
        if system not in args.planners:
            continue
        firsts = []
        for repeat in range(args.repeats):
            tag = "{}_{}_{}{}".format(name, planner.replace("*", "star"), args.tag, repeat)
            nodes = load_nodes(name)
            if args.shuffle:
                middle = nodes[1:-1]
                random.Random(repeat).shuffle(middle)
                nodes[1:-1] = middle
            code, rows = run_planner(args.binary, MAPS / (name + ".osm"), nodes, system, SETTINGS[name],
                                     args.seconds, args.seed, results / tag)
            if rows:
                firsts.append(rows[0])
                print("[run] {} exit {} first: {:.3f} s {:.1f} km {:.0f} nodes | last: {:.1f} s {:.1f} km {:.0f} nodes".format(
                    tag, code, rows[0][0], rows[0][1] / 1000, rows[0][2], rows[-1][0], rows[-1][1] / 1000, rows[-1][2]),
                    flush=True)
            else:
                print("[run] {} exit {} no path in {} s".format(tag, code, args.seconds), flush=True)
        if firsts:
            print("[range] {} {}: {} of {} solved, first solution min/median/max: ".format(
                name, planner, len(firsts), args.repeats) + "; ".join("{:.2f}/{:.2f}/{:.2f} {}".format(
                    min(c) / k, statistics.median(c) / k, max(c) / k, unit)
                    for c, k, unit in zip(zip(*firsts), (1, 1000, 1000), ("s", "km", "k nodes"))), flush=True)
        solved = len(firsts) * 2 > args.repeats
        medians[planner] = [statistics.median(c) for c in zip(*firsts)] if solved else None
    return medians


def judge(name, medians):
    """Compare with Table 1; the limits were fixed before the first run."""
    checks = []
    paper = PAPER[name]
    ours = medians["IMOMD-RRT*"]
    for planner in PLANNERS:
        got, ref = medians[planner], paper[planner]
        if ref is None:
            checks.append(("{} finds no path".format(planner), got is None))
            continue
        if got is None or ours is None:
            checks.append(("{} solves".format(planner), False))
            continue
        checks.append(("{} first cost {:.1f} km, paper {:.1f} (25 %)".format(planner, got[1] / 1000, ref[1] / 1000),
                       abs(got[1] / ref[1] - 1) <= 0.25))
        if planner == "IMOMD-RRT*":
            continue
        if name == "seattle":
            checks.append(("IMOMD-RRT* cheaper than {}".format(planner), ours[1] < got[1]))
        for label, column in (("time", 0), ("nodes", 2)):
            ratio, want = got[column] / ours[column], ref[column] / paper["IMOMD-RRT*"][column]
            checks.append(("{} / IMOMD-RRT* {} ratio {:.2f}, paper {:.2f} (above 1, factor 2)".format(
                planner, label, ratio, want), ratio > 1 and want / 2 <= ratio <= want * 2))
    for text, passed in checks:
        print("[check] {} {}: {}".format(name, text, "ok" if passed else "NO"))
    return all(passed for _, passed in checks)


def quick():
    """Plumbing check on the bundled map: every planner must connect four destinations."""
    map_file = ROOT / "osm_data" / "quincy.osm"
    points = "42.2450 -70.9900\n42.2550 -70.9700\n42.2650 -70.9600\n42.2720 -70.9450\n"
    out = subprocess.run([str(ROOT / "docker" / "nearest_nodes"), str(map_file)], input=points, check=True,
                         stdout=subprocess.PIPE, universal_newlines=True).stdout
    print(out)
    nodes = [int(line.split()[1]) for line in out.splitlines() if line.startswith("node ")]
    good = len(set(nodes)) == 4
    with tempfile.TemporaryDirectory() as name:
        for system, planner in enumerate(PLANNERS):
            code, rows = run_planner(ROOT / "main", map_file, nodes, system, SETTINGS["seattle"], 5, 0,
                                     pathlib.Path(name) / str(system))
            print("[run] {} exit {} rows {}".format(planner, code, rows[-1:]))
            good = good and bool(rows)
    return good


def main():
    """Parse arguments, run, print the result line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--maps", nargs="+", default=["seattle", "sanfrancisco"], choices=sorted(PAPER))
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--seed", type=int, default=0, choices=(0, 1), help="0: the authors' fixed seed, 1: random")
    parser.add_argument("--planners", nargs="+", type=int, default=[0, 1, 2], choices=(0, 1, 2),
                        help="0 IMOMD-RRT*, 1 Bi-A*, 2 ANA*; a subset or --shuffle is not judged")
    parser.add_argument("--shuffle", action="store_true",
                        help="another order of the objectives in every repeat; the order steers the fixed-seed planners")
    parser.add_argument("--binary", default=str(ROOT / "main"))
    parser.add_argument("--tag", default="")
    args = parser.parse_args()
    if args.quick:
        passed = quick()
    else:
        missing = [m for m in args.maps if not (MAPS / (m + ".nodes")).exists()]
        if missing:
            print("No map for {}: run docker/prepare_maps.sh first (see the Dockerfile header).".format(missing))
            return 2
        results = pathlib.Path(os.environ.get("RESULTS_DIR", "/results"))
        if args.shuffle or len(set(args.planners)) < len(PLANNERS):
            for name in args.maps:
                benchmark(name, args, results)
            return 0
        passed = all([judge(name, benchmark(name, args, results)) for name in args.maps])
    print("[demo] RESULT: {}".format("PASS" if passed else "FAIL"))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
