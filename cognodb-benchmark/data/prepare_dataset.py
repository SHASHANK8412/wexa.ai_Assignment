"""
Normalizes a raw graph dataset into two standard CSVs so every platform
loader consumes IDENTICAL data:

    data/prepared/nodes.csv   -> columns: id,label
    data/prepared/edges.csv   -> columns: src,dst,type

Usage examples
--------------
# Option A: use a real public dataset (recommended for the actual submission)
#   Download e.g. SNAP soc-Pokec (https://snap.stanford.edu/data/soc-Pokec.html)
#   or a movie/actor graph, then point --edges-file at the raw edge list and
#   adapt `load_raw_edges()` below to that file's format.
python prepare_dataset.py --source snap --input raw/soc-pokec-relationships.txt \
    --sample-edges 300000

# Option B: generate a synthetic scale-free graph for pipeline testing only
# (NOT a substitute for the real dataset in your final submission)
python prepare_dataset.py --source synthetic --sample-edges 150000
"""
import argparse
import csv
import os
import random


def generate_synthetic(n_edges: int, seed: int = 42):
    """Barabasi-Albert-style preferential attachment graph, fast & dependency-free.
    Good enough to exercise the whole pipeline before you have the real dataset."""
    random.seed(seed)
    edges = []
    # start with a small seed clique
    nodes = list(range(5))
    degree = {n: 1 for n in nodes}
    next_id = 5

    while len(edges) < n_edges:
        # preferential attachment: pick target weighted by current degree
        targets = random.choices(nodes, weights=[degree[n] for n in nodes], k=1)
        src = next_id
        dst = targets[0]
        edges.append((src, dst, "CONNECTED_TO"))
        degree[dst] = degree.get(dst, 0) + 1
        degree[src] = degree.get(src, 0) + 1
        nodes.append(src)
        next_id += 1

    node_ids = sorted(set([e[0] for e in edges] + [e[1] for e in edges]))
    nodes_out = [(nid, "Person") for nid in node_ids]
    return nodes_out, edges


def load_raw_snap(path: str, sample_edges: int):
    """Parse a SNAP-format edge list (whitespace-separated 'src dst' per line,
    '#' comment lines skipped) and optionally subsample to `sample_edges`."""
    edges = []
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            src, dst = parts[0], parts[1]
            edges.append((src, dst, "CONNECTED_TO"))

    if sample_edges and len(edges) > sample_edges:
        random.seed(42)
        edges = random.sample(edges, sample_edges)

    node_ids = sorted(set([e[0] for e in edges] + [e[1] for e in edges]))
    nodes_out = [(nid, "Person") for nid in node_ids]
    return nodes_out, edges


def write_csvs(nodes, edges, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    nodes_path = os.path.join(out_dir, "nodes.csv")
    edges_path = os.path.join(out_dir, "edges.csv")

    with open(nodes_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "label"])
        w.writerows(nodes)

    with open(edges_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["src", "dst", "type"])
        w.writerows(edges)

    print(f"Wrote {len(nodes)} nodes -> {nodes_path}")
    print(f"Wrote {len(edges)} edges -> {edges_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["snap", "synthetic"], required=True)
    ap.add_argument("--input", help="Path to raw dataset file (required for --source snap)")
    ap.add_argument("--sample-edges", type=int, default=200_000)
    ap.add_argument("--out-dir", default="data/prepared")
    args = ap.parse_args()

    if args.source == "snap":
        if not args.input:
            raise SystemExit("--input is required when --source snap")
        nodes, edges = load_raw_snap(args.input, args.sample_edges)
    else:
        nodes, edges = generate_synthetic(args.sample_edges)

    write_csvs(nodes, edges, args.out_dir)
