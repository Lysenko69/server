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
    cleanup_on_exit=True
)
print(session.get_fluent_version())

#######################################################################################
# Meshing Workflow
# =====================================================================================
workflow = session.workflow
geometry_filename = "dynamic_mesh_plunge/missile_plunge.agdb" 

workflow.InitializeWorkflow(WorkflowType="Watertight Geometry")
workflow.TaskObject["Import Geometry"].Arguments = dict(FileName=geometry_filename)
workflow.TaskObject["Import Geometry"].Execute()

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'boi_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_smol'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 20,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_big'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 80,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'facesize_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'puntita'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'facesize_2',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'canard_wingback', r'wing_wingback'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.5,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_1',
    r'BOICurvatureNormalAngle': 10,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'cylinder', r'cylinder_back', r'cone'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 8,
    r'BOIMinSize': 1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_2',
    r'BOICurvatureNormalAngle': 6,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'canard_curve'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 4,
    r'BOIMinSize': 1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_3',
    r'BOICurvatureNormalAngle': 6,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'wing_curve'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 4,
    r'BOIMinSize': 1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_4',
    r'BOICurvatureNormalAngle': 6,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'canard_end', r'wing_end'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 4,
    r'BOIMinSize': 1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Surface Mesh'].Arguments.set_state({r'CFDSurfaceMeshControls': {r'MaxSize': 600,r'MinSize': 0.5,},})
workflow.TaskObject['Generate the Surface Mesh'].Execute()

workflow.TaskObject['Describe Geometry'].Arguments.set_state({r'NonConformal': r'No',r'SetupType': r'The geometry consists of only fluid regions with no voids',})
workflow.TaskObject['Describe Geometry'].UpdateChildTasks(Arguments={r'v1': True,}, SetupTypeChanged=True)
workflow.TaskObject['Describe Geometry'].Execute()

workflow.TaskObject['Update Boundaries'].Execute()
workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Add Boundary Layers'].Arguments.set_state({
    r'BLControlName': r'uniform_1',
    r'FirstHeight': 9*10**(-3), #1.2e-6m
    r'LocalPrismPreferences': {r'Continuous': r'Continuous',},
    r'NumberOfLayers': 21,
    r'OffsetMethodType': r'uniform',})

workflow.TaskObject['Add Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({
    r'MeshSolidRegions': False,
    r'VolumeFill': r'poly-hexcore',
    r'VolumeMeshPreferences': {r'QualityMethod': r'Enhanced Orthogonal',r'ShowVolumeMeshPreferences': True,},
    })
workflow.TaskObject['Generate the Volume Mesh'].Execute()

#######################################################################################
# Switch to Solver 
# =====================================================================================

solver = session.switch_to_solver()
print("Successfully switched to solver")

mesh_filename = "/home/dlysenko/simulations/plunge/test_polyhexcore.msh.h5"

#if os.path.exists(mesh_filename):
#    os.remove(mesh_filename)

solver.tui.file.write_case(mesh_filename)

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

solver_general_settings.solver.type = "density-based-implicit"
solver_general_settings.operating_conditions.operating_pressure = 10132.5 #Pa

setup = Setup(solver)
setup.models.energy.enabled = True
setup.materials.fluid["air"].density = {"option": "ideal-gas"}


farfield = solver.settings.setup.boundary_conditions.pressure_far_field["farfield"]
symmetry = SymmetryBoundary(solver, name='symmetry')

alpha = 0
farfield.momentum.mach_number.value = 2
farfield.momentum.flow_direction = (-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0)

farfield.momentum.gauge_pressure.value = 0
farfield.thermal.temperature.value = 300 #K

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"
solver.settings.setup.models.viscous.options.curvature_correction = True
solver.settings.setup.models.viscous.options.compressibility_effects = True

solver.settings.solution.methods.high_speed_numerics.enable = True

controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

#print(solver.settings.setup.boundary_conditions.get_state())

#######################################################################################
# Run Solver Steady
# =====================================================================================

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-5

# --- Initialize ---
initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='farfield')
initialize.standard_initialize()
# initialize.fmg.fmg_initialize()

# --- Run ---
calculation = RunCalculation(solver)
controls.courant_number = 1
calculation.iterate(iter_count=1)
controls.courant_number = 5
calculation.iterate(iter_count=500)
#controls.courant_number = 8
#calculation.iterate(iter_count=300)


#######################################################################################
# Configure Dynamic mesh
# =====================================================================================



udf_source = """#include "udf.h"
 
#define amplitude 0.1
#define angular_frq 350

DEFINE_CG_MOTION(y_oscillating_motion, thread, linear_vel, cg_omega, time, dtime)
{
    real y_vel;

    y_vel = - amplitude * angular_frq * sin(angular_frq*time -1.570796327);

    linear_vel[0] = 0.0;
    linear_vel[1] = y_vel;
    linear_vel[2] = 0.0;

    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = 0.0;
}
""" 

udf_dir = "/home/dlysenko/simulations/plunge"
with open(os.path.join(udf_dir, "translational_motion.c"), "w") as f:
    f.write(udf_source)

solver.settings.setup.user_defined.compiled_udf(
    library_name="libudf",
    source_files=[os.path.join(udf_dir, "translational_motion.c")],
    header_files=[],
    use_built_in_compiler=True,
)
solver.settings.setup.user_defined.load(udf_library_name="libudf")

solver.settings.setup.dynamic_mesh.enabled = True
solver.settings.setup.dynamic_mesh.methods.smoothing.enabled = True
solver.settings.setup.dynamic_mesh.methods.remeshing.enabled = True

print(solver.settings.setup.dynamic_mesh.methods.smoothing.get_state())
print(solver.settings.setup.dynamic_mesh.methods.remeshing.get_state())

smoothing = solver.settings.setup.dynamic_mesh.methods.smoothing
smoothing.diffusion_settings.diffusion_coeff_parameter = 1.0 

remeshing = solver.settings.setup.dynamic_mesh.methods.remeshing
remeshing.settings.length_min = 0.1e-3   # m —
remeshing.settings.length_max = 20e-3     # m — 
remeshing.settings.cell_skew_max = 0.7  
remeshing.settings.face_skew_max = 0.7   
remeshing.settings.retain_size_distribution = True 


print(solver.settings.setup.dynamic_mesh.methods.smoothing.get_state())
print(solver.settings.setup.dynamic_mesh.methods.remeshing.get_state())

zones = [
    'puntita', 'cone', 'cylinder', 'cylinder_back',
    'canard_wingback', 'wing_wingback', 'canard_curve',
    'wing_curve', 'canard_end', 'wing_end'
]

dz = solver.settings.setup.dynamic_mesh.dynamic_zones
results = {}
for zone in zones:
    try:
        dz[zone] = {
            "name": zone,
            "zone": zone,
            "type": "rigid-body",
            "motion": {
                "motion_def": "y_oscillating_motion::libudf",
                "exclude_motion_bc": False,
                "rigid_body_properties": {
                    "cg_position": [0.0, -0.5, 0.0],
                    "orientation": {"angle": 0, "axis": [0, 0, 0]},
                },
            },
        }
        results[zone] = "OK"
        print(f"{zone}: OK")
    except Exception as e:
        results[zone] = str(e)
        print(f"{zone}: FAILED -> {e}")

print(results)


#######################################################################################
# Reports Unsteady
# =====================================================================================


report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].force_vector = [-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0]

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].force_vector = [np.sin(np.deg2rad(alpha)), np.cos(np.deg2rad(alpha)), 0.0]

# --- Moment Report abt CoG ---
report_defs.moment["moment-cog"] = {}
report_defs.moment["moment-cog"].zones = zones
report_defs.moment["moment-cog"].mom_center = [-0.5, 0.0, 0.0]
report_defs.moment["moment-cog"].mom_axis = [0.0, 0.0, 1.0]


report_files["body-drag-file"] = {}
report_files["body-drag-file"].report_defs = ["body-drag"]

report_files["body-lift-file"] = {}
report_files["body-lift-file"].report_defs = ["body-lift"]

report_files["body-moment-file"] = {}
report_files["body-moment-file"].report_defs = ["moment-cog"]

report_files["body-drag-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-drag.out"
report_files["body-lift-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-lift.out"
report_files["body-moment-file"].file_name = "/home/dlysenko/simulations/plunge/results/body-moment.out"

#######################################################################################
# Run Solver Unsteady
# =====================================================================================

# --- Unsteady Settings ---
solver_general_settings.solver.time = "unsteady-1st-order"
transient_controls.time_step_count = 1000
transient_controls.time_step_size = 2e-06
transient_controls.max_iter_per_time_step = (30)

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-6
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-6

# --- Setup velocity contours ---

# Mach Plot
graphics.contour["mach_contour_symmetry"] = {}
mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry"]
mach_symmetry.field = "mach-number"
mach_symmetry.surfaces_list = ["symmetry"] 
mach_symmetry.range_options.auto_range = False
mach_symmetry.range_options.minimum = 0.0
mach_symmetry.range_options.maximum = 2.5
mach_symmetry.display()

views.restore_view(view_name="back")
camera.zoom(factor=25)
camera.pan(right=2.35, up=0.0)
views.save_view(name="back_zoomed")

solver.settings.solution.calculation_activity.solution_animations["mach_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mach_animation"]

anim.animate_on = "mach_contour_symmetry"
anim.view = "view-0"  
anim.frequency_of = "time-step"
anim.frequency = 5                     
anim.storage_type = "png"            
anim.storage_dir = "/home/dlysenko/simulations/plunge/frames"

# Mesh Plot
graphics.mesh["mesh_symmetry"] = {}
mesh_symmetry = solver.settings.results.graphics.mesh["mesh_symmetry"]
mesh_symmetry.surfaces_list = ["symmetry"] 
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
