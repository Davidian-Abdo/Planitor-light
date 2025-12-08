"""
Centralized template handling service
"""
import pandas as pd
from typing import Tuple, Dict, Optional
from utils.file_utils import FileHandler
from utils.validation import TemplateValidator
from services.session_state_manager import SessionStateManager
from planning_engine.task_generator import dataframe_to_basetasks

class TemplateService:
    
    @staticmethod
    def upload_and_validate(template_type: str, file) -> Tuple[Optional[pd.DataFrame], Dict]:
        """Upload and validate template file."""
        df, error = FileHandler.read_uploaded_file(file, template_type)
        
        if error:
            return None, {'error': error, 'is_valid': False}
        
        # Validate based on type
        if template_type == 'tasks':
            is_valid, validation_result = TemplateValidator.validate_tasks_df(df)
        elif template_type == 'workers':
            is_valid, validation_result = TemplateValidator.validate_workers_df(df)
        elif template_type == 'equipment':
            is_valid, validation_result = TemplateValidator.validate_equipment_df(df)
        elif template_type == 'quantity':
            is_valid, validation_result = TemplateValidator.validate_quantity_df(df)
        else:
            return None, {'error': f'Unknown template type: {template_type}', 'is_valid': False}
        
        validation_result['is_valid'] = is_valid
        return df, validation_result
    
    @staticmethod
    def store_template(template_type: str, df: pd.DataFrame, validation_result: Dict):
        """Store template with validation."""
        SessionStateManager.set_template_data(template_type, df)
        SessionStateManager.set_validation_result(template_type, validation_result)