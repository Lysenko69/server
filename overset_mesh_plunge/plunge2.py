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

logger = MemLogger(output="overset_mesh_plunge/mem_data/mem_plunge.csv", interval=30.0, procs="fluent|cx|mpi")
logger.start()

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

main_body = "overset_mesh_plunge/overset_mesh_case_pepe.cas.h5" 

solver.tui.file.read_case(main_body)

graphics = Graphics(solver)
mesh_display = Mesh(solver, new_instance_name="mesh_display")
graphics_settings = solver.settings.results.graphics

graphics_settings.picture.x_resolution = 7680
graphics_settings.picture.y_resolution = 4320

views = graphics.views
camera = views.camera


#######################################################################################
# Run Solver Unsteady
# =====================================================================================

solver_general_settings = General(solver)
controls = Controls(solver)
transient_controls = solver.settings.solution.run_calculation.transient_controls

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