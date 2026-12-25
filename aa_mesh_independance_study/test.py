import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
import os
import glob
import csv
import time
from farfield1 import farfield1

s = 0.8
M = 1.2

p_inf, T_inf , mu_inf = farfield1(M)

start = time.time()
mesh_filename = f"aa_mesh_independance_study/Cruise_half_body_s{s}.msh.h5"

os.makedirs("aa_mesh_independance_study/images", exist_ok=True)
os.makedirs("aa_mesh_independance_study/results", exist_ok=True)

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
solver_general_settings.operating_conditions.operating_pressure = p_inf #Pa

setup = Setup(solver)
setup.models.energy.enabled = True
setup.materials.fluid["air"].density = {"option": "ideal-gas"}
setup.materials.fluid["air"].viscosity.option = "sutherland"

farfield = solver.settings.setup.boundary_conditions.pressure_far_field["farfield"]
symmetry = SymmetryBoundary(solver, name='symmetry')

farfield.momentum.mach_number.value = M
farfield.momentum.gauge_pressure.value = 0
farfield.thermal.temperature.value = T_inf #K

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"
solver.settings.setup.models.viscous.options.curvature_correction = True
solver.settings.setup.models.viscous.options.compressibility_effects = True

methods = solver.settings.solution.methods
methods.high_speed_numerics.enable = True

# ##### ONLY FOR TRANSONIC???
# solver.tui.solve.set.flux_type(1)
# methods.gradient_scheme = "green-gauss-node-based"  # smoother shock capturing than cell-based

# print("Flux type state:", solver.settings.solution.methods.flux_type.get_state())
# print("Gradient scheme:", solver.settings.solution.methods.gradient_scheme.get_state())

# solver.tui.solve.set.nb_gradient_boundary_option("yes", "yes")

#######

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
    'wing_tip'
]

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files

# --- Drag report ---
report_defs.drag["body-drag"] = {}
report_defs.drag["body-drag"].zones = zones
report_defs.drag["body-drag"].report_output_type = "Drag Force"

# --- Lift report ---
report_defs.lift["body-lift"] = {}
report_defs.lift["body-lift"].zones = zones
report_defs.lift["body-lift"].report_output_type = "Lift Force"

# --- Moment report at puntita ---
report_defs.moment["body-moment"] = {}
report_defs.moment["body-moment"].zones = zones
report_defs.moment["body-moment"].report_output_type = "Moment"
report_defs.moment["body-moment"].mom_center = [0.0, 0.0, 0.0]
report_defs.moment["body-moment"].mom_axis = [0.0, 1.0, 0.0]

ref = solver.settings.setup.reference_values
ref.compute(from_zone_type="pressure-far-field", from_zone_name="farfield")

#######################################################################################
# AoA sweep
# =====================================================================================

alpha_list = [5]  # degrees

results_forces = []   
results_moments = []    
convergence_data = {}  

out_dir = os.path.expanduser('aa_mesh_independance_study/results')
os.makedirs(out_dir, exist_ok=True)
forces_moments_csv_path = os.path.join(out_dir, f"forces_moments_vs_aoa_s{s}_M{M}.csv")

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

def run_until_converged(max_iter=2000, step=50, tol=0.005, window=2):
    """Stop when drag, lift and moment have levelled off over `window * step` iters."""
    calculation = RunCalculation(solver)
    names = ["body-drag", "body-lift", "body-moment"]
    history = {name: [] for name in names}
    c_ref = 0.2464  # mean aerodynamic chord [m]

    for done in range(step, max_iter + 1, step):
        calculation.iterate(iter_count=step)
        for name in names:
            history[name].append(get_report_value(name))

        if len(history["body-drag"]) < window:
            continue

        drag = abs(history["body-drag"][-1])
        floors = {"body-drag": 1e-9, "body-lift": max(drag, 1e-9), "body-moment": max(drag * c_ref, 1e-9)}

        variation, ok = {}, True
        for name in names:
            last = history[name][-window:]
            scale = max(abs(last[-1]), floors[name])
            variation[name] = (max(last) - min(last)) / scale
            ok = ok and variation[name] <= tol

        print(", ".join(f"{n}: {v:.2%}" for n, v in variation.items()))
        if ok:
            print(f"Converged after {done} extra iterations")
            return {n: float(np.mean(history[n][-window:])) for n in names}, True

    print(f"WARNING: not converged after {max_iter} extra iterations — returning cycle average")
    avg_window = min(len(history["body-drag"]), window)
    return {n: float(np.mean(history[n][-avg_window:])) for n in names}, False


for alpha in alpha_list:

    print(f"\n=== Running AoA = {alpha} deg ===")

    farfield.momentum.flow_direction = (-np.cos(np.deg2rad(alpha)), 0.0, -np.sin(np.deg2rad(alpha)))
    conv_file_name = os.path.join(out_dir, f"drag_conv_alpha_{alpha}_s{s}_M{M}.out")
    report_defs.drag["body-drag"].force_vector = [-np.cos(np.deg2rad(alpha)), 0.0, -np.sin(np.deg2rad(alpha))]
    report_defs.lift["body-lift"].force_vector = [np.sin(np.deg2rad(alpha)), 0.0, -np.cos(np.deg2rad(alpha))]


    rf_name = f"drag-rf-{alpha}"
    report_files[rf_name] = {}
    report_files[rf_name].report_defs = ["body-drag", "body-lift", "body-moment"]
    report_files[rf_name].file_name = conv_file_name
    report_files[rf_name].print = True

    # --- Initialize ---
    initialize = Initialization(solver)
    initialize.compute_defaults(from_zone_name='farfield')
    initialize.standard_initialize()
    # initialize.fmg.fmg_initialize()

        # --- Run ---
    calculation = RunCalculation(solver)
    controls.courant_number = 1.0
    calculation.iterate(iter_count=100)
    controls.courant_number = 5.0
    calculation.iterate(iter_count=200)
    controls.courant_number = 10.0
    calculation.iterate(iter_count=200)
    
    forces, converged = run_until_converged()
    drag_val = forces["body-drag"]
    lift_val = forces["body-lift"]
    moment_val = forces["body-moment"]

    del report_files[rf_name]   # stop logging into this alpha's file

    # # 1. What type is the report set to?
    # print(report_defs.drag["body-drag"].report_output_type())

    # # 2. Independent check: Fluent's own force report
    # a = np.deg2rad(alpha)
    # solver.tui.report.forces.wall_forces(
    #     "yes", float(-np.cos(a)), 0.0, float(-np.sin(a)), "no"
    # )
    # print(f"Report definition drag: {drag_val}")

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

    graphics.picture.save_picture(file_name=f"aa_mesh_independance_study/images/mach_{alpha}_s{s}_M{M}.png")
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

    graphics_settings.picture.save_picture(file_name=f"aa_mesh_independance_study/images/yplus_{alpha}_s{s}_M{M}.png")
    print("yplus plot printed")

    views.restore_view(view_name="bottom")
    camera.zoom(factor=25)
    camera.pan(right=3.15, up=0)

    graphics_settings.picture.save_picture(file_name=f"aa_mesh_independance_study/images/yplus2_{alpha}_s{s}_M{M}.png")
    print("yplus plot printed")

    ### Cp Plot, side view ###
    graphics.contour["cp_contour"] = {}
    cp_contour = solver.settings.results.graphics.contour["cp_contour"]
    cp_contour.field = "pressure-coefficient"
    cp_contour.surfaces_list = zones
    cp_contour.filled = True
    cp_contour.node_values = True
    cp_contour.display()

    views.restore_view(view_name="bottom")
    camera.zoom(factor=25)
    camera.pan(right=3.15, up=0)

    graphics.picture.save_picture(file_name=f"aa_mesh_independance_study/images/cp_{alpha}_s{s}_M{M}.png")
    print("Cp plot printed")

    solver.settings.file.write(file_type = 'case-data', file_name = f"aa_mesh_independance_study/cruise_{alpha}_s{s}_M{M}")
    print('pepe')


solver.exit()
end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")