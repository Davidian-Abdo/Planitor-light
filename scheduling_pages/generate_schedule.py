"""
Generate Construction Schedule - Final Version with Validation
Requires all files to be uploaded, handles three duration methods
"""

import streamlit as st
import pandas as pd
import logging
import os
import ast
from typing import Dict, Optional, Tuple
from datetime import datetime

from planning_engine.scheduler import AdvancedScheduler
from planning_engine.duration import DurationCalculator
from planning_engine.calendar import AdvancedCalendar
from planning_engine.task_generator import generate_tasks
from defaults.domain_models import BaseTask, TaskType
from reporting import generate_interactive_gantt, BasicReporter
from services.session_state_manager import SessionStateManager
from utils.validation import TemplateValidator, display_validation_results
from .zone_sequence_tab import render_zone_sequence_editor

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)


# ================================
# FILE PROCESSING FUNCTIONS
# ================================

def read_uploaded_file(file) -> pd.DataFrame:
    """Read uploaded file into DataFrame"""
    if file is None:
        raise ValueError("No file provided")
    
    try:
        if hasattr(file, 'name'):
            filename = file.name.lower()
            if filename.endswith('.csv'):
                return pd.read_csv(file)
            elif filename.endswith(('.xlsx', '.xls')):
                return pd.read_excel(file, engine='openpyxl')
        elif isinstance(file, pd.DataFrame):
            return file
        
        raise ValueError(f"Unsupported file type: {type(file)}")
    except Exception as e:
        logger.error(f"Error reading file: {e}")
        raise


def convert_dataframe_to_base_tasks(df: pd.DataFrame) -> Dict[str, BaseTask]:
    """Convert DataFrame rows into BaseTask objects, handling three duration methods"""
    from defaults.domain_models import DurationMethod
    
    base_tasks = {}
    
    for _, row in df.iterrows():
        try:
            # Task type conversion
            task_type_str = str(row.get('task_type', 'WORKER')).upper()
            try:
                task_type = TaskType[task_type_str]
            except (KeyError, AttributeError):
                task_type = TaskType.WORKER
            
            # Duration method (assuming three values: FIXED, RESOURCE_BASED, QUANTITY_BASED)
            duration_method_str = str(row.get('duration_method', 'FIXED')).upper()
            try:
                # Handle both string and enum
                if duration_method_str in ["FIXED", "RESOURCE_BASED", "QUANTITY_BASED"]:
                    duration_method = DurationMethod[duration_method_str]
                else:
                    duration_method = DurationMethod.FIXED
            except (KeyError, AttributeError):
                duration_method = DurationMethod.FIXED
            
            # Unit duration for quantity-based tasks
            unit_duration = int(row.get('unit_duration', 1))
            
            # Parse dictionary fields
            min_equipment = {}
            if 'min_equipment_needed' in row and pd.notna(row['min_equipment_needed']):
                try:
                    if isinstance(row['min_equipment_needed'], str):
                        min_equipment = ast.literal_eval(row['min_equipment_needed'])
                    elif isinstance(row['min_equipment_needed'], dict):
                        min_equipment = row['min_equipment_needed']
                except Exception:
                    min_equipment = {}
            
            predecessors = []
            if 'predecessors' in row and pd.notna(row['predecessors']):
                try:
                    if isinstance(row['predecessors'], str):
                        predecessors = ast.literal_eval(row['predecessors'])
                    elif isinstance(row['predecessors'], list):
                        predecessors = row['predecessors']
                except Exception:
                    predecessors = []
            
            cross_floor_links = []
            if 'cross_floor_links' in row and pd.notna(row['cross_floor_links']):
                try:
                    if isinstance(row['cross_floor_links'], str):
                        cross_floor_links = ast.literal_eval(row['cross_floor_links'])
                    elif isinstance(row['cross_floor_links'], list):
                        cross_floor_links = row['cross_floor_links']
                except Exception:
                    cross_floor_links = []
            
            base_task = BaseTask(
                id=str(row['id']),
                name=str(row['name']),
                discipline=str(row.get('discipline', 'General')),
                sub_discipline=str(row.get('sub_discipline', 'General')),
                base_duration=int(row.get('base_duration', 1)),
                duration_method=duration_method,
                unit_duration=unit_duration,
                resource_type=str(row.get('resource_type', 'worker')),
                task_type=task_type,
                min_crews_needed=int(row.get('min_crews_needed', 1)),
                min_equipment_needed=min_equipment,
                predecessors=predecessors,
                cross_floor_links=cross_floor_links,
                repeat_on_floor=bool(row.get('repeat_on_floor', True)),
                delay=int(row.get('delay', 0)),
                weather_sensitive=bool(row.get('weather_sensitive', False)),
                quality_gate=bool(row.get('quality_gate', False)),
                included=bool(row.get('included', True))
            )
            base_tasks[str(row['id'])] = base_task
        except Exception as e:
            logger.warning(f"Failed to convert task {row.get('id', 'unknown')}: {e}")
            continue
    
    logger.info(f"Converted {len(base_tasks)} tasks from DataFrame with duration methods")
    return base_tasks


def parse_quantity_matrix(df: pd.DataFrame) -> Dict:
    """
    Parse quantity matrix DataFrame into nested dictionary format.
    Enhanced to handle template from TemplateExporter.
    
    Returns: {task_id: {floor: {zone: quantity}}}
    """
    quantity_matrix = {}
    
    if df.empty:
        return {}
    
    # Expected columns from TemplateExporter
    expected_columns = ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'Quantity']
    
    # Check for required columns
    if not all(col in df.columns for col in ['TaskID', 'Zone', 'Floor', 'Quantity']):
        raise ValueError("Quantity matrix must contain TaskID, Zone, Floor, and Quantity columns")
    
    for _, row in df.iterrows():
        try:
            task_id = str(row['TaskID']).strip()
            zone = str(row['Zone']).strip()
            
            # Handle floor conversion
            floor_val = row['Floor']
            if pd.isna(floor_val):
                continue
            floor = int(float(floor_val))
            
            # Handle quantity conversion
            qty_val = row['Quantity']
            if pd.isna(qty_val) or qty_val == '':
                quantity = 0.0
            else:
                quantity = float(qty_val)
            
            if not task_id or not zone:
                continue
            
            if task_id not in quantity_matrix:
                quantity_matrix[task_id] = {}
            
            if floor not in quantity_matrix[task_id]:
                quantity_matrix[task_id][floor] = {}
            
            quantity_matrix[task_id][floor][zone] = quantity
            
        except Exception as e:
            logger.warning(f"Failed to parse quantity row: {e}. Row: {row.to_dict()}")
            continue
    
    logger.info(f"Parsed quantity matrix with {len(quantity_matrix)} tasks")
    return quantity_matrix


def parse_workers_data(df: pd.DataFrame) -> Dict:
    """Parse workers DataFrame into dictionary format for scheduler"""
    from defaults.domain_models import WorkerResource
    
    workers_dict = {}
    
    if df.empty:
        return {}
    
    for _, row in df.iterrows():
        try:
            worker_type = str(row.get('WorkerType', '')).strip()
            count = int(row.get('Count', 0))
            hourly_rate = float(row.get('HourlyRate', 0.0))
            
            if not worker_type or count <= 0:
                continue
            
            # Parse productivity rates
            productivity_rates = {}
            prod_col = None
            for col in ['ProductivityRates', 'ProductivityRate', 'Productivity']:
                if col in df.columns and pd.notna(row[col]):
                    prod_col = col
                    break
            
            if prod_col and isinstance(row[prod_col], str) and row[prod_col].strip():
                try:
                    productivity_rates = ast.literal_eval(row[prod_col])
                except Exception:
                    # Try as single value
                    try:
                        productivity_rates = {'default': float(row[prod_col])}
                    except Exception:
                        productivity_rates = {}
            elif prod_col and isinstance(row[prod_col], dict):
                productivity_rates = row[prod_col]
            
            # Parse max crews
            max_crews = {}
            max_col = None
            for col in ['MaxCrews', 'MaxCrew', 'max_crews']:
                if col in df.columns and pd.notna(row[col]):
                    max_col = col
                    break
            
            if max_col and isinstance(row[max_col], str) and row[max_col].strip():
                try:
                    max_crews = ast.literal_eval(row[max_col])
                except Exception:
                    try:
                        max_crews = {'default': int(row[max_col])}
                    except Exception:
                        max_crews = {}
            elif max_col and isinstance(row[max_col], dict):
                max_crews = row[max_col]
            
            # Parse skills
            skills = []
            skills_col = None
            for col in ['Skills', 'Skill', 'skills']:
                if col in df.columns and pd.notna(row[col]):
                    skills_col = col
                    break
            
            if skills_col:
                if isinstance(row[skills_col], str):
                    skills = [s.strip() for s in row[skills_col].split(',')]
                elif isinstance(row[skills_col], list):
                    skills = row[skills_col]
            
            workers_dict[worker_type] = WorkerResource(
                name=worker_type,
                count=count,
                hourly_rate=hourly_rate,
                productivity_rates=productivity_rates,
                skills=skills if skills else [worker_type],
                max_crews=max_crews
            )
        except Exception as e:
            logger.warning(f"Failed to parse worker row: {e}")
            continue
    
    return workers_dict


def parse_equipment_data(df: pd.DataFrame) -> Dict:
    """Parse equipment DataFrame into dictionary format for scheduler"""
    from defaults.domain_models import EquipmentResource
    
    equipment_dict = {}
    
    if df.empty:
        return {}
    
    for _, row in df.iterrows():
        try:
            eq_type = str(row.get('EquipmentType', '')).strip()
            count = int(row.get('Count', 0))
            hourly_rate = float(row.get('HourlyRate', 0.0))
            
            if not eq_type or count <= 0:
                continue
            
            # Parse productivity rates
            productivity_rates = {}
            prod_col = None
            for col in ['ProductivityRates', 'ProductivityRate', 'Productivity']:
                if col in df.columns and pd.notna(row[col]):
                    prod_col = col
                    break
            
            if prod_col and isinstance(row[prod_col], str) and row[prod_col].strip():
                try:
                    productivity_rates = ast.literal_eval(row[prod_col])
                except Exception:
                    try:
                        productivity_rates = {'default': float(row[prod_col])}
                    except Exception:
                        productivity_rates = {}
            elif prod_col and isinstance(row[prod_col], dict):
                productivity_rates = row[prod_col]
            
            # Parse equipment type
            eq_type_col = None
            for col in ['Type', 'EquipmentType', 'Category']:
                if col in df.columns and pd.notna(row[col]):
                    eq_type_col = col
                    break
            
            equipment_type = str(row[eq_type_col]) if eq_type_col else "general"
            
            # Parse max equipment
            max_eq = count
            max_col = None
            for col in ['MaxEquipment', 'MaxUnits', 'max_equipment']:
                if col in df.columns and pd.notna(row[col]):
                    max_col = col
                    break
            
            if max_col:
                try:
                    if isinstance(row[max_col], str):
                        max_eq = ast.literal_eval(row[max_col])
                    else:
                        max_eq = int(row[max_col])
                except Exception:
                    max_eq = count
            
            equipment_dict[eq_type] = EquipmentResource(
                name=eq_type,
                count=count,
                hourly_rate=hourly_rate,
                productivity_rates=productivity_rates,
                type=equipment_type,
                max_equipment=max_eq
            )
        except Exception as e:
            logger.warning(f"Failed to parse equipment row: {e}")
            continue
    
    return equipment_dict


# ================================
# SCHEDULE GENERATION
# ================================

def run_schedule(zone_floors: Dict, quantity_matrix: Dict, start_date: pd.Timestamp,
                 workers_dict: Dict, equipment_dict: Dict,
                 zone_sequence: Optional[Dict] = None) -> Tuple[Dict, str, pd.DataFrame]:
    """Run scheduling with all inputs - ALL FILES REQUIRED"""
    
    # Get base tasks from uploaded file
    uploaded_tasks = SessionStateManager.get('uploaded_tasks')
    if uploaded_tasks is None or uploaded_tasks.empty:
        raise ValueError("No tasks data available. Please upload tasks template.")
    
    base_tasks = convert_dataframe_to_base_tasks(uploaded_tasks)
    
    if not base_tasks:
        raise ValueError("No valid tasks found in uploaded template.")
    
    # Generate tasks
    tasks = generate_tasks(
        base_tasks, 
        zone_floors, 
        discipline_zone_cfg=zone_sequence
    )
    
    if not tasks:
        raise ValueError("No tasks generated. Check zone configuration.")
    
    # Create calendar and schedule
    workweek = [0, 1, 2, 3, 4, 5]  # Mon-Sat
    calendar = AdvancedCalendar(start_date=start_date, workweek=workweek)
    duration_calc = DurationCalculator(workers_dict, equipment_dict, quantity_matrix)
    scheduler = AdvancedScheduler(tasks, workers_dict, equipment_dict, calendar, duration_calc)
    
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
        """Validate all uploaded template files content"""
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
        """Main schedule generation - ALL FILES MUST BE UPLOADED AND VALIDATED"""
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

            # Check project configuration
            if not SessionStateManager.has_active_project():
                st.error("❌ No active project selected")
                return False
            
            project = SessionStateManager.get_active_project()
            if not project:
                st.error("❌ Project data not found")
                return False
            
            zone_floors = project.get("zone_floors", {})
            if not zone_floors:
                st.error("❌ No zones configured. Please configure zones in Project Setup.")
                return False

            # ------------------
            # Step 3: Parse all data
            # ------------------
            status_text.subheader("📊 Parsing Uploaded Data...")
            
            # Parse quantity matrix
            quantity_df = SessionStateManager.get('uploaded_quantity')
            quantity_matrix = parse_quantity_matrix(quantity_df)
            
            if not quantity_matrix:
                st.error("❌ Failed to parse quantity matrix. Check file format.")
                return False
            
            # After parsing quantity matrix, add compatibility check
            if quantity_matrix:
            # Get task source for validation
                uploaded_tasks = SessionStateManager.get('uploaded_tasks')
                if uploaded_tasks is None:
                    # Load default tasks
                    from utils.load_defaults import load_default_tasks
                    task_source = load_default_tasks()
                else:
                    task_source = uploaded_tasks
    
                # Validate compatibility
                is_compatible, compat_result = TemplateValidator.validate_quantity_template_compatibility(
                    quantity_df, task_source, zone_floors
                )
    
                if not is_compatible:
                    st.warning("⚠️ Quantity template compatibility issues:")
                    if compat_result.get('missing_tasks'):
                        st.error(f"Tasks in quantity template not in source: {', '.join(compat_result['missing_tasks'][:3])}")
                    if compat_result.get('missing_zones'):
                        st.error(f"Zones in quantity template not in project: {', '.join(compat_result['missing_zones'])}")
                    if compat_result.get('missing_floors'):
                        st.error(f"Floors exceed zone limits: {', '.join(compat_result['missing_floors'][:3])}")
        
                    # Optionally continue with warning
                    st.warning("Proceeding with available data. Missing quantities will default to 0.")

            # Parse workers
            workers_df = SessionStateManager.get('uploaded_workers')
            workers_dict = parse_workers_data(workers_df)
            
            if not workers_dict:
                st.error("❌ Failed to parse workers data. Check file format.")
                return False
            
            # Parse equipment
            equipment_df = SessionStateManager.get('uploaded_equipment')
            equipment_dict = parse_equipment_data(equipment_df)
            
            if not equipment_dict:
                st.error("❌ Failed to parse equipment data. Check file format.")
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
            
            progress_bar.progress(70)

            # ------------------
            # Step 5: Run schedule
            # ------------------
            status_text.subheader("⚙️ Generating Schedule...")
            
            schedule, output_folder, schedule_df = run_schedule(
                zone_floors, 
                quantity_matrix, 
                start_date,
                workers_dict, 
                equipment_dict,
                zone_sequence=zone_sequence
            )
            
            progress_bar.progress(90)

            # ------------------
            # Step 6: Save results
            # ------------------
            status_text.subheader("💾 Saving Results...")
            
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
    
    if not SessionStateManager.has_active_project():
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
                    df = read_uploaded_file(file)
                    # Validate tasks template
                    is_valid, validation_result = TemplateValidator.validate_tasks_df(df)
                    if is_valid:
                        SessionStateManager.set('uploaded_tasks', df)
                        SessionStateManager.set('uploaded_tasks_file', file)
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
                    df = read_uploaded_file(file)
                    # Validate quantity matrix
                    is_valid, validation_result = TemplateValidator.validate_quantity_df(df)
                    if is_valid:
                        SessionStateManager.set('uploaded_quantity', df)
                        SessionStateManager.set('uploaded_quantity_file', file)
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
                    df = read_uploaded_file(file)
                    # Validate workers template
                    is_valid, validation_result = TemplateValidator.validate_workers_df(df)
                    if is_valid:
                        SessionStateManager.set('uploaded_workers', df)
                        SessionStateManager.set('uploaded_workers_file', file)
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
                    df = read_uploaded_file(file)
                    # Validate equipment template
                    is_valid, validation_result = TemplateValidator.validate_equipment_df(df)
                    if is_valid:
                        SessionStateManager.set('uploaded_equipment', df)
                        SessionStateManager.set('uploaded_equipment_file', file)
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

