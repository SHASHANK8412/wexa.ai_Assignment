"""
Reads results/raw/<platform>.json for every platform and produces:
  - results/RESULTS.md            (all tables from section 5.2 of the assignment)
  - results/charts/*.png          (bar charts per workload category)

Run this after harness/run_all.py --platform all has produced all JSON files.

Usage:
    python -m analysis.generate_report
"""
import glob
import json
import os

import matplotlib.pyplot as plt


def load_all_results():
    results = {}
    for path in glob.glob("results/raw/*.json"):
        with open(path) as f:
            data = json.load(f)
            results[data["platform"]] = data
    return results


def md_table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def build_report(results: dict) -> str:
    platforms = sorted(results.keys())
    sections = ["# Benchmark Results\n"]

    # --- Ingest throughput ---
    rows = []
    for p in platforms:
        load = results[p]["load"]
        rows.append([
            p, f"{load['nodes_per_sec']:.0f}", f"{load['edges_per_sec']:.0f}",
            f"{load['wall_clock_sec']:.1f}s",
        ])
    sections.append("## Data Loading\n")
    sections.append(md_table(["Platform", "Nodes/sec", "Rels/sec", "Total load time"], rows))

    # --- Traversals ---
    sections.append("\n\n## Traversals (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        t = results[p]["traversals"]
        rows.append([
            p,
            f"{t['1_hop']['p50']:.1f} / {t['1_hop']['p95']:.1f}",
            f"{t['2_hop']['p50']:.1f} / {t['2_hop']['p95']:.1f}",
            f"{t['3_hop']['p50']:.1f} / {t['3_hop']['p95']:.1f}",
        ])
    sections.append(md_table(["Platform", "1-hop", "2-hop", "3-hop"], rows))

    # --- Lookups ---
    sections.append("\n\n## Lookups (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        lk = results[p]["lookups"]
        pl, fl = lk["point_lookup"], lk["filtered_lookup"]
        rows.append([
            p, f"{pl['p50']:.1f} / {pl['p95']:.1f}", f"{fl['p50']:.1f} / {fl['p95']:.1f}",
        ])
    sections.append(md_table(["Platform", "Point lookup", "Filtered lookup"], rows))

    # --- Aggregation ---
    sections.append("\n\n## Aggregation (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        a = results[p]["aggregation"]
        rows.append([p, f"{a['p50']:.1f} / {a['p95']:.1f}"])
    sections.append(md_table(["Platform", "Count by label"], rows))

    # --- Mixed workload ---
    sections.append("\n\n## Mixed Read/Write Throughput\n")
    rows = []
    for p in platforms:
        for mw in results[p]["mixed_workload"]:
            rows.append([
                p, mw["concurrency"], f"{mw['queries_per_sec']:.1f}",
                f"{mw['read_latency']['p50']:.1f} / {mw['read_latency']['p95']:.1f}",
                f"{mw['write_latency']['p50']:.1f} / {mw['write_latency']['p95']:.1f}",
            ])
    sections.append(md_table(
        ["Platform", "Concurrency", "Queries/sec", "Read p50/p95 (ms)", "Write p50/p95 (ms)"], rows
    ))

    # --- Footprint ---
    sections.append("\n\n## Footprint\n")
    rows = []
    for p in platforms:
        fp = results[p]["footprint"]
        rows.append([p, json.dumps(fp)])
    sections.append(md_table(["Platform", "Footprint data"], rows))

    return "\n".join(sections)


def build_charts(results: dict, out_dir="results/charts"):
    os.makedirs(out_dir, exist_ok=True)
    platforms = sorted(results.keys())

    # traversal p95 comparison
    fig, ax = plt.subplots()
    x = range(len(platforms))
    width = 0.25
    for i, hop in enumerate(["1_hop", "2_hop", "3_hop"]):
        vals = [results[p]["traversals"][hop]["p95"] for p in platforms]
        ax.bar([xi + i * width for xi in x], vals, width, label=hop)
    ax.set_xticks([xi + width for xi in x])
    ax.set_xticklabels(platforms, rotation=20)
    ax.set_ylabel("p95 latency (ms)")
    ax.set_title("Traversal p95 latency by hop depth")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{out_dir}/traversal_p95.png")
    plt.close(fig)

    # mixed workload throughput vs concurrency
    fig, ax = plt.subplots()
    for p in platforms:
        concs = [m["concurrency"] for m in results[p]["mixed_workload"]]
        qps = [m["queries_per_sec"] for m in results[p]["mixed_workload"]]
        ax.plot(concs, qps, marker="o", label=p)
    ax.set_xlabel("Concurrency (clients)")
    ax.set_ylabel("Queries/sec")
    ax.set_title("Mixed workload throughput vs. concurrency")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{out_dir}/mixed_throughput.png")
    plt.close(fig)

    print(f"Charts written to {out_dir}/")


if __name__ == "__main__":
    results = load_all_results()
    if not results:
        raise SystemExit("No results found in results/raw/. Run harness/run_all.py first.")

    report = build_report(results)
    os.makedirs("results", exist_ok=True)
    with open("results/RESULTS.md", "w") as f:
        f.write(report)
    print("Wrote results/RESULTS.md")

    build_charts(results)
