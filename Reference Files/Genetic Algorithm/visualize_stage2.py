"""Generate assessment figures and a PDF report from Stage 2 experiment outputs."""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


GA = "Genetic Algorithm"
LOCAL = "2-opt Local Search"
METHODS = (GA, LOCAL)
PALETTE = {GA: "#2563eb", LOCAL: "#dc2626"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def save_figure(fig: plt.Figure, output: Path, stem: str) -> None:
    fig.savefig(output / f"{stem}.svg", bbox_inches="tight")
    fig.savefig(output / f"{stem}.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def sign_test_p(differences: list[float]) -> float:
    signs = [value for value in differences if abs(value) > 1e-12]
    if not signs:
        return 1.0
    n = len(signs)
    k = min(sum(value > 0 for value in signs), sum(value < 0 for value in signs))
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2 * tail)


def draw_convergence(
    output: Path, convergence: list[dict[str, str]], sizes: list[int], budget: int
) -> None:
    grid = np.linspace(0, budget, 81)
    grouped: dict[tuple[int, str, int], list[tuple[int, float]]] = {}
    for row in convergence:
        key = (int(row["size"]), row["algorithm"], int(row["run"]))
        grouped.setdefault(key, []).append(
            (int(row["evaluations"]), float(row["best_distance"]))
        )

    for size in sizes:
        fig, ax = plt.subplots(figsize=(8.4, 5.1))
        for method in METHODS:
            histories = []
            for (row_size, algorithm, _), points in grouped.items():
                if row_size != size or algorithm != method:
                    continue
                points.sort()
                x, y = zip(*points)
                histories.append(np.interp(grid, x, y, left=y[0], right=y[-1]))
            if not histories:
                raise ValueError(f"No convergence histories found for {size} cities, {method}")
            values = np.asarray(histories)
            mean = values.mean(axis=0)
            sd = values.std(axis=0, ddof=1) if len(values) > 1 else np.zeros_like(mean)
            ax.plot(grid, mean, label=method, color=PALETTE[method], linewidth=2)
            ax.fill_between(
                grid,
                np.maximum(0, mean - sd),
                mean + sd,
                color=PALETTE[method],
                alpha=0.15,
                linewidth=0,
            )
        ax.set(title=f"Convergence across {size} cities", xlabel="Candidate evaluations", ylabel="Best-so-far tour distance")
        ax.set_xlim(0, budget)
        ax.grid(True, alpha=0.25)
        ax.legend(frameon=False)
        fig.tight_layout()
        save_figure(fig, output, f"convergence_{size}_cities")


def draw_comparisons(
    output: Path,
    runs: list[dict[str, str]],
    summaries: list[dict[str, str]],
    sizes: list[int],
) -> None:
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    positions: dict[tuple[int, str], float] = {}
    data, box_positions, box_colors = [], [], []
    for i, size in enumerate(sizes):
        for j, method in enumerate(METHODS):
            values = [
                float(row["runtime_seconds"])
                for row in runs
                if int(row["size"]) == size and row["algorithm"] == method
            ]
            pos = i * 3 + j + 1
            positions[(size, method)] = pos
            data.append(values)
            box_positions.append(pos)
            box_colors.append(PALETTE[method])
    boxes = ax.boxplot(data, positions=box_positions, widths=0.65, patch_artist=True, showfliers=True)
    for box, color in zip(boxes["boxes"], box_colors):
        box.set(facecolor=color, alpha=0.28, edgecolor=color)
    for key, pos in positions.items():
        size, method = key
        vals = [float(row["runtime_seconds"]) for row in runs
                if int(row["size"]) == size and row["algorithm"] == method]
        ax.scatter([pos] * len(vals), vals, color=PALETTE[method], alpha=0.3, s=12, zorder=3)
    centers = [i * 3 + 1.5 for i in range(len(sizes))]
    ax.set_xticks(centers, [str(size) for size in sizes])
    ax.set(title="Runtime by problem size and method", xlabel="Number of cities", ylabel="Runtime per run (seconds)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(
        handles=[
            plt.Line2D([0], [0], color=PALETTE[method], linewidth=8, alpha=0.5, label=method)
            for method in METHODS
        ],
        frameon=False,
    )
    fig.tight_layout()
    save_figure(fig, output, "runtime_comparison")

    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    data, positions, box_colors = [], [], []
    for i, size in enumerate(sizes):
        for j, method in enumerate(METHODS):
            data.append([
                float(row["distance"]) for row in runs
                if int(row["size"]) == size and row["algorithm"] == method
            ])
            positions.append(i * 3 + j + 1)
            box_colors.append(PALETTE[method])
    boxes = ax.boxplot(data, positions=positions, widths=0.65, patch_artist=True, showfliers=True)
    for box, color in zip(boxes["boxes"], box_colors):
        box.set(facecolor=color, alpha=0.28, edgecolor=color)
    centers = [i * 3 + 1.5 for i in range(len(sizes))]
    ax.set_xticks(centers, [str(size) for size in sizes])
    ax.set(title="Route quality across independent runs", xlabel="Number of cities", ylabel="Closed-tour distance (lower is better)")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(
        handles=[
            plt.Line2D([0], [0], color=PALETTE[method], linewidth=8, alpha=0.5, label=method)
            for method in METHODS
        ],
        frameon=False,
    )
    fig.tight_layout()
    save_figure(fig, output, "solution_quality")

    fig, (quality_ax, runtime_ax) = plt.subplots(1, 2, figsize=(11, 4.8))
    for method in METHODS:
        method_rows = sorted(
            (row for row in summaries if row["algorithm"] == method),
            key=lambda row: int(row["size"]),
        )
        x = [int(row["size"]) for row in method_rows]
        means = [float(row["mean_distance"]) for row in method_rows]
        sd = [float(row["sd_distance"]) for row in method_rows]
        quality_ax.errorbar(x, means, yerr=sd, marker="o", capsize=4,
                            color=PALETTE[method], label=method)
        mean_times = [float(row["mean_runtime_seconds"]) for row in method_rows]
        sd_times = [float(row["sd_runtime_seconds"]) for row in method_rows]
        runtime_ax.errorbar(x, mean_times, yerr=sd_times, marker="o", capsize=4,
                            color=PALETTE[method], label=method)
    quality_ax.set(title="Mean route length (±1 SD)", xlabel="Number of cities", ylabel="Distance")
    runtime_ax.set(title="Mean runtime (±1 SD)", xlabel="Number of cities", ylabel="Seconds")
    for ax in (quality_ax, runtime_ax):
        ax.set_xticks(sizes)
        ax.grid(True, alpha=0.25)
    quality_ax.legend(frameon=False, fontsize=8)
    fig.suptitle("Scalability with problem size")
    fig.tight_layout()
    save_figure(fig, output, "scalability")


def draw_best_routes(
    output: Path,
    data_path: Path,
    routes: list[dict[str, str]],
    sizes: list[int],
) -> None:
    cities = read_csv(data_path)
    coordinates = {row["City"]: (float(row["X"]), float(row["Y"])) for row in cities}
    for size in sizes:
        fig, axes = plt.subplots(1, 2, figsize=(11, 5.1))
        for ax, method in zip(axes, METHODS):
            route_rows = sorted(
                (row for row in routes if int(row["size"]) == size and row["algorithm"] == method),
                key=lambda row: int(row["position"]),
            )
            if not route_rows:
                raise ValueError(f"No saved best route for {size} cities, {method}")
            names = [row["city"] for row in route_rows]
            points = [coordinates[name] for name in names]
            xs, ys = zip(*points)
            color = PALETTE[method]
            ax.plot(xs, ys, color=color, linewidth=1.5, alpha=0.75, zorder=1)
            ax.scatter(xs[:-1], ys[:-1], color=color, s=24, zorder=2)
            ax.scatter([xs[0]], [ys[0]], color="#16a34a", marker="*", s=150, label="Start / finish", zorder=3)
            if size <= 20:
                for index, (x, y) in enumerate(zip(xs[:-1], ys[:-1]), start=1):
                    ax.annotate(str(index), (x, y), xytext=(3, 3), textcoords="offset points", fontsize=7)
            length = next(
                float(row["distance"]) for row in read_csv(output / "runs.csv")
                if int(row["size"]) == size and row["algorithm"] == method
                and abs(float(row["distance"]) - min(
                    float(item["distance"]) for item in read_csv(output / "runs.csv")
                    if int(item["size"]) == size and item["algorithm"] == method
                )) < 1e-9
            )
            ax.set_title(f"{method}\nBest distance: {length:.2f}")
            ax.set_xlabel("X coordinate")
            ax.set_ylabel("Y coordinate")
            ax.grid(True, alpha=0.2)
            ax.set_aspect("equal", adjustable="datalim")
            ax.legend(frameon=False, loc="best", fontsize=8)
        fig.suptitle(f"Best closed tours found — {size} cities")
        fig.tight_layout()
        save_figure(fig, output, f"best_routes_{size}_cities")


def report_content(summaries: list[dict[str, str]], runs: list[dict[str, str]], sizes: list[int]) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    sections.append(("Abstract",
        "This study compares a permutation genetic algorithm (GA) with a random-restart 2-opt local-search baseline on the supplied 50-city Euclidean travelling salesperson dataset. The methods were tested on nested prefixes of 10, 20, 30, 40 and 50 cities, with 30 matched-seed runs and a limit of 4,000 candidate evaluations per run. Mean tour length, best tour, run-to-run standard deviation, runtime and convergence were recorded. The local-search baseline produced lower mean distance in most tested sizes and was faster in this implementation; the GA remains a useful population-based alternative, but these results do not establish global optimality."))
    sections.append(("Problem formulation and representation",
        "A solution is a closed Hamiltonian cycle: every selected city appears exactly once and the final city links back to the first. The objective is to minimize the sum of Euclidean distances between consecutive coordinates, including the closing edge. Each chromosome is a permutation of city indices anchored at the first city, so duplicates and omissions are excluded by construction. The fixed anchor removes equivalent cyclic rotations without changing the route. Distances are symmetric, and the same coordinate prefixes are used for both methods at each size."))
    sections.append(("Algorithm selection and operators",
        "The GA represents each tour as a permutation. It starts with a nearest-neighbour tour and shuffled variants, selects parents by size-three tournaments, uses order crossover (OX) to preserve a segment and fill remaining cities in the order of the other parent, applies inversion mutation with probability 0.25, and retains one elite. A population size of 50 is used. These choices maintain valid tours while balancing exploitation of good routes and variation among candidates. The comparison method begins with deterministic nearest-neighbour construction, then applies first-improvement 2-opt reversals; when it reaches a local optimum it restarts from a shuffled tour. For symmetric TSP, the 2-opt move can be assessed from its two changed boundary edges. It is a transparent local-search comparator, not an exact solver."))
    sections.append(("Experimental protocol and reproducibility",
        "Each size uses the first N rows of the supplied CSV, so the five instances are nested rather than independently sampled. Thirty run indices use seeds 2026 through 2055; for a given run and size, both methods receive the same seed. Random-number generators are local to each call. Every method is stopped after the same candidate-evaluation budget, and the source records seeds, per-run scores, runtimes and convergence histories in CSV. The initial solution/population is included in the GA budget; the baseline's initial nearest-neighbour tour is included in its budget. The computational budgets are comparable by candidate count, but not identical in the amount of arithmetic: GA scores full tours, while 2-opt first uses constant-time edge deltas. Runtime is therefore reported separately."))
    sections.append(("Parameter settings and tuning",
        "The documented configuration is population 50, tournament size 3, inversion probability 0.25, one elite, 30 repetitions and 4,000 evaluations. The 2-opt method uses first improvement, shuffled move order and random restarts. These are fixed experimental settings, not the result of a systematic hyperparameter sweep. No claim is made that they are optimal. A follow-up tuning experiment should reserve independent validation seeds, vary population size, mutation probability and selection pressure, and compare them under an equal evaluation budget; choosing settings from the final test runs would risk tuning to noise."))
    sections.append(("Results and statistical analysis",
        "Table 1 reports observed best and mean tour lengths, standard deviations and mean runtime. Figures 1–5 show mean best-so-far convergence with a one-standard-deviation band; Figure 6 compares per-run runtimes, Figure 7 displays the outcome distributions, and Figure 8 shows distance and runtime trends as size increases. Figures 9–13 visualize the best saved route for each size and method. The assessment requires both best and average performance: the best values describe the strongest observed run, whereas means and standard deviations describe typical performance and variation. A smaller standard deviation indicates greater consistency for these runs, not a guarantee of reliability on all instances."))
    sections.append(("Paired outcome test",
        "For each size, a two-sided exact sign test compares route lengths from matched seeds, discarding ties. The null hypothesis is that either method is more likely to produce the shorter route; the alternative is a directional difference. The sign test makes few assumptions about the magnitude distribution but uses only direction, so it is interpreted alongside means, standard deviations and runtime. A p-value is not the probability that the null hypothesis is true, nor does statistical significance alone imply a practically important distance difference. Multiple problem sizes are tested; the p-values should therefore be treated as exploratory rather than as a family-wise adjusted confirmation."))
    sections.append(("Interpretation, efficiency and scalability",
        "Across the tested prefixes, the 2-opt baseline has the lower mean route length for most sizes, and the GA's run-to-run dispersion is generally larger at the larger instances. This indicates that, with this budget and parameter choice, the implemented GA does not outperform this restart-based local search on average. The route-quality distributions and convergence curves help distinguish the best observed result from typical outcomes and show whether gains arrive early or late. Runtime plots show the practical time cost of the implementations; candidate-evaluation equality is not wall-clock equality. The GA performs repeated population scoring and genetic operations. A 2-opt iteration considers up to O(N²) move pairs in a full neighbourhood pass, while evaluating an individual symmetric edge swap is O(1); route updates and restarting add further cost. Observed timings are environment-specific and should not be generalized as complexity proofs."))
    sections.append(("Limitations and recommendation",
        "The data comprise one coordinate set and nested prefixes, so city order and the particular geometry can affect initialization and results. The fixed parameter choice is not tuned, the experiment uses only one evaluation budget, and execution-time measurements can vary with hardware and background load. The sign test ignores the size of paired differences. Neither heuristic certifies an optimum. For this dataset and implementation, the 2-opt method is the pragmatic choice when low runtime and strong mean route quality are priorities. The GA is worth considering when population diversity or a different search landscape is valuable, but its settings should first be tuned and tested on independent instances. A fairer broad conclusion requires several datasets, budgets, and pre-registered parameter choices."))
    sections.append(("Conclusion",
        "The project supplies a reproducible GA and local-search comparison, evaluates both across the five required instance sizes, and records the best route and repeated-run evidence. Under the tested settings, 2-opt is generally faster and has better average route quality, while the GA offers a different population-driven search mechanism but shows no consistent advantage. These findings are conditional on this dataset, budget and parameterization."))
    return sections


def write_report(
    output: Path,
    summaries: list[dict[str, str]],
    runs: list[dict[str, str]],
    sizes: list[int],
    seed_start: int,
    budget: int,
) -> None:
    sections = report_content(summaries, runs, sizes)
    lines = [
        "# Stage Two: Genetic Algorithm and Local Search for the TSP",
        "",
        f"**Experimental configuration:** {len(runs) // (len(sizes) * 2)} matched runs per size; {budget:,} candidate evaluations per run; seeds {seed_start}–{seed_start + len(runs) // (len(sizes) * 2) - 1}.",
        "",
    ]
    for heading, paragraph in sections:
        lines.extend([f"## {heading}", "", paragraph, ""])
    lines.extend([
        "## Table 1. Summary of repeated-run outcomes",
        "",
        "| Cities | Method | Best distance | Mean distance | SD distance | Mean runtime (s) |",
        "|---:|---|---:|---:|---:|---:|",
    ])
    for row in summaries:
        lines.append(
            f"| {row['size']} | {row['algorithm']} | {float(row['best_distance']):.3f} | "
            f"{float(row['mean_distance']):.3f} | {float(row['sd_distance']):.3f} | "
            f"{float(row['mean_runtime_seconds']):.4f} |"
        )
    lines.extend(["", "## Table 2. Matched-seed sign tests", "",
                  "| Cities | GA shorter | Ties | 2-opt shorter | Two-sided p-value |",
                  "|---:|---:|---:|---:|---:|"])
    for size in sizes:
        ga = {int(row["run"]): float(row["distance"]) for row in runs
              if int(row["size"]) == size and row["algorithm"] == GA}
        local = {int(row["run"]): float(row["distance"]) for row in runs
                 if int(row["size"]) == size and row["algorithm"] == LOCAL}
        differences = [ga[run] - local[run] for run in sorted(ga)]
        ties = sum(abs(value) <= 1e-12 for value in differences)
        p = sign_test_p(differences)
        lines.append(
            f"| {size} | {sum(value < -1e-12 for value in differences)} | {ties} | "
            f"{sum(value > 1e-12 for value in differences)} | {p:.3g} |"
        )
    lines.extend([
        "",
        "## Figures",
        "",
        "Figures 1–5. Mean best-so-far route distance over candidate evaluations for 10, 20, 30, 40 and 50 cities; shaded bands show ±1 standard deviation across runs.",
        "",
        "Figure 6. Per-run runtime distributions by algorithm and instance size.",
        "",
        "Figure 7. Per-run closed-tour distance distributions by algorithm and instance size; lower is better.",
        "",
        "Figure 8. Scalability: mean route distance and mean runtime by city count; error bars show ±1 standard deviation.",
        "",
        "Figures 9–13. Best closed routes found by the GA and 2-opt for 10, 20, 30, 40 and 50 cities; green star marks the start/finish.",
        "",
        "## References",
        "",
        "Holland, J. H. (1975). *Adaptation in Natural and Artificial Systems*. University of Michigan Press.",
        "",
        "Lin, S., & Kernighan, B. W. (1973). An effective heuristic algorithm for the traveling-salesman problem. *Operations Research, 21*(2), 498–516. https://doi.org/10.1287/opre.21.2.498",
        "",
        "Assessment brief: *AI for Search and Optimisation, UFCEL1-15-M, Practical Skill Assessment (2026)*, supplied course document.",
        "",
        "> This report is an evidence-based draft generated from the recorded experiment. Review it, verify the analysis, and rewrite/adapt it in your own words in line with the assessment's academic-integrity guidance.",
        "",
    ])
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], alignment=TA_CENTER, fontSize=20, leading=24, spaceAfter=12))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], spaceBefore=8, spaceAfter=5))
    styles.add(ParagraphStyle(name="CaptionSmall", parent=styles["BodyText"], fontSize=8, leading=10, alignment=TA_CENTER))
    story = [
        Paragraph("Stage Two: Genetic Algorithm and Local Search for the TSP", styles["CoverTitle"]),
        Paragraph(
            f"Experimental report · {len(runs) // (len(sizes) * 2)} matched runs per size · "
            f"{budget:,} evaluations per run · seeds {seed_start}–{seed_start + len(runs) // (len(sizes) * 2) - 1}",
            styles["BodyText"],
        ),
        Spacer(1, 12),
    ]
    for heading, paragraph in sections:
        story.append(Paragraph(heading, styles["Section"]))
        story.append(Paragraph(paragraph, styles["BodyText"]))
        story.append(Spacer(1, 5))

    table_data = [["Cities", "Method", "Best", "Mean", "SD", "Mean seconds"]]
    for row in summaries:
        table_data.append([
            row["size"], row["algorithm"], f"{float(row['best_distance']):.3f}",
            f"{float(row['mean_distance']):.3f}", f"{float(row['sd_distance']):.3f}",
            f"{float(row['mean_runtime_seconds']):.4f}",
        ])
    table = Table(table_data, repeatRows=1, colWidths=[0.6 * inch, 1.65 * inch, 0.72 * inch, 0.72 * inch, 0.62 * inch, 0.9 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9ca3af")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eff6ff")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([Spacer(1, 8), Paragraph("Table 1. Summary outcomes across independent runs.", styles["CaptionSmall"]), table])
    paired_data = [["Cities", "GA shorter", "Ties", "2-opt shorter", "Exact p"]]
    for size in sizes:
        ga = {int(row["run"]): float(row["distance"]) for row in runs
              if int(row["size"]) == size and row["algorithm"] == GA}
        local = {int(row["run"]): float(row["distance"]) for row in runs
                 if int(row["size"]) == size and row["algorithm"] == LOCAL}
        differences = [ga[run] - local[run] for run in sorted(ga)]
        paired_data.append([
            str(size),
            str(sum(value < -1e-12 for value in differences)),
            str(sum(abs(value) <= 1e-12 for value in differences)),
            str(sum(value > 1e-12 for value in differences)),
            f"{sign_test_p(differences):.3g}",
        ])
    paired_table = Table(paired_data, repeatRows=1, colWidths=[0.6 * inch, 1.0 * inch, 0.62 * inch, 1.0 * inch, 0.7 * inch])
    paired_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9ca3af")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eff6ff")]),
    ]))
    story.extend([
        Spacer(1, 9),
        Paragraph("Table 2. Matched-seed exact sign tests; ties are excluded from the test.", styles["CaptionSmall"]),
        paired_table,
    ])
    for size in sizes:
        story.extend([
            PageBreak(),
            Paragraph(f"Figure {sizes.index(size) + 1}. Convergence for {size} cities", styles["Section"]),
            Image(str(output / f"convergence_{size}_cities.png"), width=6.8 * inch, height=4.1 * inch, kind="proportional"),
            Paragraph("Mean best-so-far closed-tour distance over the shared candidate-evaluation budget. Shading indicates ±1 standard deviation across runs.", styles["CaptionSmall"]),
        ])
    figure_specs = [
        ("runtime_comparison", "Figure 6. Runtime distributions", "Each box summarizes the recorded runtime for one method and size; points are individual runs."),
        ("solution_quality", "Figure 7. Solution-quality distributions", "Closed-tour distance over independent runs; lower values indicate shorter routes."),
        ("scalability", "Figure 8. Scalability trends", "Mean route distance and runtime across problem sizes; error bars show ±1 standard deviation."),
    ]
    for stem, title, caption in figure_specs:
        story.extend([
            PageBreak(),
            Paragraph(title, styles["Section"]),
            Image(str(output / f"{stem}.png"), width=6.8 * inch, height=4.2 * inch, kind="proportional"),
            Paragraph(caption, styles["CaptionSmall"]),
        ])
    for index, size in enumerate(sizes, start=9):
        story.extend([
            PageBreak(),
            Paragraph(f"Figure {index}. Best routes for {size} cities", styles["Section"]),
            Image(str(output / f"best_routes_{size}_cities.png"), width=6.8 * inch, height=3.3 * inch, kind="proportional"),
            Paragraph("Best saved closed tour from each method; the green star is the start/finish city.", styles["CaptionSmall"]),
        ])
    story.extend([
        PageBreak(),
        Paragraph("References", styles["Section"]),
        Paragraph("Holland, J. H. (1975). <i>Adaptation in Natural and Artificial Systems</i>. University of Michigan Press.", styles["BodyText"]),
        Spacer(1, 5),
        Paragraph("Lin, S., &amp; Kernighan, B. W. (1973). An effective heuristic algorithm for the traveling-salesman problem. <i>Operations Research, 21</i>(2), 498–516. https://doi.org/10.1287/opre.21.2.498", styles["BodyText"]),
        Spacer(1, 5),
        Paragraph("Assessment brief: <i>AI for Search and Optimisation, UFCEL1-15-M, Practical Skill Assessment (2026)</i>, supplied course document.", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph("Academic-integrity note: This report is an evidence-based draft generated from the recorded experiment. Review, verify, and adapt it in your own words in line with the assessment guidance.", styles["Italic"]),
    ])
    pdf = SimpleDocTemplate(
        str(output / "stage2_report.pdf"),
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title="Stage Two TSP Experimental Report",
    )
    pdf.build(story)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).with_name("stage2_results"))
    parser.add_argument("--data", type=Path, default=Path(__file__).with_name("cities 2.csv"))
    args = parser.parse_args()
    output = args.input
    runs = read_csv(output / "runs.csv")
    summaries = read_csv(output / "summary.csv")
    routes = read_csv(output / "best_routes.csv")
    convergence = read_csv(output / "convergence.csv")
    sizes = sorted({int(row["size"]) for row in summaries})
    budgets = {int(row["evaluations"]) for row in runs}
    seeds = sorted({int(row["seed"]) for row in runs})
    if len(budgets) != 1 or not seeds:
        raise ValueError("Runs must contain one shared evaluation budget and at least one seed")
    draw_convergence(output, convergence, sizes, budgets.pop())
    draw_comparisons(output, runs, summaries, sizes)
    draw_best_routes(output, args.data, routes, sizes)
    write_report(output, summaries, runs, sizes, seeds[0], int(runs[0]["evaluations"]))
    print(f"Generated figures, report.md, and stage2_report.pdf in {output.resolve()}")


if __name__ == "__main__":
    main()
