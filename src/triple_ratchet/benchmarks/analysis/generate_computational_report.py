from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

INPUT = "csv-results/computational_benchmark_results.csv"
OUTPUT = Path("report")
OUTPUT.mkdir(exist_ok=True)
PQ_INTERVALS = [0,1 ,5 ,10 ,20]

df = pd.read_csv(INPUT)

# Convert units
df["Average Time (ms)"] = df["avg_time_seconds"] * 1000
df["Peak Memory (KB)"] = df["peak_memory_bytes"] / 1024

# Dissertation table
table = df[
    [
        "pq_interval",
        "Average Time (ms)",
        "cpu_utilisation_percent",
        "Peak Memory (KB)",
    ]
].copy()

table.columns = [
    "PQ Interval",
    "Average Time (ms)",
    "CPU Utilisation (%)",
    "Peak Memory (KB)",
]

table = table.round(
    {
        "Average Time (ms)": 3,
        "CPU Utilisation (%)": 2,
        "Peak Memory (KB)": 2,
    }
)

latex = table.to_latex(
    index=False,
    caption="Average computational benchmark results.",
    label="tab:computational-results",
    float_format="%.3f",
)

with open(OUTPUT / "computational_results.tex", "w") as f:
    f.write(latex)

# Execution time graph
plt.figure(figsize=(7,4))
plt.plot(
    table["PQ Interval"],
    table["Average Time (ms)"],
    marker="o",
    linewidth=2,
)
plt.xlabel("Post-Quantum Update Interval")
plt.ylabel("Average Execution Time (ms)")
plt.xticks(PQ_INTERVALS)
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTPUT / "computational_time.png", dpi=300)
plt.close()

# CPU graph
plt.figure(figsize=(7,4))
plt.plot(
    table["PQ Interval"],
    table["CPU Utilisation (%)"],
    marker="o",
    linewidth=2,
)
plt.xlabel("Post-Quantum Update Interval")
plt.ylabel("CPU Utilisation (%)")
plt.xticks(PQ_INTERVALS)
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTPUT / "computational_cpu.png", dpi=300)
plt.close()

# Memory graph
plt.figure(figsize=(7,4))
plt.plot(
    table["PQ Interval"],
    table["Peak Memory (KB)"],
    marker="o",
    linewidth=2,
)
plt.xlabel("Post-Quantum Update Interval")
plt.ylabel("Peak Memory (KB)")
plt.xticks(PQ_INTERVALS)
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTPUT / "computational_memory.png", dpi=300)
plt.close()

print(table)
print("\nFiles written to:", OUTPUT)