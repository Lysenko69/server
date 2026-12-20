import fluent_setup
import ansys.fluent.core as pyfluent
from ansys.fluent.core.solver import *
import os

geometry_filename = r"static_coeff_test1/airfoil.agdb"
mesh_filename = r"static_coeff_test1/airfoil.msh.h5"

#######################################################################################
# Launch Fluent session with meshing mode
# =====================================================================================
session = pyfluent.launch_fluent(
    mode="meshing",
    precision="double",
    processor_count=4,
    cleanup_on_exit=True,
)
print(session.get_fluent_version())

#######################################################################################
# Meshing Workflow
# =====================================================================================

if os.path.exists(mesh_filename):
    os.remove(mesh_filename)
    print("File deleted.")

workflow = session.workflow
workflow.InitializeWorkflow(WorkflowType=r'2D Meshing')

workflow.TaskObject['Load CAD Geometry'].Arguments.set_state({r'FileName': geometry_filename, r'LengthUnit': r'm',})
workflow.TaskObject['Load CAD Geometry'].Execute()

workflow.TaskObject['Update Regions'].Execute()
workflow.TaskObject['Update Boundaries'].Execute()

workflow.TaskObject['Define Global Sizing'].Arguments.set_state({r'MaxSize': 0.2,r'MinSize': 0.002,})
workflow.TaskObject['Define Global Sizing'].Execute()

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Edge Size',
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.0002,
    r'BOIZoneorLabel': r'label',
    r'EdgeLabelList': [r'airfoil'],})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Edge Size',
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.002,
    r'BOIZoneorLabel': r'label',
    r'EdgeLabelList': [r'airfoil_back'],})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)


workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'boi_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_big'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.01,
    r'BOIZoneorLabel': r'label',
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_smol'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.005,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,
})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)


workflow.TaskObject['Add 2D Boundary Layers'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BLControlName': r'uniform_1',
    r'EdgeLabelList': [r'airfoil', r'airfoil_back'],
    r'FirstLayerHeight': 8.2e-6,
    r'GrowOn': r'selected-labels',
    r'NumberOfLayers': 14,
    r'OffsetMethodType': r'uniform',})
workflow.TaskObject['Add 2D Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Surface Mesh'].Execute()

workflow.TaskObject['Export Fluent 2D Mesh'].Arguments.set_state({r'FileName': mesh_filename})
workflow.TaskObject['Export Fluent 2D Mesh'].Execute()

session.exit()