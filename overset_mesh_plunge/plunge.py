import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
import os
import glob
import csv
import time
from mem_logger import MemLogger

start = time.time()

geometry1_filename = "overset_mesh_plunge/geometries/missile_overset_mesh_main_body.agdb" 
mesh1_filename = "missile_overset_mesh_main_body"
geometry2_filename = "overset_mesh_plunge/geometries/missile_overset_mesh_moving_body.agdb" 
mesh2_filename = "missile_overset_mesh_moving_body"

logger = MemLogger(output="overset_mesh_plunge/mem_data/mem_plunge.csv", interval=30.0, procs="fluent|cx|mpi")
logger.start()

# Command shift 7

# #######################################################################################
# # Launch Fluent session 1 with meshing mode
# # =====================================================================================
# session = pyfluent.launch_fluent(
#     mode="meshing",
#     precision="double",
#     processor_count=4,
#     cleanup_on_exit=True
# )
# print(session.get_fluent_version())

# #######################################################################################
# # Meshing Workflow
# # =====================================================================================
# workflow = session.workflow

# if os.path.exists(mesh1_filename + ".msh.h5"):
#     os.remove(mesh1_filename + ".msh.h5")

# workflow.InitializeWorkflow(WorkflowType="Watertight Geometry")
# workflow.TaskObject["Import Geometry"].Arguments = dict(FileName=geometry1_filename,LengthUnit="m")
# workflow.TaskObject["Import Geometry"].Execute()

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'boi_1',
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Body Of Influence',
#     r'BOIFaceLabelList': [r'boi_smol'],
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 20e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'boi_3',
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Body Of Influence',
#     r'BOIFaceLabelList': [r'boi_medium'],
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 35e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Body Of Influence',
#     r'BOIFaceLabelList': [r'boi_big'],
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 80e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Generate the Surface Mesh'].Arguments.set_state({r'CFDSurfaceMeshControls': {r'MaxSize': 1,r'MinSize': 20e-3,},})
# workflow.TaskObject['Generate the Surface Mesh'].Execute()

# workflow.TaskObject['Describe Geometry'].Arguments.set_state({r'NonConformal': r'No',r'SetupType': r'The geometry consists of only fluid regions with no voids',})
# workflow.TaskObject['Describe Geometry'].UpdateChildTasks(Arguments={r'v1': True,}, SetupTypeChanged=True)
# workflow.TaskObject['Describe Geometry'].Execute()

# workflow.TaskObject['Update Boundaries'].Execute()
# workflow.TaskObject['Update Regions'].Execute()
# workflow.TaskObject['Add Boundary Layers'].Execute()

# workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({
#     r'MeshSolidRegions': False,
#     r'VolumeFill': r'poly-hexcore',
#     r'VolumeMeshPreferences': {r'QualityMethod': r'Enhanced Orthogonal',r'ShowVolumeMeshPreferences': True,},
#     })
# workflow.TaskObject['Generate the Volume Mesh'].Execute()

# session.meshing.File.WriteMesh(FileName=mesh1_filename + ".msh.h5")

# session.exit()

# # #######################################################################################
# # Launch Fluent session 2 with meshing mode
# # =====================================================================================
# session = pyfluent.launch_fluent(
#     mode="meshing",
#     precision="double",
#     processor_count=4,
#     cleanup_on_exit=True
# )
# print(session.get_fluent_version())

# #######################################################################################
# # Meshing Workflow
# # =====================================================================================

# workflow = session.workflow

# if os.path.exists(mesh2_filename + ".msh.h5"):
#     os.remove(mesh2_filename + ".msh.h5")

# workflow.InitializeWorkflow(WorkflowType="Watertight Geometry")
# workflow.TaskObject["Import Geometry"].Arguments = dict(FileName=geometry2_filename,LengthUnit="m")
# workflow.TaskObject["Import Geometry"].Execute()


# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'facesize_1',
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Face Size',
#     r'BOIFaceLabelList': [r'puntita'],
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'facesize_2',
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Face Size',
#     r'BOIFaceLabelList': [r'canard_wingback'],
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'curvature_1',
#     r'BOICurvatureNormalAngle': 10,
#     r'BOIExecution': r'Curvature',
#     r'BOIFaceLabelList': [r'cylinder', r'cone'],
#     r'BOIGrowthRate': 1.2,
#     r'BOIMaxSize': 12e-3,
#     r'BOIMinSize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'curvature_2',
#     r'BOICurvatureNormalAngle': 10,
#     r'BOIExecution': r'Curvature',
#     r'BOIFaceLabelList': [r'cylinder_back'],
#     r'BOIGrowthRate': 1.2,
#     r'BOIMaxSize': 4e-3,
#     r'BOIMinSize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)


# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'curvature_3',
#     r'BOICurvatureNormalAngle': 6,
#     r'BOIExecution': r'Curvature',
#     r'BOIFaceLabelList': [r'canard_curve'],
#     r'BOIGrowthRate': 1.2,
#     r'BOIMaxSize': 8e-3,
#     r'BOIMinSize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'curvature_4',
#     r'BOICurvatureNormalAngle': 6,
#     r'BOIExecution': r'Curvature',
#     r'BOIFaceLabelList': [r'wing_curve'],
#     r'BOIGrowthRate': 1.2,
#     r'BOIMaxSize': 8e-3,
#     r'BOIMinSize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOIControlName': r'curvature_5',
#     r'BOICurvatureNormalAngle': 6,
#     r'BOIExecution': r'Curvature',
#     r'BOIFaceLabelList': [r'canard_end', r'wing_end'],
#     r'BOIGrowthRate': 1.2,
#     r'BOIMaxSize': 6e-3,
#     r'BOIMinSize': 1e-3,
#     r'BOIZoneorLabel': r'label',
#     r'DrawSizeControl': True,})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Generate the Surface Mesh'].Arguments.set_state({r'CFDSurfaceMeshControls': {r'MaxSize': 20e-3, r'MinSize': 2e-3,},})
# workflow.TaskObject['Generate the Surface Mesh'].Execute()

# workflow.TaskObject['Describe Geometry'].Arguments.set_state({r'NonConformal': r'No', r'SetupType': r'The geometry consists of only fluid regions with no voids',})
# workflow.TaskObject['Describe Geometry'].UpdateChildTasks(Arguments={r'v1': True,}, SetupTypeChanged=True)
# workflow.TaskObject['Describe Geometry'].Execute()

# workflow.TaskObject['Update Boundaries'].Execute()

# workflow.TaskObject['Update Regions'].Arguments.set_state({r'OldRegionNameList': [r'fluid'],r'OldRegionTypeList': [r'fluid'],r'RegionNameList': [r'fluid'],r'RegionTypeList': [r'dead'],})
# workflow.TaskObject['Update Regions'].Execute()

# workflow.TaskObject['Add Boundary Layers'].Arguments.set_state({
#     r'BLControlName': r'uniform_1',
#     r'FirstHeight': 9*10**(-6), 
#     r'LocalPrismPreferences': {r'Continuous': r'Continuous',},
#     r'NumberOfLayers': 21,
#     r'OffsetMethodType': r'uniform',})

# workflow.TaskObject['Add Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({
#     r'MeshSolidRegions': False,
#     r'VolumeFill': r'poly-hexcore',
#     r'VolumeMeshPreferences': {r'QualityMethod': r'Enhanced Orthogonal',r'ShowVolumeMeshPreferences': True,},
#     })
# workflow.TaskObject['Generate the Volume Mesh'].Execute()

# session.meshing.File.WriteMesh(FileName=mesh2_filename + ".msh.h5")

# session.exit()

#######################################################################################
# Switch to Solver 
# =====================================================================================

solver = pyfluent.launch_fluent(
    mode="solver",
    precision="double",
    processor_count=4,
    cleanup_on_exit=True,
)
print("Successfully switched to solver")

main_body = os.path.abspath("overset_mesh_plunge/geometries/" + mesh1_filename + ".msh.h5")
moving_body = os.path.abspath("overset_mesh_plunge/geometries/" + mesh2_filename + ".msh.h5")

solver.tui.file.read_case(main_body)
print("Mesh 1 loaded.")

solver.settings.mesh.modify_zones.append_mesh(file_name = moving_body)
print("Mesh 2 appended.")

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

air = setup.materials.fluid["air"]
air.density.option = "ideal-gas"

print("AIR DENSITY STATE:")
print(air.density.get_state())

farfield = solver.settings.setup.boundary_conditions.pressure_far_field["farfield"]

alpha = 0
farfield.momentum.mach_number.value = 2
farfield.momentum.flow_direction = (np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0)

farfield.momentum.gauge_pressure.value = 0
farfield.thermal.temperature.value = 300 #K

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"
solver.settings.setup.models.viscous.options.curvature_correction = True
solver.settings.setup.models.viscous.options.compressibility_effects = True

solver.settings.solution.methods.high_speed_numerics.enable = True

controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

#######################################################################################
# Configure Overset Mesh
# =====================================================================================

solver.tui.define.overset_interfaces.create(
    "overset",
    ["fluid"], ### FLUID???
    ["moving_body"],
)
solver.tui.define.overset_interfaces.list()

print("1: expert")
solver.tui.define.overset_interfaces.options.expert("yes")

print("2: Minimize Overlap")
solver.tui.define.overset_interfaces.options.minimize_overlap("yes")

print("3: modified_donor_search")
solver.tui.define.overset_interfaces.options.modified_donor_search("yes")

print("4: modified_hole_cutting")
solver.tui.define.overset_interfaces.options.modified_hole_cutting("yes")

print("5: grid_priorities")
solver.tui.define.overset_interfaces.grid_priorities("overset", 0 ,1)

# print("Before Adaptation:")

# overset = solver.tui.define.overset_interfaces

# overset.adapt.set.adaption_sweeps(3)
# overset.adapt.set.maximum_refinement_level(3)

# overset.adapt.mark_adaption()
# overset.adapt.adapt_mesh()

# overset.intersect_all()
# overset.check()


# print("After Adaptation:")


#######################################################################################
# Run Solver Steady
# =====================================================================================

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-4


# --- Initialize ---
initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='farfield')
initialize.standard_initialize()
# initialize.fmg.fmg_initialize()

# # --- Run ---
calculation = RunCalculation(solver)
controls.courant_number = 1
calculation.iterate(iter_count=200)
controls.courant_number = 5
calculation.iterate(iter_count=200)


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
    linear_vel[1] = 0.0;
    linear_vel[2] = y_vel;

    cg_omega[0] = 0.0;
    cg_omega[1] = 0.0;
    cg_omega[2] = 0.0;
}
""" 

udf_dir = "/home/dlysenko/simulations/overset_mesh_plunge"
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

solver.settings.setup.dynamic_mesh.methods.smoothing.enabled = False
solver.settings.setup.dynamic_mesh.methods.remeshing.enabled = False
solver.settings.setup.dynamic_mesh.methods.layering.enabled = False

solver.settings.setup.dynamic_mesh.dynamic_zones = {
    "moving_body": {
        "name": "moving_body",
        "zone": "moving_body",
        "type": "rigid-body",
        "motion": {
            "motion_def": "y_oscillating_motion::libudf",
            "exclude_motion_bc": False,
            "rigid_body_properties": {
                "cg_position": [0.0, 0.5, 0.0],
                "orientation": {"angle":0,"axis": [0, 0, 0]},
            },
        },
    }
}

#######################################################################################
# Reports Unsteady
# =====================================================================================

zones = [
    'puntita', 'cone', 'cylinder', 'cylinder_back',
    'canard_wingback', 'canard_curve',
    'wing_curve', 'canard_end', 'wing_end'
]

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].force_vector = [np.cos(np.deg2rad(alpha)), 0.0, np.sin(np.deg2rad(alpha))]

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].force_vector = [np.sin(np.deg2rad(alpha)), 0.0, np.cos(np.deg2rad(alpha))]

# --- Moment Report abt CoG ---
report_defs.moment["moment-cog"] = {}
report_defs.moment["moment-cog"].zones = zones
report_defs.moment["moment-cog"].mom_center = [0.5, 0.0, 0.0]
report_defs.moment["moment-cog"].mom_axis = [0.0, 1.0, 0.0]


report_files["body-drag-file"] = {}
report_files["body-drag-file"].report_defs = ["body-drag"]

report_files["body-lift-file"] = {}
report_files["body-lift-file"].report_defs = ["body-lift"]

report_files["body-moment-file"] = {}
report_files["body-moment-file"].report_defs = ["moment-cog"]

report_files["body-drag-file"].file_name = "/home/dlysenko/simulations/overset_mesh_plunge/results/body-drag.out"
report_files["body-lift-file"].file_name = "/home/dlysenko/simulations/overset_mesh_plunge/results/body-lift.out"
report_files["body-moment-file"].file_name = "/home/dlysenko/simulations/overset_mesh_plunge/results/body-moment.out"



#######################################################################################
# Plots
# =====================================================================================

# print(plane.child_names)
surfaces = solver.settings.results.surfaces
plane = surfaces.plane_surface.create(name="plane-xz")
plane.method = "zx-plane"
plane.y = 0.0

plane2 = surfaces.plane_surface.create(name="plane-xz2")
plane2.method = "zx-plane"
plane2.y = -0.07


# =====================================================================================
# Mesh Plot 1
# =====================================================================================

mesh_display = Mesh(solver, new_instance_name="mesh_display")

mesh_display.surfaces_list = ["plane-xz"]
mesh_display.options.edges = True  
mesh_display.options.faces = True  
mesh_display.options.overset = True  

mesh_display.coloring.option = "manual"
mesh_display.coloring.manual.edges = "black" 
mesh_display.coloring.manual.faces = "pastel cyan"
mesh_display.display()

views.restore_view(view_name="top")
camera.zoom(factor=5)
camera.pan(right=-2.45, up=0.0)

graphics.picture.save_picture(file_name=f"top1.png")


# =====================================================================================
# Mesh Plot 2
# =====================================================================================

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)

graphics.picture.save_picture(file_name=f"top2.png")


# =====================================================================================
# Mach Plot 1
# =====================================================================================

graphics.contour["mach_contour_symmetry"] = {}
mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry"]
mach_symmetry.field = "mach-number"
mach_symmetry.surfaces_list = ["plane-xz"] 
mach_symmetry.range_options.auto_range = False
mach_symmetry.range_options.minimum = 0.0
mach_symmetry.range_options.maximum = 2.5
mach_symmetry.display()

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)

graphics.picture.save_picture(file_name=f"mach1.png")

# =====================================================================================
# Mach Plot 2
# =====================================================================================

graphics.contour["mach_contour_symmetry2"] = {}
mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry2"]
mach_symmetry.field = "mach-number"
mach_symmetry.surfaces_list = ["plane-xz2"] 
mach_symmetry.range_options.auto_range = False
mach_symmetry.range_options.minimum = 0.0
mach_symmetry.range_options.maximum = 2.5
mach_symmetry.display()

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)

graphics.picture.save_picture(file_name=f"mach2.png")


# =====================================================================================
# Y-plus Plot
# =====================================================================================

graphics.contour["y-plus_contour"] = {}
yplus_contour = solver.settings.results.graphics.contour["y-plus_contour"]
yplus_contour.field = "y-plus"
yplus_contour.surfaces_list = ['puntita', 'cone', 'cylinder', 'cylinder_back', 'canard_wingback', 'canard_curve', 'wing_curve', 'canard_end', 'wing_end']
yplus_contour.filled = True
yplus_contour.node_values = True
yplus_contour.display()

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)

graphics.picture.save_picture(file_name=f"yplus.png")


# =====================================================================================
# Extra stuff
# =====================================================================================

solver.settings.mesh.check_verbosity = 3
solver.settings.mesh.check()

solver.settings.file.write(file_type = 'case-data', file_name = "overset_mesh_case_pepe")
print('pepe')


#######################################################################################
# Run Solver Unsteady
# =====================================================================================

# --- Unsteady Settings ---
solver_general_settings.solver.time = "unsteady-1st-order"
transient_controls.time_step_count = 320
transient_controls.time_step_size = 5.98399E-05
transient_controls.max_iter_per_time_step = (30)

# --- Residuals ---
solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-4
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-4


# =====================================================================================
# Mach Plot
# =====================================================================================

graphics.contour["mach_contour_symmetry"] = {}
mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry"]
mach_symmetry.field = "mach-number"
mach_symmetry.surfaces_list = ["plane-xz"] 
mach_symmetry.range_options.auto_range = False
mach_symmetry.range_options.minimum = 0.0
mach_symmetry.range_options.maximum = 2.5
mach_symmetry.display()

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)
views.save_view(view_name="plunge_closeup")

solver.settings.solution.calculation_activity.solution_animations["mach_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mach_animation"]

anim.animate_on = "mach_contour_symmetry"
anim.view = "plunge_closeup"  
anim.frequency_of = "time-step"
anim.frequency = 5                     
anim.storage_type = "png"            
anim.storage_dir = "/home/dlysenko/simulations/overset_mesh_plunge/frames"

# =====================================================================================
# Mach Plot
# =====================================================================================

graphics.contour["mach_contour_symmetry2"] = {}
mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry2"]
mach_symmetry.field = "mach-number"
mach_symmetry.surfaces_list = ["plane-xz2"] 
mach_symmetry.range_options.auto_range = False
mach_symmetry.range_options.minimum = 0.0
mach_symmetry.range_options.maximum = 2.5
mach_symmetry.display()

views.restore_view(view_name="top")
camera.zoom(factor=25)
camera.pan(right=-2.45, up=0.0)
views.save_view(view_name="plunge_closeup")

solver.settings.solution.calculation_activity.solution_animations["mach_animation2"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mach_animation2"]

anim.animate_on = "mach_contour_symmetry2"
anim.view = "plunge_closeup"  
anim.frequency_of = "time-step"
anim.frequency = 5                     
anim.storage_type = "png"            
anim.storage_dir = "/home/dlysenko/simulations/overset_mesh_plunge/frames"

# =====================================================================================
# Mesh Plot
# =====================================================================================

mesh_display = Mesh(solver, new_instance_name="mesh_display")

mesh_display.surfaces_list = ["plane-xz"]
mesh_display.options.edges = True  
mesh_display.options.faces = True  
mesh_display.options.overset = True  

mesh_display.coloring.option = "manual"
mesh_display.coloring.manual.edges = "black" 
mesh_display.coloring.manual.faces = "pastel cyan"
mesh_display.display()

views.restore_view(view_name="top")
camera.zoom(factor=5)
camera.pan(right=-2.45, up=0.0)

solver.settings.solution.calculation_activity.solution_animations["mesh_animation"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mesh_animation"]

anim.animate_on = "mesh_display"
anim.view = "plunge_closeup"       
anim.frequency_of = "time-step"
anim.frequency = 5
anim.storage_type = "png"
anim.storage_dir = "/home/dlysenko/simulations/overset_mesh_plunge/frames"

# =====================================================================================
# Mesh Plot 2
# =====================================================================================

mesh_display = Mesh(solver, new_instance_name="mesh_display2")

mesh_display.surfaces_list = ["plane-xz2"]
mesh_display.options.edges = True  
mesh_display.options.faces = True  
mesh_display.options.overset = True  

mesh_display.coloring.option = "manual"
mesh_display.coloring.manual.edges = "black" 
mesh_display.coloring.manual.faces = "pastel cyan"
mesh_display.display()

views.restore_view(view_name="top")
camera.zoom(factor=5)
camera.pan(right=-2.45, up=0.0)

solver.settings.solution.calculation_activity.solution_animations["mesh_animation2"] = {}
anim = solver.settings.solution.calculation_activity.solution_animations["mesh_animation2"]

anim.animate_on = "mesh_display2"
anim.view = "plunge_closeup"       
anim.frequency_of = "time-step"
anim.frequency = 5
anim.storage_type = "png"
anim.storage_dir = "/home/dlysenko/simulations/overset_mesh_plunge/frames"

#######################################################################################
# Run
# =====================================================================================

calculation.calculate()

solver.exit()

#######################################################################################
# Extra Stuff
# =====================================================================================

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")

logger.stop()
logger.plot() 