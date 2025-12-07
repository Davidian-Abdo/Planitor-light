"""
Enhanced Template Utilities with Zone/Floor Integration
"""
import pandas as pd
import io
from typing import Dict, List, Optional
from utils.load_defaults import load_default_tasks
from services.session_state_manager import SessionStateManager
import logging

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
        Generates tasks repeated per zone per floor following task_generator logic.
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
            task_source = uploaded_tasks
            source_note = "uploaded"
        else:
            task_source = load_default_tasks()
            source_note = "default"
        
        # Get zone sequence configuration if exists
        zone_sequence = project.get('zone_sequence', {})
        
        logger.info(f"Generating quantity template from {source_note} tasks for {len(zone_floors)} zones")
        
        # Generate quantity template using same logic as task_generator
        quantity_rows = []
        
        for _, task_row in task_source.iterrows():
            try:
                task_id = str(task_row['id'])
                task_name = str(task_row['name'])
                discipline = str(task_row['discipline'])
                
                # Get repeat_on_floor flag
                repeat_on_floor = bool(task_row.get('repeat_on_floor', True))
                
                # Determine allowed zones for this discipline
                if discipline in zone_sequence:
                    # Use zone sequence configuration
                    allowed_zones = []
                    for group in zone_sequence[discipline]:
                        allowed_zones.extend(group)
                else:
                    # Default: all zones
                    allowed_zones = list(zone_floors.keys())
                
                # Generate rows for each zone and floor
                for zone in allowed_zones:
                    if zone not in zone_floors:
                        continue
                    
                    max_floors = zone_floors[zone]
                    
                    if repeat_on_floor:
                        # Generate for each floor
                        for floor in range(0, max_floors + 1):
                            quantity_rows.append({
                                'TaskID': task_id,
                                'TaskName': task_name,
                                'Discipline': discipline,
                                'Zone': zone,
                                'Floor': floor,
                                'Quantity': ''  # Empty for user to fill
                            })
                    else:
                        # Only ground floor (0)
                        quantity_rows.append({
                            'TaskID': task_id,
                            'TaskName': task_name,
                            'Discipline': discipline,
                            'Zone': zone,
                            'Floor': 0,
                            'Quantity': ''
                        })
                        
            except Exception as e:
                logger.warning(f"Skipping task {task_row.get('id')}: {e}")
                continue
        
        # Create DataFrame
        quantity_df = pd.DataFrame(quantity_rows)
        
        # Sort for better usability
        quantity_df = quantity_df.sort_values(['Discipline', 'Zone', 'Floor', 'TaskID'])
        
        # Create Excel file
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            quantity_df.to_excel(writer, sheet_name='Quantity_Template', index=False)
            
            # Add instructions sheet
            instructions = pd.DataFrame({
                'Column': ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'Quantity'],
                'Description': [
                    'Task identifier (from tasks template)',
                    'Task name (for reference)',
                    'Discipline category',
                    'Zone name (must match project setup)',
                    'Floor number (0 for ground floor)',
                    'Quantity to complete (fill this column only)'
                ],
                'Example': [
                    'PRE-01',
                    'Validation Plan Implantation EXE',
                    'Préliminaires',
                    'ZoneA',
                    '0',
                    '1.0'
                ]
            })
            instructions.to_excel(writer, sheet_name='Instructions', index=False)
            
            # Format worksheets
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for i, col in enumerate(worksheet.iter_cols(min_row=1, max_row=1, min_col=1, max_col=worksheet.max_column)):
                    column_width = max(len(str(cell.value)) for cell in col)
                    worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 30)
        
        logger.info(f"Generated quantity template with {len(quantity_df)} rows")
        return output.getvalue()
    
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