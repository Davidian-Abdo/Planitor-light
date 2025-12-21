"""
Enhanced Domain Models for Primavera-Level Construction Planning
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum

class ProductivityUnit(Enum):
    PER_HOUR = "per_hour"
    PER_DAY = "per_day"
    PER_SHIFT = "per_shift"
    PER_CREW_DAY = "per_crew_day"
    PER_UNIT = "per_unit"
    PER_TRIP = "per_trip"

class FloorScope(Enum):
    ALL = "all"              # 0..max_floor
    GROUND_ONLY = "ground_only"  # floor 0
    ROOFTOP_ONLY = "rooftop_only"  # floor = max_floor
    BASEMENT = "basement"    # negative floors: -1, -2, ...
    NONE = "none"            # no floor dimension (e.g., façade)
    MULTI_BASEMENT = "multi_basement"  # multiple basement levels

class TaskComplexity(Enum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    VERY_COMPLEX = "very_complex"

class TaskType(Enum):
    WORKER = "worker"
    EQUIPMENT = "equipment"
    MATERIAL = "material"
    HYBRID = "hybrid"
    SUPERVISION = "supervision"
    MANAGEMENT = "management"
    QUALITY = "quality"
    SAFETY = "safety"

class TaskStatus(Enum):
    PLANNED = "planned"
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DELAYED = "delayed"
    ON_HOLD = "on_hold"
    CANCELLED = "cancelled"

class DurationMethod(Enum):
    FIXED = "FIXED"
    RESOURCE_BASED = "RESOURCE_BASED"
    QUANTITY_BASED = "QUANTITY_BASED"
    CPM = "CPM"  # Critical Path Method
    PERT = "PERT"  # Program Evaluation Review Technique

@dataclass
class BaseTask:
    """Enhanced BaseTask for Primavera-level planning"""
    id: str
    name: str
    discipline: str
    sub_discipline: str
    base_duration: int
    duration_method: DurationMethod
    unit_duration: Optional[int]
    resource_type: str
    task_type: TaskType 
    min_crews_needed: int = 1
    max_crews_allowed: int = 25
    min_equipment_needed: Dict[str, int] = field(default_factory=dict)
    max_equipment_allowed: Dict[str, int] = field(default_factory=dict)
    predecessors: List[str] = field(default_factory=list)
    successor_tasks: List[str] = field(default_factory=list)
    cross_floor_links: List[str] = field(default_factory=list)
    repeat_on_floor: bool = True
    floor_scope: FloorScope = FloorScope.ALL
    basement_levels: int = 0
    delay: int = 0
    weather_sensitive: bool = False
    quality_gate: bool = False
    safety_checkpoint: bool = False
    included: bool = True
    complexity: TaskComplexity = TaskComplexity.MEDIUM
    risk_factor: float = 1.0
    learning_curve_factor: float = 1.0
    productivity_factor: float = 1.0
    constraints: List[str] = field(default_factory=list)  # ['start_no_earlier', 'finish_no_later', etc.]
    calendar_id: str = "default"
    cost_code: str = ""
    wbs_code: str = ""  # Work Breakdown Structure code

@dataclass
class Task:
    """Enhanced Task for Primavera-level scheduling"""
    id: str
    base_id: str
    name: str
    discipline: str
    sub_discipline: str
    zone: str
    floor: int
    base_duration: int
    duration_method: DurationMethod
    unit_duration: Optional[int]
    resource_type: str
    task_type: TaskType
    min_crews_needed: int
    max_crews_allowed: int
    min_equipment_needed: Dict[str, int]
    max_equipment_allowed: Dict[str, int]
    predecessors: List[str]
    successor_tasks: List[str] = field(default_factory=list)
    cross_floor_links: List[str] = field(default_factory=list)
    quantity: float = 0.0
    allocated_crews: int = 0
    allocated_equipment: Dict[str, int] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PLANNED
    risk_factor: float = 1.0
    learning_curve_factor: float = 1.0
    productivity_factor: float = 1.0
    delay: int = 0
    weather_sensitive: bool = False
    quality_gate: bool = False
    safety_checkpoint: bool = False
    included: bool = True
    constraints: List[str] = field(default_factory=list)
    calendar_id: str = "default"
    cost_code: str = ""
    wbs_code: str = ""
    floor_label: str = ""  # B1, B2, GF, L1, L2, Roof, etc.
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    actual_duration: Optional[int] = None
    percent_complete: float = 0.0
    early_start: Optional[datetime] = None
    early_finish: Optional[datetime] = None
    late_start: Optional[datetime] = None
    late_finish: Optional[datetime] = None
    total_float: float = 0.0
    free_float: float = 0.0
    is_critical: bool = False

@dataclass
class WorkerResource:
    """Enhanced worker resource with productivity units"""
    name: str
    count: int
    hourly_rate: float
    productivity_rates: Dict[str, float] = field(default_factory=dict)
    productivity_unit: ProductivityUnit = ProductivityUnit.PER_DAY
    productivity_variability: float = 0.1  # ±10% variability
    hours_per_day: float = 8.0
    shifts_per_day: float = 1.0
    skills: List[str] = field(default_factory=list)
    qualifications: List[str] = field(default_factory=list)
    max_crews: Dict[str, int] = field(default_factory=dict)
    efficiency: float = 1.0
    utilization_rate: float = 0.85  # 85% utilization
    overtime_factor: float = 1.5
    night_shift_factor: float = 0.8
    productivity_factors: Dict[str, float] = field(default_factory=dict)  # Factors by task type
    cost_per_day: Optional[float] = None
    cost_per_hour: Optional[float] = None

    def __post_init__(self):
        if self.cost_per_day is None:
            self.cost_per_day = self.hourly_rate * self.hours_per_day
        if self.cost_per_hour is None:
            self.cost_per_hour = self.hourly_rate

@dataclass
class EquipmentResource:
    """Enhanced equipment resource with productivity units"""
    name: str
    count: int
    hourly_rate: float
    productivity_rates: Dict[str, float] = field(default_factory=dict)
    productivity_unit: ProductivityUnit = ProductivityUnit.PER_DAY
    hours_per_day: float = 8.0
    shifts_per_day: float = 1.0
    type: str = "general"
    category: str = "heavy"  # heavy, medium, light, specialized
    max_equipment: Dict[str, int] = field(default_factory=dict)
    efficiency: float = 1.0
    utilization_rate: float = 0.75  # 75% utilization
    maintenance_factor: float = 0.95  # 5% downtime for maintenance
    fuel_consumption: Optional[float] = None  # liters/hour
    operator_required: bool = True
    operator_type: Optional[str] = None
    productivity_factors: Dict[str, float] = field(default_factory=dict)
    cost_per_day: Optional[float] = None
    cost_per_hour: Optional[float] = None

    def __post_init__(self):
        if self.cost_per_day is None:
            self.cost_per_day = self.hourly_rate * self.hours_per_day
        if self.cost_per_hour is None:
            self.cost_per_hour = self.hourly_rate