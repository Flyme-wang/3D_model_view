"""Abaqus/CAE plugin registration for 3D Model View."""

from abaqusGui import *

from model_view_3d_form import ModelView3DForm


toolset = getAFXApp().getAFXMainWindow().getPluginToolset()
toolset.registerGuiMenuButton(
    object=ModelView3DForm(toolset),
    buttonText="3D Model View",
    kernelInitString="import model_view_3d_kernel",
    applicableModules=(
        "Part",
        "Property",
        "Assembly",
        "Step",
        "Interaction",
        "Load",
        "Mesh",
        "Job",
        "Visualization",
        "Optimization",
    ),
    version="1.0.0",
    author="Flyme-wang",
    description=(
        "Apply a mesh-independent upper-left XY crop and repeatable camera "
        "orientation to an active or selected ODB. Compatible with Abaqus/CAE 2024+."
    ),
)
