bl_info = {
    "name": "POI Generator_auto",
    "author": "Petya",
    "version": (2, 1),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > POI Generator",
    "description": "desc",
    "category": "Object"
}

import bpy
import blf
from bpy.types import Operator, Panel
from bpy.props import StringProperty
from bpy_extras import view3d_utils
from .operators import POI_ADD, POI_LABELE, POI_EXPORT
from .ui import POI_PANEL
from .operators import POI_GENERATE_HYBRID
from .operators import POI_INIT_REVIEW, POI_NEXT, POI_PREV

classes = (
    POI_ADD,
    POI_LABELE,
    POI_EXPORT,
    POI_INIT_REVIEW,
    POI_GENERATE_HYBRID,
    POI_NEXT,
    POI_PREV,
    POI_PANEL
)
def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)