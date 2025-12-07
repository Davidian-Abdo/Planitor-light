import streamlit as st
import pandas as pd


def performance_dashboard_page():
    st.title("📊 Performance Dashboard")

    st.markdown(
        """
        This dashboard provides key performance indicators (KPIs) such as:
        - **Schedule variance**
        - **Task delays**
        - **Resource utilization**
        - **Productivity efficiency**
        """
    )

    # -----------------------------------------
    # Validate preconditions
    # -----------------------------------------
    schedule = st.session_state.get("generated_schedule", None)
    actual = st.session_state.get("actual_progress", None)

    if schedule is None:
        st.error("No schedule generated. Please generate the schedule first.")
        return

    if actual is None:
        st.error("No progress data found. Please upload progress in Progress Monitoring page.")
        return

    # -----------------------------------------
    # Prepare data
    # -----------------------------------------
    df = schedule.merge(actual, on="task_id", how="left")

    st.subheader("📌 Task Overview")
    st.dataframe(df, use_container_width=True)

    # -----------------------------------------
    # KPIs Section
    # -----------------------------------------
    st.divider()
    st.subheader("📈 Key Performance Indicators")

    # KPI: Task completion ratio
    kpi_completed = df["%complete"].mean()
    st.metric("Average Completion %", f"{kpi_completed:.1f}%")

    # KPI: Delays
    if "planned_end" in df and "actual_end" in df:
        df["delay_days"] = (
            pd.to_datetime(df["actual_end"]) - pd.to_datetime(df["planned_end"])
        ).dt.days

        avg_delay = df["delay_days"].mean()
        st.metric("Average Delay (days)", f"{avg_delay:.1f}")

    # -----------------------------------------
    # Productivity Chart (Optional if data exists)
    # -----------------------------------------
    st.divider()
    st.subheader("📉 Productivity Analysis")

    if "%complete" in df and "duration" in df:
        df["productivity_score"] = df["%complete"] / df["duration"]

        st.line_chart(df[["productivity_score"]])

    else:
        st.info("Productivity fields not available.")

    # -----------------------------------------
    # Resource Utilization (future expansion)
    # -----------------------------------------
    st.divider()
    st.subheader("⚙ Resource Utilization (Upcoming Feature)")

    st.info("This module will analyze worker/equipment utilization once resource allocation is integrated.")

