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
from reporting import generate_interactive_gantt, BasicReporter
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.validation import TemplateValidator, display_validation_results
from utils.file_utils import FileHandler
from services.template_service import TemplateService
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
    """Run scheduling with productivity units and floor-scope support"""
    
    # Get base tasks
    uploaded_tasks = SessionStateManager.get('uploaded_tasks')
    if uploaded_tasks is None or uploaded_tasks.empty:
        raise ValueError("No tasks data available.")
    
    base_tasks = dataframe_to_basetasks(uploaded_tasks)
    if not base_tasks:
        raise ValueError("No valid tasks found.")
    
    # Get project configuration
    if not project_config:
        project_config = ProjectManager.get_active_project_config()
    
    # UPDATED: Use new config schema as per instructions
    calendar_config = project_config.get('calendar_settings', {})
    planning_params = project_config.get('planning_parameters', {})
    advanced_config = project_config.get('advanced_settings', {})

    workweek = calendar_config.get('workweek', [0, 1, 2, 3, 4, 5])
    holidays = calendar_config.get('holidays', [])
    holiday_periods = calendar_config.get('holiday_periods', [])

    # Get shift configuration for productivity units
    shift_type = advanced_config.get('shift_type', 'Day Only')
    shift_multipliers = advanced_config.get('shift_multipliers', {})
    shift_factor = shift_multipliers.get(shift_type, 1.0)
    
    # Derive hours and shifts per day from shift type
    if shift_type == "Day Only":
        hours_per_day = 8.0
        shifts_per_day = 1.0
    elif shift_type == "Day & Night":
        hours_per_day = 16.0
        shifts_per_day = 2.0
    else:  # "Three Shifts"
        hours_per_day = 24.0
        shifts_per_day = 3.0
    
    # Get acceleration factors from planning parameters
    acceleration_factors = planning_params.get('acceleration_factors', {})
    
    # Get basement levels from advanced settings
    basement_levels = advanced_config.get('basement_levels', 1)
    
    # Get zone discipline exclusions
    zone_discipline_exclusions = project_config.get('zone_discipline_exclusions', {})
    
    # Propagate calendar configuration to resources
    for w in workers_dict.values():
        if not hasattr(w, 'hours_per_day'):
            w.hours_per_day = hours_per_day
        if not hasattr(w, 'shifts_per_day'):
            w.shifts_per_day = shifts_per_day
    
    for e in equipment_dict.values():
        if not hasattr(e, 'hours_per_day'):
            e.hours_per_day = hours_per_day
        if not hasattr(e, 'shifts_per_day'):
            e.shifts_per_day = shifts_per_day
    
    # Generate tasks with floor-scope support
    tasks = TaskGenerator.generate_tasks(
        base_tasks, 
        zone_floors, 
        discipline_zone_cfg=zone_sequence,
        zone_discipline_exclusions=zone_discipline_exclusions,
        quantity_matrix=quantity_matrix,
        project_config=project_config,
        basement_levels=basement_levels
    )
    
    if not tasks:
        raise ValueError("No tasks generated.")
    
    # Create calendar
    calendar = AdvancedCalendar(
        start_date=start_date,
        holidays=holidays,
        workweek=workweek,
        holiday_periods=holiday_periods,
        hours_per_day=hours_per_day,
        shifts_per_day=shifts_per_day
    )
    
    # Create duration calculator with productivity unit support
    duration_calc = DurationCalculator(
        workers_dict, 
        equipment_dict, 
        quantity_matrix,
        acceleration_factors=acceleration_factors,
        shift_factor=shift_factor,
        project_config=project_config,
        calendar_hours_per_day=hours_per_day,
        calendar_shifts_per_day=shifts_per_day
    )
    
    # Create scheduler - UPDATED: Pass acceleration_factors consistently
    scheduler = AdvancedScheduler(
        tasks, 
        workers_dict, 
        equipment_dict, 
        calendar, 
        duration_calc,
        acceleration_factors
    )
    
    # Generate schedule with improved error handling
    try:
        schedule = scheduler.generate()
    except RuntimeError as e:
        error_msg = str(e)
        if "resource window" in error_msg:
            # Extract task info from error message
            raise RuntimeError(
                f"❌ Resource allocation failed: {error_msg}\n\n"
                "💡 Suggestions:\n"
                "1. Increase available workers/equipment\n"
                "2. Relax acceleration factors\n"
                "3. Check max crews/equipment limits in Planning Parameters"
            )
        elif "Dependency violation" in error_msg or "predecessor" in error_msg:
            raise RuntimeError(
                f"❌ Dependency issue: {error_msg}\n\n"
                "💡 Check task dependencies in your tasks template"
            )
        else:
            raise RuntimeError(f"❌ Scheduling error: {error_msg}")
    
    # Generate reports with floor labels
    reporter = BasicReporter(tasks, schedule, scheduler.worker_manager, 
                           scheduler.equipment_manager, calendar)
    output_folder = reporter.export_all()
    
    # Get the standardized schedule DataFrame
    schedule_df = reporter.schedule_df
    
    # Ensure canonical schema as per instructions
    if not schedule_df.empty:
        # Rename columns to canonical schema
        schedule_df = schedule_df.rename(columns={
            'task_id': 'TaskID',
            'task_name': 'TaskName',
            'discipline': 'Discipline',
            'sub_discipline': 'Sub_Discipline',
            'zone': 'Zone',
            'floor': 'Floor',
            'start': 'Start',
            'end': 'End',
            'duration_days': 'DurationDays',
            'resource_type': 'ResourceType',
            'task_type': 'TaskType',
            'critical': 'Critical'
        })
        
        # Ensure all required columns exist
        required_columns = [
            'TaskID', 'TaskName', 'Discipline', 'Sub_Discipline', 'Zone', 'Floor',
            'Start', 'End', 'DurationDays', 'ResourceType', 'TaskType', 'Critical'
        ]
        
        for col in required_columns:
            if col not in schedule_df.columns:
                if col == 'Critical':
                    schedule_df[col] = False
                else:
                    schedule_df[col] = ''
    
    # Add floor labels to schedule
    if not schedule_df.empty and 'Floor' in schedule_df.columns:
        max_floors = max(zone_floors.values())
        schedule_df['FloorLabel'] = schedule_df['Floor'].apply(
            lambda x: TaskGenerator._get_floor_label(x, max_floors)
        )
    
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
            
            # Get uploaded data
            quantity_df = SessionStateManager.get('uploaded_quantity')
            tasks_df = SessionStateManager.get('uploaded_tasks')
            workers_df = SessionStateManager.get('uploaded_workers')
            equipment_df = SessionStateManager.get('uploaded_equipment')
            
            if quantity_df is None or quantity_df.empty:
                st.error("❌ No quantity data available")
                return False 
            
            # UPDATED: Validate quantity template compatibility
            status_text.subheader("🔗 Validating Quantity Template Compatibility...")
            is_compatible, compat_result = TemplateValidator.validate_quantity_template_compatibility(
                quantity_df, 
                tasks_df, 
                zone_floors
            )
            
            if not is_compatible:
                st.error("❌ Quantity template compatibility check failed!")
                
                with st.expander("View compatibility issues", expanded=True):
                    if compat_result.get('missing_tasks'):
                        st.error(f"**Missing tasks in quantity template:** {', '.join(compat_result['missing_tasks'][:5])}")
                        if len(compat_result['missing_tasks']) > 5:
                            st.caption(f"... and {len(compat_result['missing_tasks']) - 5} more")
                    
                    if compat_result.get('missing_zones'):
                        st.error(f"**Zones in quantity template not configured in project:** {', '.join(compat_result['missing_zones'])}")
                    
                    if compat_result.get('missing_floors'):
                        st.error(f"**Floors in quantity template exceed project configuration:** {', '.join(compat_result['missing_floors'][:3])}")
                
                st.info("💡 **Suggestions:**")
                st.info("1. Regenerate quantity template from Template Manager")
                st.info("2. Check that all zones in quantity template match Project Setup")
                st.info("3. Ensure floor numbers don't exceed configured maximum")
                return False
            
            st.success(f"✅ Quantity template compatible: {compat_result.get('task_count', 0)} tasks across {compat_result.get('row_count', 0)} rows")
            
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
            if workers_df is None or workers_df.empty:
                st.error("❌ No workers data available")
                return False
            
            # Parse equipment using FileHandler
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
            # Step 5: Run schedule with improved error handling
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
            
            try:
                schedule, output_folder, schedule_df = run_schedule(
                    zone_floors, 
                    quantity_matrix, 
                    start_date,
                    workers_dict, 
                    equipment_dict,
                    zone_sequence=zone_sequence,
                    project_config=project_config
                )
            except Exception as e:
                logger.exception("Schedule generation error")
                st.error(f"❌ Schedule generation failed: {str(e)}")
                return False
            
            progress_bar.progress(90)

            # ------------------
            # Step 6: Save results with unified schema
            # ------------------
            status_text.subheader("💾 Saving Results...")
            
            # Store standardized schedule DataFrame
            SessionStateManager.set('schedule_dataframe', schedule_df)
            SessionStateManager.set('schedule_generated', True)
            SessionStateManager.set('output_folder', output_folder)
            SessionStateManager.set('generated_schedule', schedule)
            SessionStateManager.set('last_schedule_run', pd.Timestamp.now())
            SessionStateManager.set('tasks_source', 'uploaded')

            # Generate Gantt chart with DataFrame
            if output_folder and os.path.exists(output_folder):
                gantt_html = os.path.join(output_folder, "interactive_gantt.html")
                try:
                    generate_interactive_gantt(schedule_df, gantt_html)
                except Exception as e:
                    logger.warning(f"Gantt generation failed: {e}")
                    # Try with the schedule dict as fallback
                    try:
                        generate_interactive_gantt(schedule, gantt_html)
                    except:
                        pass

            progress_bar.progress(100)
            status_text.subheader("✅ Schedule Generated!")
            st.success("Schedule generated successfully from uploaded files!")
            
            # Show summary
            with st.expander("📊 Schedule Summary", expanded=True):
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Tasks", len(schedule_df))
                with col2:
                    critical_tasks = schedule_df.get('Critical', pd.Series([False])).sum()
                    st.metric("Critical Tasks", int(critical_tasks))
                with col3:
                    total_duration = schedule_df['DurationDays'].sum() if 'DurationDays' in schedule_df.columns else 0
                    st.metric("Total Duration", f"{total_duration:.0f} days")
                with col4:
                    unique_disciplines = schedule_df['Discipline'].nunique() if 'Discipline' in schedule_df.columns else 0
                    st.metric("Disciplines", unique_disciplines)
            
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
    
    # Add quick start guidance
    with st.expander("🚀 Quick Start Guide", expanded=False):
        st.markdown("""
        **Minimum Steps to Generate Schedule:**
        1. ✅ **Project Setup** → Define zones & floors, set start date
        2. ✅ **Template Manager** → Use default or upload tasks/workers/equipment
        3. ✅ **Quantity Template** → Generate from Template Manager, fill quantities, upload here
        4. ⚙️ **Zone Sequence** → Configure discipline flow (optional)
        5. 🎯 **Generate Schedule** → Upload all templates and generate
        
        **Required Files:**
        - Tasks Template (Excel/CSV)
        - Quantity Matrix (filled from generated template)
        - Workers Template (Excel/CSV)
        - Equipment Template (Excel/CSV)
        """)
    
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

        def render_upload_control(label: str, key: str, template_type: str):
            file = st.file_uploader(label, type=["xlsx", "xls", "csv"], key=key)
            if not file:
                return
            try:
                df, validation_result = TemplateService.upload_and_validate(template_type, file)
                if df is None:
                    st.error(f"❌ Error: {validation_result.get('error', 'Unknown error')}")
                    return

                # Store centrally
                TemplateService.store_template(template_type, df, validation_result)

                is_valid = validation_result.get('is_valid', False)
                row_count = len(df)
                if is_valid:
                    st.success(f"✅ {row_count} {template_type} rows - Valid")
                else:
                    st.warning(f"⚠️ {row_count} {template_type} rows - Validation issues")
                    with st.expander("View validation details"):
                        display_validation_results(is_valid, validation_result, f"{label}")
            except Exception as e:
                st.error(f"❌ Error: {e}")

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            render_upload_control("Tasks Template", "tasks_upload", "tasks")
        with col2:
            render_upload_control("Quantity Matrix", "quantity_upload", "quantity")
        with col3:
            render_upload_control("Workers Template", "workers_upload", "workers")
        with col4:
            render_upload_control("Equipment Template", "equipment_upload", "equipment")
    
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
            if st.button("🎯 Generate Construction Schedule", type="primary", width='stretch'):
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

