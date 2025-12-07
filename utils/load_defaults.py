import pandas as pd
from defaults.tasks import BASE_TASKS
from defaults.resources import workers as BASE_WORKERS, equipment as BASE_EQUIPMENT

# Update the load_default_tasks function:

def load_default_tasks():
    """
    Convert nested BASE_TASKS dict structure into a flat DataFrame.
    Returns DataFrame with proper column names for Excel export.
    """
    rows = []

    for category, task_list in BASE_TASKS.items():
        for task in task_list:
            try:
                # Convert task_type enum to string
                task_type = getattr(task, "task_type", None)
                if hasattr(task_type, "value"):
                    task_type_str = task_type.value
                else:
                    task_type_str = str(task_type)
                
                # Convert duration_method enum to string
                duration_method = getattr(task, "duration_method", "FIXED")
                if hasattr(duration_method, "value"):
                    duration_method_str = duration_method.value
                else:
                    duration_method_str = str(duration_method)
                
                rows.append({
                    "id": getattr(task, "id", ""),
                    "name": getattr(task, "name", ""),
                    "discipline": getattr(task, "discipline", ""),
                    "sub_discipline": getattr(task, "sub_discipline", ""),
                    "base_duration": getattr(task, "base_duration", 1),
                    "duration_method": duration_method_str,
                    "unit_duration": getattr(task, "unit_duration", 1),
                    "resource_type": getattr(task, "resource_type", "worker"),
                    "task_type": task_type_str,
                    "min_crews_needed": getattr(task, "min_crews_needed", 1),
                    "min_equipment_needed": str(getattr(task, "min_equipment_needed", {})),
                    "predecessors": str(getattr(task, "predecessors", [])),
                    "cross_floor_links": str(getattr(task, "cross_floor_links", [])),
                    "repeat_on_floor": getattr(task, "repeat_on_floor", True),
                    "delay": getattr(task, "delay", 0),
                    "weather_sensitive": getattr(task, "weather_sensitive", False),
                    "quality_gate": getattr(task, "quality_gate", False),
                    "included": getattr(task, "included", True)
                })
            except Exception as e:
                print(f"⚠ ERROR on task: {task}, Exception: {e}")

    df = pd.DataFrame(rows)
    
    # Ensure all expected columns exist
    expected_columns = [
        'id', 'name', 'discipline', 'sub_discipline', 'base_duration',
        'duration_method', 'unit_duration', 'resource_type', 'task_type', 
        'min_crews_needed', 'min_equipment_needed', 'predecessors', 
        'cross_floor_links', 'repeat_on_floor', 'delay', 'weather_sensitive', 
        'quality_gate', 'included'
    ]
    
    for col in expected_columns:
        if col not in df.columns:
            df[col] = "" if col != 'unit_duration' else 1
    
    return df[expected_columns]  # Return in consistent order


def get_available_disciplines_from_tasks(tasks_df=None):
    """Get list of available disciplines from tasks DataFrame"""
    if tasks_df is None:
        tasks_df = load_default_tasks()
    
    if 'discipline' in tasks_df.columns:
        disciplines = tasks_df['discipline'].dropna().unique().tolist()
        return sorted([str(d) for d in disciplines])
    
    return []

def load_default_workers():
    """Load workers as DataFrame with proper column names"""
    rows = []
    
    for worker in BASE_WORKERS.values():
        rows.append({
            "WorkerType": worker.name,
            "Count": worker.count,
            "HourlyRate": worker.hourly_rate,
            "ProductivityRates": str(worker.productivity_rates),
            "Skills": ", ".join(worker.skills) if worker.skills else "",
            "MaxCrews": str(worker.max_crews)
        })
    
    df = pd.DataFrame(rows)
    
    # Ensure all expected columns exist
    expected_columns = [
        "WorkerType", "Count", "HourlyRate", 
        "ProductivityRates", "Skills", "MaxCrews"
    ]
    
    for col in expected_columns:
        if col not in df.columns:
            df[col] = ""
    
    return df[expected_columns]

def load_default_equipments():
    """Load equipment as DataFrame with proper column names"""
    rows = []
    
    for equipment in BASE_EQUIPMENT.values():
        rows.append({
            "EquipmentType": equipment.name,
            "Count": equipment.count,
            "HourlyRate": equipment.hourly_rate,
            "ProductivityRates": str(equipment.productivity_rates),
            "Type": equipment.type,
            "MaxEquipment": equipment.max_equipment
        })
    
    df = pd.DataFrame(rows)
    
    # Ensure all expected columns exist
    expected_columns = [
        "EquipmentType", "Count", "HourlyRate", 
        "ProductivityRates", "Type", "MaxEquipment"
    ]
    
    for col in expected_columns:
        if col not in df.columns:
            df[col] = ""
    
    return df[expected_columns]