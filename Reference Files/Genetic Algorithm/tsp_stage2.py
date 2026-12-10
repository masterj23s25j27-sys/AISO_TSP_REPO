"""Stage Two TSP: genetic algorithm versus 2-opt local search.

Uses only the Python standard library. Run: python tsp_stage2.py
"""

from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class City:
    name: str
    x: float
    y: float


def read_cities(path: Path) -> list[City]:
    """Load City,X,Y records from a CSV file."""
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    required = {"City", "X", "Y"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("CSV must contain City, X, and Y columns")
    cities = [City(row["City"], float(row["X"]), float(row["Y"])) for row in rows]
    if len(cities) < 4:
        raise ValueError("At least four cities are required")
    if len({c.name for c in cities}) != len(cities):
        raise ValueError("City names must be unique")
    return cities


def make_distances(cities: list[City]) -> list[list[float]]:
    """Build the symmetric Euclidean distance matrix."""
    return [[math.hypot(a.x - b.x, a.y - b.y) for b in cities] for a in cities]


def tour_length(tour: list[int], distances: list[list[float]]) -> float:
    """Return closed-tour length; the last city connects back to the first."""
    return sum(distances[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def nearest_neighbor(distances: list[list[float]]) -> list[int]:
    """Construct a deterministic nearest-neighbour tour, anchored at city zero."""
    tour, unvisited = [0], set(range(1, len(distances)))
    while unvisited:
        current = tour[-1]
        nxt = min(unvisited, key=lambda j: distances[current][j])
        tour.append(nxt)
        unvisited.remove(nxt)
    return tour


def ordered_crossover(a: list[int], b: list[int], rng: random.Random) -> list[int]:
    """Order crossover (OX), retaining each city exactly once."""
    left, right = sorted(rng.sample(range(len(a)), 2))
    child: list[int | None] = [None] * len(a)
    child[left : right + 1] = a[left : right + 1]
    fill = [gene for gene in b if gene not in child]
    cursor = 0
    for i in range(len(child)):
        if child[i] is None:
            child[i] = fill[cursor]
            cursor += 1
    return [int(gene) for gene in child]


def genetic_algorithm(
    distances: list[list[float]], seed: int, budget: int, population_size: int = 50
) -> tuple[list[int], float, list[tuple[int, float]]]:
    """Permutation GA with tournament selection, OX, inversion mutation, and elitism."""
    if budget < 1:
        raise ValueError("Evaluation budget must be positive")
    rng = random.Random(seed)
    n = len(distances)
    base = nearest_neighbor(distances)
    population = [base[:]]
    for _ in range(min(population_size, budget) - 1):
        tail = base[1:]
        tail = tail[:]
        rng.shuffle(tail)
        population.append([0] + tail)
    scores = [tour_length(t, distances) for t in population]
    evaluated = len(population)
    best_i = min(range(len(scores)), key=scores.__getitem__)
    best, best_score = population[best_i][:], scores[best_i]
    history = [(evaluated, best_score)]

    while evaluated < budget:
        ranked = sorted(zip(scores, population), key=lambda pair: pair[0])
        new_population = [ranked[0][1][:]]  # elitism
        target_size = min(population_size, budget - evaluated)
        while len(new_population) < target_size:
            def select() -> list[int]:
                contestants = rng.sample(range(len(population)), min(3, len(population)))
                return population[min(contestants, key=lambda i: scores[i])]

            child = ordered_crossover(select(), select(), rng)
            if rng.random() < 0.25:
                i, j = sorted(rng.sample(range(1, n), 2))
                child[i : j + 1] = reversed(child[i : j + 1])
            new_population.append(child)
        population = new_population
        scores = [tour_length(t, distances) for t in population]
        evaluated += len(population)
        gen_i = min(range(len(scores)), key=scores.__getitem__)
        if scores[gen_i] < best_score:
            best, best_score = population[gen_i][:], scores[gen_i]
        history.append((min(evaluated, budget), best_score))
    return best, best_score, history


def two_opt_local_search(
    distances: list[list[float]], seed: int, budget: int
) -> tuple[list[int], float, list[tuple[int, float]]]:
    """Random-restart first-improvement 2-opt with a fixed candidate budget."""
    if budget < 1:
        raise ValueError("Evaluation budget must be positive")
    rng = random.Random(seed)
    tour = nearest_neighbor(distances)
    best_score = tour_length(tour, distances)
    best_tour = tour[:]
    n, evaluated = len(tour), 1
    history = [(evaluated, best_score)]
    while evaluated < budget:
        pairs = [(i, j) for i in range(1, n - 1) for j in range(i + 1, n)]
        rng.shuffle(pairs)
        improved = False
        for i, j in pairs:
            if evaluated >= budget:
                break
            # Reversing i..j changes only the two boundary edges for Euclidean TSP.
            a, b = tour[i - 1], tour[i]
            c, d = tour[j], tour[(j + 1) % n]
            delta = distances[a][c] + distances[b][d] - distances[a][b] - distances[c][d]
            evaluated += 1
            if delta < -1e-12:
                tour[i : j + 1] = reversed(tour[i : j + 1])
                current_score = tour_length(tour, distances)
                if current_score < best_score:
                    best_score = current_score
                    best_tour = tour[:]
                improved = True
                break
        history.append((evaluated, best_score))
        if not improved:
            if evaluated >= budget:
                break
            # Restart from a fresh permutation so the algorithm consumes its budget
            # while exploring additional basins after reaching a local optimum.
            tail = list(range(1, n))
            rng.shuffle(tail)
            tour = [0] + tail
            candidate_score = tour_length(tour, distances)
            evaluated += 1
            if candidate_score < best_score:
                best_score, best_tour = candidate_score, tour[:]
            history.append((evaluated, best_score))
    return best_tour, best_score, history


def sign_test_p(differences: list[float]) -> float:
    """Two-sided exact sign test for paired outcomes, ignoring ties."""
    signs = [d for d in differences if abs(d) > 1e-12]
    n = len(signs)
    if not n:
        return 1.0
    k = min(sum(d > 0 for d in signs), sum(d < 0 for d in signs))
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2 * tail)


def svg_line_chart(path: Path, title: str, x_label: str, y_label: str,
                   series: list[tuple[str, list[tuple[float, float]], str]]) -> None:
    """Write a small dependency-free SVG line chart."""
    width, height, pad = 900, 520, 70
    all_pts = [p for _, pts, _ in series for p in pts]
    xmax = max(p[0] for p in all_pts) or 1
    ymin, ymax = min(p[1] for p in all_pts), max(p[1] for p in all_pts)
    if ymax == ymin:
        ymax += 1
    def xy(x: float, y: float) -> tuple[float, float]:
        return pad + x / xmax * (width - 2 * pad), height - pad - (y - ymin) / (ymax-ymin) * (height-2*pad)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="white"/>',
           f'<text x="{width/2}" y="32" text-anchor="middle" font-size="22" font-family="Arial">{title}</text>',
           f'<path d="M {pad} {pad} V {height-pad} H {width-pad}" fill="none" stroke="#444"/>',
           f'<text x="{width/2}" y="{height-15}" text-anchor="middle" font-size="15" font-family="Arial">{x_label}</text>',
           f'<text transform="translate(20 {height/2}) rotate(-90)" text-anchor="middle" font-size="15" font-family="Arial">{y_label}</text>']
    for name, pts, color in series:
        coords = " ".join(f"{x:.1f},{y:.1f}" for x,y in (xy(*p) for p in pts))
        out.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="3"/>')
        out.append(f'<text x="{width-190}" y="{pad+20*len(out)%120}" font-size="14" fill="{color}" font-family="Arial">{name}</text>')
    out.append('</svg>')
    path.write_text("\n".join(out), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).with_name("cities 2.csv"))
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--budget", type=int, default=4000, help="candidate-tour evaluations per run")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("stage2_results"))
    args = parser.parse_args()
    if args.runs < 30:
        raise ValueError("The assessment requires at least 30 independent runs")
    args.output.mkdir(parents=True, exist_ok=True)
    all_cities = read_cities(args.data)
    sizes = [10, 20, 30, 40, 50]
    if len(all_cities) < max(sizes):
        raise ValueError("The supplied data must contain at least 50 cities for the scalability study")
    records: list[dict[str, object]] = []
    route_records: list[dict[str, str]] = []
    curves: dict[tuple[int, str], list[list[tuple[int, float]]]] = {}
    convergence_records: list[dict[str, object]] = []
    configs = [("Genetic Algorithm", genetic_algorithm), ("2-opt Local Search", two_opt_local_search)]
    for size in sizes:
        cities = all_cities[:size]
        distances = make_distances(cities)
        for run in range(args.runs):
            seed = args.seed + run
            for name, algorithm in configs:
                start = time.perf_counter()
                route, length, history = algorithm(distances, seed, args.budget)
                elapsed = time.perf_counter() - start
                assert sorted(route) == list(range(size)), f"Invalid permutation from {name}"
                assert abs(tour_length(route, distances) - length) < 1e-7, "Incorrect closed-route score"
                records.append({"size": size, "algorithm": name, "run": run + 1, "seed": seed,
                                "distance": f"{length:.6f}", "runtime_seconds": f"{elapsed:.6f}",
                                "evaluations": args.budget})
                curves.setdefault((size, name), []).append(history)
                convergence_records.extend(
                    {"size": size, "algorithm": name, "run": run + 1, "seed": seed,
                     "evaluations": evaluations, "best_distance": f"{distance:.6f}"}
                    for evaluations, distance in history
                )
                rounded_length = float(f"{length:.6f}")
                if rounded_length == min(float(row["distance"]) for row in records if row["size"] == size and row["algorithm"] == name):
                    route_records = [r for r in route_records if not (r["size"] == str(size) and r["algorithm"] == name)]
                    route_records.extend({"size": str(size), "algorithm": name, "position": str(i + 1),
                                          "city": cities[index].name} for i, index in enumerate(route + [route[0]]))
    with (args.output / "runs.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader(); writer.writerows(records)
    with (args.output / "best_routes.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["size", "algorithm", "position", "city"])
        writer.writeheader(); writer.writerows(route_records)
    with (args.output / "convergence.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["size", "algorithm", "run", "seed", "evaluations", "best_distance"],
        )
        writer.writeheader(); writer.writerows(convergence_records)

    summaries = []
    for size in sizes:
        for name, _ in configs:
            subset = [r for r in records if r["size"] == size and r["algorithm"] == name]
            vals = [float(r["distance"]) for r in subset]
            times = [float(r["runtime_seconds"]) for r in subset]
            summaries.append({"size": size, "algorithm": name, "runs": len(vals),
                              "best_distance": min(vals), "mean_distance": statistics.mean(vals),
                              "sd_distance": statistics.stdev(vals), "mean_runtime_seconds": statistics.mean(times),
                              "sd_runtime_seconds": statistics.stdev(times), "evaluations_per_run": args.budget})
    with (args.output / "summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summaries[0]))
        writer.writeheader(); writer.writerows(summaries)

    for size in sizes:
        series = []
        for name, color in (("Genetic Algorithm", "#2563eb"), ("2-opt Local Search", "#dc2626")):
            runs = curves[(size, name)]
            max_points = max(map(len, runs))
            means = []
            for idx in range(max_points):
                values = [run[min(idx, len(run)-1)][1] for run in runs]
                evals = [run[min(idx, len(run)-1)][0] for run in runs]
                means.append((statistics.mean(evals), statistics.mean(values)))
            series.append((name, means, color))
        svg_line_chart(args.output / f"convergence_{size}_cities.svg", f"Mean Convergence - {size} cities",
                       "Candidate tour evaluations", "Best tour distance", series)
    svg_line_chart(args.output / "scalability.svg", "Mean Tour Length by Problem Size", "Number of cities",
                   "Mean tour distance", [(name, [(s, next(float(x["mean_distance"]) for x in summaries if x["size"] == s and x["algorithm"] == name)) for s in sizes], color)
                                            for name, color in (("Genetic Algorithm", "#2563eb"), ("2-opt Local Search", "#dc2626"))])

    report = ["# Stage Two: Genetic Algorithm for the Travelling Salesperson Problem", "",
              "## Problem and data", "The program reads the supplied `cities 2.csv` file (50 records) and minimizes the closed Euclidean tour: every city occurs exactly once and the final city returns to the starting city. City 1 anchors the route; distances use the CSV X/Y coordinates.", "",
              "## Methods", "The evolutionary method uses a population of 50 permutations, tournament selection (size 3), order crossover (OX), inversion mutation (probability 0.25), and one elite survivor. The baseline is deterministic nearest-neighbour construction followed by random-restart first-improvement 2-opt descent. Both receive the same candidate-tour evaluation budget. This is an evaluation-budget match; runtime still depends on each method's evaluation cost.", "",
              f"## Experimental protocol", f"Each method was run {args.runs} times at each of 10, 20, 30, 40, and 50 cities. Matched run numbers use the same independent seed for both methods. The default budget is {args.budget:,} candidate evaluations per run. The global seed base is {args.seed}; every random generator is locally seeded. The CSV files contain per-run outcomes and best routes. The exact paired sign test is reported for distance differences at each size; it is a simple robust test, and the report also gives means and standard deviations.", "",
              "## Results", "| Cities | Method | Best distance | Mean distance | SD | Mean runtime (s) |", "|---:|---|---:|---:|---:|---:|"]
    for x in summaries:
        report.append(f"| {x['size']} | {x['algorithm']} | {x['best_distance']:.3f} | {x['mean_distance']:.3f} | {x['sd_distance']:.3f} | {x['mean_runtime_seconds']:.4f} |")
    report += ["", "### Paired significance", "The sign test compares the direction of paired route-length differences across matched seeds. A small p-value suggests a consistent directional difference; it does not quantify practical importance. Interpret it with the distance means, dispersion, and runtime."]
    for size in sizes:
        ga = [float(r["distance"]) for r in records if r["size"] == size and r["algorithm"] == "Genetic Algorithm"]
        ls = [float(r["distance"]) for r in records if r["size"] == size and r["algorithm"] == "2-opt Local Search"]
        p = sign_test_p([a-b for a,b in zip(ga,ls)])
        report.append(f"- {size} cities: exact two-sided paired sign-test p = {p:.3g}; GA was shorter in {sum(a < b for a,b in zip(ga,ls))}/{args.runs} matched runs.")
    report += ["", "## Interpretation and limitations", "The genetic algorithm explores multiple tours and can escape a single local basin, but it spends compute maintaining and scoring a population and has stochastic run-to-run variation. The multi-start 2-opt baseline improves a nearest-neighbour tour and restarts after reaching a local optimum, but its local moves remain limited to 2-opt reversals. It exploits the symmetric Euclidean edge-delta formula, so equal candidate counts do not imply equal wall-clock work. Results use prefixes of one coordinate dataset, so larger instances are nested and city ordering can affect nearest-neighbour initialization. The reported distances are heuristic outcomes, not proofs of global optimality. Only one documented parameter setting is used; a separate tuning study would be needed to claim optimal settings.", "",
              "## Reproduction", "Run `python tsp_stage2.py` from this folder. Optional flags: `--runs 30 --budget 4000 --seed 2026 --data 'cities 2.csv' --output stage2_results`. Outputs include `runs.csv`, `summary.csv`, `best_routes.csv`, and `convergence.csv` (per-run best-so-far histories). Run `python visualize_stage2.py` to generate the assessment figures and PDF report from those files.", ""]
    (args.output / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Completed {len(records)} experiments ({args.runs} runs x 5 sizes x 2 methods). Results: {args.output.resolve()}")


if __name__ == "__main__":
    main()
