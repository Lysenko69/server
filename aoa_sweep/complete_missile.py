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
geometry_filename = "aoa_sweep/missile.agdb" 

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
    r'BOISize': 60,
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

farfield.momentum.mach_number.value = 2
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

#######################################################################################
# Setup
# =====================================================================================

print('before setup')
zones = [
    'puntita', 'cone', 'cylinder', 'cylinder_back',
    'canard_wingback', 'wing_wingback', 'canard_curve',
    'wing_curve', 'canard_end', 'wing_end'
]

x_stations = np.arange(0, 1.005+0.02, 0.025)      # 0, 0.005, ..., 1.005

moment_names = [f"moment_x_{int(x*1000)}mm" for x in x_stations]

out_dir = "~/simulations/aoa_sweep/aoa_sweep_results"
os.makedirs(out_dir, exist_ok=True)

for f in glob.glob(os.path.join(out_dir, "*.out")):
    os.remove(f)

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files


def get_report_value(name):
    """
    Compute a single report definition and return the last numeric value.

    compute(report_defs=[name]) returns something like:
        [{name: [value1, value2, ..., '']}]
    i.e. a list containing one dict, whose value is a list of numbers
    with an occasional trailing empty string. This unwraps that safely.
    """
    result = solver.settings.solution.report_definitions.compute(report_defs=[name])
    values = result[-1][name]
    numeric_values = [v for v in values if isinstance(v, (int, float))]
    return numeric_values[-1] if numeric_values else None


# --- Drag report (force_vector updated per alpha inside loop) ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones

# --- Moment reports, one per station (created once, independent of alpha) ---
for i, (name, x) in enumerate(zip(moment_names, x_stations)):
    print(f"Creating report {i+1}/{len(moment_names)}: {name}")
    report_defs.moment[name] = {}
    report_defs.moment[name].zones = zones
    report_defs.moment[name].mom_center = [-float(x), 0.0, 0.0]
    report_defs.moment[name].mom_axis = [0.0, 0.0, 1.0]

#######################################################################################
# AoA sweep
# =====================================================================================

alpha_list = [4, 12, 20]  # degrees

results_forces = []     # {AoA, Lift, Drag}
results_moments = []    # {AoA, moment_x_0mm, ...}
convergence_data = {}   # {alpha: DataFrame(iteration, drag)}

forces_csv_path = os.path.join(out_dir, "forces_vs_aoa1.csv")
moments_csv_path = os.path.join(out_dir, "moments_vs_aoa1.csv")

def append_row_to_csv(csv_path, row_dict):
    """Append a single row to a CSV file, writing the header only once."""
    file_exists = os.path.isfile(csv_path)
    with open(csv_path, mode="a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row_dict.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(row_dict)


for alpha in alpha_list:

    print(f"\n=== Running AoA = {alpha} deg ===")

    farfield.momentum.flow_direction = (-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0)
    report_defs.drag["body-drag"].force_vector = [-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0]
    report_defs.lift["body-lift"].force_vector = [np.sin(np.deg2rad(alpha)), np.cos(np.deg2rad(alpha)), 0.0]

    conv_file_name = os.path.join(out_dir, f"drag_conv_alpha_{alpha}.out")

    # Remove this specific file if it somehow still exists (belt and suspenders)
    if os.path.exists(conv_file_name):
        os.remove(conv_file_name)

    rf_name = f"drag-rf-{alpha}"
    report_files[rf_name] = {}
    report_files[rf_name].report_defs = ["body-drag"]
    report_files[rf_name].file_name = conv_file_name
    report_files[rf_name].print = True

    print("before initialize")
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
    controls.courant_number = 10
    calculation.iterate(iter_count=300)

    # --- Converged force values ---
    drag_val = get_report_value("body-drag")
    lift_val = get_report_value("body-lift")

    force_row = {"AoA": alpha, "Lift": lift_val, "Drag": drag_val}
    results_forces.append(force_row)
    append_row_to_csv(forces_csv_path, force_row) 

    # --- Converged moments at each station ---
    moment_row = {"AoA": alpha}
    for name in moment_names:
        moment_row[name] = get_report_value(name)
    results_moments.append(moment_row)
    append_row_to_csv(moments_csv_path, moment_row) 

    # Mach Plot
    graphics.contour["mach_contour_symmetry"] = {}
    mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry"]
    mach_symmetry.field = "mach-number"
    mach_symmetry.surfaces_list = ["symmetry"]

    mach_symmetry.display()

    views.restore_view(view_name="back")
    camera.zoom(factor=25)
    camera.pan(right=2.35, up=0)

    graphics.picture.save_picture(file_name=f"images/M0_{alpha}.png")
    print("Mach Plot Printed")

    ### Yplus Plot ###
    graphics.contour["y-plus_contour"] = {}
    yplus_contour = solver.settings.results.graphics.contour[
        "y-plus_contour"
    ]
    yplus_contour.field = "y-plus"
    yplus_contour.surfaces_list = [
        'puntita', 'cone', 'cylinder', 'cylinder_back', 'canard_wingback', 'wing_wingback', 'canard_curve', 'wing_curve', 'canard_end', 'wing_end'
    ]
    yplus_contour.filled = True
    yplus_contour.node_values = True
    yplus_contour.display()
    graphics_settings.views.restore_view(view_name="back")
    camera.zoom(factor=30)       
    camera.pan(right=2.35, up=0)   
    graphics_settings.picture.save_picture(file_name=f"images/yplus_{alpha}.png")
    print("yplus plot printed")

print("\nDone. Files written to:", out_dir)

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")