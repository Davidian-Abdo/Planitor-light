"""
Enhanced Template Manager with Integrated Quantity Template Generation
"""

import streamlit as st
import pandas as pd
from typing import Optional, Tuple
from components.data_tables.tasks_table import render_tasks_table
from components.data_tables.workers_table import render_workers_table
from components.data_tables.equipments_table import render_equipment_table
from services.session_state_manager import SessionStateManager
from utils.load_defaults import load_default_tasks, load_default_workers, load_default_equipments
from utils.template_utils import TemplateExporter
from utils.validation import TemplateValidator, display_validation_results
import logging

logger = logging.getLogger(__name__)

def generate_quantity_template_df(task_source_df: pd.DataFrame, zone_floors: dict, 
                                  zone_sequence: Optional[dict] = None) -> Optional[pd.DataFrame]:
    """
    Generate quantity template DataFrame with tasks repeated per zone per floor.
    Follows same logic as task_generator.py for consistency.
    
    Args:
        task_source_df: DataFrame of tasks (uploaded or default)
        zone_floors: Dictionary of {zone: max_floors}
        zone_sequence: Optional zone sequence configuration per discipline
    
    Returns:
        DataFrame for quantity template or None if invalid
    """
    if task_source_df.empty or not zone_floors:
        return None
    
    rows = []
    
    for _, task_row in task_source_df.iterrows():
        try:
            task_id = str(task_row.get('id', '')).strip()
            task_name = str(task_row.get('name', '')).strip()
            discipline = str(task_row.get('discipline', '')).strip()
            
            if not task_id or not discipline:
                continue
            
            # Check if task is included (default to True if not specified)
            included = task_row.get('included', True)
            if isinstance(included, str):
                included = included.lower() in ['true', 'yes', '1']
            if not included:
                continue
            
            # Determine which zones this discipline should have tasks for
            if zone_sequence and discipline in zone_sequence:
                # Use zone sequence configuration
                allowed_zones = []
                for group in zone_sequence[discipline]:
                    allowed_zones.extend(group)
            else:
                # Default: all zones in parallel
                allowed_zones = list(zone_floors.keys())
            
            # Check repeat_on_floor flag
            repeat_on_floor = task_row.get('repeat_on_floor', True)
            if isinstance(repeat_on_floor, str):
                repeat_on_floor = repeat_on_floor.lower() in ['true', 'yes', '1']
            
            # Generate rows for each allowed zone
            for zone in allowed_zones:
                if zone not in zone_floors:
                    continue  # Skip zones not configured in project
                
                max_floors = zone_floors[zone]
                
                if repeat_on_floor:
                    # Generate for each floor (0 to max_floors inclusive)
                    for floor in range(0, max_floors + 1):
                        rows.append({
                            'TaskID': task_id,
                            'TaskName': task_name,
                            'Discipline': discipline,
                            'Zone': zone,
                            'Floor': floor,
                            'Quantity': '',  # Empty for user to fill
                            'Notes': ''  # Optional notes column
                        })
                else:
                    # Only ground floor (0)
                    rows.append({
                        'TaskID': task_id,
                        'TaskName': task_name,
                        'Discipline': discipline,
                        'Zone': zone,
                        'Floor': 0,
                        'Quantity': '',
                        'Notes': ''
                    })
        
        except Exception as e:
            logger.warning(f"Error processing task row {task_row.get('id')}: {e}")
            continue
    
    if not rows:
        return None
    
    df = pd.DataFrame(rows)
    
    # Sort for better usability
    df = df.sort_values(['Discipline', 'Zone', 'Floor', 'TaskID']).reset_index(drop=True)
    
    return df

def show():
    st.title("📂 Template Manager")
    st.markdown("Download default templates, modify them, and upload to preview.")
    
    # Initialize session state for template manager
    SessionStateManager.initialize()
    
    # Check if we have an active project (needed for quantity template)
    has_active_project = SessionStateManager.has_active_project()
    active_project = SessionStateManager.get('active_project')
    project = SessionStateManager.get_active_project() if has_active_project else None
    zone_floors = project.get('zone_floors', {}) if project else {}
    zone_sequence = project.get('zone_sequence', {}) if project else {}
    
    # Show current upload status
    uploaded_tasks = SessionStateManager.get('uploaded_tasks')
    uploaded_workers = SessionStateManager.get('uploaded_workers')
    uploaded_equipment = SessionStateManager.get('uploaded_equipment')
    
    if uploaded_tasks is not None or uploaded_workers is not None or uploaded_equipment is not None:
        st.success("✅ Templates uploaded and ready for preview")
    
    # ----------------------------
    # Helper function for template tabs
    # ----------------------------
    def render_template_tab(template_type: str, label: str, 
                          load_default_func, render_table_func,
                          download_button_key: str):
        """Render a template tab with validation"""
        st.subheader(f"{label} Template")
        
        # Download button
        if st.button(f"📥 Download {label} Template", key=f"download_{template_type}"):
            excel_data = getattr(TemplateExporter, f"export_{template_type}_template")()
            st.download_button(
                label="Click to download",
                data=excel_data,
                file_name=f"{template_type}_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key=f"download_{template_type}_excel"
            )
        
        # Special case for tasks: also show quantity template
        if template_type == 'tasks':
            st.markdown("---")
            
            # Quantity Template Section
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
                           help="Generate quantity template based on current project and tasks"):
                    
                    # Determine task source
                    if uploaded_tasks is not None and not uploaded_tasks.empty:
                        task_source_df = uploaded_tasks
                        source_note = "uploaded"
                    else:
                        task_source_df = load_default_tasks()
                        source_note = "default"
                    
                    # Generate quantity template
                    quantity_df = generate_quantity_template_df(
                        task_source_df, zone_floors, zone_sequence
                    )
                    
                    if quantity_df is not None and not quantity_df.empty:
                        # Create Excel file in memory
                        import io
                        from openpyxl import Workbook
                        from openpyxl.utils.dataframe import dataframe_to_rows
                        from openpyxl.styles import PatternFill, Font, Alignment
                        
                        output = io.BytesIO()
                        wb = Workbook()
                        
                        # Main sheet with data
                        ws = wb.active
                        ws.title = "Quantity_Template"
                        
                        # Add headers
                        headers = list(quantity_df.columns)
                        ws.append(headers)
                        
                        # Style headers
                        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                        header_font = Font(color="FFFFFF", bold=True)
                        header_alignment = Alignment(horizontal="center")
                        
                        for col in range(1, len(headers) + 1):
                            cell = ws.cell(row=1, column=col)
                            cell.fill = header_fill
                            cell.font = header_font
                            cell.alignment = header_alignment
                        
                        # Add data
                        for r_idx, row in enumerate(dataframe_to_rows(quantity_df, index=False, header=False), 2):
                            for c_idx, value in enumerate(row, 1):
                                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                                if c_idx == 6:  # Quantity column
                                    cell.fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
                                    cell.font = Font(bold=True)
                        
                        # Adjust column widths
                        for column in ws.columns:
                            max_length = 0
                            column_letter = column[0].column_letter
                            for cell in column:
                                try:
                                    if len(str(cell.value)) > max_length:
                                        max_length = len(str(cell.value))
                                except:
                                    pass
                            adjusted_width = min(max_length + 2, 30)
                            ws.column_dimensions[column_letter].width = adjusted_width
                        
                        # Add instructions sheet
                        ws_instructions = wb.create_sheet("Instructions")
                        instructions = [
                            ["QUANTITY TEMPLATE INSTRUCTIONS", "", "", "", "", ""],
                            ["", "", "", "", "", ""],
                            ["Column", "Description", "Required", "Format", "Example", "Notes"],
                            ["TaskID", "Unique task identifier", "Yes", "Text", "PRE-01", "Must match TaskID from tasks template"],
                            ["TaskName", "Task description", "No", "Text", "Validation Plan", "For reference only"],
                            ["Discipline", "Discipline category", "No", "Text", "Préliminaires", "For reference only"],
                            ["Zone", "Zone name", "Yes", "Text", "ZoneA", "Must match zones configured in Project Setup"],
                            ["Floor", "Floor number", "Yes", "Integer", "0", "0 = ground floor, must be ≤ max floor for zone"],
                            ["Quantity", "Quantity to complete", "Yes", "Number", "150.5", "Fill ONLY this column! Leave other columns as-is"],
                            ["Notes", "Optional notes", "No", "Text", "Special handling required", "Optional field"],
                            ["", "", "", "", "", ""],
                            ["IMPORTANT NOTES:", "", "", "", "", ""],
                            ["1. Do NOT modify TaskID, TaskName, Discipline, Zone, or Floor columns", "", "", "", "", ""],
                            ["2. Fill ONLY the Quantity column for each task/zone/floor combination", "", "", "", "", ""],
                            ["3. Delete rows for tasks you don't want to include (or set Quantity to 0)", "", "", "", "", ""],
                            ["4. Keep the same format - do not add or remove columns", "", "", "", "", ""],
                            ["5. Save as Excel (.xlsx) or CSV (.csv) format", "", "", "", "", ""]
                        ]
                        
                        for row in instructions:
                            ws_instructions.append(row)
                        
                        # Style instructions sheet
                        for row in ws_instructions.iter_rows(min_row=1, max_row=len(instructions)):
                            for cell in row:
                                if cell.row == 1:
                                    cell.font = Font(bold=True, size=14)
                                elif cell.row == 3:
                                    cell.fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                                    cell.font = Font(color="FFFFFF", bold=True)
                                elif cell.row >= 13:
                                    cell.font = Font(bold=True, color="FF0000")
                        
                        wb.save(output)
                        excel_data = output.getvalue()
                        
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
        
        # Checkbox for default template preview
        checkbox_key = f"tm_checkbox_{template_type}"
        use_default = st.checkbox(
            f"Preview default {label.lower()} template",
            value=SessionStateManager.get(f'tm_use_default_{template_type}', False),
            key=checkbox_key
        )
        
        # Update session state
        if use_default != SessionStateManager.get(f'tm_use_default_{template_type}'):
            SessionStateManager.set(f'tm_use_default_{template_type}', use_default)
            st.rerun()
        
        actual_use_default = SessionStateManager.get(f'tm_use_default_{template_type}', False)
        
        # Upload for preview
        if not actual_use_default:
            st.markdown("---")
            st.write(f"**Upload modified template to preview:**")
            uploaded_file = st.file_uploader(
                f"Upload modified {label.lower()} template (Excel/CSV)",
                type=["xlsx", "xls", "csv"],
                key=f"{template_type}_upload_preview"
            )
            
            if uploaded_file:
                try:
                    df = read_uploaded_file(uploaded_file)
                    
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
                        SessionStateManager.set(f'uploaded_{template_type}', df)
                        st.success(f"✅ Uploaded {len(df)} records from {uploaded_file.name}")
                        
                        # Show statistics
                        show_template_statistics(df, template_type)
                    else:
                        # Show validation errors
                        st.warning(f"⚠️ {label} Template has validation issues:")
                        display_validation_results(is_valid, validation_result, f"{label} Template")
                        
                        # Still allow preview but warn user
                        st.warning("Previewing with validation issues...")
                        SessionStateManager.set(f'uploaded_{template_type}', df)
                        
                        # Show statistics anyway
                        show_template_statistics(df, template_type)
                        
                except Exception as e:
                    st.error(f"❌ Error reading file: {str(e)}")
        
        # Show table preview
        st.markdown("---")
        st.write("**Preview:**")
        
        if actual_use_default:
            st.info(f"Previewing default {label.lower()} template")
            df_preview = load_default_func()
            st.dataframe(df_preview, use_container_width=True)
            
            # Show statistics for default template
            show_template_statistics(df_preview, template_type)
        else:
            df_preview = render_table_func()
            
            if df_preview is not None and isinstance(df_preview, pd.DataFrame) and not df_preview.empty:
                # Show statistics for uploaded template
                show_template_statistics(df_preview, template_type)
            elif uploaded_file is None:
                st.info(f"👆 Upload a {label.lower()} template or enable default preview")

    def show_template_statistics(df: pd.DataFrame, template_type: str):
        """Show statistics for a template"""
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
        
        with col3:
            if template_type == 'tasks' and 'base_duration' in df.columns:
                avg_duration = df['base_duration'].mean()
                st.metric("Avg Duration", f"{avg_duration:.1f} days")
            elif template_type in ['workers', 'equipment'] and 'HourlyRate' in df.columns:
                avg_rate = df['HourlyRate'].mean()
                st.metric("Avg Hourly Rate", f"${avg_rate:.1f}")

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
            render_table_func=render_tasks_table,
            download_button_key="download_tasks_template"
        )

    # --- Workers Tab ---
    with tab2:
        render_template_tab(
            template_type='workers',
            label='Workers',
            load_default_func=load_default_workers,
            render_table_func=render_workers_table,
            download_button_key="download_workers_template"
        )

    # --- Equipment Tab ---
    with tab3:
        render_template_tab(
            template_type='equipment',
            label='Equipment',
            load_default_func=load_default_equipments,
            render_table_func=render_equipment_table,
            download_button_key="download_equipment_template"
        )
    
    # ----------------------------
    # Clear uploaded data section
    # ----------------------------
    st.markdown("---")
    
    # Show current upload status
    has_uploads = (uploaded_tasks is not None or 
                   uploaded_workers is not None or 
                   uploaded_equipment is not None)
    
    if has_uploads:
        st.subheader("📊 Upload Status")
        
        if uploaded_tasks is not None:
            task_count = len(uploaded_tasks) if isinstance(uploaded_tasks, pd.DataFrame) else "N/A"
            st.info(f"✅ **Tasks:** {task_count} tasks uploaded")
        if uploaded_workers is not None:
            worker_count = len(uploaded_workers) if isinstance(uploaded_workers, pd.DataFrame) else "N/A"
            st.info(f"✅ **Workers:** {worker_count} worker types uploaded")
        if uploaded_equipment is not None:
            eq_count = len(uploaded_equipment) if isinstance(uploaded_equipment, pd.DataFrame) else "N/A"
            st.info(f"✅ **Equipment:** {eq_count} equipment types uploaded")
        
        if st.button("🗑️ Clear All Uploaded Templates", type="secondary"):
            SessionStateManager.clear_uploads()
            st.success("All uploaded templates cleared!")
            st.rerun()
    else:
        st.info("No templates uploaded yet. Download templates, modify them, and upload to preview.")


def read_uploaded_file(file):
    """Helper function to read uploaded files"""
    import pandas as pd
    
    try:
        if hasattr(file, 'name'):
            filename = file.name.lower()
            if filename.endswith('.csv'):
                return pd.read_csv(file)
            else:
                return pd.read_excel(file, engine='openpyxl')
        return file
    except Exception as e:
        raise Exception(f"Error reading file: {e}")
 