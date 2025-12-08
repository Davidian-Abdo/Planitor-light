"""
Enhanced Template Manager with Shared Business Logic
Uses centralized utilities and ProjectManager
"""

import streamlit as st
import pandas as pd
from typing import Optional
import logging

# Import shared components
from components.data_tables.tasks_table import render_tasks_table
from components.data_tables.workers_table import render_workers_table
from components.data_tables.equipments_table import render_equipment_table
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.load_defaults import load_default_tasks, load_default_workers, load_default_equipments
from utils.template_utils import TemplateExporter
from utils.validation import TemplateValidator, display_validation_results
from utils.file_utils import FileHandler
from planning_engine.task_generator import TaskGenerator, dataframe_to_basetasks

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
                          load_default_func, render_table_func):
        """Render a template tab with validation"""
        st.subheader(f"{label} Template")
        
        # Download button
        col_dl1, col_dl2 = st.columns([1, 1])
        
        with col_dl1:
            if st.button(f"📥 Download {label} Template", key=f"download_{template_type}", 
                        use_container_width=True):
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
        
        # Upload for preview
        if not use_default:
            st.markdown("---")
            st.write(f"**Upload modified template to preview:**")
            
            uploaded_file = st.file_uploader(
                f"Upload modified {label.lower()} template (Excel/CSV)",
                type=["xlsx", "xls", "csv"],
                key=f"{template_type}_upload_preview",
                help=f"Upload your modified {label.lower()} template for preview"
            )
            
            if uploaded_file:
                process_uploaded_file(uploaded_file, template_type, label)
        
        # Show table preview
        st.markdown("---")
        st.write("**Preview:**")
        
        if use_default:
            st.info(f"Previewing default {label.lower()} template")
            df_preview = load_default_func()
            st.dataframe(df_preview, use_container_width=True)
            show_template_statistics(df_preview, template_type)
        else:
            df_preview = render_table_func()
            
            if df_preview is not None and isinstance(df_preview, pd.DataFrame) and not df_preview.empty:
                show_template_statistics(df_preview, template_type)
            elif not uploaded_file:
                st.info(f"👆 Upload a {label.lower()} template or enable default preview")
    
    def process_uploaded_file(uploaded_file, template_type: str, label: str):
        """Process uploaded template file using FileHandler"""
        try:
            # Use centralized file handler
            df, error = FileHandler.read_uploaded_file(uploaded_file, template_type)
            
            if error:
                st.error(f"❌ Error reading file: {error}")
                return
            
            if df.empty:
                st.warning("Uploaded file is empty")
                return
            
            # Validate the uploaded template
            if template_type == 'tasks':
                is_valid, validation_result = TemplateValidator.validate_tasks_df(df)
            elif template_type == 'workers':
                is_valid, validation_result = TemplateValidator.validate_workers_df(df)
            elif template_type == 'equipment':
                is_valid, validation_result = TemplateValidator.validate_equipment_df(df)
            else:
                is_valid = True
                validation_result = {}
            
            if is_valid:
                SessionStateManager.set_template_data(template_type, df)
                st.success(f"✅ Uploaded {len(df)} records from {uploaded_file.name}")
                
                # Show statistics
                show_template_statistics(df, template_type)
            else:
                # Show validation errors
                st.warning(f"⚠️ {label} Template has validation issues:")
                display_validation_results(is_valid, validation_result, f"{label} Template")
                
                # Still allow preview but warn user
                st.warning("Previewing with validation issues...")
                SessionStateManager.set_template_data(template_type, df)
                
                # Show statistics anyway
                show_template_statistics(df, template_type)
                
        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")
            logger.error(f"Error processing {template_type} template: {e}", exc_info=True)
    
    def render_quantity_template_section():
        """Render quantity template section"""
        st.markdown("---")
        
        st.write("**Quantity Matrix Template**")
        st.caption("Generates template with tasks repeated per zone per floor based on project configuration")
        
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
                
                # Determine task source for quantity template
                task_source = None
                source_note = ""
                
                uploaded_tasks = SessionStateManager.get_template_data('tasks')
                if uploaded_tasks is not None and not uploaded_tasks.empty:
                    task_source = uploaded_tasks
                    source_note = "(based on uploaded tasks)"
                    st.success("✅ Will use uploaded tasks as source")
                else:
                    task_source = load_default_tasks()
                    source_note = "(based on default tasks)"
                    st.info("ℹ️ Will use default tasks as source")
        
        with col2:
            if st.button("📥 Generate Quantity Template", key="generate_quantity_template",
                       disabled=not (has_active_project and zone_floors),
                       help="Generate quantity template based on current project and tasks",
                       use_container_width=True):
                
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
                    
                    # Generate quantity template using shared logic
                    quantity_combinations = TaskGenerator.generate_task_combinations(
                        base_tasks,
                        zone_floors,
                        zone_sequence,
                        include_all_combinations=True
                    )
                    
                    if quantity_combinations:
                        # Convert to DataFrame format
                        rows = []
                        for combo in quantity_combinations:
                            base_task = combo['base_task']
                            rows.append({
                                'TaskID': base_task.id,
                                'TaskName': base_task.name,
                                'Discipline': base_task.discipline,
                                'Zone': combo['zone'],
                                'Floor': combo['floor'],
                                'Quantity': '',
                                'Notes': ''
                            })
                        
                        quantity_df = pd.DataFrame(rows)
                        quantity_df = quantity_df.sort_values(['Discipline', 'Zone', 'Floor', 'TaskID'])
                        
                        # Create Excel file using FileHandler
                        excel_data = FileHandler.create_excel_with_validation({
                            'Quantity_Template': quantity_df,
                            'Instructions': pd.DataFrame({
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
                        })
                        
                        # Show download button
                        st.download_button(
                            label=f"📥 Download Quantity Template ({len(quantity_df)} rows)",
                            data=excel_data,
                            file_name=f"quantity_template_{source_note}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key="download_quantity_excel_final"
                        )
                        
                        # Show preview
                        st.success(f"✅ Generated quantity template with {len(quantity_df)} rows")
                        with st.expander("📊 Preview First 10 Rows", expanded=False):
                            st.dataframe(quantity_df.head(10), use_container_width=True)
                        
                        # Show statistics
                        col_stat1, col_stat2, col_stat3 = st.columns(3)
                        with col_stat1:
                            st.metric("Total Rows", len(quantity_df))
                        with col_stat2:
                            st.metric("Unique Tasks", quantity_df['TaskID'].nunique())
                        with col_stat3:
                            st.metric("Zones", quantity_df['Zone'].nunique())
                    else:
                        st.error("Failed to generate quantity template. Check project configuration.")
                        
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
            render_table_func=render_tasks_table
        )
    
    # --- Workers Tab ---
    with tab2:
        render_template_tab(
            template_type='workers',
            label='Workers',
            load_default_func=load_default_workers,
            render_table_func=render_workers_table
        )
    
    # --- Equipment Tab ---
    with tab3:
        render_template_tab(
            template_type='equipment',
            label='Equipment',
            load_default_func=load_default_equipments,
            render_table_func=render_equipment_table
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
        if st.button("🗑️ Clear All Uploaded Templates", type="secondary", use_container_width=True):
            SessionStateManager.clear_uploads()
            st.success("All uploaded templates cleared!")
            st.rerun()
    else:
        st.info("No templates uploaded yet. Download templates, modify them, and upload to preview.")
    
    # ----------------------------
    # Memory Usage (Debug)
    # ----------------------------
    if st.sidebar.checkbox("Show Memory Usage", False):
        memory_usage = SessionStateManager.get_memory_usage()
        with st.sidebar.expander("Memory Usage"):
            st.write(f"Total items: {memory_usage['total_items']}")
            st.write(f"Large DataFrames: {memory_usage['large_dataframes']}")
            st.write(f"Estimated Memory: {memory_usage['estimated_memory_mb']:.2f} MB")
            
            if st.button("Optimize Memory"):
                SessionStateManager.optimize_memory()
                st.rerun()
 