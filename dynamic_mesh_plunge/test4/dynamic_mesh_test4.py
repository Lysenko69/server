import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
import os
import glob
import csv
import time

start = time.time()


#######################################################################################
# Launch Fluent session with meshing mode
# =====================================================================================
session = pyfluent.launch_fluent(
    mode="meshing",
    precision="double",
    processor_count=4,
    cleanup_on_exit=True,
)
print(session.get_fluent_version())

#######################################################################################
# Meshing Workflow
# =====================================================================================

geometry_filename = r"plunge/dynamic_mesh_test4.agdb"
mesh_filename = r"plunge/dynamic_mesh_test4_2d.msh.h5"

if os.path.exists(mesh_filename):
    os.remove(mesh_filename)

workflow = session.workflow
workflow.InitializeWorkflow(WorkflowType=r'2D Meshing')

workflow.TaskObject['Load CAD Geometry'].Arguments.set_state({r'FileName': geometry_filename, r'LengthUnit': r'mm',})
workflow.TaskObject['Load CAD Geometry'].Execute()

workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Update Boundaries'].Arguments.set_state({
    'BoundaryLabelList': ['inlet'],
    'BoundaryLabelTypeList': ['pressure-far-field'],
    'OldBoundaryLabelList': ['inlet'],
    'OldBoundaryLabelTypeList': ['pressure-inlet'],
})
workflow.TaskObject['Update Boundaries'].Execute()

workflow.TaskObject['Update Boundaries'].Execute()

workflow.TaskObject['Define Global Sizing'].Arguments.set_state({r'MaxSize': 15,r'MinSize': 1,})
workflow.TaskObject['Define Global Sizing'].Execute()


workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'boi_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_big'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 2,
    r'BOIZoneorLabel': r'label',})

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'boi_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_smol'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 1,
    r'BOIZoneorLabel': r'label',})


workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Edge Size',
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.5,
    r'BOIZoneorLabel': r'label',
    r'EdgeLabelList': [r'curve'],})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Edge Size',
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.2,
    r'BOIZoneorLabel': r'label',
    r'EdgeLabelList': [r'end'],})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add 2D Boundary Layers'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BLControlName': r'uniform_1',
    r'EdgeLabelList': [r'curve', r'end'],
    r'FirstLayerHeight': 4*10**(-3),
    r'GrowOn': r'selected-labels',
    r'NumberOfLayers': 26,
    r'OffsetMethodType': r'uniform',})
workflow.TaskObject['Add 2D Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Surface Mesh'].Execute()

workflow.TaskObject['Export Fluent 2D Mesh'].Arguments.set_state({r'FileName': mesh_filename})
workflow.TaskObject['Export Fluent 2D Mesh'].Execute()

session.exit()

#######################################################################################
# Switch to Solver 
# =====================================================================================


solver = pyfluent.launch_fluent(
    mode="solver",
    precision="double",
    processor_count=4,
    dimension=2,
    cleanup_on_exit=True,
)
print("Successfully switched to solver")

solver.tui.file.read_case(
    mesh_filename
)

print("Mesh loaded.")

solver.settings.mesh.check()

graphics = Graphics(solver)
mesh_display = Mesh(solver, new_instance_name="mesh_display")
graphics_settings = solver.settings.results.graphics

graphics_settings.picture.x_resolution = 3840
graphics_settings.picture.y_resolution = 2160

views = graphics.views
camera = views.camera

#######################################################################################
# Configure Solver 
# =====================================================================================

solver_general_settings = General(solver)

solver_general_settings.solver.type = "density-based-implicit"
solver_general_settings.operating_conditions.operating_pressure = 10132.5 #Pa

setup = Setup(solver)
setup.models.energy.enabled = True
setup.materials.fluid["air"].density = {"option": "ideal-gas"}

farfield = solver.settings.setup.boundary_conditions.pressure_far_field["inlet"]
farfield.momentum.mach_number.value = 0.6
farfield.momentum.gauge_pressure.value = 0
farfield.thermal.temperature.value = 300 #K
farfield.momentum.flow_direction = (1, 0, 0.0)


solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"

solver.settings.setup.models.viscous.options.curvature_correction = True
solver.settings.setup.models.viscous.options.compressibility_effects = True
solver.settings.solution.methods.high_speed_numerics.enable = True

controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

#######################################################################################
# Configure Dynamic mesh
# =====================================================================================

udf_source = """#include "udf.h"
 
#define amplitude 0.05
#define angular_frq 100

DEFINE_CG_MOTION(y_oscillating_motion, thread, linear_vel, cg_omega, time, dtime)
{
    real y_vel;

    y_vel = - amplitude * angular_frq * sin(angular_frq*time  - 1.570796327);

    linear_vel[0] = 0.0;
    linear_vel[1] = y_vel;
    linear_vel[2] = 0.0;

    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = 0.0;
}
"""

with open("translational_motion.c", "w") as f:
    f.write(udf_source)

solver.settings.setup.user_defined.compiled_udf(
    library_name="libudf",
    source_files=["translational_motion.c"],
    header_files=[],
    use_built_in_compiler=True,  # set False if you have your own VS/gcc set up
)
solver.settings.setup.user_defined.load(udf_library_name="libudf")

solver.settings.setup.dynamic_mesh.enabled = True
solver.settings.setup.dynamic_mesh.methods.smoothing.enabled = True
solver.settings.setup.dynamic_mesh.methods.remeshing.enabled = True

solver.settings.setup.dynamic_mesh.dynamic_zones = {
    "curve": {
        "name": "curve",
        "zone": "curve",
        "type": "rigid-body",
        "motion": {
            "motion_def": "y_oscillating_motion::libudf",
            "exclude_motion_bc": False,
            "rigid_body_properties": {
                "cg_position": [0.0, 0.025, 0.0],
                "orientation": {"angle":0,"axis": [0, 0, 0]},
            },
        },
    },
    "end": {
        "name": "end",
        "zone": "end",
        "type": "rigid-body",
        "motion": {
            "motion_def": "y_oscillating_motion::libudf",
            "exclude_motion_bc": False,
            "rigid_body_properties": {
                "cg_position": [0.0, 0.025, 0.0],
                "orientation": {"angle":0,"axis": [0, 0, 0]},
            },
        },
    }
}

print(solver.settings.setup.dynamic_mesh.enabled())
print(solver.settings.setup.dynamic_mesh.dynamic_zones["curve"])
print(solver.settings.setup.dynamic_mesh.dynamic_zones["end"])



#######################################################################################
# Run Solver Steady
# =====================================================================================

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-6

# --- Initialize ---
initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='inlet')
initialize.standard_initialize()

# --- Solve Steady until convergence ---
calculation = RunCalculation(solver)
controls.courant_number = 1
calculation.iterate(iter_count=300)
controls.courant_number = 5
calculation.iterate(iter_count=800)


#######################################################################################
# Reports Unsteady
# =====================================================================================

zones = [
    'curve','end'
]

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].force_vector = [-1.0, 0.0, 0.0]

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].force_vector = [0.0, 1.0, 0.0]

# --- Moment report at puntita ---
report_defs.moment["body-moment"] = {}
report_defs.moment["body-moment"].zones = zones
report_defs.moment["body-moment"].mom_center = [0.025, 0.0, 0.0]
report_defs.moment["body-moment"].mom_axis = [0.0, 0.0, 1.0]

report_files["body-drag-file"] = {}
report_files["body-drag-file"].report_defs = ["body-drag"]

report_files["body-lift-file"] = {}
report_files["body-lift-file"].report_defs = ["body-lift"]

report_files["body-moment-file"] = {}
report_files["body-moment-file"].report_defs = ["body-moment"]

report_files["body-drag-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-drag.out"
report_files["body-lift-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-lift.out"
report_files["body-moment-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-moment.out"

#######################################################################################
# Run Solver Unsteady
# =====================================================================================

# --- Unsteady Settings ---
solver_general_settings.solver.time = "unsteady-1st-order"
transient_controls.time_step_count = 600
transient_controls.time_step_size = 0.00010472
transient_controls.max_iter_per_time_step = (100)
#controls.courant_number = 5

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-6

# --- Setup velocity contours ---

# Velocity Plot
graphics.contour["velocity_contour_symmetry"] = {}
velocity_symmetry = solver.settings.results.graphics.contour["velocity_contour_symmetry"]
velocity_symmetry.field = "velocity-magnitude"
velocity_symmetry.range_options.auto_range = False
velocity_symmetry.range_options.minimum = 0.0
velocity_symmetry.range_options.maximum = 350
velocity_symmetry.display()

views.restore_view(view_name="front")
camera.zoom(factor=8)
camera.pan(right=2.95, up=0)
views.save_view(name="back_zoomed")

solver.settings.solution.calculation_activity.solution_animations["velocity_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["velocity_animation"]

anim.animate_on = "velocity_contour_symmetry"
anim.view = "view-0"  
anim.frequency_of = "time-step"
anim.frequency = 5                     
anim.storage_type = "png"            
anim.storage_dir = "/home/dlysenko/simulations/plunge/frames"

# Mesh Plot
graphics.mesh["mesh_symmetry"] = {}
mesh_symmetry = solver.settings.results.graphics.mesh["mesh_symmetry"]
mesh_symmetry.surfaces_list = ["main_body"] 
mesh_symmetry.options.edges = True

# Turn on faces so zones are shaded, not just wireframe
mesh_symmetry.options.faces = True
mesh_symmetry.options.nodes = False

mesh_symmetry.display()

solver.settings.solution.calculation_activity.solution_animations["mesh_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mesh_animation"]

anim.animate_on = "mesh_symmetry"
anim.view = "view-0"  
anim.frequency_of = "time-step"
anim.frequency = 5                     
anim.storage_type = "png"            
anim.storage_dir = "/home/dlysenko/simulations/plunge/frames"

# --- Run ---
calculation.calculate()

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")


solver.exit()