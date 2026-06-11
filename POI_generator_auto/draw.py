import bpy
import json
import blf
from mathutils import Vector
from bpy.types import Operator, Panel
from bpy.props import StringProperty
from bpy_extras import view3d_utils

DrawHandler = None
fontId = 0

##Функция отрисовки подписей над POI
def drawLabels():
    context = bpy.context
    region = context.region
    rv3d = context.region_data
    if not region or not rv3d:
        return
    blf.size(fontId, 14)
    for obj in bpy.data.objects:
        if obj.type == 'EMPTY' and "poi_type" in obj:
            ##Поднимаем текст немного над точкой
            world_pos = obj.matrix_world.translation + Vector((0, 0, 0.3))
            ##Переводим мировые координаты в экранные
            coord_2d = view3d_utils.location_3d_to_region_2d(
                region, rv3d, world_pos
            )
            if coord_2d:
                text = f"{obj.name}\n{obj.get('comment', '')}" ##Что будет написано
                blf.position(fontId, coord_2d.x, coord_2d.y, 0)
                blf.draw(fontId, text)
                
##Включить отображение подписей
def enable_draw():
    global DrawHandler
    if DrawHandler is None:
        DrawHandler = bpy.types.SpaceView3D.draw_handler_add(
            drawLabels, (), 'WINDOW', 'POST_PIXEL'  ##Рисовать поверх всего
        )
##Отключить отображение подписей
def disable_draw():
    global DrawHandler
    if DrawHandler is not None:
        bpy.types.SpaceView3D.draw_handler_remove(DrawHandler, 'WINDOW')
        DrawHandler = None