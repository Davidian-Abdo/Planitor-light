"""
Enhanced Zone Sequence Editor with Multi-Discipline Configuration
"""
import streamlit as st
import logging
from typing import List, Dict, Set
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager

logger = logging.getLogger(__name__)

def get_all_disciplines() -> List[str]:
    """Get all available disciplines from uploaded tasks or defaults"""
    uploaded_tasks = SessionStateManager.get('uploaded_tasks')
    
    if uploaded_tasks is not None and not uploaded_tasks.empty:
        if 'discipline' in uploaded_tasks.columns:
            disciplines = uploaded_tasks['discipline'].dropna().unique().tolist()
            return sorted([str(d) for d in disciplines])
    
    # Fallback to default disciplines
    return ["Préliminaires", "Terrassement", "FondationsProfondes", 
            "GrosŒuvre", "SecondŒuvre"]

def get_unconfigured_disciplines(project: Dict) -> List[str]:
    """Get disciplines not yet configured with zone sequence"""
    all_disciplines = set(get_all_disciplines())
    configured_disciplines = set(project.get('zone_sequence', {}).keys())
    return sorted(list(all_disciplines - configured_disciplines))

def render_zone_sequence_editor():
    """Enhanced zone sequence editor with multi-discipline support"""
    st.subheader("📍 Zone Sequence Configuration")
    
    if not SessionStateManager.has_active_project():
        st.warning("Please create or select a project first")
        return
    
    active_project = SessionStateManager.get('active_project')
    project = SessionStateManager.get_active_project()
    
    if not project:
        st.error("Project data not found")
        return
    
    zone_floors = project.get('zone_floors', {})
    available_zones = list(zone_floors.keys())
    
    if not available_zones:
        st.warning("⚠️ Please configure zones in Project Setup first")
        return
    
    # ================================
    # 1. DISCIPLINE MANAGEMENT
    # ================================
    st.markdown("### 1. Manage Disciplines")
    
    all_disciplines = get_all_disciplines()
    zone_sequence = project.get('zone_sequence', {})
    
    # Create tabs for configured and unconfigured disciplines
    configured_disciplines = list(zone_sequence.keys())
    unconfigured_disciplines = get_unconfigured_disciplines(project)
    
    if not configured_disciplines and not unconfigured_disciplines:
        st.info("No disciplines found. Please upload tasks template first.")
        return
    
    # Show current configuration status
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Configured Disciplines", len(configured_disciplines))
    with col2:
        st.metric("Remaining Disciplines", len(unconfigured_disciplines))
    
    # ================================
    # 2. CONFIGURATION INTERFACE
    # ================================
    st.markdown("### 2. Configure Zone Sequence")
    
    # Option A: Configure multiple disciplines at once
    st.write("**Option A: Configure multiple disciplines with same sequence**")
    disciplines_to_configure = st.multiselect(
        "Select disciplines to configure",
        all_disciplines,
        default=unconfigured_disciplines[:2] if unconfigured_disciplines else [],
        help="Select multiple disciplines to apply the same zone sequence"
    )
    
    if not disciplines_to_configure:
        st.info("👆 Select one or more disciplines to configure")
    
    # ================================
    # 3. ZONE GROUP EDITOR
    # ================================
    st.markdown("### 3. Define Zone Groups")
    st.caption("Zones in the same group execute in parallel. Groups execute sequentially.")
    
    # Initialize zone groups in session state
    zone_groups_key = f"zone_groups_{active_project}"
    if zone_groups_key not in st.session_state:
        # Try to load existing sequence from first selected discipline
        existing_groups = None
        for discipline in disciplines_to_configure:
            if discipline in zone_sequence:
                existing_groups = zone_sequence[discipline]
                break
        
        if existing_groups:
            st.session_state[zone_groups_key] = existing_groups.copy()
        else:
            # Default: all zones in one group (parallel)
            st.session_state[zone_groups_key] = [available_zones.copy()]
    
    zone_groups = st.session_state[zone_groups_key]
    
    # Group editor
    for i, group in enumerate(zone_groups):
        col1, col2, col3 = st.columns([5, 1, 1])
        
        with col1:
            selected_zones = st.multiselect(
                f"**Group {i+1}** - Parallel Zones",
                available_zones,
                default=group,
                key=f"zone_group_{i}"
            )
            zone_groups[i] = selected_zones
        
        with col2:
            if i > 0 and st.button("⬆", key=f"move_up_{i}"):
                zone_groups[i], zone_groups[i-1] = zone_groups[i-1], zone_groups[i]
                st.session_state[zone_groups_key] = zone_groups
                st.rerun()
        
        with col3:
            if st.button("❌", key=f"remove_group_{i}"):
                zone_groups.pop(i)
                st.session_state[zone_groups_key] = zone_groups
                st.rerun()
    
    # Add new group button
    if st.button("➕ Add New Group"):
        zone_groups.append([])
        st.session_state[zone_groups_key] = zone_groups
        st.rerun()
    
    # ================================
    # 4. SAVE AND ACTIONS
    # ================================
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("💾 Save to Selected Disciplines", type="primary", width='stretch'):
            if not disciplines_to_configure:
                st.warning("Please select at least one discipline")
                return
            
            # Filter empty groups
            non_empty_groups = [g for g in zone_groups if g]
            
            if not non_empty_groups:
                st.warning("Cannot save empty zone groups")
                return
            
            # Update zone sequence for selected disciplines
            updated_zone_sequence = zone_sequence.copy()
            for discipline in disciplines_to_configure:
                updated_zone_sequence[discipline] = non_empty_groups
            
            # Save to project
            ProjectManager.update_project_field(active_project, 'zone_sequence', updated_zone_sequence)
            st.success(f"✅ Zone sequence saved to {len(disciplines_to_configure)} discipline(s)! if you excluded some disciplines in some zones Please regenerate quantity template")
            st.rerun()
    
    with col2:
        if st.button("🔄 Apply Default to Remaining", width='stretch'):
            # Apply default parallel sequence to all unconfigured disciplines
            default_groups = [available_zones.copy()]
            updated_zone_sequence = zone_sequence.copy()
            
            for discipline in unconfigured_disciplines:
                updated_zone_sequence[discipline] = default_groups
            
            ProjectManager.update_project_field(active_project, 'zone_sequence', updated_zone_sequence)
            st.success(f"✅ Default sequence applied to {len(unconfigured_disciplines)} discipline(s)")
            st.rerun()
    
    with col3:
        if st.button("🗑️ Clear All Configurations", width='stretch'):
            ProjectManager.update_project_field(active_project, 'zone_sequence', {})
            st.session_state[zone_groups_key] = [available_zones.copy()]
            st.success("✅ All zone sequence configurations cleared")
            st.rerun()
    
    # ================================
    # 5. CURRENT CONFIGURATION DISPLAY
    # ================================
    st.markdown("---")
    st.markdown("### 📊 Current Configuration")
    
    # Display current zone sequence for all disciplines
    for discipline, groups in zone_sequence.items():
        with st.expander(f"{discipline} - {len(groups)} group(s)", expanded=False):
            for i, group in enumerate(groups):
                st.write(f"**Group {i+1}:** {', '.join(group)}")
    
    # Show unconfigured disciplines
    if unconfigured_disciplines:
        st.info(f"**Unconfigured disciplines:** {', '.join(unconfigured_disciplines)}")
        st.caption("These will use default parallel sequence (all zones in one group)")