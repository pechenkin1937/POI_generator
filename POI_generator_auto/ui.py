import bpy
import blf
from mathutils import Vector
from bpy.types import Operator, Panel
from bpy.props import StringProperty
from bpy_extras import view3d_utils

##Панель аддона в боковой области 3D-вьюпорта
class POI_PANEL(Panel):
    bl_label = "POI Generator"
    bl_idname = "POI_PANEL"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'POI Generator'
    def draw(self, context):
        layout = self.layout
        obj = context.active_object

        ##Основные кнопки управления
        layout.operator("poi.add_point", icon='EMPTY_AXIS')
        layout.operator("poi.toggle_labels", icon='HIDE_OFF')
        layout.operator("poi.export_json", icon='EXPORT')
        layout.operator("poi.generate_hybrid", icon='OUTLINER_OB_EMPTY')

        layout.separator()

        ##Режим последовательного просмотра точек
        layout.label(text="Review Mode")
        layout.operator("poi.init_review", icon='PLAY')
        layout.operator("poi.next", icon='TRIA_RIGHT')
        layout.operator("poi.prev", icon='TRIA_LEFT')

        ##Блок редактирования выбранной точки
        if obj and obj.type == 'EMPTY' and "poi_type" in obj:
            layout.label(text="Selected POI", icon='INFO')
            layout.prop(obj, "name", text="Name")
            layout.prop(obj, '["poi_type"]', text="Type")
            layout.prop(obj, '["comment"]', text="Comment")
        else:
            layout.label(text="Select a POI point")