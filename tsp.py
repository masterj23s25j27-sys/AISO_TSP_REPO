"""Benchmark simulated annealing and a genetic algorithm on Euclidean TSP."""

# Import Python utilities, plotting, and notebook display.
import csv
import math
import argparse
import platform
import random
import statistics as stats
from collections import namedtuple
from itertools import product
from pathlib import Path
from time import perf_counter

# Shared experiment settings.
SIZES = (10, 20, 30, 40, 50)  # Compare these prefixes of the city CSV.
PILOT_SIZES = (30, 50)       # A subset of SIZES used to tune parameters.
BUDGET = 6000               # Candidate tours scored per trial, including setup.
INTERVAL = 100              # Record progress this often. Final score is always recorded.
PILOT_SEEDS = range(100, 106)
TEST_SEEDS = range(1000, 1030)  # Keep at least 30 trials for the assessment.
ALPHA = 0.05                   # Sign-test threshold. Affects interpretation only.

# Annealing temperatures are fractions of the mean distance between cities.
SA_START_SCALES = (0.10, 0.30, 0.70)
SA_END_SCALES = (0.002, 0.010, 0.030)

# Genetic algorithm tests these population sizes and mutation probabilities.
GA_POPULATION_SIZES = (20, 40, 80)
GA_MUTATION_RATES = (0.20, 0.50, 0.80)
GA_TOURNAMENT_SIZE = 3  # Parents are chosen as the best of this many random tours.

# Build tuning grids by trying every combination of the settings above.
GRIDS = {
    "SA": list(product(SA_START_SCALES, SA_END_SCALES)),
    "GA": list(product(GA_POPULATION_SIZES, GA_MUTATION_RATES)),
}


CHECKPOINTS = set(range(INTERVAL, BUDGET + 1, INTERVAL)) | {BUDGET}
EVALUATIONS = [1, *sorted(CHECKPOINTS)]
LABELS = {"SA": "Simulated annealing", "GA": "Genetic algorithm"}
TrialResult = namedtuple("TrialResult", "route length trace seconds")


# Load the cities, build distance matrices, and define the shared tour operations.
def read_cities(path):
    """Read unique city labels and finite Cartesian coordinates."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    names = [row["City"].strip() for row in rows]
    points = [(float(row["X"]), float(row["Y"])) for row in rows]
    if (len(names) < max(SIZES) or not all(names)
            or len(set(names)) != len(names)
            or not all(math.isfinite(value) for p in points for value in p)):
        raise ValueError(f"Expected at least {max(SIZES)} unique cities with coordinates.")
    return names, points


def distance_matrix(points):
    """Precompute the Euclidean distance for each pair of cities."""
    return [[math.dist(a, b) for b in points] for a in points]


def tour_length(route, distances):
    """Score all route edges, including the last-to-first edge."""
    # Add the closing edge explicitly so the route returns to city zero.
    edges = zip(route[:-1], route[1:])
    closing_edge = distances[route[-1]][route[0]]
    return sum((distances[a][b] for a, b in edges), start=closing_edge)


def invert(route, rng):
    """Return a copy with a random inclusive segment reversed."""
    i, j = sorted(rng.sample(range(1, len(route)), 2))
    return reverse_segment(route, i, j)


def reverse_segment(route, start, end):
    """Copy a tour and reverse the inclusive section start through end."""
    return route[:start] + route[start:end + 1][::-1] + route[end + 1:]


def random_tour(n, rng):
    """Generate a permutation with city zero at the start."""
    return [0] + rng.sample(range(1, n), n - 1)


# Annealing uses one current tour and cools as more candidates are scored.
def anneal(distances, rng, budget, checkpoints, start_scale, end_scale):
    """Search one tour with geometric cooling and inversion proposals."""
    current = random_tour(len(distances), rng)
    current_cost = tour_length(current, distances)
    best, best_cost = current, current_cost
    trace = [best_cost]
    n = len(distances)
    mean_edge = sum(map(sum, distances)) / (n * (n - 1))
    temperature = max(mean_edge * start_scale, 1e-12)
    # Use one multiplier so the temperature decreases geometrically.
    cooling = (end_scale / start_scale) ** (1 / max(1, budget - 2))
    for evaluation in range(2, budget + 1):
        candidate = invert(current, rng)
        cost = tour_length(candidate, distances)
        delta = cost - current_cost
        # Shorter tours are always accepted. A longer tour may escape a local minimum.
        if delta <= 0 or rng.random() < math.exp(-delta / temperature):
            current, current_cost = candidate, cost
            if cost < best_cost:
                best, best_cost = candidate, cost
        temperature *= cooling
        if evaluation in checkpoints:
            trace.append(best_cost)
    return best, best_cost, trace

# Evolve a population using tournament selection, crossover, and mutation.
def ordered_crossover(first, second, rng):
    """Keep a parent segment and fill cyclically in the other parent's order."""
    n = len(first)
    lo, hi = sorted(rng.sample(range(1, n), 2))
    child = [0] * n
    child[lo:hi + 1] = first[lo:hi + 1]
    # Keep one segment from parent one. Fill the empty slots from parent two.
    retained = set(first[lo:hi + 1])
    slots = list(range(hi + 1, n)) + list(range(1, lo))
    order = second[hi + 1:] + second[1:hi + 1]
    for index, city in zip(slots, (c for c in order if c not in retained)):
        child[index] = city
    return child


def genetic(distances, rng, budget, checkpoints, population_size,
            mutation_rate):
    """Search a steady-state population with tournament parent selection."""
    population = []
    scores = []
    best_cost = math.inf
    trace = []
    for evaluation in range(1, budget + 1):
        # Start with random tours, then generate one child per evaluation.
        building_population = evaluation <= population_size
        if building_population:
            child = random_tour(len(distances), rng)
        else:
            # Select two parents by taking the shortest tour in each sample.
            first_sample = rng.sample(range(population_size), GA_TOURNAMENT_SIZE)
            second_sample = rng.sample(range(population_size), GA_TOURNAMENT_SIZE)
            first = min(first_sample, key=scores.__getitem__)
            second = min(second_sample, key=scores.__getitem__)
            child = ordered_crossover(population[first], population[second],
                                      rng)
            if rng.random() < mutation_rate:
                child = invert(child, rng)
        cost = tour_length(child, distances)
        if building_population:
            population.append(child)
            scores.append(cost)
        else:
            worst = max(range(population_size), key=scores.__getitem__)
            if cost < scores[worst]:
                population[worst], scores[worst] = child, cost
        if cost < best_cost:
            best, best_cost = child, cost
        if evaluation == 1 or evaluation in checkpoints:
            trace.append(best_cost)
    return best, best_cost, trace

METHODS = {"SA": anneal, "GA": genetic}


def trial(method, distances, seed, settings):
    """Run a timed trial and validate its tour and convergence trace."""
    rng = random.Random(seed)
    n = len(distances)
    started = perf_counter()
    route, cost, trace = METHODS[method](
        distances, rng, BUDGET, CHECKPOINTS, *settings)
    seconds = perf_counter() - started
    assert len(route) == n and route[0] == 0
    assert sorted(route) == list(range(n))
    assert math.isclose(cost, tour_length(route, distances), abs_tol=1e-9)
    assert len(trace) == len(EVALUATIONS) and trace[-1] == cost
    assert all(a >= b for a, b in zip(trace, trace[1:]))
    return TrialResult(route, cost, trace, seconds)


def tune(method, grid, matrices, selected, pilot_rows):
    """Pick a configuration with the lowest normalized mean pilot cost."""
    means = {}
    for setting in grid:
        means[setting] = []
        for n in PILOT_SIZES:
            costs = []
            for seed in PILOT_SEEDS:
                _, cost, _, seconds = trial(method, matrices[n], seed, setting)
                pilot_rows.append((method, repr(setting), n, seed, cost, seconds))
                costs.append(cost)
            means[setting].append(stats.mean(costs))
    baselines = [min(values) for values in zip(*means.values())]
    # Divide each mean by that size's best mean before combining sizes.
    normalized_scores = {}
    for setting, lengths in means.items():
        ratios = [length / base if base else length
                  for length, base in zip(lengths, baselines)]
        normalized_scores[setting] = stats.mean(ratios)
    selected[method] = min(grid, key=normalized_scores.get)
    print(f"{LABELS[method]} selected {selected[method]}")


def save_routes(output, filename, records, names, points):
    """Export verified closed routes in visit order."""
    rows = []
    for method, seed, route, length in records:
        for stop, city in enumerate([*route, route[0]], 1):
            rows.append((method, seed, length, stop, names[city], *points[city]))
    save_csv(output, filename, ("method", "seed", "length", "stop", "city", "x", "y"),
             rows)


def save_csv(output, filename, header, rows):
    """Write a UTF-8 CSV with a header."""
    with (output / filename).open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)

# Test paired wins at 50 cities and check both methods against the exact 10-city optimum.
def paired_sign_test(differences):
    """Return positive, negative and tied counts and the exact p-value."""
    positive = sum(value > 1e-9 for value in differences)
    negative = sum(value < -1e-9 for value in differences)
    trials = positive + negative
    tail = sum(math.comb(trials, k)
               for k in range(min(positive, negative) + 1))
    return positive, negative, len(differences) - trials, min(
        1.0, 2 * tail / 2 ** trials)


def exact_tour_cost(distances):
    """Use subset dynamic programming with city zero as start and finish."""
    n = len(distances)
    full_mask = (1 << (n - 1)) - 1
    costs = {(1 << (j - 1), j): distances[0][j] for j in range(1, n)}
    for mask in range(1, full_mask + 1):
        members = [j for j in range(1, n) if mask & (1 << (j - 1))]
        if len(members) == 1:
            continue
        for end in members:
            previous = mask ^ (1 << (end - 1))
            costs[mask, end] = min(costs[previous, city]
                                   + distances[city][end]
                                   for city in members if city != end)
    return min(costs[full_mask, j] + distances[j][0] for j in range(1, n))


def benchmark(data, output):
    """Run the pilot, held-out trials, checks, and CSV exports."""
    finalists = ("SA", "GA")
    winner = "SA"
    names, points = read_cities(data)
    matrices = {n: distance_matrix(points[:n]) for n in SIZES}
    print(f"Loaded {len(names)} cities | Python {platform.python_version()} | {platform.platform()}")
    output.mkdir(parents=True, exist_ok=True)
    selected = {}
    pilot_rows = []
    for method in finalists:
        tune(method, GRIDS[method], matrices, selected, pilot_rows)
    save_csv(output, "pilot.csv", ("method", "settings", "cities", "seed",
                                   "route_length", "seconds"), pilot_rows)

    runs = {}
    summary = []
    for n in SIZES:
        for seed in TEST_SEEDS:
            order = finalists if seed % 2 == 0 else finalists[::-1]
            for method in order:
                runs[n, method, seed] = trial(method, matrices[n], seed, selected[method])
        for method in finalists:
            trials = [runs[n, method, seed] for seed in TEST_SEEDS]
            lengths = [run.length for run in trials]
            times = [run.seconds for run in trials]
            summary.append((n, method, min(lengths), stats.mean(lengths),
                            stats.stdev(lengths), stats.median(times)))
            print(f"{n:2} cities | {method:2} | best {min(lengths):8.3f} | "
                  f"mean {stats.mean(lengths):8.3f} | SD {stats.stdev(lengths):6.3f} "
                  f"| median {1000 * stats.median(times):6.1f} ms")

    assert len(runs) == len(SIZES) * len(TEST_SEEDS) * len(finalists)
    save_csv(output, "final_summary.csv",
             ("cities", "method", "best", "mean", "sample_sd", "median_seconds"),
             summary)
    save_csv(output, "final_runs.csv", ("cities", "method", "seed", "route_length", "seconds"),
             [(n, method, seed, run.length, run.seconds)
              for (n, method, seed), run in runs.items()])
    save_csv(output, "final_convergence.csv",
             ("cities", "method", "seed", "evaluation", "best_length"),
             [(n, method, seed, evaluation, best)
              for (n, method, seed), run in runs.items()
              for evaluation, best in zip(EVALUATIONS, run.trace)])

    records = []
    for method in finalists:
        seed = min(TEST_SEEDS, key=lambda s: runs[50, method, s].length)
        route, length, _, _ = runs[50, method, seed]
        records.append((method, seed, route, length))
    save_routes(output, "final_best_routes.csv", records, names, points)

    differences = [runs[50, "GA", seed].length - runs[50, winner, seed].length
                   for seed in TEST_SEEDS]
    stage1_wins, ga_wins, ties, p_value = paired_sign_test(differences)
    median_difference = stats.median(differences)
    print(f"50 cities: {LABELS[winner]} wins {stage1_wins}, GA wins {ga_wins}, "
          f"ties {ties}.")
    print(f"Median paired difference (GA minus {winner}): {median_difference:.3f}.")
    print(f"Exact two-sided sign-test p-value: {p_value:.6g}.")
    if p_value < ALPHA:
        favored = winner if stage1_wins > ga_wins else "GA"
        print(f"At the {ALPHA:.0%} level, the wins favor {LABELS[favored]} on this instance.")
    else:
        print("The observed wins give insufficient evidence of a difference "
              f"in win probabilities at the {ALPHA:.0%} level.")

    exact = exact_tour_cost(matrices[10])
    for method in finalists:
        lengths = [runs[10, method, seed].length for seed in TEST_SEEDS]
        assert all(length + 1e-9 >= exact for length in lengths)
        hits = sum(abs(length - exact) <= 1e-9 for length in lengths)
        print(f"{method}: {hits}/{len(TEST_SEEDS)} runs reached the "
              f"10-city exact optimum of {exact:.6f}.")
    save_csv(output, "final_sign_test.csv",
             ("stage1", "stage1_wins", "ga_wins", "ties", "median_ga_minus_stage1", "p"),
             [(winner, stage1_wins, ga_wins, ties, median_difference, p_value)])

    # Report the winning stage, tour length, seed, and matched-run evidence.
    best_method, best_seed, _, best_length = min(records, key=lambda row: row[3])
    print(f"Selected single-solution method: {LABELS[winner]}.")
    print(f"Shortest observed 50-city closed tour: {LABELS[best_method]}, "
          f"with a closed tour of {best_length:.6f} at seed {best_seed}.")
    for n, method, best, mean, sd, seconds in summary:
        if n == 50:
            print(f"{LABELS[method]}: mean {mean:.3f}, sample SD {sd:.3f}, "
                  f"median time {seconds * 1000:.1f} ms.")
    print(f"Paired 50-city result: {stage1_wins} Stage 1 wins, {ga_wins} GA wins, "
          f"{ties} ties. The result applies to these methods, data and budget.")
    print("The best observed 50-city tour is saved in best_route.csv.")

    winning_record = min(records, key=lambda row: row[3])
    save_routes(output, "best_route.csv", [winning_record], names, points)
    return summary, runs


def main():
    """Run the assessment using explicit paths or the supplied dataset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path,
                        default=Path(__file__).with_name("cities 2.csv"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    benchmark(args.data, args.output)


if __name__ == "__main__":
    main()
