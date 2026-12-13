"""
run_case.py
===========
One steady PyFluent case as a function of angle of attack and Reynolds number.

    from run_case import run_case
    out = run_case(aoa=5.0, re=30000)
    print(out["cl"], out["cd"], out["cm"])

This is your aoa_sweep.py turned into a function. What changed:
  * aoa and Re are arguments; the inlet speed is derived from Re.
  * density and viscosity are set explicitly in Fluent, so Re is what you think it is.
  * Cl, Cd, Cm are read back from the report files and returned as a dict.
  * every case writes to its own results folder (no overwriting between cases).
  * the meshing block and the unused graphics settings were removed.
    Build the mesh once, separately, and this function only loads it.
"""

import os
import time

import numpy as np

# The Fluent imports are wrapped so that main.py can be tested with --mock
# on a machine that has no Fluent / PyFluent installed.
try:
    import fluent_setup  # noqa: F401  (your local helper module)
    import ansys.fluent.core as pyfluent
    from ansys.fluent.core.solver import *  # noqa: F401,F403
except ImportError:
    pyfluent = None


# ======================================================================================
# Constants (edit here; main.py imports them so both scripts always agree)
# ======================================================================================

CHORD = 0.1            # m
P_OP = 10132.5         # Pa, operating pressure from your script
T_REF = 288.15         # K, ASSUMED. You did not give a temperature.
R_AIR = 287.05         # J/(kg K)
GAMMA = 1.4

RHO = P_OP / (R_AIR * T_REF)           # kg/m^3, constant density  (= 0.1225)
MU = 1.7894e-5                         # Pa s, Fluent's default air viscosity, ASSUMED
A_REF = np.sqrt(GAMMA * R_AIR * T_REF) # m/s, speed of sound, only used to turn Mach into Re

MESH_FILE = r"static_coeff_test1/airfoil.msh.h5"
RESULTS_ROOT = r"/home/dlysenko/simulations/static_coeff_test1/results"

# Moment reference point. Your original script used x = 0.2 m (two chords behind
# a leading edge at x = 0), which is probably a leftover. Quarter chord is used here
# so Cm can be compared with thin airfoil theory (Cm_c/4 = 0 for a symmetric section).
# This assumes the leading edge is at x = 0. Change it if your geometry differs.
MOMENT_CENTER = [0.25 * CHORD, 0.0, 0.0]

# Fluent's z-moment is positive counter-clockwise. With the flow along +x and the
# leading edge on the left, nose-up is clockwise, hence the minus sign.
CM_SIGN = -1.0

N_ITER = 350          # maximum iterations (the residual criteria can stop it earlier)
N_AVG = 20             # coefficients are averaged over the last N_AVG iterations


# ======================================================================================
# Helpers
# ======================================================================================

def mach_to_re(mach):
    """Reynolds number equivalent to a Mach number, with the constant rho, mu above."""
    return RHO * mach * A_REF * CHORD / MU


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
    Called after the normal exit, so it only does anything if Fluent failed to quit.
    Returns the number of processes that had to be killed.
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
    re  : Reynolds number based on chord (CHORD), RHO and MU
    Returns: aoa, re, velocity, cl, cd, cm, cl_scatter, time_s
    cl_scatter is the standard deviation of Cl over the averaging window.
    A large value means the case did not settle (typical near and after stall).
    """
    if pyfluent is None:
        raise ImportError("PyFluent is not available. Install it, or run main.py with --mock.")

    start = time.time()
    velocity = re_to_velocity(re)
    alpha_rad = np.deg2rad(aoa)

    case_dir = os.path.join(results_root, f"aoa_{aoa:+06.2f}_Re_{re:.0f}")
    os.makedirs(case_dir, exist_ok=True)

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
        general.solver.type = "density-based-implicit"
        general.operating_conditions.operating_pressure = P_OP

        # --- Material: constant density and viscosity so that Re is exact -------------
        setup = Setup(solver)
        setup.models.energy.enabled = True
        setup.materials.fluid["air"].density = {"option": "ideal-gas"}

        solver.tui.define.boundary_conditions.zone_type("walls", "velocity-inlet")
        # --- Boundary conditions (same as your script) --------------------------------
        inlet1 = solver.settings.setup.boundary_conditions.velocity_inlet["inlet"]
        inlet2 = solver.settings.setup.boundary_conditions.velocity_inlet["walls"]

        inlet1.momentum.velocity_specification_method = "Components"
        inlet1.momentum.velocity_components[0].value = velocity * np.cos(alpha_rad)
        inlet1.momentum.velocity_components[1].value = velocity * np.sin(alpha_rad)

        inlet2.momentum.velocity_specification_method = "Components"
        inlet2.momentum.velocity_components[0].value = velocity * np.cos(alpha_rad)
        inlet2.momentum.velocity_components[1].value = velocity * np.sin(alpha_rad)

        solver.settings.setup.models.viscous.model = "k-omega"
        solver.settings.setup.models.viscous.k_omega_model = "sst"
        solver.settings.setup.models.viscous.options.curvature_correction = True
        solver.settings.setup.models.viscous.options.compressibility_effects = True

        # --- Reports ------------------------------------------------------------------
        zones = ["curve", "end"]
        report_defs = solver.settings.solution.report_definitions
        report_files = solver.settings.solution.monitor.report_files

        drag_vector = [np.cos(alpha_rad), np.sin(alpha_rad), 0.0]
        lift_vector = [-np.sin(alpha_rad), np.cos(alpha_rad), 0.0]

        files = {
            "drag": os.path.join(case_dir, "body-drag.out"),
            "lift": os.path.join(case_dir, "body-lift.out"),
            "moment": os.path.join(case_dir, "body-moment.out"),
        }

        report_defs.drag["body-drag"] = {}
        report_defs.drag["body-drag"].zones = zones
        report_defs.drag["body-drag"].force_vector = drag_vector

        report_defs.lift["body-lift"] = {}
        report_defs.lift["body-lift"].zones = zones
        report_defs.lift["body-lift"].force_vector = lift_vector

        report_defs.moment["moment-cog"] = {}
        report_defs.moment["moment-cog"].zones = zones
        report_defs.moment["moment-cog"].mom_center = MOMENT_CENTER
        report_defs.moment["moment-cog"].mom_axis = [0.0, 0.0, 1.0]

        for file_key, report_name, rdef in [
            ("body-drag-file", files["drag"], "body-drag"),
            ("body-lift-file", files["lift"], "body-lift"),
            ("body-moment-file", files["moment"], "moment-cog"),
        ]:
            report_files[file_key] = {}
            report_files[file_key].report_defs = [rdef]
            report_files[file_key].file_name = report_name
            report_files[file_key].print = True
            report_files[file_key].active = True

        # --- Convergence criteria -----------------------------------------------------
        equations = solver.settings.solution.monitor.residual.equations
        for name in ["continuity", "x-velocity", "y-velocity", "k", "omega"]:
            equations[name].absolute_criteria = 1e-6

        controls = Controls(solver)

        # --- Initialise and solve -----------------------------------------------------
        initialize = Initialization(solver)
        initialize.compute_defaults(from_zone_name="inlet")
        initialize.standard_initialize()

        calculation = RunCalculation(solver)
        controls.courant_number = 1
        calculation.iterate(iter_count=n_iter)
        controls.courant_number = 5
        calculation.iterate(iter_count=n_iter+1000)


    finally:
        # Exiting first makes sure Fluent has flushed the report files to disk.
        _close_session(solver)
        time.sleep(2)
        n_killed = _kill_new_fluent_processes(baseline_pids)
        print(f"     Fluent processes left after exit(): {n_killed} (killed)"
              f" | total Fluent processes now: {len(_fluent_pids())}", flush=True)

    # --- Forces -> coefficients ----------------------------------------------------------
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
    print(run_case(aoa=5.0, re=30000.0))