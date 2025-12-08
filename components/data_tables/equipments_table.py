"""
Equipment Data Table - Professional version
Fully compatible with SessionStateManager and resource-based duration calculation
"""
import streamlit as st
import pandas as pd
from services.session_state_manager import SessionStateManager
from utils.load_defaults import load_default_equipments

def render_equipment_table():
    """Render equipment table for resource-based duration calculation"""
    st.subheader("🏗️ Equipment Template")
    
    # Get current state via SessionStateManager
    use_default = SessionStateManager.get_tm_default_flag('equipment')
    uploaded_equipment = SessionStateManager.get_template_data('equipment')
    
    # Source selection
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.caption("Required for RESOURCE_BASED and equipment task types")
    
    with col2:
        # Toggle between default and uploaded
        new_use_default = st.checkbox(
            "Use default equipment",
            value=use_default,
            key="tm_equipment_default_checkbox"
        )
        
        if new_use_default != use_default:
            SessionStateManager.set_tm_default_flag('equipment', new_use_default)
            st.rerun()
    
    # CASE 1: Use default equipment (for preview)
    if use_default:
        df = load_default_equipments()
        
        # Show key columns
        key_columns = ['EquipmentType', 'Count', 'HourlyRate', 'ProductivityRates', 'MaxEquipment']
        display_columns = [col for col in key_columns if col in df.columns]
        
        st.dataframe(
            df[display_columns],
            use_container_width=True,
            height=300,
            column_config={
                'EquipmentType': st.column_config.TextColumn("Equipment Type", width="medium"),
                'Count': st.column_config.NumberColumn("Available", width="small"),
                'HourlyRate': st.column_config.NumberColumn("Hourly Rate (€)", width="small", format="€%.2f"),
                'ProductivityRates': st.column_config.TextColumn("Productivity Rates", width="large"),
                'MaxEquipment': st.column_config.TextColumn("Max per Task", width="small")
            }
        )
        
        # Show statistics
        with st.expander("📊 Equipment Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Equipment Types", len(df))
            with col_stat2:
                total_equipment = df['Count'].sum()
                st.metric("Total Units", int(total_equipment))
            with col_stat3:
                avg_rate = df['HourlyRate'].mean()
                st.metric("Avg Hourly Rate", f"€{avg_rate:.2f}")
        
        return df
    
    # CASE 2: Show uploaded equipment (for schedule generation)
    elif uploaded_equipment is not None and not uploaded_equipment.empty:
        df = uploaded_equipment
        
        # Validation check
        if 'ProductivityRates' not in df.columns:
            st.warning("⚠️ Missing 'ProductivityRates' column - required for resource-based duration calculation")
        
        # Show validation status
        validation_result = SessionStateManager.get_validation_result('equipment')
        if validation_result and validation_result.get('is_valid', False):
            st.success("✅ Equipment template validated successfully")
        elif validation_result and not validation_result.get('is_valid', False):
            st.warning("⚠️ Equipment template has validation issues")
        
        # Show key columns
        key_columns = ['EquipmentType', 'Count', 'HourlyRate', 'ProductivityRates', 'MaxEquipment']
        display_columns = [col for col in key_columns if col in df.columns]
        
        st.dataframe(
            df[display_columns],
            use_container_width=True,
            height=300
        )
        
        # Show statistics
        with st.expander("📊 Uploaded Equipment Statistics", expanded=False):
            col_stat1, col_stat2, col_stat3 = st.columns(3)
            with col_stat1:
                st.metric("Equipment Types", len(df))
            with col_stat2:
                if 'Count' in df.columns:
                    total_equipment = df['Count'].sum()
                    st.metric("Total Units", int(total_equipment))
                else:
                    st.metric("Total Units", "N/A")
            with col_stat3:
                if 'HourlyRate' in df.columns:
                    avg_rate = df['HourlyRate'].mean()
                    st.metric("Avg Hourly Rate", f"€{avg_rate:.2f}")
                else:
                    st.metric("Avg Hourly Rate", "N/A")
        
        return df
    
    # CASE 3: No uploaded data and not using defaults
    else:
        st.info("📤 **No equipment uploaded yet**")
        st.caption("Upload an equipment template or enable default equipment to preview")
        
        # Quick upload option
        uploaded_file = st.file_uploader(
            "Upload equipment template (Excel/CSV)",
            type=["xlsx", "xls", "csv"],
            key="equipment_table_upload"
        )
        
        if uploaded_file:
            try:
                # Simple file reading
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                # Basic validation
                required_columns = ['EquipmentType', 'Count', 'HourlyRate']
                missing = [col for col in required_columns if col not in df.columns]
                
                if missing:
                    st.error(f"❌ Missing required columns: {', '.join(missing)}")
                    st.info("Please download the template for correct format")
                    return None
                
                # Store using SessionStateManager
                SessionStateManager.set_template_data('equipment', df)
                
                # Set to use uploaded data (not defaults)
                SessionStateManager.set_tm_default_flag('equipment', False)
                
                st.success(f"✅ Uploaded {len(df)} equipment types successfully!")
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error reading file: {str(e)}")
        
        return None