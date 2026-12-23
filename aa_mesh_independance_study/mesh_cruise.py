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
geometry_filename = "aa_mesh_independance_study/Cruise_half_body.agdb" 
mesh_filename = r"Cruise_half_body.msh.h5"

if os.path.exists(mesh_filename):
    os.remove(mesh_filename)
    print("File deleted.")

workflow.InitializeWorkflow(WorkflowType="Watertight Geometry")
workflow.TaskObject['Import Geometry'].Arguments.set_state({r'FileName': geometry_filename ,r'LengthUnit': r'm',})
workflow.TaskObject['Import Geometry'].Execute()

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'curvature_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'body', r'body_end', r'nose'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 0.02,
    r'BOIMinSize': 0.005,
    r'BOISize': 0.02,
    r'BOIZoneorLabel': r'label',})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Curvature',
    r'BOIFaceLabelList': [r'horizontal_stabilizer_curve', r'vertical_stabilizer_curve', r'wing_curve'],
    r'BOIGrowthRate': 1.2,
    r'BOIMaxSize': 0.015,
    r'BOIMinSize': 0.002,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'facesize_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'horizontal_stabilizer_te', r'vertical_stabilizer_te', r'wing_te'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.001,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'horizontal_stabilizer_tip', r'vertical_stabilizer_tip', r'wing_tip'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.0015,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'body_end'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.005,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)


workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'boi_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_near'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.02,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_mid'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.1,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Body Of Influence',
    r'BOIFaceLabelList': [r'boi_wake'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 0.03,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Surface Mesh'].Arguments.set_state({
    r'CFDSurfaceMeshControls': {r'MaxSize': 1,r'MinSize': 0.02,},})
workflow.TaskObject['Generate the Surface Mesh'].Execute()

workflow.TaskObject['Describe Geometry'].Arguments.set_state({
    r'NonConformal': r'No',
    r'SetupType': r'The geometry consists of only fluid regions with no voids',})
workflow.TaskObject['Describe Geometry'].UpdateChildTasks(Arguments={r'v1': True,}, SetupTypeChanged=True)
workflow.TaskObject['Describe Geometry'].Execute()
workflow.TaskObject['Update Boundaries'].Execute()
workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Add Boundary Layers'].Arguments.set_state({
    r'BLControlName': r'uniform_1',
    r'FirstHeight': 1.2e-05,
    r'LocalPrismPreferences': {r'Continuous': r'Continuous',},
    r'NumberOfLayers': 22,
    r'OffsetMethodType': r'uniform',})
workflow.TaskObject['Add Boundary Layers'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Volume Mesh'].Arguments.set_state({
    r'MeshSolidRegions': False,
    r'VolumeFill': r'poly-hexcore',
    r'VolumeMeshPreferences': {r'QualityMethod': r'Enhanced Orthogonal',r'ShowVolumeMeshPreferences': True,},})
workflow.TaskObject['Generate the Volume Mesh'].Execute()

session.tui.file.write_mesh(mesh_filename)

session.exit()

end = time.time()
elapsed = end - start
print(f"Total execution time: {elapsed:.2f} seconds")