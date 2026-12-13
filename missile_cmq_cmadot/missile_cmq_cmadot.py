import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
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
geometry_filename = "missile_cmq_cmadot/missile.agdb" 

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

workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({r'MeshSolidRegions': False,r'VolumeFill': r'polyhedra',r'VolumeMeshPreferences': {r'QualityMethod': r'Enhanced Orthogonal',r'ShowVolumeMeshPreferences': True,},})
workflow.TaskObject['Generate the Volume Mesh'].Execute()

#######################################################################################
# Switch to Solver 
# =====================================================================================

solver = session.switch_to_solver()
print("Successfully switched to solver")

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

solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 1e-5
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 1e-5

controls = Controls(solver)

fluid_cell_zone = solver.settings.setup.cell_zone_conditions.fluid["main_body"]
ref_frame = fluid_cell_zone.reference_frame

ref_frame.frame_motion = True

ref_frame.reference_frame_axis_origin = [-0.2, 24, 0.0]   # 24m away from CoG
ref_frame.reference_frame_axis_direction = [0.0, 0.0, 1.0]   # Z axis defines the pitching axis

ref_frame.mrf_omega = 24 # Rad/s 

#ref_frame.reference_frame_velocity = [2.0, 0.0, 0.0]  # Not translating

#######################################################################################
# Configure Reports 
# =====================================================================================

zones = [
    'puntita', 'cone', 'cylinder', 'cylinder_back',
    'canard_wingback', 'wing_wingback', 'canard_curve',
    'wing_curve', 'canard_end', 'wing_end'
]

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].force_vector = [-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0]

report_files["body-drag"] = {}                   
report_files["body-drag"].report_defs = ["body-drag"]
report_files["body-drag"].print = True

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].force_vector = [np.sin(np.deg2rad(alpha)), np.cos(np.deg2rad(alpha)), 0.0]

report_files["body-lift"] = {}
report_files["body-lift"].report_defs = ["body-lift"]
report_files["body-lift"].print = True

# --- Moment Report abt CoG ---
report_defs.moment["moment-cog"] = {}
report_defs.moment["moment-cog"].zones = zones
report_defs.moment["moment-cog"].mom_center = [-0.2, 0.0, 0.0]
report_defs.moment["moment-cog"].mom_axis = [0.0, 0.0, 1.0]

report_files["moment-cog"] = {}
report_files["moment-cog"].report_defs = ["moment-cog"]
report_files["moment-cog"].print = True



#######################################################################################
# Initialize and Solve
# =====================================================================================

# --- Initialize ---
initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='farfield')
initialize.standard_initialize()
initialize.fmg.fmg_initialize()

# --- Run ---
calculation = RunCalculation(solver)
controls.courant_number = 1
calculation.iterate(iter_count=100)
controls.courant_number = 5
calculation.iterate(iter_count=500)
controls.courant_number = 8
calculation.iterate(iter_count=300)

solver.settings.file.write(
    file_name="missile_cmq.cas.h5", file_type="case-data"
)

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")