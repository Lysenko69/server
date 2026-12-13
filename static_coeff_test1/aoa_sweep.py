import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
import os
import glob
import csv
import time
import shutil

start = time.time()

geometry_filename = r"static_coeff_test1/airfoil.agdb"
mesh_filename = r"static_coeff_test1/airfoil.msh.h5"

# #######################################################################################
# # Launch Fluent session with meshing mode
# # =====================================================================================
# session = pyfluent.launch_fluent(
#     mode="meshing",
#     precision="double",
#     processor_count=4,
#     cleanup_on_exit=True,
# )
# print(session.get_fluent_version())

# #######################################################################################
# # Meshing Workflow
# # =====================================================================================


# if os.path.exists(mesh_filename):
#     os.remove(mesh_filename)
#     print("File deleted.")

# workflow = session.workflow
# workflow.InitializeWorkflow(WorkflowType=r'2D Meshing')

# workflow.TaskObject['Load CAD Geometry'].Arguments.set_state({r'FileName': geometry_filename, r'LengthUnit': r'mm',})
# workflow.TaskObject['Load CAD Geometry'].Execute()

# workflow.TaskObject['Update Regions'].Execute()

# workflow.TaskObject['Update Boundaries'].Arguments.set_state({
#     r'BoundaryLabelList': [r'inlet'],
#     r'BoundaryLabelTypeList': [r'velocity-inlet'],
#     r'OldBoundaryLabelList': [r'inlet'],
#     r'OldBoundaryLabelTypeList': [r'pressure-inlet'],})
# workflow.TaskObject['Update Boundaries'].Execute()

# workflow.TaskObject['Define Global Sizing'].Execute()

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Edge Size',
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 1,
#     r'BOIZoneorLabel': r'label',
#     r'EdgeLabelList': [r'curve'],})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BOICellsPerGap': 1,
#     r'BOICurvatureNormalAngle': 18,
#     r'BOIExecution': r'Edge Size',
#     r'BOIGrowthRate': 1.2,
#     r'BOISize': 0.4,
#     r'BOIZoneorLabel': r'label',
#     r'EdgeLabelList': [r'end'],})
# workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Add 2D Boundary Layers'].Arguments.set_state({
#     r'AddChild': r'yes',
#     r'BLControlName': r'uniform_1',
#     r'EdgeLabelList': [r'curve', r'end'],
#     r'FirstLayerHeight': 0.0082,
#     r'GrowOn': r'selected-labels',
#     r'NumberOfLayers': 14,
#     r'OffsetMethodType': r'uniform',})
# workflow.TaskObject['Add 2D Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

# workflow.TaskObject['Generate the Surface Mesh'].Execute()

# workflow.TaskObject['Export Fluent 2D Mesh'].Arguments.set_state({r'FileName': mesh_filename})
# workflow.TaskObject['Export Fluent 2D Mesh'].Execute()

# session.exit()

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

solver_general_settings.solver.type = "pressure-based"
solver_general_settings.operating_conditions.operating_pressure = 10132.5 #Pa

setup = Setup(solver)

inlet = solver.settings.setup.boundary_conditions.velocity_inlet["inlet"]
inlet.momentum.velocity_specification_method = "Components"

wall = solver.settings.setup.boundary_conditions.wall["walls"]
wall.momentum.shear_condition = "Specified Shear"
wall.momentum.shear_stress = [0.0, 0.0, 0.0]

aoa = 10.0  # Angle of attack in degrees
V = 60.0  # Freestream velocity in m/s

inlet.momentum.velocity_components[0].value = V * np.cos(np.deg2rad(aoa))  # X velocity
inlet.momentum.velocity_components[1].value = V * np.sin(np.deg2rad(aoa))  # Y velocity

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"

controls = Controls(solver)




#######################################################################################
# Reports
# =====================================================================================

zones = ['curve', 'end']

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# Calculate wind-coordinate directions
alpha_rad = np.deg2rad(aoa)

drag_vector = [
    np.cos(alpha_rad),
    np.sin(alpha_rad),
    0.0
]

lift_vector = [
    -np.sin(alpha_rad),
    np.cos(alpha_rad),
    0.0
]

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].force_vector = drag_vector

report_files["body-drag-file"] = {}
report_files["body-drag-file"].report_defs = ["body-drag"]
report_files["body-drag-file"].file_name = (
    "/home/dlysenko/simulations/static_coeff_test1/results/body-drag.out"
)
report_files["body-drag-file"].print = True
report_files["body-drag-file"].active = True

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].force_vector = lift_vector

report_files["body-lift-file"] = {}
report_files["body-lift-file"].report_defs = ["body-lift"]
report_files["body-lift-file"].file_name = (
    "/home/dlysenko/simulations/static_coeff_test1/results/body-lift.out"
)
report_files["body-lift-file"].print = True
report_files["body-lift-file"].active = True

# --- Moment report about CoG ---
report_defs.moment["moment-cog"] = {}
report_defs.moment["moment-cog"].zones = zones
report_defs.moment["moment-cog"].mom_center = [0.025, 0.0, 0.0]
report_defs.moment["moment-cog"].mom_axis = [0.0, 0.0, 1.0]

report_files["body-moment-file"] = {}
report_files["body-moment-file"].report_defs = ["moment-cog"]
report_files["body-moment-file"].file_name = (
    "/home/dlysenko/simulations/static_coeff_test1/results/body-moment.out"
)
report_files["body-moment-file"].print = True
report_files["body-moment-file"].active = True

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
calculation.iterate(iter_count=100)

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")


solver.exit()