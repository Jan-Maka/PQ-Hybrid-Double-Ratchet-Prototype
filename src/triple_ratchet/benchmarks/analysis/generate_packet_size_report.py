from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

INPUT = "csv-results/packet_size_benchmark_results.csv"
OUTPUT = Path("report")
OUTPUT.mkdir(exist_ok=True)

df = pd.read_csv(INPUT)


table = df[
    [
        "pq_interval",
        "packet_size_avg",
        "header_size_avg",
        "ciphertext_size_avg",
        "pq_packet_size_avg",
        "non_pq_packet_size_avg",
    ]
].copy()

table.columns = [
    "PQ Interval",
    "Average Packet (B)",
    "Average Header (B)",
    "Average Ciphertext (B)",
    "PQ Packet (B)",
    "Non-PQ Packet (B)",
]

table.loc[
    df["pq_packets"].eq(0),
    "PQ Packet (B)",
] = pd.NA

table.loc[
    df["non_pq_packets"].eq(0),
    "Non-PQ Packet (B)",
] = pd.NA

table.round(2)

latex = table.to_latex(
    index=False,
    caption=(
        "Average packet, header, and ciphertext sizes across"
        "post-quantum update intervals"
    ),
    label="tab:packet-size-results",
    float_format="%.2f",
    na_rep="--",
    escape=True,
    position="htbp",
)

with open(OUTPUT / "packet_size_results.tex", "w") as f:
    f.write(latex)


figure, axis = plt.subplots(figsize=(7, 4.5))

axis.plot(
    df["pq_interval"],
    df["packet_size_avg"],
    marker="o",
    linewidth=2,
)

axis.set_xlabel("Post-Quantum Update Interval")
axis.set_ylabel("Average Packet Size (bytes)")
axis.set_xticks(df["pq_interval"])
axis.grid(True, alpha=0.3)

figure.tight_layout()
figure.savefig(OUTPUT / "packet_size_results.pdf",
               bbox_inches="tight",)
figure.savefig(OUTPUT / "packet_size_results.png",
               dpi=300,
               bbox_inches="tight",)
plt.close(figure)

comparison = df.copy()
comparison.loc[
    comparison["pq_packets"].eq(0),
    "pq_packet_size_avg",
] = pd.NA

figure, axis = plt.subplots(figsize=(7, 4.5))
axis.plot(
    comparison["pq_interval"],
    comparison["pq_packet_size_avg"],
    marker="o",
    linewidth=2,
    label="Packets containing a PQ update",
)

axis.plot(
    comparison["pq_interval"],
    comparison["non_pq_packet_size_avg"],
    marker="s",
    linewidth=2,
    label="Packets without a PQ update",
)

axis.set_xlabel("Post-Quantum Update Interval")
axis.set_ylabel("Average Packet Size (bytes)")
axis.set_xticks(df["pq_interval"])
axis.grid(True, alpha=0.3)
axis.legend()

figure.tight_layout()
figure.savefig(OUTPUT / "pq_non_pq_packet_comparison.pdf",
               bbox_inches="tight",)
figure.savefig(OUTPUT / "pq_non_pq_packet_comparison.png",
               dpi=300,
               bbox_inches="tight",)
plt.close(figure)

print(table)
print("\nFiles written to:", OUTPUT)