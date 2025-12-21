"""
🏗️ Construction Project Planner - Professional Prototype
Static/Demo Version - Using Simple Services
"""

import streamlit as st
import logging
from pathlib import Path

# ------------------- Setup -------------------
BASE_DIR = Path(__file__).parent
logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Import services
from services.session_state_manager import SessionStateManager
from services.project_manager import ProjectManager
from services.error_handler import ErrorHandler

# ------------------- App Class -------------------

class ConstructionApp:
    """Professional prototype using simple services"""
    
    def __init__(self):
        self._setup_page()
        SessionStateManager.initialize()
        self._validate_session()

    def _setup_page(self):
        """Configure Streamlit page settings"""
        st.set_page_config(
            page_title="Construction Project Planner",
            page_icon="🏗️",
            layout="wide",
            initial_sidebar_state="expanded",
            menu_items={
                "Get Help": "https://github.com/your-repo/construction-planner",
                "Report a bug": "https://github.com/your-repo/construction-planner/issues",
                "About": "Professional static prototype for construction scheduling & monitoring"
            }
        )

    def _validate_session(self):
        """Simple session validation"""
        if not SessionStateManager.get('session_initialized'):
            SessionStateManager.initialize()
    
        # Ensure active project exists if we have projects
        projects = SessionStateManager.get_projects()
        active_project = SessionStateManager.get('active_project')
    
        if projects and (not active_project or active_project not in projects):
            # Set first project as active
            first_project = next(iter(projects.keys()))
            SessionStateManager.set('active_project', first_project)
    
    def _render_project_selector(self):
        """Render project selector using services"""
        from components.navigation.project_selector import render_project_selector
        render_project_selector()
    
    def _render_sidebar(self):
        """Render sidebar navigation"""
        try:
            from components.navigation.sidebar import render_sidebar
            return render_sidebar()
        except Exception as e:
            ErrorHandler.handle_error(e, "sidebar rendering")
            # Fallback
            SessionStateManager.set('current_page', "project_setup")
            return "project_setup"

    def _route_pages(self):
        page = SessionStateManager.get('current_page', "project_setup")
    
        # Check if project is required
        project_required_pages = ["generate_schedule", "project_setup"]
    
        # For generate_schedule, check if templates are loaded
        if page in project_required_pages: 
            if not SessionStateManager.has_active_project():
                st.warning("⚠️ Please create or select a project first")
        
        # Force new projects to project_setup
        active_project = SessionStateManager.get('active_project')

        if active_project:
            project = SessionStateManager.get_active_project()
            # Check if project has zones configured
            zone_floors = project.get('zone_floors', {})
            if not zone_floors and page != "project_setup":
                st.warning("⚠️ Please configure zones in Project Setup first")
                SessionStateManager.set('current_page', "project_setup")

        # Route to page
        page_handlers = {
        "template_manager": self._load_template_manager,
        "generate_schedule": self._load_generate_schedule,
        "project_setup": self._load_project_setup,
        "progress_monitoring": self._load_progress_monitoring,
        "performance_dashboard": self._load_performance_dashboard
        }
    
        handler = page_handlers.get(page)
        if handler:
            handler()
        else:
            st.error(f"❌ Page not found: {page}")
    
    def _load_template_manager(self):
        """Load template manager"""
        try:
            from scheduling_pages.template_manager import show
            show()
        except Exception as e:
            ErrorHandler.handle_error(e, "template manager")
    
    def _load_generate_schedule(self):
        """Load schedule generator"""
        try:
            from scheduling_pages.generate_schedule import show
            show()
        except Exception as e:
            ErrorHandler.handle_error(e, "schedule generator")
    
    def _load_project_setup(self):
        """Load project setup"""
        try:
            from scheduling_pages.project_setup import show
            show()
        except Exception as e:
            ErrorHandler.handle_error(e, "project setup")
    
    def _load_progress_monitoring(self):
        """Load progress monitoring"""
        try:
            from monitoring_pages.progress_monitoring import show
            show()
        except Exception as e:
            ErrorHandler.handle_error(e, "progress monitoring")
    
    def _load_performance_dashboard(self):
        """Load performance dashboard"""
        try:
            from monitoring_pages.performance_dashboard import show
            show()
        except Exception as e:
            ErrorHandler.handle_error(e, "performance dashboard")
    
    def _display_debug_info(self):
        """Display debug information"""
        if st.sidebar.checkbox("Debug Mode", False):
            with st.sidebar.expander("Session Debug"):
                # Use SessionStateManager
                active_project = SessionStateManager.get('active_project')
                projects = SessionStateManager.get_projects()
            
                st.write("Active Project:", active_project)
                st.write("Project Count:", len(projects))
            
                # Show project statistics if available
                if active_project:
                    stats = ProjectManager.get_project_statistics(active_project)
                    if stats:
                        st.write("Project Statistics:")
                        st.json(stats)

                    project = SessionStateManager.get_active_project()
                    if project and 'zone_sequence' in project:
                        st.write("**Zone Sequence Configuration:**")
                        for discipline, groups in project['zone_sequence'].items():
                            group_str = " → ".join([f"[{', '.join(g)}]" for g in groups])
                            st.write(f"- {discipline}: {group_str}")
            
                if st.button("Clear Session State", use_container_width=False):
                    SessionStateManager.clear()
                    st.rerun()
            
                # Export/Import section
                st.markdown("---")
                st.subheader("Export/Import")
            
                # Export current project
                if active_project:
                    export_data = ProjectManager.export_project(active_project)
                    if export_data:
                        st.download_button(
                           label="Export Current Project",
                            data=export_data,
                            file_name=f"{active_project}.json",
                            mime="application/json"
                        )
            
                # Import project
                uploaded_file = st.file_uploader("Import Project", type=["json"])
                if uploaded_file:
                    import_result, message = ProjectManager.import_project(uploaded_file.read().decode())
                    if import_result:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
            
                # Session state dump
                st.markdown("---")
                st.subheader("Raw Session State")
                session_dump = {
                    key: str(type(value).__name__) 
                    for key, value in st.session_state.items()
                    if not key.startswith('_')
                }
                st.json(session_dump)

    def run(self):
        """Main app execution loop"""
        try:
            st.title("🏗️ Construction Project Planner - Prototype")
            
            # UPDATED: Add Quick Start guide
            with st.expander("🚀 Quick Start Guide", expanded=True):
                st.markdown("""
                **Get Started in 5 Simple Steps:**
                
                1. **📄 Project Setup** → Create project, define zones & floors, set start date
                2. **📂 Template Manager** → Download default templates or upload your own
                3. **📊 Quantity Template** → Generate from Template Manager, fill quantities
                4. **📤 Upload Templates** → Upload all four required files
                5. **🎯 Generate Schedule** → Create optimized construction schedule
                
                **Workflow:** Project Setup → Template Manager → Generate Schedule
                """)
            
            st.info("Professional prototype using session state for data storage.")
            
            # Ensure session is initialized
            SessionStateManager.initialize()
            
            # Render project selector
            self._render_project_selector()
            
            # Render sidebar and get page
            sidebar_page = self._render_sidebar()
            if sidebar_page:
                SessionStateManager.set('current_page', sidebar_page)
            
            # Route to page
            self._route_pages()
            
            # Debug info
            self._display_debug_info()
                
        except Exception as e:
            logger.critical(f"Critical app error: {e}")
            ErrorHandler.handle_error(e, "application", show_details=True)
            st.error("❌ Application encountered a critical error. Please refresh the page.")

# ------------------- Entry Point -------------------

if __name__ == "__main__":
    app = ConstructionApp()
    app.run()