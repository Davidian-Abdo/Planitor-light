# services/project_manager.py

"""
Enhanced Project Manager with Complete Configuration Support - SINGLE SOURCE OF TRUTH
"""

import copy
import json
import logging
import re
from datetime import datetime
from typing import Dict, Optional, Tuple, List, Any

import pandas as pd
import streamlit as st

from services.session_state_manager import SessionStateManager
from defaults.domain_models import TaskType, DurationMethod

logger = logging.getLogger(__name__)


class ProjectManager:
    """
    Professional project manager with comprehensive configuration support.

    Responsibilities:
    - Maintain per-project configuration as the single source of truth.
    - Provide a canonical configuration schema for the planning engine.
    - Handle project creation, duplication, import/export, and statistics.
    """

    # Default project structure template with all configurations
    DEFAULT_PROJECT_STRUCTURE: Dict[str, Any] = {
        "basic_info": {
            "project_name": "",
            "start_date": None,
            "client_name": "",
            "description": "",
            "created_at": None,
            "updated_at": None,
            "version": "1.0",
        },
        "zone_floors": {},  # {zone: max_floor}
        "zone_sequence": {},  # {discipline: [[zone1, zone2], [zone3]]}
        "zone_discipline_exclusions": {},  # {zone: [discipline1, discipline2]}

        # Calendar Configuration
        "calendar_settings": {
            "workweek": [0, 1, 2, 3, 4, 5],  # Mon–Sat (0=Monday)
            "holidays": [],
            "holiday_periods": [],
            "work_hours_per_day": 8,
            "shift_hours": {
                "day_start": "08:00",
                "day_end": "17:00",
                "night_start": "20:00",
                "night_end": "05:00",
            },
        },

        # Planning Parameters
        "planning_parameters": {
            "acceleration_factors": {},  # {discipline: {"factor": float, ...}}
            "resource_limits": {
                "max_crews_per_task": 25,
                "max_equipment_per_task": 10,
                "max_concurrent_tasks": 50,
                "resource_buffer": 10,
            },
            "quality_gates": {
                "enabled": True,
                "min_inspection_time": 1,
                "inspection_delay": 0,
            },
        },

        # Advanced Settings
        "advanced_settings": {
            "shift_type": "Day Only",  # "Day Only", "Day & Night", "Three Shifts"
            "shift_multipliers": {
                "Day Only": 1.0,
                "Day & Night": 1.8,
                "Three Shifts": 2.65,
            },
            "weather_consideration": True,
            "risk_buffer_days": 5,
            "basement_levels": 1,  # default number of basement levels for BASEMENT/MULTI_BASEMENT
        },

        # Project Data (for future persistence; prototype mostly uses SessionStateManager)
        "project_data": {
            "templates": {
                "tasks": None,
                "workers": None,
                "equipment": None,
                "quantity": None,
            },
            "uploads": {
                "quantity_matrix": None,
                "progress_data": None,
            },
            "schedules": [],
            "reports": [],
            "last_generated": None,
        },

        # Metadata
        "metadata": {
            "created_by": "System",
            "last_modified_by": "System",
            "template_version": "1.0",
            "compatibility": {
                "min_app_version": "1.0",
                "max_app_version": "2.0",
            },
        },
    }

    # ------------------------------------------------------------------
    # Calendar defaults
    # ------------------------------------------------------------------

    @staticmethod
    def get_default_calendar_settings() -> Dict[str, Any]:
        """Return default calendar settings."""
        return {
            "workweek": [0, 1, 2, 3, 4, 5],  # Mon–Sat
            "holidays": [],
            "holiday_periods": [],
            "work_hours_per_day": 8,
            "shift_hours": {
                "day_start": "08:00",
                "day_end": "17:00",
                "night_start": "20:00",
                "night_end": "05:00",
            },
        }

    # ------------------------------------------------------------------
    # Core project access
    # ------------------------------------------------------------------

    @staticmethod
    def get_project(project_name: str) -> Optional[Dict]:
        """Get a specific project by name with structure validation."""
        projects = SessionStateManager.get("projects", {})
        project = projects.get(project_name)

        if not project or not isinstance(project, dict):
            return None

        return ProjectManager._ensure_project_structure(project)

    @staticmethod
    def get_or_create_active_project() -> Dict:
        """
        Get active project or create a default one if none exists.

        Used across all pages as the main entry point.
        """
        if not SessionStateManager.has_active_project():
            default_name = f"Project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            ProjectManager.create_project(default_name)

        active_name = SessionStateManager.get("active_project")
        if not active_name:
            # Fallback: return a default structure (not stored)
            project = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE)
            project["basic_info"]["project_name"] = "Unnamed"
            return project

        project = ProjectManager.get_project(active_name)
        if not project:
            project = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE)
            project["basic_info"]["project_name"] = active_name

        return project

    @staticmethod
    def get_active_project() -> Optional[Dict]:
        """Alias for get_or_create_active_project (kept for compatibility)."""
        return ProjectManager.get_or_create_active_project()

    @staticmethod
    def get_active_project_config() -> Dict[str, Any]:
        """
        Get complete project configuration for the scheduling engine.

        Canonical schema:
        {
          "calendar_settings": {...},
          "planning_parameters": {...},
          "advanced_settings": {...},
          "zone_floors": {...},
          "zone_sequence": {...},
          "zone_discipline_exclusions": {...},
          "basement_levels": int
        }
        """
        project = ProjectManager.get_or_create_active_project()

        calendar_settings = project.get("calendar_settings", {})
        planning_parameters = project.get("planning_parameters", {})
        advanced_settings = project.get("advanced_settings", {})

        # Normalize advanced_settings keys
        if "shift_multipliers" not in advanced_settings:
            advanced_settings["shift_multipliers"] = {
                "Day Only": 1.0,
                "Day & Night": 1.8,
                "Three Shifts": 2.65,
            }

        basement_levels = int(advanced_settings.get("basement_levels", 1))

        config = {
            "calendar_settings": calendar_settings,
            "planning_parameters": planning_parameters,
            "advanced_settings": advanced_settings,
            "zone_floors": project.get("zone_floors", {}),
            "zone_sequence": project.get("zone_sequence", {}),
            "zone_discipline_exclusions": project.get("zone_discipline_exclusions", {}),
            "basement_levels": basement_levels,
        }

        return config

    # ------------------------------------------------------------------
    # Normalization helpers
    # ------------------------------------------------------------------

    @staticmethod
    def normalize_task_type(task_type) -> TaskType:
        """Normalize task type to TaskType enum."""
        if isinstance(task_type, TaskType):
            return task_type

        if isinstance(task_type, str):
            v = task_type.strip().lower()
            for member in TaskType:
                if member.value == v:
                    return member
        return TaskType.WORKER

    @staticmethod
    def normalize_duration_method(duration_method) -> DurationMethod:
        """Normalize duration method to DurationMethod enum."""
        if isinstance(duration_method, DurationMethod):
            return duration_method

        if isinstance(duration_method, str):
            v = duration_method.strip().upper()
            try:
                return DurationMethod[v]
            except KeyError:
                pass

        return DurationMethod.FIXED

    # ------------------------------------------------------------------
    # Internal structure helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_project_structure(project: Dict) -> Dict:
        """Ensure project has all required sections with defaults."""
        project_copy = copy.deepcopy(project)

        for key, default_value in ProjectManager.DEFAULT_PROJECT_STRUCTURE.items():
            if key not in project_copy:
                project_copy[key] = copy.deepcopy(default_value)
            elif isinstance(default_value, dict) and isinstance(project_copy[key], dict):
                project_copy[key] = ProjectManager._merge_dicts(default_value, project_copy[key])

        return project_copy

    @staticmethod
    def _merge_dicts(default: Dict, current: Dict) -> Dict:
        """Recursively merge dictionaries (current overrides default)."""
        result = copy.deepcopy(default)
        for key, value in current.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ProjectManager._merge_dicts(result[key], value)
            else:
                result[key] = value
        return result

    # ------------------------------------------------------------------
    # Persistence in session
    # ------------------------------------------------------------------

    @staticmethod
    def save_project(project_name: str, project_data: Dict):
        """Save project data with validation into SessionStateManager."""
        if not ProjectManager._validate_project_data(project_data):
            raise ValueError("Invalid project data structure")

        project_data["basic_info"]["updated_at"] = datetime.now().isoformat()

        projects = SessionStateManager.get("projects", {})
        projects[project_name] = project_data
        SessionStateManager.set("projects", projects)

        if SessionStateManager.get("active_project") != project_name:
            SessionStateManager.set("active_project", project_name)

    @staticmethod
    def _validate_project_data(project_data: Dict) -> bool:
        """Basic validation of project data structure."""
        if "basic_info" not in project_data or "zone_floors" not in project_data:
            return False

        basic_info = project_data.get("basic_info", {})
        if not basic_info.get("project_name"):
            return False

        return True

    @staticmethod
    def create_project(name: str) -> bool:
        """Create new project with complete structure."""
        if not name or not name.strip():
            return False

        if not re.match(r"^[a-zA-Z0-9_\- ]{3,50}$", name):
            return False

        if name in SessionStateManager.get("projects", {}):
            return False

        project = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE)

        project["basic_info"]["project_name"] = name
        project["basic_info"]["start_date"] = datetime.now().date().isoformat()
        project["basic_info"]["created_at"] = datetime.now().isoformat()
        project["basic_info"]["updated_at"] = datetime.now().isoformat()

        # Populate acceleration_factors from defaults.configs.acceleration
        if not project["planning_parameters"]["acceleration_factors"]:
            from defaults.configs import acceleration as default_accel

            for discipline, cfg in default_accel.items():
                if discipline != "default":
                    project["planning_parameters"]["acceleration_factors"][discipline] = {
                        "factor": float(cfg.get("factor", 1.0)),
                        "max_crews": int(cfg.get("max_crews", 3)),
                        "constraints": cfg.get("constraints", []),
                    }

        ProjectManager.save_project(name, project)
        return True

    # ------------------------------------------------------------------
    # Zone groups / sequence helpers
    # ------------------------------------------------------------------

    @staticmethod
    def get_zone_groups_for_discipline(project_name: str, discipline: str) -> List[List[str]]:
        """Get zone groups for a specific discipline."""
        project = ProjectManager.get_project(project_name)
        if not project:
            return []

        zone_sequence = project.get("zone_sequence", {})
        if discipline in zone_sequence:
            return zone_sequence[discipline]

        zone_floors = project.get("zone_floors", {})
        return [list(zone_floors.keys())] if zone_floors else []

    @staticmethod
    def update_zone_groups(project_name: str, discipline: str, zone_groups: List[List[str]]) -> bool:
        """Update zone groups for a discipline."""
        project = ProjectManager.get_project(project_name)
        if not project:
            return False

        project.setdefault("zone_sequence", {})
        project["zone_sequence"][discipline] = zone_groups
        ProjectManager.save_project(project_name, project)
        return True

    @staticmethod
    def update_project_field(project_name: str, field_path: str, value) -> bool:
        """
        Update a specific nested field in project.

        field_path example: "calendar_settings.workweek"
        """
        project = ProjectManager.get_project(project_name)
        if not project:
            return False

        keys = field_path.split(".")
        current = project
        for key in keys[:-1]:
            if key not in current or not isinstance(current[key], dict):
                current[key] = {}
            current = current[key]

        current[keys[-1]] = value
        ProjectManager.save_project(project_name, project)
        return True

    # ------------------------------------------------------------------
    # Statistics & summaries
    # ------------------------------------------------------------------

    @staticmethod
    def get_project_statistics(project_name: str) -> Optional[Dict]:
        """Get comprehensive statistics for a project."""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None

        basic_info = project.get("basic_info", {})
        zone_floors = project.get("zone_floors", {})
        zone_sequence = project.get("zone_sequence", {})
        calendar_settings = project.get("calendar_settings", {})
        planning_params = project.get("planning_parameters", {})

        total_groups = sum(len(groups) for groups in zone_sequence.values())
        workweek = calendar_settings.get("workweek", [])
        work_days_per_week = len(workweek)

        accel_cfg = planning_params.get("acceleration_factors", {})
        factors = []
        for v in accel_cfg.values():
            if isinstance(v, dict):
                factors.append(float(v.get("factor", 1.0)))
            else:
                try:
                    factors.append(float(v))
                except (TypeError, ValueError):
                    pass
        avg_accel = sum(factors) / len(factors) if factors else 1.0

        return {
            "project_name": basic_info.get("project_name"),
            "start_date": basic_info.get("start_date"),
            "client_name": basic_info.get("client_name"),
            "zone_count": len(zone_floors),
            "total_floors": sum(zone_floors.values()),
            "disciplines_configured": len(zone_sequence),
            "total_zone_groups": total_groups,
            "work_days_per_week": work_days_per_week,
            "holidays_count": len(calendar_settings.get("holidays", [])),
            "avg_acceleration_factor": round(avg_accel, 2),
            "resource_buffer": planning_params.get("resource_limits", {}).get("resource_buffer", 0),
            "created_at": basic_info.get("created_at"),
            "updated_at": basic_info.get("updated_at"),
            "version": basic_info.get("version", "1.0"),
        }

    @staticmethod
    def export_project(project_name: str) -> Optional[str]:
        """Export project to JSON string (without heavy template/schedule data)."""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None

        try:
            export_data = copy.deepcopy(project)
            if "project_data" in export_data:
                export_data["project_data"]["templates"] = {
                    "tasks": None,
                    "workers": None,
                    "equipment": None,
                    "quantity": None,
                }
                export_data["project_data"]["uploads"] = {
                    "quantity_matrix": None,
                    "progress_data": None,
                }
                export_data["project_data"]["schedules"] = []
                export_data["project_data"]["reports"] = []
                export_data["project_data"]["last_generated"] = None

            return json.dumps(export_data, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error exporting project {project_name}: {e}", exc_info=True)
            return None

    @staticmethod
    def import_project(project_json: str) -> Tuple[bool, str]:
        """Import project from JSON string."""
        try:
            project = json.loads(project_json)

            if "basic_info" not in project or "project_name" not in project["basic_info"]:
                return False, "Invalid project format: missing basic_info or project_name"

            project_name = project["basic_info"]["project_name"]

            if project_name in SessionStateManager.get("projects", {}):
                return False, f"Project '{project_name}' already exists"

            project = ProjectManager._ensure_project_structure(project)
            now = datetime.now().isoformat()
            project["basic_info"]["created_at"] = now
            project["basic_info"]["updated_at"] = now

            ProjectManager.save_project(project_name, project)
            return True, f"Project '{project_name}' imported successfully"

        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {str(e)}"
        except Exception as e:
            logger.error(f"Import failed: {e}", exc_info=True)
            return False, f"Import failed: {str(e)}"

    @staticmethod
    def duplicate_project(source_name: str, target_name: str) -> Tuple[bool, str]:
        """Duplicate an existing project with new name."""
        source_project = ProjectManager.get_project(source_name)
        if not source_project:
            return False, f"Source project '{source_name}' not found"

        if target_name in SessionStateManager.get("projects", {}):
            return False, f"Target project '{target_name}' already exists"

        target_project = copy.deepcopy(source_project)
        target_project["basic_info"]["project_name"] = target_name
        target_project["basic_info"]["created_at"] = datetime.now().isoformat()
        target_project["basic_info"]["updated_at"] = datetime.now().isoformat()

        # Clear generated data
        if "project_data" in target_project:
            target_project["project_data"]["schedules"] = []
            target_project["project_data"]["reports"] = []
            target_project["project_data"]["last_generated"] = None

        ProjectManager.save_project(target_name, target_project)
        return True, f"Project duplicated to '{target_name}'"

    @staticmethod
    def get_configuration_summary(project_name: str) -> Dict[str, Any]:
        """Get a high-level configuration summary for UI/debug."""
        project = ProjectManager.get_project(project_name)
        if not project:
            return {}

        summary = {
            "project": {
                "name": project["basic_info"].get("project_name"),
                "start_date": project["basic_info"].get("start_date"),
                "status": "Configured" if project.get("zone_floors") else "In Setup",
            },
            "zones": {
                "count": len(project.get("zone_floors", {})),
                "total_floors": sum(project.get("zone_floors", {}).values()),
                "configured": bool(project.get("zone_floors")),
            },
            "calendar": {
                "work_days": len(project.get("calendar_settings", {}).get("workweek", [])),
                "holidays": len(project.get("calendar_settings", {}).get("holidays", [])),
                "configured": bool(project.get("calendar_settings", {}).get("workweek")),
            },
            "planning": {
                "acceleration_factors": len(
                    project.get("planning_parameters", {}).get("acceleration_factors", {})
                ),
                "resource_limits": bool(
                    project.get("planning_parameters", {}).get("resource_limits")
                ),
            },
            "templates": {
                "uploaded": SessionStateManager.has_all_uploads(),
                "status": SessionStateManager.get_upload_status(),
            },
        }
        return summary