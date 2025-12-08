"""
Enhanced Template Utilities with Zone/Floor Integration
"""
import pandas as pd
import io
from typing import Dict, List, Optional
from utils.load_defaults import load_default_tasks
from services.session_state_manager import SessionStateManager
import logging
from planning_engine.task_generator import dataframe_to_basetasks 
from planning_engine.task_generator import TaskGenerator

logger = logging.getLogger(__name__)

class TemplateExporter:
    """Export templates with zone/floor integration"""
    
    @staticmethod
    def export_tasks_template() -> bytes:
        """Export full tasks template as Excel bytes"""
        df = load_default_tasks()
        
        # Ensure duration_method column exists
        if 'duration_method' not in df.columns:
            df['duration_method'] = 'FIXED'
        
        # Create Excel file in memory
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Tasks_Template', index=False)
            worksheet = writer.sheets['Tasks_Template']
            for i, col in enumerate(df.columns):
                column_width = max(df[col].astype(str).map(len).max(), len(col))
                worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 50)
        
        return output.getvalue()
    
    @staticmethod
    def export_quantity_template() -> bytes:
        """
         Export quantity template based on current project configuration.
        Generates tasks repeated per zone per floor using TaskGenerator logic.
        """
        # Get active project
        if not SessionStateManager.has_active_project():
            logger.error("No active project for quantity template")
            return b""
    
        project = SessionStateManager.get_active_project()
        if not project:
            logger.error("Project data not found")
            return b""
    
        # Get zone configuration
        zone_floors = project.get('zone_floors', {})
        if not zone_floors:
            logger.error("No zones configured")
            return b""
    
        # Get tasks source (uploaded or default)
        uploaded_tasks = SessionStateManager.get('uploaded_tasks')
        if uploaded_tasks is not None and not uploaded_tasks.empty:
            task_source_df = uploaded_tasks
            source_note = "uploaded"
            logger.info("Using uploaded tasks for quantity template")
        else:
            task_source_df = load_default_tasks()
            source_note = "default"
            logger.info("Using default tasks for quantity template")
    
        # Get zone sequence configuration if exists
        zone_sequence = project.get('zone_sequence', {})
    
        logger.info(f"Generating quantity template from {source_note} tasks for {len(zone_floors)} zones")
    
        try:
            # Convert tasks DataFrame to BaseTask dictionary
            base_tasks = dataframe_to_basetasks(task_source_df)
        
            if not base_tasks:
                logger.error("Failed to convert tasks to BaseTask objects")
                return b""
        
            logger.info(f"Converted {len(base_tasks)} tasks to BaseTask objects")
        
            # Log some sample tasks to check repeat_on_floor attribute
            for task_id, task in list(base_tasks.items())[:5]:
                logger.debug(f"Task {task_id}: repeat_on_floor={getattr(task, 'repeat_on_floor', True)}")
        
            # Generate task combinations per zone per floor
            quantity_combinations = TaskGenerator.generate_task_combinations(
            base_tasks,
            zone_floors,
            zone_sequence,
            include_all_combinations=True  # Important: include all combinations for template
            )
        
            logger.info(f"Generated {len(quantity_combinations)} task combinations")
        
            if not quantity_combinations:
                logger.error("Failed to generate task combinations")
                return b""
        
            # Convert combinations to DataFrame format for quantity template
            rows = []
            for combo in quantity_combinations:
                base_task = combo['base_task']
                rows.append({
                'TaskID': base_task.id,
                'TaskName': base_task.name,
                'Discipline': base_task.discipline,
                'Zone': combo['zone'],
                'Floor': combo['floor'],
                'Quantity': '',  # Empty for user to fill
                'Notes': ''  # Optional notes column
                })
        
            quantity_df = pd.DataFrame(rows)
        
            # Sort for better usability
            quantity_df = quantity_df.sort_values(['Discipline', 'Zone', 'Floor', 'TaskID'])
        
            logger.info(f"Created DataFrame with {len(quantity_df)} rows")
        
            # Show sample statistics
            sample_stats = {
            'total_rows': len(quantity_df),
            'unique_tasks': quantity_df['TaskID'].nunique(),
            'zones': quantity_df['Zone'].nunique(),
            'max_floor': quantity_df['Floor'].max(),
            'disciplines': quantity_df['Discipline'].nunique()
            }
            logger.info(f"Quantity template statistics: {sample_stats}")
        
            # Log first few rows for debugging
            if len(quantity_df) < 30:
                logger.info(f"All rows: {quantity_df.to_dict('records')}")
        
            # Create Excel file
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Write quantity template sheet
                quantity_df.to_excel(writer, sheet_name='Quantity_Template', index=False)
            
                # Add instructions sheet
                instructions = pd.DataFrame({
                'Column': ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'Quantity', 'Notes'],
                'Description': [
                    'Task identifier (from tasks template)',
                    'Task name (for reference)',
                    'Discipline category',
                    'Zone name (must match project setup)',
                    'Floor number (0 for ground floor)',
                    'Quantity to complete (fill this column only)',
                    'Optional notes'
                    ],
                'Required': ['Yes', 'No', 'No', 'Yes', 'Yes', 'Yes', 'No'],
                'Example': ['PRE-01', 'Validation Plan', 'Préliminaires', 'ZoneA', '0', '150.5', 'Special handling']
                })
                instructions.to_excel(writer, sheet_name='Instructions', index=False)
            
                # Format worksheets
                for sheet_name in writer.sheets:
                    worksheet = writer.sheets[sheet_name]
                    for i, col in enumerate(worksheet.iter_cols(min_row=1, max_row=1, min_col=1, max_col=worksheet.max_column)):
                        column_width = max(len(str(cell.value)) for cell in col)
                        worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 30)
        
            logger.info(f"✅ Generated quantity template with {len(quantity_df)} rows from {len(base_tasks)} base tasks")
        
            return output.getvalue()
        
        except Exception as e:
            logger.error(f"❌ Error generating quantity template: {e}", exc_info=True)
            return b""
    
    @staticmethod
    def export_workers_template() -> bytes:
        """Export workers template"""
        from utils.load_defaults import load_default_workers
        df = load_default_workers()
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Workers_Template', index=False)
            worksheet = writer.sheets['Workers_Template']
            for i, col in enumerate(df.columns):
                column_width = max(df[col].astype(str).map(len).max(), len(col))
                worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 30)
        
        return output.getvalue()
    
    @staticmethod
    def export_equipment_template() -> bytes:
        """Export equipment template"""
        from utils.load_defaults import load_default_equipments
        df = load_default_equipments()
        
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Equipment_Template', index=False)
            worksheet = writer.sheets['Equipment_Template']
            for i, col in enumerate(df.columns):
                column_width = max(df[col].astype(str).map(len).max(), len(col))
                worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 30)
        
        return output.getvalue()