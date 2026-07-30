from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


OUTPUT = Path("report")
OUTPUT.mkdir(exist_ok=True)

PQ_INTERVALS = [0, 1, 5, 10, 20]

PROFILE_LABELS = {
    "baseline": "Baseline",
    "packet_loss": "5% Packet Loss",
    "jitter": "0–20 ms Jitter",
    "combined": "5% Loss + Jitter",
}


def load_results(file):
    df = pd.read_csv(file)

    df = df.sort_values(
        ["pq_interval", "network_profile"]
    ).reset_index(drop=True)

    df["Exchange Success (%)"] = (
        df["avg_exchange_success_rate"] * 100
    )

    df["Decrypt Success (%)"] = (
        df["avg_decrypt_success_rate"] * 100
    )

    df["Network Profile"] = df["network_profile"].map(
        PROFILE_LABELS
    )

    return df


def create_comparison_table(original, reliable):
    original_columns = [
        "pq_interval",
        "network_profile",
        "Exchange Success (%)",
        "Decrypt Success (%)",
        "avg_decrypt_failures",
    ]

    reliable_columns = [
        "pq_interval",
        "network_profile",
        "Exchange Success (%)",
        "Decrypt Success (%)",
        "avg_decrypt_failures",
        "avg_ratchet_update_retransmissions",
    ]

    original_results = original[
        original_columns
    ].copy()

    reliable_results = reliable[
        reliable_columns
    ].copy()

    comparison = original_results.merge(
        reliable_results,
        on=[
            "pq_interval",
            "network_profile",
        ],
        suffixes=(
            "_original",
            "_reliable",
        ),
    )

    comparison["Network Profile"] = comparison[
        "network_profile"
    ].map(PROFILE_LABELS)

    comparison["Exchange Improvement (pp)"] = (
        comparison[
            "Exchange Success (%)_reliable"
        ]
        - comparison[
            "Exchange Success (%)_original"
        ]
    )

    comparison["Decrypt Improvement (pp)"] = (
        comparison[
            "Decrypt Success (%)_reliable"
        ]
        - comparison[
            "Decrypt Success (%)_original"
        ]
    )

    table = comparison[
        [
            "pq_interval",
            "Network Profile",
            "Exchange Success (%)_original",
            "Exchange Success (%)_reliable",
            "Exchange Improvement (pp)",
            "Decrypt Success (%)_original",
            "Decrypt Success (%)_reliable",
            "Decrypt Improvement (pp)",
            "avg_decrypt_failures_original",
            "avg_decrypt_failures_reliable",
            "avg_ratchet_update_retransmissions",
        ]
    ].copy()

    table.columns = [
        "PQ Interval",
        "Network Profile",
        "Original Exchange (\\%)",
        "Reliable Exchange (\\%)",
        "Exchange Change (pp)",
        "Original Decrypt (\\%)",
        "Reliable Decrypt (\\%)",
        "Decrypt Change (pp)",
        "Original Failures",
        "Reliable Failures",
        "Retransmissions",
    ]

    return table.round(
        {
            "Original Exchange (\\%)": 2,
            "Reliable Exchange (\\%)": 2,
            "Exchange Change (pp)": 2,
            "Original Decrypt (\\%)": 2,
            "Reliable Decrypt (\\%)": 2,
            "Decrypt Change (pp)": 2,
            "Original Failures": 2,
            "Reliable Failures": 2,
            "Retransmissions": 2,
        }
    )


def export_table(
    table,
    output_name,
    caption,
    label,
):
    latex = table.to_latex(
        index=False,
        caption=caption,
        label=label,
        float_format="%.2f",
        escape=False,
    )

    with open(
        OUTPUT / f"{output_name}.tex",
        "w",
        encoding="utf-8",
    ) as file:
        file.write(latex)


def plot_exchange_success(
    df,
    output_name,
    title,
):
    plt.figure(figsize=(8, 5))

    for profile in PROFILE_LABELS:
        profile_results = df[
            df["network_profile"] == profile
        ]

        plt.plot(
            profile_results["pq_interval"],
            profile_results[
                "Exchange Success (%)"
            ],
            marker="o",
            linewidth=2,
            label=PROFILE_LABELS[profile],
        )

    plt.xlabel(
        "Post-Quantum Update Interval"
    )
    plt.ylabel(
        "Exchange Success Rate (%)"
    )
    plt.xticks(PQ_INTERVALS)
    plt.ylim(0, 105)
    plt.grid(True)
    plt.legend()
    plt.title(title)

    plt.tight_layout()

    plt.savefig(
        OUTPUT / f"{output_name}.png",
        dpi=300,
    )

    plt.savefig(
        OUTPUT / f"{output_name}.pdf",
    )

    plt.close()


def plot_comparison(
    original,
    reliable,
):
    profiles = [
        "packet_loss",
        "combined",
    ]

    plt.figure(figsize=(8, 5))

    for profile in profiles:
        original_profile = original[
            original["network_profile"]
            == profile
        ]

        reliable_profile = reliable[
            reliable["network_profile"]
            == profile
        ]

        profile_name = PROFILE_LABELS[
            profile
        ]

        plt.plot(
            original_profile["pq_interval"],
            original_profile[
                "Exchange Success (%)"
            ],
            marker="o",
            linewidth=2,
            linestyle="--",
            label=(
                f"Original – {profile_name}"
            ),
        )

        plt.plot(
            reliable_profile["pq_interval"],
            reliable_profile[
                "Exchange Success (%)"
            ],
            marker="s",
            linewidth=2,
            label=(
                f"Reliable – {profile_name}"
            ),
        )

    plt.xlabel(
        "Post-Quantum Update Interval"
    )
    plt.ylabel(
        "Exchange Success Rate (%)"
    )
    plt.xticks(PQ_INTERVALS)
    plt.ylim(0, 105)
    plt.grid(True)
    plt.legend()

    plt.tight_layout()

    plt.savefig(
        OUTPUT / "resilience_comparison.png",
        dpi=300,
    )

    plt.savefig(
        OUTPUT / "resilience_comparison.pdf",
    )

    plt.close()


def plot_retransmissions(reliable):
    plt.figure(figsize=(8, 5))

    for profile in [
        "packet_loss",
        "combined",
    ]:
        profile_results = reliable[
            reliable["network_profile"]
            == profile
        ]

        plt.plot(
            profile_results["pq_interval"],
            profile_results[
                "avg_ratchet_update_retransmissions"
            ],
            marker="o",
            linewidth=2,
            label=PROFILE_LABELS[profile],
        )

    plt.xlabel(
        "Post-Quantum Update Interval"
    )
    plt.ylabel(
        "Average Ratchet Update Retransmissions"
    )
    plt.xticks(PQ_INTERVALS)
    plt.grid(True)
    plt.legend()

    plt.tight_layout()

    plt.savefig(
        OUTPUT / "reliable_retransmissions.png",
        dpi=300,
    )

    plt.savefig(
        OUTPUT / "reliable_retransmissions.pdf",
    )

    plt.close()


def main():
    original = load_results(
        (
            "csv-results/"
            "network_resilience_results.csv"
        )
    )

    reliable = load_results(
        (
            "csv-results/"
            "network_reliable_resilience_results.csv"
        )
    )

    comparison_table = (
        create_comparison_table(
            original,
            reliable,
        )
    )

    export_table(
        comparison_table,
        "network_resilience_comparison",
        (
            "Comparison of network resilience "
            "results for the original and reliable "
            "transport implementations."
        ),
        "tab:network-resilience-comparison",
    )

    plot_exchange_success(
        original,
        "original_exchange_success",
        "Original Transport",
    )

    plot_exchange_success(
        reliable,
        "reliable_exchange_success",
        "Reliable Transport",
    )

    plot_comparison(
        original,
        reliable,
    )

    plot_retransmissions(
        reliable,
    )

    print(
        "\nOriginal and reliable transport "
        "comparison:\n"
    )

    print(
        comparison_table.to_string(
            index=False
        )
    )

    print(
        "\nFiles written to:",
        OUTPUT,
    )


if __name__ == "__main__":
    main()