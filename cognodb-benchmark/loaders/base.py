"""
Every platform adapter implements this interface. The harness (harness/run_all.py)
only ever talks to this interface, never to a platform-specific driver directly.
This is what makes "same logical queries on every platform" enforceable in code
rather than just a README promise.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class LoadResult:
    nodes_loaded: int
    edges_loaded: int
    wall_clock_sec: float

    @property
    def nodes_per_sec(self) -> float:
        return self.nodes_loaded / self.wall_clock_sec if self.wall_clock_sec else 0.0

    @property
    def edges_per_sec(self) -> float:
        return self.edges_loaded / self.wall_clock_sec if self.wall_clock_sec else 0.0


class GraphPlatform(ABC):
    """Common interface every platform loader + query client implements."""

    name: str = "unnamed-platform"

    @abstractmethod
    def connect(self) -> None:
        """Open the driver/session. Raise clearly if credentials are missing."""

    @abstractmethod
    def close(self) -> None:
        """Close driver/session cleanly."""

    @abstractmethod
    def wipe(self) -> None:
        """Delete all data so repeated benchmark runs start from a clean graph."""

    @abstractmethod
    def load_data(self, nodes_csv: str, edges_csv: str, batch_size: int = 1000) -> LoadResult:
        """Bulk load nodes then edges from the shared CSVs. Must time wall-clock."""

    # ---- Query primitives every workload script calls ----

    @abstractmethod
    def sample_node_ids(self, k: int) -> List[str]:
        """Return k random existing node ids, for traversal/lookup start points."""

    @abstractmethod
    def traverse_n_hop(self, start_id: str, hops: int) -> int:
        """Run an N-hop traversal from start_id, return count of nodes reached."""

    @abstractmethod
    def point_lookup(self, node_id: str) -> dict:
        """Fetch a single node by its indexed id property."""

    @abstractmethod
    def filtered_lookup(self, label: str, limit: int = 50) -> List[dict]:
        """Fetch nodes filtered by an indexed property (e.g. label)."""

    @abstractmethod
    def aggregate_count_by_label(self) -> List[Tuple[str, int]]:
        """Group-by/count aggregation, e.g. node count per label."""

    @abstractmethod
    def write_sample_edge(self, src_id: str, dst_id: str) -> None:
        """A single write op, used by the mixed read/write workload."""

    @abstractmethod
    def footprint(self) -> dict:
        """Whatever the platform exposes: stored size, memory, etc.
        Return {'observable': False} if the platform doesn't expose it."""
