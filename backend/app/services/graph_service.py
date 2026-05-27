"""
In-memory identity graph using NetworkX.
Tracks permission relationships and computes blast radius.
"""
import networkx as nx
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models import Identity, Permission


@dataclass
class BlastRadiusResult:
    identity_id: str
    score: float
    total_resources: int
    critical_resources: int
    high_resources: int
    connected_identities: int
    graph_data: dict  # for frontend visualization


class GraphService:
    """Singleton graph service — rebuilt on startup from DB state."""

    def __init__(self):
        self._g: nx.DiGraph = nx.DiGraph()

    def rebuild(self, identities: list["Identity"]) -> None:
        """Rebuild the full graph from the identity list."""
        self._g.clear()
        for identity in identities:
            self._add_identity_node(identity)
            for perm in identity.permissions:
                self._add_permission_edge(identity, perm)

    def _add_identity_node(self, identity: "Identity") -> None:
        self._g.add_node(
            identity.id,
            label=identity.display_name,
            type=identity.type.value,
            source=identity.source.value,
            risk_score=identity.risk_score,
            status=identity.status.value,
        )

    def _add_permission_edge(self, identity: "Identity", perm: "Permission") -> None:
        resource_node = f"resource::{perm.resource}"
        if not self._g.has_node(resource_node):
            self._g.add_node(
                resource_node,
                label=perm.resource.split(":")[-1][:40],
                type="resource",
                sensitivity=perm.sensitivity,
            )
        self._g.add_edge(
            identity.id,
            resource_node,
            action=perm.action,
            effect=perm.effect.value,
            is_stale=perm.is_stale,
            is_wildcard=perm.is_wildcard,
            sensitivity=perm.sensitivity,
        )

    def compute_blast_radius(self, identity_id: str) -> BlastRadiusResult:
        if not self._g.has_node(identity_id):
            return BlastRadiusResult(identity_id, 0.0, 0, 0, 0, 0, {})

        # All resources reachable from this identity
        reachable = set(nx.descendants(self._g, identity_id))
        resource_nodes = [n for n in reachable if str(n).startswith("resource::")]

        critical = sum(
            1 for r in resource_nodes
            if self._g.nodes[r].get("sensitivity") == "critical"
        )
        high = sum(
            1 for r in resource_nodes
            if self._g.nodes[r].get("sensitivity") == "high"
        )

        score = min(100.0, len(resource_nodes) * 2 + critical * 10 + high * 5)

        connected_identities = sum(
            1 for n in reachable
            if not str(n).startswith("resource::")
        )

        return BlastRadiusResult(
            identity_id=identity_id,
            score=round(score, 2),
            total_resources=len(resource_nodes),
            critical_resources=critical,
            high_resources=high,
            connected_identities=connected_identities,
            graph_data=self._serialize_subgraph(identity_id, resource_nodes),
        )

    def _serialize_subgraph(self, identity_id: str, resource_nodes: list) -> dict:
        """Return a minimal graph structure for frontend D3 rendering."""
        nodes = []
        links = []
        included = {identity_id} | set(resource_nodes)

        for node_id in included:
            data = dict(self._g.nodes[node_id])
            data["id"] = node_id
            nodes.append(data)

        for u, v, data in self._g.edges(data=True):
            if u in included and v in included:
                links.append({"source": u, "target": v, **data})

        return {"nodes": nodes, "links": links}

    def get_neighbors(self, identity_id: str) -> list[str]:
        """Return identities that share resource access with this identity."""
        if not self._g.has_node(identity_id):
            return []
        # Identities that have edges to the same resources as identity_id
        my_resources = set(self._g.successors(identity_id))
        neighbors: set[str] = set()
        for resource in my_resources:
            for pred in self._g.predecessors(resource):
                if pred != identity_id and not str(pred).startswith("resource::"):
                    neighbors.add(pred)
        return list(neighbors)

    def get_compromised_neighbor_count(self, identity_id: str, compromised_ids: set[str]) -> int:
        neighbors = set(self.get_neighbors(identity_id))
        return len(neighbors & compromised_ids)

    def get_full_graph_data(self) -> dict:
        """Serialize entire graph for dashboard visualization."""
        nodes = [{"id": n, **dict(self._g.nodes[n])} for n in self._g.nodes]
        links = [{"source": u, "target": v, **d} for u, v, d in self._g.edges(data=True)]
        return {"nodes": nodes, "links": links}


# Singleton instance
_graph_service: GraphService | None = None


def get_graph_service() -> GraphService:
    global _graph_service
    if _graph_service is None:
        _graph_service = GraphService()
    return _graph_service
