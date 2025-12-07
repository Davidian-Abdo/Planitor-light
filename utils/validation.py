# ====== Begin of utils/validation.py ======

"""
Enhanced validation module for project configurations and templates
"""
import pandas as pd
import streamlit as st
from typing import Dict, List, Tuple, Optional, Any
from services.session_state_manager import SessionStateManager

class ProjectValidator:
    """Validate project configuration data"""
    
    @staticmethod
    def validate_project_config(basic_info: Dict) -> Tuple[bool, List[str]]:
        """Validate complete project configuration"""
        errors = []
        
        if not basic_info.get('project_name'):
            errors.append("Project name is required")
        
        if not basic_info.get('start_date'):
            errors.append("Project start date is required")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_zone_floors(zone_floors: Dict) -> Tuple[bool, str]:
        """Validate zone-floors configuration"""
        if not zone_floors:
            return True, "Empty zone configuration"
        
        if len(zone_floors) > 50:
            return False, "Cannot exceed 50 zones"
        
        for zone, floors in zone_floors.items():
            if not zone or not zone.strip():
                return False, "Zone name cannot be empty"
            
            if not isinstance(floors, int) or floors < 0:
                return False, f"Invalid floor count for zone '{zone}'"
            
            if floors > 100:
                return False, f"Cannot exceed 100 floors per zone"
        
        return True, "Valid"
       
    @staticmethod
    def validate_zone_sequence(zone_sequence: Dict, available_zones: List[str]) -> Tuple[bool, List[str]]:
        """Validate zone sequence configuration"""
        errors = []
        
        for discipline, zones in zone_sequence.items():
            if not zones:
                errors.append(f"Discipline '{discipline}' has empty sequence")
            else:
                # Check for duplicates
                if len(zones) != len(set(zones)):
                    errors.append(f"Discipline '{discipline}' has duplicate zones in sequence")
                
                # Check all zones are defined
                for zone in zones:
                    if zone not in available_zones:
                        errors.append(f"Zone '{zone}' in '{discipline}' is not defined")
        
        return len(errors) == 0, errors


class TemplateValidator:
    """Validate template data (tasks, workers, equipment, quantity)"""
    
    @staticmethod
    def validate_tasks_df(df: pd.DataFrame) -> Tuple[bool, Dict[str, Any]]:
        """Validate tasks DataFrame with detailed error reporting"""
        validation_result = {
            'is_valid': False,
            'missing_columns': [],
            'invalid_columns': {},
            'missing_values': {},
            'duplicate_ids': []
        }
        
        # Required columns for tasks template
        required_columns = ['id', 'name', 'discipline', 'base_duration', 
                           'resource_type', 'task_type', 'duration_method']
        
        # Check required columns
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            validation_result['missing_columns'] = missing_cols
            return False, validation_result
        
        # Check for duplicate IDs
        duplicate_ids = df[df.duplicated('id')]['id'].tolist()
        if duplicate_ids:
            validation_result['duplicate_ids'] = duplicate_ids
        
        # Validate column values
        column_validation = {
            'id': lambda x: pd.notna(x) and str(x).strip() != '',
            'name': lambda x: pd.notna(x) and str(x).strip() != '',
            'discipline': lambda x: pd.notna(x) and str(x).strip() != '',
            'base_duration': lambda x: pd.notna(x) and float(x) > 0,
            'duration_method': lambda x: pd.notna(x) and str(x).strip().upper() in ['FIXED', 'RESOURCE_BASED', 'QUANTITY_BASED']
        }
        
        for col, validator in column_validation.items():
            if col in df.columns:
                invalid_mask = ~df[col].apply(validator)
                invalid_count = invalid_mask.sum()
                if invalid_count > 0:
                    validation_result['invalid_columns'][col] = {
                        'count': int(invalid_count),
                        'examples': df.loc[invalid_mask, col].head(5).tolist()
                    }
        
        # Check for missing values in critical columns
        for col in ['id', 'name', 'discipline', 'base_duration']:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    validation_result['missing_values'][col] = int(missing_count)
        
        # Determine if valid
        validation_result['is_valid'] = (
            len(validation_result['missing_columns']) == 0 and
            len(validation_result['invalid_columns']) == 0 and
            len(validation_result['missing_values']) == 0 and
            len(validation_result['duplicate_ids']) == 0
        )
        
        return validation_result['is_valid'], validation_result
    
    @staticmethod
    def validate_workers_df(df: pd.DataFrame) -> Tuple[bool, Dict[str, Any]]:
        """Validate workers DataFrame with detailed error reporting"""
        validation_result = {
            'is_valid': False,
            'missing_columns': [],
            'invalid_columns': {},
            'missing_values': {}
        }
        
        required_columns = ['WorkerType', 'Count', 'HourlyRate']
        
        # Check required columns
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            validation_result['missing_columns'] = missing_cols
            return False, validation_result
        
        # Validate column values
        column_validation = {
            'WorkerType': lambda x: pd.notna(x) and str(x).strip() != '',
            'Count': lambda x: pd.notna(x) and float(x) > 0,
            'HourlyRate': lambda x: pd.notna(x) and float(x) >= 0
        }
        
        for col, validator in column_validation.items():
            if col in df.columns:
                invalid_mask = ~df[col].apply(validator)
                invalid_count = invalid_mask.sum()
                if invalid_count > 0:
                    validation_result['invalid_columns'][col] = {
                        'count': int(invalid_count),
                        'examples': df.loc[invalid_mask, col].head(3).tolist()
                    }
        
        # Check for missing values
        for col in ['WorkerType', 'Count']:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    validation_result['missing_values'][col] = int(missing_count)
        
        validation_result['is_valid'] = (
            len(validation_result['missing_columns']) == 0 and
            len(validation_result['invalid_columns']) == 0 and
            len(validation_result['missing_values']) == 0
        )
        
        return validation_result['is_valid'], validation_result
    
    @staticmethod
    def validate_equipment_df(df: pd.DataFrame) -> Tuple[bool, Dict[str, Any]]:
        """Validate equipment DataFrame with detailed error reporting"""
        validation_result = {
            'is_valid': False,
            'missing_columns': [],
            'invalid_columns': {},
            'missing_values': {}
        }
        
        required_columns = ['EquipmentType', 'Count', 'HourlyRate']
        
        # Check required columns
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            validation_result['missing_columns'] = missing_cols
            return False, validation_result
        
        # Validate column values
        column_validation = {
            'EquipmentType': lambda x: pd.notna(x) and str(x).strip() != '',
            'Count': lambda x: pd.notna(x) and float(x) > 0,
            'HourlyRate': lambda x: pd.notna(x) and float(x) >= 0
        }
        
        for col, validator in column_validation.items():
            if col in df.columns:
                invalid_mask = ~df[col].apply(validator)
                invalid_count = invalid_mask.sum()
                if invalid_count > 0:
                    validation_result['invalid_columns'][col] = {
                        'count': int(invalid_count),
                        'examples': df.loc[invalid_mask, col].head(3).tolist()
                    }
        
        # Check for missing values
        for col in ['EquipmentType', 'Count']:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    validation_result['missing_values'][col] = int(missing_count)
        
        validation_result['is_valid'] = (
            len(validation_result['missing_columns']) == 0 and
            len(validation_result['invalid_columns']) == 0 and
            len(validation_result['missing_values']) == 0
        )
        
        return validation_result['is_valid'], validation_result
    
    @staticmethod
    def validate_quantity_df(df: pd.DataFrame) -> Tuple[bool, Dict[str, Any]]:
        """Validate quantity matrix DataFrame with detailed error reporting"""
        validation_result = {
            'is_valid': False,
            'missing_columns': [],
            'invalid_columns': {},
            'missing_values': {},
            'invalid_quantities': 0
        }
        
        required_columns = ['TaskID', 'Zone', 'Floor', 'Quantity']
        
        # Check required columns
        missing_cols = [col for col in required_columns if col not in df.columns]
        if missing_cols:
            validation_result['missing_columns'] = missing_cols
            return False, validation_result
        
        # Validate column values
        column_validation = {
            'TaskID': lambda x: pd.notna(x) and str(x).strip() != '',
            'Zone': lambda x: pd.notna(x) and str(x).strip() != '',
            'Floor': lambda x: pd.notna(x) and (isinstance(x, (int, float)) or str(x).strip().isdigit()),
            'Quantity': lambda x: pd.notna(x) and float(x) >= 0
        }
        
        for col, validator in column_validation.items():
            if col in df.columns:
                invalid_mask = ~df[col].apply(validator)
                invalid_count = invalid_mask.sum()
                if invalid_count > 0:
                    validation_result['invalid_columns'][col] = {
                        'count': int(invalid_count),
                        'examples': df.loc[invalid_mask, col].head(3).tolist()
                    }
        
        # Check for missing values
        for col in required_columns:
            if col in df.columns:
                missing_count = df[col].isna().sum()
                if missing_count > 0:
                    validation_result['missing_values'][col] = int(missing_count)
        
        # Check for negative quantities
        if 'Quantity' in df.columns:
            negative_quantities = (df['Quantity'] < 0).sum()
            validation_result['invalid_quantities'] = int(negative_quantities)
        
        validation_result['is_valid'] = (
            len(validation_result['missing_columns']) == 0 and
            len(validation_result['invalid_columns']) == 0 and
            len(validation_result['missing_values']) == 0 and
            validation_result['invalid_quantities'] == 0
        )
        
        return validation_result['is_valid'], validation_result
    
    @staticmethod
    def validate_quantity_template_compatibility(quantity_df: pd.DataFrame, 
                                               task_source_df: pd.DataFrame,
                                               zone_floors: Dict) -> Tuple[bool, Dict[str, Any]]:
        """
        Validate that quantity template matches task source and zone configuration.
        
        Returns: (is_valid, validation_result)
        """
        validation_result = {
            'is_valid': False,
            'missing_tasks': [],
            'missing_zones': [],
            'missing_floors': [],
            'task_count': 0,
            'row_count': 0
        }
        
        try:
            # Get unique tasks from quantity template
            quantity_tasks = set(quantity_df['TaskID'].dropna().unique())
            source_tasks = set(task_source_df['id'].dropna().unique())
            
            # Check for tasks in quantity template not in source
            missing_in_source = quantity_tasks - source_tasks
            if missing_in_source:
                validation_result['missing_tasks'] = list(missing_in_source)[:10]  # Limit to 10
            
            # Check zones
            quantity_zones = set(quantity_df['Zone'].dropna().unique())
            project_zones = set(zone_floors.keys())
            
            missing_zones = quantity_zones - project_zones
            if missing_zones:
                validation_result['missing_zones'] = list(missing_zones)
            
            # Check floors per zone
            for zone in quantity_zones:
                if zone in project_zones:
                    max_floor = zone_floors[zone]
                    zone_floors_in_df = quantity_df[quantity_df['Zone'] == zone]['Floor'].unique()
                    for floor in zone_floors_in_df:
                        if floor > max_floor:
                            validation_result['missing_floors'].append(f"{zone}-F{floor}")
            
            validation_result['task_count'] = len(quantity_tasks)
            validation_result['row_count'] = len(quantity_df)
            
            # Determine validity
            validation_result['is_valid'] = (
                len(validation_result['missing_tasks']) == 0 and
                len(validation_result['missing_zones']) == 0 and
                len(validation_result['missing_floors']) == 0
            )
            
        except Exception as e:
            validation_result['error'] = str(e)
        
        return validation_result['is_valid'], validation_result

# Helper function for validation display
def display_validation_results(is_valid: bool, validation_result: Dict[str, Any], template_name: str):
    """Display validation results in Streamlit"""
    if is_valid:
        st.success(f"✅ {template_name} validation passed")
        return True
    
    st.error(f"❌ {template_name} validation failed")
    
    with st.expander("View validation details", expanded=True):
        if validation_result.get('missing_columns'):
            st.error(f"**Missing columns:** {', '.join(validation_result['missing_columns'])}")
        
        if validation_result.get('missing_values'):
            st.warning("**Missing values found:**")
            for col, count in validation_result['missing_values'].items():
                st.warning(f"  - {col}: {count} rows with missing values")
        
        if validation_result.get('invalid_columns'):
            st.warning("**Invalid values found:**")
            for col, details in validation_result['invalid_columns'].items():
                st.warning(f"  - {col}: {details['count']} invalid rows")
                if details['examples']:
                    st.caption(f"    Examples: {', '.join(map(str, details['examples'][:3]))}")
        
        if validation_result.get('duplicate_ids'):
            st.warning(f"**Duplicate IDs:** {len(validation_result['duplicate_ids'])} found")
            st.caption(f"First few: {', '.join(map(str, validation_result['duplicate_ids'][:3]))}")
        
        if validation_result.get('invalid_quantities', 0) > 0:
            st.warning(f"**Invalid quantities:** {validation_result['invalid_quantities']} negative values found")
    
    return False