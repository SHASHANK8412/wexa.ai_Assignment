"""
Each function runs a workload against a GraphPlatform and returns raw latency
samples in milliseconds. The harness computes p50/p95 from these - workloads
never compute stats themselves, so raw samples stay available for re-analysis.
"""
import concurrent.futures
import random
import time
from typing import List

from loaders.base import GraphPlatform


def _timed(fn, *args, **kwargs) -> float:
    start = time.perf_counter()
    fn(*args, **kwargs)
    return (time.perf_counter() - start) * 1000.0  # ms


def run_traversal_workload(platform: GraphPlatform, hops: int, iterations: int) -> List[float]:
    start_ids = platform.sample_node_ids(iterations)
    samples = []
    for node_id in start_ids:
        samples.append(_timed(platform.traverse_n_hop, node_id, hops))
    return samples


def run_point_lookup_workload(platform: GraphPlatform, iterations: int) -> List[float]:
    ids = platform.sample_node_ids(iterations)
    samples = []
    for node_id in ids:
        samples.append(_timed(platform.point_lookup, node_id))
    return samples


def run_filtered_lookup_workload(platform: GraphPlatform, label: str, iterations: int) -> List[float]:
    samples = []
    for _ in range(iterations):
        samples.append(_timed(platform.filtered_lookup, label))
    return samples


def run_aggregation_workload(platform: GraphPlatform, iterations: int) -> List[float]:
    samples = []
    for _ in range(iterations):
        samples.append(_timed(platform.aggregate_count_by_label))
    return samples


def run_mixed_workload(
    platform: GraphPlatform,
    concurrency: int,
    duration_sec: int,
    write_ratio: float = 0.2,
) -> dict:
    """Sustained read/write throughput at a given client concurrency.
    Returns queries/sec and read vs write latency samples."""
    node_ids = platform.sample_node_ids(500)
    stop_at = time.perf_counter() + duration_sec
    read_latencies, write_latencies = [], []
    ops_completed = 0

    def worker():
        nonlocal ops_completed
        local_reads, local_writes = [], []
        while time.perf_counter() < stop_at:
            if random.random() < write_ratio:
                a, b = random.sample(node_ids, 2)
                local_writes.append(_timed(platform.write_sample_edge, a, b))
            else:
                node_id = random.choice(node_ids)
                local_reads.append(_timed(platform.point_lookup, node_id))
        return local_reads, local_writes

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futures = [ex.submit(worker) for _ in range(concurrency)]
        for f in concurrent.futures.as_completed(futures):
            reads, writes = f.result()
            read_latencies.extend(reads)
            write_latencies.extend(writes)
            ops_completed += len(reads) + len(writes)

    return {
        "concurrency": concurrency,
        "duration_sec": duration_sec,
        "ops_completed": ops_completed,
        "queries_per_sec": ops_completed / duration_sec,
        "read_latencies_ms": read_latencies,
        "write_latencies_ms": write_latencies,
    }
