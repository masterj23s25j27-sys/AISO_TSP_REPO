# AISO Travelling Salesperson Problem

This project finds short closed tours through a supplied set of 50 cities. It screens **random-restart hill climbing, simulated annealing (SA), and sampled tabu search**, then benchmarks the selected method, **SA**, against a **genetic algorithm (GA)**. The main 50-city benchmark produced a shortest observed tour of **567.769996 coordinate units**, found by SA at seed **1016**.

## Final technical draft and project materials

The 14-page final technical draft covers the problem formulation, parameter selection, Stage 1 screening, Stage 2 results, convergence, limitations, and references. The first notebook shows the screening and full benchmark. The second notebook contains a separate 15-seed SA-versus-GA experiment on the full dataset. [Final technical draft](AISO_TECHNICAL_REPORT_FINAL_DRAFT%28TSP%29.pdf) · [First notebook](TSP%20Stage%201%20and%20Stage%202.ipynb) · [Second notebook](Notebook.ipynb)

## Folder structure

```text
.
├── AISO_TECHNICAL_REPORT_FINAL_DRAFT(TSP).pdf
├── AISO TECHNICAL DOCUMENT FINAL.pdf
├── AISO Technical Reports - Combined(for reference).pdf
├── TSP evaluation report.pdf
├── cities 2.csv
├── TSP Stage 1 and Stage 2.ipynb
├── Notebook.ipynb
├── tsp.py
├── README.md
├── results/
└── OTHER VISUALS OF INDEPENDENT RUN/
    ├── hill_climb_results/
    ├── simulated_annealing_results/
    ├── stage2_results/
    ├── tabu_visuals/
    └── independent-run comparison figures
```

## Route representation and scoring

A candidate is an ordered list of city indices with every city present exactly once. The objective sums the Euclidean distance between consecutive cities and adds the edge from the final city back to the first. An exported route can repeat the first city at the end to make this closing leg explicit. The symmetric distance matrix lets the solvers reuse pairwise distances. As the benchmark grows from 10 to 50 cities, each instance uses the first N rows of the same CSV.

## Algorithms and operators

| Method | Implementation and purpose |
| --- | --- |
| Random-restart hill climbing | The main Stage 1 implementation proposes random segment reversals and accepts improvements. It restarts after a tuned number of evaluations without improvement. The independent hill-climbing work also investigates 2-opt variants, including steepest descent and random restarts. |
| Simulated annealing | Starts with a random tour and proposes segment reversals. It accepts non-increasing tour cost and can accept an increase of Δ with probability `exp(-Δ/T)`. The temperature T decreases geometrically between scales based on the mean intercity distance. The solver keeps the best tour found separately from its current tour. |
| Sampled tabu search | Samples neighboring reversals and uses short-term memory to discourage recent moves. The aspiration rule permits a tabu move if it improves the best tour. The independent tabu experiment also tests how tabu tenure affects outcomes and compares against nearest neighbor. |
| Genetic algorithm | The main finalist keeps a population of valid tours. It selects parents in tournaments of three, builds a child with ordered crossover, and applies inversion mutation at the tuned probability. A child replaces the current worst member when it has a shorter tour. The independent notebooks also test other population and mutation settings. |
| Nearest neighbor and random tours | Nearest neighbor builds a tour by choosing the closest unvisited city and serves as a baseline or starting route in independent experiments. Random tours provide a reference for how much the search improves on unoptimized routes. |
| Independent random-restart 2-opt | The independent GA study compares its evolutionary solver with a nearest-neighbor start followed by first-improvement 2-opt and random restarts. In a symmetric TSP, the reversal cost can be computed from the affected boundary edges. |
| Exact subset dynamic programming | The main benchmark uses a Held–Karp-style calculation to verify the optimum of **290.306774** on the 10-city instance. This is the exact reference for checking the heuristics. |

## Parameter selection and evaluation

The main assessment tunes on the 30- and 50-city instances with pilot seeds 100–105. It ranks parameter settings using normalized mean route lengths, then evaluates the selected settings on held-out seeds 1000–1029. Each main run has a budget of 6,000 scored tours, including initialization. The finalist benchmark uses matching seeds, records runtime separately, and tracks the best tour across common evaluation checkpoints.

| Method | Pilot parameters | Selected values |
| --- | --- | --- |
| Hill climbing | Restart patience of 100, 250, or 600 | 600 |
| SA | Start scale 0.10, 0.30, or 0.70 and end scale 0.002, 0.010, or 0.030 | 0.30 start and 0.002 end |
| Sampled tabu | Sample size 10, 25, or 40 and tenure 3, 7, or 15 | Sample size 40 and tenure 3 |
| GA | Population size 20, 40, or 80 and inversion probability 0.20, 0.50, or 0.80 | Population 20 and inversion probability 0.80 |

## Why simulated annealing was selected

The aim was to reduce route length within the available search budget. SA can occasionally take a longer route to continue searching beyond a local optimum. Cooling makes these moves less likely later in the run. Tracking the incumbent separately ensures the final result is the shortest tour encountered. Hill climbing uses restarts to leave stalled searches, and tabu search uses memory and aspiration to explore alternatives. The Stage 1 results determined which method advanced.

| Stage 1 method, 50 cities | Best distance | Mean distance | Sample SD | Median runtime |
| --- | ---: | ---: | ---: | ---: |
| SA | **567.770** | **600.939** | **16.234** | 39.4 ms |
| Random-restart hill climbing | 576.077 | 617.074 | 22.338 | 38.1 ms |
| Sampled tabu search | 625.048 | 660.297 | 21.076 | **30.1 ms** |

SA had the best observed result, the lowest mean, and the lowest standard deviation. It produced shorter routes in 18 of 30 matched comparisons with hill climbing and 30 of 30 with sampled tabu search. Mean distance was approximately 2.6% lower than hill climbing and 9.0% lower than sampled tabu. The timing in the table comes from the first notebook's screening output.

The main Stage 2 comparison supports the choice. At 50 cities, SA averaged **600.939** versus **652.050** for GA and won **28 of 30** matched trials with zero ties. The exact two-sided sign-test p-value was approximately **8.68 × 10⁻⁷**. Both algorithms reached the exact 10-city optimum in all 30 trials. The archived independent experiments use other protocols, including a GA versus 2-opt run with 4,000 evaluations. [Finalist summary](results/final_summary.csv) · [Matched sign test](results/final_sign_test.csv) · [Shortest saved tour](results/best_route.csv)

The test sizes are nested prefixes of one dataset. The 50-city record is the shortest tour observed under these settings. Euclidean distance omits road-network constraints, and timings depend on implementation, hardware, and whether distances are scored in full or updated from edge changes. The experiment measures performance under the tested configurations and does not isolate which individual operator caused the differences.

[Reference files by algorithm](Reference%20Files/README.md)

## Method references

- Kirkpatrick, Gelatt, and Vecchi (1983), *Optimization by Simulated Annealing*. [Science](https://doi.org/10.1126/science.220.4598.671)
- Černý (1985), *Thermodynamical Approach to the Traveling Salesman Problem*. [Journal of Optimization Theory and Applications](https://doi.org/10.1007/BF00940812)
- Glover (1989), *Tabu Search—Part I*. [ORSA Journal on Computing](https://doi.org/10.1287/ijoc.1.3.190)
- Larrañaga et al. (1999), *Genetic Algorithms for the Travelling Salesman Problem: A Review of Representations and Operators*. [Artificial Intelligence Review](https://doi.org/10.1023/A:1006529012972)

## Run the benchmark

From the repository root, use Python 3. The command-line script uses the standard library.

```sh
python tsp.py --help
python tsp.py --output rerun-results
```

Use `--data "cities 2.csv"` to specify the input explicitly. The default output directory is `results/`. The example uses a separate output directory so you can compare your run with the saved CSVs. Start with `final_summary.csv` for the size-by-size comparison and `best_route.csv` for the winning tour in stop order. The script generates CSVs. The Stage 1 and Stage 2 notebook also generates figures.

To run the notebooks locally, install Jupyter and their Python dependencies.

```sh
python -m pip install notebook pillow pandas numpy matplotlib seaborn scipy
python -m notebook
```

Open **TSP Stage 1 and Stage 2.ipynb** from the repository root and run the cells in order for the full screening and finalist comparison. **Notebook.ipynb** uses a Google Colab input path. Upload the CSV to Colab or set `dataset_path` to `cities 2.csv` when running from the repository root. Download the standalone HTML charts and open them in a browser for interactive viewing.

## Generated tables

The main benchmark and independent runs use different settings. The table groups below identify the experiment that produced each output. The [city coordinate table](cities%202.csv) is the shared input, with one row per city and columns for the city label and its X and Y coordinates.

### Main benchmark CSV tables

| Table name | CSV file | Description |
| --- | --- | --- |
| Shortest observed 50-city route | [best_route.csv](results/best_route.csv) | Ordered stops and coordinates for the shortest observed 50-city tour. |
| Best 50-city route for each finalist | [final_best_routes.csv](results/final_best_routes.csv) | Ordered stops and coordinates for each finalist’s best observed 50-city tour. |
| Finalist convergence checkpoints | [final_convergence.csv](results/final_convergence.csv) | Best tour length reached at each recorded evaluation checkpoint by run. |
| Individual finalist trials | [final_runs.csv](results/final_runs.csv) | One held-out result per method, city count, and seed, with distance and elapsed seconds. |
| Paired 50-city sign test | [final_sign_test.csv](results/final_sign_test.csv) | Paired 50-city wins, ties, median GA-minus-SA distance, and exact two-sided sign-test p-value. |
| Finalist results by city count | [final_summary.csv](results/final_summary.csv) | Best and mean distance, sample standard deviation, and median runtime by method and city count. |
| Pilot parameter sweep | [pilot.csv](results/pilot.csv) | Tuning trials by method, settings, size, and seed with distance and runtime. |

### Hill climbing and local-search CSV tables

| Table name | CSV file | Description |
| --- | --- | --- |
| Individual hill-climbing and comparison trials | [all_run_results.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/all_run_results.csv) | Per-run quality, runtime, evaluations, seeds, and restart or perturbation counts by method and size. |
| Selected local-search method’s best 50-city route | [best_50_city_route_selected_method.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/best_50_city_route_selected_method.csv) | Ordered 50-city stops for the selected method’s best route. |
| Best 50-city routes by comparison method | [best_50_city_routes_all_methods.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/best_50_city_routes_all_methods.csv) | Ordered 50-city stops for each method’s best route. |
| Local-search experiment summary | [method_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/method_summary.csv) | Aggregated route distances, runtime, evaluation counts, relative variation, and gap to the exact 10-city optimum. |
| Paired Wilcoxon tests | [paired_wilcoxon_tests.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/paired_wilcoxon_tests.csv) | Matched selected-method versus GA comparisons, with raw and Holm-adjusted p-values. |
| Random-tour baseline | [random_tour_baseline.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/random_tour_baseline.csv) | Random-tour baseline distances by size and seed. |

### Simulated annealing CSV tables

| Table name | CSV file | Description |
| --- | --- | --- |
| Best 10-city annealing route | [best_10_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_10_city_route.csv) | Ordered stops and coordinates for the best saved 10-city annealing tour. |
| Best 20-city annealing route | [best_20_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_20_city_route.csv) | Ordered stops and coordinates for the best saved 20-city annealing tour. |
| Best 30-city annealing route | [best_30_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_30_city_route.csv) | Ordered stops and coordinates for the best saved 30-city annealing tour. |
| Best 40-city annealing route | [best_40_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_40_city_route.csv) | Ordered stops and coordinates for the best saved 40-city annealing tour. |
| Best 50-city annealing route | [best_50_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_50_city_route.csv) | Ordered stops and coordinates for the best saved 50-city annealing tour. |
| Annealing convergence summary | [convergence_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/convergence_summary.csv) | Mean best-so-far distance and standard deviation by size and evaluation checkpoint. |
| Annealing experiment configuration | [experiment_manifest.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/experiment_manifest.csv) | Input, sizes, seeds, run counts, proposal budget, and cooling settings. |
| Annealing random-tour reference | [random_tour_reference.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/random_tour_reference.csv) | Reference tour distances indexed by size, run, seed, and method. |
| Individual annealing trials | [simulated_annealing_run_results.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/simulated_annealing_run_results.csv) | Per-run best and final distances, runtime, evaluations, temperature, and accepted-move counts. |
| Annealing results by city count | [simulated_annealing_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/simulated_annealing_summary.csv) | Aggregates route quality, variability, runtime, evaluations, and acceptance by size. |

### Genetic algorithm and 2-opt CSV tables

| Table name | CSV file | Description |
| --- | --- | --- |
| GA and 2-opt best routes | [best_routes.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes.csv) | Ordered best-route city lists by instance size and algorithm. |
| GA and 2-opt convergence checkpoints | [convergence.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence.csv) | Best-so-far lengths by size, algorithm, seed, and evaluation count. |
| Individual GA and 2-opt trials | [runs.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/runs.csv) | Individual results with matched seeds, distance, runtime, and evaluation counts. |
| GA and 2-opt results by city count | [summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/summary.csv) | Run counts and quality and runtime statistics by size and algorithm. |

### Notebook tables

[TSP Stage 1 and Stage 2.ipynb](TSP%20Stage%201%20and%20Stage%202.ipynb) writes its CSVs to `TSP notebook results/` when run. It generates the Stage 1 tables below and uses the same filenames and schemas as the main benchmark for its six pilot and finalist CSVs. Those files are `pilot.csv`, `final_summary.csv`, `final_runs.csv`, `final_convergence.csv`, `final_best_routes.csv`, and `final_sign_test.csv`.

| Table name | Where it appears | Description |
| --- | --- | --- |
| Stage 1 screening summary | `stage1_summary.csv` and the Stage 1 notebook output | Best and mean distance, sample standard deviation, and median runtime in milliseconds for each of the three 50-city screening methods. |
| Stage 1 screening trials | `stage1_runs.csv` | Method, seed, tour length, and runtime in seconds for each 50-city screening run. |
| Stage 1 best routes | `stage1_best_routes.csv` | Best tour for each Stage 1 method, with the seed, distance, stop order, city label, and coordinates. |
| Stage 2 finalist summary | Stage 2 notebook output and inal_summary.csv | Shows best and mean tour length, sample standard deviation, and median runtime for each finalist and city count. |
| City coordinate preview | [Notebook.ipynb](Notebook.ipynb), dataset setup | Displays the first five city labels and their X and Y coordinates. |
| SA and GA descriptive statistics | [Notebook.ipynb](Notebook.ipynb), experimental results | Shows the count, mean, standard deviation, quartiles, minimum, and maximum for the seed, route distance, and runtime columns in the notebook’s 15-run comparison. |

### Report tables

| Report | Table name | Description |
| --- | --- | --- |
| [Final technical draft](AISO_TECHNICAL_REPORT_FINAL_DRAFT%28TSP%29.pdf) | Tables 1–3. Stage 1 screening, final outcomes, and convergence checkpoints | Shows the three-way screening, SA versus GA route quality and timing, and best-so-far distances at common evaluation counts. |
| [Final technical report, p. 4](AISO%20TECHNICAL%20DOCUMENT%20FINAL.pdf#page=4) | Table 1. Stage 1 screening at 50 cities, 30 runs per method | Compares hill climbing, simulated annealing, and tabu search before selecting the Stage 1 finalist. |
| [Final technical report, p. 5](AISO%20TECHNICAL%20DOCUMENT%20FINAL.pdf#page=5) | Table 2. Final route lengths and median runtime over 30 runs | Compares route quality, variability, and median runtime for SA and GA at each size. |
| [Final technical report, p. 9](AISO%20TECHNICAL%20DOCUMENT%20FINAL.pdf#page=9) | Table 3. Median best-so-far tour length at common evaluation checkpoints | Compares the finalists’ search progress at shared evaluation counts. |
| [Combined reference report, p. 5](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf#page=5) | Table 1. Stage 1 screening at 50 cities, 30 runs per method | Summarizes the 50-city screening results for the three single-solution methods. |
| [Combined reference report, p. 7](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf#page=7) | Table 2. Parameter settings compared before the final trials | Lists the pilot settings considered before the held-out trials. |
| [Combined reference report, p. 8](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf#page=8) | Table 3. Final lengths in coordinate units, 30 runs per method and size | Reports the final SA and GA route lengths and variability for each city count. |
| [Combined reference report, p. 9](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf#page=9) | Table 4. Median best-so-far length at three evaluation checkpoints | Compares SA and GA at 1,000, 3,000, and 6,000 evaluations. |
| [Combined reference report, p. 10](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf#page=10) | Table 5. Median search time and within-size runtime ratio | Shows typical runtime and the relative timing of the two finalists at each size. |
| [TSP evaluation report, p. 3](TSP%20evaluation%20report.pdf#page=3) | Route quality and robustness | Lists best and mean distance, standard deviation, and runtime by size for both finalists. |
| [TSP evaluation report, p. 4](TSP%20evaluation%20report.pdf#page=4) | Convergence by search effort | Lists median best-so-far distances at 1,000, 3,000, and 6,000 evaluations. |
| [Independent Stage Two report](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/report.md#table-1-summary-of-repeated-run-outcomes) | Table 1. Summary of repeated-run outcomes | Reports best and mean distances, standard deviation, and mean runtime for GA and 2-opt. The PDF labels it “Summary outcomes across independent runs.” |
| [Independent Stage Two report](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/report.md#table-2-matched-seed-sign-tests) | Table 2. Matched-seed sign tests | Counts wins and ties by size and gives two-sided p-values for the GA and 2-opt comparison. The PDF calls these “Matched-seed exact sign tests.” |

## Related repositories

Use this section to link to similar TSP or optimization work hosted in another repository. For each project, include its name, repository URL, and a short note about the algorithms, dataset, or results that make it relevant.

<!-- Copy this line for each related project.
- [Repository name](https://github.com/OWNER/REPOSITORY) – Briefly describe the work and how it relates to this project.
-->

## File inventory

Each file below links to its contents. The archived independent runs use their own configurations. Use their reports and manifests when interpreting those results.

### Project root

| File | Contents |
| --- | --- |
| [AISO_TECHNICAL_REPORT_FINAL_DRAFT(TSP).pdf](AISO_TECHNICAL_REPORT_FINAL_DRAFT%28TSP%29.pdf) | Final technical draft with the problem formulation, methods, tuning, screening, finalist results, convergence, and limitations. |
| [AISO TECHNICAL DOCUMENT FINAL.pdf](AISO%20TECHNICAL%20DOCUMENT%20FINAL.pdf) | Final technical write-up of the screening, benchmark protocol, results, and interpretation. |
| [AISO Technical Reports - Combined(for reference).pdf](AISO%20Technical%20Reports%20-%20Combined%28for%20reference%29.pdf) | Combined portfolio reference report on the search and evolutionary algorithm evaluation. |
| [cities 2.csv](cities%202.csv) | Input data for 50 cities. The City, X, and Y columns give the label and planar coordinates. Row order defines the nested test instances. |
| [Notebook.ipynb](Notebook.ipynb) | Colab-oriented SA and GA analysis covering problem formulation, implementations, tuning, experiments, plots, paired analysis, and limitations. |
| [README.md](README.md) | Project overview, run instructions, and file inventory. |
| [TSP evaluation report.pdf](TSP%20evaluation%20report.pdf) | Concise assessment report on the SA and GA benchmark, including the dataset, route evidence, and performance comparison. |
| [TSP Stage 1 and Stage 2.ipynb](TSP%20Stage%201%20and%20Stage%202.ipynb) | Full assessment workflow covering three Stage 1 candidates, the GA finalist comparison, statistics, charts, and the winning route. |
| [tsp.py](tsp.py) | Standalone SA versus GA benchmark. Reads coordinates, scores tours, tunes on pilot seeds, runs paired trials, checks the 10-city optimum, and exports CSVs. |

### Saved assessment results

`results/`

| File | Contents |
| --- | --- |
| [best_route.csv](results/best_route.csv) | Ordered stops and coordinates for the shortest observed 50-city tour. |
| [convergence_10.png](results/convergence_10.png) | Median best-so-far tour length versus evaluations for the 10-city finalist runs. |
| [convergence_20.png](results/convergence_20.png) | Median best-so-far tour length versus evaluations for the 20-city finalist runs. |
| [convergence_30.png](results/convergence_30.png) | Median best-so-far tour length versus evaluations for the 30-city finalist runs. |
| [convergence_40.png](results/convergence_40.png) | Median best-so-far tour length versus evaluations for the 40-city finalist runs. |
| [convergence_50.png](results/convergence_50.png) | Median best-so-far tour length versus evaluations for the 50-city finalist runs. |
| [final_best_routes.csv](results/final_best_routes.csv) | Ordered stops and coordinates for each finalist’s best observed 50-city tour. |
| [final_convergence.csv](results/final_convergence.csv) | Best tour length reached at each recorded evaluation checkpoint by run. |
| [final_runs.csv](results/final_runs.csv) | One held-out result per method, city count, and seed, with distance and elapsed seconds. |
| [final_sign_test.csv](results/final_sign_test.csv) | Paired 50-city wins, ties, median GA-minus-SA distance, and exact two-sided sign-test p-value. |
| [final_summary.csv](results/final_summary.csv) | Best and mean distance, sample standard deviation, and median runtime by method and city count. |
| [pilot.csv](results/pilot.csv) | Tuning trials by method, settings, size, and seed with distance and runtime. |
| [robustness.png](results/robustness.png) | Compares finalist run-to-run variability across city counts. |
| [runtime.png](results/runtime.png) | Compares median finalist runtime across city counts. |
| [solution_quality.png](results/solution_quality.png) | Compares finalist tour lengths and variability across city counts. |

### Independent run figures

`OTHER VISUALS OF INDEPENDENT RUN/`

| File | Contents |
| --- | --- |
| [convergence_10.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/convergence_10.png) | Median best-so-far tour length versus evaluations for the 10-city finalist runs. |
| [convergence_20.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/convergence_20.png) | Median best-so-far tour length versus evaluations for the 20-city finalist runs. |
| [convergence_30.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/convergence_30.png) | Median best-so-far tour length versus evaluations for the 30-city finalist runs. |
| [convergence_40.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/convergence_40.png) | Median best-so-far tour length versus evaluations for the 40-city finalist runs. |
| [convergence_50.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/convergence_50.png) | Median best-so-far tour length versus evaluations for the 50-city finalist runs. |
| [robustness.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/robustness.png) | Finalist relative variation by city count. |
| [runtime.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/runtime.png) | Finalist runtime by city count. |
| [solution_quality.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/solution_quality.png) | Finalist quality by city count. |
| [stage1_convergence.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage1_convergence.png) | Best-so-far progress for the three Stage 1 candidates during screening. |

### Hill climbing and local search

`OTHER VISUALS OF INDEPENDENT RUN/hill_climb_results/`

| File | Contents |
| --- | --- |
| [all_run_results.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/all_run_results.csv) | Per-run quality, runtime, evaluations, seeds, and restart or perturbation counts by method and size. |
| [best_50_city_route_selected_method.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/best_50_city_route_selected_method.csv) | Ordered 50-city stops for the selected method’s best route. |
| [best_50_city_routes_all_methods.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/best_50_city_routes_all_methods.csv) | Ordered 50-city stops for each method’s best route. |
| [best_50_city_selected_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/best_50_city_selected_route.png) | Map of the selected method’s best 50-city tour. |
| [convergence_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/convergence_by_size.png) | Progress over the evaluation budget at each tested size. |
| [input_distance_distributions.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/input_distance_distributions.png) | Distributions of distances between cities. |
| [input_geometry_and_distances.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/input_geometry_and_distances.png) | City layout and pairwise distance diagnostics. |
| [method_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/method_summary.csv) | Aggregated route distances, runtime, evaluation counts, relative variation, and gap to the exact 10-city optimum. |
| [paired_wilcoxon_tests.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/paired_wilcoxon_tests.csv) | Matched selected-method versus GA comparisons, with raw and Holm-adjusted p-values. |
| [quality_boxplots_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/quality_boxplots_by_size.png) | Distribution of final route lengths by method and size. |
| [quality_runtime_scalability.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/quality_runtime_scalability.png) | Trends in route quality and runtime as city count grows. |
| [random_tour_baseline.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/random_tour_baseline.csv) | Random-tour baseline distances by size and seed. |
| [run_level_robustness.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/hill_climb_results/run_level_robustness.png) | Run-level variation in solution quality. |

### Simulated annealing

`OTHER VISUALS OF INDEPENDENT RUN/simulated_annealing_results/`

| File | Contents |
| --- | --- |
| [acceptance_diagnostics.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/acceptance_diagnostics.png) | Acceptance behavior of proposed moves during annealing. |
| [best_10_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_10_city_route.csv) | Ordered stops and coordinates for the best saved 10-city annealing tour. |
| [best_10_city_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_10_city_route.png) | Map of the best saved 10-city annealing tour. |
| [best_20_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_20_city_route.csv) | Ordered stops and coordinates for the best saved 20-city annealing tour. |
| [best_20_city_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_20_city_route.png) | Map of the best saved 20-city annealing tour. |
| [best_30_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_30_city_route.csv) | Ordered stops and coordinates for the best saved 30-city annealing tour. |
| [best_30_city_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_30_city_route.png) | Map of the best saved 30-city annealing tour. |
| [best_40_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_40_city_route.csv) | Ordered stops and coordinates for the best saved 40-city annealing tour. |
| [best_40_city_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_40_city_route.png) | Map of the best saved 40-city annealing tour. |
| [best_50_city_route.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_50_city_route.csv) | Ordered stops and coordinates for the best saved 50-city annealing tour. |
| [best_50_city_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/best_50_city_route.png) | Map of the best saved 50-city annealing tour. |
| [city_coordinates.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/city_coordinates.png) | Static plot of city locations. |
| [convergence_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/convergence_by_size.png) | Best-so-far annealing progress by city count. |
| [convergence_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/convergence_summary.csv) | Mean best-so-far distance and standard deviation by size and evaluation checkpoint. |
| [distance_matrix_heatmap.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/distance_matrix_heatmap.png) | Heatmap of pairwise Euclidean city distances. |
| [experiment_manifest.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/experiment_manifest.csv) | Input, sizes, seeds, run counts, proposal budget, and cooling settings. |
| [interactive_city_coordinates.html](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/interactive_city_coordinates.html) | Interactive city-coordinate plot. |
| [interactive_convergence.html](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/interactive_convergence.html) | Interactive annealing progress chart. |
| [interactive_quality.html](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/interactive_quality.html) | Interactive comparison of route quality across city counts. |
| [mean_quality_variability.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/mean_quality_variability.png) | Mean route length and run-to-run variability by size. |
| [quality_boxplot_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/quality_boxplot_by_size.png) | Distribution of final annealing route lengths by size. |
| [random_reference_comparison.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/random_reference_comparison.png) | Compares annealing results with random-tour reference distances. |
| [random_tour_reference.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/random_tour_reference.csv) | Reference tour distances indexed by size, run, seed, and method. |
| [runtime_quality_scatter.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/runtime_quality_scatter.png) | Run-level relationship between runtime and route length. |
| [runtime_scalability.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/runtime_scalability.png) | Annealing runtime across city counts. |
| [simulated_annealing_run_results.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/simulated_annealing_run_results.csv) | Per-run best and final distances, runtime, evaluations, temperature, and accepted-move counts. |
| [simulated_annealing_summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/simulated_annealing_results/simulated_annealing_summary.csv) | Aggregates route quality, variability, runtime, evaluations, and acceptance by size. |

### Genetic algorithm and 2-opt local search

`OTHER VISUALS OF INDEPENDENT RUN/stage2_results/`

| File | Contents |
| --- | --- |
| [best_routes.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes.csv) | Ordered best-route city lists by instance size and algorithm. |
| [best_routes_10_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_10_cities.png) | PNG tour maps of the best 10-city GA and 2-opt routes. |
| [best_routes_10_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_10_cities.svg) | SVG tour maps of the best 10-city GA and 2-opt routes. |
| [best_routes_20_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_20_cities.png) | PNG tour maps of the best 20-city GA and 2-opt routes. |
| [best_routes_20_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_20_cities.svg) | SVG tour maps of the best 20-city GA and 2-opt routes. |
| [best_routes_30_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_30_cities.png) | PNG tour maps of the best 30-city GA and 2-opt routes. |
| [best_routes_30_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_30_cities.svg) | SVG tour maps of the best 30-city GA and 2-opt routes. |
| [best_routes_40_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_40_cities.png) | PNG tour maps of the best 40-city GA and 2-opt routes. |
| [best_routes_40_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_40_cities.svg) | SVG tour maps of the best 40-city GA and 2-opt routes. |
| [best_routes_50_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_50_cities.png) | PNG tour maps of the best 50-city GA and 2-opt routes. |
| [best_routes_50_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/best_routes_50_cities.svg) | SVG tour maps of the best 50-city GA and 2-opt routes. |
| [convergence.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence.csv) | Best-so-far lengths by size, algorithm, seed, and evaluation count. |
| [convergence_10_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_10_cities.png) | PNG comparison of mean best-so-far distance and variability for 10 cities. |
| [convergence_10_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_10_cities.svg) | SVG comparison of mean best-so-far distance and variability for 10 cities. |
| [convergence_20_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_20_cities.png) | PNG comparison of mean best-so-far distance and variability for 20 cities. |
| [convergence_20_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_20_cities.svg) | SVG comparison of mean best-so-far distance and variability for 20 cities. |
| [convergence_30_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_30_cities.png) | PNG comparison of mean best-so-far distance and variability for 30 cities. |
| [convergence_30_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_30_cities.svg) | SVG comparison of mean best-so-far distance and variability for 30 cities. |
| [convergence_40_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_40_cities.png) | PNG comparison of mean best-so-far distance and variability for 40 cities. |
| [convergence_40_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_40_cities.svg) | SVG comparison of mean best-so-far distance and variability for 40 cities. |
| [convergence_50_cities.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_50_cities.png) | PNG comparison of mean best-so-far distance and variability for 50 cities. |
| [convergence_50_cities.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/convergence_50_cities.svg) | SVG comparison of mean best-so-far distance and variability for 50 cities. |
| [report.md](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/report.md) | Methods, settings, and findings for the GA and random-restart 2-opt experiment with 4,000 evaluations per trial. |
| [runs.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/runs.csv) | Individual results with matched seeds, distance, runtime, and evaluation counts. |
| [runtime_comparison.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/runtime_comparison.png) | PNG comparison of GA and 2-opt run times. |
| [runtime_comparison.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/runtime_comparison.svg) | SVG comparison of GA and 2-opt run times. |
| [scalability.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/scalability.png) | PNG comparison of distance and runtime trends as city count grows. |
| [scalability.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/scalability.svg) | SVG comparison of distance and runtime trends as city count grows. |
| [solution_quality.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/solution_quality.png) | PNG comparison of final route-length distributions. |
| [solution_quality.svg](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/solution_quality.svg) | SVG comparison of final route-length distributions. |
| [stage2_report.pdf](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/stage2_report.pdf) | Illustrated PDF report for the independent GA and 2-opt comparison. |
| [summary.csv](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/stage2_results/summary.csv) | Run counts and quality and runtime statistics by size and algorithm. |

### Tabu search

`OTHER VISUALS OF INDEPENDENT RUN/tabu_visuals/`

| File | Contents |
| --- | --- |
| [01_city_dataset.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/01_city_dataset.png) | Spatial layout of the 50 input cities. |
| [02_best_tabu_route.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/02_best_tabu_route.png) | Map of the best observed tabu-search tour. |
| [03_run_quality_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/03_run_quality_by_size.png) | Run-level route lengths by city count. |
| [04_quality_vs_instance_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/04_quality_vs_instance_size.png) | Route quality as instance size increases. |
| [05_mean_with_variation.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/05_mean_with_variation.png) | Mean route quality with run-to-run variation. |
| [06_runtime_scalability.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/06_runtime_scalability.png) | Runtime as instance size increases. |
| [07_runtime_variation.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/07_runtime_variation.png) | Spread of run times across trials. |
| [08_nearest_neighbor_improvement.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/08_nearest_neighbor_improvement.png) | Improvement over nearest-neighbor tour construction. |
| [09_move_diagnostics.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/09_move_diagnostics.png) | Diagnostics for tabu-search moves. |
| [10_initial_to_final_improvement.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/10_initial_to_final_improvement.png) | Distance improvement from the initial to final tour. |
| [11_tenure_sensitivity.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/11_tenure_sensitivity.png) | Effect of tabu tenure on the experiment outcomes. |
| [12_tenure_quality_and_aspiration.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/12_tenure_quality_and_aspiration.png) | Tour quality and use of aspiration across tabu tenure settings. |
| [13_convergence_by_size.png](OTHER%20VISUALS%20OF%20INDEPENDENT%20RUN/tabu_visuals/13_convergence_by_size.png) | Best-so-far tabu-search progress by city count. |
