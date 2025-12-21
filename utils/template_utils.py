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
        
        # Create Excel file in memory with instructions
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Tasks sheet
            df.to_excel(writer, sheet_name='Tasks_Template', index=False)
            
            # Instructions sheet with FloorScope explanations
            instructions_data = {
                'Column': [
                    'id', 'name', 'discipline', 'sub_discipline', 'base_duration',
                    'duration_method', 'unit_duration', 'resource_type', 'task_type',
                    'min_crews_needed', 'min_equipment_needed', 'predecessors',
                    'cross_floor_links', 'repeat_on_floor', 'floor_scope', 'delay',
                    'weather_sensitive', 'quality_gate', 'included'
                ],
                'Description': [
                    'Unique task identifier',
                    'Task description',
                    'Main discipline category',
                    'Sub-discipline specialization',
                    'Base duration in days',
                    'Duration calculation method: FIXED, QUANTITY_BASED, or RESOURCE_BASED',
                    'Time per unit (for QUANTITY_BASED tasks only)',
                    'Primary resource type required',
                    'Task type: WORKER, EQUIPMENT, HYBRID, SUPERVISION',
                    'Minimum number of crews needed',
                    'Dictionary of minimum equipment needed (e.g., {"Grue": 1})',
                    'List of predecessor task IDs',
                    'List of task IDs that must be synchronized across floors',
                    'Whether task repeats on each floor (True/False)',
                    'Floor scope pattern (see FloorScope Patterns sheet)',
                    'Delay after predecessor completion (days)',
                    'Whether task is weather sensitive (True/False)',
                    'Whether task requires quality gate (True/False)',
                    'Whether task is included in schedule (True/False)'
                ],
                'Required': [
                    'Yes', 'Yes', 'Yes', 'No', 'Yes',
                    'Yes', 'Conditional', 'Yes', 'Yes',
                    'Yes', 'No', 'No', 'No', 'Yes',
                    'Yes', 'No', 'No', 'No', 'Yes'
                ]
            }
            
            instructions_df = pd.DataFrame(instructions_data)
            instructions_df.to_excel(writer, sheet_name='Instructions', index=False)
            
            # UPDATED: Add FloorScope patterns sheet as per instructions
            floorscope_patterns = {
                'floor_scope': [
                    'all', 'ground_only', 'rooftop_only', 'basement', 
                    'multi_basement', 'none'
                ],
                'Meaning': [
                    'Repeat on all floors (0..max)',
                    'Only ground floor (0)',
                    'Only top floor (roof)',
                    'Single basement level (-1)',
                    'Multiple basements (-1, -2, ...)',
                    'No floor dimension (façade, site)'
                ],
                'Typical Use': [
                    'Most structural tasks (columns, beams, slabs)',
                    'Ground floor specific tasks (entrance, lobby)',
                    'Roof installation, HVAC equipment',
                    'Single basement level tasks',
                    'Multi-level basement construction',
                    'Site preparation, façade work, external works'
                ]
            }
            
            floorscope_df = pd.DataFrame(floorscope_patterns)
            floorscope_df.to_excel(writer, sheet_name='FloorScope_Patterns', index=False)
            
            # Format worksheets
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for i, col in enumerate(worksheet.iter_cols(min_row=1, max_row=1, min_col=1, max_col=worksheet.max_column)):
                    column_width = max(len(str(cell.value)) for cell in col)
                    worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 50)
        
        return output.getvalue()
    
    @staticmethod
    def export_quantity_template() -> bytes:
        """Export quantity template based on current project configuration"""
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
                include_all_combinations=True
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
        
            # Create Excel file with comprehensive instructions
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                # Write quantity template sheet
                quantity_df.to_excel(writer, sheet_name='Quantity_Template', index=False)
            
                # Add instructions sheet with floor numbering explanation
                instructions = pd.DataFrame({
                    'Column': ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'Quantity', 'Notes'],
                    'Description': [
                        'Task identifier (from tasks template)',
                        'Task name (for reference)',
                        'Discipline category',
                        'Zone name (must match project setup)',
                        'Floor number (see Floor Numbering Guide below)',
                        'Quantity to complete (fill this column only)',
                        'Optional notes'
                    ],
                    'Required': ['Yes', 'No', 'No', 'Yes', 'Yes', 'Yes', 'No'],
                    'Example': ['PRE-01', 'Validation Plan', 'Préliminaires', 'ZoneA', '0', '150.5', 'Special handling']
                })
                instructions.to_excel(writer, sheet_name='Instructions', index=False)
                
                # Add floor numbering guide
                floor_guide = pd.DataFrame({
                    'Floor Number': ['-2', '-1', '0', '1', '2', 'Max'],
                    'Label': ['B2', 'B1', 'GF', 'L1', 'L2', 'Roof'],
                    'Description': [
                        'Second basement level',
                        'First basement level',
                        'Ground Floor',
                        'First floor above ground',
                        'Second floor above ground',
                        'Top floor / Roof level'
                    ]
                })
                floor_guide.to_excel(writer, sheet_name='Floor_Numbering_Guide', index=False)
            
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
            
            # Add instructions
            instructions = pd.DataFrame({
                'Column': ['WorkerType', 'Count', 'HourlyRate', 'ProductivityRates', 'Skills', 'MaxCrews'],
                'Description': [
                    'Type of worker (e.g., "BétonArmé", "Ferrailleur")',
                    'Total number of workers available',
                    'Hourly rate in currency units',
                    'Dictionary of productivity rates per task (e.g., {"GO-S-03": 5})',
                    'Comma-separated list of skills',
                    'Dictionary of maximum crews per task (e.g., {"GO-S-03": 25})'
                ],
                'Required': ['Yes', 'Yes', 'Yes', 'No', 'No', 'No']
            })
            instructions.to_excel(writer, sheet_name='Instructions', index=False)
            
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for i, col in enumerate(worksheet.iter_cols(min_row=1, max_row=1, min_col=1, max_col=worksheet.max_column)):
                    column_width = max(len(str(cell.value)) for cell in col)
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
            
            # Add instructions
            instructions = pd.DataFrame({
                'Column': ['EquipmentType', 'Count', 'HourlyRate', 'ProductivityRates', 'Type', 'MaxEquipment'],
                'Description': [
                    'Type of equipment (e.g., "Grue à tour", "Pump")',
                    'Total number of equipment units available',
                    'Hourly rate in currency units',
                    'Dictionary of productivity rates per task',
                    'Equipment category (heavy, medium, light, specialized)',
                    'Dictionary of maximum equipment per task'
                ],
                'Required': ['Yes', 'Yes', 'Yes', 'No', 'No', 'No']
            })
            instructions.to_excel(writer, sheet_name='Instructions', index=False)
            
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for i, col in enumerate(worksheet.iter_cols(min_row=1, max_row=1, min_col=1, max_col=worksheet.max_column)):
                    column_width = max(len(str(cell.value)) for cell in col)
                    worksheet.column_dimensions[chr(65 + i)].width = min(column_width + 2, 30)
        
        return output.getvalue()