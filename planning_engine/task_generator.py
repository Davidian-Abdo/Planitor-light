"""
Enhanced Task Generator with Template Compatibility
"""

import logging
from typing import Dict, List, Set, Optional, Any, Tuple
from datetime import datetime
import pandas as pd
from defaults.domain_models import Task, BaseTask, TaskType, TaskStatus, DurationMethod

logger = logging.getLogger(__name__)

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
        if discipline in discipline_zone_cfg:
            allowed_zones = []
            for group in discipline_zone_cfg[discipline]:
                allowed_zones.extend(group)
        else:
            allowed_zones = list(zones_floors.keys())
        
        # Filter zones that exist in project
        allowed_zones = [z for z in allowed_zones if z in zones_floors]
        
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

def _discipline_short(discipline: str) -> str:
    """Create a short code for the discipline"""
    clean = "".join(c for c in discipline if c.isalnum())
    return (clean[:4] or discipline).upper()

def generate_tasks(
    base_tasks_dict: Dict[str, BaseTask],
    zones_floors: Dict[str, int],
    ground_disciplines: Optional[Set[str]] = None,
    discipline_zone_cfg: Optional[Dict[str, List[List[str]]]] = None,
    quantity_matrix: Optional[Dict] = None
) -> List[Task]:
    """
    Expand base_tasks into concrete Task objects with zone group filtering and duration method support.
    
    discipline_zone_cfg format: {discipline: [[zone1, zone2], [zone3]]}
    quantity_matrix format: {task_id: {floor: {zone: quantity}}}
    """
    ground_disciplines = ground_disciplines or set()
    discipline_zone_cfg = discipline_zone_cfg or {}
    quantity_matrix = quantity_matrix or {}
    
    # Build registry to validate existence of generated ids quickly
    task_ids_registry = set()
    
    # We'll generate tasks and collect them; then compute dependencies including group sequencing
    tasks: List[Task] = []
    
    # counters per (zone, discipline, floor) to make unique suffix
    counters: Dict[Tuple[str, str, int], int] = {}
    
    # Precompute discipline short forms
    discipline_short_map = {}
    for base_id, base_task in base_tasks_dict.items():
        discipline_short_map.setdefault(base_task.discipline, _discipline_short(base_task.discipline))
    
    # Get task combinations using the shared logic
    combinations = generate_task_combinations(
        base_tasks_dict, zones_floors, discipline_zone_cfg, include_all_combinations=False
    )
    
    for combo in combinations:
        base_id = combo['base_id']
        discipline = combo['discipline']
        zone = combo['zone']
        floor = combo['floor']
        base_task = combo['base_task']
        
        key = (zone, discipline_short_map[discipline], floor)
        counters[key] = counters.get(key, 0) + 1
        counter = counters[key]
        
        task_id = f"{discipline_short_map[discipline]}-{zone}-F{floor}-{counter:02d}"
        task_ids_registry.add(task_id)
        
        # Get quantity from matrix if available
        quantity = 0.0
        if base_id in quantity_matrix:
            if floor in quantity_matrix[base_id]:
                if zone in quantity_matrix[base_id][floor]:
                    quantity = float(quantity_matrix[base_id][floor][zone])
        
        # Calculate duration if quantity-based
        base_duration = base_task.base_duration
        if base_task.duration_method == DurationMethod.QUANTITY_BASED and quantity > 0:
            unit_duration = getattr(base_task, 'unit_duration', 1)
            base_duration = unit_duration * quantity
        
        # Create task object with duration method support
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
            task_type=base_task.task_type if isinstance(base_task.task_type, TaskType) else TaskType[base_task.task_type.upper()] if isinstance(base_task.task_type, str) else TaskType.WORKER,
            min_crews_needed=getattr(base_task, "min_crews_needed", 1),
            min_equipment_needed=getattr(base_task, "min_equipment_needed", {}) or {},
            predecessors=[],  # fill later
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
    
    # Helper to find generated task_id for a base_task id in a given zone/floor
    def gen_task_id_for(base_id: str, zone: str, floor: int, discipline_short: str) -> Optional[str]:
        for t in tasks:
            if t.base_id == base_id and t.zone == zone and t.floor == floor:
                return t.id
        return None
    
    # Build a lookup for tasks by (base_id, zone, floor)
    tasks_by_triplet = {}
    for t in tasks:
        tasks_by_triplet[(t.base_id, t.zone, t.floor)] = t
    
    # Build mapping discipline -> groups (sequence)
    discipline_groups_map = {}
    for disc, groups in discipline_zone_cfg.items():
        discipline_groups_map[disc] = groups
    
    # Build reverse lookup: zone -> group index per discipline
    zone_group_index = {}  # (discipline, zone) -> group_idx
    for disc, groups in discipline_groups_map.items():
        for gi, group in enumerate(groups):
            for z in group:
                zone_group_index[(disc, z)] = gi
    
    # Compute predecessors
    for t in tasks:
        base_task = base_tasks_dict.get(t.base_id)
        if not base_task:
            continue
        
        preds = set()
        
        # 1) Regular declared predecessors (same zone, same floor)
        for pred_base in getattr(base_task, "predecessors", []) or []:
            pred_floor = getattr(base_tasks_dict.get(pred_base, {}), "predecessor_floor_offset", 0) + t.floor
            if pred_floor < 0:
                continue
            cand = tasks_by_triplet.get((pred_base, t.zone, pred_floor))
            if cand:
                preds.add(cand.id)
        
        # 2) cross_floor_links
        for pred_base in getattr(t, "cross_floor_links", []) or []:
            pred_floor = t.floor - 1  # Look for predecessor ONE FLOOR BELOW
            if pred_floor >= 0:
                cand = tasks_by_triplet.get((pred_base, t.zone, pred_floor))
                if cand:
                    preds.add(cand.id)
                    logger.debug(f"Added cross-floor link: {t.id} -> {cand.id} (floor {pred_floor})")
        
        # 3) same-task vertical dependency (previous floor)
        if t.floor > 0 and getattr(base_task, "vertical_workflow", True) and getattr(base_task, "cross_floor_repetition", True):
            prev = tasks_by_triplet.get((t.base_id, t.zone, t.floor - 1))
            if prev:
                preds.add(prev.id)
        
        # 4) discipline group sequencing (Rule: group N+1 depends on ALL tasks in group N)
        gi = zone_group_index.get((t.discipline, t.zone), None)
        if gi is not None and gi > 0:
            prev_group = discipline_groups_map.get(t.discipline, [])[gi - 1]
            for prev_zone in prev_group:
                cand = tasks_by_triplet.get((t.base_id, prev_zone, t.floor))
                if cand:
                    preds.add(cand.id)
        
        # Remove self references
        preds.discard(t.id)
        t.predecessors = sorted(list(preds))
    
    # Log statistics including duration method distribution
    logger.info(f"Generated {len(tasks)} tasks with discipline sequencing applied")
    
    # Log duration method distribution
    duration_method_counts = {}
    for t in tasks:
        method = t.duration_method.value if hasattr(t.duration_method, 'value') else str(t.duration_method)
        duration_method_counts[method] = duration_method_counts.get(method, 0) + 1
    
    logger.info(f"Duration method distribution: {duration_method_counts}")
    
    # Log zone filtering statistics
    for discipline in discipline_zone_cfg:
        discipline_tasks = [t for t in tasks if t.discipline == discipline]
        zones_with_tasks = set(t.zone for t in discipline_tasks)
        logger.info(f"Discipline '{discipline}': {len(discipline_tasks)} tasks across {len(zones_with_tasks)} zones")
    
    # Log quantity statistics
    total_quantity = sum(t.quantity for t in tasks)
    logger.info(f"Total quantity across all tasks: {total_quantity:.2f}")
    
    return tasks

def dataframe_to_basetasks(df: pd.DataFrame) -> Dict[str, BaseTask]:
    """
    Convert DataFrame to BaseTask dictionary for compatibility.
    Used by template manager and schedule generator.
    """
    base_tasks = {}
    
    for _, row in df.iterrows():
        try:
            task_id = str(row.get('id', '')).strip()
            if not task_id:
                continue
            
            # Parse duration method
            duration_method_str = str(row.get('duration_method', 'FIXED')).upper()
            try:
                duration_method = DurationMethod[duration_method_str]
            except KeyError:
                duration_method = DurationMethod.FIXED
            
            # Parse task type
            task_type_str = str(row.get('task_type', 'WORKER')).upper()
            try:
                task_type = TaskType[task_type_str]
            except KeyError:
                task_type = TaskType.WORKER
            
            # Parse boolean fields
            def parse_bool(value, default=True):
                if isinstance(value, str):
                    return value.lower() in ['true', 'yes', '1']
                return bool(value) if not pd.isna(value) else default
            
            # Parse dictionary fields
            import ast
            min_equipment = {}
            if 'min_equipment_needed' in row and pd.notna(row['min_equipment_needed']):
                try:
                    if isinstance(row['min_equipment_needed'], str):
                        min_equipment = ast.literal_eval(row['min_equipment_needed'])
                except:
                    min_equipment = {}
            
            predecessors = []
            if 'predecessors' in row and pd.notna(row['predecessors']):
                try:
                    if isinstance(row['predecessors'], str):
                        predecessors = ast.literal_eval(row['predecessors'])
                except:
                    predecessors = []
            
            cross_floor_links = []
            if 'cross_floor_links' in row and pd.notna(row['cross_floor_links']):
                try:
                    if isinstance(row['cross_floor_links'], str):
                        cross_floor_links = ast.literal_eval(row['cross_floor_links'])
                except:
                    cross_floor_links = []
            
            base_task = BaseTask(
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
                repeat_on_floor=parse_bool(row.get('repeat_on_floor', True)),
                delay=int(row.get('delay', 0)),
                weather_sensitive=parse_bool(row.get('weather_sensitive', False)),
                quality_gate=parse_bool(row.get('quality_gate', False)),
                included=parse_bool(row.get('included', True))
            )
            base_tasks[task_id] = base_task
            
        except Exception as e:
            logger.warning(f"Failed to convert task {row.get('id', 'unknown')}: {e}")
            continue
    
    return base_tasks