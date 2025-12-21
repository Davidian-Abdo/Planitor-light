"""
Workers Data Table - Professional version
Fully compatible with SessionStateManager and resource-based duration calculation
"""
import streamlit as st
import pandas as pd
from services.session_state_manager import SessionStateManager
from utils.load_defaults import load_default_workers

def render_workers_table(df: pd.DataFrame = None, display_only: bool = False):
    """Render workers table for resource-based duration calculation"""
    
    # FIX: Handle display_only mode with filters
    if display_only:
        if df is not None and not df.empty:
            st.subheader("👷 Workers Template Preview")
            
            # FIX: Add filters even in display_only mode
            with st.expander("🔍 Filter Options", expanded=False):
                col1, col2 = st.columns(2)
                
                with col1:
                    if 'WorkerType' in df.columns:
                        worker_types = ["All"] + sorted(df['WorkerType'].dropna().unique().tolist())
                        selected_worker_type = st.selectbox(
                            "Filter by Worker Type", 
                            worker_types, 
                            key="display_workers_type_filter"
                        )
                    else:
                        selected_worker_type = "All"
                
                with col2:
                    if 'HourlyRate' in df.columns:
                        rate_filter = st.selectbox(
                            "Filter by Rate Range",
                            ["All", "Low (€0-50)", "Medium (€50-100)", "High (€100+)"],
                            key="display_workers_rate_filter"
                        )
                    else:
                        rate_filter = "All"
            
            # Apply filters
            filtered_df = df.copy()
            if selected_worker_type != "All" and 'WorkerType' in filtered_df.columns:
                filtered_df = filtered_df[filtered_df['WorkerType'] == selected_worker_type]
            
            if rate_filter != "All" and 'HourlyRate' in filtered_df.columns:
                if rate_filter == "Low (€0-50)":
                    filtered_df = filtered_df[filtered_df['HourlyRate'] <= 50]
                elif rate_filter == "Medium (€50-100)":
                    filtered_df = filtered_df[(filtered_df['HourlyRate'] > 50) & (filtered_df['HourlyRate'] <= 100)]
                elif rate_filter == "High (€100+)":
                    filtered_df = filtered_df[filtered_df['HourlyRate'] > 100]
            
            # Show statistics
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Worker Types", len(filtered_df))
            with col_stat2:
                if 'Count' in filtered_df.columns:
                    total_workers = filtered_df['Count'].sum()
                    st.metric("Total Workers", int(total_workers))
                else:
                    st.metric("Total Workers", "N/A")
            with col_stat3:
                if 'HourlyRate' in filtered_df.columns:
                    avg_rate = filtered_df['HourlyRate'].mean()
                    st.metric("Avg Hourly Rate", f"€{avg_rate:.2f}")
                else:
                    st.metric("Avg Hourly Rate", "N/A")
            
            # Show key columns
            key_columns = ['WorkerType', 'Count', 'HourlyRate', 'ProductivityRates', 'MaxCrews']
            display_columns = [col for col in key_columns if col in filtered_df.columns]
            
            st.dataframe(
                filtered_df[display_columns],
                width='stretch',
                height=300
            )
            
            return filtered_df
        else:
            st.info("No workers data to display")
            return None
    
    # Original interactive mode
    st.subheader("👷 Workers Template")
    
    # Get current state via SessionStateManager
    use_default = SessionStateManager.get_tm_default_flag('workers')
    uploaded_workers = SessionStateManager.get_template_data('workers')
    
    # Source selection
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.caption("Required for RESOURCE_BASED duration calculation")
    
    with col2:
        # Toggle between default and uploaded
        new_use_default = st.checkbox(
            "Use default workers",
            value=use_default,
            key="tm_workers_default_checkbox"
        )
        
        if new_use_default != use_default:
            SessionStateManager.set_tm_default_flag('workers', new_use_default)
            st.rerun()
    
    # CASE 1: Use default workers (for preview)
    if use_default:
        df = load_default_workers()
        
        # Show key columns
        key_columns = ['WorkerType', 'Count', 'HourlyRate', 'ProductivityRates', 'MaxCrews']
        display_columns = [col for col in key_columns if col in df.columns]
        
        st.dataframe(
            df[display_columns],
            width='stretch',
            height=300
        )
        
        # Show statistics
        with st.expander("📊 Worker Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Worker Types", len(df))
            with col_stat2:
                if 'Count' in df.columns:
                    total_workers = df['Count'].sum()
                    st.metric("Total Workers", int(total_workers))
                else:
                    st.metric("Total Workers", "N/A")
            with col_stat3:
                if 'HourlyRate' in df.columns:
                    avg_rate = df['HourlyRate'].mean()
                    st.metric("Avg Hourly Rate", f"€{avg_rate:.2f}")
                else:
                    st.metric("Avg Hourly Rate", "N/A")
        
        return df
    
    # CASE 2: Show uploaded workers (for schedule generation)
    elif uploaded_workers is not None and not uploaded_workers.empty:
        df = uploaded_workers
        
        # Validation check
        if 'ProductivityRates' not in df.columns:
            st.warning("⚠️ Missing 'ProductivityRates' column - required for resource-based duration calculation")
        
        # Show validation status
        validation_result = SessionStateManager.get_validation_result('workers')
        if validation_result and validation_result.get('is_valid', False):
            st.success("✅ Workers template validated successfully")
        elif validation_result and not validation_result.get('is_valid', False):
            st.warning("⚠️ Workers template has validation issues")
        
        # Show key columns
        key_columns = ['WorkerType', 'Count', 'HourlyRate', 'ProductivityRates', 'MaxCrews']
        display_columns = [col for col in key_columns if col in df.columns]
        
        st.dataframe(
            df[display_columns],
            width='stretch',
            height=300
        )
        
        # Show statistics
        with st.expander("📊 Uploaded Workers Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Worker Types", len(df))
            with col_stat2:
                if 'Count' in df.columns:
                    total_workers = df['Count'].sum()
                    st.metric("Total Workers", int(total_workers))
                else:
                    st.metric("Total Workers", "N/A")
            with col_stat3:
                if 'HourlyRate' in df.columns:
                    avg_rate = df['HourlyRate'].mean()
                    st.metric("Avg Hourly Rate", f"€{avg_rate:.2f}")
                else:
                    st.metric("Avg Hourly Rate", "N/A")
        
        return df
    
    # CASE 3: No uploaded data and not using defaults
    else:
        st.info("📤 **No workers uploaded yet**")
        st.caption("Upload a workers template or enable default workers to preview")
        
        # Quick upload option
        uploaded_file = st.file_uploader(
            "Upload workers template (Excel/CSV)",
            type=["xlsx", "xls", "csv"],
            key="workers_table_upload"
        )
        
        if uploaded_file:
            try:
                # Simple file reading
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                # Basic validation
                required_columns = ['WorkerType', 'Count', 'HourlyRate']
                missing = [col for col in required_columns if col not in df.columns]
                
                if missing:
                    st.error(f"❌ Missing required columns: {', '.join(missing)}")
                    st.info("Please download the template for correct format")
                    return None
                
                # Store using SessionStateManager
                SessionStateManager.set_template_data('workers', df)
                
                # Set to use uploaded data (not defaults)
                SessionStateManager.set_tm_default_flag('workers', False)
                
                st.success(f"✅ Uploaded {len(df)} worker types successfully!")
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
        
        return None

