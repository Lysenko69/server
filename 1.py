
workflow.TaskObject['Add Local Sizing'].Arguments.set_state({
    r'AddChild': r'yes',
    r'BOICellsPerGap': 1,
    r'BOIControlName': r'facesize_1',
    r'BOICurvatureNormalAngle': 18,
    r'BOIExecution': r'Face Size',
    r'BOIFaceLabelList': [r'puntita'],
    r'BOIGrowthRate': 1.2,
    r'BOISize': 1e-3,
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
    r'BOISize': 0.5e-3,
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
    r'BOIMaxSize': 8e-3,
    r'BOIMinSize': 1e-3,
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
    r'BOIMaxSize': 4e-3,
    r'BOIMinSize': 1e-3,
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
    r'BOIMaxSize': 4e-3,
    r'BOIMinSize': 1e-3,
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
    r'BOIMaxSize': 4e-3,
    r'BOIMinSize': 1e-3,
    r'BOIZoneorLabel': r'label',
    r'DrawSizeControl': True,})
workflow.TaskObject['Add Local Sizing'].AddChildAndUpdate(DeferUpdate=False)

workflow.TaskObject['Generate the Surface Mesh'].Arguments.set_state({r'CFDSurfaceMeshControls': {r'MaxSize': 20e-3, r'MinSize': 0.1e-3,},})
workflow.TaskObject['Generate the Surface Mesh'].Execute()

workflow.TaskObject['Describe Geometry'].Arguments.set_state({r'NonConformal': r'No', r'SetupType': r'The geometry consists of only fluid regions with no voids',})
workflow.TaskObject['Describe Geometry'].UpdateChildTasks(Arguments={r'v1': True,}, SetupTypeChanged=True)
workflow.TaskObject['Describe Geometry'].Execute()

workflow.TaskObject['Update Boundaries'].Execute()
workflow.TaskObject['Update Regions'].Execute()

workflow.TaskObject['Add Boundary Layers'].Arguments.set_state({
    r'BLControlName': r'uniform_1',
    r'FirstHeight': 9*10**(-6), 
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