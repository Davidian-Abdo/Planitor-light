# planning_engine/duration.py

"""
Enhanced Duration Calculator with Productivity Units and Primavera-Level Features
"""

from typing import Dict, Optional
import logging
import math
import pandas as pd

from defaults.domain_models import (
    Task,
    WorkerResource,
    EquipmentResource,
    DurationMethod,
    TaskType,
    ProductivityUnit,
    TaskComplexity,
)

logger = logging.getLogger(__name__)


class DurationCalculator:
    """
    Primavera-level duration calculator with comprehensive productivity handling.

    Supports:
    - Multiple productivity units (per hour, per day, per shift, per crew-day, per unit, per trip).
    - Worker-only, equipment-only, and hybrid tasks.
    - Acceleration factors by discipline.
    - Shift multipliers, learning curves, complexity, weather, risk, and task productivity factors.

    NOTE:
    - For FIXED and QUANTITY_BASED tasks, this is mostly a pass-through with adjustments.
    - For RESOURCE_BASED tasks, this is the core engine.
    """

    def __init__(
        self,
        workers: Dict[str, WorkerResource],
        equipment: Dict[str, EquipmentResource],
        quantity_matrix: Dict,
        acceleration_factors: Optional[Dict] = None,
        shift_factor: float = 1.0,
        project_config: Optional[Dict] = None,
        calendar_hours_per_day: float = 8.0,
        calendar_shifts_per_day: float = 1.0,
    ):
        self.workers = workers
        self.equipment = equipment
        self.quantity_matrix = quantity_matrix or {}
        # Expect shape: {discipline: {"factor": float, ...}} or {discipline: float}
        self.acceleration_factors = acceleration_factors or {}
        self.shift_factor = float(shift_factor or 1.0)
        self.project_config = project_config or {}
        self.calendar_hours_per_day = float(calendar_hours_per_day)
        self.calendar_shifts_per_day = float(calendar_shifts_per_day)

        # Defaults
        self.default_acceleration = 1.0
        self.learning_curve_effect = 0.02  # 2% improvement per floor (above ground)
        self.complexity_factors = {
            TaskComplexity.SIMPLE: 1.0,
            TaskComplexity.MEDIUM: 1.1,
            TaskComplexity.COMPLEX: 1.25,
            TaskComplexity.VERY_COMPLEX: 1.5,
        }

        # Weather impact factors (per season)
        self.weather_impact = {
            "summer": 1.0,
            "winter": 1.15,
            "spring": 1.05,
            "autumn": 1.05,
            "rainy": 1.2,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_acceleration_factor(self, discipline: str) -> float:
        """
        Get acceleration factor for a discipline.

        Accepts either:
        - acceleration_factors[discipline] = float
        - acceleration_factors[discipline] = {"factor": float, ...}
        """
        raw = self.acceleration_factors.get(discipline, self.default_acceleration)
        if isinstance(raw, dict):
            return float(raw.get("factor", self.default_acceleration))
        try:
            return float(raw)
        except (TypeError, ValueError):
            logger.warning(f"Invalid acceleration config for discipline {discipline}: {raw}")
            return self.default_acceleration

    def _normalize_productivity(self, resource, base_prod: float, task_id: str = None) -> float:
        """
        Normalize productivity to 'per day' based on unit and calendar configuration.

        Args:
            resource: WorkerResource or EquipmentResource.
            base_prod: Base productivity rate (as stored in resource.productivity_rates).
            task_id: Optional task ID for task-specific adjustments.

        Returns:
            Productivity normalized to "units per day".
        """
        unit = getattr(resource, "productivity_unit", ProductivityUnit.PER_DAY)

        # Use resource-specific hours/shifts if available, otherwise calendar defaults
        hours_per_day = getattr(resource, "hours_per_day", self.calendar_hours_per_day)
        shifts_per_day = getattr(resource, "shifts_per_day", self.calendar_shifts_per_day)

        if unit == ProductivityUnit.PER_DAY:
            normalized = base_prod
        elif unit == ProductivityUnit.PER_HOUR:
            normalized = base_prod * hours_per_day
        elif unit == ProductivityUnit.PER_SHIFT:
            normalized = base_prod * shifts_per_day
        elif unit == ProductivityUnit.PER_CREW_DAY:
            normalized = base_prod  # already per crew per day
        elif unit == ProductivityUnit.PER_UNIT:
            # Special case: productivity is "days per unit" or "units per day" depending on convention.
            # Here we treat base_prod as "units per day" and handle per-unit durations separately.
            normalized = base_prod
        elif unit == ProductivityUnit.PER_TRIP:
            # Trips per day
            normalized = base_prod * shifts_per_day
        else:
            logger.warning(f"Unknown productivity unit {unit} for {resource.name}, defaulting to per day")
            normalized = base_prod

        # Apply resource efficiency and utilization
        efficiency = getattr(resource, "efficiency", 1.0)
        utilization = getattr(resource, "utilization_rate", 1.0)
        normalized *= efficiency * utilization

        # Task-specific productivity factor on resource side (if any)
        if task_id and hasattr(resource, "productivity_factors"):
            task_factor = resource.productivity_factors.get(task_id, 1.0)
            normalized *= task_factor

        return max(0.0, float(normalized))

    def _calculate_learning_curve_effect(self, task: Task) -> float:
        """
        Learning curve effect based on floor level.

        - Above ground: productivity improves with floor (slightly shorter durations).
        - Basement: slight penalty (more difficult conditions).
        """
        if task.floor > 0:
            return (1 - self.learning_curve_effect) ** max(0, task.floor - 1)
        if task.floor < 0:
            return (1 + 0.01) ** abs(task.floor)
        return 1.0

    def _calculate_complexity_factor(self, task: Task) -> float:
        """Duration multiplier based on task complexity."""
        complexity = getattr(task, "complexity", TaskComplexity.MEDIUM)
        return float(self.complexity_factors.get(complexity, 1.1))

    def _calculate_weather_impact(self, task: Task, start_date: Optional[pd.Timestamp] = None) -> float:
        """
        Weather impact factor if task is weather sensitive.

        For now, we keep this simple and conservative.
        """
        if not getattr(task, "weather_sensitive", False):
            return 1.0

        if start_date is None:
            # Generic contingency
            return 1.1

        month = pd.to_datetime(start_date).month
        if month in (12, 1, 2):
            season = "winter"
        elif month in (3, 4, 5):
            season = "spring"
        elif month in (6, 7, 8):
            season = "summer"
        else:
            season = "autumn"

        return float(self.weather_impact.get(season, 1.1))

    def _get_productivity_rate(self, resource, task_id: str, default: float = 1.0) -> float:
        """Get task-specific productivity rate with fallback."""
        try:
            if hasattr(resource, "productivity_rates"):
                if isinstance(resource.productivity_rates, dict):
                    return float(resource.productivity_rates.get(task_id, default))
                return float(resource.productivity_rates)
            return float(default)
        except (TypeError, ValueError):
            return float(default)

    def _get_quantity(self, task: Task) -> float:
        """
        Get quantity from matrix with fallback to task.quantity or 1.0.

        quantity_matrix format: {base_id: {floor: {zone: quantity}}}
        """
        try:
            base_q = self.quantity_matrix.get(str(task.base_id), {})
            floor_q = base_q.get(task.floor, {})

            if floor_q:
                qty = floor_q.get(task.zone, getattr(task, "quantity", 1.0))
            else:
                qty = getattr(task, "quantity", 1.0)

            if qty is None or qty <= 0:
                qty = 1.0

            return float(qty)
        except Exception as e:
            logger.error(f"Error getting quantity for task {task.base_id}: {e}")
            return 1.0

    # ------------------------------------------------------------------
    # Core duration calculations
    # ------------------------------------------------------------------

    def _calculate_worker_duration(self, task: Task, crews: int, qty: float) -> float:
        """Calculate duration for worker-only tasks with productivity units."""
        res_name = getattr(task, "resource_type", None)
        if not res_name or res_name not in self.workers:
            raise ValueError(f"Worker resource '{res_name}' not found for task {task.id}")

        resource = self.workers[res_name]
        base_prod = self._get_productivity_rate(resource, task.base_id, 1.0)
        unit = getattr(resource, "productivity_unit", ProductivityUnit.PER_DAY)

        if unit == ProductivityUnit.PER_UNIT:
            # base_prod = units per day
            daily_units = self._normalize_productivity(resource, base_prod, task.base_id)
            total_daily_units = daily_units * max(1, crews)
            if total_daily_units <= 0:
                logger.warning(f"Non-positive worker production for {task.id}")
                return float(task.base_duration)
            duration = qty / total_daily_units
        else:
            # base_prod = units per (hour/day/shift/crew-day) normalized to per day
            daily_units = self._normalize_productivity(resource, base_prod, task.base_id)
            total_daily_units = daily_units * max(1, crews)
            if total_daily_units <= 0:
                logger.warning(f"Non-positive worker production for {task.id}")
                return float(task.base_duration)
            duration = qty / total_daily_units

        return max(0.1, float(duration))

    def _calculate_equipment_duration(self, task: Task, eq_alloc: Dict, qty: float) -> float:
        """Calculate duration for equipment-only tasks with productivity units."""
        if not eq_alloc:
            raise ValueError(f"Equipment task {task.id} has no equipment allocated")

        # Choose primary equipment: first key in min_equipment_needed that is actually allocated
        primary_eq = None
        for eq_key in getattr(task, "min_equipment_needed", {}).keys():
            if isinstance(eq_key, (tuple, list)):
                for candidate in eq_key:
                    if candidate in eq_alloc and eq_alloc[candidate] > 0:
                        primary_eq = candidate
                        break
            else:
                if eq_key in eq_alloc and eq_alloc[eq_key] > 0:
                    primary_eq = eq_key
            if primary_eq:
                break

        if not primary_eq:
            # Fallback: any allocated equipment
            primary_eq = next(iter(eq_alloc.keys()))

        if primary_eq not in self.equipment:
            raise ValueError(f"Primary equipment '{primary_eq}' not found for task {task.id}")

        resource = self.equipment[primary_eq]
        base_prod = self._get_productivity_rate(resource, task.base_id, 1.0)
        unit = getattr(resource, "productivity_unit", ProductivityUnit.PER_DAY)

        # Total units of primary equipment (or group) allocated
        total_units = sum(eq_alloc.get(eq, 0) for eq in ([primary_eq] if isinstance(primary_eq, str) else primary_eq))
        total_units = max(1, total_units)

        if unit == ProductivityUnit.PER_UNIT:
            daily_units = self._normalize_productivity(resource, base_prod, task.base_id)
            total_daily_units = daily_units * total_units
            if total_daily_units <= 0:
                logger.warning(f"Non-positive equipment production for {task.id}")
                return float(task.base_duration)
            duration = qty / total_daily_units
        else:
            daily_units = self._normalize_productivity(resource, base_prod, task.base_id)
            # Maintenance factor reduces effective production
            maintenance_factor = getattr(resource, "maintenance_factor", 1.0)
            total_daily_units = daily_units * total_units * maintenance_factor
            if total_daily_units <= 0:
                logger.warning(f"Non-positive equipment production for {task.id}")
                return float(task.base_duration)
            duration = qty / total_daily_units

        return max(0.1, float(duration))

    def _calculate_hybrid_duration(self, task: Task, crews: int, eq_alloc: Dict, qty: float) -> float:
        """Calculate duration for hybrid tasks (both workers and equipment)."""
        worker_duration = float("inf")
        equipment_duration = float("inf")

        res_name = getattr(task, "resource_type", None)
        if res_name and res_name in self.workers:
            worker_duration = self._calculate_worker_duration(task, crews, qty)

        if eq_alloc:
            try:
                equipment_duration = self._calculate_equipment_duration(task, eq_alloc, qty)
            except ValueError:
                pass

        duration = max(worker_duration, equipment_duration)
        if math.isinf(duration):
            return float(task.base_duration)

        return max(0.1, float(duration))

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def calculate_duration(
        self,
        task: Task,
        allocated_crews: Optional[int] = None,
        allocated_equipments: Optional[Dict] = None,
        start_date: Optional[pd.Timestamp] = None,
    ) -> int:
        """
        Calculate task duration in workdays (rounded up).

        Args:
            task: Task to calculate duration for.
            allocated_crews: Number of crews allocated (for RESOURCE_BASED).
            allocated_equipments: Equipment allocations (for RESOURCE_BASED).
            start_date: Task start date (for weather impact).

        Returns:
            Duration in workdays (int, >= 1).
        """
        duration_method = getattr(task, "duration_method", DurationMethod.FIXED)
        base_duration: float

        # FIXED duration: trust base_duration, then adjust
        if duration_method == DurationMethod.FIXED:
            base_duration = float(getattr(task, "base_duration", 1))

        # QUANTITY_BASED: unit_duration * quantity
        elif duration_method == DurationMethod.QUANTITY_BASED:
            qty = self._get_quantity(task)
            unit_duration = getattr(task, "unit_duration", 1) or 1
            base_duration = float(unit_duration) * float(qty)

        # RESOURCE_BASED: use productivity logic
        elif duration_method == DurationMethod.RESOURCE_BASED:
            qty = self._get_quantity(task)
            crews = allocated_crews if allocated_crews is not None else max(1, getattr(task, "min_crews_needed", 1))
            eq_alloc = allocated_equipments if allocated_equipments is not None else getattr(task, "min_equipment_needed", {}) or {}

            task_type = getattr(task, "task_type", TaskType.WORKER)
            if isinstance(task_type, str):
                # Normalize legacy strings
                try:
                    task_type = TaskType(task_type.lower())
                except ValueError:
                    task_type = TaskType.WORKER

            if task_type == TaskType.WORKER:
                base_duration = self._calculate_worker_duration(task, crews, qty)
            elif task_type == TaskType.EQUIPMENT:
                base_duration = self._calculate_equipment_duration(task, eq_alloc, qty)
            elif task_type == TaskType.HYBRID:
                base_duration = self._calculate_hybrid_duration(task, crews, eq_alloc, qty)
            else:
                # For supervision/management/etc., fall back to base_duration
                base_duration = float(getattr(task, "base_duration", 1))

        else:
            logger.warning(f"Unknown duration method {duration_method} for task {task.id}, using base_duration")
            base_duration = float(getattr(task, "base_duration", 1))

        # Apply global adjustments
        adjusted = self._apply_duration_adjustments(task, base_duration, start_date)

        # Round up to nearest workday
        duration_days = int(math.ceil(adjusted))
        return max(1, duration_days)

    def _apply_duration_adjustments(
        self,
        task: Task,
        base_duration: float,
        start_date: Optional[pd.Timestamp] = None,
    ) -> float:
        """
        Apply all duration adjustment factors to a base duration.

        Factors:
        - Acceleration by discipline.
        - Shift factor (from project advanced settings).
        - Learning curve (by floor).
        - Complexity.
        - Weather (if weather_sensitive).
        - Task productivity factor.
        - Risk factor.
        """
        duration = float(base_duration)

        # 1. Acceleration factor by discipline
        discipline = getattr(task, "discipline", None)
        acc_factor = self._get_acceleration_factor(discipline) if discipline else self.default_acceleration
        if acc_factor > 0:
            duration /= acc_factor

        # 2. Shift factor (e.g., day & night vs day only)
        if self.shift_factor > 0:
            duration /= self.shift_factor

        # 3. Learning curve effect (floor-based)
        learning_factor = self._calculate_learning_curve_effect(task)
        duration *= learning_factor

        # 4. Complexity factor
        complexity_factor = self._calculate_complexity_factor(task)
        duration *= complexity_factor

        # 5. Weather impact
        weather_factor = self._calculate_weather_impact(task, start_date)
        duration *= weather_factor

        # 6. Task-specific productivity factor (on task)
        task_productivity = float(getattr(task, "productivity_factor", 1.0) or 1.0)
        if task_productivity > 0:
            duration /= task_productivity

        # 7. Risk factor
        risk_factor = float(getattr(task, "risk_factor", 1.0) or 1.0)
        duration *= risk_factor

        return max(0.1, duration)