from dataclasses import dataclass, field
from typing import List, Tuple
from abc import ABC, abstractmethod

@dataclass
class UtilizationUnit:
    cpu: float
    mem: float

@dataclass
class Node:
    name: str
    capacity_cpu: float
    capacity_mem: float
    units: List[UtilizationUnit] = field(default_factory=list)
    
    def add_unit(self, unit: UtilizationUnit):
        self.units.append(unit)
    
    @property
    def total_cpu(self) -> float:
        return sum(u.cpu for u in self.units)
    
    @property
    def total_mem(self) -> float:
        return sum(u.mem for u in self.units)
    
    @property
    def cpu_utilization(self) -> float:
        return self.total_cpu / self.capacity_cpu
    
    @property
    def mem_utilization(self) -> float:
        return self.total_mem / self.capacity_mem
    
    def __repr__(self):
        return f"{self.name}(CPU:{self.cpu_utilization:.2%}, MEM:{self.mem_utilization:.2%})"

    def __hash__(self):
        return hash(str(self))

class SortingHeuristic(ABC):
    @abstractmethod
    def sort_nodes(self, nodes: List[Node]) -> List[Tuple[Node, float]]:
        pass
    
    @abstractmethod
    def name(self) -> str:
        pass

class ConstrainedResourceHeuristic(SortingHeuristic):
    def name(self) -> str:
        return "Constrained Resource"
    
    def sort_nodes(self, nodes: List[Node]) -> List[Tuple[Node, float]]:
        # Determine which resource is globally more constrained
        avg_cpu = sum(n.cpu_utilization for n in nodes) / len(nodes)
        avg_mem = sum(n.mem_utilization for n in nodes) / len(nodes)
        
        # Sort by the globally constrained resource
        if avg_cpu >= avg_mem:
            sorted_nodes = sorted(nodes, key=lambda n: n.cpu_utilization, reverse=True)
            return [(n, n.cpu_utilization) for n in sorted_nodes]
        else:
            sorted_nodes = sorted(nodes, key=lambda n: n.mem_utilization, reverse=True)
            return [(n, n.mem_utilization) for n in sorted_nodes]

class ParetoFrontHeuristic(SortingHeuristic):
    def name(self) -> str:
        return "Pareto Front (NSGA-II inspired)"
    
    def dominates(self, n1: Node, n2: Node) -> bool:
        """n1 dominates n2 if it's worse or equal in all objectives"""
        return (n1.cpu_utilization >= n2.cpu_utilization and 
                n1.mem_utilization >= n2.mem_utilization and
                (n1.cpu_utilization > n2.cpu_utilization or n1.mem_utilization > n2.mem_utilization))
    
    def assign_fronts(self, nodes: List[Node]) -> dict:
        fronts = {n: 0 for n in nodes}
        dominated_by = {n: [] for n in nodes}
        
        for n1 in nodes:
            for n2 in nodes:
                if n1 != n2 and self.dominates(n1, n2):
                    dominated_by[n2].append(n1)
        
        for node in nodes:
            fronts[node] = len(dominated_by[node])
        
        return fronts
    
    def sort_nodes(self, nodes: List[Node]) -> List[Tuple[Node, float]]:
        fronts = self.assign_fronts(nodes)
        # Sort by front (higher is worse), then by sum of utilizations
        sorted_nodes = sorted(nodes, key=lambda n: (fronts[n], n.cpu_utilization + n.mem_utilization), reverse=False)
        return [(n, float(fronts[n])) for n in sorted_nodes]

class DistanceFromIdealHeuristic(SortingHeuristic):
    def name(self) -> str:
        return "Distance from Ideal Point"
    
    def sort_nodes(self, nodes: List[Node]) -> List[Tuple[Node, float]]:
        # Ideal point is 0% utilization for both resources (best case)
        # Worst point is 100% utilization (we calculate distance from worst)
        import math
        
        def distance_from_worst(node: Node) -> float:
            # Euclidean distance from worst case (1.0, 1.0)
            return math.sqrt((1.0 - node.cpu_utilization)**2 + (1.0 - node.mem_utilization)**2)
        
        # Sort by distance - smaller distance means closer to worst, should be tainted first
        sorted_nodes = sorted(nodes, key=distance_from_worst)
        return [(n, distance_from_worst(n)) for n in sorted_nodes]

class BordaCountMetaHeuristic(SortingHeuristic):
    def __init__(self, heuristics: List[SortingHeuristic]):
        self.heuristics = heuristics
    
    def name(self) -> str:
        return "Borda Count Meta-Heuristic"
    
    def sort_nodes(self, nodes: List[Node]) -> List[Tuple[Node, float]]:
        # Get rankings from each heuristic
        rankings = {}
        for h in self.heuristics:
            sorted_results = h.sort_nodes(nodes)
            for rank, (node, _) in enumerate(sorted_results):
                if node not in rankings:
                    rankings[node] = 0
                # Lower rank is better (0 = most constrained)
                rankings[node] += rank
        
        # Sort by total rank (lower is worse, should be tainted first)
        sorted_nodes = sorted(nodes, key=lambda n: rankings[n])
        return [(n, float(rankings[n])) for n in sorted_nodes]

def compare_heuristics(nodes: List[Node], heuristics: List[SortingHeuristic], n_taint: int):
    print(f"Comparing heuristics for tainting top {n_taint} nodes:\n")
    
    results = {}
    for h in heuristics:
        sorted_results = h.sort_nodes(nodes)
        results[h.name()] = sorted_results
        
        print(f"{h.name()}:")
        for i, (node, value) in enumerate(sorted_results[:n_taint], 1):
            print(f"  {i}. {node} [sort_value={value:.3f}]")
        print()
    
    # Show differences
    print("Tainting differences:")
    sets = {h.name(): set(n for n, _ in results[h.name()][:n_taint]) for h in heuristics}
    names = list(sets.keys())
    for i in range(len(names)):
        for j in range(i+1, len(names)):
            diff = sets[names[i]].symmetric_difference(sets[names[j]])
            if diff:
                print(f"  {names[i]} ⊕ {names[j]}: {[n.name for n in diff]}")
            else:
                print(f"  {names[i]} ⊕ {names[j]}: No difference")

# Example usage
if __name__ == "__main__":
    # Create nodes
    nodes = [
        Node("node-1", 100, 200),
        Node("node-2", 100, 200),
        Node("node-3", 100, 200),
        Node("node-4", 100, 200),
        Node("node-5", 100, 200),
    ]
    
    # Add utilization units
    nodes[0].add_unit(UtilizationUnit(80, 100))  # High CPU
    nodes[1].add_unit(UtilizationUnit(50, 180))  # High MEM
    nodes[2].add_unit(UtilizationUnit(70, 150))  # Both high
    nodes[3].add_unit(UtilizationUnit(30, 60))   # Low both
    nodes[4].add_unit(UtilizationUnit(60, 120))  # Medium both
    
    # Compare heuristics
    heuristics = [
        ConstrainedResourceHeuristic(),
        ParetoFrontHeuristic(),
        DistanceFromIdealHeuristic()
        ]
    heuristics.append(BordaCountMetaHeuristic(list(heuristics)))

    compare_heuristics(nodes, heuristics, n_taint=5)
