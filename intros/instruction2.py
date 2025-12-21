instruction2 = """
Follow these instructions and provide the content of new files and the content of files that hace 
big updates and for the other updates just present them properly so i can impliment them, now here is the instructions:

Section 1 — Conceptual Shift (with Method-Based Default Tasks)

The current prototype is already close to a “planning compiler” for buildings. The evolution is:

From: “Building planner with floors/zones and hard-coded building semantics”

To: “Civil project planning compiler” where:

The input: project type, spatial breakdown, quantities, construction methods, resources, and rules.

The output: a large CPM schedule with activities, durations, dependencies, and resource allocations.

Key conceptual shifts

Spatial abstraction

Today: zone + floor are implicitly “building floors”.

Target: generic location model that can represent:

Building floors (vertical repetition)

Road chainages/segments (linear)

Bridge spans/piers/segments (segment/span)

Any civil work broken into “location units”.

Rule-based logic instead of building-specific logic

TaskGenerator uses generic location rules:

“Repeat per location unit”

“Predecessor in same location”

“Predecessor in upstream/downstream segment”

“Lag between disciplines in same location”.

Project-type-specific configuration with method-based default base tasks

Project type is a configuration profile defining:

Spatial axes and labels.

Default discipline flows.

Default base tasks per construction method:

Example (buildings):

post-tension → defaults/base_tasks/building_post_tension.yml

béton armé → defaults/base_tasks/building_beton_arme.yml

Default base tasks ensure minimal viable schedule for each method.

Method selection triggers the appropriate defaults automatically.

Planning compiler mindset preserved

No manual activity editing.

Users configure:

Spatial breakdown

Quantities per location

Methods (task templates)

Resource pools

Rules (flows, lags, parallelism)

Engine compiles this into a schedule, CPM, and resource usage.

Section 2 — Unified Project Abstraction Model
2.1 Project Types

Introduce ProjectType enum:

BUILDING

ROAD

BRIDGE

LINEAR_INFRA (pipelines, rail, canals)

GENERIC_CIVIL

Each profile defines:

Spatial axes and units.

Default discipline sets and flows.

Default base tasks per construction method (critical addition).

Location-based dependency rules.

2.2 Spatial Decomposition (Generic)

Replace hard-coded zone + floor semantics with a generic location model:

@dataclass
class Location:
    primary: str      # Zone / Section / Span
    secondary: int    # Level / ChainageIndex / SegmentIndex
    label: str        # GF, L1, 0+200–0+250, etc.
    region: str = "courant"  # 'façade', 'toiture', 'sousol', or 'courant'


Building regions now explicitly determine base tasks inclusion:

courant → normal base tasks.

façade / toiture / sousol → region-specific tasks.

Default base tasks are loaded based on project type + construction method.

2.3 Discipline & Scope Abstraction

Discipline: high-level category (Terrassement, GrosŒuvre, etc.).

Sub-discipline: finer breakdown (Excavation, Base Course, etc.).

Scope pattern: how a base task applies across locations (ALL, GROUND_ONLY, ROOFTOP_ONLY, BASEMENT, NONE).

Section 3 — Optimal User Configuration Schema
3.1 Hierarchy

Project basic info + type

Spatial model (location axes & units)

Disciplines & methods (task templates)

Construction method → default base tasks

Quantities per location

Resources

Rules (flows, lags, parallelism)

Constraints & calendars

3.4 Disciplines & Methods

Required: either default tasks (per method) or user-uploaded task templates.

Default base tasks selection:

BUILDING: slab type determines default tasks:

'post-tension' → post-tension template

'béton armé' → béton armé template

Users can add custom tasks, but base set per method is always loaded.

Section 4 — Scheduling Engine Evolution
4.1 Task Generation Changes

TaskGenerator now uses Location objects instead of zone + floor.

Default base tasks loaded based on construction method.

Region field influences which tasks are applied:

Ex: façade region → façade-specific tasks automatically included.

generate_task_combinations(
    base_tasks=method_default_tasks,
    location_units=location_units,
    discipline_location_cfg=location_rules,
    exclusions=location_discipline_exclusions,
)

4.2 Dependency Rules

Intra-location, inter-location, and vertical/longitudinal repetition rules are generalized.

No manual per-activity dependencies.

Cross-location and cross-discipline rules respect region-specific tasks.

Section 5 — Resource & Duration Logic

Same as previous prototype.

Quantity- and resource-based duration calculations naturally extend to new tasks per method and region.

Acceleration, limits, and calendars unchanged.

Section 6 — File & Module Refactoring
6.1 Base Tasks

Stored per project type and method:

defaults/base_tasks/building_post_tension.yml
defaults/base_tasks/building_beton_arme.yml
defaults/base_tasks/road.yml
defaults/base_tasks/bridge.yml
defaults/base_tasks/linear_infra.yml


Engine always loads the appropriate template according to selected project type + method.

6.2 Modules to Update

task_generator.py → generalized to Location + region + method-based defaults.

spatial_utils.py → add LocationModel & region helpers.

project_manager.py → returns location units, default base tasks per method.

UI tabs → dynamic labels, region selection where applicable.

Section 7 — Prototype Scope Boundaries

Single project calendar.

Single resource pool.

Uniform segment lengths for linear projects.

Simple discipline flows and offsets.

Default tasks per method always included; no user can skip this requirement.

Section 8 — Final Outcome

Automatic task generation includes default tasks based on construction method and region.

CPM, Gantt, and resource allocation fully generalized.

Easy to extend for new project types and methods.

Demonstrates parameter-driven planning with minimal configuration, while respecting the planning compiler mindset.
"""