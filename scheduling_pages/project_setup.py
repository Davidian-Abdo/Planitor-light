import streamlit as st
import pandas as pd
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.validation import ProjectValidator

def show():
    st.title("🏗 Project Setup")
    
    if not SessionStateManager.has_active_project():
        st.warning("Please create or select a project first")
        return
    
    active_project = SessionStateManager.get('active_project')
    projects = SessionStateManager.get('projects', {})
    project = projects.get(active_project, {})
    
    if not project:
        st.error("Project not found")
        return

    tab1, tab2, tab3= st.tabs([
        "📄 Basic Information",
        "🏢 Zones & Floors",
        "⚙ Advanced Settings" 
    ])

    # -----------------------------------------
    # TAB 1: BASIC PROJECT INFORMATION
    # -----------------------------------------
    with tab1:
        st.header("Basic Project Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            project_name = st.text_input(
                "Project Name", 
                value=project.get('basic_info', {}).get('project_name', active_project)
            )
            if project_name != active_project:
                if st.button("Update Project Name"):
                    # Handle project rename
                    projects[project_name] = projects.pop(active_project)
                    projects[project_name]['basic_info']['project_name'] = project_name
                    SessionStateManager.set('active_project', project_name)
                    st.success("Project name updated")
                    st.rerun()
        
        with col2:
            start_date = st.date_input(
                "Project Start Date", 
                value=project.get('basic_info', {}).get('start_date', pd.Timestamp.now().date())
            )
        
        client_name = st.text_input(
            "Client Name", 
            value=project.get('basic_info', {}).get('client_name', '')
        )
        
        description = st.text_area(
            "Description", 
            value=project.get('basic_info', {}).get('description', '')
        )
        
        if st.button("Save Basic Info", type="primary"):
            basic_info = {
            'project_name': project_name,
            'start_date': start_date,
            'client_name': client_name,
            'description': description
             }
  
            # Validate
            is_valid, message = ProjectValidator.validate_project_config(basic_info)
            if not is_valid:
               st.error(message)
            else:
                # Update entire basic_info dict at once
                ProjectManager.update_project_field(active_project, 'basic_info', basic_info)
                st.success("Basic information saved!")

    # -----------------------------------------
    # TAB 2: ZONES & FLOORS CONFIGURATION
    # -----------------------------------------
    with tab2:
        st.header("Zones & Floors Configuration")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("Add New Zone")
            zone_name = st.text_input("Zone Name", key="new_zone_name")
            max_floors = st.number_input("Max Floors", min_value=1, max_value=100, value=5, key="new_zone_floors")
            
            if st.button("Add Zone", key="add_zone_btn"):
                if zone_name:
                    zone_floors = project.get('zone_floors', {}).copy()
                    
                    # Validate using ProjectValidator
                    zone_floors[zone_name] = max_floors
                    is_valid, message = ProjectValidator.validate_zone_floors(zone_floors)
                    
                    if not is_valid:
                        st.error(message) 
                    elif zone_name in project.get('zone_floors', {}):
                        st.error(f"Zone '{zone_name}' already exists.")
                    else:
                        # Update using ProjectManager
                        ProjectManager.update_project_field(active_project, 'zone_floors', zone_floors)
                        st.success(f"Zone '{zone_name}' added with {max_floors} floors.")
                        st.rerun()
                else:
                    st.error("Zone name is required")
        
        with col2:
            st.subheader("Existing Zones")
            zone_floors = project.get('zone_floors', {})
            if zone_floors:
                zones_df = pd.DataFrame(
                    [(zone, floors) for zone, floors in zone_floors.items()],
                    columns=["Zone", "Max Floors"]
                )
                st.dataframe(zones_df, use_container_width=True)
                
                # Remove zone
                zone_to_remove = st.selectbox(
                    "Select zone to remove",
                    [""] + list(zone_floors.keys())
                )
                if st.button("Remove Zone", key="remove_zone_btn"):
                    if zone_to_remove:
                        zone_floors_copy = zone_floors.copy()
                        del zone_floors_copy[zone_to_remove]
                        ProjectManager.update_project_field(active_project, 'zone_floors', zone_floors_copy)
                        st.success(f"Zone '{zone_to_remove}' removed.")
                        st.rerun()
            else:
                st.info("No zones defined yet.")


    # TAB 3: ADVANCED SETTINGS
    with tab3:
        st.header("Advanced Settings")
        
        # Get current settings
        advanced_settings = project.get('advanced_settings', {})
        
        # Acceleration factor
        acceleration_factor = st.slider(
            "Acceleration Factor", 
            0.5, 3.0, 
            value=float(advanced_settings.get('acceleration_factor', 1.0)),
            step=0.1
        )
        
        # Shift configuration
        shift_type = st.radio(
            "Select Shifts",
            ["Day Only", "Day & Night"],
            index=0 if advanced_settings.get('shift_type', "Day Only") == "Day Only" else 1
        )
        
        # Work hours per day
        work_hours = st.number_input(
            "Work Hours Per Day",
            min_value=1,
            max_value=24,
            value=int(advanced_settings.get('work_hours_per_day', 8))
        )
        
        if st.button("Save Advanced Settings", type="primary"):
            new_settings = {
                'acceleration_factor': acceleration_factor,
                'shift_type': shift_type,
                'work_hours_per_day': work_hours
            }
            ProjectManager.update_project_field(active_project, 'advanced_settings', new_settings)
            st.success("Advanced settings saved!")
