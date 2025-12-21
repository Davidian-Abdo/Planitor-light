project_overview = """
PROJECT OVERVIEW — CURRENT STATE

This repository contains a professional, architecture-driven prototype called
**Construction Project Planner**, implemented in Python and Streamlit.

The application is intentionally designed as a *planning engine demonstration*
for civil engineers and project planners, not as a production SaaS platform.
Authentication and database persistence are intentionally excluded at this stage
and replaced by in-memory session state.

------------------------------------
CORE PHILOSOPHY
------------------------------------

The system does NOT allow manual, row-by-row activity creation.

Instead, it follows a **planning compiler** paradigm:

• Users configure project parameters, quantities, resources, methods, and rules  
• The system automatically generates:
  – Activities
  – Durations
  – Dependencies
  – Resource assignments
  – CPM analysis
• Tabular schedules and Gantt charts are outputs, not inputs

This philosophy is fundamental and must be preserved.

------------------------------------
CURRENT FUNCTIONAL SCOPE
------------------------------------

The prototype currently targets **building projects**, using zones and floors
as the dominant spatial abstraction. However, the scheduling engine is already
designed in a modular, extensible way and contains many features typically found
in professional tools like Primavera P6.

The system already includes:

1) **Configuration-Driven Planning**
   • Centralized project configuration via ProjectManager and SessionStateManager
   • Zones, floors, basements, zone sequences, and discipline exclusions
   • Template-driven task and quantity definition

2) **Rule-Based Task Generation**
   • Automatic task creation using TaskGenerator
   • FloorScope logic (single floor, multi-floor, vertical repetition)
   • Zone sequencing rules and cross-floor dependencies
   • Discipline-zone exclusions and quantity matrix integration

3) **Advanced Duration Modeling**
   • Fixed, quantity-based, and resource-based duration methods
   • Productivity units (hour, day, shift, crew-day, unit, trip)
   • Acceleration factors, shift factors, learning curves
   • Complexity, weather sensitivity, and risk modifiers

4) **Resource Modeling & Allocation**
   • Worker and equipment resource pools with productivity rates and limits
   • Max crews / max equipment per task constraints
   • Resource-constrained scheduling with feasible window search
   • Time-phased resource usage exports (daily / weekly)

5) **Calendar & Time Logic**
   • Project-level advanced calendar
   • Configurable workweeks, holidays, holiday periods
   • Hours per day and shifts per day
   • Calendar-aware scheduling and duration computation

6) **Scheduling & Analysis**
   • Dependency-aware forward scheduling
   • Validation of dependency logic
   • Critical Path Method (CPM) analysis

7) **Reporting & Visualization**
   • Interactive Gantt charts with filtering and export
   • Excel exports for:
     – Schedules
     – Resource usage
     – CPM results
     – Weekly discipline and task summaries

8) **Prototype-Level Monitoring**
   • Basic planned vs actual comparison
   • Simple S-curve generation
   • CSV-based progress import
   • Early foundations for progress tracking and dashboards


------------------------------------
INTENDED DIRECTION
------------------------------------

The goal is to evolve this prototype into a **generalized, parametric,
resource-based civil project planning system** that:

• Preserves the configuration-driven, non-manual planning philosophy
• Scales to very large schedules and let user chose which contructio types and what disciplines subdisciplines to include from default
• Generalizes beyond buildings to:
  – Roads
  – Bridges
  – Linear infrastructure
  – Multi-discipline civil works
• Extends existing engines and abstractions rather than replacing them
• The monitoring part must at least match premaverap6 level
• Remains a professional prototype suitable for technical demonstration

All analysis and recommendations must build on the existing architecture,
modules, and planning logic described above.
"""