"""Draw the result figures for the paper from a finished evaluation report.

Run after scripts/evaluate_all.py:
    uv run python scripts/plot_results.py                                     # validation
    uv run python scripts/plot_results.py --report results/metrics_test.json  # final test

Figures in results/figures/, prefixed with the split:
  *_systems.png        refuse-F1 with 95% CI, and false refusals, for all six systems
  *_risk_coverage.png  share of accepted questions that should have been refused
  *_languages.png      refuse-F1 with 95% CI for Bosnian and English (RQ3)
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
NAMES = {
    "b0": "B0 always answer",
    "b1_bm25": "B1 BM25 + threshold",
    "b1b_e5": "B1b e5 + threshold",
    "b2": "B2 prompted LLM",
    "m_zs": "M-zs (SQuAD only)",
    "m": "M (main method)",
}
# One fixed color per system; the order was checked for color-blind readers.
CURVE_COLORS = {"m": "#257de0", "b1_bm25": "#f47230", "b1b_e5": "#00b894", "m_zs": "#f2a600"}
CURVE_STYLES = {"m": "-", "b1_bm25": "--", "b1b_e5": "-.", "m_zs": ":"}
LANGUAGES = {"bs": ("Bosnian", "#257de0", "o", 0.14), "en": ("English", "#f47230", "s", -0.14)}
INK, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def curve(stats):
    """Coverage and risk lists; the point with zero coverage has no defined risk."""
    points = [point for point in stats["risk_coverage"] if point["risk"] is not None]
    return [point["coverage"] for point in points], [point["risk"] for point in points]


def style(ax, grid="x"):
    """Light grid in one direction and no box around the plot."""
    ax.grid(axis=grid, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=MUTED, length=0)


def interval(ax, stats, y, color, marker="o", label=None):
    """A dot for refuse-F1 and a line for its 95% bootstrap interval."""
    low, high = stats["refuse_f1_ci95"]
    ax.plot([low, high], [y, y], color=color, linewidth=2, solid_capstyle="round")
    ax.plot(stats["f1"], y, marker=marker, color=color, markersize=8,
            markeredgecolor="white", markeredgewidth=1, linestyle="none", label=label)


def plot_systems(systems, path):
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True, width_ratios=[3, 2])
    for y, name in enumerate(NAMES):
        stats = systems[name]["overall"]
        interval(left, stats, y, CURVE_COLORS["m"])
        left.text(1.03, y, f"{stats['f1']:.2f}", va="center", color=INK)
        rate = stats["false_refusal_rate"]
        right.barh(y, rate, height=0.45, color=CURVE_COLORS["m"])
        right.text(rate + 0.02, y, f"{rate:.2f}", va="center", color=INK)
    left.set_yticks(range(len(NAMES)), NAMES.values(), color=INK)
    left.set_xlim(-0.03, 1.12)
    right.set_xlim(0, 1)
    left.set_xlabel("Refuse-F1 with 95% CI (higher is better)", color=INK)
    right.set_xlabel("False refusal rate (lower is better)", color=INK)
    for ax in (left, right):
        style(ax)
    save(fig, path)


def plot_risk_coverage(systems, path):
    fig, ax = plt.subplots(figsize=(7, 4.3))
    for name, color in CURVE_COLORS.items():
        coverage, risk = curve(systems[name]["overall"])
        ax.plot(coverage, risk, color=color, linestyle=CURVE_STYLES[name], linewidth=2, label=NAMES[name])
    ax.set_xlim(0, 1.01)
    ax.set_ylim(0, None)
    ax.set_xlabel("Coverage (share of questions answered)", color=INK)
    ax.set_ylabel("Risk (share of answers that should be refusals)", color=INK)
    ax.legend(frameon=False, loc="lower right")
    style(ax, "y")
    save(fig, path)


def plot_languages(systems, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    for lang, (label, color, marker, offset) in LANGUAGES.items():
        for y, name in enumerate(NAMES):
            interval(ax, systems[name]["by_language"][lang], y + offset, color, marker,
                     label=label if y == 0 else None)
    ax.set_yticks(range(len(NAMES)), NAMES.values(), color=INK)
    ax.set_xlim(-0.03, 1.03)
    ax.set_xlabel("Refuse-F1 with 95% CI (higher is better)", color=INK)
    ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2)
    style(ax)
    save(fig, path)


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"  saved {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--report", type=Path, default=ROOT / "results/metrics_val.json")
    parser.add_argument("--out", type=Path, default=ROOT / "results/figures")
    args = parser.parse_args()

    report = json.loads(args.report.read_text(encoding="utf-8"))
    systems = report["systems"]
    missing = sorted(set(NAMES) - set(systems))
    if missing:
        raise SystemExit(f"{args.report}: missing systems {missing}")

    prefix = "test" if report["dataset"] == "test" else "val"
    args.out.mkdir(parents=True, exist_ok=True)
    plot_systems(systems, args.out / f"{prefix}_systems.png")
    plot_risk_coverage(systems, args.out / f"{prefix}_risk_coverage.png")
    plot_languages(systems, args.out / f"{prefix}_languages.png")


if __name__ == "__main__":
    main()
