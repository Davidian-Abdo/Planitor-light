instruction1 = """
You must produce a clear, structured plan that enables an AI or a human team to rebuild and extend this app correctly, without breaking its core philosophy.

1. Preserve the Core Philosophy

No manual row-by-row task creation

Planning is generated from configuration, rules, and capacities

Users define what, how, and with what resources

The system generates activities, durations, logic, and resources

2. Define the Optimal User Configuration Model

Identify:

What parameters the user must configure

What parameters are optional

What must NEVER be exposed to the user

What is derived automatically

This configuration must be:

Minimal

Sufficient to generate a Primavera-level schedule

Scalable across project types

3. Generalize Spatial & Logical Models

You must:

Abstract floors/zones into a generic spatial breakdown model

Support:

Vertical repetition (buildings)

Linear chains (roads)

Segment/span logic (bridges)

Ensure the scheduling engine does NOT hard-code building assumptions

4. Define a Rule-Based Scheduling Engine

Explain how to evolve the scheduler so that:

Dependencies are generated from rules, not manual links

Discipline offsets, spatial lags, and parallelism are configurable

CPM logic remains valid for all project types

5. Resource & Productivity Model

Define:

Resource pools vs per-task assignment

Productivity-driven durations

Capacity constraints and leveling logic

How this maps cleanly to different civil works

6. Monitoring & Progress Model (Prototype-Level)

Define:

Quantity-based progress tracking

Planned vs actual comparison

Minimal KPIs suitable for demonstration

What should remain stubbed vs functional

🧩 REQUIRED OUTPUT STRUCTURE

Your response MUST be structured exactly as follows:

Section 1 — Conceptual Shift

Explain how the app transitions from:

“Building planner” → “Civil project planning compiler”

Section 2 — Unified Project Abstraction Model

Define:

Project types

Spatial decomposition (generic)

Discipline & scope abstraction

Section 3 — Optimal User Configuration Schema

Provide a clear configuration hierarchy, e.g.:

Project

Spatial units

Quantities

Methods

Resources

Rules

Constraints

Explain why each layer is necessary.

Section 4 — Scheduling Engine Evolution

Explain:

How task generation must change

How dependency rules are defined and applied

How CPM remains consistent

Section 5 — Resource & Duration Logic

Explain:

Duration computation methods

Resource allocation logic

Acceleration, limits, calendars

Section 6 — File & Module Refactoring Plan

Based on the current directory tree:

What modules must be generalized

What new abstractions are needed

What stays unchanged

What becomes project-type-agnostic

Section 7 — Prototype Scope Boundaries

Explicitly state:

What must remain simplified

What must NOT be over-engineered

What features are intentionally excluded

Section 8 — Final Outcome

Describe what the finished prototype can convincingly demonstrate to:

Civil engineers

Project managers

Technical stakeholders

🚫 HARD CONSTRAINTS

Do NOT write production-grade SaaS features

Do NOT introduce databases, auth, microservices

Do NOT turn this into BIM software

Do NOT remove Streamlit or session state

Do NOT assume row-based task editing

✅ SUCCESS CRITERIA

Your answer is successful if:

A senior engineer could implement the system from it

The configuration model is minimal but sufficient

The app clearly surpasses Primavera’s manual planning paradigm

The architecture naturally supports buildings, roads, and bridges
"""