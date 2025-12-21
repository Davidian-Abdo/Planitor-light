"""
Tasks Data Table - Professional version with three duration methods
Fully compatible with SessionStateManager and planning engine
"""
import streamlit as st
import pandas as pd
from services.session_state_manager import SessionStateManager
from utils.load_defaults import load_default_tasks

def render_tasks_table(df: pd.DataFrame = None, display_only: bool = False):
    """Render tasks table with three duration methods support"""
    
    # FIX: Handle display_only mode with filters
    if display_only:
        if df is not None and not df.empty:
            st.subheader("📋 Tasks Template Preview")
            
            # FIX: Add filters even in display_only mode
            with st.expander("🔍 Filter Options", expanded=True):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if 'discipline' in df.columns:
                        disciplines = ["All"] + sorted(df['discipline'].dropna().unique().tolist())
                        selected_discipline = st.selectbox(
                            "Filter by Discipline", 
                            disciplines, 
                            key="display_tasks_disc_filter"
                        )
                    else:
                        selected_discipline = "All"
                
                with col2:
                    if 'sub_discipline' in df.columns:
                        sub_disciplines = ["All"] + sorted(df['sub_discipline'].dropna().unique().tolist())
                        selected_sub_discipline = st.selectbox(
                            "Filter by Sub-Discipline",
                            sub_disciplines,
                            key="display_tasks_sub_disc_filter"
                        )
                    else:
                        selected_sub_discipline = "All"
                
                with col3:
                    if 'duration_method' in df.columns:
                        duration_methods = ["All"] + sorted(df['duration_method'].dropna().unique().tolist())
                        selected_method = st.selectbox(
                            "Filter by Duration Method",
                            duration_methods,
                            key="display_tasks_method_filter"
                        )
                    else:
                        selected_method = "All"
            
            # Apply filters
            filtered_df = df.copy()
            if selected_discipline != "All" and 'discipline' in filtered_df.columns:
                filtered_df = filtered_df[filtered_df['discipline'] == selected_discipline]
            if selected_sub_discipline != "All" and 'sub_discipline' in filtered_df.columns:
                filtered_df = filtered_df[filtered_df['sub_discipline'] == selected_sub_discipline]
            if selected_method != "All" and 'duration_method' in filtered_df.columns:
                filtered_df = filtered_df[filtered_df['duration_method'] == selected_method]
            
            # Show statistics
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Total Tasks", len(filtered_df))
            with col_stat2:
                if 'discipline' in filtered_df.columns:
                    st.metric("Disciplines", filtered_df['discipline'].nunique())
                else:
                    st.metric("Disciplines", "N/A")
            with col_stat3:
                if 'base_duration' in filtered_df.columns:
                    avg_duration = filtered_df['base_duration'].mean()
                    st.metric("Avg Duration", f"{avg_duration:.1f} days")
                else:
                    st.metric("Avg Duration", "N/A")
            
            # Show duration method distribution
            if 'duration_method' in filtered_df.columns:
                duration_stats = filtered_df['duration_method'].value_counts()
                st.info(f"**Duration Methods:** {dict(duration_stats)}")
            
            # Show table with key columns highlighted
            display_columns = ['id', 'name', 'discipline', 'sub_discipline', 'base_duration', 
                             'duration_method', 'resource_type', 'task_type', 'repeat_on_floor']
            
            # Ensure all columns exist
            available_columns = [col for col in display_columns if col in filtered_df.columns]
            
            st.dataframe(
                filtered_df[available_columns],
                width='stretch',
                height=400,
                column_config={
                    'id': st.column_config.TextColumn("Task ID", width="small"),
                    'name': st.column_config.TextColumn("Task Name", width="medium"),
                    'discipline': st.column_config.TextColumn("Discipline", width="small"),
                    'sub_discipline': st.column_config.TextColumn("Sub-Discipline", width="small"),
                    'base_duration': st.column_config.NumberColumn("Duration (days)", width="small"),
                    'duration_method': st.column_config.TextColumn("Duration Method", width="small"),
                    'resource_type': st.column_config.TextColumn("Resource Type", width="small"),
                    'task_type': st.column_config.TextColumn("Task Type", width="small"),
                    'repeat_on_floor': st.column_config.TextColumn("Repeat on Floor", width="small")
                }
            )
            
            # Show column info
            with st.expander("📋 Column Information", expanded=False):
                col_info = {
                    'id': 'Unique task identifier',
                    'name': 'Task description',
                    'discipline': 'Main discipline category',
                    'sub_discipline': 'Sub-category within discipline',
                    'base_duration': 'Default duration in days',
                    'duration_method': 'Duration calculation method (FIXED/QUANTITY_BASED/RESOURCE_BASED)',
                    'unit_duration': 'Duration per unit (for quantity-based tasks)',
                    'resource_type': 'Type of resource (worker/equipment)',
                    'task_type': 'Task classification',
                    'min_crews_needed': 'Minimum number of crews required',
                    'repeat_on_floor': 'Whether task repeats on each floor',
                    'predecessors': 'List of predecessor task IDs',
                    'cross_floor_links': 'Cross-floor dependency links'
                }
                
                info_df = pd.DataFrame(list(col_info.items()), columns=['Column', 'Description'])
                st.dataframe(info_df, width='stretch')
            
            return filtered_df
        else:
            st.info("No tasks data to display")
            return None
    
    # Original interactive mode continues below...
    st.subheader("📋 Tasks Template")
    
    # Get current state via SessionStateManager
    use_default = SessionStateManager.get_tm_default_flag('tasks')
    uploaded_tasks = SessionStateManager.get_template_data('tasks')
    
    # Source selection
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.caption("Upload modified tasks template or use defaults")
    
    with col2:
        # Use checkbox to toggle between default and uploaded
        new_use_default = st.checkbox(
            "Use default tasks",
            value=use_default,
            key="tm_tasks_default_checkbox"
        )
        
        # Update session state if changed
        if new_use_default != use_default:
            SessionStateManager.set_tm_default_flag('tasks', new_use_default)
            st.rerun()
    
    # CASE 1: Use default tasks (for preview)
    if use_default:
        df = load_default_tasks()
        
        # Show duration method distribution
        if 'duration_method' in df.columns:
            duration_stats = df['duration_method'].value_counts()
            st.info(f"**Duration Methods:** {dict(duration_stats)}")
        
        # Filters for better preview
        col_filter1, col_filter2, col_filter3 = st.columns(3)
        
        with col_filter1:
            if 'discipline' in df.columns:
                disciplines = ["All"] + sorted(df['discipline'].dropna().unique().tolist())
                selected_discipline = st.selectbox(
                    "Filter by Discipline", 
                    disciplines, 
                    key="tm_tasks_disc_filter"
                )
            else:
                selected_discipline = "All"
        
        with col_filter2:
            if 'sub_discipline' in df.columns:
                sub_disciplines = ["All"] + sorted(df['sub_discipline'].dropna().unique().tolist())
                selected_sub_discipline = st.selectbox(
                    "Filter by Sub-Discipline",
                    sub_disciplines,
                    key="tm_tasks_sub_disc_filter"
                )
            else:
                selected_sub_discipline = "All"
        
        with col_filter3:
            if 'duration_method' in df.columns:
                duration_methods = ["All"] + sorted(df['duration_method'].dropna().unique().tolist())
                selected_method = st.selectbox(
                    "Filter by Duration Method",
                    duration_methods,
                    key="tm_tasks_method_filter"
                )
            else:
                selected_method = "All"
        
        # Apply filters
        if selected_discipline != "All" and 'discipline' in df.columns:
            df = df[df['discipline'] == selected_discipline]
        if selected_sub_discipline != "All" and 'sub_discipline' in df.columns:
            df = df[df['sub_discipline'] == selected_sub_discipline]
        if selected_method != "All" and 'duration_method' in df.columns:
            df = df[df['duration_method'] == selected_method]
        
        # Show table with key columns highlighted
        display_columns = ['id', 'name', 'discipline', 'sub_discipline', 'base_duration', 
                          'duration_method', 'resource_type', 'task_type', 'repeat_on_floor']
        
        # Ensure all columns exist
        display_df = df[[col for col in display_columns if col in df.columns]]
        
        st.dataframe(
            display_df,
            width='stretch',
            height=400
        )
        
        # Show statistics
        with st.expander("📊 Task Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Total Tasks", len(df))
            with col_stat2:
                if 'discipline' in df.columns:
                    st.metric("Disciplines", df['discipline'].nunique())
                else:
                    st.metric("Disciplines", "N/A")
            with col_stat3:
                if 'base_duration' in df.columns:
                    avg_duration = df['base_duration'].mean()
                    st.metric("Avg Duration", f"{avg_duration:.1f} days")
                else:
                    st.metric("Avg Duration", "N/A")
        
        return df
    
    # CASE 2: Show uploaded tasks (for schedule generation)
    elif uploaded_tasks is not None and not uploaded_tasks.empty:
        df = uploaded_tasks
        
        # Validation check
        if 'duration_method' not in df.columns:
            st.error("❌ Uploaded tasks missing 'duration_method' column")
            st.info("Please download the template and include all required columns")
            return df
        
        # Show validation status
        validation_result = SessionStateManager.get_validation_result('tasks')
        if validation_result and validation_result.get('is_valid', False):
            st.success("✅ Tasks template validated successfully")
        elif validation_result and not validation_result.get('is_valid', False):
            st.warning("⚠️ Tasks template has validation issues")
        
        # Show duration method distribution
        if 'duration_method' in df.columns:
            duration_stats = df['duration_method'].value_counts()
            st.info(f"**Duration Methods:** {dict(duration_stats)}")
        
        # Basic filtering
        if 'discipline' in df.columns or 'sub_discipline' in df.columns:
            col_filter1, col_filter2, col_filter3 = st.columns(3)
            
            with col_filter1:
                if 'discipline' in df.columns:
                    disciplines = ["All"] + sorted(df['discipline'].dropna().unique().tolist())
                    selected_discipline = st.selectbox(
                        "Filter by Discipline", 
                        disciplines, 
                        key="uploaded_tasks_disc_filter"
                    )
                else:
                    selected_discipline = "All"
            
            with col_filter2:
                if 'sub_discipline' in df.columns:
                    sub_disciplines = ["All"] + sorted(df['sub_discipline'].dropna().unique().tolist())
                    selected_sub_discipline = st.selectbox(
                        "Filter by Sub-Discipline",
                        sub_disciplines,
                        key="uploaded_tasks_sub_disc_filter"
                    )
                else:
                    selected_sub_discipline = "All"
            
            with col_filter3:
                if 'duration_method' in df.columns:
                    duration_methods = ["All"] + sorted(df['duration_method'].dropna().unique().tolist())
                    selected_method = st.selectbox(
                        "Filter by Duration Method",
                        duration_methods,
                        key="uploaded_tasks_method_filter"
                    )
                else:
                    selected_method = "All"
            
            # Apply filters
            if selected_discipline != "All" and 'discipline' in df.columns:
                df = df[df['discipline'] == selected_discipline]
            if selected_sub_discipline != "All" and 'sub_discipline' in df.columns:
                df = df[df['sub_discipline'] == selected_sub_discipline]
            if selected_method != "All" and 'duration_method' in df.columns:
                df = df[df['duration_method'] == selected_method]
        
        # Show key columns
        key_columns = ['id', 'name', 'discipline', 'sub_discipline', 'base_duration', 
                      'duration_method', 'resource_type', 'task_type', 'repeat_on_floor']
        
        # Only show columns that exist
        display_columns = [col for col in key_columns if col in df.columns]
        
        st.dataframe(
            df[display_columns],
            width='stretch',
            height=400
        )
        
        # Show statistics
        with st.expander("📊 Uploaded Tasks Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Total Tasks", len(df))
            with col_stat2:
                if 'discipline' in df.columns:
                    st.metric("Disciplines", df['discipline'].nunique())
                else:
                    st.metric("Disciplines", "N/A")
            with col_stat3:
                if 'base_duration' in df.columns:
                    avg_duration = df['base_duration'].mean()
                    st.metric("Avg Duration", f"{avg_duration:.1f} days")
                else:
                    st.metric("Avg Duration", "N/A")
        
        return df
    
    # CASE 3: No uploaded data and not using defaults
    else:
        st.info("📤 **No tasks uploaded yet**")
        st.caption("Upload a tasks template or enable default tasks to preview")
        
        # Quick upload option
        uploaded_file = st.file_uploader(
            "Upload tasks template (Excel/CSV)",
            type=["xlsx", "xls", "csv"],
            key="tasks_table_upload"
        )
        
        if uploaded_file:
            try:
                # Simple file reading
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                # Basic validation
                required_columns = ['id', 'name', 'discipline', 'base_duration', 'duration_method']
                missing = [col for col in required_columns if col not in df.columns]
                
                if missing:
                    st.error(f"❌ Missing required columns: {', '.join(missing)}")
                    st.info("Please download the template for correct format")
                    return None
                
                # Store using SessionStateManager
                SessionStateManager.set_template_data('tasks', df)
                
                # Set to use uploaded data (not defaults)
                SessionStateManager.set_tm_default_flag('tasks', False)
                
                st.success(f"✅ Uploaded {len(df)} tasks successfully!")
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
        
        return None
