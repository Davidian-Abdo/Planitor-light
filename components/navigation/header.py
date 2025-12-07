import streamlit as st
from components.navigation.project_selector import render_project_selector

def render_header():
    """Render header with project selector"""
    st.markdown(
        """
        <h1 style="margin-top:-30px; margin-bottom:10px;">
            🏗️ Construction Project Planner - Prototype
        </h1>
        <hr style="margin-bottom:20px;">
        """,
        unsafe_allow_html=True,
    )
    
    # Add project selector
    render_project_selector()