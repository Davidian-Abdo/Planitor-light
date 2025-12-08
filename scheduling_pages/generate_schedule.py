"""
Generate Construction Schedule - Final Version with Validation
Uses centralized utilities and ProjectManager for configuration
"""

import streamlit as st
import pandas as pd
import logging
import os
from typing import Dict, Optional, Tuple
from datetime import datetime

from planning_engine.scheduler import AdvancedScheduler
from planning_engine.duration import DurationCalculator
from planning_engine.calendar import AdvancedCalendar
from planning_engine.task_generator import TaskGenerator, dataframe_to_basetasks
from defaults.domain_models import BaseTask
from reporting import generate_interactive_gantt, BasicReporter
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.validation import TemplateValidator, display_validation_results
from utils.file_utils import FileHandler
from .zone_sequence_tab import render_zone_sequence_editor

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)


# ================================
# SCHEDULE GENERATION
# ================================

def run_schedule(zone_floors: Dict, quantity_matrix: Dict, start_date: pd.Timestamp,
                 workers_dict: Dict, equipment_dict: Dict,
                 zone_sequence: Optional[Dict] = None,
                 project_config: Optional[Dict] = None) -> Tuple[Dict, str, pd.DataFrame]:
    """Run scheduling with all inputs - Uses centralized utilities"""
    
    # Get base tasks from uploaded file using FileHandler
    uploaded_tasks = SessionStateManager.get('uploaded_tasks')
    if uploaded_tasks is None or uploaded_tasks.empty:
        raise ValueError("No tasks data available. Please upload tasks template.")
    
    # Use centralized converter
    base_tasks = dataframe_to_basetasks(uploaded_tasks)
    
    if not base_tasks:
        raise ValueError("No valid tasks found in uploaded template.")
    
    # Get project configuration
    if not project_config:
        project_config = ProjectManager.get_active_project_config()
    
    # Generate tasks with project configuration
    tasks = TaskGenerator.generate_tasks(
        base_tasks, 
        zone_floors, 
        discipline_zone_cfg=zone_sequence,
        quantity_matrix=quantity_matrix,
        project_config=project_config
    )
    
    if not tasks:
        raise ValueError("No tasks generated. Check zone configuration.")
    
    # Create calendar from project configuration
    calendar_config = project_config.get('calendar', {})
    workweek = calendar_config.get('workweek', [0, 1, 2, 3, 4, 5])  # Mon-Sat
    
    calendar = AdvancedCalendar(
        start_date=start_date, 
        holidays=calendar_config.get('holidays', []),
        workweek=workweek
    )
    shift_type= project_config.get('shift_type')
    shift_factor=project_config.get('shift_multipliers').get(shift_type)
    # Create duration calculator with project configuration
    duration_calc = DurationCalculator(
        workers_dict, 
        equipment_dict, 
        quantity_matrix,
        acceleration_factors=project_config.get('acceleration', {}),
        shift_factor=shift_factor,
        project_config=project_config
    )  
    
    # Create scheduler
    scheduler = AdvancedScheduler(
        tasks, 
        workers_dict, 
        equipment_dict, 
        calendar, 
        duration_calc
    )
    
    # Generate schedule
    schedule = scheduler.generate()
    
    # Generate reports
    reporter = BasicReporter(tasks, schedule, scheduler.worker_manager, 
                           scheduler.equipment_manager, calendar)
    output_folder = reporter.export_all()
    schedule_df = reporter.schedule_df
    
    return schedule, output_folder, schedule_df


# ================================
# MAIN GENERATOR CLASS
# ================================

class ScheduleGenerator:

    @staticmethod
    def validate_uploaded_files() -> Tuple[bool, str]:
        """Validate that all required files are uploaded and valid"""
        required_files = ['tasks', 'quantity', 'workers', 'equipment']
        missing_files = []
        
        for file_type in required_files:
            data = SessionStateManager.get(f'uploaded_{file_type}')
            if data is None or (isinstance(data, pd.DataFrame) and data.empty):
                missing_files.append(file_type)
        
        if missing_files:
            return False, f"Missing required files: {', '.join(missing_files)}"
        
        return True, "All files uploaded"

    @staticmethod
    def validate_template_files() -> Tuple[bool, Dict[str, Dict]]:
        """Validate all uploaded template files content using centralized validation"""
        validation_results = {}
        all_valid = True
        
        # Validate tasks template
        tasks_df = SessionStateManager.get('uploaded_tasks')
        if tasks_df is not None and not tasks_df.empty:
            is_valid, validation_result = TemplateValidator.validate_tasks_df(tasks_df)
            validation_results['tasks'] = validation_result
            if not is_valid:
                all_valid = False
                SessionStateManager.set('tasks_validation_result', validation_result)
        else:
            all_valid = False
            validation_results['tasks'] = {'error': 'No tasks template uploaded'}
        
        # Validate quantity matrix
        quantity_df = SessionStateManager.get('uploaded_quantity')
        if quantity_df is not None and not quantity_df.empty:
            is_valid, validation_result = TemplateValidator.validate_quantity_df(quantity_df)
            validation_results['quantity'] = validation_result
            if not is_valid:
                all_valid = False
                SessionStateManager.set('quantity_validation_result', validation_result)
        else:
            all_valid = False
            validation_results['quantity'] = {'error': 'No quantity matrix uploaded'}
        
        # Validate workers template
        workers_df = SessionStateManager.get('uploaded_workers')
        if workers_df is not None and not workers_df.empty:
            is_valid, validation_result = TemplateValidator.validate_workers_df(workers_df)
            validation_results['workers'] = validation_result
            if not is_valid:
                all_valid = False
                SessionStateManager.set('workers_validation_result', validation_result)
        else:
            all_valid = False
            validation_results['workers'] = {'error': 'No workers template uploaded'}
        
        # Validate equipment template
        equipment_df = SessionStateManager.get('uploaded_equipment')
        if equipment_df is not None and not equipment_df.empty:
            is_valid, validation_result = TemplateValidator.validate_equipment_df(equipment_df)
            validation_results['equipment'] = validation_result
            if not is_valid:
                all_valid = False
                SessionStateManager.set('equipment_validation_result', validation_result)
        else:
            all_valid = False
            validation_results['equipment'] = {'error': 'No equipment template uploaded'}
        
        return all_valid, validation_results

    @staticmethod
    def display_validation_results():
        """Display validation results for all templates"""
        st.subheader("📋 Template Validation Results")
        
        validation_results = {
            'tasks': SessionStateManager.get('tasks_validation_result'),
            'quantity': SessionStateManager.get('quantity_validation_result'),
            'workers': SessionStateManager.get('workers_validation_result'),
            'equipment': SessionStateManager.get('equipment_validation_result')
        }
        
        all_valid = True
        
        for template_type, result in validation_results.items():
            if result:
                template_name = template_type.replace('_', ' ').title()
                is_valid = result.get('is_valid', False) if isinstance(result, dict) else False
                
                if is_valid:
                    st.success(f"✅ {template_name}: Valid")
                else:
                    st.error(f"❌ {template_name}: Invalid")
                    all_valid = False
                    
                    # Show details in expander
                    with st.expander(f"View {template_name} validation issues", expanded=False):
                        if isinstance(result, dict):
                            if result.get('missing_columns'):
                                st.error(f"**Missing columns:** {', '.join(result['missing_columns'])}")
                            
                            if result.get('missing_values'):
                                st.warning("**Missing values found:**")
                                for col, count in result.get('missing_values', {}).items():
                                    st.warning(f"  - {col}: {count} rows with missing values")
                            
                            if result.get('invalid_columns'):
                                st.warning("**Invalid values found:**")
                                for col, details in result.get('invalid_columns', {}).items():
                                    st.warning(f"  - {col}: {details['count']} invalid rows")
                                    if details.get('examples'):
                                        st.caption(f"    Examples: {', '.join(map(str, details['examples'][:3]))}")
                            
                            if result.get('duplicate_ids'):
                                st.warning(f"**Duplicate IDs:** {len(result['duplicate_ids'])} found")
                                st.caption(f"First few: {', '.join(map(str, result['duplicate_ids'][:3]))}")
                            
                            if result.get('invalid_quantities', 0) > 0:
                                st.warning(f"**Invalid quantities:** {result['invalid_quantities']} negative values found")
        
        return all_valid

    @staticmethod
    def generate_schedule():
        """Main schedule generation - Uses centralized utilities"""
        try:
            progress_bar = st.progress(0)
            status_text = st.empty()

            # ------------------
            # Step 1: Validate files exist
            # ------------------
            status_text.subheader("📋 Checking Uploaded Files...")
            is_valid, message = ScheduleGenerator.validate_uploaded_files()
            if not is_valid:
                st.error(f"❌ {message}")
                return False
            
            progress_bar.progress(10)

            # ------------------
            # Step 2: Validate template content
            # ------------------
            status_text.subheader("🔍 Validating Template Content...")
            all_valid, validation_results = ScheduleGenerator.validate_template_files()
            
            if not all_valid:
                st.error("❌ Template validation failed")
                ScheduleGenerator.display_validation_results()
                return False
            
            progress_bar.progress(30)

            # Get project using ProjectManager
            project = ProjectManager.get_or_create_active_project()
            if not project:
                st.error("❌ Project data not found")
                return False
            
            zone_floors = project.get("zone_floors", {})
            if not zone_floors:
                st.error("❌ No zones configured. Please configure zones in Project Setup.")
                return False

            # ------------------
            # Step 3: Parse all data using FileHandler
            # ------------------
            status_text.subheader("📊 Parsing Uploaded Data...")
            
            # Parse quantity matrix using FileHandler
            quantity_df = SessionStateManager.get('uploaded_quantity')
            if quantity_df is None or quantity_df.empty:
                st.error("❌ No quantity data available")
                return False
            
            # Convert to quantity matrix format
            quantity_matrix = {}
            for _, row in quantity_df.iterrows():
                try:
                    task_id = str(row['TaskID'])
                    zone = str(row['Zone'])
                    floor = int(row['Floor'])
                    quantity = float(row['Quantity']) if pd.notna(row['Quantity']) else 0.0
                    
                    if task_id not in quantity_matrix:
                        quantity_matrix[task_id] = {}
                    if floor not in quantity_matrix[task_id]:
                        quantity_matrix[task_id][floor] = {}
                    
                    quantity_matrix[task_id][floor][zone] = quantity
                except Exception as e:
                    logger.warning(f"Failed to parse quantity row: {e}")
                    continue
            
            if not quantity_matrix:
                st.error("❌ Failed to parse quantity matrix. Check file format.")
                return False
            
            # Parse workers using FileHandler
            workers_df = SessionStateManager.get('uploaded_workers')
            if workers_df is None or workers_df.empty:
                st.error("❌ No workers data available")
                return False
            
            # Parse equipment using FileHandler
            equipment_df = SessionStateManager.get('uploaded_equipment')
            if equipment_df is None or equipment_df.empty:
                st.error("❌ No equipment data available")
                return False
            
            progress_bar.progress(50)

            # ------------------
            # Step 4: Get project settings
            # ------------------
            status_text.subheader("⚙️ Configuring Project Settings...")
            
            zone_sequence = project.get("zone_sequence", {})
            start_date_str = project.get("basic_info", {}).get("start_date")
            
            if not start_date_str:
                st.error("❌ Project start date not configured")
                return False
            
            try:
                start_date = pd.to_datetime(start_date_str)
            except Exception as e:
                logger.error(f"Failed to parse start date: {e}")
                st.error("❌ Invalid project start date format")
                return False
            
            # Get project configuration for scheduling engine
            project_config = ProjectManager.get_active_project_config()
            
            progress_bar.progress(70)

            # ------------------
            # Step 5: Run schedule
            # ------------------
            status_text.subheader("⚙️ Generating Schedule...")
            
            # Convert workers and equipment DataFrames to dictionaries
            workers_dict = {}
            equipment_dict = {}
            
            # Simple conversion - in production, use proper parsing from FileHandler
            from defaults.domain_models import WorkerResource, EquipmentResource
            
            for _, row in workers_df.iterrows():
                if 'WorkerType' in row and pd.notna(row['WorkerType']):
                    workers_dict[str(row['WorkerType'])] = WorkerResource(
                        name=str(row['WorkerType']),
                        count=int(row.get('Count', 1)),
                        hourly_rate=float(row.get('HourlyRate', 0.0))
                    )
            
            for _, row in equipment_df.iterrows():
                if 'EquipmentType' in row and pd.notna(row['EquipmentType']):
                    equipment_dict[str(row['EquipmentType'])] = EquipmentResource(
                        name=str(row['EquipmentType']),
                        count=int(row.get('Count', 1)),
                        hourly_rate=float(row.get('HourlyRate', 0.0))
                    )
            
            schedule, output_folder, schedule_df = run_schedule(
                zone_floors, 
                quantity_matrix, 
                start_date,
                workers_dict, 
                equipment_dict,
                zone_sequence=zone_sequence,
                project_config=project_config
            )
            
            progress_bar.progress(90)

            # ------------------
            # Step 6: Save results
            # ------------------
            status_text.subheader("💾 Saving Results...")
            
            # Standardize column names
            if not schedule_df.empty:
                schedule_df = schedule_df.rename(columns={
                    'task_id': 'TaskID',
                    'start': 'Start',
                    'end': 'End',
                    'finish': 'End'
                })
            
            SessionStateManager.set('schedule_dataframe', schedule_df)
            SessionStateManager.set('schedule_generated', True)
            SessionStateManager.set('output_folder', output_folder)
            SessionStateManager.set('generated_schedule', schedule)
            SessionStateManager.set('last_schedule_run', pd.Timestamp.now())
            SessionStateManager.set('tasks_source', 'uploaded')

            # Generate Gantt chart
            if output_folder and os.path.exists(output_folder):
                gantt_html = os.path.join(output_folder, "interactive_gantt.html")
                try:
                    generate_interactive_gantt(schedule_df, gantt_html)
                except Exception as e:
                    logger.warning(f"Gantt generation failed: {e}")

            progress_bar.progress(100)
            status_text.subheader("✅ Schedule Generated!")
            st.success("Schedule generated successfully from uploaded files!")
            return True

        except Exception as e:
            st.error(f"❌ Schedule generation failed: {str(e)}")
            logger.exception("Schedule generation error")
            return False

    @staticmethod
    def render_upload_status():
        """Show upload status for all required files"""
        st.subheader("📋 File Upload Status")
        
        files_status = []
        for file_type, label in [
            ('tasks', 'Tasks Template'),
            ('quantity', 'Quantity Matrix'),
            ('workers', 'Workers Template'),
            ('equipment', 'Equipment Template')
        ]:
            data = SessionStateManager.get(f'uploaded_{file_type}')
            if data is not None and (not isinstance(data, pd.DataFrame) or not data.empty):
                count = len(data) if isinstance(data, pd.DataFrame) else "N/A"
                files_status.append((label, "✅ Uploaded", f"{count} records"))
            else:
                files_status.append((label, "❌ Missing", "Please upload"))
        
        # Display status in columns
        cols = st.columns(4)
        for idx, (label, status, info) in enumerate(files_status):
            with cols[idx]:
                st.metric(label, status, info)

    @staticmethod
    def render_results_section():
        """Render schedule download section"""
        if not SessionStateManager.get("schedule_generated"):
            return
        
        st.markdown("---")
        st.subheader("📂 Download Results")
        
        output_folder = SessionStateManager.get("output_folder")
        if not output_folder or not os.path.exists(output_folder):
            st.info("No output files found")
            return
        
        # List all files in output folder
        try:
            files = os.listdir(output_folder)
            for file in files:
                file_path = os.path.join(output_folder, file)
                if os.path.isfile(file_path):
                    with open(file_path, "rb") as f:
                        file_ext = os.path.splitext(file)[1].lower()
                        
                        if file_ext in ['.xlsx', '.xls', '.csv']:
                            st.download_button(
                                f"📥 Download {file}",
                                f.read(),
                                file_name=file,
                                key=f"download_{file}"
                            )
                        elif file_ext == '.html':
                            st.download_button(
                                f"📊 Download Gantt Chart",
                                f.read(),
                                file_name=file,
                                type="secondary",
                                key=f"download_html_{file}"
                            )
        except Exception as e:
            logger.error(f"Error listing output files: {e}")
            st.info("Error loading output files")


# ================================
# PAGE FUNCTION
# ================================

def show():
    """Render generate schedule page"""
    st.title("📅 Generate Construction Schedule")
    
    # Ensure session is initialized
    SessionStateManager.initialize()
    
    # Use ProjectManager to get active project
    project = ProjectManager.get_or_create_active_project()
    if not project:
        st.warning("⚠️ Please create or select a project first in Project Setup")
        if st.button("Go to Project Setup"):
            SessionStateManager.set('current_page', "project_setup")
            st.rerun()
        return

    # Clear previous validation results
    SessionStateManager.clear_validation_results()

    # Upload tabs
    tab1, tab2, tab3 = st.tabs(["📤 Upload Templates", "📍 Zone Sequence", "🚀 Generate Schedule"])
    
    with tab1:
        st.subheader("📤 Upload Required Files")
        st.info("**All four files are required** for schedule generation.")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            file = st.file_uploader("Tasks Template", type=["xlsx", "xls", "csv"], key="tasks_upload")
            if file:
                try:
                    # Use FileHandler for reading
                    df, error = FileHandler.read_uploaded_file(file, 'tasks')
                    if error:
                        st.error(f"❌ Error: {error}")
                    else:
                        # Validate tasks template
                        is_valid, validation_result = TemplateValidator.validate_tasks_df(df)
                        if is_valid:
                            SessionStateManager.set('uploaded_tasks', df)
                            SessionStateManager.set('tasks_validation_result', validation_result)
                            st.success(f"✅ {len(df)} tasks - Valid")
                        else:
                            SessionStateManager.set('uploaded_tasks', df)  # Still store for preview
                            SessionStateManager.set('tasks_validation_result', validation_result)
                            st.warning(f"⚠️ {len(df)} tasks - Validation issues")
                            with st.expander("View validation details"):
                                display_validation_results(is_valid, validation_result, "Tasks Template")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        with col2:
            file = st.file_uploader("Quantity Matrix", type=["xlsx", "xls", "csv"], key="quantity_upload")
            if file:
                try:
                    # Use FileHandler for reading
                    df, error = FileHandler.read_uploaded_file(file, 'quantity')
                    if error:
                        st.error(f"❌ Error: {error}")
                    else:
                        # Validate quantity matrix
                        is_valid, validation_result = TemplateValidator.validate_quantity_df(df)
                        if is_valid:
                            SessionStateManager.set('uploaded_quantity', df)
                            SessionStateManager.set('quantity_validation_result', validation_result)
                            st.success(f"✅ {len(df)} quantities - Valid")
                        else:
                            SessionStateManager.set('uploaded_quantity', df)
                            SessionStateManager.set('quantity_validation_result', validation_result)
                            st.warning(f"⚠️ {len(df)} quantities - Validation issues")
                            with st.expander("View validation details"):
                                display_validation_results(is_valid, validation_result, "Quantity Matrix")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        with col3:
            file = st.file_uploader("Workers Template", type=["xlsx", "xls", "csv"], key="workers_upload")
            if file:
                try:
                    # Use FileHandler for reading
                    df, error = FileHandler.read_uploaded_file(file, 'workers')
                    if error:
                        st.error(f"❌ Error: {error}")
                    else:
                        # Validate workers template
                        is_valid, validation_result = TemplateValidator.validate_workers_df(df)
                        if is_valid:
                            SessionStateManager.set('uploaded_workers', df)
                            SessionStateManager.set('workers_validation_result', validation_result)
                            st.success(f"✅ {len(df)} workers - Valid")
                        else:
                            SessionStateManager.set('uploaded_workers', df)
                            SessionStateManager.set('workers_validation_result', validation_result)
                            st.warning(f"⚠️ {len(df)} workers - Validation issues")
                            with st.expander("View validation details"):
                                display_validation_results(is_valid, validation_result, "Workers Template")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
        
        with col4:
            file = st.file_uploader("Equipment Template", type=["xlsx", "xls", "csv"], key="equipment_upload")
            if file:
                try:
                    # Use FileHandler for reading
                    df, error = FileHandler.read_uploaded_file(file, 'equipment')
                    if error:
                        st.error(f"❌ Error: {error}")
                    else:
                        # Validate equipment template
                        is_valid, validation_result = TemplateValidator.validate_equipment_df(df)
                        if is_valid:
                            SessionStateManager.set('uploaded_equipment', df)
                            SessionStateManager.set('equipment_validation_result', validation_result)
                            st.success(f"✅ {len(df)} equipment - Valid")
                        else:
                            SessionStateManager.set('uploaded_equipment', df)
                            SessionStateManager.set('equipment_validation_result', validation_result)
                            st.warning(f"⚠️ {len(df)} equipment - Validation issues")
                            with st.expander("View validation details"):
                                display_validation_results(is_valid, validation_result, "Equipment Template")
                except Exception as e:
                    st.error(f"❌ Error: {e}")
    
    with tab2:
        render_zone_sequence_editor()
    
    with tab3:
        # Show upload status
        ScheduleGenerator.render_upload_status()
        st.markdown("---")
        
        # Show validation summary
        st.subheader("🔍 Validation Summary")
        all_valid = ScheduleGenerator.display_validation_results()
        
        st.markdown("---")
        
        # Check if all files are uploaded
        is_valid, message = ScheduleGenerator.validate_uploaded_files()
        
        if is_valid and all_valid:
            if st.button("🎯 Generate Construction Schedule", type="primary", use_container_width=True):
                success = ScheduleGenerator.generate_schedule()
                if success:
                    st.balloons()
        else:
            if not is_valid:
                st.warning(f"⚠️ {message}")
            if not all_valid:
                st.warning("⚠️ Please fix validation issues before generating schedule")
        
        # Show results if schedule was generated
        ScheduleGenerator.render_results_section()

