import streamlit as st
import pandas as pd
from components.data_tables.tasks_table import render_tasks_table


def progress_monitoring_page():
    st.title("📈 Progress Monitoring")

    st.markdown(
        """
        Monitor project execution by comparing **planned** vs **actual** progress.
        Upload progress data or rely on scheduled tasks.
        """
    )

    st.subheader("1. Load Tasks (Planned Baseline)")
    tasks_df = render_tasks_table()

    if tasks_df is None:
        st.warning("Please upload tasks or enable default tasks to continue.")
        return

    st.divider()
    st.subheader("2. Upload Actual Progress")

    progress_file = st.file_uploader("Upload Progress CSV", type=["csv"])
    if progress_file:
        actual_progress_df = pd.read_csv(progress_file)
        st.session_state.actual_progress = actual_progress_df
        st.success("Progress data loaded.")
        st.dataframe(actual_progress_df, use_container_width=True)
    else:
        st.info("Upload a CSV containing: task_id, %complete, actual_start, actual_end")
        return

    st.divider()
    st.subheader("3. Compare Planned vs. Actual")

    if "generated_schedule" not in st.session_state or st.session_state.generated_schedule is None:
        st.error("No schedule is generated yet. Please generate the schedule first.")
        return

    planned_df = st.session_state.generated_schedule

    merged = planned_df.merge(
        st.session_state.actual_progress,
        on="task_id",
        how="left"
    )

    st.dataframe(merged, use_container_width=True)
