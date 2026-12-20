"""
run_case.py
===========
One steady PyFluent case as a function of angle of attack and Reynolds number.

    from run_case import run_case
    out = run_case(aoa=5.0, re=30000)
    print(out["cl"], out["cd"], out["cm"])

The inlet Mach number is derived from Re. The mesh is built separately and only
loaded here. Every case writes to its own results folder.
"""

import os
import time
import numpy as np
import fluent_setup  # noqa: F401  (local helper module)
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *  # noqa: F401,F403


# ======================================================================================
# Constants (edit here; main.py imports them so both scripts always agree)
# ======================================================================================

CHORD = 0.1            # m
P_OP = 101325          # Pa
T_REF = 300            # K
R_AIR = 287.05         # J/(kg K)
GAMMA = 1.4

RHO = P_OP / (R_AIR * T_REF)            # kg/m^3, freestream density
MU = 1.85e-5                            # Pa s, freestream viscosity (at T_REF)
S_SUTH = 110.56                         # K, Sutherland constant for air
A_REF = np.sqrt(GAMMA * R_AIR * T_REF)  # m/s, freestream speed of sound

MESH_FILE = r"static_coeff_test1/airfoil.msh.h5"   # relative to the working directory
RESULTS_ROOT = r"/home/dlysenko/simulations/static_coeff_test1/results"

# Moment reference point: quarter chord, assuming the leading edge is at x = 0.
MOMENT_CENTER = [0.25 * CHORD, 0.0, 0.0]

# Fluent's z-moment is positive counter-clockwise; nose-up is clockwise here.
CM_SIGN = -1.0

# Iterations: up to N_ITER at Courant 1, then up to N_ITER + N_EXTRA at Courant 5.
# The residual criteria can stop either stage earlier.
N_ITER = 2300
N_EXTRA = 2000
N_AVG = 20             # coefficients are averaged over the last N_AVG iterations


# ======================================================================================
# Helpers
# ======================================================================================

def re_to_velocity(re):
    """Freestream speed in m/s for a given Reynolds number."""
    return re * MU / (RHO * CHORD)


def _read_report_file(path, n_avg):
    """Mean and standard deviation of the last n_avg values of a Fluent report file."""
    values = []
    with open(path) as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2:
                try:
                    float(parts[0])              # iteration number; skips the header lines
                    values.append(float(parts[-1]))
                except ValueError:
                    continue
    if not values:
        raise RuntimeError(f"No data found in {path}")
    tail = np.array(values[-n_avg:])
    return tail.mean(), tail.std()


def _close_session(solver):
    """Close the Fluent session and make sure the processes are really gone."""
    try:
        solver.exit(timeout=60, timeout_force=True)   # graceful, then forced after 60 s
    except TypeError:
        solver.exit()                                  # older PyFluent without these options
    except Exception as exc:
        print(f"     solver.exit() raised: {exc}", flush=True)
    try:
        solver.force_exit()                            # no-op if it already exited cleanly
    except Exception:
        pass


FLUENT_PATTERN = "ansys_inc"   # every Fluent process has the install path in its command line


def _fluent_pids():
    """PIDs of all running Fluent processes (Linux), excluding this Python process."""
    import subprocess
    try:
        out = subprocess.run(["pgrep", "-f", FLUENT_PATTERN], capture_output=True, text=True)
        return {int(p) for p in out.stdout.split()} - {os.getpid()}
    except Exception:
        return set()


def _is_alive(pid):
    """True if the process exists and is not just a zombie (zombies hold no memory)."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def _kill_new_fluent_processes(baseline):
    """
    Kill every Fluent process that did not exist before this case started.
    Returns the number of processes that had to be killed.
    Not safe if other Fluent cases are started while this one is running.
    """
    import signal
    leftovers = {p for p in _fluent_pids() - baseline if _is_alive(p)}
    n_found = len(leftovers)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid in leftovers:
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        time.sleep(3)
        leftovers = {p for p in leftovers if _is_alive(p)}
        if not leftovers:
            break
    return n_found


# ======================================================================================
# The case
# ======================================================================================

def run_case(aoa, re, n_iter=N_ITER, results_root=RESULTS_ROOT, processor_count=4):
    """
    Run one steady case and return a dict with the coefficients.

    aoa : angle of attack in degrees
    re  : Reynolds number based on CHORD, RHO and MU
    Returns: aoa, re, velocity, cl, cd, cm, cl_scatter, time_s
    cl_scatter is the standard deviation of Cl over the averaging window.
    A large value means the case did not settle (typical near and after stall).
    """
    if pyfluent is None:
        raise ImportError("PyFluent is not available. Install it, or run main.py with --mock.")

    start = time.time()
    velocity = re_to_velocity(re)
    mach = velocity / A_REF
    alpha = np.deg2rad(aoa)

    case_dir = os.path.join(results_root, f"aoa_{aoa:+06.2f}_Re_{re:.0f}")
    os.makedirs(case_dir, exist_ok=True)

    files = {
        "drag": os.path.join(case_dir, "body-drag.out"),
        "lift": os.path.join(case_dir, "body-lift.out"),
        "moment": os.path.join(case_dir, "body-moment.out"),
    }
    # Remove output from an earlier run of this case so old data is never read back.
    for path in files.values():
        if os.path.exists(path):
            os.remove(path)

    baseline_pids = _fluent_pids()   # Fluent processes that existed before this case

    solver = pyfluent.launch_fluent(
        mode="solver",
        precision="double",
        processor_count=processor_count,
        dimension=2,
        cleanup_on_exit=True,
    )

    try:
        solver.tui.file.read_case(MESH_FILE)
        solver.settings.mesh.check()

        # --- General settings ---------------------------------------------------------
        general = General(solver)
        general.solver.type = "pressure-based"
        general.operating_conditions.operating_pressure = P_OP

        # --- Material: ideal gas (needed by the far field), Sutherland viscosity ------
        setup = Setup(solver)
        setup.models.energy.enabled = True
        setup.materials.fluid["air"].density = {"option": "ideal-gas"}

        # mu(T) = MU * (T/T_REF)^1.5 * (T_REF + S)/(T + S), so mu = MU in the far field
        viscosity = setup.materials.fluid["air"].viscosity
        viscosity.option = "sutherland"
        viscosity.sutherland.option = "three-coefficient-method"
        viscosity.sutherland.reference_viscosity = MU
        viscosity.sutherland.reference_temperature = T_REF
        viscosity.sutherland.effective_temperature = S_SUTH

        # --- Boundary conditions ------------------------------------------------------
        farfield = solver.settings.setup.boundary_conditions.pressure_far_field["farfield"]
        farfield.momentum.flow_direction = (np.cos(alpha), np.sin(alpha), 0.0)
        farfield.momentum.mach_number.value = mach
        farfield.momentum.gauge_pressure.value = 0.0
        farfield.thermal.temperature.value = T_REF

        farfield.turbulence.turbulence_specification = "Intensity and Viscosity Ratio"
        farfield.turbulence.turbulent_intensity = 0.0007   # fraction, = 0.07 %
        farfield.turbulence.turbulent_viscosity_ratio = 5

        # --- Turbulence ---------------------------------------------------------------
        viscous = solver.settings.setup.models.viscous
        viscous.model = "k-omega"
        viscous.k_omega_model = "sst"
        viscous.options.curvature_correction = True
        viscous.options.compressibility_effects = True

        # --- Reports (forces and moment, not Fluent's coefficients) -------------------
        zones = ["airfoil", "airfoil_back"]
        report_defs = solver.settings.solution.report_definitions
        report_files = solver.settings.solution.monitor.report_files

        report_defs.drag["body-drag"] = {}
        report_defs.drag["body-drag"].zones = zones
        report_defs.drag["body-drag"].force_vector = [np.cos(alpha), np.sin(alpha), 0.0]
        report_defs.drag["body-drag"].report_output_type = "Drag Force"

        report_defs.lift["body-lift"] = {}
        report_defs.lift["body-lift"].zones = zones
        report_defs.lift["body-lift"].force_vector = [-np.sin(alpha), np.cos(alpha), 0.0]
        report_defs.lift["body-lift"].report_output_type = "Lift Force"

        report_defs.moment["body-moment"] = {}
        report_defs.moment["body-moment"].zones = zones
        report_defs.moment["body-moment"].mom_center = MOMENT_CENTER
        report_defs.moment["body-moment"].mom_axis = [0.0, 0.0, 1.0]
        report_defs.moment["body-moment"].report_output_type = "Moment"

        for key, path in files.items():
            name = f"body-{key}"
            report_files[f"{name}-file"] = {}
            report_files[f"{name}-file"].report_defs = [name]
            report_files[f"{name}-file"].file_name = path
            report_files[f"{name}-file"].print = True
            report_files[f"{name}-file"].active = True

        # --- Convergence criteria -----------------------------------------------------
        equations = solver.settings.solution.monitor.residual.equations
        for eq in ["continuity", "x-velocity", "y-velocity", "energy", "k", "omega"]:
            equations[eq].absolute_criteria = 5e-5

        # --- Initialise and solve -----------------------------------------------------
        initialize = Initialization(solver)
        initialize.compute_defaults(from_zone_name="farfield")
        initialize.standard_initialize()

        controls = Controls(solver)
        calculation = RunCalculation(solver)
        # controls.courant_number = 1
        calculation.iterate(iter_count=n_iter)
        # controls.courant_number = 5
        # calculation.iterate(iter_count=n_iter + N_EXTRA)

    finally:
        # Exiting first makes sure Fluent has flushed the report files to disk.
        _close_session(solver)
        time.sleep(2)
        n_killed = _kill_new_fluent_processes(baseline_pids)
        print(f"     Fluent processes left after exit(): {n_killed} (killed)"
              f" | total Fluent processes now: {len(_fluent_pids())}", flush=True)

    # --- Forces -> coefficients -------------------------------------------------------
    # Fluent 2D forces are per unit depth (1 m).
    q = 0.5 * RHO * velocity ** 2
    lift, lift_std = _read_report_file(files["lift"], N_AVG)
    drag, _ = _read_report_file(files["drag"], N_AVG)
    moment, _ = _read_report_file(files["moment"], N_AVG)

    return {
        "aoa": aoa,
        "re": re,
        "velocity": velocity,
        "cl": lift / (q * CHORD),
        "cd": drag / (q * CHORD),
        "cm": CM_SIGN * moment / (q * CHORD ** 2),
        "cl_scatter": lift_std / (q * CHORD),
        "time_s": time.time() - start,
    }


if __name__ == "__main__":
    # Quick single-case test:  python run_case.py
    print(run_case(aoa=15.0, re=1e5))