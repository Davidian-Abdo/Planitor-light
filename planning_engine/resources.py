# planning_engine/resources.py

from collections import defaultdict
from typing import Dict, Optional
import logging
import math
import pandas as pd

from defaults.domain_models import WorkerResource, EquipmentResource, TaskType

logger = logging.getLogger(__name__)


class ResourceAllocationList:
    """
    Simple interval list for future per-resource calendars (not yet used extensively).
    Kept for potential extension (resource-specific calendars).
    """

    def __init__(self):
        self.intervals = []  # sorted list of (start, end)

    def is_free(self, start, end) -> bool:
        """Check if [start, end) is free of overlaps."""
        for s, e in self.intervals:
            if not (end <= s or start >= e):
                return False
        return True

    def add(self, start, end):
        """Add an interval (no merging for now)."""
        self.intervals.append((start, end))
        self.intervals.sort(key=lambda x: x[0])


class AdvancedResourceManager:
    """
    Manages worker crews with flexible allocation.

    Policy:
    - If enough crews are available, allocate up to an accelerated target (factor * min_crews),
      capped by per-task max_crews and total pool.
    - If not enough to reach target, allocate as many as possible >= min_crews_needed.
    - If even min_crews_needed cannot be met, allocation fails (returns 0).

    Allocations stored as:
        allocations[res_name] -> list of (task_id, resource_name, units, start, end)
    """

    def __init__(self, workers: Dict[str, WorkerResource], acceleration: Dict[str, dict]):
        self.workers = workers
        self.allocations = defaultdict(list)
        # Expect shape: {discipline: {"factor": float, "max_multiplier": float, ...}} or {discipline: float}
        self.acceleration = acceleration or {}

    def _get_acceleration_config(self, discipline: str) -> Dict[str, float]:
        raw = self.acceleration.get(discipline, self.acceleration.get("default", 1.0))
        if isinstance(raw, dict):
            return {
                "factor": float(raw.get("factor", 1.0)),
                "max_multiplier": float(raw.get("max_multiplier", 3.0)),
            }
        try:
            factor = float(raw)
        except (TypeError, ValueError):
            factor = 1.0
        return {"factor": factor, "max_multiplier": 3.0}

    def _used_crews(self, res_name, start, end) -> int:
        """Sum units already reserved overlapping [start, end)."""
        used = 0
        for (_tid, _rname, units, s, e) in self.allocations[res_name]:
            if not (end <= s or start >= e):
                used += units
        return used

    def compute_allocation(self, task, start, end) -> int:
        """
        Compute how many crews to allocate for this task in [start, end).

        Returns:
            Integer number of crews (>= min_crews_needed) or 0 if cannot satisfy minimum.
        """
        # Equipment-only tasks are not handled here
        task_type = getattr(task, "task_type", TaskType.WORKER)
        if isinstance(task_type, str):
            try:
                task_type = TaskType(task_type.lower())
            except ValueError:
                task_type = TaskType.WORKER

        if task_type == TaskType.EQUIPMENT:
            return 0

        res_name = getattr(task, "resource_type", None)
        if not res_name or res_name not in self.workers:
            return 0

        res = self.workers[res_name]
        total_pool = int(getattr(res, "count", 0))

        used = self._used_crews(res_name, start, end)
        available = max(0, total_pool - used)

        min_needed = max(1, int(getattr(task, "min_crews_needed", 1)))

        acc_cfg = self._get_acceleration_config(getattr(task, "discipline", None))
        factor = acc_cfg["factor"]
        max_multiplier = acc_cfg["max_multiplier"]

        # Ideal crews after acceleration
        candidate = int(math.ceil(min_needed * factor))
        candidate = min(candidate, int(min_needed * max_multiplier))

        # Per-resource max_crews: dict {task_id: max} or scalar
        res_max = getattr(res, "max_crews", None)
        if isinstance(res_max, dict):
            task_id = getattr(task, "base_id", None) or getattr(task, "id", None)
            if task_id and task_id in res_max:
                candidate = min(candidate, int(res_max[task_id]))
        elif isinstance(res_max, (int, float)) and res_max > 0:
            candidate = min(candidate, int(res_max))

        allocated = min(candidate, available)

        if allocated < min_needed:
            logger.debug(
                "Worker allocation failed for %s: pool=%d, used=%d, available=%d, "
                "min_needed=%d, candidate=%d",
                getattr(task, "id", "?"),
                total_pool,
                used,
                available,
                min_needed,
                candidate,
            )
            return 0

        logger.debug(
            "Worker allocation for %s: allocated=%d, pool=%d, used=%d, available=%d, "
            "min_needed=%d, factor=%.2f",
            getattr(task, "id", "?"),
            allocated,
            total_pool,
            used,
            available,
            min_needed,
            factor,
        )
        return int(allocated)

    def can_allocate(self, task, start, end) -> bool:
        alloc = self.compute_allocation(task, start, end)
        min_needed = max(1, int(getattr(task, "min_crews_needed", 1)))
        return alloc >= min_needed

    def allocate(self, task, start, end, units: Optional[int]) -> int:
        """
        Reserve exactly `units` crews for this task in [start, end).

        Returns:
            Units reserved or 0 on failure.
        """
        if units is None or units <= 0:
            return 0
        res_name = getattr(task, "resource_type", None)
        if not res_name or res_name not in self.workers:
            return 0
        self.allocations[res_name].append(
            (getattr(task, "id", "?"), res_name, int(units), start, end)
        )
        return int(units)

    def release(self, task_id: str):
        """Release all allocations associated with a task id."""
        for res_name in list(self.allocations.keys()):
            self.allocations[res_name] = [
                a for a in self.allocations[res_name] if a[0] != task_id
            ]


class EquipmentResourceManager:
    """
    Professional equipment allocation manager.

    Features:
    - Split allocation across alternative equipment types.
    - Respect individual equipment maximums (max_equipment per task).
    - Multi-stage allocation: minimum required → accelerated target.
    - Simple cost-aware / availability-aware optimization.

    Allocations stored as:
        allocations[equipment_name] -> list of (task_id, equipment_name, units, start, end)
    """

    def __init__(self, equipment: Dict[str, EquipmentResource], acceleration: Dict[str, dict]):
        self.equipment = equipment
        self.allocations = defaultdict(list)
        # Same acceleration structure as for workers
        self.acceleration = acceleration or {}

    def _get_acceleration_config(self, discipline: str) -> Dict[str, float]:
        raw = self.acceleration.get(discipline, self.acceleration.get("default", 1.0))
        if isinstance(raw, dict):
            return {
                "factor": float(raw.get("factor", 1.0)),
                "max_multiplier": float(raw.get("max_multiplier", 3.0)),
            }
        try:
            factor = float(raw)
        except (TypeError, ValueError):
            factor = 1.0
        return {"factor": factor, "max_multiplier": 3.0}

    def _used_units(self, eq_name, start, end) -> int:
        """Sum units already reserved overlapping [start, end)."""
        used = 0
        for (_tid, _ename, units, s, e) in self.allocations[eq_name]:
            if not (end <= s or start >= e):
                used += units
        return used

    def allocate(self, task, start, end, allocation: Optional[Dict[str, int]] = None) -> Optional[Dict[str, int]]:
        """
        Reserve the explicit allocation dict {eq_name: units} for this task.
        If allocation is None, compute automatically.

        Returns:
            Allocation dict or None if allocation fails.
        """
        if allocation is None:
            allocation = self.compute_allocation(task, start, end)
        if not allocation:
            return None

        for eq_name, units in allocation.items():
            self.allocations[eq_name].append(
                (getattr(task, "id", "?"), eq_name, int(units), start, end)
            )
        return allocation

    def compute_allocation(self, task, start, end) -> Optional[Dict[str, int]]:
        """
        Advanced equipment allocation with multi-equipment support.

        Returns:
            {equipment_name: allocated_units} or None if requirements cannot be met.
        """
        min_eq_needed = getattr(task, "min_equipment_needed", {}) or {}
        if not min_eq_needed:
            return {}

        final_allocation: Dict[str, int] = {}
        discipline = getattr(task, "discipline", None)
        acc_cfg = self._get_acceleration_config(discipline)
        factor = acc_cfg["factor"]
        max_multiplier = acc_cfg["max_multiplier"]

        for eq_key, requested_units in min_eq_needed.items():
            eq_choices = self._normalize_equipment_choices(eq_key)

            min_required = int(requested_units)
            target_demand = int(math.ceil(min_required * factor))
            target_demand = min(target_demand, int(min_required * max_multiplier))

            equipment_analysis = self._analyze_equipment_availability(
                eq_choices, start, end, target_demand, task
            )
            if not equipment_analysis:
                self._log_allocation_failure(task, eq_choices, min_required, None)
                return None

            allocation_result = self._perform_multi_stage_allocation(
                equipment_analysis, min_required, target_demand
            )
            if not allocation_result:
                self._log_allocation_failure(task, eq_choices, min_required, equipment_analysis)
                return None

            for eq_name, units in allocation_result.items():
                final_allocation[eq_name] = final_allocation.get(eq_name, 0) + units

        return final_allocation

    def can_allocate(self, task, start, end) -> bool:
        alloc = self.compute_allocation(task, start, end)
        return alloc is not None

    def release(self, task_id: str):
        """Release all allocations associated with this task."""
        for eq_name in list(self.allocations.keys()):
            self.allocations[eq_name] = [
                a for a in self.allocations[eq_name] if a[0] != task_id
            ]

    # ------------------------ Helper Methods ------------------------

    @staticmethod
    def _normalize_equipment_choices(eq_key):
        """Normalize equipment choices to list format."""
        if isinstance(eq_key, (tuple, list)):
            return list(eq_key)
        return [eq_key]

    def _analyze_equipment_availability(
        self,
        eq_choices,
        start,
        end,
        target_demand: int,
        task,
    ) -> Optional[Dict[str, Dict[str, float]]]:
        """
        Analyze equipment availability and constraints for alternatives.

        Returns:
            Dict[eq_name] -> {
                'total_count', 'used_units', 'available_units',
                'allocatable_units', 'max_per_task', 'hourly_rate', 'efficiency'
            }
        """
        equipment_analysis: Dict[str, Dict[str, float]] = {}
        total_allocatable = 0

        for eq_name in eq_choices:
            if eq_name not in self.equipment:
                continue

            eq_res = self.equipment[eq_name]
            total_count = int(getattr(eq_res, "count", 0))
            used_units = self._used_units(eq_name, start, end)
            available_units = max(0, total_count - used_units)

            # max_equipment: dict {task_id: max} or scalar
            max_equipment_value = getattr(eq_res, "max_equipment", total_count)
            if isinstance(max_equipment_value, dict):
                task_id = getattr(task, "base_id", None) or getattr(task, "id", None)
                if task_id and task_id in max_equipment_value:
                    max_per_task = int(max_equipment_value[task_id])
                else:
                    max_per_task = total_count
            else:
                try:
                    max_per_task = int(max_equipment_value)
                except (TypeError, ValueError):
                    max_per_task = total_count

            allocatable_units = min(available_units, max_per_task)

            if allocatable_units <= 0:
                continue

            equipment_analysis[eq_name] = {
                "total_count": total_count,
                "used_units": used_units,
                "available_units": available_units,
                "allocatable_units": allocatable_units,
                "max_per_task": max_per_task,
                "hourly_rate": float(getattr(eq_res, "hourly_rate", 100.0)),
                "efficiency": float(getattr(eq_res, "efficiency", 1.0)),
            }

            total_allocatable += allocatable_units

        if total_allocatable < max(1, target_demand):
            return None

        return equipment_analysis

    def _perform_multi_stage_allocation(
        self,
        equipment_analysis: Dict[str, Dict[str, float]],
        min_required: int,
        target_demand: int,
    ) -> Optional[Dict[str, int]]:
        """
        Allocate equipment in two stages:
        1) Ensure minimum requirement.
        2) Try to reach accelerated target if capacity allows.
        """
        allocation: Dict[str, int] = {}

        # Stage 1: minimum requirement (cost-aware)
        min_allocation = self._allocate_equipment_set(
            equipment_analysis, min_required, optimization="min_cost", existing_allocation=None
        )
        if not min_allocation or sum(min_allocation.values()) < min_required:
            return None

        allocation.update(min_allocation)

        # Stage 2: accelerated demand (balanced)
        already = sum(allocation.values())
        additional_needed = max(0, target_demand - already)
        if additional_needed <= 0:
            return allocation

        additional_allocation = self._allocate_equipment_set(
            equipment_analysis, additional_needed, optimization="balanced", existing_allocation=allocation
        )
        if additional_allocation:
            for eq_name, units in additional_allocation.items():
                allocation[eq_name] = allocation.get(eq_name, 0) + units

        return allocation

    def _allocate_equipment_set(
        self,
        equipment_analysis: Dict[str, Dict[str, float]],
        demand: int,
        optimization: str = "min_cost",
        existing_allocation: Optional[Dict[str, int]] = None,
    ) -> Optional[Dict[str, int]]:
        """
        Allocate a set of equipment units to meet a given demand.

        optimization:
            - "min_cost": prioritize cheapest equipment.
            - "max_availability": prioritize most available.
            - "balanced": mix cost and availability.
        """
        allocation = dict(existing_allocation or {})
        remaining_demand = int(demand)

        available_eq = self._get_optimized_equipment_list(
            equipment_analysis, allocation, optimization
        )

        for eq_name in available_eq:
            if remaining_demand <= 0:
                break

            eq_info = equipment_analysis[eq_name]
            current_alloc = allocation.get(eq_name, 0)
            max_possible = eq_info["allocatable_units"] - current_alloc
            if max_possible <= 0:
                continue

            take = min(max_possible, remaining_demand)
            if take > 0:
                allocation[eq_name] = current_alloc + take
                remaining_demand -= take

        return allocation if remaining_demand == 0 else None

    def _get_optimized_equipment_list(
        self,
        equipment_analysis: Dict[str, Dict[str, float]],
        current_allocation: Dict[str, int],
        optimization: str,
    ):
        """
        Return a list of equipment names sorted by optimization strategy.
        """
        equipment_list = []
        for eq_name, eq_info in equipment_analysis.items():
            current_alloc = current_allocation.get(eq_name, 0)
            remaining_capacity = eq_info["allocatable_units"] - current_alloc
            if remaining_capacity <= 0:
                continue

            if optimization == "min_cost":
                score = eq_info["hourly_rate"]
            elif optimization == "max_availability":
                score = -remaining_capacity
            else:  # "balanced"
                score = eq_info["hourly_rate"] * 0.7 + (-remaining_capacity) * 0.3

            equipment_list.append((eq_name, score))

        equipment_list.sort(key=lambda x: x[1])
        return [eq_name for eq_name, _ in equipment_list]

    def _log_allocation_failure(
        self,
        task,
        eq_choices,
        min_required: int,
        equipment_analysis: Optional[Dict[str, Dict[str, float]]],
    ):
        if equipment_analysis:
            available_str = ", ".join(
                f"{eq}:{info['allocatable_units']}"
                for eq, info in equipment_analysis.items()
            )
            logger.debug(
                "Equipment allocation failed - Task: %s, Required: %d, Available: %s",
                getattr(task, "id", "?"),
                min_required,
                available_str,
            )
        else:
            logger.debug(
                "Equipment allocation failed - Task: %s, Required: %d, No valid equipment in: %s",
                getattr(task, "id", "?"),
                min_required,
                eq_choices,
            )