"""
Project selector component using services
"""
import streamlit as st
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager

def render_project_selector():
    """Render project selector in header - SIMPLIFIED VERSION"""
    st.markdown("---")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Get projects using SessionStateManager
        projects = SessionStateManager.get_projects()
        project_names = list(projects.keys())
        current_project = SessionStateManager.get('active_project')
        
        if project_names:
            selected = st.selectbox(
                "Select Project",
                project_names,
                index=project_names.index(current_project) if current_project in project_names else 0,
                key="project_selector_header"
            )
            if selected != current_project:
                SessionStateManager.set('active_project', selected)
                st.rerun()
        else:
            st.info("No projects created yet")
    
    with col2:
        # Only show duplicate button if there's a project
        if current_project and current_project in projects:
            if st.button("⎘ Duplicate", use_container_width=True, key="duplicate_project_btn"):
                with st.expander("Duplicate Project", expanded=True):
                    new_name = st.text_input("New Project Name", 
                                           value=f"{current_project}_copy",
                                           key="duplicate_name_input")
                    
                    if st.button("Duplicate", key="confirm_duplicate"):
                        success, message = ProjectManager.duplicate_project(current_project, new_name)
                        if success:
                            st.success(message)
                            # Set the new project as active
                            SessionStateManager.set('active_project', new_name)
                            st.rerun()
                        else:
                            st.error(message)

def render_simple_project_selector():
    """Simplified project selector for sidebar with SINGLE creation form"""
    projects = SessionStateManager.get_projects()
    current_project = SessionStateManager.get('active_project')
    
    if projects:
        # Project selection dropdown
        project_names = list(projects.keys())
        selected = st.selectbox(
            "Project",
            project_names,
            index=project_names.index(current_project) if current_project in project_names else 0,
            key="project_selector_sidebar"
        )
        
        if selected != current_project:
            SessionStateManager.set('active_project', selected)
            st.rerun()
        
        # Quick actions expander
        with st.expander("Project Actions", expanded=False):
            # Create new project
            st.subheader("Create New Project")
            new_name = st.text_input("New Project Name", key="quick_new_project_name")
            if st.button("Create", key="quick_create_project"):
                if new_name:
                    success = SessionStateManager.create_project(new_name)
                    if success:
                        st.success(f"Project '{new_name}' created")
                        # Redirect to project setup after creation
                        SessionStateManager.set('current_page', "project_setup")
                        st.rerun()
                    else:
                        st.error("Project name already exists or is invalid")
                else:
                    st.error("Please enter a project name")
            
            st.markdown("---")
            
            # Duplicate current project
            st.subheader("Duplicate Current Project")
            dup_name = st.text_input("Duplicate as", 
                                   value=f"{selected}_copy", 
                                   key="quick_duplicate_name")
            if st.button("Duplicate", key="quick_duplicate_project"):
                if dup_name:
                    success, message = ProjectManager.duplicate_project(selected, dup_name)
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please enter a name for the duplicate")
    else:
        # No projects yet - show creation form only
        st.info("No projects yet. Create your first project:")
        
        col1, col2 = st.columns([2, 1])
        with col1:
            new_name = st.text_input("Project Name", key="first_project_name")
        with col2:
            if st.button("Create", key="create_first_project"):
                if new_name:
                    success = SessionStateManager.create_project(new_name)
                    if success:
                        st.success(f"Project '{new_name}' created")
                        # Redirect to project setup after creation
                        SessionStateManager.set('current_page', "project_setup")
                        st.rerun()
                    else:
                        st.error("Invalid project name")
                else:
                    st.error("Please enter a project name")