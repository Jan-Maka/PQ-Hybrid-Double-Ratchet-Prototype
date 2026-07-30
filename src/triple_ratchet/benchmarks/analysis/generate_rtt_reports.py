from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


NORMAL_INPUT = "csv-results/rtt_benchmark_results.csv"
RELIABLE_INPUT = "csv-results/reliable_rtt_benchmark_results.csv"

OUTPUT = Path("report")
OUTPUT.mkdir(exist_ok=True)


def generate_report(normal_file, reliable_file):
    normal_df = load_rtt_results(
        normal_file,
        implementation="Normal",
    )

    reliable_df = load_rtt_results(
        reliable_file,
        implementation="Reliable",
    )

    validate_intervals(normal_df, reliable_df)

    combined_df = pd.concat(
        [normal_df, reliable_df],
        ignore_index=True,
    )

    create_latex_table(combined_df)

    plot_rtt_comparison(
        normal_df=normal_df,
        reliable_df=reliable_df,
    )

    print("\nNormal RTT results:")
    print(normal_df.to_string(index=False))

    print("\nReliable RTT results:")
    print(reliable_df.to_string(index=False))

    print("\nFiles written to:", OUTPUT)


def load_rtt_results(file, implementation):
    df = pd.read_csv(file)

    required_columns = {
        "pq_interval",
        "avg_mean_rtt_ms",
        "avg_median_rtt_ms",
        "avg_min_rtt_ms",
        "avg_max_rtt_ms",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{file} is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    df = df.sort_values("pq_interval").reset_index(drop=True)

    df["Implementation"] = implementation

    return df


def validate_intervals(normal_df, reliable_df):
    normal_intervals = set(normal_df["pq_interval"])
    reliable_intervals = set(reliable_df["pq_interval"])

    if normal_intervals != reliable_intervals:
        raise ValueError(
            "The normal and reliable CSV files do not contain "
            "the same PQ intervals.\n"
            f"Normal intervals: {sorted(normal_intervals)}\n"
            f"Reliable intervals: {sorted(reliable_intervals)}"
        )


def create_latex_table(df):
    table = df[
        [
            "Implementation",
            "pq_interval",
            "avg_mean_rtt_ms",
            "avg_median_rtt_ms",
            "avg_min_rtt_ms",
            "avg_max_rtt_ms",
        ]
    ].copy()

    table.columns = [
        "Implementation",
        "PQ Interval",
        "Mean RTT (ms)",
        "Median RTT (ms)",
        "Minimum RTT (ms)",
        "Maximum RTT (ms)",
    ]

    table = table.round(
        {
            "Mean RTT (ms)": 3,
            "Median RTT (ms)": 3,
            "Minimum RTT (ms)": 3,
            "Maximum RTT (ms)": 3,
        }
    )

    latex = table.to_latex(
        index=False,
        caption=(
            "Round-trip-time comparison between the normal and "
            "reliable transport implementations."
        ),
        label="tab:rtt-transport-comparison",
        float_format="%.3f",
        escape=False,
    )

    output_file = OUTPUT / "rtt_transport_comparison.tex"

    output_file.write_text(
        latex,
        encoding="utf-8",
    )


def plot_rtt_comparison(normal_df, reliable_df):
    pq_intervals = sorted(
        set(normal_df["pq_interval"])
        | set(reliable_df["pq_interval"])
    )

    plt.figure(figsize=(8, 5))

    plt.plot(
        normal_df["pq_interval"],
        normal_df["avg_mean_rtt_ms"],
        marker="o",
        linewidth=2,
        label="Normal transport",
    )

    plt.plot(
        reliable_df["pq_interval"],
        reliable_df["avg_mean_rtt_ms"],
        marker="s",
        linewidth=2,
        label="Reliable transport",
    )

    plt.xlabel("Post-Quantum Update Interval")
    plt.ylabel("Average RTT (ms)")

    plt.xticks(pq_intervals)

    plt.grid(
        axis="both",
        alpha=0.3,
    )

    plt.legend()
    plt.tight_layout()

    plt.savefig(
        OUTPUT / "rtt_transport_comparison.png",
        dpi=300,
        bbox_inches="tight",
    )

    plt.savefig(
        OUTPUT / "rtt_transport_comparison.pdf",
        bbox_inches="tight",
    )

    plt.close()


generate_report(
    NORMAL_INPUT,
    RELIABLE_INPUT,
)