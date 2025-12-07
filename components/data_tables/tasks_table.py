import streamlit as st
import pandas as pd
from utils.load_defaults import load_default_tasks
from services.session_state_manager import SessionStateManager

def render_tasks_table():
    st.subheader("Tasks")
    
    # Initialize using SessionStateManager
    use_default = SessionStateManager.get('use_default_tasks', False)
    
    # Source selection
    col1, col2 = st.columns([3, 1])
    
    with col1:
       st.markdown("Upload a CSV or enable default tasks.")
    
    with col2:
        use_default = st.checkbox(
            "Use default tasks",
            value=use_default,
            key="use_default_tasks_checkbox"
        )
        
        # Update session state
        if use_default != SessionStateManager.get('use_default_tasks'):
            SessionStateManager.set('use_default_tasks', use_default)
    
    # CASE 1 → Use defaults
    if use_default:
        df = load_default_tasks()
        
        # Filters
        col_filter1, col_filter2 = st.columns(2)
        with col_filter1:
            disciplines = ["All"] + sorted(df['discipline'].dropna().unique().tolist())
            selected_discipline = st.selectbox("Filter by Discipline", disciplines, key="default_disc_filter")
        
        with col_filter2:
            sub_disciplines = ["All"] + sorted(df['sub_discipline'].dropna().unique().tolist())
            selected_sub_discipline = st.selectbox("Filter by Sub-discipline", sub_disciplines, key="default_sub_filter")
        
        # Apply filters
        if selected_discipline != "All":
            df = df[df['discipline'] == selected_discipline]
        if selected_sub_discipline != "All":
            df = df[df['sub_discipline'] == selected_sub_discipline]
        
        st.dataframe(df, use_container_width=True)
        return df

    # CASE 2 → Use uploaded file from session state
    uploaded_tasks = SessionStateManager.get_template_data('tasks')
    if uploaded_tasks is not None:
        df = uploaded_tasks
        
        # Filters for uploaded data
        col_filter1, col_filter2 = st.columns(2)
        with col_filter1:
            disciplines = ["All"] + sorted(df.get('discipline', pd.Series()).dropna().unique().tolist())
            selected_discipline = st.selectbox("Filter by Discipline", disciplines, key="uploaded_disc_filter")
        
        with col_filter2:
            sub_disciplines = ["All"] + sorted(df.get('sub_discipline', pd.Series()).dropna().unique().tolist())
            selected_sub_discipline = st.selectbox("Filter by Sub-discipline", sub_disciplines, key="uploaded_sub_filter")
        
        # Apply filters
        if selected_discipline != "All":
            df = df[df['discipline'] == selected_discipline]
        if selected_sub_discipline != "All":
            df = df[df['sub_discipline'] == selected_sub_discipline]
        
        st.dataframe(df, use_container_width=True)
        return df

    return None
