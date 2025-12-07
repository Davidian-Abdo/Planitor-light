import streamlit as st
import pandas as pd
from utils.load_defaults import load_default_workers
from services.session_state_manager import SessionStateManager

def render_workers_table():
    st.subheader("Workers")
    
    # Initialize using SessionStateManager
    use_default = SessionStateManager.get('use_default_workers', False)
    
    col1, col2 = st.columns([3, 1])
    
    with col2:
        use_default = st.checkbox(
            "Use default workers",
            value=use_default,
            key="use_default_workers_checkbox"
        )
        
        # Update session state
        if use_default != SessionStateManager.get('use_default_workers'):
            SessionStateManager.set('use_default_workers', use_default)

    # CASE 1 → Use defaults
    if use_default:
        df = load_default_workers()
        st.dataframe(df, use_container_width=True)
        return df

    # CASE 2 → Use uploaded file from session state
    uploaded_workers = SessionStateManager.get_template_data('workers')
    if uploaded_workers is not None:
        df = uploaded_workers
        st.dataframe(df, use_container_width=True)
        return df

    # CASE 3 → Show uploader only if no uploaded data
    with col1:
        st.markdown("Upload a CSV or enable default workers.")
    return None
