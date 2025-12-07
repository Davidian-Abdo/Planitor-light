import streamlit as st
from services.session_state_manager import SessionStateManager
from components.navigation.project_selector import render_simple_project_selector

def render_sidebar():
    """
    Enhanced sidebar with proper session state validation
    """
    st.sidebar.title("🏗️ Planitor Prototype")
    
    # Project selector in sidebar - USING THE SIMPLE VERSION WITH SINGLE CREATION FORM
    st.sidebar.markdown("---")
    st.sidebar.subheader("📁 Project")
    render_simple_project_selector()
    
    # Define valid options
    main_sections = ["📅 Scheduling", "📊 Monitoring"]
    
    # Ensure session state has a valid value
    current_section = SessionStateManager.get("navigation_section")
    if current_section not in main_sections:
        SessionStateManager.set("navigation_section", main_sections[0])
    
    # Section selection
    section = st.sidebar.radio(
        "Application Section",
        main_sections,
        key="navigation_section_radio"
    )
    
    # Update session state
    if section != SessionStateManager.get("navigation_section"):
        SessionStateManager.set("navigation_section", section)
    
    # Scheduling pages
    if section == "📅 Scheduling":
        scheduling_pages = [
            "📂 Template Manager",
            "⚙️ Project Setup",
            "📅 Generate Schedule"
        ]
        
        # Ensure current page is valid
        current_page = SessionStateManager.get("current_page", "project_setup")
        page_mapping = {
            "📂 Template Manager": "template_manager",
            "⚙️ Project Setup": "project_setup", 
            "📅 Generate Schedule": "generate_schedule"
        }
        
        # Set default if current page not in scheduling pages
        if current_page not in page_mapping.values():
            SessionStateManager.set("current_page", "project_setup")
            
        page = st.sidebar.radio(
            "Scheduling Pages",
            scheduling_pages,
            key="scheduling_nav_radio"
        )
        
        # Update page in session state
        if page_mapping[page] != current_page:
            SessionStateManager.set("current_page", page_mapping[page])
            return page_mapping[page]
        
    # Monitoring pages  
    else:
        monitoring_pages = [
            "📈 Progress Monitoring",
            "📊 Performance Dashboard"
        ]
        
        page_mapping = {
            "📈 Progress Monitoring": "progress_monitoring",
            "📊 Performance Dashboard": "performance_dashboard"
        }
        
        # Set default monitoring page
        current_page = SessionStateManager.get("current_page")
        if current_page not in page_mapping.values():
            SessionStateManager.set("current_page", "progress_monitoring")
            
        page = st.sidebar.radio(
            "Monitoring Pages",
            monitoring_pages,
            key="monitoring_nav_radio"
        )
        
        # Update page in session state
        if page_mapping[page] != current_page:
            SessionStateManager.set("current_page", page_mapping[page])
            return page_mapping[page]
    
    return SessionStateManager.get("current_page")
