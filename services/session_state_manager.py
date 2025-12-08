"""
Professional Session State Manager with Legacy Key Migration and Enhanced Validation
"""

import streamlit as st
import pandas as pd
from typing import Optional, Dict, Any, List
import json
from datetime import datetime
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

class SessionStateManager:
    """Professional session state manager with consistent access patterns and migration"""
    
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
    
    # Legacy to new key migration mapping
    LEGACY_MIGRATION_MAP = {
        'use_default_tasks': Keys.TM_USE_DEFAULT_TASKS,
        'use_default_workers': Keys.TM_USE_DEFAULT_WORKERS,
        'use_default_equipment': Keys.TM_USE_DEFAULT_EQUIPMENT,
        'uploaded_data': None,  # Complex structure, handle separately
        'project_config': None,  # Deprecated
        'zones_floors': None,    # Now in project structure
    }
    
    @staticmethod
    def initialize(force: bool = False):
        """Initialize session state with all required keys and migration"""
        defaults = {
            # Project Management
            SessionStateManager.Keys.PROJECTS: {},
            SessionStateManager.Keys.ACTIVE_PROJECT: None,
            SessionStateManager.Keys.CURRENT_PAGE: "project_setup",
            SessionStateManager.Keys.NAVIGATION_SECTION: "📅 Scheduling",
            SessionStateManager.Keys.SESSION_INITIALIZED: True,
            
            # Uploaded Template Data
            SessionStateManager.Keys.UPLOADED_TASKS: None,
            SessionStateManager.Keys.UPLOADED_WORKERS: None,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT: None,
            SessionStateManager.Keys.UPLOADED_QUANTITY: None,
            
            # Template Manager Default Flags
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
        
        # Initialize defaults if not present
        for key, value in defaults.items():
            if key not in st.session_state:
                st.session_state[key] = value
        
        # Run migration if needed
        if not st.session_state.get(SessionStateManager.Keys.LEGACY_CLEANED, False) or force:
            SessionStateManager._migrate_legacy_keys()
        
        # Validate session state structure
        SessionStateManager._validate_session_structure()
    
    @staticmethod
    def _migrate_legacy_keys():
        """Migrate legacy keys to new structure"""
        logger.info("Migrating legacy session keys...")
        
        # Migrate simple key mappings
        for legacy_key, new_key in SessionStateManager.LEGACY_MIGRATION_MAP.items():
            if legacy_key in st.session_state and new_key:
                if new_key not in st.session_state:
                    st.session_state[new_key] = st.session_state[legacy_key]
                    logger.info(f"Migrated {legacy_key} → {new_key}")
        
        # Handle complex legacy structures
        if 'uploaded_data' in st.session_state:
            uploaded_data = st.session_state['uploaded_data']
            if isinstance(uploaded_data, dict):
                # Migrate old uploaded_data structure
                if 'tasks' in uploaded_data and SessionStateManager.Keys.UPLOADED_TASKS not in st.session_state:
                    st.session_state[SessionStateManager.Keys.UPLOADED_TASKS] = uploaded_data.get('tasks')
                if 'workers' in uploaded_data and SessionStateManager.Keys.UPLOADED_WORKERS not in st.session_state:
                    st.session_state[SessionStateManager.Keys.UPLOADED_WORKERS] = uploaded_data.get('workers')
                if 'equipment' in uploaded_data and SessionStateManager.Keys.UPLOADED_EQUIPMENT not in st.session_state:
                    st.session_state[SessionStateManager.Keys.UPLOADED_EQUIPMENT] = uploaded_data.get('equipment')
                logger.info("Migrated uploaded_data structure")
        
        # Remove legacy keys
        legacy_keys_to_remove = list(SessionStateManager.LEGACY_MIGRATION_MAP.keys())
        for key in legacy_keys_to_remove:
            if key in st.session_state:
                del st.session_state[key]
                logger.info(f"Removed legacy key: {key}")
        
        st.session_state[SessionStateManager.Keys.LEGACY_CLEANED] = True
        logger.info("Legacy key migration completed")
    
    @staticmethod
    def _validate_session_structure():
        """Validate session state structure and fix inconsistencies"""
        # Ensure projects have proper structure
        projects = st.session_state.get(SessionStateManager.Keys.PROJECTS, {})
        for project_name, project_data in projects.items():
            if not isinstance(project_data, dict):
                continue
            
            # Ensure required project fields exist
            required_fields = ['basic_info', 'zone_floors', 'zone_sequence', 
                             'calendar_settings', 'planning_parameters', 'advanced_settings']
            for field in required_fields:
                if field not in project_data:
                    project_data[field] = {}
            
            # Ensure zone_sequence exists
            if 'zone_sequence' not in project_data:
                project_data['zone_sequence'] = {}
        
        # Validate uploaded data types
        upload_keys = [
            SessionStateManager.Keys.UPLOADED_TASKS,
            SessionStateManager.Keys.UPLOADED_WORKERS,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT,
            SessionStateManager.Keys.UPLOADED_QUANTITY
        ]
        
        for key in upload_keys:
            value = st.session_state.get(key)
            if value is not None and not isinstance(value, pd.DataFrame):
                st.session_state[key] = None
        
        # Ensure template flags are boolean
        flag_keys = [
            SessionStateManager.Keys.TM_USE_DEFAULT_TASKS,
            SessionStateManager.Keys.TM_USE_DEFAULT_WORKERS,
            SessionStateManager.Keys.TM_USE_DEFAULT_EQUIPMENT,
            SessionStateManager.Keys.SCHEDULE_GENERATED
        ]
        
        for key in flag_keys:
            value = st.session_state.get(key)
            if not isinstance(value, bool):
                st.session_state[key] = False
    
    @staticmethod
    def get(key: str, default=None) -> Any:
        """Get value from session state with validation"""
        # Ensure session is initialized
        if not st.session_state.get(SessionStateManager.Keys.SESSION_INITIALIZED):
            SessionStateManager.initialize()
        
        return st.session_state.get(key, default)
    
    @staticmethod
    def set(key: str, value, validate: bool = True):
        """Set value in session state with optional validation"""
        # Ensure session is initialized
        if not st.session_state.get(SessionStateManager.Keys.SESSION_INITIALIZED):
            SessionStateManager.initialize()
        
        st.session_state[key] = value
        
        # Run validation if requested
        if validate:
            SessionStateManager._validate_session_structure()
    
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
        """Get all projects with validation"""
        projects = st.session_state.get(SessionStateManager.Keys.PROJECTS, {})
        # Ensure it's a dict
        return projects if isinstance(projects, dict) else {}
    
    @staticmethod
    def has_active_project() -> bool:
        """Check if active project exists and is valid"""
        active = st.session_state.get(SessionStateManager.Keys.ACTIVE_PROJECT)
        projects = SessionStateManager.get_projects()
        
        if not active or active not in projects:
            return False
        
        # Additional validation
        project = projects[active]
        return isinstance(project, dict)
    
    @staticmethod
    def get_active_project() -> Optional[Dict]:
        """Get active project data with validation"""
        active = st.session_state.get(SessionStateManager.Keys.ACTIVE_PROJECT)
        projects = SessionStateManager.get_projects()
        
        project_data = projects.get(active)
        
        if not project_data or not isinstance(project_data, dict):
            return None
        
        # Ensure project has required structure
        required_sections = ['basic_info', 'zone_floors', 'zone_sequence']
        for section in required_sections:
            if section not in project_data:
                project_data[section] = {}
        
        return project_data
    
    @staticmethod
    def create_project(name: str) -> bool:
        """Create new project (delegates to ProjectManager)"""
        from services.project_manager import ProjectManager
        return ProjectManager.create_project(name)
    
    @staticmethod
    def validate_project_readiness(project_name: str) -> Dict[str, Any]:
        """
        Validate if project is ready for scheduling
        
        Returns:
            Dict with validation results and messages
        """
        project = SessionStateManager.get_active_project()
        
        validation = {
            'is_ready': False,
            'messages': [],
            'missing': []
        }
        
        if not project:
            validation['messages'].append("❌ No active project")
            validation['missing'].append('project')
            return validation
        
        # Check zones configuration
        zone_floors = project.get('zone_floors', {})
        if not zone_floors:
            validation['messages'].append("❌ No zones configured")
            validation['missing'].append('zones')
        
        # Check calendar settings
        calendar_settings = project.get('calendar_settings', {})
        if not calendar_settings.get('workweek'):
            validation['messages'].append("⚠️ Calendar not configured (using defaults)")
        
        # Check templates
        required_templates = ['tasks', 'quantity', 'workers', 'equipment']
        for template in required_templates:
            data = st.session_state.get(f"uploaded_{template}")
            if data is None or (isinstance(data, pd.DataFrame) and data.empty):
                validation['messages'].append(f"❌ Missing {template} template")
                validation['missing'].append(template)
        
        # Determine if ready
        validation['is_ready'] = (
            bool(zone_floors) and 
            all(template not in validation['missing'] for template in required_templates)
        )
        
        if validation['is_ready']:
            validation['messages'].insert(0, "✅ Project ready for scheduling")
        
        return validation
    
    # =============================================
    # TEMPLATE DATA ACCESS
    # =============================================
    
    @staticmethod
    def get_template_data(template_type: str) -> Optional[pd.DataFrame]:
        """Get uploaded template data as DataFrame with validation"""
        key = f"uploaded_{template_type}"
        data = st.session_state.get(key)
        
        if isinstance(data, pd.DataFrame):
            # Clean the DataFrame
            if data.empty:
                return None
            return data
        
        return None
    
    @staticmethod
    def set_template_data(template_type: str, data: pd.DataFrame, validate: bool = True):
        """Set uploaded template data with validation"""
        key = f"uploaded_{template_type}"
        
        if not isinstance(data, pd.DataFrame) or data.empty:
            st.session_state[key] = None
            return
        
        # Clean the data
        from utils.file_utils import FileHandler
        data_clean = FileHandler.sanitize_dataframe(data)
        
        st.session_state[key] = data_clean
        
        # Clear related validation results
        validation_key = f"{template_type}_validation_result"
        if validation_key in st.session_state:
            st.session_state[validation_key] = None
    
    @staticmethod
    def has_all_uploads() -> bool:
        """Check if all required files are uploaded and valid"""
        required = ['tasks', 'quantity', 'workers', 'equipment']
        for req in required:
            data = st.session_state.get(f"uploaded_{req}")
            if data is None or (isinstance(data, pd.DataFrame) and data.empty):
                return False
        return True
    
    @staticmethod
    def get_upload_status() -> Dict[str, Dict[str, Any]]:
        """Get detailed upload status for all templates"""
        status = {}
        template_types = ['tasks', 'workers', 'equipment', 'quantity']
        
        for template_type in template_types:
            key = f"uploaded_{template_type}"
            data = st.session_state.get(key)
            
            if data is None:
                status[template_type] = {
                    'uploaded': False,
                    'rows': 0,
                    'columns': 0,
                    'size': 'N/A'
                }
            elif isinstance(data, pd.DataFrame):
                status[template_type] = {
                    'uploaded': True,
                    'rows': len(data),
                    'columns': len(data.columns) if not data.empty else 0,
                    'size': f"{data.memory_usage(deep=True).sum() / 1024:.1f} KB"
                }
            else:
                status[template_type] = {
                    'uploaded': False,
                    'rows': 0,
                    'columns': 0,
                    'size': 'Invalid'
                }
        
        return status
    
    # =============================================
    # TEMPLATE MANAGER FLAGS
    # =============================================
    
    @staticmethod
    def get_tm_default_flag(template_type: str) -> bool:
        """Get template manager default flag"""
        key = f"tm_use_default_{template_type}"
        value = st.session_state.get(key, False)
        return bool(value)
    
    @staticmethod
    def set_tm_default_flag(template_type: str, value: bool):
        """Set template manager default flag"""
        key = f"tm_use_default_{template_type}"
        st.session_state[key] = bool(value)
    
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
    # CLEANUP METHODS
    # =============================================
    
    @staticmethod
    def clear_uploads():
        """Clear all uploaded template data"""
        upload_keys = [
            SessionStateManager.Keys.UPLOADED_TASKS,
            SessionStateManager.Keys.UPLOADED_WORKERS,
            SessionStateManager.Keys.UPLOADED_EQUIPMENT,
            SessionStateManager.Keys.UPLOADED_QUANTITY
        ]
        
        for key in upload_keys:
            st.session_state[key] = None
        
        # Clear template manager flags
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_TASKS] = False
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_WORKERS] = False
        st.session_state[SessionStateManager.Keys.TM_USE_DEFAULT_EQUIPMENT] = False
        
        # Clear validation results
        SessionStateManager.clear_validation_results()
        
        logger.info("Cleared all uploaded templates")
    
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
        logger.info("Cleared schedule results")
    
    @staticmethod
    def clear_project_data(project_name: str):
        """Clear data for a specific project"""
        projects = SessionStateManager.get_projects()
        if project_name in projects:
            del projects[project_name]
            st.session_state[SessionStateManager.Keys.PROJECTS] = projects
            
            # Clear active project if it was this one
            if st.session_state.get(SessionStateManager.Keys.ACTIVE_PROJECT) == project_name:
                st.session_state[SessionStateManager.Keys.ACTIVE_PROJECT] = None
            
            logger.info(f"Cleared project data for: {project_name}")
    
    @staticmethod
    def clear():
        """Clear all session state and reinitialize"""
        keys = list(st.session_state.keys())
        for key in keys:
            del st.session_state[key]
        
        # Reinitialize with defaults
        SessionStateManager.initialize()
        logger.info("Cleared and reinitialized session state")
    
    # =============================================
    # MEMORY MANAGEMENT
    # =============================================
    
    @staticmethod
    def get_memory_usage() -> Dict[str, Any]:
        """Get memory usage statistics"""
        import sys
        
        usage = {
            'total_items': len(st.session_state),
            'large_dataframes': 0,
            'estimated_memory_mb': 0
        }
        
        # Estimate memory usage
        total_bytes = 0
        
        for key, value in st.session_state.items():
            if isinstance(value, pd.DataFrame):
                usage['large_dataframes'] += 1
                total_bytes += value.memory_usage(deep=True).sum()
            elif isinstance(value, dict):
                # Rough estimate for dict
                total_bytes += sys.getsizeof(str(value))
            elif isinstance(value, list):
                total_bytes += sys.getsizeof(value)
        
        usage['estimated_memory_mb'] = total_bytes / (1024 * 1024)
        
        return usage
    
    @staticmethod
    def optimize_memory():
        """Optimize session state memory usage"""
        logger.info("Optimizing session state memory...")
        
        # Convert DataFrames to more memory-efficient types
        for key in st.session_state:
            value = st.session_state[key]
            if isinstance(value, pd.DataFrame) and not value.empty:
                # Downcast numeric columns
                for col in value.select_dtypes(include=['int64']).columns:
                    value[col] = pd.to_numeric(value[col], downcast='integer')
                for col in value.select_dtypes(include=['float64']).columns:
                    value[col] = pd.to_numeric(value[col], downcast='float')
                
                # Convert object columns to category where possible
                for col in value.select_dtypes(include=['object']).columns:
                    if value[col].nunique() / len(value[col]) < 0.5:  # Low cardinality
                        value[col] = value[col].astype('category')
        
        logger.info("Memory optimization completed")
