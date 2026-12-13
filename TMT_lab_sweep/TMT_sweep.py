import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import numpy as np
import pandas as pd
import time

start = time.time()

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
print("Successfully switched to solver")

solver.settings.file.read_case(file_name = 'TMT_lab_sweep/axial-comp-base.cas')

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

solver.settings.results.graphics.lighting.lighting_interpolation = "Gouraud"

solver_general_settings.solver.type = "density-based-implicit"
solver_general_settings.operating_conditions.operating_pressure = 0 #Pa

setup = Setup(solver)
setup.models.energy.enabled = True

air = setup.materials.fluid["air"]
air.density.option = "ideal-gas"

#Set units
solver.settings.setup.general.units_settings.new_unit(quantity = 'pressure', units_name = 'atm', scale_factor = 1., offset = 0.)
solver.settings.setup.general.units_settings.new_unit(quantity = 'angular-velocity', units_name = 'rev/min', scale_factor = 1., offset = 0.)

solver.settings.setup.models.viscous.model = "k-omega"
solver.settings.setup.models.viscous.k_omega_model = "sst"
solver.settings.setup.models.viscous.options.curvature_correction = True
solver.settings.setup.models.viscous.options.compressibility_effects = True

solver.settings.solution.methods.spatial_discretization.gradient_scheme = "least-square-cell-based"
solver.settings.setup.general.solver.time = "unsteady-2nd-order"  
solver.settings.solution.methods.transient_formulation = "unsteady-2nd-order"

controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

ref = solver.settings.setup.reference_values
ref.pressure = 1
ref.zone = "fluid-rotor"     


#######################################################################################
# Configure Sliding Mesh 
# =====================================================================================
fluid_cell_zone = solver.settings.setup.cell_zone_conditions.fluid["fluid-rotor"]

fluid_cell_zone.reference_frame.frame_motion = False
fluid_cell_zone.mesh_motion.enable = True

mm = fluid_cell_zone.mesh_motion
mm.mgrid_omega = 37500 * np.pi /30 #rev/min to rad/s
mm.moving_mesh_axis_origin = [0.0, 0.0, 0.0]
mm.moving_mesh_axis_direction = [0.0, 0.0, 1.0]

#######################################################################################
# Configure Boundary Conditions
# =====================================================================================

bcs = solver.settings.setup.boundary_conditions
bcs.set_zone_type(zone_list=["rotor-inlet"], new_type="mass-flow-inlet")

inlet = bcs.mass_flow_inlet["rotor-inlet"]
inlet.momentum.direction_specification = "Normal to Boundary"
inlet.momentum.mass_flow_rate.value = 0.20                          
inlet.momentum.supersonic_gauge_pressure.value = 0.9 * 101325 # atm to Pa     
inlet.thermal.total_temperature.value = 300                               

outlet = bcs.pressure_outlet["stator-outlet"]
outlet.momentum.gauge_pressure.value = 1.15 * 101325 # atm to Pa                       
outlet.momentum.radial_equ_pressure_distribution = True 
outlet.thermal.backflow_total_temperature.value = 320     

#######################################################################################
# Set Residuals
# =====================================================================================

solver.settings.solution.monitor.residual.equations["continuity"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["energy"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["x-velocity"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["y-velocity"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["z-velocity"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["k"].absolute_criteria = 5e-4
solver.settings.solution.monitor.residual.equations["omega"].absolute_criteria = 5e-4

#######################################################################################
# Set Reports
# =====================================================================================

report_defs = solver.settings.solution.report_definitions
report_files = solver.settings.solution.monitor.report_files
out_dir = "/home/dlysenko/simulations/TMT_lab_sweep/reports"

# --- Area-Weighted Total Inlet Temperature ---
report_defs.surface["tot_temp_inlet"] = {}
report_defs.surface["tot_temp_inlet"].report_type = "surface-areaavg"
report_defs.surface["tot_temp_inlet"].field = "total-temperature"
report_defs.surface["tot_temp_inlet"].surface_names = "rotor-inlet"

report_files["tot_temp_inlet"] = {}
report_files["tot_temp_inlet"].report_defs = ["tot_temp_inlet"]
report_files["tot_temp_inlet"].file_name = f"{out_dir}/tot_temp_inlet.out"
report_files["tot_temp_inlet"].print = False

# --- Area-Weighted Total Outlet Temperature ---

report_defs.surface["tot_temp_outlet"] = {}
report_defs.surface["tot_temp_outlet"].report_type = "surface-areaavg"
report_defs.surface["tot_temp_outlet"].field = "total-temperature"
report_defs.surface["tot_temp_outlet"].surface_names = "stator-outlet"

report_files["tot_temp_outlet"] = {}
report_files["tot_temp_outlet"].report_defs = ["tot_temp_outlet"]
report_files["tot_temp_outlet"].file_name = f"{out_dir}/tot_temp_outlet.out"
report_files["tot_temp_outlet"].print = False

# --- Area-Weighted Total Inlet Pressure ---
report_defs.surface["tot_press_inlet"] = {}
report_defs.surface["tot_press_inlet"].report_type = "surface-areaavg"
report_defs.surface["tot_press_inlet"].field = "total-pressure"
report_defs.surface["tot_press_inlet"].surface_names = "rotor-inlet"

report_files["tot_press_inlet"] = {}
report_files["tot_press_inlet"].report_defs = ["tot_press_inlet"]
report_files["tot_press_inlet"].file_name = f"{out_dir}/tot_press_inlet.out"
report_files["tot_press_inlet"].print = False

# --- Area-Weighted Total Outlet Pressure ---

report_defs.surface["tot_press_outlet"] = {}
report_defs.surface["tot_press_outlet"].report_type = "surface-areaavg"
report_defs.surface["tot_press_outlet"].field = "total-pressure"
report_defs.surface["tot_press_outlet"].surface_names = "stator-outlet"

report_files["tot_press_outlet"] = {}
report_files["tot_press_outlet"].report_defs = ["tot_press_outlet"]
report_files["tot_press_outlet"].file_name = f"{out_dir}/tot_press_outlet.out"
report_files["tot_press_outlet"].print = False

# --- Mass Flow Rate ---
report_defs.surface["mdot"] = {}
report_defs.surface["mdot"].report_type = "surface-massflowrate"
report_defs.surface["mdot"].surface_names = "stator-outlet"

report_files["mdot"] = {}
report_files["mdot"].report_defs = ["mdot"]
report_files["mdot"].file_name = f"{out_dir}/mdot.out"
report_files["mdot"].print = False


# --- Pressure Ratio ---
report_defs.single_valued_expression.create(name="pressure_ratio")
report_defs.single_valued_expression["pressure_ratio"].definition = "tot_press_outlet/tot_press_inlet"
report_files["pressure_ratio"] = {}
report_files["pressure_ratio"].report_defs = ["pressure_ratio"]
report_files["pressure_ratio"].file_name = f"{out_dir}/pressure_ratio.out"
report_files["pressure_ratio"].print = True

# --- Eff total to total ---
report_defs.single_valued_expression.create(name="isent_eff")
report_defs.single_valued_expression["isent_eff"].definition = "tot_temp_inlet*(pressure_ratio**((1.4-1)/1.4)-1)/(tot_temp_outlet-tot_temp_inlet)"
report_files["isent_eff"] = {}
report_files["isent_eff"].report_defs = ["isent_eff"]
report_files["isent_eff"].file_name = f"{out_dir}/isent_eff.out"
report_files["isent_eff"].print = True


#######################################################################################
# Initialize
# =====================================================================================

initialize = Initialization(solver)
initialize.compute_defaults(from_zone_name='rotor-inlet')
initialize.standard_initialize()

transient_controls.time_step_count = 1000
transient_controls.time_step_size = 6.66666e-6
transient_controls.max_iter_per_time_step = (30)

calculation = RunCalculation(solver)
calculation.calculate()


#######################################################################################
# Plot stuff
# =====================================================================================

graphics.contour["total_pressure_contour_symmetry"] = {}
total_pressure_symmetry = solver.settings.results.graphics.contour["total_pressure_contour_symmetry"]
total_pressure_symmetry.field = "total-pressure"
total_pressure_symmetry.surfaces_list = ["plane-contours"] 
total_pressure_symmetry.range_options.auto_range = True
total_pressure_symmetry.display()

graphics.picture.save_picture(file_name=f"TMT_lab_sweep/frames/pres1.png")

solver.settings.file.write(
    file_name="TMT_lab_sweep/axial-comp-test1.cas.h5", file_type="case-data"
)

solver.exit()

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")