"""
Enhanced Task Generator with Floor-Scope Model for Primavera-Level Planning
"""
import logging
from typing import Dict, List, Set, Optional, Any, Tuple
import pandas as pd
import ast
from defaults.domain_models import Task, BaseTask, TaskType, TaskStatus, DurationMethod, FloorScope
from utils.file_utils import FileHandler
from services.project_manager import ProjectManager

logger = logging.getLogger(__name__)

class TaskGenerator:
    """Professional task generator with floor-scope support"""
    
    @staticmethod
    def generate_task_combinations(
        base_tasks_dict: Dict[str, BaseTask],
        zones_floors: Dict[str, int],
        discipline_zone_cfg: Optional[Dict[str, List[List[str]]]] = None,
        zone_discipline_exclusions: Optional[Dict[str, List[str]]] = None,
        include_all_combinations: bool = True,
        basement_levels: int = 1  # Default basement levels
    ) -> List[Dict[str, Any]]:
        """
        Generate task combinations with floor-scope support.
        
        Args:
            base_tasks_dict: Dictionary of BaseTask objects
            zones_floors: Dictionary {zone_name: max_floors}
            discipline_zone_cfg: Optional zone sequence per discipline
            zone_discipline_exclusions: Optional exclusions {zone: [discipline1, discipline2]}
            include_all_combinations: If True, include all combos
            basement_levels: Number of basement levels for BASEMENT scope
        
        Returns:
            List of dictionaries with task combination details
        """
        discipline_zone_cfg = discipline_zone_cfg or {}
        zone_discipline_exclusions = zone_discipline_exclusions or {}
        combinations = []
        
        # Ensure zones_floors has integer values
        zones_floors_int = {}
        for zone, floors in zones_floors.items():
            try:
                zones_floors_int[str(zone)] = int(floors)
            except (ValueError, TypeError):
                zones_floors_int[str(zone)] = 0
        
        logger.info(f"Generating task combinations for {len(base_tasks_dict)} base tasks")
        logger.info(f"Zones floors: {zones_floors_int}")
        
        for base_id, base_task in base_tasks_dict.items():
            if not getattr(base_task, "included", True) and not include_all_combinations:
                continue
            
            discipline = base_task.discipline
            
            # Get allowed zones for this discipline
            allowed_zones = TaskGenerator._get_allowed_zones_for_discipline(
                discipline, discipline_zone_cfg, zones_floors_int, zone_discipline_exclusions
            )
            
            if not allowed_zones:
                logger.debug(f"No allowed zones for discipline {discipline}")
                continue
            
            for zone in allowed_zones:
                if zone not in zones_floors_int:
                    logger.warning(f"Zone {zone} not in zones_floors")
                    continue
                
                max_floor = zones_floors_int[zone]
                
                # Handle different floor scopes
                floor_scope = getattr(base_task, "floor_scope", FloorScope.ALL)
                if isinstance(floor_scope, str):
                    try:
                        floor_scope = FloorScope(floor_scope.lower())
                    except ValueError:
                        floor_scope = FloorScope.ALL
                
                # Backward compatibility
                repeat_on_floor = getattr(base_task, "repeat_on_floor", True)
                if floor_scope == FloorScope.ALL and not repeat_on_floor:
                    floor_scope = FloorScope.GROUND_ONLY
                
                # Generate floors based on floor scope
                floors = TaskGenerator._get_floors_for_scope(
                    floor_scope, max_floor, base_task, basement_levels
                )
                
                # Generate combinations for each floor
                for floor in floors:
                    # Create floor label for reporting
                    floor_label = TaskGenerator._get_floor_label(floor, max_floor)
                    
                    combinations.append({
                        'base_id': base_id,
                        'discipline': discipline,
                        'zone': zone,
                        'floor': floor,
                        'floor_label': floor_label,
                        'floor_scope': floor_scope.value,
                        'base_task': base_task
                    })
        
        logger.info(f"Generated {len(combinations)} combinations for {len(base_tasks_dict)} base tasks")
        
        return combinations
    
    @staticmethod
    def _get_floors_for_scope(floor_scope: FloorScope, max_floor: int, 
                            base_task: BaseTask, basement_levels: int) -> List[int]:
        """Get floor list based on floor scope."""
        if floor_scope == FloorScope.ALL:
            # All floors from 0 to max_floor
            return list(range(0, max_floor + 1))
        
        elif floor_scope == FloorScope.GROUND_ONLY:
            # Only ground floor (0)
            return [0]
        
        elif floor_scope == FloorScope.ROOFTOP_ONLY:
            # Only rooftop (max_floor)
            return [max_floor]
        
        elif floor_scope == FloorScope.BASEMENT:
            # Single basement level (-1)
            return [-1]
        
        elif floor_scope == FloorScope.MULTI_BASEMENT:
            # Multiple basement levels
            levels = getattr(base_task, "basement_levels", basement_levels)
            return list(range(-1, -levels - 1, -1))
        
        elif floor_scope == FloorScope.NONE:
            # No floor dimension (e.g., façade)
            return [0]  # Use 0 for compatibility
        
        else:
            # Unknown scope, default to ground floor
            logger.warning(f"Unknown floor scope: {floor_scope}")
            return [0]
    
    @staticmethod
    def _get_floor_label(floor: int, max_floor: int) -> str:
        """Convert numeric floor to human-readable label."""
        if floor == 0:
            return "GF"  # Ground Floor
        elif floor < 0:
            return f"B{abs(floor)}"  # B1, B2, etc.
        elif floor == max_floor:
            return "Roof"
        else:
            return f"L{floor}"  # L1, L2, etc.

    
    @staticmethod
    def _log_combination_statistics(
        combinations: List[Dict[str, Any]], 
        base_tasks_dict: Dict[str, BaseTask], 
        zones_floors: Dict[str, int],
        zone_discipline_exclusions: Dict[str, List[str]]
    ):
        """Log detailed statistics about combinations including exclusions"""
        if not combinations:
            logger.warning("No combinations generated")
            return
        
        # Count tasks by repeat_on_floor
        repeat_count = 0
        non_repeat_count = 0
        for task in base_tasks_dict.values():
            repeat_on_floor = getattr(task, 'repeat_on_floor', True)
            if isinstance(repeat_on_floor, str):
                repeat_on_floor = TaskGenerator._parse_bool(repeat_on_floor)
            
            if repeat_on_floor:
                repeat_count += 1
            else:
                non_repeat_count += 1
        
        # Calculate expected combinations
        total_floors = sum(floors + 1 for floors in zones_floors.values())
        expected_combinations = (repeat_count * total_floors) + (non_repeat_count * len(zones_floors))
        
        # Calculate exclusions impact
        total_exclusions = sum(len(excl) for excl in zone_discipline_exclusions.values())
        
        logger.info(f"Base tasks: {len(base_tasks_dict)} (repeat: {repeat_count}, non-repeat: {non_repeat_count})")
        logger.info(f"Zones: {len(zones_floors)}")
        logger.info(f"Total floors (including 0): {total_floors}")
        logger.info(f"Zone discipline exclusions: {total_exclusions} total exclusions")
        logger.info(f"Expected combinations: {expected_combinations}")
        logger.info(f"Actual combinations: {len(combinations)}")
        
        # Log by zone and floor
        if combinations:
            zones_in_combinations = set(c['zone'] for c in combinations)
            floors_in_combinations = set(c['floor'] for c in combinations)
            logger.info(f"Zones in combinations: {sorted(zones_in_combinations)}")
            logger.info(f"Floors in combinations: {sorted(floors_in_combinations)}")
        
        # Log exclusions by zone
        for zone, excluded_disciplines in zone_discipline_exclusions.items():
            if excluded_disciplines:
                logger.info(f"Zone {zone} excludes: {', '.join(excluded_disciplines)}")
    
    @staticmethod
    def _get_allowed_zones_for_discipline(
        discipline: str, 
        discipline_zone_cfg: Dict[str, List[List[str]]], 
        zones_floors: Dict[str, int],
        zone_discipline_exclusions: Dict[str, List[str]]
    ) -> List[str]:
        """
        Get allowed zones for a discipline with validation.
        Considers both zone sequence configuration AND discipline exclusions.
        """
        # Step 1: Get zones from discipline zone configuration (or all zones if not specified)
        if discipline in discipline_zone_cfg:
            allowed_zones = []
            for group in discipline_zone_cfg[discipline]:
                allowed_zones.extend(group)
        else:
            allowed_zones = list(zones_floors.keys())
        
        # Step 2: Filter zones that exist in project
        allowed_zones = [z for z in allowed_zones if z in zones_floors]
        
        # Step 3: Apply discipline exclusions
        # Remove zones where this discipline is excluded
        filtered_zones = []
        for zone in allowed_zones:
            excluded_disciplines = zone_discipline_exclusions.get(zone, [])
            if discipline not in excluded_disciplines:
                filtered_zones.append(zone)
            else:
                logger.debug(f"Discipline '{discipline}' excluded from zone '{zone}'")
        
        if not filtered_zones:
            logger.warning(f"No valid zones found for discipline {discipline} after applying exclusions")
        
        return filtered_zones
    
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
        zone_discipline_exclusions: Optional[Dict[str, List[str]]] = None,
        quantity_matrix: Optional[Dict] = None,
        project_config: Optional[Dict] = None
    ) -> List[Task]:
        """
        Expand base_tasks into concrete Task objects with zone group filtering and duration method support.
        
        discipline_zone_cfg format: {discipline: [[zone1, zone2], [zone3]]}
        zone_discipline_exclusions format: {zone: [discipline1, discipline2]}
        quantity_matrix format: {task_id: {floor: {zone: quantity}}}
        project_config: Project configuration for acceleration factors
        """
        discipline_zone_cfg = discipline_zone_cfg or {}
        zone_discipline_exclusions = zone_discipline_exclusions or {}
        quantity_matrix = quantity_matrix or {}
        project_config = project_config or {}
        
        # Get task combinations using shared logic
        combinations = TaskGenerator.generate_task_combinations(
            base_tasks_dict, zones_floors, discipline_zone_cfg, zone_discipline_exclusions, include_all_combinations=False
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
        TaskGenerator._log_generation_statistics(tasks, quantity_matrix, zone_discipline_exclusions)
        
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
    def _log_generation_statistics(tasks: List[Task], quantity_matrix: Dict, zone_discipline_exclusions: Dict[str, List[str]]):
        """Log generation statistics including exclusions impact"""
        logger.info(f"Generated {len(tasks)} tasks with discipline sequencing and exclusions applied")
        
        # Duration method distribution
        duration_method_counts = {}
        for t in tasks:
            method = t.duration_method.value if hasattr(t.duration_method, 'value') else str(t.duration_method)
            duration_method_counts[method] = duration_method_counts.get(method, 0) + 1
        logger.info(f"Duration method distribution: {duration_method_counts}")
        
        # Quantity statistics
        total_quantity = sum(t.quantity for t in tasks)
        logger.info(f"Total quantity across all tasks: {total_quantity:.2f}")
        
        # Log exclusions summary
        total_exclusions = sum(len(excl) for excl in zone_discipline_exclusions.values())
        if total_exclusions > 0:
            logger.info(f"Applied {total_exclusions} discipline exclusions across zones")
    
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
        """Create BaseTask from DataFrame row with floor-scope support."""
        task_id = str(row.get('id', '')).strip()
        if not task_id:
            return None
        
        # Parse floor scope
        floor_scope_str = str(row.get('floor_scope', 'all')).strip().lower()
        try:
            floor_scope = FloorScope(floor_scope_str)
        except ValueError:
            floor_scope = FloorScope.ALL
        
        # Parse basement levels
        basement_levels = int(row.get('basement_levels', 0) or 0)
        

        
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
        
        # FIX: Safely handle NaN values for integer fields
        def safe_int(value, default=0):
            try:
                if pd.isna(value):
                    return default
                if value is None:
                    return default
                return int(float(value))  # Handle float strings like "1.0"
            except (ValueError, TypeError):
                return default
        
        # FIX: Handle unit_duration - it should only be required for QUANTITY_BASED tasks
        # If duration_method is QUANTITY_BASED and unit_duration is missing, use 1
        # If duration_method is not QUANTITY_BASED, unit_duration can be None
        unit_duration_value = row.get('unit_duration')
        if duration_method == DurationMethod.QUANTITY_BASED:
            unit_duration = safe_int(unit_duration_value, 1)
        else:
            # For non-quantity-based tasks, unit_duration can be None or 0
            if pd.isna(unit_duration_value) or unit_duration_value is None:
                unit_duration = None
            else:
                unit_duration = safe_int(unit_duration_value, 0)
        
        return BaseTask(
            id=task_id,
            name=str(row.get('name', task_id)),
            discipline=str(row.get('discipline', 'General')),
            sub_discipline=str(row.get('sub_discipline', 'General')),
            base_duration=safe_int(row.get('base_duration'), 1),
            duration_method=duration_method,
            unit_duration=unit_duration,
            resource_type=str(row.get('resource_type', 'worker')),
            task_type=task_type,
            min_crews_needed=safe_int(row.get('min_crews_needed'), 1),
            min_equipment_needed=min_equipment,
            predecessors=predecessors,
            cross_floor_links=cross_floor_links,
            repeat_on_floor=repeat_on_floor,
            floor_scope=floor_scope,
            basement_levels=basement_levels,
            delay=safe_int(row.get('delay'), 0),
            weather_sensitive=weather_sensitive,
            quality_gate=quality_gate,
            included=included
        )
    
    @staticmethod
    def _parse_bool(value, default: bool = True) -> bool:
        """Parse boolean value with comprehensive string handling"""
        if isinstance(value, str):
            v = value.strip().lower()
            if v in ['true', 'yes', '1', 't', 'y']:
                return True
            if v in ['false', 'no', '0', 'f', 'n']:
                return False
            # Try to convert numeric strings
            try:
                return bool(float(v))
            except (ValueError, TypeError):
                pass
        # FIX: Handle NaN and None
        if pd.isna(value) or value is None:
            return default
        return bool(value)
    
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