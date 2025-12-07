"""
Session State Manager - Professional Prototype Version
Consistent with three duration methods and template manager defaults
"""

import streamlit as st
import pandas as pd
from typing import Optional, Dict, Any, List
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

class SessionStateManager:
    """Professional session state manager with consistent access patterns"""
    
    # Session state keys constants for consistency
    class Keys:
        # Project Management
        PROJECTS = "projects"
        ACTIVE_PROJECT = "active_project"
        CURRENT_PAGE = "current_page"
        NAVIGATION_SECTION = "navigation_section"
        SESSION_INITIALIZED = "session_initialized"
        
        # Uploaded Template Data (REQUIRED for scheduling)
        UPLOADED_TASKS = "uploaded_tasks"
        UPLOADED_WORKERS = "uploaded_workers"
        UPLOADED_EQUIPMENT = "uploaded_equipment"
        UPLOADED_QUANTITY = "uploaded_quantity"
        
        # Raw Uploaded Files
        UPLOADED_TASKS_FILE = "uploaded_tasks_file"
        UPLOADED_WORKERS_FILE = "uploaded_workers_file"
        UPLOADED_EQUIPMENT_FILE = "uploaded_equipment_file"
        UPLOADED_QUANTITY_FILE = "uploaded_quantity_file"
        
        # Template Manager Default Flags (for preview only)
        TM_USE_DEFAULT_TASKS = "tm_use_default_tasks"
        TM_USE_DEFAULT_WORKERS = "tm_use_default_workers"
        TM_USE_DEFAULT_EQUIPMENT = "tm_use_default_equipment"
        
        # Schedule Results
        GENERATED_SCHEDULE = "generated_schedule"
        SCHEDULE_DATAFRAME = "schedule_dataframe"
        OUTPUT_FOLDER = "output_folder"
        SCHEDULE_GENERATED = "schedule_generated"
        GENERATED_FILES = "generated_files"
        TASKS_SOURCE = "tasks_source"
        LAST_SCHEDULE_RUN = "last_schedule_run"
        
        # Zone Sequence State
        SELECTED_DISCIPLINES = "selected_disciplines"
        TEMP_ZONE_GROUPS = "temp_zone_groups"
        
        # Validation Results
        TASKS_VALIDATION_RESULT = "tasks_validation_result"
        QUANTITY_VALIDATION_RESULT = "quantity_validation_result"
        WORKERS_VALIDATION_RESULT = "workers_validation_result"
        EQUIPMENT_VALIDATION_RESULT = "equipment_validation_result"
        
        # Legacy cleanup
        LEGACY_CLEANED = "_legacy_cleaned"
    
    @staticmethod
    def initialize():
        """Initialize session state with all required keys"""
        defaults = {
            # Project Management
            SessionStateManager.Keys.PROJECTS: {},
            SessionStateManager.Keys.ACTIVE_PROJECT: None,
            SessionStateManager.Keys.CURRENT_PAGE: "project_setup",
            SessionStateManager.Keys.NAVIGATION_SECTION: "📅 Scheduling",
            SessionStateManager.Keys.SESSION_INITIALIZED: True,
            
            # Uploaded Template Data (REQUIRED for scheduling)
            SessionStateManager.Keys.UPLOADED_TASKS: None,
            SessionStateManager.Keys.UPLOADED_WORKERS: None,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT: None,
            SessionStateManager.Keys.UPLOADED_QUANTITY: None,
            
            # Raw Uploaded Files
            SessionStateManager.Keys.UPLOADED_TASKS_FILE: None,
            SessionStateManager.Keys.UPLOADED_WORKERS_FILE: None,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT_FILE: None,
            SessionStateManager.Keys.UPLOADED_QUANTITY_FILE: None,
            
            # Template Manager Default Flags (for preview only)
            SessionStateManager.Keys.TM_USE_DEFAULT_TASKS: False,
            SessionStateManager.Keys.TM_USE_DEFAULT_WORKERS: False,
            SessionStateManager.Keys.TM_USE_DEFAULT_EQUIPMENT: False,
            
            # Schedule Results
            SessionStateManager.Keys.GENERATED_SCHEDULE: None,
            SessionStateManager.Keys.SCHEDULE_DATAFRAME: None,
            SessionStateManager.Keys.OUTPUT_FOLDER: None,
            SessionStateManager.Keys.SCHEDULE_GENERATED: False,
            SessionStateManager.Keys.GENERATED_FILES: [],
            SessionStateManager.Keys.TASKS_SOURCE: None,
            SessionStateManager.Keys.LAST_SCHEDULE_RUN: None,
            
            # Zone Sequence State
            SessionStateManager.Keys.SELECTED_DISCIPLINES: [],
            SessionStateManager.Keys.TEMP_ZONE_GROUPS: {},
            
            # Validation Results
            SessionStateManager.Keys.TASKS_VALIDATION_RESULT: None,
            SessionStateManager.Keys.QUANTITY_VALIDATION_RESULT: None,
            SessionStateManager.Keys.WORKERS_VALIDATION_RESULT: None,
            SessionStateManager.Keys.EQUIPMENT_VALIDATION_RESULT: None,
            
            # Legacy cleanup
            SessionStateManager.Keys.LEGACY_CLEANED: False
        }
        
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value
        
        SessionStateManager._cleanup_legacy_keys()
    
    @staticmethod
    def _cleanup_legacy_keys():
        """Remove deprecated session keys"""
        if st.session_state.get(SessionStateManager.Keys.LEGACY_CLEANED):
            return
        
        legacy_keys = [
            "uploaded_data", "project_config", "zones_floors",
            "use_default_tasks", "use_default_workers", "use_default_equipment"
        ]
        
        for key in legacy_keys:
            if key in st.session_state:
                del st.session_state[key]
        
        st.session_state[SessionStateManager.Keys.LEGACY_CLEANED] = True
    
    # =============================================
    # CORE ACCESSORS
    # =============================================
    
    @staticmethod
    def get(key: str, default=None) -> Any:
        """Get value from session state"""
        return st.session_state.get(key, default)
    
    @staticmethod
    def set(key: str, value):
        """Set value in session state"""
        st.session_state[key] = value
    
    @staticmethod
    def update(key: str, updates: Dict):
        """Update dictionary in session state"""
        if isinstance(st.session_state.get(key), dict):
            st.session_state[key].update(updates)
        else:
            st.session_state[key] = updates
    
    # =============================================
    # PROJECT MANAGEMENT
    # =============================================
    
    @staticmethod
    def get_projects() -> Dict:
        """Get all projects"""
        return st.session_state.get(SessionStateManager.Keys.PROJECTS, {})
    
    @staticmethod
    def has_active_project() -> bool:
        """Check if active project exists"""
        active = st.session_state.get(SessionStateManager.Keys.ACTIVE_PROJECT)
        projects = st.session_state.get(SessionStateManager.Keys.PROJECTS, {})
        return active in projects
    
    @staticmethod
    def get_active_project() -> Optional[Dict]:
        """Get active project data"""
        active = st.session_state.get(SessionStateManager.Keys.ACTIVE_PROJECT)
        projects = st.session_state.get(SessionStateManager.Keys.PROJECTS, {})
        project_data = projects.get(active)
        
        # Ensure project has zone_sequence if not exists
        if project_data and 'zone_sequence' not in project_data:
            project_data['zone_sequence'] = {}
        
        return project_data
    
    @staticmethod
    def create_project(name: str) -> bool:
        """Create new project (delegates to ProjectManager)"""
        from services.project_manager import ProjectManager
        return ProjectManager.create_project(name)
    
    # =============================================
    # TEMPLATE DATA ACCESS
    # =============================================
    
    @staticmethod
    def get_template_data(template_type: str) -> Optional[pd.DataFrame]:
        """Get uploaded template data as DataFrame"""
        key = f"uploaded_{template_type}"
        data = st.session_state.get(key)
        if isinstance(data, pd.DataFrame) and not data.empty:
            return data
        return None
    
    @staticmethod
    def set_template_data(template_type: str, data: pd.DataFrame):
        """Set uploaded template data"""
        key = f"uploaded_{template_type}"
        st.session_state[key] = data
    
    @staticmethod
    def has_all_uploads() -> bool:
        """Check if all required files are uploaded"""
        required = ['tasks', 'quantity', 'workers', 'equipment']
        for req in required:
            data = st.session_state.get(f"uploaded_{req}")
            if data is None or (isinstance(data, pd.DataFrame) and data.empty):
                return False
        return True
    
    @staticmethod
    def get_template_default_flag(template_type: str) -> bool:
        """Get template default flag with consistent naming"""
        key = f"use_default_{template_type}"
        return st.session_state.get(key, False)
    
    @staticmethod
    def set_template_default_flag(template_type: str, value: bool):
        """Set template default flag with consistent naming"""
        key = f"use_default_{template_type}"
        st.session_state[key] = value
    
    @staticmethod
    def get_tm_default_flag(template_type: str) -> bool:
        """Get template manager default flag"""
        key = f"tm_use_default_{template_type}"
        return st.session_state.get(key, False)
    
    @staticmethod
    def set_tm_default_flag(template_type: str, value: bool):
        """Set template manager default flag"""
        key = f"tm_use_default_{template_type}"
        st.session_state[key] = value
    
    # =============================================
    # VALIDATION MANAGEMENT
    # =============================================
    
    @staticmethod
    def get_validation_result(template_type: str) -> Optional[Dict]:
        """Get validation result for a template type"""
        key = f"{template_type}_validation_result"
        return st.session_state.get(key)
    
    @staticmethod
    def set_validation_result(template_type: str, result: Dict):
        """Set validation result for a template type"""
        key = f"{template_type}_validation_result"
        st.session_state[key] = result
    
    @staticmethod
    def clear_validation_results():
        """Clear all validation results"""
        validation_keys = [
            SessionStateManager.Keys.TASKS_VALIDATION_RESULT,
            SessionStateManager.Keys.QUANTITY_VALIDATION_RESULT,
            SessionStateManager.Keys.WORKERS_VALIDATION_RESULT,
            SessionStateManager.Keys.EQUIPMENT_VALIDATION_RESULT
        ]
        
        for key in validation_keys:
            if key in st.session_state:
                st.session_state[key] = None
    
    # =============================================
    # ZONE SEQUENCE MANAGEMENT
    # =============================================
    
    @staticmethod
    def get_selected_disciplines() -> List[str]:
        """Get currently selected disciplines for zone sequencing"""
        return st.session_state.get(SessionStateManager.Keys.SELECTED_DISCIPLINES, [])
    
    @staticmethod
    def set_selected_disciplines(disciplines: List[str]):
        """Set selected disciplines for zone sequencing"""
        st.session_state[SessionStateManager.Keys.SELECTED_DISCIPLINES] = disciplines
    
    @staticmethod
    def get_temp_zone_groups(project_name: str) -> List[List[str]]:
        """Get temporary zone groups for a project"""
        temp_groups = st.session_state.get(SessionStateManager.Keys.TEMP_ZONE_GROUPS, {})
        return temp_groups.get(project_name, [])
    
    @staticmethod
    def set_temp_zone_groups(project_name: str, groups: List[List[str]]):
        """Set temporary zone groups for a project"""
        temp_groups = st.session_state.get(SessionStateManager.Keys.TEMP_ZONE_GROUPS, {})
        temp_groups[project_name] = groups
        st.session_state[SessionStateManager.Keys.TEMP_ZONE_GROUPS] = temp_groups
    
    # =============================================
    # CLEANUP METHODS
    # =============================================
    
    @staticmethod
    def clear_uploads():
        """Clear all uploaded template data"""
        upload_keys = [
            SessionStateManager.Keys.UPLOADED_TASKS,
            SessionStateManager.Keys.UPLOADED_WORKERS,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT,
            SessionStateManager.Keys.UPLOADED_QUANTITY,
            SessionStateManager.Keys.UPLOADED_TASKS_FILE,
            SessionStateManager.Keys.UPLOADED_WORKERS_FILE,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT_FILE,
            SessionStateManager.Keys.UPLOADED_QUANTITY_FILE
        ]
        
        for key in upload_keys:
            st.session_state[key] = None
        
        # Clear template manager flags
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_TASKS] = False
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_WORKERS] = False
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_EQUIPMENT] = False
        
        # Clear validation results
        SessionStateManager.clear_validation_results()
    
    @staticmethod
    def clear_schedule():
        """Clear schedule results"""
        schedule_keys = [
            SessionStateManager.Keys.GENERATED_SCHEDULE,
            SessionStateManager.Keys.SCHEDULE_DATAFRAME,
            SessionStateManager.Keys.OUTPUT_FOLDER,
            SessionStateManager.Keys.GENERATED_FILES,
            SessionStateManager.Keys.TASKS_SOURCE,
            SessionStateManager.Keys.LAST_SCHEDULE_RUN
        ]
        
        for key in schedule_keys:
            st.session_state[key] = None
        
        st.session_state[SessionStateManager.Keys.SCHEDULE_GENERATED] = False
    
    @staticmethod
    def clear():
        """Clear all session state"""
        keys = list(st.session_state.keys())
        for key in keys:
            del st.session_state[key]
        SessionStateManager.initialize()
    
    # =============================================
    # IMPORT/EXPORT
    # =============================================
    
    @staticmethod
    def export_session_state() -> str:
        """Export session state to JSON (excluding files)"""
        export_data = {}
        for key, value in st.session_state.items():
            if key.endswith('_file'):
                continue  # Skip file objects
            
            try:
                if isinstance(value, pd.DataFrame):
                    export_data[key] = value.to_dict()
                elif isinstance(value, (dict, list, str, int, float, bool, type(None))):
                    export_data[key] = value
                elif hasattr(value, '__dict__'):
                    export_data[key] = str(value)
                else:
                    export_data[key] = str(value)
            except Exception:
                export_data[key] = str(value)
        
        return json.dumps(export_data, indent=2, default=str)
    
    @staticmethod
    def import_session_state(json_str: str) -> bool:
        """Import session state from JSON"""
        try:
            import_data = json.loads(json_str)
            
            for key, value in import_data.items():
                if key.endswith('_file'):
                    continue  # Skip file objects
                
                if isinstance(value, dict) and key in ['uploaded_tasks', 'uploaded_workers', 
                                                      'uploaded_equipment', 'uploaded_quantity']:
                    # Convert dict back to DataFrame
                    try:
                        st.session_state[key] = pd.DataFrame(value)
                    except Exception:
                        st.session_state[key] = value
                else:
                    st.session_state[key] = value
            
            return True
        except Exception as e:
            logger.error(f"Failed to import session state: {e}")
            return False
