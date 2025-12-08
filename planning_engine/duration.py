
from typing import List, Dict, Optional
import logging
import math
import pandas as pd
from defaults.domain_models import Task, WorkerResource, EquipmentResource, DurationMethod, TaskType
from services.project_manager import ProjectManager
import logging

logger = logging.getLogger(__name__)

class DurationCalculator:
    """
    Calculate task durations based on resources, quantities, and productivity rates.
    Supports three duration methods: FIXED, RESOURCE_BASED, QUANTITY_BASED
    Uses project configuration instead of static imports
    """
    
    def __init__(self, workers: Dict[str, WorkerResource], 
                 equipment: Dict[str, EquipmentResource], 
                 quantity_matrix: Dict,
                 acceleration_factors: Optional[Dict] = None,
                 shift_factor: float = 1,
                 project_config: Optional[Dict] = None):
        
        self.workers = workers
        self.equipment = equipment
        self.quantity_matrix = quantity_matrix
        self.acceleration_factors = acceleration_factors or {}
        self.shift_factor = shift_factor or 1
        self.project_config = project_config or {}
        
        # Default acceleration factor if not provided
        self.default_acceleration = 1.0

    def _get_quantity(self, task: Task) -> float:
        """
        Get quantity for task from quantity matrix with comprehensive fallback handling.
        
        Args:
            task: Task to get quantity for
            
        Returns:
            float: Task quantity
        """
        try:
            base_q = self.quantity_matrix.get(str(task.base_id), {})
            floor_q = base_q.get(task.floor, {})
            
            if not floor_q:
                logger.warning(f"⚠️ Floor {task.floor} for task {task.base_id} not found in quantity_matrix")
                qty = getattr(task, 'quantity', 1.0)
            else:
                qty = floor_q.get(task.zone, getattr(task, 'quantity', 1.0))
            
            # Validate quantity
            if qty is None or qty <= 0:
                logger.warning(f"⚠️ Invalid quantity {qty} for task {task.base_id}, defaulting to 1")
                qty = 1.0
            
            logger.debug(f"✅ Task {task.base_id}, floor {task.floor} quantity: {qty}")
            task.quantity = qty
            return float(qty)
            
        except Exception as e:
            logger.error(f"❌ Error getting quantity for task {task.base_id}: {e}")
            return 1.0

    def _get_productivity_rate(self, resource, task_id: str, default: float = 1.0) -> float:
        """
        Get task-specific productivity rate from resource.
        
        Args:
            resource: Worker or equipment resource
            task_id: Task identifier
            default: Default productivity rate
            
        Returns:
            float: Productivity rate
        """
        try:
            if hasattr(resource, 'productivity_rates'):
                if isinstance(resource.productivity_rates, dict):
                    return resource.productivity_rates.get(task_id, default)
                return resource.productivity_rates
            return default
        except Exception:
            return default

    def _get_first_equipment_type(self, min_equipment_needed: Dict) -> Optional[str]:
        """
        Get the first equipment type from min_equipment_needed dictionary.
        
        Args:
            min_equipment_needed: Dictionary of equipment requirements
            
        Returns:
            Optional[str]: First equipment type
        """
        if not min_equipment_needed:
            return None
        
        first_key = next(iter(min_equipment_needed))
        
        if isinstance(first_key, (tuple, list)):
            return first_key[0] if first_key else None
        return first_key

    def _normalize_task_type(self, task: Task) -> TaskType:
        """Normalize task type using ProjectManager"""
        return ProjectManager.normalize_task_type(task.task_type)

    def _calculate_worker_duration(self, task: Task, crews: int, qty: float) -> float:
        """Calculate duration for worker-only tasks."""
        if task.resource_type not in self.workers:
            raise ValueError(f"Worker resource '{task.resource_type}' not found for task {task.id}")
        
        resource = self.workers[task.resource_type]
        base_prod = self._get_productivity_rate(resource, task.base_id, 1.0)
        daily_prod = base_prod * crews
        
        if daily_prod <= 0:
            raise ValueError(f"Non-positive worker productivity for {task.id}")
            
        return qty / daily_prod

    def _calculate_equipment_duration(self, task: Task, eq_alloc: Dict, qty: float) -> float:
        """Calculate duration for equipment-only tasks."""
        if not eq_alloc:
            raise ValueError(f"Equipment task {task.id} has no equipment specified")
        
        first_eq_type = self._get_first_equipment_type(task.min_equipment_needed)
        if not first_eq_type:
            raise ValueError(f"No equipment types found for task {task.id}")
        
        # Calculate total units for first equipment type
        total_units = 0
        if isinstance(first_eq_type, (tuple, list)):
            for eq_name in first_eq_type:
                total_units += eq_alloc.get(eq_name, 0)
        else:
            total_units = eq_alloc.get(first_eq_type, 0)
        
        if first_eq_type not in self.equipment:
            raise ValueError(f"Equipment '{first_eq_type}' not found for task {task.id}")
        
        resource = self.equipment[first_eq_type]
        base_prod = self._get_productivity_rate(resource, task.base_id, 1.0)
        daily_prod_total = base_prod * total_units
        
        if daily_prod_total <= 0:
            raise ValueError(f"Non-positive equipment productivity for {task.id}")
            
        return qty / daily_prod_total

    def _calculate_hybrid_duration(self, task: Task, crews: int, eq_alloc: Dict, qty: float) -> float:
        """Calculate duration for hybrid tasks (both workers and equipment)."""
        # Worker calculation
        if task.resource_type not in self.workers:
            raise ValueError(f"Worker resource '{task.resource_type}' not found for task {task.id}")
            
        worker_res = self.workers[task.resource_type]
        base_prod_worker = self._get_productivity_rate(worker_res, task.base_id, 1.0)
        daily_worker_prod = base_prod_worker * crews
        
        if daily_worker_prod <= 0:
            raise ValueError(f"Non-positive worker productivity for {task.id}")

        # Equipment calculation
        daily_equip_prod = 0
        if eq_alloc:
            first_eq_type = self._get_first_equipment_type(task.min_equipment_needed)
            if first_eq_type and first_eq_type in self.equipment:
                total_units = 0
                if isinstance(first_eq_type, (tuple, list)):
                    for eq_name in first_eq_type:
                        total_units += eq_alloc.get(eq_name, 0)
                else:
                    total_units = eq_alloc.get(first_eq_type, 0)
                
                eq_res = self.equipment[first_eq_type]
                base_prod_eq = self._get_productivity_rate(eq_res, task.base_id, 1.0)
                daily_equip_prod = base_prod_eq * total_units * getattr(eq_res, 'efficiency', 1.0)
        
        # Use bottleneck (longer duration)
        duration_worker = qty / daily_worker_prod if daily_worker_prod > 0 else float('inf')
        duration_equip = qty / daily_equip_prod if daily_equip_prod > 0 else float('inf')
        
        return max(duration_worker, duration_equip)

    def calculate_duration(self, task: Task, allocated_crews: int = None, 
                          allocated_equipments: dict = None) -> int:
        """
        Calculate workdays using actual allocated resources and duration method.
        Uses project configuration for acceleration and shift factors.
        
        Args:
            task: Task to calculate duration for
            allocated_crews: Number of crews allocated
            allocated_equipments: Equipment allocations
            
        Returns:  
            int: Duration in workdays (rounded up)
        """
        # Get task's duration method
        duration_method = ProjectManager.normalize_duration_method(task.duration_method)
        
        # Convert DurationMethod enum to string if needed
        if hasattr(duration_method, 'value'):
            duration_method_str = duration_method.value
        else:
            duration_method_str = str(duration_method)
        
        logger.debug(f"Calculating duration for task {task.id} using method: {duration_method_str}")
        
        # Handle FIXED duration method
        if duration_method_str == "FIXED":
            # Apply acceleration factor from project config
            acceleration = self.acceleration_factors.get(task.discipline, self.default_acceleration)
            duration = task.base_duration / acceleration
            logger.debug(f"Task {task.id}: Using fixed duration = {task.base_duration} days, accelerated to {duration}")
            return max(1, int(math.ceil(duration)))
        
        # Get quantity for quantity-based or resource-based calculations
        qty = self._get_quantity(task)
        
        # Handle QUANTITY_BASED duration method
        if duration_method_str == "QUANTITY_BASED":
            unit_duration = getattr(task, "unit_duration", 1)
            duration = unit_duration * qty
            
            # Apply acceleration factor
            acceleration = self.acceleration_factors.get(task.discipline, self.default_acceleration)
            duration = duration / acceleration
            
            logger.debug(f"Task {task.id}: Quantity-based duration = {unit_duration} * {qty} = {duration} days")
            return max(1, int(math.ceil(duration)))
        
        # Handle RESOURCE_BASED duration method
        if duration_method_str == "RESOURCE_BASED":
            crews = allocated_crews if allocated_crews is not None else max(1, task.min_crews_needed)
            eq_alloc = allocated_equipments if allocated_equipments is not None else (task.min_equipment_needed or {})

            # Normalize task type
            task_type = self._normalize_task_type(task)
            
            # Calculate base duration based on task type
            if task_type == TaskType.WORKER:
                duration = self._calculate_worker_duration(task, crews, qty)
            elif task_type == TaskType.EQUIPMENT:
                duration = self._calculate_equipment_duration(task, eq_alloc, qty)
            elif task_type == TaskType.HYBRID:
                duration = self._calculate_hybrid_duration(task, crews, eq_alloc, qty)
            elif task_type == TaskType.SUPERVISION:
                # Supervision tasks are fixed duration
                duration = task.base_duration
            else: 
                raise ValueError(f"Unknown task_type: {task_type}")

            # Apply shift factors from project config
            shift_factor = self.shift_factor
            duration = duration / shift_factor
            
            # Apply acceleration factor from project config
            acceleration = self.acceleration_factors.get(task.discipline, self.default_acceleration)
            duration = duration / acceleration
            
            # Apply floor acceleration (experience factor)
            if task.floor > 1:
                duration *= 0.98 ** (task.floor - 1)

            # Validate and finalize duration
            if not isinstance(duration, (int, float)) or math.isnan(duration) or math.isinf(duration):
                raise ValueError(f"Invalid duration for task {task.id}: {duration!r}")

            duration = float(duration)
            if duration <= 0:
                logger.warning(f"Non-positive duration for task {task.id}. Setting to 1 day.")
                duration = 1.0

            duration_days = int(math.ceil(duration))
            logger.debug(f"Task {task.id} resource-based duration: {duration_days} days")
            
            return max(1, duration_days)
        
        # Fallback for unknown duration method
        logger.warning(f"Unknown duration method '{duration_method_str}' for task {task.id}. Using fixed duration.")
        return max(1, int(math.ceil(task.base_duration)))