import streamlit as st
import pandas as pd
from utils.load_defaults import load_default_equipments
from services.session_state_manager import SessionStateManager

def render_equipment_table():
    st.subheader("Equipment")
    
    # Initialize using SessionStateManager
    use_default = SessionStateManager.get('use_default_equipment', False)

    col1, col2 = st.columns([3, 1])

    with col2:
        use_default = st.checkbox(
            "Use default equipment",
            value=use_default,
            key="use_default_equipment_checkbox"
        )
        
        # Update session state
        if use_default != SessionStateManager.get('use_default_equipment'):
            SessionStateManager.set('use_default_equipment', use_default)

    # CASE 1 → Use defaults
    if use_default:
        df = load_default_equipments()
        st.dataframe(df, use_container_width=True)
        return df

    # CASE 2 → Use uploaded file from session state
    uploaded_equipment = SessionStateManager.get_template_data('equipment')
    if uploaded_equipment is not None:
        df = uploaded_equipment
        st.dataframe(df, use_container_width=True)
        return df

    # CASE 3 → Show uploader only if no uploaded data
    with col1:
        st.markdown("Upload a CSV or enable default equipment.")
    return None