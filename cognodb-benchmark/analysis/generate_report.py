"""
Reads results/raw/<platform>.json for every platform and produces:
  - results/RESULTS.md            (all tables from section 5.2 of the assignment)
  - results/charts/*.png          (bar charts per workload category)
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


def fmt_stat(stat_dict, unit=""):
    if not stat_dict:
        return "N/A (failed)"
    if "error" in stat_dict and stat_dict.get("p50") is None:
        return "N/A (failed)"
    p50, p95 = stat_dict.get("p50"), stat_dict.get("p95")
    if p50 is None or p95 is None:
        return "N/A (failed)"
    return f"{p50:.1f}{unit} / {p95:.1f}{unit}"


def fmt_rate(value, suffix=""):
    if value is None:
        return "N/A (failed)"
    return f"{value:.1f}{suffix}"


def build_report(results: dict) -> str:
    platforms = sorted(results.keys())
    sections = ["# Benchmark Results\n"]

    rows = []
    for p in platforms:
        load = results[p].get("load", {})
        if not load:
            rows.append([p, "N/A", "N/A", "N/A"])
            continue
        rows.append([
            p,
            fmt_rate(load.get("nodes_per_sec")),
            fmt_rate(load.get("edges_per_sec")),
            f"{load['wall_clock_sec']:.1f}s" if load.get("wall_clock_sec") is not None else "N/A",
        ])
    sections.append("## Data Loading\n")
    sections.append(md_table(["Platform", "Nodes/sec", "Rels/sec", "Total load time"], rows))

    sections.append("\n\n## Traversals (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        t = results[p].get("traversals", {})
        rows.append([
            p,
            fmt_stat(t.get("1_hop")),
            fmt_stat(t.get("2_hop")),
            fmt_stat(t.get("3_hop")),
        ])
    sections.append(md_table(["Platform", "1-hop", "2-hop", "3-hop"], rows))

    sections.append("\n\n## Lookups (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        lk = results[p].get("lookups", {})
        if "error" in lk and "point_lookup" not in lk:
            rows.append([p, "N/A (failed)", "N/A (failed)"])
            continue
        rows.append([
            p,
            fmt_stat(lk.get("point_lookup")),
            fmt_stat(lk.get("filtered_lookup")),
        ])
    sections.append(md_table(["Platform", "Point lookup", "Filtered lookup"], rows))

    sections.append("\n\n## Aggregation (p50 / p95 latency, ms)\n")
    rows = []
    for p in platforms:
        a = results[p].get("aggregation", {})
        rows.append([p, fmt_stat(a)])
    sections.append(md_table(["Platform", "Count by label"], rows))

    sections.append("\n\n## Mixed Read/Write Throughput\n")
    rows = []
    for p in platforms:
        for mw in results[p].get("mixed_workload", []):
            if "error" in mw:
                rows.append([p, mw.get("concurrency", "?"), "N/A (failed)", "N/A (failed)", "N/A (failed)"])
                continue
            rows.append([
                p, mw["concurrency"], fmt_rate(mw.get("queries_per_sec")),
                fmt_stat(mw.get("read_latency")),
                fmt_stat(mw.get("write_latency")),
            ])
    sections.append(md_table(
        ["Platform", "Concurrency", "Queries/sec", "Read p50/p95 (ms)", "Write p50/p95 (ms)"], rows
    ))

    sections.append("\n\n## Footprint\n")
    rows = []
    for p in platforms:
        fp = results[p].get("footprint", {})
        rows.append([p, json.dumps(fp)])
    sections.append(md_table(["Platform", "Footprint data"], rows))

    sections.append("\n\n## Errors Encountered (raw, for methodology/caveats section)\n")
    for p in platforms:
        errs = results[p].get("errors", [])
        if errs:
            sections.append(f"\n**{p}:**")
            for e in errs:
                sections.append(f"- {e}")

    return "\n".join(sections)


def safe_p95(stat_dict):
    if not stat_dict or stat_dict.get("p95") is None:
        return None
    return stat_dict["p95"]


def build_charts(results: dict, out_dir="results/charts"):
    os.makedirs(out_dir, exist_ok=True)
    platforms = sorted(results.keys())

    fig, ax = plt.subplots()
    x = range(len(platforms))
    width = 0.25
    for i, hop in enumerate(["1_hop", "2_hop", "3_hop"]):
        vals = []
        for p in platforms:
            v = safe_p95(results[p].get("traversals", {}).get(hop))
            vals.append(v if v is not None else 0)
        ax.bar([xi + i * width for xi in x], vals, width, label=hop)
    ax.set_xticks([xi + width for xi in x])
    ax.set_xticklabels(platforms, rotation=20)
    ax.set_ylabel("p95 latency (ms)")
    ax.set_title("Traversal p95 latency by hop depth (0 = failed/no data)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{out_dir}/traversal_p95.png")
    plt.close(fig)

    fig, ax = plt.subplots()
    for p in platforms:
        concs, qps = [], []
        for m in results[p].get("mixed_workload", []):
            if "error" not in m and m.get("queries_per_sec") is not None:
                concs.append(m["concurrency"])
                qps.append(m["queries_per_sec"])
        if concs:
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