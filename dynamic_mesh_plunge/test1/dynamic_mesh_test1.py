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

geometry_filename = r"plunge/dynamic_mesh_test1.agdb"
mesh_filename = r"plunge/dynamic_mesh_test1_2d.msh.h5"

if os.path.exists(mesh_filename):
    os.remove(mesh_filename)

workflow = session.workflow
workflow.InitializeWorkflow(WorkflowType=r'2D Meshing')

workflow.TaskObject['Load CAD Geometry'].Arguments.set_state({r'FileName': geometry_filename, r'LengthUnit': r'mm',})
workflow.TaskObject['Load CAD Geometry'].Execute()

workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Update Boundaries'].Arguments.set_state({
    r'BoundaryLabelList': [r'inlet'],
    r'BoundaryLabelTypeList': [r'velocity-inlet'],
    r'OldBoundaryLabelList': [r'inlet'],
    r'OldBoundaryLabelTypeList': [r'pressure-inlet'],})
workflow.TaskObject['Update Boundaries'].Execute()

workflow.TaskObject['Define Global Sizing'].Execute()

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Edge Size',
    r'BOIGrowthRate': 1.2,
    r'BOIZoneorLabel': r'label',
    r'EdgeLabelList': [r'body'],})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add 2D Boundary Layers'].Arguments.set_state({
    r'AddChild': r'yes',
    r'Addin': r'fluid-regions',
    r'EdgeLabelList': [r'body'],
    r'GrowOn': r'selected-labels',})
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

graphics_settings.picture.x_resolution = 7680
graphics_settings.picture.y_resolution = 4320

views = graphics.views
camera = views.camera

#######################################################################################
# Configure Solver 
# =====================================================================================

solver_general_settings = General(solver)

solver_general_settings.solver.type = "pressure-based"
solver_general_settings.operating_conditions.operating_pressure = 101325 #Pa

setup = Setup(solver)

inlet = solver.settings.setup.boundary_conditions.velocity_inlet["inlet"]
inlet.momentum.velocity_specification_method = "Components"

wall = solver.settings.setup.boundary_conditions.wall["walls"]
wall.momentum.shear_condition = "Specified Shear"
wall.momentum.shear_stress = [0.0, 0.0, 0.0]


inlet.momentum.velocity_components[0].value = 0.5  # X velocity
inlet.momentum.velocity_components[1].value = 0.0  # Y velocity

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"

controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

#######################################################################################
# Configure Dynamic mesh
# =====================================================================================

udf_source = """#include "udf.h"
 
#define freq 2
#define deg_displacement 15
#define angular_frq 2.0*M_PI*freq
#define max_dis deg_displacement*M_PI/180
 
DEFINE_CG_MOTION(rotational_motion, thread, linear_vel, cg_omega, time, dtime)
{
    real angular_vel;
 
    angular_vel = max_dis * angular_frq * cos(angular_frq*time);
 
    linear_vel[0] = 0.0;
    linear_vel[1] = 0.0;
    linear_vel[2] = 0.0;
 
    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = angular_vel;
}
"""

with open("rotational_motion.c", "w") as f:
    f.write(udf_source)

solver.settings.setup.user_defined.compiled_udf(
    library_name="libudf",
    source_files=["rotational_motion.c"],
    header_files=[],
    use_built_in_compiler=True,  # set False if you have your own VS/gcc set up
)
solver.settings.setup.user_defined.load(udf_library_name="libudf")

solver.settings.setup.dynamic_mesh.enabled = True
solver.settings.setup.dynamic_mesh.methods.smoothing.enabled = True
solver.settings.setup.dynamic_mesh.methods.remeshing.enabled = True

solver.settings.setup.dynamic_mesh.dynamic_zones = {
    "body": {
        "name": "body",
        "zone": "body",
        "type": "rigid-body",
        "motion": {
            "motion_def": "rotational_motion::libudf",
            "exclude_motion_bc": False,
            "rigid_body_properties": {
                "cg_position": [0.0, 0.0, 0.0],
                "orientation": {"angle":0,"axis": [0, 0, -1]},
            },
        },
    }
}

print(solver.settings.setup.dynamic_mesh.enabled())
print(solver.settings.setup.dynamic_mesh.dynamic_zones["body"]())

#######################################################################################
# Run Solver Steady
# =====================================================================================

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-5

# --- Initialize ---
initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='inlet')
initialize.standard_initialize()

# --- Solve Steady until convergence ---
calculation = RunCalculation(solver)
#controls.courant_number = 5
calculation.iterate(iter_count=200)

#######################################################################################
# Run Solver Unsteady
# =====================================================================================

# --- Unsteady Settings ---
solver_general_settings.solver.time = "unsteady-1st-order"
transient_controls.time_step_count = 2000
transient_controls.time_step_size = 0.001
transient_controls.max_iter_per_time_step = (50)
#controls.courant_number = 5

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-5

# --- Setup velocity contours ---

# Velocity Plot
graphics.contour["velocity_contour_symmetry"] = {}
velocity_symmetry = solver.settings.results.graphics.contour["velocity_contour_symmetry"]
velocity_symmetry.field = "velocity-magnitude"
#velocity_symmetry.surfaces_list = ["interior:region2026-09-12-13-32-22-738"]
velocity_symmetry.display()

views.restore_view(view_name="front")
camera.zoom(factor=2.5)
camera.pan(right=0, up=0)
views.save_view(name="back_zoomed")


solver.settings.solution.calculation_activity.solution_animations["velocity_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["velocity_animation"]

anim.animate_on = "velocity_contour_symmetry"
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