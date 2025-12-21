"""
Enhanced Template Manager with Shared Business Logic
Uses centralized utilities and ProjectManager
"""

import streamlit as st
import pandas as pd
import logging
from datetime import datetime

# Import shared components
from components.data_tables.tasks_table import render_tasks_table
from components.data_tables.workers_table import render_workers_table
from components.data_tables.equipments_table import render_equipment_table
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.load_defaults import load_default_tasks, load_default_workers, load_default_equipments
from utils.template_utils import TemplateExporter
from utils.validation import display_validation_results
from utils.file_utils import FileHandler
from planning_engine.task_generator import TaskGenerator, dataframe_to_basetasks
from services.template_service import TemplateService

logger = logging.getLogger(__name__)

def show():
    st.title("📂 Template Manager")
    st.markdown("Download default templates, modify them, and upload to preview.")
    
    # Initialize session state
    SessionStateManager.initialize()
    
    # Use ProjectManager for project access
    project = ProjectManager.get_or_create_active_project()
    has_active_project = bool(project and project.get('basic_info', {}).get('project_name'))
    active_project = project['basic_info']['project_name'] if has_active_project else None
    zone_floors = project.get('zone_floors', {}) if project else {}
    zone_sequence = project.get('zone_sequence', {}) if project else {}
    
    # Show current upload status
    upload_status = SessionStateManager.get_upload_status()
    has_uploads = any(status['uploaded'] for status in upload_status.values())
    
    if has_uploads:
        st.success("✅ Templates uploaded and ready for preview")
    
    # ----------------------------
    # Helper function for template tabs
    # ----------------------------
    def render_template_tab(template_type: str, label: str, 
                          load_default_func, table_component_func):
        """Render a template tab with validation"""
        st.subheader(f"{label} Template")
        
        # Download button for default template
        col_dl1, col_dl2 = st.columns([1, 1])
        
        with col_dl1:
            if st.button(f"📥 Download {label} Template", key=f"download_{template_type}", 
                        width='stretch'):
                try:
                    if template_type == 'tasks':
                        excel_data = TemplateExporter.export_tasks_template()
                    elif template_type == 'workers':
                        excel_data = TemplateExporter.export_workers_template()
                    elif template_type == 'equipment':
                        excel_data = TemplateExporter.export_equipment_template()
                    else:
                        st.error("Unknown template type")
                        return
                    
                    st.download_button(
                        label="Click to download",
                        data=excel_data,
                        file_name=f"{template_type}_template.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key=f"download_{template_type}_excel"
                    )
                except Exception as e:
                    st.error(f"Error generating template: {e}")
        
        # Special case for tasks: also show quantity template
        if template_type == 'tasks':
            with col_dl2:
                render_quantity_template_section()
        
        # Checkbox for default template preview
        checkbox_key = f"tm_checkbox_{template_type}"
        use_default = st.checkbox(
            f"Preview default {label.lower()} template",
            value=SessionStateManager.get_tm_default_flag(template_type),
            key=checkbox_key
        )
        
        # Update session state
        if use_default != SessionStateManager.get_tm_default_flag(template_type):
            SessionStateManager.set_tm_default_flag(template_type, use_default)
            st.rerun()
        
        # Upload for preview (only show if not using default)
        if not use_default:
            st.markdown("---")
            st.write(f"**Upload modified template to preview:**")
            
            # FIX: Use a unique key that includes timestamp to prevent infinite loop
            uploader_key = f"tm_{template_type}_upload_preview_{datetime.now().timestamp()}"
            uploaded_file = st.file_uploader(
                f"Upload modified {label.lower()} template (Excel/CSV)",
                type=["xlsx", "xls", "csv"],
                key=uploader_key,
                help=f"Upload your modified {label.lower()} template for preview"
            )
            
            # FIX: Track if file was processed to prevent infinite loop
            file_processed_key = f"file_processed_{template_type}_{uploader_key}"
            
            if uploaded_file and not st.session_state.get(file_processed_key, False):
                # Mark as processed immediately to prevent re-processing
                st.session_state[file_processed_key] = True
                process_uploaded_file(uploaded_file, template_type, label)
        
        # Show table preview
        st.markdown("---")
        st.write("**Preview:**")
        
        if use_default:
            st.info(f"Previewing default {label.lower()} template")
            df_preview = load_default_func()
            # Use table component with display_only=True
            table_component_func(df=df_preview, display_only=True)
        else:
            df_preview = SessionStateManager.get_template_data(template_type)
            
            if df_preview is not None and isinstance(df_preview, pd.DataFrame) and not df_preview.empty:
                table_component_func(df=df_preview, display_only=True)
            else:
                st.info(f"👆 Upload a {label.lower()} template or enable default preview")
    
    def process_uploaded_file(uploaded_file, template_type: str, label: str):
        """Process uploaded template file using TemplateService."""
        try:
            # FIX: Use a container to isolate the processing and prevent re-rendering
            with st.spinner(f"Processing {uploaded_file.name}..."):
                df, validation_result = TemplateService.upload_and_validate(template_type, uploaded_file)
                if df is None:
                    st.error(f"❌ Error reading file: {validation_result.get('error', 'Unknown error')}")
                    return

                TemplateService.store_template(template_type, df, validation_result)

                is_valid = validation_result.get('is_valid', False)
                if is_valid:
                    st.success(f"✅ Uploaded {len(df)} records from {uploaded_file.name}")
                else:
                    st.warning(f"⚠️ {label} Template has validation issues:")
                    display_validation_results(is_valid, validation_result, f"{label} Template")

                # FIX: Don't use st.rerun() here - instead, use a success message
                # The page will refresh naturally on next interaction
                st.balloons()  # Visual feedback instead of rerun

        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")
            logger.error(f"Error processing {template_type} template: {e}", exc_info=True)
    
    def render_quantity_template_section():
        """Render quantity template section with persistent download"""
        st.markdown("---")
        
        st.write("**Quantity Matrix Template**")
        st.caption("Generates template with tasks repeated per zone per floor based on project configuration")
        
        # Check for existing generated template
        generated_bytes = SessionStateManager.get("quantity_template_bytes")
        generated_meta = SessionStateManager.get("quantity_template_meta", {})
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Show project status
            if not has_active_project:
                st.warning("⚠️ No active project selected")
                st.info("Create or select a project to generate quantity template")
            elif not zone_floors:
                st.warning("⚠️ No zones configured")
                st.info("Configure zones in Project Setup to generate quantity template")
            else:
                # Show project info
                st.info(f"**Active Project:** {active_project}")
                st.info(f"**Zones Configured:** {len(zone_floors)} zones")
                
                # Show zone-floor details
                with st.expander("Zone-Floor Details"):
                    for zone, floors in zone_floors.items():
                        st.write(f"- {zone}: {floors} floors (0 to {floors})")
        
        with col2:
            # Generate button
            generate_clicked = st.button(
                "📥 Generate Quantity Template",
                key="generate_quantity_template",
                disabled=not (has_active_project and zone_floors),
                help="Generate quantity template based on current project and tasks",
                width='stretch'
            )
        
        # Handle generation
        if generate_clicked:
            with st.spinner("Generating quantity template..."):
                generate_quantity_template()
        
        # Always show download button if template exists
        if generated_bytes:
            rows = generated_meta.get("rows", 0)
            source = generated_meta.get("source", "unknown")
            timestamp = generated_meta.get("timestamp", "")
            
            st.markdown("---")
            st.write("**Download Generated Template:**")
            
            col_dl1, col_dl2 = st.columns([2, 1])
            with col_dl1:
                st.download_button(
                    label=f"📥 Download Quantity Template ({rows} rows, {source} tasks)",
                    data=generated_bytes,
                    file_name=f"quantity_template_{active_project}_{source}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="download_quantity_excel_persisted"
                )
            with col_dl2:
                if st.button("🗑️ Clear Generated", type="secondary", width='stretch'):
                    SessionStateManager.set("quantity_template_bytes", None)
                    SessionStateManager.set("quantity_template_meta", {})
                    st.rerun()
            
            if timestamp:
                st.caption(f"Generated: {timestamp}")
    
    def generate_quantity_template():
        """Generate quantity template with detailed logging"""
        # Determine task source
        uploaded_tasks = SessionStateManager.get_template_data('tasks')
        if uploaded_tasks is not None and not uploaded_tasks.empty:
            task_source_df = uploaded_tasks
            source_note = "uploaded"
        else:
            task_source_df = load_default_tasks()
            source_note = "default"

        try:
            # Convert to basetasks using centralized converter
            base_tasks = dataframe_to_basetasks(task_source_df)

            # Log detailed information
            logger.info(f"Base tasks: {len(base_tasks)}")
            repeat_count = sum(1 for bt in base_tasks.values() if getattr(bt, 'repeat_on_floor', True))
            logger.info(f"Tasks that repeat on floor: {repeat_count}")

            # Ensure zone_floors values are integers
            zones_floors_int = {}
            for zone, floors in zone_floors.items():
                try:
                    zones_floors_int[str(zone)] = int(floors)
                except (ValueError, TypeError):
                    zones_floors_int[str(zone)] = 0
                    logger.warning(f"Invalid floor count for zone {zone}: {floors}")

            # Get zone discipline exclusions from project
            zone_discipline_exclusions = project.get('zone_discipline_exclusions', {})

            # Generate quantity template using shared logic
            quantity_combinations = TaskGenerator.generate_task_combinations(
                base_tasks,
                zones_floors_int,
                zone_sequence,
                zone_discipline_exclusions,  # NEW: Pass exclusions
                include_all_combinations=True
            )

            if not quantity_combinations:
                st.error("❌ Failed to generate quantity template. Check project configuration.")
                return

            # Convert to DataFrame format WITH DURATION METHOD AND UNIT DURATION
            rows = []
            for combo in quantity_combinations:
                base_task = combo['base_task']
                rows.append({
                    'TaskID': base_task.id,
                    'TaskName': base_task.name,
                    'Discipline': base_task.discipline,
                    'Zone': combo['zone'],
                    'Floor': combo['floor'],
                    'DurationMethod': base_task.duration_method.value if hasattr(base_task.duration_method, 'value') else str(base_task.duration_method),
                    'UnitDuration': base_task.unit_duration if base_task.unit_duration is not None else '',
                    'Quantity': '',
                    'Notes': ''
                })
  
            quantity_df = pd.DataFrame(rows)
            quantity_df = quantity_df.sort_values(['Discipline', 'Zone', 'Floor', 'TaskID'])

            # Log expected vs actual rows
            total_floors = sum(floors+1 for floors in zones_floors_int.values())
            expected_rows = repeat_count * total_floors + (len(base_tasks) - repeat_count) * len(zones_floors_int)
            logger.info(f"Expected rows: {expected_rows}, Actual rows: {len(quantity_df)}")

            # Create Excel file with updated instructions
            excel_data = FileHandler.create_excel_with_validation({
                'Quantity_Template': quantity_df,
                'Instructions': pd.DataFrame({
                    'Column': ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'DurationMethod', 'UnitDuration', 'Quantity', 'Notes'],
                    'Description': [
                        'Task identifier (from tasks template)',
                        'Task name (for reference)',
                        'Discipline category',
                        'Zone name (must match project setup)',
                        'Floor number (0 for ground floor)',
                        'Duration calculation method: FIXED, QUANTITY_BASED, or RESOURCE_BASED',
                        'Time per unit of quantity (only for QUANTITY_BASED tasks, leave blank for others)',
                        'Quantity to complete (fill this column only)',
                        'Optional notes'
                    ],
                    'Required': ['Yes', 'No', 'No', 'Yes', 'Yes', 'No', 'No', 'Yes', 'No'],
                    'Example': ['PRE-01', 'Validation Plan', 'Préliminaires', 'ZoneA', '0', 'FIXED', '', '150.5', 'Special handling']
                })
            })

            # Store in session state
            SessionStateManager.set("quantity_template_bytes", excel_data)
            SessionStateManager.set("quantity_template_meta", {
                "rows": len(quantity_df),
                "source": source_note,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "zones": len(zones_floors_int),
                "max_floors": max(zones_floors_int.values()) if zones_floors_int else 0,
                "base_tasks": len(base_tasks),
                "repeat_tasks": repeat_count
            })

            # Show success message
            st.success(f"✅ Generated quantity template with {len(quantity_df)} rows")

            # Show detailed statistics
            with st.expander("📊 Generation Details", expanded=True):
                col1, col2, col_stat3 = st.columns(3)
                with col1:
                    st.metric("Total Rows", len(quantity_df))
                with col2:
                    st.metric("Unique Tasks", quantity_df['TaskID'].nunique())
                with col_stat3:
                    st.metric("Zones", quantity_df['Zone'].nunique())
            
                # Show duration method distribution
                st.write("**Duration Method Distribution:**")
                duration_counts = quantity_df['DurationMethod'].value_counts()
                st.dataframe(duration_counts.reset_index().rename(columns={'index': 'Method', 'DurationMethod': 'Count'}), width='stretch')
              
                # Show breakdown
                st.write("**Breakdown by Zone:**")
                zone_counts = quantity_df.groupby('Zone').size()
                st.dataframe(zone_counts.reset_index().rename(columns={0: 'Rows'}), width='stretch')
            
                # Show preview
                st.write("**Preview (First 10 Rows):**")
                st.dataframe(quantity_df.head(10), width='stretch')
                
        except Exception as e:
            st.error(f"❌ Error generating quantity template: {str(e)}")
            logger.error(f"Error generating quantity template: {e}", exc_info=True)
    
    def show_template_statistics(df: pd.DataFrame, template_type: str):
        """Show statistics for a template"""
        if df.empty:
            return
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Records", len(df))
        
        with col2:
            if template_type == 'tasks' and 'discipline' in df.columns:
                disciplines = df['discipline'].nunique()
                st.metric("Disciplines", disciplines)
            elif template_type == 'workers' and 'Count' in df.columns:
                total_workers = df['Count'].sum()
                st.metric("Total Workers", int(total_workers))
            elif template_type == 'equipment' and 'Count' in df.columns:
                total_equipment = df['Count'].sum()
                st.metric("Total Units", int(total_equipment))
            elif template_type == 'quantity' and 'Zone' in df.columns:
                zones = df['Zone'].nunique()
                st.metric("Zones", zones)
        
        with col3:
            if template_type == 'tasks' and 'base_duration' in df.columns:
                avg_duration = df['base_duration'].mean()
                st.metric("Avg Duration", f"{avg_duration:.1f} days")
            elif template_type in ['workers', 'equipment'] and 'HourlyRate' in df.columns:
                avg_rate = df['HourlyRate'].mean()
                st.metric("Avg Hourly Rate", f"${avg_rate:.1f}")
            elif template_type == 'quantity' and 'Floor' in df.columns:
                max_floor = df['Floor'].max()
                st.metric("Max Floor", max_floor)
    
    # ----------------------------
    # Tabs for the three templates
    # ----------------------------
    tab1, tab2, tab3 = st.tabs(["📘 Tasks", "👷 Workers", "🏗 Equipment"])
    
    # --- Tasks Tab ---
    with tab1:
        render_template_tab(
            template_type='tasks',
            label='Tasks',
            load_default_func=load_default_tasks,
            table_component_func=render_tasks_table
        )
    
    # --- Workers Tab ---
    with tab2:
        render_template_tab(
            template_type='workers',
            label='Workers',
            load_default_func=load_default_workers,
            table_component_func=render_workers_table
        )
    
    # --- Equipment Tab ---
    with tab3:
        render_template_tab(
            template_type='equipment',
            label='Equipment',
            load_default_func=load_default_equipments,
            table_component_func=render_equipment_table
        )
    
    # ----------------------------
    # Upload Status & Clear Section
    # ----------------------------
    st.markdown("---")
    st.subheader("📊 Upload Status")
    
    # Display upload status
    status_cols = st.columns(4)
    template_types = ['tasks', 'workers', 'equipment', 'quantity']
    template_labels = ['Tasks', 'Workers', 'Equipment', 'Quantity']
    
    for idx, (template_type, label) in enumerate(zip(template_types, template_labels)):
        with status_cols[idx]:
            status = upload_status.get(template_type, {})
            if status.get('uploaded'):
                st.success(f"✅ {label}")
                st.caption(f"{status['rows']} rows")
            else:
                st.warning(f"⚠️ {label}")
                st.caption("Not uploaded")
    
    # Clear button
    if has_uploads:
        if st.button("🗑️ Clear All Uploaded Templates", type="secondary", width='stretch'):
            SessionStateManager.clear_uploads()
            # Also clear generated quantity template
            SessionStateManager.set("quantity_template_bytes", None)
            SessionStateManager.set("quantity_template_meta", {})
            st.success("All uploaded templates cleared!")
            st.rerun()
    else:
        st.info("No templates uploaded yet. Download templates, modify them, and upload to preview.")


