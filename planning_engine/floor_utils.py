"""
Floor utilities for Primavera-level construction planning
"""
from enum import Enum
from typing import List, Dict, Union

class FloorLabel(Enum):
    BASEMENT = "B{level}"
    GROUND = "GF"
    LEVEL = "L{level}"
    ROOF = "Roof"
    MECHANICAL = "M{level}"

class FloorScopeHandler:
    """Handler for different floor scope types"""
    
    @staticmethod
    def get_floor_range(scope: str, max_floor: int, basement_levels: int = 1) -> List[int]:
        """Get floor range based on scope."""
        if scope == "all":
            return list(range(0, max_floor + 1))
        elif scope == "ground_only":
            return [0]
        elif scope == "rooftop_only":
            return [max_floor]
        elif scope == "basement":
            return [-1]
        elif scope == "multi_basement":
            return list(range(-1, -basement_levels - 1, -1))
        elif scope == "none":
            return [0]  # Default for façade tasks
        else:
            raise ValueError(f"Unknown floor scope: {scope}")
    
    @staticmethod
    def get_floor_label(floor: int, max_floor: int) -> str:
        """Convert numeric floor to human-readable label."""
        if floor == 0:
            return "GF"
        elif floor < 0:
            return f"B{abs(floor)}"
        elif floor == max_floor:
            return "Roof"
        else:
            return f"L{floor}"
    
    @staticmethod
    def validate_floor_scope(task_type: str, floor_scope: str) -> bool:
        """Validate that floor scope is appropriate for task type."""
        valid_scopes = {
            "façade": ["none", "all"],
            "toiture": ["rooftop_only"],
            "sousol": ["basement", "multi_basement", "all"],
            "structure": ["all", "ground_only", "basement"],
            "finishes": ["all", "ground_only"],
        }
        
        return floor_scope in valid_scopes.get(task_type, ["all"])