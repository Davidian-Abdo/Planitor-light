"""
Enhanced Task Generator with Template Compatibility and Shared Logic
Uses centralized utilities and ProjectManager for configuration
"""

import logging
from typing import Dict, List, Set, Optional, Any, Tuple
import pandas as pd
import ast
from defaults.domain_models import Task, BaseTask, TaskType, TaskStatus, DurationMethod
from utils.file_utils import FileHandler
from services.project_manager import ProjectManager

logger = logging.getLogger(__name__)

class TaskGenerator:
    """Professional task generator with template support"""
    
    @staticmethod
    def generate_task_combinations(
        base_tasks_dict: Dict[str, BaseTask],
        zones_floors: Dict[str, int],
        discipline_zone_cfg: Optional[Dict[str, List[List[str]]]] = None,
        include_all_combinations: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate task combinations for template generation or task creation.
        This is the CORE LOGIC used by both template manager and task generator.
        
        Args:
            base_tasks_dict: Dictionary of BaseTask objects
            zones_floors: Dictionary {zone_name: max_floors}
            discipline_zone_cfg: Optional zone sequence per discipline
            include_all_combinations: If True, include all combos (for templates).
                                    If False, apply filtering (for actual task generation)
        
        Returns:
            List of dictionaries with task combination details
        """
        discipline_zone_cfg = discipline_zone_cfg or {}
        combinations = []
        
        for base_id, base_task in base_tasks_dict.items():
            if not getattr(base_task, "included", True) and not include_all_combinations:
                continue
            
            discipline = base_task.discipline
            
            # Get allowed zones for this discipline
            allowed_zones = TaskGenerator._get_allowed_zones_for_discipline(
                discipline, discipline_zone_cfg, zones_floors
            )
            
            for zone in allowed_zones:
                max_floor = zones_floors[zone]
                
                if getattr(base_task, "repeat_on_floor", True):
                    # Generate for each floor
                    for floor in range(0, max_floor + 1):
                        combinations.append({
                            'base_id': base_id,
                            'discipline': discipline,
                            'zone': zone,
                            'floor': floor,
                            'repeat_on_floor': True,
                            'base_task': base_task
                        })
                else:
                    # Only ground floor
                    combinations.append({
                        'base_id': base_id,
                        'discipline': discipline,
                        'zone': zone,
                        'floor': 0,
                        'repeat_on_floor': False,
                        'base_task': base_task
                    })
        
        return combinations
    
    @staticmethod
    def _get_allowed_zones_for_discipline(
        discipline: str, 
        discipline_zone_cfg: Dict[str, List[List[str]]], 
        zones_floors: Dict[str, int]
    ) -> List[str]:
        """Get allowed zones for a discipline with validation"""
        if discipline in discipline_zone_cfg:
            allowed_zones = []
            for group in discipline_zone_cfg[discipline]:
                allowed_zones.extend(group)
        else:
            allowed_zones = list(zones_floors.keys())
        
        # Filter zones that exist in project
        return [z for z in allowed_zones if z in zones_floors]
    
    @staticmethod
    def _discipline_short(discipline: str) -> str:
        """Create a short code for the discipline"""
        clean = "".join(c for c in discipline if c.isalnum())
        return (clean[:4] or discipline).upper()
    
    @staticmethod
    def generate_tasks(
        base_tasks_dict: Dict[str, BaseTask],
        zones_floors: Dict[str, int],
        discipline_zone_cfg: Optional[Dict[str, List[List[str]]]] = None,
        quantity_matrix: Optional[Dict] = None,
        project_config: Optional[Dict] = None
    ) -> List[Task]:
        """
        Expand base_tasks into concrete Task objects with zone group filtering and duration method support.
        
        discipline_zone_cfg format: {discipline: [[zone1, zone2], [zone3]]}
        quantity_matrix format: {task_id: {floor: {zone: quantity}}}
        project_config: Project configuration for acceleration factors
        """
        discipline_zone_cfg = discipline_zone_cfg or {}
        quantity_matrix = quantity_matrix or {}
        project_config = project_config or {}
        
        # Get task combinations using shared logic
        combinations = TaskGenerator.generate_task_combinations(
            base_tasks_dict, zones_floors, discipline_zone_cfg, include_all_combinations=False
        )
        
        if not combinations:
            return []
        
        # Generate tasks from combinations
        tasks = TaskGenerator._create_tasks_from_combinations(
            combinations, quantity_matrix, discipline_zone_cfg, project_config
        )
        
        # Compute dependencies
        TaskGenerator._compute_dependencies(tasks, base_tasks_dict, discipline_zone_cfg)
        
        # Log statistics
        TaskGenerator._log_generation_statistics(tasks, quantity_matrix)
        
        return tasks
    
    @staticmethod
    def _create_tasks_from_combinations(
        combinations: List[Dict[str, Any]],
        quantity_matrix: Dict,
        discipline_zone_cfg: Dict[str, List[List[str]]],
        project_config: Dict
    ) -> List[Task]:
        """Create Task objects from combinations with project configuration"""
        tasks = []
        counters: Dict[Tuple[str, str, int], int] = {}
        discipline_short_map = {}
        
        # Get acceleration factors from project config
        acceleration_factors = project_config.get('acceleration', {})
        
        for combo in combinations:
            base_id = combo['base_id']
            discipline = combo['discipline']
            zone = combo['zone']
            floor = combo['floor']
            base_task = combo['base_task']
            
            # Create discipline short code
            if discipline not in discipline_short_map:
                discipline_short_map[discipline] = TaskGenerator._discipline_short(discipline)
            
            # Create unique counter
            key = (zone, discipline_short_map[discipline], floor)
            counters[key] = counters.get(key, 0) + 1
            counter = counters[key]
            
            task_id = f"{discipline_short_map[discipline]}-{zone}-F{floor}-{counter:02d}"
            
            # Get quantity from matrix
            quantity = TaskGenerator._get_quantity_from_matrix(
                base_id, floor, zone, quantity_matrix
            )
            
            # Calculate duration with acceleration factor
            acceleration_factor = acceleration_factors.get(discipline, 1.0)
            base_duration = TaskGenerator._calculate_task_duration(base_task, quantity, acceleration_factor)
            
            # Normalize task type using ProjectManager
            task_type = ProjectManager.normalize_task_type(base_task.task_type)
            
            # Create task
            t = Task(
                id=task_id,
                base_id=base_id,
                name=base_task.name,
                base_duration=base_duration,
                duration_method=base_task.duration_method,
                unit_duration=getattr(base_task, "unit_duration", 1),
                discipline=discipline,
                sub_discipline=getattr(base_task, "sub_discipline", "General"),
                zone=zone,
                floor=floor,
                resource_type=base_task.resource_type,
                task_type=task_type,
                min_crews_needed=getattr(base_task, "min_crews_needed", 1),
                min_equipment_needed=getattr(base_task, "min_equipment_needed", {}) or {},
                predecessors=[],  # Will be filled later
                cross_floor_links=getattr(base_task, "cross_floor_links", []) or [],
                quantity=quantity,
                allocated_crews=0,
                allocated_equipment={},
                status=TaskStatus.PLANNED,
                risk_factor=getattr(base_task, "risk_factor", 1.0),
                delay=getattr(base_task, "delay", 0),
                weather_sensitive=getattr(base_task, "weather_sensitive", False),
                quality_gate=getattr(base_task, "quality_gate", False),
                included=getattr(base_task, "included", True)
            )
            tasks.append(t)
        
        return tasks
    
    @staticmethod
    def _get_quantity_from_matrix(base_id: str, floor: int, zone: str, quantity_matrix: Dict) -> float:
        """Get quantity from matrix with fallback"""
        if base_id in quantity_matrix:
            if floor in quantity_matrix[base_id]:
                if zone in quantity_matrix[base_id][floor]:
                    return float(quantity_matrix[base_id][floor][zone])
        return 0.0
    
    @staticmethod
    def _calculate_task_duration(base_task: BaseTask, quantity: float, acceleration_factor: float = 1.0) -> int:
        """Calculate task duration based on method, quantity, and acceleration"""
        if base_task.duration_method == DurationMethod.QUANTITY_BASED and quantity > 0:
            unit_duration = getattr(base_task, 'unit_duration', 1)
            duration = max(1, int(unit_duration * quantity))
        else:
            duration = base_task.base_duration
        
        # Apply acceleration factor
        if acceleration_factor != 1.0:
            duration = max(1, int(duration / acceleration_factor))
        
        return duration
    
    @staticmethod
    def _compute_dependencies(
        tasks: List[Task], 
        base_tasks_dict: Dict[str, BaseTask],
        discipline_zone_cfg: Dict[str, List[List[str]]]
    ):
        """Compute task dependencies"""
        # Build lookups
        tasks_by_triplet = {(t.base_id, t.zone, t.floor): t for t in tasks}
        discipline_groups_map = discipline_zone_cfg
        zone_group_index = TaskGenerator._build_zone_group_index(discipline_zone_cfg)
        
        for task in tasks:
            base_task = base_tasks_dict.get(task.base_id)
            if not base_task:
                continue
            
            preds = set()
            
            # 1) Regular declared predecessors
            preds.update(TaskGenerator._get_regular_predecessors(
                task, base_task, base_tasks_dict, tasks_by_triplet
            ))
            
            # 2) Cross-floor links
            preds.update(TaskGenerator._get_cross_floor_predecessors(
                task, base_task, tasks_by_triplet
            ))
            
            # 3) Same-task vertical dependency
            preds.update(TaskGenerator._get_vertical_predecessors(
                task, tasks_by_triplet
            ))
            
            # 4) Discipline group sequencing
            preds.update(TaskGenerator._get_group_sequencing_predecessors(
                task, zone_group_index, discipline_groups_map, tasks_by_triplet
            ))
            
            # Remove self references
            preds.discard(task.id)
            task.predecessors = sorted(list(preds))
    
    @staticmethod
    def _get_regular_predecessors(task, base_task, base_tasks_dict, tasks_by_triplet) -> Set[str]:
        """Get regular predecessors from base task"""
        preds = set()
        for pred_base in getattr(base_task, "predecessors", []) or []:
            pred_floor = getattr(base_tasks_dict.get(pred_base, {}), "predecessor_floor_offset", 0) + task.floor
            if pred_floor < 0:
                continue
            cand = tasks_by_triplet.get((pred_base, task.zone, pred_floor))
            if cand:
                preds.add(cand.id)
        return preds
    
    @staticmethod
    def _get_cross_floor_predecessors(task, base_task, tasks_by_triplet) -> Set[str]:
        """Get cross-floor predecessors"""
        preds = set()
        for pred_base in getattr(task, "cross_floor_links", []) or []:
            pred_floor = task.floor - 1  # Look for predecessor ONE FLOOR BELOW
            if pred_floor >= 0:
                cand = tasks_by_triplet.get((pred_base, task.zone, pred_floor))
                if cand:
                    preds.add(cand.id)
                    logger.debug(f"Added cross-floor link: {task.id} -> {cand.id} (floor {pred_floor})")
        return preds
    
    @staticmethod
    def _get_vertical_predecessors(task, tasks_by_triplet) -> Set[str]:
        """Get vertical predecessors (same task on previous floor)"""
        preds = set()
        if task.floor > 0:
            prev = tasks_by_triplet.get((task.base_id, task.zone, task.floor - 1))
            if prev:
                preds.add(prev.id)
        return preds
    
    @staticmethod
    def _get_group_sequencing_predecessors(task, zone_group_index, discipline_groups_map, tasks_by_triplet) -> Set[str]:
        """Get group sequencing predecessors"""
        preds = set()
        gi = zone_group_index.get((task.discipline, task.zone), None)
        if gi is not None and gi > 0:
            prev_group = discipline_groups_map.get(task.discipline, [])[gi - 1]
            for prev_zone in prev_group:
                cand = tasks_by_triplet.get((task.base_id, prev_zone, task.floor))
                if cand:
                    preds.add(cand.id)
        return preds
    
    @staticmethod
    def _build_zone_group_index(discipline_zone_cfg: Dict) -> Dict[Tuple[str, str], int]:
        """Build zone group index lookup"""
        zone_group_index = {}
        for disc, groups in discipline_zone_cfg.items():
            for gi, group in enumerate(groups):
                for z in group:
                    zone_group_index[(disc, z)] = gi
        return zone_group_index
    
    @staticmethod
    def _log_generation_statistics(tasks: List[Task], quantity_matrix: Dict):
        """Log generation statistics"""
        logger.info(f"Generated {len(tasks)} tasks with discipline sequencing applied")
        
        # Duration method distribution
        duration_method_counts = {}
        for t in tasks:
            method = t.duration_method.value if hasattr(t.duration_method, 'value') else str(t.duration_method)
            duration_method_counts[method] = duration_method_counts.get(method, 0) + 1
        logger.info(f"Duration method distribution: {duration_method_counts}")
        
        # Quantity statistics
        total_quantity = sum(t.quantity for t in tasks)
        logger.info(f"Total quantity across all tasks: {total_quantity:.2f}")
    
    @staticmethod
    def dataframe_to_basetasks(df: pd.DataFrame) -> Dict[str, BaseTask]:
        """Convert DataFrame to BaseTask dictionary for compatibility"""
        return TaskGenerator._parse_dataframe_to_basetasks(df)
    
    @staticmethod
    def _parse_dataframe_to_basetasks(df: pd.DataFrame) -> Dict[str, BaseTask]:
        """Parse DataFrame to BaseTask objects"""
        base_tasks = {}
        
        for _, row in df.iterrows():
            try:
                task = TaskGenerator._create_basetask_from_row(row)
                if task:
                    base_tasks[task.id] = task
            except Exception as e:
                logger.warning(f"Failed to convert task {row.get('id', 'unknown')}: {e}")
                continue
        
        return base_tasks
    
    @staticmethod
    def _create_basetask_from_row(row) -> Optional[BaseTask]:
        """Create BaseTask from DataFrame row"""
        task_id = str(row.get('id', '')).strip()
        if not task_id:
            return None
        
        # Parse duration method using ProjectManager
        duration_method = ProjectManager.normalize_duration_method(row.get('duration_method', 'FIXED'))
        
        # Parse task type using ProjectManager
        task_type = ProjectManager.normalize_task_type(row.get('task_type', 'WORKER'))
        
        # Parse boolean fields
        repeat_on_floor = TaskGenerator._parse_bool(row.get('repeat_on_floor', True))
        weather_sensitive = TaskGenerator._parse_bool(row.get('weather_sensitive', False))
        quality_gate = TaskGenerator._parse_bool(row.get('quality_gate', False))
        included = TaskGenerator._parse_bool(row.get('included', True))
        
        # Parse dictionary fields
        min_equipment = TaskGenerator._parse_dict_field(row.get('min_equipment_needed'))
        predecessors = TaskGenerator._parse_list_field(row.get('predecessors'))
        cross_floor_links = TaskGenerator._parse_list_field(row.get('cross_floor_links'))
        
        return BaseTask(
            id=task_id,
            name=str(row.get('name', task_id)),
            discipline=str(row.get('discipline', 'General')),
            sub_discipline=str(row.get('sub_discipline', 'General')),
            base_duration=int(row.get('base_duration', 1)),
            duration_method=duration_method,
            unit_duration=int(row.get('unit_duration', 1)),
            resource_type=str(row.get('resource_type', 'worker')),
            task_type=task_type,
            min_crews_needed=int(row.get('min_crews_needed', 1)),
            min_equipment_needed=min_equipment,
            predecessors=predecessors,
            cross_floor_links=cross_floor_links,
            repeat_on_floor=repeat_on_floor,
            delay=int(row.get('delay', 0)),
            weather_sensitive=weather_sensitive,
            quality_gate=quality_gate,
            included=included
        )
    
    @staticmethod
    def _parse_bool(value, default: bool = True) -> bool:
        """Parse boolean value"""
        if isinstance(value, str):
            return value.lower() in ['true', 'yes', '1', 't']
        return bool(value) if value is not None else default
    
    @staticmethod
    def _parse_dict_field(value) -> dict:
        """Parse dictionary field"""
        if not value or pd.isna(value):
            return {}
        
        try:
            if isinstance(value, str):
                return ast.literal_eval(value)
            elif isinstance(value, dict):
                return value
        except:
            pass
        
        return {}
    
    @staticmethod
    def _parse_list_field(value) -> list:
        """Parse list field"""
        if not value or pd.isna(value):
            return []
        
        try:
            if isinstance(value, str):
                return ast.literal_eval(value)
            elif isinstance(value, list):
                return value
        except:
            pass
        
        return []

# Convenience functions for backward compatibility
def generate_tasks(*args, **kwargs):
    """Legacy function for backward compatibility"""
    return TaskGenerator.generate_tasks(*args, **kwargs)

def dataframe_to_basetasks(*args, **kwargs):
    """Legacy function for backward compatibility"""
    return TaskGenerator.dataframe_to_basetasks(*args, **kwargs)

def generate_task_combinations(*args, **kwargs):
    """Legacy function for backward compatibility"""
    return TaskGenerator.generate_task_combinations(*args, **kwargs)