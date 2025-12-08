"""
Enhanced Project Setup with Calendar and Planning Configuration
Uses ProjectManager as single source of truth
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from utils.validation import ProjectValidator
from defaults.tasks import disciplines

def show():
    st.title("🏗️ Project Setup")
    
    # Initialize session state
    SessionStateManager.initialize()
    
    # Use ProjectManager as single source of truth
    project = ProjectManager.get_or_create_active_project()
    active_project = project['basic_info']['project_name']
    
    if not project:
        st.error("Failed to load project structure")
        return
    
    # Define tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📄 Basic Information",
        "🏢 Zones & Floors", 
        "📅 Calendar Settings",
        "⚙ Planning Parameters",
        "🎯 Advanced Settings"
    ])
    
    # -----------------------------------------
    # TAB 1: BASIC PROJECT INFORMATION
    # -----------------------------------------
    with tab1:
        render_basic_info_tab(project, active_project)
    
    # -----------------------------------------
    # TAB 2: ZONES & FLOORS CONFIGURATION
    # -----------------------------------------
    with tab2:
        render_zones_floors_tab(project, active_project)
    
    # -----------------------------------------
    # TAB 3: CALENDAR SETTINGS
    # -----------------------------------------
    with tab3:
        render_calendar_settings_tab(project, active_project)
    
    # -----------------------------------------
    # TAB 4: PLANNING PARAMETERS
    # -----------------------------------------
    with tab4:
        render_planning_parameters_tab(project, active_project)
    
    # -----------------------------------------
    # TAB 5: ADVANCED SETTINGS
    # -----------------------------------------
    with tab5:
        render_advanced_settings_tab(project, active_project)
    
    # -----------------------------------------
    # Configuration Summary
    # -----------------------------------------
    st.markdown("---")
    render_configuration_summary(project)

def render_basic_info_tab(project: dict, active_project: str):
    """Render basic project information tab"""
    st.header("Basic Project Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        project_name = st.text_input(
            "Project Name", 
            value=project.get('basic_info', {}).get('project_name', active_project),
            help="Enter the name of your construction project"
        )
        
        if project_name != active_project:
            if st.button("Update Project Name", use_container_width=True):
                # Handle project rename
                projects = SessionStateManager.get('projects', {})
                if project_name in projects:
                    st.error(f"Project '{project_name}' already exists")
                else:
                    # Get current project data
                    current_project = ProjectManager.get_project(active_project)
                    if current_project:
                        current_project['basic_info']['project_name'] = project_name
                        # Save with new name
                        ProjectManager.save_project(project_name, current_project)
                        # Remove old project
                        projects = SessionStateManager.get('projects', {})
                        if active_project in projects:
                            del projects[active_project]
                            SessionStateManager.set('projects', projects)
                        
                        SessionStateManager.set('active_project', project_name)
                        st.success("Project name updated")
                        st.rerun()
    
    with col2:
        start_date_str = project.get('basic_info', {}).get('start_date')
        if start_date_str:
            try:
                start_date = pd.to_datetime(start_date_str).date()
            except:
                start_date = datetime.now().date()
        else:
            start_date = datetime.now().date()
        
        start_date = st.date_input(
            "Project Start Date", 
            value=start_date,
            help="Select the project start date"
        )
    
    client_name = st.text_input(
        "Client Name", 
        value=project.get('basic_info', {}).get('client_name', ''),
        help="Enter the client's name"
    )
    
    description = st.text_area(
        "Description", 
        value=project.get('basic_info', {}).get('description', ''),
        help="Enter a description of the project",
        height=100
    )
    
    # Save button
    if st.button("💾 Save Basic Info", type="primary", use_container_width=True):
        basic_info = {
            'project_name': project_name,
            'start_date': start_date.isoformat(),
            'client_name': client_name,
            'description': description
        }
        
        # Validate
        is_valid, message = ProjectValidator.validate_project_config(basic_info)
        if not is_valid:
            st.error(message)
        else:
            # Update project using ProjectManager
            project['basic_info'] = basic_info
            ProjectManager.save_project(project_name, project)
            st.success("✅ Basic information saved!")
            st.rerun()

def render_zones_floors_tab(project: dict, active_project: str):
    """Render zones and floors configuration tab"""
    st.header("Zones & Floors Configuration")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Add New Zone")
        
        zone_name = st.text_input(
            "Zone Name", 
            key="new_zone_name",
            help="Enter a unique name for the zone (e.g., 'ZoneA', 'Building1')"
        )
        
        max_floors = st.number_input(
            "Max Floors", 
            min_value=0, 
            max_value=100, 
            value=5, 
            key="new_zone_floors",
            help="Maximum number of floors for this zone (0 = ground floor only)"
        )
        
        if st.button("➕ Add Zone", key="add_zone_btn", use_container_width=True):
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
                    project['zone_floors'] = zone_floors
                    ProjectManager.save_project(active_project, project)
                    st.success(f"✅ Zone '{zone_name}' added with {max_floors} floors.")
                    st.rerun()
            else:
                st.error("Zone name is required")
    
    with col2:
        st.subheader("Existing Zones")
        zone_floors = project.get('zone_floors', {})
        
        if zone_floors:
            # Display zones in a nice format
            for zone, floors in zone_floors.items():
                col_zone1, col_zone2, col_zone3 = st.columns([3, 2, 1])
                with col_zone1:
                    st.write(f"**{zone}**")
                with col_zone2:
                    st.write(f"{floors} floors")
                with col_zone3:
                    if st.button("🗑️", key=f"remove_{zone}"):
                        zone_floors_copy = zone_floors.copy()
                        del zone_floors_copy[zone]
                        project['zone_floors'] = zone_floors_copy
                        ProjectManager.save_project(active_project, project)
                        st.success(f"Zone '{zone}' removed.")
                        st.rerun()
            
            # Statistics
            st.metric("Total Zones", len(zone_floors))
            st.metric("Total Floors", sum(zone_floors.values()))
        else:
            st.info("No zones defined yet.")

def render_calendar_settings_tab(project: dict, active_project: str):
    """Render calendar configuration tab"""
    st.header("📅 Calendar Configuration")
    
    # Get current calendar settings
    calendar_settings = project.get('calendar_settings', {})
    
    # Work week selection
    st.subheader("Work Week Configuration")
    st.caption("Select which days are considered work days")
    
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    default_workweek = calendar_settings.get('workweek', [0, 1, 2, 3, 4, 5])  # Mon-Sat by default
    
    selected_days = st.multiselect(
        "Work Days",
        weekdays,
        default=[weekdays[i] for i in default_workweek if i < len(weekdays)],
        help="Select days when work can be scheduled"
    )
    
    # Convert to numeric representation (0=Monday)
    workweek_numeric = [weekdays.index(day) for day in selected_days]
    
    # Work hours per day
    work_hours = st.number_input(
        "Work Hours Per Day",
        min_value=1,
        max_value=24,
        value=int(calendar_settings.get('work_hours_per_day', 8)),
        help="Standard work hours per day"
    )
    
    # Holidays configuration
    st.subheader("Holidays & Non-Working Days")
    
    col_hol1, col_hol2 = st.columns([2, 1])
    
    with col_hol1:
        # Manual holiday entry
        holidays = calendar_settings.get('holidays', [])
        holiday_text = "\n".join(holidays) if holidays else ""
        
        holiday_input = st.text_area(
            "Enter holiday dates (YYYY-MM-DD format, one per line)",
            value=holiday_text,
            height=150,
            help="Add dates when no work should be scheduled"
        )
        
        # Parse and validate holidays
        new_holidays = []
        if holiday_input:
            for line in holiday_input.strip().split('\n'):
                line = line.strip()
                if line:
                    try:
                        # Validate date format
                        pd.to_datetime(line)
                        new_holidays.append(line)
                    except:
                        st.warning(f"Invalid date format: {line}")
    
    with col_hol2:
        # Preset holidays
        st.write("**Quick Add:**")
        
        if st.button("Today", key="holiday_today"):
            today = datetime.now().strftime("%Y-%m-%d")
            if today not in new_holidays:
                new_holidays.append(today)
                st.rerun()
        
        if st.button("Next Monday", key="holiday_monday"):
            today = datetime.now()
            days_ahead = (7 - today.weekday()) % 7  # 0 if today is Monday
            next_monday = (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
            if next_monday not in new_holidays:
                new_holidays.append(next_monday)
                st.rerun()
        
        # Display holiday count
        st.metric("Holidays", len(new_holidays))
    
    # Shift hours configuration
    st.subheader("Shift Hours (Optional)")
    
    shift_hours = calendar_settings.get('shift_hours', {})
    
    col_shift1, col_shift2 = st.columns(2)
    
    with col_shift1:
        day_shift_start = st.time_input(
            "Day Shift Start",
            value=datetime.strptime(shift_hours.get('day_start', '08:00'), '%H:%M').time()
        )
        
        day_shift_end = st.time_input(
            "Day Shift End", 
            value=datetime.strptime(shift_hours.get('day_end', '17:00'), '%H:%M').time()
        )
    
    with col_shift2:
        night_shift_start = st.time_input(
            "Night Shift Start",
            value=datetime.strptime(shift_hours.get('night_start', '20:00'), '%H:%M').time()
        )
        
        night_shift_end = st.time_input(
            "Night Shift End",
            value=datetime.strptime(shift_hours.get('night_end', '05:00'), '%H:%M').time()
        )
    
    # Save button
    if st.button("💾 Save Calendar Settings", type="primary", use_container_width=True):
        new_calendar_settings = {
            'workweek': workweek_numeric,
            'holidays': new_holidays,
            'work_hours_per_day': work_hours,
            'shift_hours': {
                'day_start': day_shift_start.strftime('%H:%M'),
                'day_end': day_shift_end.strftime('%H:%M'),
                'night_start': night_shift_start.strftime('%H:%M'),
                'night_end': night_shift_end.strftime('%H:%M')
            }
        }
        
        project['calendar_settings'] = new_calendar_settings
        ProjectManager.save_project(active_project, project)
        st.success("✅ Calendar settings saved!")
        st.rerun()

def render_planning_parameters_tab(project: dict, active_project: str):
    """Render planning parameters configuration tab"""
    st.header("⚙ Planning Parameters")
    st.caption("Configure acceleration factors, shift multipliers, and resource limits")
    
    # Get current planning parameters
    planning_params = project.get('planning_parameters', {})
    
    # Acceleration factors by discipline
    st.subheader("Acceleration Factors by Discipline")
    st.caption("Productivity multipliers for different disciplines")
    
    # Get disciplines from default acceleration config
    acceleration_factors = planning_params.get('acceleration_factors', {})
    
    for discipline in disciplines:

        
        col_acc1, col_acc2 = st.columns([3, 2])
        with col_acc1:
            st.write(f"**{discipline}**")
            st.caption(f"Default: 1")
        with col_acc2:
            current_factor = acceleration_factors.get(discipline, 1)
            factor = st.number_input(
                f"Factor",
                min_value=0.5,
                max_value=3.0,
                value=float(current_factor),
                step=0.1,
                key=f"accel_{discipline}",
                label_visibility="collapsed"
            )
            acceleration_factors[discipline] = factor
    
    # Add custom discipline
    st.write("**Add Custom Discipline:**")
    col_cust1, col_cust2, col_cust3 = st.columns([2, 2, 1])
    with col_cust1:
        custom_discipline = st.text_input("Discipline Name", key="custom_disc")
    with col_cust2:
        custom_factor = st.number_input("Factor", min_value=0.5, max_value=3.0, value=1.0, step=0.1, key="custom_factor")
    with col_cust3:
        if st.button("Add", key="add_custom_disc") and custom_discipline:
            acceleration_factors[custom_discipline] = custom_factor
            st.rerun()
    

    
    # Resource limits
    st.subheader("Resource Allocation Limits")
    
    resource_limits = planning_params.get('resource_limits', {})
    
    col_res1, col_res2 = st.columns(2)
    
    with col_res1:
        max_crews_per_task = st.number_input(
            "Max Crews per Task",
            min_value=1,
            max_value=100,
            value=int(resource_limits.get('max_crews_per_task', 25)),
            help="Maximum number of crews that can work on a single task"
        )
        
        max_equipment_per_task = st.number_input(
            "Max Equipment per Task",
            min_value=1,
            max_value=50,
            value=int(resource_limits.get('max_equipment_per_task', 10)),
            help="Maximum equipment units per task"
        )
    
    with col_res2:
        max_concurrent_tasks = st.number_input(
            "Max Concurrent Tasks",
            min_value=1,
            max_value=200,
            value=int(resource_limits.get('max_concurrent_tasks', 50)),
            help="Maximum number of tasks that can run simultaneously"
        )
        
        resource_buffer = st.slider(
            "Resource Buffer (%)",
            min_value=0,
            max_value=100,
            value=int(resource_limits.get('resource_buffer', 10)),
            help="Extra capacity buffer for resource allocation"
        )
    
    # Quality gate settings
    st.subheader("Quality Gate Requirements")
    
    quality_gates = planning_params.get('quality_gates', {})
    
    quality_enabled = st.checkbox(
        "Enable Quality Gates",
        value=quality_gates.get('enabled', True),
        help="Require quality inspections between tasks"
    )
    
    if quality_enabled:
        min_inspection_time = st.number_input(
            "Minimum Inspection Time (days)",
            min_value=0,
            max_value=14,
            value=int(quality_gates.get('min_inspection_time', 1)),
            help="Minimum time required for quality inspection"
        )
        
        inspection_delay = st.number_input(
            "Delay After Inspection (days)",
            min_value=0,
            max_value=30,
            value=int(quality_gates.get('inspection_delay', 0)),
            help="Delay before next task can start after inspection"
        )
    
    
    # Save button
    if st.button("💾 Save Planning Parameters", type="primary", use_container_width=True):
        new_planning_params = {
            'acceleratio_factor': acceleration_factors,
            
            'resource_limits': {
                'max_crews_per_task': max_crews_per_task,
                'max_equipment_per_task': max_equipment_per_task,
                'max_concurrent_tasks': max_concurrent_tasks,
                'resource_buffer': resource_buffer
            },
            'quality_gates': {
                'enabled': quality_enabled,
                'min_inspection_time': min_inspection_time if quality_enabled else 0,
                'inspection_delay': inspection_delay if quality_enabled else 0
            }
        }
        
        project['planning_parameters'] = new_planning_params
        ProjectManager.save_project(active_project, project)
        st.success("✅ Planning parameters saved!")
        st.rerun()

def render_advanced_settings_tab(project: dict, active_project: str):
    """Render advanced settings tab"""
    st.header("🎯 Advanced Settings")
    
    # Get current advanced settings
    advanced_settings = project.get('advanced_settings', {})
    
    
    # Shift type
    shift_type = st.radio(
        "Shift Configuration",
        ["Day Only", "Day & Night", "Three Shifts"],
        index=["Day Only", "Day & Night", "Three Shifts"].index(
            advanced_settings.get('shift_type', "Day Only")
        ),
        help="Select the shift pattern for the project"
    )
    
    # Shift multipliers
    st.subheader("Shift Multipliers")
    st.caption("Productivity multipliers for different shift types")
    
    shift_multipliers = advanced_settings.get('shift_multipliers', {})
    
    col_shift1, col_shift2, col_shift3 = st.columns(3)
    
    with col_shift1:
        day_shift_mult = st.number_input(
            "Day Only Multiplier",
            min_value=0.5,
            max_value=2.0,
            value=float(shift_multipliers.get('Day Only', 1.0)),
            step=0.1,
            help="Productivity during day shifts"
        )
    
    with col_shift2:
        night_shift_mult = st.number_input(
            "Day & Naytt Multiplier",
            min_value=0.5,
            max_value=2.0,
            value=float(shift_multipliers.get('Day & Night', 1.8)),
            step=0.1,
            help="Productivity during night shifts"
        )
    
    with col_shift3:
        overtime_mult = st.number_input(
            "Three Shifts Multiplier",
            min_value=1.0,
            max_value=3.0,
            value=float(shift_multipliers.get('Three Shifts', 2.65)),
            step=0.1,
            help="Productivity during overtime"
        )
    


    # Weather consideration
    weather_consideration = st.checkbox(
        "Consider Weather Delays",
        value=advanced_settings.get('weather_consideration', True),
        help="Account for potential weather-related delays"
    )
    
    # Risk buffer
    risk_buffer_days = st.number_input(
        "Risk Buffer (days)",
        min_value=0,
        max_value=30,
        value=int(advanced_settings.get('risk_buffer_days', 5)),
        help="Additional days added as contingency"
    )

    
    # Save button
    if st.button("💾 Save Advanced Settings", type="primary", use_container_width=True):
        new_settings = {
            'shift_type': shift_type,
            'shift_multipliers': {
                'day': day_shift_mult,
                'night': night_shift_mult,
                'overtime': overtime_mult
            },
            'weather_consideration': weather_consideration,
            'risk_buffer_days': risk_buffer_days,
        }
        project['advanced_settings'] = new_settings
        ProjectManager.save_project(active_project, project)
        st.success("✅ Advanced settings saved!")
        st.rerun()

def render_configuration_summary(project: dict):
    """Render project configuration summary"""
    st.subheader("📋 Configuration Summary")
    
    # Get statistics
    stats = ProjectManager.get_project_statistics(project['basic_info']['project_name'])
    if not stats:
        return
    
    # Display in columns
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Zones", stats['zone_count'])
        st.metric("Total Floors", stats['total_floors'])
    
    with col2:
        st.metric("Work Days/Week", stats['work_days_per_week'])
        st.metric("Holidays", stats['holidays_count'])
    
    with col3:
        st.metric("Acceleration Factors", stats['avg_acceleration_factor'])
        st.metric("Resource Buffer", f"{stats['resource_buffer']}%")
    
    with col4:
        st.metric("Configured Disciplines", stats['disciplines_configured'])
        st.metric("Zone Groups", stats['total_zone_groups'])
    
    # Project readiness check
    st.markdown("---")
    st.subheader("🔍 Project Readiness Check")
    
    validation = SessionStateManager.validate_project_readiness(project['basic_info']['project_name'])
    
    if validation['is_ready']:
        st.success("✅ Project is ready for scheduling!")
    else:
        st.warning("⚠️ Project needs configuration before scheduling")
        
        with st.expander("View details"):
            for message in validation['messages']:
                st.write(message)
            
            if validation['missing']:
                st.write("**Missing items:**")
                for item in validation['missing']:
                    st.write(f"- {item}")
