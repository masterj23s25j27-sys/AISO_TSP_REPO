# Stage Two: Genetic Algorithm and Local Search for the TSP

**Experimental configuration:** 30 matched runs per size; 4,000 candidate evaluations per run; seeds 2026–2055.

## Abstract

This study compares a permutation genetic algorithm (GA) with a random-restart 2-opt local-search baseline on the supplied 50-city Euclidean travelling salesperson dataset. The methods were tested on nested prefixes of 10, 20, 30, 40 and 50 cities, with 30 matched-seed runs and a limit of 4,000 candidate evaluations per run. Mean tour length, best tour, run-to-run standard deviation, runtime and convergence were recorded. The local-search baseline produced lower mean distance in most tested sizes and was faster in this implementation; the GA remains a useful population-based alternative, but these results do not establish global optimality.

## Problem formulation and representation

A solution is a closed Hamiltonian cycle: every selected city appears exactly once and the final city links back to the first. The objective is to minimize the sum of Euclidean distances between consecutive coordinates, including the closing edge. Each chromosome is a permutation of city indices anchored at the first city, so duplicates and omissions are excluded by construction. The fixed anchor removes equivalent cyclic rotations without changing the route. Distances are symmetric, and the same coordinate prefixes are used for both methods at each size.

## Algorithm selection and operators

The GA represents each tour as a permutation. It starts with a nearest-neighbour tour and shuffled variants, selects parents by size-three tournaments, uses order crossover (OX) to preserve a segment and fill remaining cities in the order of the other parent, applies inversion mutation with probability 0.25, and retains one elite. A population size of 50 is used. These choices maintain valid tours while balancing exploitation of good routes and variation among candidates. The comparison method begins with deterministic nearest-neighbour construction, then applies first-improvement 2-opt reversals; when it reaches a local optimum it restarts from a shuffled tour. For symmetric TSP, the 2-opt move can be assessed from its two changed boundary edges. It is a transparent local-search comparator, not an exact solver.

## Experimental protocol and reproducibility

Each size uses the first N rows of the supplied CSV, so the five instances are nested rather than independently sampled. Thirty run indices use seeds 2026 through 2055; for a given run and size, both methods receive the same seed. Random-number generators are local to each call. Every method is stopped after the same candidate-evaluation budget, and the source records seeds, per-run scores, runtimes and convergence histories in CSV. The initial solution/population is included in the GA budget; the baseline's initial nearest-neighbour tour is included in its budget. The computational budgets are comparable by candidate count, but not identical in the amount of arithmetic: GA scores full tours, while 2-opt first uses constant-time edge deltas. Runtime is therefore reported separately.

## Parameter settings and tuning

The documented configuration is population 50, tournament size 3, inversion probability 0.25, one elite, 30 repetitions and 4,000 evaluations. The 2-opt method uses first improvement, shuffled move order and random restarts. These are fixed experimental settings, not the result of a systematic hyperparameter sweep. No claim is made that they are optimal. A follow-up tuning experiment should reserve independent validation seeds, vary population size, mutation probability and selection pressure, and compare them under an equal evaluation budget; choosing settings from the final test runs would risk tuning to noise.

## Results and statistical analysis

Table 1 reports observed best and mean tour lengths, standard deviations and mean runtime. Figures 1–5 show mean best-so-far convergence with a one-standard-deviation band; Figure 6 compares per-run runtimes, Figure 7 displays the outcome distributions, and Figure 8 shows distance and runtime trends as size increases. Figures 9–13 visualize the best saved route for each size and method. The assessment requires both best and average performance: the best values describe the strongest observed run, whereas means and standard deviations describe typical performance and variation. A smaller standard deviation indicates greater consistency for these runs, not a guarantee of reliability on all instances.

## Paired outcome test

For each size, a two-sided exact sign test compares route lengths from matched seeds, discarding ties. The null hypothesis is that either method is more likely to produce the shorter route; the alternative is a directional difference. The sign test makes few assumptions about the magnitude distribution but uses only direction, so it is interpreted alongside means, standard deviations and runtime. A p-value is not the probability that the null hypothesis is true, nor does statistical significance alone imply a practically important distance difference. Multiple problem sizes are tested; the p-values should therefore be treated as exploratory rather than as a family-wise adjusted confirmation.

## Interpretation, efficiency and scalability

Across the tested prefixes, the 2-opt baseline has the lower mean route length for most sizes, and the GA's run-to-run dispersion is generally larger at the larger instances. This indicates that, with this budget and parameter choice, the implemented GA does not outperform this restart-based local search on average. The route-quality distributions and convergence curves help distinguish the best observed result from typical outcomes and show whether gains arrive early or late. Runtime plots show the practical time cost of the implementations; candidate-evaluation equality is not wall-clock equality. The GA performs repeated population scoring and genetic operations. A 2-opt iteration considers up to O(N²) move pairs in a full neighbourhood pass, while evaluating an individual symmetric edge swap is O(1); route updates and restarting add further cost. Observed timings are environment-specific and should not be generalized as complexity proofs.

## Limitations and recommendation

The data comprise one coordinate set and nested prefixes, so city order and the particular geometry can affect initialization and results. The fixed parameter choice is not tuned, the experiment uses only one evaluation budget, and execution-time measurements can vary with hardware and background load. The sign test ignores the size of paired differences. Neither heuristic certifies an optimum. For this dataset and implementation, the 2-opt method is the pragmatic choice when low runtime and strong mean route quality are priorities. The GA is worth considering when population diversity or a different search landscape is valuable, but its settings should first be tuned and tested on independent instances. A fairer broad conclusion requires several datasets, budgets, and pre-registered parameter choices.

## Conclusion

The project supplies a reproducible GA and local-search comparison, evaluates both across the five required instance sizes, and records the best route and repeated-run evidence. Under the tested settings, 2-opt is generally faster and has better average route quality, while the GA offers a different population-driven search mechanism but shows no consistent advantage. These findings are conditional on this dataset, budget and parameterization.

## Table 1. Summary of repeated-run outcomes

| Cities | Method | Best distance | Mean distance | SD distance | Mean runtime (s) |
|---:|---|---:|---:|---:|---:|
| 10 | Genetic Algorithm | 290.307 | 290.307 | 0.000 | 0.0945 |
| 10 | 2-opt Local Search | 290.307 | 290.307 | 0.000 | 0.0122 |
| 20 | Genetic Algorithm | 386.430 | 386.756 | 0.556 | 0.1188 |
| 20 | 2-opt Local Search | 386.430 | 386.436 | 0.036 | 0.0185 |
| 30 | Genetic Algorithm | 469.048 | 493.137 | 14.183 | 0.1229 |
| 30 | 2-opt Local Search | 451.767 | 463.513 | 9.696 | 0.0215 |
| 40 | Genetic Algorithm | 536.016 | 555.284 | 14.049 | 0.1629 |
| 40 | 2-opt Local Search | 490.392 | 521.178 | 13.725 | 0.0292 |
| 50 | Genetic Algorithm | 561.624 | 594.671 | 24.725 | 0.2123 |
| 50 | 2-opt Local Search | 559.865 | 577.149 | 14.334 | 0.0277 |

## Table 2. Matched-seed sign tests

| Cities | GA shorter | Ties | 2-opt shorter | Two-sided p-value |
|---:|---:|---:|---:|---:|
| 10 | 0 | 30 | 0 | 1 |
| 20 | 1 | 1 | 28 | 1.12e-07 |
| 30 | 1 | 0 | 29 | 5.77e-08 |
| 40 | 0 | 0 | 30 | 1.86e-09 |
| 50 | 9 | 0 | 21 | 0.0428 |

## Figures

Figures 1–5. Mean best-so-far route distance over candidate evaluations for 10, 20, 30, 40 and 50 cities; shaded bands show ±1 standard deviation across runs.

Figure 6. Per-run runtime distributions by algorithm and instance size.

Figure 7. Per-run closed-tour distance distributions by algorithm and instance size; lower is better.

Figure 8. Scalability: mean route distance and mean runtime by city count; error bars show ±1 standard deviation.

Figures 9–13. Best closed routes found by the GA and 2-opt for 10, 20, 30, 40 and 50 cities; green star marks the start/finish.

## References

Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.

Lin, S., & Kernighan, B. W. (1973). An effective heuristic algorithm for the traveling-salesman problem. *Operations Research, 21*(2), 498–516. https://doi.org/10.1287/opre.21.2.498

Assessment brief: *AI for Search and Optimisation, UFCEL1-15-M, Practical Skill Assessment (2026)*, supplied course document.

> This report is an evidence-based draft generated from the recorded experiment. Review it, verify the analysis, and rewrite/adapt it in your own words in line with the assessment's academic-integrity guidance.
