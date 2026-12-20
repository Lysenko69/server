import fluent_setup
import os
import sys
import time
import numpy as np
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *

BASE_DIR = "/home/dlysenko/simulations/TMT_lab_sweep"
BASE_CASE = f"{BASE_DIR}/axial-comp-base.cas"
DEG_PER_STEP = 1.5          # rotor angle advanced per time step [deg]
FULL_ROTATION = 2.5*360      # simulated rotation [deg]


def _surface_report(report_defs, report_files, out_dir, name, report_type,
                    surface, field=None, print_to_console=False):
    """Create a surface report definition and a report file for it."""
    report_defs.surface[name] = {}
    rd = report_defs.surface[name]
    rd.report_type = report_type
    rd.surface_names = surface
    if field is not None:
        rd.field = field

    report_files[name] = {}
    report_files[name].report_defs = [name]
    report_files[name].file_name = f"{out_dir}/{name}.out"
    report_files[name].print = print_to_console


def _expression_report(report_defs, report_files, out_dir, name, definition,
                       print_to_console=True):
    """Create a single-valued expression report and a report file for it."""
    report_defs.single_valued_expression.create(name=name)
    report_defs.single_valued_expression[name].definition = definition

    report_files[name] = {}
    report_files[name].report_defs = [name]
    report_files[name].file_name = f"{out_dir}/{name}.out"
    report_files[name].print = print_to_console


def run_case(rpm, mdot, outlet_pressure_atm=1.15, processor_count=4):
    """
    Run one transient sliding-mesh case of the axial compressor.

    Inputs
    ------
    rpm  : rotor speed [rev/min]
    mdot : inlet mass flow rate [kg/s]
    outlet_pressure_atm : outlet static pressure [atm] (default 1.15)

    The rotor turns DEG_PER_STEP degrees per time step until it completes
    one full revolution, so dt = DEG_PER_STEP / (6 * rpm) and the number of
    steps is 360 / DEG_PER_STEP, whatever the rpm is.

    Returns
    -------
    dict with the case folder and the path of every file generated.
    """
    start = time.time()

    # ---------------------------------------------------------------- folders
    case_name = f"rpm{rpm:g}_mdot{mdot:g}"
    case_dir = f"{BASE_DIR}/{case_name}"
    reports_dir = f"{case_dir}/reports"
    frames_dir = f"{case_dir}/frames"
    for d in (case_dir, reports_dir, frames_dir):
        os.makedirs(d, exist_ok=True)

    # ------------------------------------------------------------ time stepping
    omega = rpm * np.pi / 30.0                         # rad/s
    time_step_size = DEG_PER_STEP / (6.0 * rpm)        # s  (6*rpm = deg/s)
    time_step_count = int(round(FULL_ROTATION / DEG_PER_STEP))

    solver = pyfluent.launch_fluent(
        mode="solver",
        precision="double",
        processor_count=processor_count,
        cleanup_on_exit=True,
    )

    try:
        print(solver.get_fluent_version())
        solver.settings.file.read_case(file_name=BASE_CASE)

        graphics = Graphics(solver)
        graphics_settings = solver.settings.results.graphics
        graphics_settings.picture.x_resolution = 1920
        graphics_settings.picture.y_resolution = 1080
        views = graphics.views
        camera = views.camera

        # ------------------------------------------------------ solver setup
        general = General(solver)
        solver.settings.results.graphics.lighting.lighting_interpolation = "Gouraud"

        general.solver.type = "density-based-implicit"
        general.operating_conditions.operating_pressure = 0  # Pa

        setup = Setup(solver)
        setup.models.energy.enabled = True
        setup.materials.fluid["air"].density.option = "ideal-gas"

        units = solver.settings.setup.general.units_settings
        units.new_unit(quantity="pressure", units_name="atm",
                       scale_factor=1., offset=0.)
        units.new_unit(quantity="angular-velocity", units_name="rev/min",
                       scale_factor=1., offset=0.)

        # viscous = solver.settings.setup.models.viscous
        # viscous.model = "k-omega"
        # viscous.k_omega_model = "sst"
        # viscous.options.curvature_correction = True
        # viscous.options.compressibility_effects = True

        solver.settings.solution.methods.spatial_discretization.gradient_scheme = \
            "least-square-cell-based"
        solver.settings.setup.general.solver.time = "unsteady-2nd-order"
        solver.settings.solution.methods.transient_formulation = "unsteady-2nd-order"

        transient_controls = solver.settings.solution.run_calculation.transient_controls

        ref = solver.settings.setup.reference_values
        ref.pressure = 1
        ref.zone = "fluid-rotor"

        # ------------------------------------------------------ sliding mesh
        fluid_cell_zone = solver.settings.setup.cell_zone_conditions.fluid["fluid-rotor"]
        fluid_cell_zone.reference_frame.frame_motion = False
        fluid_cell_zone.mesh_motion.enable = True

        mm = fluid_cell_zone.mesh_motion
        mm.mgrid_omega = omega
        mm.moving_mesh_axis_origin = [0.0, 0.0, 0.0]
        mm.moving_mesh_axis_direction = [0.0, 0.0, 1.0]

        # ------------------------------------------------ boundary conditions
        bcs = solver.settings.setup.boundary_conditions
        bcs.set_zone_type(zone_list=["rotor-inlet"], new_type="mass-flow-inlet")

        inlet = bcs.mass_flow_inlet["rotor-inlet"]
        inlet.momentum.direction_specification = "Normal to Boundary"
        inlet.momentum.mass_flow_rate.value = mdot
        inlet.momentum.supersonic_gauge_pressure.value = 0.9 * 101325
        inlet.thermal.total_temperature.value = 300

        outlet = bcs.pressure_outlet["stator-outlet"]
        outlet.momentum.gauge_pressure.value = outlet_pressure_atm * 101325
        outlet.momentum.radial_equ_pressure_distribution = True
        outlet.thermal.backflow_total_temperature.value = 320

        # ------------------------------------------------------- residuals
        residuals = solver.settings.solution.monitor.residual.equations
        for eq in ["continuity", "energy", "x-velocity", "y-velocity",
                   "z-velocity"]: #, "k", "omega"
                               residuals[eq].absolute_criteria = 5e-4

        # --------------------------------------------------------- reports
        report_defs = solver.settings.solution.report_definitions
        report_files = solver.settings.solution.monitor.report_files

        _surface_report(report_defs, report_files, reports_dir, "tot_temp_inlet",
                        "surface-areaavg", "rotor-inlet", "total-temperature")
        _surface_report(report_defs, report_files, reports_dir, "tot_temp_outlet",
                        "surface-areaavg", "stator-outlet", "total-temperature")
        _surface_report(report_defs, report_files, reports_dir, "tot_press_inlet",
                        "surface-areaavg", "rotor-inlet", "total-pressure")
        _surface_report(report_defs, report_files, reports_dir, "tot_press_outlet",
                        "surface-areaavg", "stator-outlet", "total-pressure")
        _surface_report(report_defs, report_files, reports_dir, "mdot",
                        "surface-massflowrate", "stator-outlet")

        _expression_report(report_defs, report_files, reports_dir, "pressure_ratio",
                           "tot_press_outlet/tot_press_inlet")
        _expression_report(report_defs, report_files, reports_dir, "isent_eff",
                           "tot_temp_inlet*(pressure_ratio**((1.4-1)/1.4)-1)"
                           "/(tot_temp_outlet-tot_temp_inlet)")

        report_names = ["tot_temp_inlet", "tot_temp_outlet", "tot_press_inlet",
                        "tot_press_outlet", "mdot", "pressure_ratio", "isent_eff"]

        # ------------------------------------------------------ initialize
        initialize = Initialization(solver)
        initialize.compute_defaults(from_zone_name="rotor-inlet")
        initialize.standard_initialize()

        transient_controls.time_step_count = time_step_count
        transient_controls.time_step_size = time_step_size
        transient_controls.max_iter_per_time_step = 30

         # ------------------------------------- Pressure animation (every N steps)
        # Must be defined before calculate(): Fluent saves the frames while it runs.
        graphics.contour["total_pressure_contour_symmetry"] = {}
        tp = solver.settings.results.graphics.contour["total_pressure_contour_symmetry"]
        tp.field = "total-pressure"
        tp.surfaces_list = ["plane-contours"]
        tp.range_options.auto_range = True
        tp.display()

        views.restore_view(view_name="top")
        camera.zoom(factor=1.8)
        camera.pan(right=0.0, up=0.0)

        animations = solver.settings.solution.calculation_activity.solution_animations
        animations["total_pressure_contour_symmetry_animation"] = {}
        anim = animations["total_pressure_contour_symmetry_animation"]
        anim.animate_on = "total_pressure_contour_symmetry"
        anim.view = "top"
        anim.frequency_of = "time-step"
        anim.frequency = 5
        anim.storage_type = "png"
        anim.storage_dir = frames_dir

        # ------------------------------------- Velocity animation (every N steps)
        # Must be defined before calculate(): Fluent saves the frames while it runs.
        graphics.contour["velocity_magnitude_contour"] = {}
        vm = solver.settings.results.graphics.contour["velocity_magnitude_contour"]
        vm.field = "velocity-magnitude"
        vm.surfaces_list = ["plane-contours"]
        vm.range_options.auto_range = True
        vm.display()

        views.restore_view(view_name="top")
        camera.zoom(factor=1.8)
        camera.pan(right=0.0, up=0.0)

        animations = solver.settings.solution.calculation_activity.solution_animations
        animations["velocity_magnitude_contour_animation"] = {}
        anim = animations["velocity_magnitude_contour_animation"]
        anim.animate_on = "velocity_magnitude_contour"
        anim.view = "top"
        anim.frequency_of = "time-step"
        anim.frequency = 5
        anim.storage_type = "png"
        anim.storage_dir = frames_dir

          # ------------------------------------- Mach animation (every N steps)
        # Must be defined before calculate(): Fluent saves the frames while it runs.
        graphics.contour["mach_number_contour_symmetry"] = {}
        tp = solver.settings.results.graphics.contour["mach_number_contour_symmetry"]
        tp.field = "mach-number"
        tp.surfaces_list = ["plane-contours"]
        tp.range_options.auto_range = True
        tp.display()

        views.restore_view(view_name="top")
        camera.zoom(factor=1.8)
        camera.pan(right=0.0, up=0.0)

        animations = solver.settings.solution.calculation_activity.solution_animations
        animations["mach_number_contour_symmetry_animation"] = {}
        anim = animations["mach_number_contour_symmetry_animation"]
        anim.animate_on = "mach_number_contour_symmetry"
        anim.view = "top"
        anim.frequency_of = "time-step"
        anim.frequency = 5
        anim.storage_type = "png"
        anim.storage_dir = frames_dir

        # ------------------------------------- Static Pressure animation (every N steps)
        # Must be defined before calculate(): Fluent saves the frames while it runs.
        graphics.contour["pressure_contour_symmetry"] = {}
        tp = solver.settings.results.graphics.contour["pressure_contour_symmetry"]
        tp.field = "pressure"
        tp.surfaces_list = ["plane-contours"]
        tp.range_options.auto_range = True
        tp.display()

        views.restore_view(view_name="top")
        camera.zoom(factor=1.8)
        camera.pan(right=0.0, up=0.0)

        animations = solver.settings.solution.calculation_activity.solution_animations
        animations["pressure_contour_symmetry_animation"] = {}
        anim = animations["pressure_contour_symmetry_animation"]
        anim.animate_on = "pressure_contour_symmetry"
        anim.view = "top"
        anim.frequency_of = "time-step"
        anim.frequency = 5
        anim.storage_type = "png"
        anim.storage_dir = frames_dir


        # ----------------------------------------------------------- solve
        calculation = RunCalculation(solver)
        calculation.calculate()

        # ------------------------------------------------- case and data
        case_base = f"{case_dir}/{case_name}"
        solver.settings.file.write(file_name=f"{case_base}.cas.h5",
                                   file_type="case-data")
    finally:
        solver.exit()

    elapsed = time.time() - start
    print(f"{case_name}: total execution time {elapsed:.2f} s")

    return {
        "case_dir": case_dir,
        "reports": {n: f"{reports_dir}/{n}.out" for n in report_names},
        "case_file": f"{case_base}.cas.h5",
        "data_file": f"{case_base}.dat.h5",
        "time_step_size_s": time_step_size,
        "time_step_count": time_step_count,
        "elapsed_s": elapsed,
    }

if __name__ == "__main__":
    run_case(float(sys.argv[1]), float(sys.argv[2]))