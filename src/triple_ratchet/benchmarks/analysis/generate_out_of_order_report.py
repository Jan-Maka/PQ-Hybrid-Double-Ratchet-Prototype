from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


INPUT = "csv-results/network_out_of_order_results.csv"

OUTPUT = Path("report")
OUTPUT.mkdir(exist_ok=True)

REORDER_WINDOWS = [1, 2, 5, 10, 20, 50]


def generate_report(file):
    df = pd.read_csv(file)

    df = df.sort_values(
        ["pq_interval", "reorder_window"]
    ).reset_index(drop=True)

    # Convert rates to percentages.
    df["Delivery Rate (%)"] = (
        df["avg_delivery_rate"] * 100
    )

    df["Decrypt Success (%)"] = (
        df["avg_decrypt_success_rate"] * 100
    )

    # Dissertation table.
    table = df[
        [
            "pq_interval",
            "reorder_window",
            "avg_out_of_order_messages",
            "avg_max_reorder_distance",
            "avg_max_skipped_keys_stored",
            "Delivery Rate (%)",
            "Decrypt Success (%)",
        ]
    ].copy()

    table.columns = [
        "PQ Interval",
        "Reorder Window",
        "Out-of-Order Messages",
        "Maximum Reorder Distance",
        "Maximum Skipped Keys",
        "Delivery Rate (\\%)",
        "Decrypt Success (\\%)",
    ]

    table = table.round(
        {
            "Out-of-Order Messages": 2,
            "Maximum Reorder Distance": 2,
            "Maximum Skipped Keys": 2,
            "Delivery Rate (\\%)": 2,
            "Decrypt Success (\\%)": 2,
        }
    )

    latex = table.to_latex(
        index=False,
        caption=(
            "Out-of-order delivery results across reorder-window "
            "sizes and post-quantum update configurations."
        ),
        label="tab:out-of-order-results",
        float_format="%.2f",
        escape=False,
    )

    with open(
        OUTPUT / "out_of_order_results.tex",
        "w",
        encoding="utf-8",
    ) as output_file:
        output_file.write(latex)

    plot_decrypt_success(df)
    plot_skipped_keys(df)
    plot_out_of_order_messages(df)

    print("\nOut-of-order results:\n")
    print(table.to_string(index=False))

    print("\nFiles written to:", OUTPUT)


def plot_decrypt_success(df):
    plt.figure(figsize=(7, 4))

    for pq_interval in sorted(df["pq_interval"].unique()):
        results = df[
            df["pq_interval"] == pq_interval
        ]

        plt.plot(
            results["reorder_window"],
            results["Decrypt Success (%)"],
            marker="o",
            linewidth=2,
            label=f"PQ interval {pq_interval}",
        )

    plt.xlabel("Reorder Window Size")
    plt.ylabel("Decryption Success Rate (%)")
    plt.xticks(REORDER_WINDOWS)
    plt.ylim(0, 105)
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig(
        OUTPUT / "out_of_order_decrypt_success.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.savefig(
        OUTPUT / "out_of_order_decrypt_success.pdf",
        bbox_inches="tight",
    )
    plt.close()


def plot_skipped_keys(df):
    plt.figure(figsize=(7, 4))

    for pq_interval in sorted(df["pq_interval"].unique()):
        results = df[
            df["pq_interval"] == pq_interval
        ]

        plt.plot(
            results["reorder_window"],
            results["avg_max_skipped_keys_stored"],
            marker="o",
            linewidth=2,
            label=f"PQ interval {pq_interval}",
        )

    plt.xlabel("Reorder Window Size")
    plt.ylabel("Maximum Skipped Message Keys Stored")
    plt.xticks(REORDER_WINDOWS)
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig(
        OUTPUT / "out_of_order_skipped_keys.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.savefig(
        OUTPUT / "out_of_order_skipped_keys.pdf",
        bbox_inches="tight",
    )
    plt.close()


def plot_out_of_order_messages(df):
    plt.figure(figsize=(7, 4))

    for pq_interval in sorted(df["pq_interval"].unique()):
        results = df[
            df["pq_interval"] == pq_interval
        ]

        plt.plot(
            results["reorder_window"],
            results["avg_out_of_order_messages"],
            marker="o",
            linewidth=2,
            label=f"PQ interval {pq_interval}",
        )

    plt.xlabel("Reorder Window Size")
    plt.ylabel("Average Out-of-Order Messages")
    plt.xticks(REORDER_WINDOWS)
    plt.grid(True)
    plt.legend()

    plt.tight_layout()
    plt.savefig(
        OUTPUT / "out_of_order_messages.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.savefig(
        OUTPUT / "out_of_order_messages.pdf",
        bbox_inches="tight",
    )
    plt.close()


generate_report(INPUT)