"""
Enhanced project manager with zone group support
"""
import streamlit as st
import re
import json
import copy
from typing import Dict, Optional, Tuple, List, Any
from datetime import datetime
from services.session_state_manager import SessionStateManager

class ProjectManager:
    """Enhanced project manager with zone group support"""
    
    # Default project structure template with zone groups
    DEFAULT_PROJECT_STRUCTURE = {
        'basic_info': {
            'project_name': '',
            'start_date': None,
            'client_name': '',
            'description': '',
            'created_at': None,
            'updated_at': None
        },
        'zone_floors': {},
        'zone_sequence': {},  # Format: {discipline: [[zone1, zone2], [zone3]]}
        'advanced_settings': {
            'work_hours_per_day': 8,
            'acceleration_factor': 1.0,
            'shift_type': 'Day Only'
        },
        'project_data': {
            'templates': {
                'tasks': None,
                'workers': None,
                'equipment': None
            },
            'uploads': {
                'quantity_matrix': None,
                'progress_data': None
            },
            'schedules': [] 
        }
    }
    
    @staticmethod
    def get_project(project_name: str) -> Optional[Dict]:
        """Get a specific project by name"""
        projects = SessionStateManager.get('projects', {})
        return projects.get(project_name)
    
    @staticmethod
    def save_project(project_name: str, project_data: Dict):
        """Save project data"""
        projects = SessionStateManager.get('projects', {})
        projects[project_name] = project_data
        SessionStateManager.set('projects', projects)
    
    @staticmethod
    def create_project(name: str) -> bool:
        """Create new project with complete structure"""
        if not name or not name.strip():
            return False
        
        # Check for duplicate
        if name in SessionStateManager.get('projects', {}):
            return False
        
        # Create project structure
        project = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE)
        project['basic_info']['project_name'] = name
        project['basic_info']['start_date'] = datetime.now().date()
        project['basic_info']['created_at'] = datetime.now().isoformat()
        project['basic_info']['updated_at'] = datetime.now().isoformat()
        
        # Store in session state
        ProjectManager.save_project(name, project)
        SessionStateManager.set('active_project', name)
        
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
    def is_zone_in_discipline(project_name: str, discipline: str, zone: str) -> bool:
        """Check if a zone is included in a discipline's zone sequence"""
        zone_groups = ProjectManager.get_zone_groups_for_discipline(project_name, discipline)
        
        # Flatten all groups
        all_zones = []
        for group in zone_groups:
            all_zones.extend(group)
        
        return zone in all_zones
    
    @staticmethod
    def update_zone_groups(project_name: str, discipline: str, zone_groups: List[List[str]]):
        """Update zone groups for a discipline"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return False
        
        if 'zone_sequence' not in project:
            project['zone_sequence'] = {}
        
        project['zone_sequence'][discipline] = zone_groups
        project['basic_info']['updated_at'] = datetime.now().isoformat()
        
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
        project['basic_info']['updated_at'] = datetime.now().isoformat()
        
        ProjectManager.save_project(project_name, project)
        return True
    
    @staticmethod
    def get_project_statistics(project_name: str) -> Optional[Dict]:
        """Get statistics for a project"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None
        basic_info = project.get('basic_info', {})
        zone_floors = project.get('zone_floors', {})
        zone_sequence = project.get('zone_sequence', {})
        
        # Calculate zone groups statistics
        total_groups = 0
        for groups in zone_sequence.values():
            total_groups += len(groups)
        
        return {
            'project_name': basic_info.get('project_name'),
            'start_date': basic_info.get('start_date'),
            'client_name': basic_info.get('client_name'),
            'zone_count': len(zone_floors),
            'total_floors': sum(zone_floors.values()),
            'disciplines_configured': len(zone_sequence),

            'created_at': project.get('basic_info', {}).get('created_at'),
            'updated_at': project.get('basic_info', {}).get('updated_at')
        }
    
    @staticmethod
    def export_project(project_name: str) -> Optional[str]:
        """Export project to JSON string"""
        project = ProjectManager.get_project(project_name)
        if not project:
            return None
        
        return json.dumps(project, indent=2, default=str)
    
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
            for key in ProjectManager.DEFAULT_PROJECT_STRUCTURE:
                if key not in project:
                    project[key] = copy.deepcopy(ProjectManager.DEFAULT_PROJECT_STRUCTURE[key])
            
            # Update timestamps
            project['basic_info']['created_at'] = datetime.now().isoformat()
            project['basic_info']['updated_at'] = datetime.now().isoformat()
            
            # Store project
            ProjectManager.save_project(project_name, project)
            
            return True, f"Project '{project_name}' imported successfully"
            
        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {str(e)}"
        except Exception as e:
            return False, f"Import failed: {str(e)}"
    
    @staticmethod
    def duplicate_project(source_name: str, target_name: str) -> Tuple[bool, str]:
        """Duplicate an existing project"""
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
        
        # Store new project
        ProjectManager.save_project(target_name, target_project)
        
        return True, f"Project duplicated to '{target_name}'"