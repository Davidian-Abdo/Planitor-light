"""
Enhanced Project Setup with Calendar and Planning Configuration
Uses ProjectManager as single source of truth
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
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
            if st.button("Update Project Name", width='stretch'):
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
    if st.button("💾 Save Basic Info", type="primary", width='stretch'):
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
    """Render zones and floors configuration tab with discipline exclusions"""
    st.header("Zones & Floors Configuration")
    
    # Get or initialize zone discipline exclusions
    zone_discipline_exclusions = project.get('zone_discipline_exclusions', {})
    
    # Main layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # --- Section 1: Add New Zone ---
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
        
        add_zone_col1, add_zone_col2 = st.columns([2, 1])
        with add_zone_col1:
            if st.button("➕ Add Zone", key="add_zone_btn", width='stretch'):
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
                        
                        # Initialize empty exclusions for new zone
                        if zone_name not in zone_discipline_exclusions:
                            zone_discipline_exclusions[zone_name] = []
                            project['zone_discipline_exclusions'] = zone_discipline_exclusions
                        
                        ProjectManager.save_project(active_project, project)
                        st.success(f"✅ Zone '{zone_name}' added with {max_floors} floors.")
                        st.rerun()
                else:
                    st.error("Zone name is required")
        
        # --- Section 2: Zone Discipline Exclusions ---
        st.markdown("---")
        st.subheader("🔧 Zone Discipline Exclusions")
        st.caption("Exclude specific disciplines from certain zones")
        
        zone_floors = project.get('zone_floors', {})
        if zone_floors:
            selected_zone = st.selectbox(
                "Select Zone to Configure",
                list(zone_floors.keys()),
                key="exclusion_zone_select",
                help="Select a zone to configure discipline exclusions"
            )
            
            if selected_zone:
                # Get current exclusions for this zone
                current_exclusions = zone_discipline_exclusions.get(selected_zone, [])
                
                # Allow user to select disciplines to exclude
                available_disciplines = list(disciplines.keys()) if isinstance(disciplines, dict) else disciplines
                
                selected_exclusions = st.multiselect(
                    f"Exclude Disciplines from {selected_zone}",
                    options=available_disciplines,
                    default=current_exclusions,
                    key=f"exclusions_{selected_zone}",
                    help=f"Selected disciplines will NOT be scheduled in {selected_zone}"
                )
                
                # Save exclusions button
                if st.button("💾 Save Exclusions", key=f"save_exclusions_{selected_zone}", width='stretch'):
                    # Update exclusions
                    zone_discipline_exclusions[selected_zone] = selected_exclusions
                    project['zone_discipline_exclusions'] = zone_discipline_exclusions
                    
                    # Save project
                    ProjectManager.save_project(active_project, project)
                    st.success(f"✅ Exclusions saved for {selected_zone}")
                    
                    # Show summary
                    if selected_exclusions:
                        st.info(f"**Excluded disciplines in {selected_zone}:** {', '.join(selected_exclusions)}")
                    else:
                        st.info(f"No disciplines excluded from {selected_zone}")
                    
                    st.rerun()
        else:
            st.info("Add zones first to configure discipline exclusions")
    
    with col2:
        # --- Section 3: Existing Zones ---
        st.subheader("Existing Zones")
        zone_floors = project.get('zone_floors', {})
        
        if zone_floors:
            # Display zones in a nice format
            for zone, floors in zone_floors.items():
                col_zone1, col_zone2, col_zone3 = st.columns([3, 2, 1])
                with col_zone1:
                    # Show exclusions badge
                    excluded_count = len(zone_discipline_exclusions.get(zone, []))
                    if excluded_count > 0:
                        st.write(f"**{zone}** 🔴 ({excluded_count} excl.)")
                    else:
                        st.write(f"**{zone}**")
                with col_zone2:
                    st.write(f"{floors} floors")
                with col_zone3:
                    if st.button("🗑️", key=f"remove_{zone}"):
                        zone_floors_copy = zone_floors.copy()
                        del zone_floors_copy[zone]
                        project['zone_floors'] = zone_floors_copy
                        
                        # Also remove exclusions for this zone
                        if zone in zone_discipline_exclusions:
                            del zone_discipline_exclusions[zone]
                            project['zone_discipline_exclusions'] = zone_discipline_exclusions
                        
                        ProjectManager.save_project(active_project, project)
                        st.success(f"Zone '{zone}' removed.")
                        st.rerun()
            
            # Statistics
            st.markdown("---")
            total_exclusions = sum(len(excl) for excl in zone_discipline_exclusions.values())
            st.metric("Total Zones", len(zone_floors))
            st.metric("Total Floors", sum(zone_floors.values()))
            st.metric("Total Exclusions", total_exclusions)
            
            # Show exclusions summary
            if zone_discipline_exclusions:
                with st.expander("📋 Exclusions Summary", expanded=False):
                    for zone, excl_list in zone_discipline_exclusions.items():
                        if excl_list:
                            st.write(f"**{zone}:** {', '.join(excl_list)}")
        else:
            st.info("No zones defined yet.")
            
            # Add sample zones button
            if st.button("➕ Add Sample Zones", key="add_sample_zones", width='stretch'):
                sample_zones = {
                    "ZoneA": 5,
                    "ZoneB": 3,
                    "ZoneC": 4
                }
                project['zone_floors'] = sample_zones
                
                # Initialize empty exclusions for sample zones
                project['zone_discipline_exclusions'] = {
                    "ZoneA": ["Terrassement", "Fondations"],
                    "ZoneB": [],
                    "ZoneC": ["Peinture", "Finitions"]
                }
                
                ProjectManager.save_project(active_project, project)
                st.success("✅ Sample zones added with example exclusions")
                st.rerun()

def render_calendar_settings_tab(project: dict, active_project: str):
    """Render calendar configuration tab with a more professional UI."""
    st.header("📅 Calendar Configuration")

    # Current settings or defaults
    calendar_settings = project.get('calendar_settings') or ProjectManager.get_default_calendar_settings()
    default_calendar = ProjectManager.get_default_calendar_settings()

    st.markdown("Configure the working calendar used by the scheduler (workdays, holidays, shifts).")

    # -----------------------------
    # 1. Global mode: default vs custom
    # -----------------------------
    use_default = st.checkbox(
        "Use default calendar (Mon–Sat, 8h/day, no holidays)",
        value=(calendar_settings == default_calendar),
        help="Uncheck to customize workweek, holidays and shifts."
    )

    if use_default:
        # Show read‑only summary
        with st.expander("Default Calendar Details", expanded=True):
            st.write("**Work Days:** Monday to Saturday")
            st.write("**Work Hours/Day:** 8")
            st.write("**Holidays:** None")
            st.write("**Shift Hours:** 08:00–17:00 (day), 20:00–05:00 (night)")

        if st.button("💾 Save Default Calendar", type="primary", width='stretch'):
            project['calendar_settings'] = default_calendar
            ProjectManager.save_project(active_project, project)
            st.success("✅ Default calendar applied.")
            st.rerun()
        return

    # -----------------------------
    # 2. Workweek & hours
    # -----------------------------
    st.subheader("Work Week & Hours")

    col_week1, col_week2 = st.columns([2, 1])

    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    current_workweek = calendar_settings.get('workweek', default_calendar['workweek'])
    current_days = [weekdays[i] for i in current_workweek if 0 <= i < len(weekdays)]

    with col_week1:
        selected_days = st.multiselect(
            "Work Days",
            weekdays,
            default=current_days,
            help="Days when work can be scheduled."
        )
        workweek_numeric = [weekdays.index(d) for d in selected_days]

    with col_week2:
        work_hours = st.number_input(
            "Work Hours per Day",
            min_value=1,
            max_value=24,
            value=int(calendar_settings.get('work_hours_per_day', 8)),
            help="Standard productive hours per workday."
        )

    if not workweek_numeric:
        st.warning("At least one workday must be selected.")

    # -----------------------------
    # 3. Holidays management
    # -----------------------------
    st.subheader("Holidays & Non‑Working Days")

    holidays = calendar_settings.get('holidays', [])
    holidays = [str(h) for h in holidays]

    col_h1, col_h2 = st.columns([2, 1])

    with col_h1:
        st.caption("Add or remove specific non‑working dates.")
        new_holiday = st.date_input(
            "Add Holiday",
            value=None,
            key="calendar_add_holiday",
            help="Select a date and click 'Add' to include it as a holiday."
        )
        add_col1, add_col2 = st.columns([1, 1])
        with add_col1:
            if st.button("➕ Add Holiday", key="btn_add_holiday", width='stretch'):
                if new_holiday:
                    date_str = new_holiday.isoformat()
                    if date_str not in holidays:
                        holidays.append(date_str)
                        st.success(f"Added holiday: {date_str}")
                    else:
                        st.info(f"{date_str} is already in the holiday list.")
                else:
                    st.warning("Select a date first.")

        with add_col2:
            if st.button("🗑️ Clear All Holidays", key="btn_clear_holidays", width='stretch'):
                holidays = []
                st.success("All holidays cleared.")

    with col_h2:
        st.caption("Quick add common dates:")
        today = datetime.now().date()
        if st.button("Today", key="holiday_today_btn", width='stretch'):
            d = today.isoformat()
            if d not in holidays:
                holidays.append(d)
                st.success(f"Added holiday: {d}")
        next_monday = today + timedelta(days=(7 - today.weekday()) % 7)
        if st.button("Next Monday", key="holiday_next_monday_btn", width='stretch'):
            d = next_monday.isoformat()
            if d not in holidays:
                holidays.append(d)
                st.success(f"Added holiday: {d}")

    # Show holidays table
    if holidays:
        st.markdown("**Configured Holidays:**")
        hol_df = pd.DataFrame({"Date": holidays}).sort_values("Date")
        st.dataframe(hol_df, width='stretch', height=200)
        # Optional: allow removal per row
        with st.expander("Remove Individual Holidays"):
            for d in holidays.copy():
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.write(d)
                with c2:
                    if st.button("Remove", key=f"remove_holiday_{d}"):
                        holidays.remove(d)
                        st.experimental_rerun()
    else:
        st.info("No holidays configured.")

    st.subheader("Holiday Periods (Date Ranges)")

    holiday_periods = project.get('calendar_settings', {}).get('holiday_periods', [])
    # Normalize to list of dicts: [{'start': 'YYYY-MM-DD', 'end': 'YYYY-MM-DD'}, ...]

    col_hp1, col_hp2, col_hp3 = st.columns([2, 2, 1])
    with col_hp1:
        hp_start = st.date_input("Holiday Start", key="hp_start")
    with col_hp2:
        hp_end = st.date_input("Holiday End", key="hp_end")
    with col_hp3:
        if st.button("➕ Add Holiday Period", key="add_holiday_period", width='stretch'):
            if hp_start and hp_end and hp_end >= hp_start:
                holiday_periods.append({
                    "start": hp_start.isoformat(),
                    "end": hp_end.isoformat()
                })
                st.success(f"Added holiday period: {hp_start} → {hp_end}")
            else:
                st.error("End date must be on or after start date.")

    # Show existing periods
    if holiday_periods:
        with st.expander("Configured Holiday Periods"):
            for i, p in enumerate(holiday_periods):
                c1, c2, c3 = st.columns([3, 3, 1])
                with c1:
                    st.write(p["start"])
                with c2:
                    st.write(p["end"])
                with c3:
                    if st.button("Remove", key=f"remove_hp_{i}"):
                        holiday_periods.pop(i)
                        st.rerun()

    # -----------------------------
    # 4. Shift configuration (optional)
    # -----------------------------
    st.subheader("Shift Configuration (Optional)")

    enable_shifts = st.checkbox(
        "Enable detailed shift hours",
        value=True,
        help="If disabled, only work hours per day are used."
    )

    shift_hours = calendar_settings.get('shift_hours', default_calendar['shift_hours'])

    if enable_shifts:
        col_s1, col_s2 = st.columns(2)
        with col_s1:
            day_shift_start = st.time_input(
                "Day Shift Start",
                value=datetime.strptime(shift_hours.get('day_start', '08:00'), '%H:%M').time()
            )
            day_shift_end = st.time_input(
                "Day Shift End",
                value=datetime.strptime(shift_hours.get('day_end', '17:00'), '%H:%M').time()
            )
        with col_s2:
            night_shift_start = st.time_input(
                "Night Shift Start",
                value=datetime.strptime(shift_hours.get('night_start', '20:00'), '%H:%M').time()
            )
            night_shift_end = st.time_input(
                "Night Shift End",
                value=datetime.strptime(shift_hours.get('night_end', '05:00'), '%H:%M').time()
            )
        new_shift_hours = {
            'day_start': day_shift_start.strftime('%H:%M'),
            'day_end': day_shift_end.strftime('%H:%M'),
            'night_start': night_shift_start.strftime('%H:%M'),
            'night_end': night_shift_end.strftime('%H:%M')
        }
    else:
        new_shift_hours = shift_hours  # keep existing but not edited

    # -----------------------------
    # 5. Save
    # -----------------------------
    st.markdown("---")
    if st.button("💾 Save Calendar Settings", type="primary", width='stretch'):
        if not workweek_numeric:
            st.error("Cannot save: at least one workday must be selected.")
            return

        new_calendar_settings = {
            'workweek': workweek_numeric,
            'holidays': sorted(set(holidays)),
            'holiday_periods': holiday_periods,
            'work_hours_per_day': work_hours,
            'shift_hours': new_shift_hours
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
            # FIX: Handle both old (float) and new (dict) schemas
            current_factor_entry = acceleration_factors.get(discipline, {})
            
            # Extract factor value
            if isinstance(current_factor_entry, dict):
                current_factor = current_factor_entry.get('factor', 1.0)
            else:
                # Handle legacy format where it was a float directly
                try:
                    current_factor = float(current_factor_entry)
                except (TypeError, ValueError):
                    current_factor = 1.0
            
            factor = st.number_input(
                f"Factor",
                min_value=0.5,
                max_value=3.0,
                value=current_factor,
                step=0.1,
                key=f"accel_{discipline}",
                label_visibility="collapsed"
            )
            # Store in correct schema
            acceleration_factors[discipline] = {'factor': factor}
    
    # Add custom discipline
    st.write("**Add Custom Discipline:**")
    col_cust1, col_cust2, col_cust3 = st.columns([2, 2, 1])
    with col_cust1:
        custom_discipline = st.text_input("Discipline Name", key="custom_disc")
    with col_cust2:
        custom_factor = st.number_input("Factor", min_value=0.5, max_value=3.0, value=1.0, step=0.1, key="custom_factor")
    with col_cust3:
        if st.button("Add", key="add_custom_disc") and custom_discipline:
            acceleration_factors[custom_discipline] = {'factor': custom_factor}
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
    if st.button("💾 Save Planning Parameters", type="primary", width='stretch'):
        new_planning_params = {
            'acceleration_factors': acceleration_factors,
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
    st.caption("Advanced configuration options (optional)")
    
    # Get current advanced settings
    advanced_settings = project.get('advanced_settings', {})
    
    # UPDATED: Add basement levels
    st.subheader("Basement Configuration")
    
    basement_levels = st.number_input(
        "Number of Basement Levels",
        min_value=0,
        max_value=5,
        value=int(advanced_settings.get('basement_levels', 1)),
        help="Number of basement levels for the project"
    )
    
    st.markdown("---")
    
    # Shift type
    st.subheader("Shift Configuration")
    shift_type = st.radio(
        "Shift Pattern",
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
            "Day & Night Multiplier",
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
    
    # UPDATED: Weather consideration - marked as experimental
    st.markdown("---")
    st.subheader("Weather & Risk (Experimental)")
    
    with st.expander("⚠️ Advanced: Weather & Risk Settings", expanded=False):
        weather_consideration = st.checkbox(
            "Consider Weather Delays (Experimental)",
            value=advanced_settings.get('weather_consideration', False),  # Default to False
            help="Account for potential weather-related delays (experimental feature)"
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
    if st.button("💾 Save Advanced Settings", type="primary", width='stretch'):
        new_settings = {
            'basement_levels': basement_levels,
            'shift_type': shift_type,
            'shift_multipliers': {
                'Day Only': day_shift_mult,
                'Day & Night': night_shift_mult,
                'Three Shifts': overtime_mult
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
        st.metric("Basement Levels", project.get('advanced_settings', {}).get('basement_levels', 1))
    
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
