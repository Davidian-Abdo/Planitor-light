import pandas as pd
from typing import List, Dict, Optional, Any
import logging
from defaults.domain_models import WorkerResource, EquipmentResource, BaseTask, Task
from defaults.tasks import BASE_TASKS
from defaults.resources import workers as default_workers, equipment as default_equipment

logger = logging.getLogger(__name__)

# Build TASK_ID_NAME from BASE_TASKS
TASK_ID_NAME = {task.id: task.name for tasks in BASE_TASKS.values() for task in tasks}
ground_disciplines = ["Préliminaire", "Terrassement", "Fondations"]


# ========================================================================
# SAFE HELPERS
# ========================================================================

def safe_str(value: Any) -> str:
    """Convert any Excel cell to safe string."""
    if value is None:
        return ""
    try:
        return str(value).strip()
    except Exception:
        return ""


def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely cast value to float."""
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """Safely cast value to int."""
    try:
        if value is None:
            return default
        return int(float(value))
    except Exception:
        return default


# ========================================================================
# WORKER PARSER
# ========================================================================

def parse_worker_excel(df: pd.DataFrame) -> Dict[str, WorkerResource]:
    """
    Parse uploaded workers Excel sheet.
    Expected columns:
        WorkerType, Count, HourlyRate, ProductivityRate, TaskName, TaskID, MaxCrews
    """
    workers_dict = {}
    worker_data = {}

    for _, row in df.iterrows():

        worker_type = safe_str(row.get("WorkerType"))
        if not worker_type:
            continue

        count = safe_int(row.get("Count"))
        hourly_rate = safe_float(row.get("HourlyRate"))
        task_id = safe_str(row.get("TaskID"))
        prod_rate = safe_float(row.get("ProductivityRate"))
        max_crews = safe_int(row.get("MaxCrews"), 1)

        if worker_type not in worker_data:
            worker_data[worker_type] = {
                "count": count,
                "hourly_rate": hourly_rate,
                "productivity_rates": {},
                "max_crews": {}
            }

        # Always store mapping even if values = 0
        if task_id:
            worker_data[worker_type]["productivity_rates"][task_id] = prod_rate
            worker_data[worker_type]["max_crews"][task_id] = max_crews

    # Build WorkerResource objects
    for w_type, data in worker_data.items():
        workers_dict[w_type] = WorkerResource(
            name=w_type,
            count=data["count"],
            hourly_rate=data["hourly_rate"],
            productivity_rates=data["productivity_rates"],
            skills=[w_type],     # keep your logic
            max_crews=data["max_crews"]
        )

    return workers_dict if workers_dict else default_workers


# ========================================================================
# EQUIPMENT PARSER
# ========================================================================

def parse_equipment_excel(df: pd.DataFrame) -> Dict[str, EquipmentResource]:
    """
    Parse uploaded equipment Excel sheet.
    Expected columns:
        EquipmentType, Count, HourlyRate, ProductivityRate, TaskName, TaskID, MaxEquipment
    """
    equipment_dict = {}
    equipment_data = {}

    for _, row in df.iterrows():

        eq_type = safe_str(row.get("EquipmentType"))
        if not eq_type:
            continue

        count = safe_int(row.get("Count"))
        hourly_rate = safe_float(row.get("HourlyRate"))
        task_id = safe_str(row.get("TaskID"))
        prod_rate = safe_float(row.get("ProductivityRate"))
        max_equipment = safe_int(row.get("MaxEquipment"), 1)

        if eq_type not in equipment_data:
            equipment_data[eq_type] = {
                "count": count,
                "hourly_rate": hourly_rate,
                "productivity_rates": {},
                "max_equipment": {}
            }

        if task_id:
            equipment_data[eq_type]["productivity_rates"][task_id] = prod_rate
            equipment_data[eq_type]["max_equipment"][task_id] = max_equipment

    # Build EquipmentResource objects
    for eq_type, data in equipment_data.items():
        equipment_dict[eq_type] = EquipmentResource(
            name=eq_type,
            count=data["count"],
            hourly_rate=data["hourly_rate"],
            productivity_rates=data["productivity_rates"],
            max_equipment=data["max_equipment"],
            type="general"
        )

    return equipment_dict if equipment_dict else default_equipment


# ========================================================================
# TASKS PARSER
# ========================================================================

def parse_tasks_excel(file) -> pd.DataFrame:
    """
    Parse uploaded tasks Excel/CSV file.
    Required columns:
        id, name, discipline, base_duration
    """
    try:
        # FIX: safely read file (no .endswith crashes)
        fname = safe_str(file.name).lower()
        if fname.endswith(".csv"):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)

        required_columns = ["id", "name", "discipline", "base_duration"]
        missing = [c for c in required_columns if c not in df.columns]

        if missing:
            raise ValueError(f"Missing required columns: {missing}")

        logger.info(f"Parsed {len(df)} tasks from uploaded file: {file.name}")
        return df

    except Exception as e:
        logger.error(f"Error parsing tasks file: {e}")
        raise


# ========================================================================
# QUANTITY MATRIX
# ========================================================================

def parse_quantity_excel(df: pd.DataFrame) -> Dict[str, Dict]:
    """
    Convert a quantity matrix Excel into nested dict:
    {
        task_id: {
            floor: {
                zone: quantity
            }
        }
    }
    """
    quantity_matrix = {}

    for _, row in df.iterrows():
        try:
            task_id = safe_str(row.get("TaskID"))
            if not task_id:
                continue

            zone = safe_str(row.get("Zone"))
            if not zone:
                continue

            floor = safe_int(row.get("Floor"))
            quantity = safe_float(row.get("Quantity"))

            if task_id not in quantity_matrix:
                quantity_matrix[task_id] = {}

            if floor not in quantity_matrix[task_id]:
                quantity_matrix[task_id][floor] = {}

            quantity_matrix[task_id][floor][zone] = quantity

        except Exception as e:
            logger.warning(f"Skipping invalid quantity row: {e}")
            continue

    return quantity_matrix
