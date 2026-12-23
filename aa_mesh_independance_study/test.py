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
mesh_filename = r"aa_mesh_independance_study/Cruise_half_body.msh.h5"

#######################################################################################
# Switch to Solver 
# =====================================================================================

solver = pyfluent.launch_fluent(
    mode="solver",
    precision="double",
    processor_count=4,
    cleanup_on_exit=True
)
print(solver.get_fluent_version())

solver.settings.file.read_case(file_name = mesh_filename)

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
solver_general_settings.operating_conditions.operating_pressure = 101325 #Pa

setup = Setup(solver)
setup.models.energy.enabled = True
setup.materials.fluid["air"].density = {"option": "ideal-gas"}
setup.materials.fluid["air"].viscosity.option = "sutherland"

farfield = solver.settings.setup.boundary_conditions.pressure_far_field["farfield"]
symmetry = SymmetryBoundary(solver, name='symmetry')

farfield.momentum.mach_number.value = 1.49442667
farfield.momentum.gauge_pressure.value = 0
farfield.thermal.temperature.value = 298.15 #K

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
    'body',
    'body_end', 
    'nose',
    'horizontal_stabilizer_curve',
    'vertical_stabilizer_curve', 
    'wing_curve',
    'horizontal_stabilizer_te',
    'vertical_stabilizer_te',
    'wing_te',
    'horizontal_stabilizer_tip',
    'vertical_stabilizer_tip',
    'wing_tip',
    'body_end'
]

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones

# --- Moment report at puntita ---
report_defs.moment["body-moment"] = {}
report_defs.moment["body-moment"].zones = zones
report_defs.moment["body-moment"].mom_center = [0.0, 0.0, 0.0]
report_defs.moment["body-moment"].mom_axis = [0.0, 0.0, 1.0]

report_defs.drag["body-drag"].force_vector = [1, 1, 1]
report_defs.lift["body-lift"].force_vector = [1, 1, 1]
  

#######################################################################################
# AoA sweep
# =====================================================================================

alpha_list = [0, 5, 10]  # degrees

results_forces = []   
results_moments = []    
convergence_data = {}  

out_dir = os.path.expanduser('aa_mesh_independance_study/results')
os.makedirs(out_dir, exist_ok=True)
forces_moments_csv_path = os.path.join(out_dir, "forces_moments_vs_aoa.csv")

def append_row_to_csv(path, row_dict):
    file_exists = os.path.isfile(path)
    with open(path, mode="a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row_dict.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(row_dict)

def get_report_value(name):
    result = solver.settings.solution.report_definitions.compute(report_defs=[name])
    values = result[-1][name]
    numeric_values = [v for v in values if isinstance(v, (int, float))]
    return numeric_values[-1] if numeric_values else None

for alpha in alpha_list:

    print(f"\n=== Running AoA = {alpha} deg ===")

    farfield.momentum.flow_direction = (-np.cos(np.deg2rad(alpha)), np.sin(np.deg2rad(alpha)), 0.0)
    conv_file_name = os.path.join(out_dir, f"drag_conv_alpha_{alpha}.out")

    rf_name = f"drag-rf-{alpha}"
    report_files[rf_name] = {}
    report_files[rf_name].report_defs = ["body-drag"]
    report_files[rf_name].file_name = conv_file_name
    report_files[rf_name].print = True

    # --- Initialize ---
    initialize = Initialization(solver)
    initialize.compute_defaults(from_zone_name='farfield')
    initialize.standard_initialize()
    # initialize.fmg.fmg_initialize()

    # --- Run ---
    calculation = RunCalculation(solver)
    controls.courant_number = 1
    calculation.iterate(iter_count=100)
    controls.courant_number = 5
    calculation.iterate(iter_count=500)
    controls.courant_number = 8
    calculation.iterate(iter_count=1000)

    # --- Converged force values ---
    drag_val = get_report_value("body-drag")
    lift_val = get_report_value("body-lift")
    moment_val = get_report_value("body-moment")

    force_row = {"AoA": alpha, "Lift": lift_val, "Drag": drag_val, "Moment": moment_val}
    results_forces.append(force_row)
    append_row_to_csv(forces_moments_csv_path, force_row)   

    # Mach Plot
    graphics.contour["mach_contour_symmetry"] = {}
    mach_symmetry = solver.settings.results.graphics.contour["mach_contour_symmetry"]
    mach_symmetry.field = "mach-number"
    mach_symmetry.surfaces_list = ["symmetry"]

    mach_symmetry.display()

    views.restore_view(view_name="bottom")
    camera.zoom(factor=15)
    camera.pan(right=3.15, up=0)

    graphics.picture.save_picture(file_name=f"aa_mesh_independance_study/images/mach_{alpha}.png")
    print("Mach Plot Printed")

    ### Yplus Plot ###
    graphics.contour["y-plus_contour"] = {}
    yplus_contour = solver.settings.results.graphics.contour[
        "y-plus_contour"
    ]
    yplus_contour.field = "y-plus"
    yplus_contour.surfaces_list = zones
    yplus_contour.filled = True
    yplus_contour.node_values = True
    yplus_contour.display()

    views.restore_view(view_name="front")
    camera.zoom(factor=25)       
    camera.pan(right=-3.15, up=-3.1)   

    graphics_settings.picture.save_picture(file_name=f"aa_mesh_independance_study/images/yplus_{alpha}.png")
    print("yplus plot printed")

    views.restore_view(view_name="bottom")
    camera.zoom(factor=25)
    camera.pan(right=3.15, up=0)

    graphics_settings.picture.save_picture(file_name=f"aa_mesh_independance_study/images/yplus2_{alpha}.png")
    print("yplus plot printed")

    solver.settings.file.write(file_type = 'case-data', file_name = f"aa_mesh_independance_study/cruise_{alpha}")
    print('pepe')

    solver.exit()

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")