import bpy
import json
import blf
from mathutils import Vector
from bpy.types import Operator, Panel
from bpy.props import StringProperty
from bpy_extras import view3d_utils
from .core import create_poi, move_to_poi_collection, export_poi, getCollection
from . import draw
from .core import generate_poi

##Глобальные переменные
poi_list = []
poi_index = 0

##Оператор добавления новой точки интереса
class POI_ADD(Operator):
    bl_idname = "poi.add_point"
    bl_label = "Add Point of Interest"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        ##Создаём точку через основную функцию
        poi = create_poi(context)
        ##Перемещаем её в коллекцию POI_Points
        move_to_poi_collection(context, poi)
        return {'FINISHED'}

##Оператор включения и отключения отображения подписей над точками
class POI_LABELE(Operator):
    bl_idname = "poi.toggle_labels"
    bl_label = "Toggle POI Labels"
    def execute(self, context):
        ##Переключаем состояние если выключено - включаем, и наоборот
        if draw.DrawHandler is None:
            draw.enable_draw()
        else:
            draw.disable_draw()
        return {'FINISHED'}

##Оператор экспорта всех точек интереса в JSON
class POI_EXPORT(Operator):
    bl_idname = "poi.export_json"
    bl_label = "Export POI to JSON"
    ##Путь к файлу и фильтр для окна сохранения
    filepath: StringProperty(
        subtype='FILE_PATH',
        default="poi_points.json"
    )
    filter_glob: StringProperty(
        default="*.json",
        options={'HIDDEN'}
    )
    
    def execute(self, context):
        if not self.filepath:
            self.report({'WARNING'}, "No file path selected")
            return {'CANCELLED'}
        export_poi(self.filepath)
        self.report({'INFO'}, f"POI exported to: {self.filepath}")
        return {'FINISHED'}
        
    def invoke(self, context, event):
        ##Открываем окно выбора файла
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


##Оператор полуавтоматической генерации
class POI_GENERATE_HYBRID(Operator):
    bl_idname = "poi.generate_hybrid"
    bl_label = "Generate POI (Hybrid)"
    bl_options = {'REGISTER', 'UNDO'}
    def execute(self, context):
        ##Запускаем генерацию
        pois = generate_poi(context)
        ##Перемещаем все созданные точки в нужную коллекцию
        for poi in pois:
            move_to_poi_collection(context, poi)
        self.report({'INFO'}, f"Generated {len(pois)} POIs")
        return {'FINISHED'}

##Получение списка всех точек интереса в текущей сцене
def get_poi_list():
    return [obj for obj in bpy.data.objects if "poi_type" in obj]

##Функция фокусировки вида на выбранном объекте
def focus_on_object(context, obj):
    ##Снимаем выделение со всего
    bpy.ops.object.select_all(action='DESELECT')
    ##Выделяем нужный объект и делаем его активным
    obj.select_set(True)
    context.view_layer.objects.active = obj
    ##Перебираем все области и фокусируем 3D-вьюпорт на объекте
    for area in context.screen.areas:
        if area.type == 'VIEW_3D':
            region = None
            for r in area.regions:
                if r.type == 'WINDOW':
                    region = r
                    break
            with context.temp_override(area=area, region=region):
                bpy.ops.view3d.view_selected(use_all_regions=False)


##Запуск режима Review и начало последовательного просмотра POI
class POI_INIT_REVIEW(bpy.types.Operator):
    bl_idname = "poi.init_review"
    bl_label = "Start POI Review"
    def execute(self, context):
        global poi_list, poi_index
        poi_list = get_poi_list()
        poi_index = 0
        if not poi_list:
            self.report({'WARNING'}, "No POI found")
            return {'CANCELLED'}
        focus_on_object(context, poi_list[poi_index])
        return {'FINISHED'}

##Переход к следующей точке интереса
class POI_NEXT(bpy.types.Operator):
    bl_idname = "poi.next"
    bl_label = "Next POI"
    
    def execute(self, context):
        global poi_index, poi_list
        if not poi_list:
            self.report({'WARNING'}, "Start review first")
            return {'CANCELLED'}
        poi_index += 1
        if poi_index >= len(poi_list):
            poi_index = len(poi_list) - 1
            self.report({'INFO'}, "Last POI")
        focus_on_object(context, poi_list[poi_index])
        return {'FINISHED'}


##Переход к предыдущей точке интереса
class POI_PREV(bpy.types.Operator):
    bl_idname = "poi.prev"
    bl_label = "Previous POI"
    def execute(self, context):
        global poi_index, poi_list
        if not poi_list:
            self.report({'WARNING'}, "Start review first")
            return {'CANCELLED'}
        poi_index -= 1
        if poi_index < 0:
            poi_index = 0
            self.report({'INFO'}, "First POI")
        focus_on_object(context, poi_list[poi_index])
        return {'FINISHED'}