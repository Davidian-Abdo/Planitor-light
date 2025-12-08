"""
Enhanced Project Manager with Complete Configuration Support - SINGLE SOURCE OF TRUTH
"""
import streamlit as st
import re
import json
import copy
from typing import Dict, Optional, Tuple, List, Any
from datetime import datetime, date
import pandas as pd
from services.session_state_manager import SessionStateManager
from defaults.domain_models import TaskType, DurationMethod

class ProjectManager:
    """Professional project manager with comprehensive configuration support - SINGLE SOURCE OF TRUTH"""
    
    # Default project structure template with all configurations
    DEFAULT_PROJECT_STRUCTURE = {
        'basic_info': {
            'project_name': '',
            'start_date': None,
            'client_name': '',
            'description': '',
            'created_at': None,
            'updated_at': None,
            'version': '1.0'
        },
        'zone_floors': {},
        'zone_sequence': {},  # Format: {discipline: [[zone1, zone2], [zone3]]}
        
        # Calendar Configuration
        'calendar_settings': {
            'workweek': [0, 1, 2, 3, 4, 5],  # Mon-Sat (0=Monday)
            'holidays': [],
            'shift_hours': {
                'day_start': '08:00',
                'day_end': '17:00',
                'night_start': '20:00',
                'night_end': '05:00'
            }
        },
          
        # Planning Parameters
        'planning_parameters': {
            'acceleration_factors' : {},
            'resource_limits': {
                'max_crews_per_task': 25,
                'max_equipment_per_task': 10,
                'max_concurrent_tasks': 50,
                'resource_buffer': 10
            },
            'quality_gates': {
                'enabled': True,
                'min_inspection_time': 1,
                'inspection_delay': 0
            }

        },
        
        # Advanced Settings
        'advanced_settings': {
            'shift_type': 'Day Only', 
            'shift_multipliers': {
                'Day only': 1.0,
                'Day & Night': 1.8,
                'Three Shifts': 2.65
            },
            
            'weather_consideration': True,
            'risk_buffer_days': 5
        },
        
        # Project Data
        'project_data': {
            'templates': {
                'tasks': None,
                'workers': None,
                'equipment': None,
                'quantity': None
            },
            'uploads': {
                'quantity_matrix': None,
                'progress_data': None
            },
            'schedules': [],
            'reports': [],
            'last_generated': None
        },
        
        # Metadata
        'metadata': {
            'created_by': 'System',
            'last_modified_by': 'System',
            'template_version': '1.0',
            'compatibility': {
                'min_app_version': '1.0',
                'max_app_version': '2.0'
            }
        }
    }
    
    @staticmethod
    def get_project(project_name: str) -> Optional[Dict]:
        """Get a specific project by name with validation - SINGLE SOURCE OF TRUTH"""
        projects = SessionStateManager.get('projects', {})
        project = projects.get(project_name)
        
        if not project or not isinstance(project, dict):
            return None
        
        # Ensure project has complete structure
        return ProjectManager._ensure_project_structure(project)
    
    @staticmethod
    def get_or_create_active_project() -> Dict:
        """Get active project or create default if none exists - USED ACROSS ALL PAGES"""
        if not SessionStateManager.has_active_project():
            # Create default project
            default_name = f"Project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            ProjectManager.create_project(default_name)
        
        active_name = SessionStateManager.get('active_project')
        if not active_name:
            return ProjectManager.DEFAULT_PROJECT_STRUCTURE.copy()
        
        project = ProjectManager.get_project(active_name)
        if not project:
            project = ProjectManager.DEFAULT_PROJECT_STRUCTURE.copy()
            project['basic_info']['project_name'] = active_name
        
        return project
    
    @staticmethod
    def get_active_project() -> Optional[Dict]:
        """Get active project data - Delegates to get_or_create_active_project"""
        return ProjectManager.get_or_create_active_project()
    
    @staticmethod
    def get_active_project_config() -> Dict[str, Any]:
        """Get complete project configuration for scheduling engine"""
        project = ProjectManager.get_or_create_active_project()
        
        return {
            'calendar': project.get('calendar_settings', {}),
            'acceleration': project.get('planning_parameters', {}).get('acceleration_factors', {}),
            'shift_type': project.get('advanced_settings', {}).get('shift_type', {}),
            'shift_multipliers': project.get('advanced_settings', {}).get('shift_multipliers', {}),
            'resource_limits': project.get('planning_parameters', {}).get('resource_limits', {}),
            'advanced': project.get('advanced_settings', {})
        }
    
    @staticmethod
    def normalize_task_type(task_type) -> TaskType:
        """Normalize task type to enum - USED ACROSS ALL FILES"""
        if isinstance(task_type, TaskType):
            return task_type
        
        try:
            if isinstance(task_type, str):
                return TaskType[task_type.upper()]
        except KeyError:
            pass
        
        return TaskType.WORKER
    
    @staticmethod
    def normalize_duration_method(duration_method) -> DurationMethod:
        """Normalize duration method to enum"""
        if isinstance(duration_method, DurationMethod):
            return duration_method
        
        try:
            if isinstance(duration_method, str):
                return DurationMethod[duration_method.upper()]
        except KeyError:
            pass
        
        return DurationMethod.FIXED
    
    @staticmethod
    def _ensure_project_structure(project: Dict) -> Dict:
        """Ensure project has all required sections with defaults"""
        project_copy = copy.deepcopy(project)
        
        # Merge with default structure
        for key, default_value in ProjectManager.DEFAULT_PROJECT_STRUCTURE.items():
            if key not in project_copy:
                project_copy[key] = copy.deepcopy(default_value)
            elif isinstance(default_value, dict) and isinstance(project_copy[key], dict):
                # Recursively merge nested dictionaries
                project_copy[key] = ProjectManager._merge_dicts(default_value, project_copy[key])
        
        return project_copy
    
    @staticmethod
    def _merge_dicts(default: Dict, current: Dict) -> Dict:
        """Recursively merge dictionaries"""
        result = copy.deepcopy(default)
        
        for key, value in current.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ProjectManager._merge_dicts(result[key], value)
            else:
                result[key] = value
        
        return result
    
    @staticmethod
    def save_project(project_name: str, project_data: Dict):
        """Save project data with validation - SINGLE POINT OF SAVING"""
        # Validate project data
        if not ProjectManager._validate_project_data(project_data):
            raise ValueError("Invalid project data structure")
        
        # Update timestamp
        project_data['basic_info']['updated_at'] = datetime.now().isoformat()
        
        # Save to session state via SessionStateManager
        projects = SessionStateManager.get('projects', {})
        projects[project_name] = project_data
        SessionStateManager.set('projects', projects)
        
        # Update active project if needed
        if SessionStateManager.get('active_project') != project_name:
            SessionStateManager.set('active_project', project_name)
    
    @staticmethod
    def _validate_project_data(project_data: Dict) -> bool:
        """Validate project data structure"""
        required_sections = ['basic_info', 'zone_floors']
        
        for section in required_sections:
            if section not in project_data:
                return False
        
        # Validate basic info
        basic_info = project_data.get('basic_info', {})
        if not basic_info.get('project_name'):
            return False
        
        return True
    
    @staticmethod
    def create_project(name: str) -> bool:
        """Create new project with complete structure"""
        if not name or not name.strip():
            return False
        
        # Validate name
        if not re.match(r'^[a-zA-Z0-9_\- ]{3,50}$', name):
            return False
        
        # Check for duplicate
        if name in SessionStateManager.get('projects', {}):
            return False
        
        # Create project structure
        project = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE)
        
        # Set basic info
        project['basic_info']['project_name'] = name
        project['basic_info']['start_date'] = datetime.now().date().isoformat()
        project['basic_info']['created_at'] = datetime.now().isoformat()
        project['basic_info']['updated_at'] = datetime.now().isoformat()
        
        # Populate acceleration factors from defaults (if needed)
        if not project['planning_parameters']['acceleration_factors']:
            from defaults.configs import acceleration
            for discipline, config in acceleration.items():
                if discipline != 'default':
                    project['planning_parameters']['acceleration_factors'][discipline] = \
                        config.get('factor', 1.0)
        
        # Store in session state
        ProjectManager.save_project(name, project)
        return True
    
    @staticmethod
    def get_zone_groups_for_discipline(project_name: str, discipline: str) -> List[List[str]]:
        """Get zone groups for a specific discipline"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return []
        
        zone_sequence = project.get('zone_sequence', {})
        if discipline in zone_sequence:
            return zone_sequence[discipline]
        
        # If no specific sequence, return all zones in one group
        zone_floors = project.get('zone_floors', {})
        return [list(zone_floors.keys())] if zone_floors else []
    
    @staticmethod
    def update_zone_groups(project_name: str, discipline: str, zone_groups: List[List[str]]):
        """Update zone groups for a discipline"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return False
        
        if 'zone_sequence' not in project:
            project['zone_sequence'] = {}
        
        project['zone_sequence'][discipline] = zone_groups
        ProjectManager.save_project(project_name, project)
        return True
    
    @staticmethod
    def update_project_field(project_name: str, field_path: str, value):
        """Update a specific field in project"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return False
        
        # Navigate to field path
        keys = field_path.split('.')
        current = project
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
        ProjectManager.save_project(project_name, project)
        return True
    
    @staticmethod
    def get_project_statistics(project_name: str) -> Optional[Dict]:
        """Get comprehensive statistics for a project"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None
        
        basic_info = project.get('basic_info', {})
        zone_floors = project.get('zone_floors', {})
        zone_sequence = project.get('zone_sequence', {})
        calendar_settings = project.get('calendar_settings', {})
        planning_params = project.get('planning_parameters', {})
        
        # Calculate zone groups statistics
        total_groups = 0
        for groups in zone_sequence.values():
            total_groups += len(groups)
        
        # Calculate work days per week
        workweek = calendar_settings.get('workweek', [])
        work_days_per_week = len(workweek)
        
        # Get acceleration factors
        acceleration_factors = planning_params.get('acceleration_factors', {})
        avg_acceleration = sum(acceleration_factors.values()) / len(acceleration_factors) if acceleration_factors else 1.0
        
        return {
            'project_name': basic_info.get('project_name'),
            'start_date': basic_info.get('start_date'),
            'client_name': basic_info.get('client_name'),
            'zone_count': len(zone_floors),
            'total_floors': sum(zone_floors.values()),
            'disciplines_configured': len(zone_sequence),
            'total_zone_groups': total_groups,
            'work_days_per_week': work_days_per_week,
            'holidays_count': len(calendar_settings.get('holidays', [])),
            'avg_acceleration_factor': round(avg_acceleration, 2),
            'resource_buffer': planning_params.get('resource_limits', {}).get('resource_buffer', 0),
            'created_at': project.get('basic_info', {}).get('created_at'),
            'updated_at': project.get('basic_info', {}).get('updated_at'),
            'version': project.get('basic_info', {}).get('version', '1.0')
        }
    
    @staticmethod
    def export_project(project_name: str) -> Optional[str]:
        """Export project to JSON string with compression"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None
        
        try:
            # Remove large data if present
            export_data = copy.deepcopy(project)
            
            # Clear template data (can be re-uploaded)
            if 'project_data' in export_data:
                export_data['project_data']['templates'] = {
                    'tasks': None,
                    'workers': None,
                    'equipment': None,
                    'quantity': None
                }
                export_data['project_data']['uploads'] = {
                    'quantity_matrix': None,
                    'progress_data': None
                }
            
            return json.dumps(export_data, indent=2, default=str)
        except Exception as e:
            return None
    
    @staticmethod
    def import_project(project_json: str) -> Tuple[bool, str]:
        """Import project from JSON string"""
        try:
            project = json.loads(project_json)
            
            # Basic validation
            if 'basic_info' not in project or 'project_name' not in project['basic_info']:
                return False, "Invalid project format: missing basic_info or project_name"
            
            project_name = project['basic_info']['project_name']
            
            # Check for duplicate
            if project_name in SessionStateManager.get('projects', {}):
                return False, f"Project '{project_name}' already exists"
            
            # Ensure project has complete structure
            project = ProjectManager._ensure_project_structure(project)
            
            # Update timestamps
            now = datetime.now().isoformat()
            project['basic_info']['created_at'] = now
            project['basic_info']['updated_at'] = now
            
            # Store project
            ProjectManager.save_project(project_name, project)
            
            return True, f"Project '{project_name}' imported successfully"
            
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {str(e)}"
        except Exception as e:
            return False, f"Import failed: {str(e)}"
    
    @staticmethod
    def duplicate_project(source_name: str, target_name: str) -> Tuple[bool, str]:
        """Duplicate an existing project with new name"""
        source_project = ProjectManager.get_project(source_name)
        if not source_project:
            return False, f"Source project '{source_name}' not found"
        
        if target_name in SessionStateManager.get('projects', {}):
            return False, f"Target project '{target_name}' already exists"
        
        # Deep copy the project
        target_project = copy.deepcopy(source_project)
        
        # Update basic info
        target_project['basic_info']['project_name'] = target_name
        target_project['basic_info']['created_at'] = datetime.now().isoformat()
        target_project['basic_info']['updated_at'] = datetime.now().isoformat()
        
        # Clear generated data
        target_project['project_data']['schedules'] = []
        target_project['project_data']['reports'] = []
        target_project['project_data']['last_generated'] = None
        
        # Store new project
        ProjectManager.save_project(target_name, target_project)
        
        return True, f"Project duplicated to '{target_name}'"
    
    @staticmethod
    def get_configuration_summary(project_name: str) -> Dict[str, Any]:
        """Get comprehensive configuration summary"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return {}
        
        summary = {
            'project': {
                'name': project['basic_info'].get('project_name'),
                'start_date': project['basic_info'].get('start_date'),
                'status': 'Configured' if project.get('zone_floors') else 'In Setup'
            },
            'zones': {
                'count': len(project.get('zone_floors', {})),
                'total_floors': sum(project.get('zone_floors', {}).values()),
                'configured': bool(project.get('zone_floors'))
            },
            'calendar': {
                'work_days': len(project.get('calendar_settings', {}).get('workweek', [])),
                'holidays': len(project.get('calendar_settings', {}).get('holidays', [])),
                'configured': bool(project.get('calendar_settings', {}).get('workweek'))
            },
            'planning': {
                'acceleration_factors': len(project.get('planning_parameters', {}).get('acceleration_factors', {})),
                'shift_multipliers': len(project.get('planning_parameters', {}).get('shift_multipliers', {})),
                'resource_limits': bool(project.get('planning_parameters', {}).get('resource_limits'))
            },
            'templates': {
                'uploaded': SessionStateManager.has_all_uploads(),
                'status': SessionStateManager.get_upload_status()
            }
        }
        
        return summary

# Global logger
import logging
logger = logging.getLogger(__name__)