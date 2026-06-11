import bpy
import bmesh
import json
import blf
import math
from mathutils import Vector
from bpy.types import Operator, Panel
from bpy.props import StringProperty
from bpy_extras import view3d_utils

##Создание колекции
def getCollection(context):
    name = "POI_Points"
    ##Проверка на существование
    if name not in bpy.data.collections:
        col = bpy.data.collections.new(name)
        context.scene.collection.children.link(col)
    else:
        col = bpy.data.collections[name]
    return col

##Создание точки
def create_poi(context, name="POI_Point", comment="Описание точки", parent_obj=None):
    ##Определяем родительский объект
    if parent_obj is None:
        parent_obj = context.active_object
    ##Создаём новый объект типа Empty в виде сферы
    bpy.ops.object.empty_add(type='SPHERE', radius=0.2)
    poi = context.active_object
    ##Основные настройки
    poi.name = name
    poi["poi_type"] = "POI"  ##Задаем тип и комментарий
    poi["comment"] = comment
    ##Родительская привязка
    if parent_obj:
        poi.parent = parent_obj
        ##Сохранение локальных координат внутри "родителя"
        poi.matrix_parent_inverse = parent_obj.matrix_world.inverted()
    return poi

##Перемещение объекта в специальную коллекцию POI_Points
def move_to_poi_collection(context, obj):
    poi_col = getCollection(context)
    ##Удаляем объект из всех текущих коллекций
    for col in obj.users_collection:
        col.objects.unlink(obj)
    ##Добавляем в нашу коллекцию POI
    poi_col.objects.link(obj)

##Функция экспорта всех POI в JSON файл
def export_poi(filepath):
    data = []
    for obj in bpy.data.objects:
        if obj.type == 'EMPTY' and "poi_type" in obj:
            world_pos = obj.matrix_world.translation
            
            data.append({
                "id": obj.name,
                "type": obj.get("poi_type", "POI"),
                "comment": obj.get("comment", ""),
                "position": [round(world_pos.x, 4), round(world_pos.y, 4), round(world_pos.z, 4)],
                "parent": obj.parent.name if obj.parent else None
            })
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump({"pois": data}, f, indent=4, ensure_ascii=False)
    
    print(f"Экспортировано {len(data)} точек интереса")

##Список элементов для семантического анализа
SEMANTIC_MAP = {
    "column": "Колонна",
    "pillar": "Колонна",
    "wall": "Стена",
    "door": "Вход",
    "window": "Окно",
    "entablature": "Антаблемент",
    "roof": "Крыша"
}
##Приоритеты для элементов
TYPE_PRIORITY = {
    "Колонна": 3.0,
    "Антаблемент": 2.5,
    "Вход": 2.5,
    "Окно": 2.0,
    "Стена": 1.0,
    "Крыша": 0.8
}
##Функция для обнаружения по имени
def detect_by_name(obj_name):
    name = obj_name.lower() ##имя объекта в нижнем регистре
    for key, value in SEMANTIC_MAP.items(): ##перебирает объкты словаря
        if key in name: ##если слово из словаря есть в имени объекта
            return value
    return None

##Вычесление кривизны грани
def compute_face_curvature(face):
    total_angle = 0.0
    count = 0
    ##Проверяем все ребра текущей грани
    for edge in face.edges:
        ##Проверяем все соседние с ребром грани
        for neighbor in edge.link_faces:
            if neighbor == face: ##Но пропускаем начальную грань
                continue
            try:
                ##Вычисление угла
                angle = face.normal.angle(neighbor.normal)
                ##Сумирование найденных углов
                total_angle += angle
                ##Количество найденных углов
                count += 1
            except:
                continue
    ##Если нет углов возвращаем ноль
    if count == 0:
        return 0.0
    ##Возвращаем средний угол
    return total_angle / count

def detect_by_geometry(obj):
    dims = obj.dimensions
    x, y, z = dims.x, dims.y, dims.z
    ##защита от мусора
    if min(x, y, z) < 0.05:
        return None
    ##КОЛОННА
    if z > max(x, y) * 2 and abs(x - y) < max(x, y) * 0.4:
        return "Колонна"
    ##СТЕНА
    if z > max(x, y) * 1.5 and min(x, y) < max(x, y) * 0.3:
        return "Стена"
    ##АНТАБЛЕМЕНТ
    if z < min(x, y) * 0.2 and max(x, y) > min(x, y) * 2:
        return "Антаблемент"
    ##КРЫША
    if x > z and y > z and z > min(x, y) * 0.1:
        return "Крыша"
    ##ДВЕРЬ
    if z > x * 1.8 and z < x * 3 and y < x * 0.5:
        return "Вход"
    ##ОКНО
    if z < x * 1.5 and z > x * 0.5 and y < x * 0.5:
        return "Окно"
    ##ПЛИТА
    if z < min(x, y) * 0.1:
        return "Плита"
    return None

##проверка на близость
def is_far_enough(point, existing_points, min_dist):
    for p in existing_points:
        if (p - point).length < min_dist:
            return False
    return True

##Функция генерации
def generate_poi(context, area_threshold=0.05):
    created_pois = []
    camera = context.scene.camera
    ##Проверяем выделенные объекты типа MESH
    for obj in context.selected_objects:
        if obj.type != 'MESH':
            continue
        ##Пытаемся понять по имени что за объект
        poi_type = detect_by_name(obj.name)
        ##Если не получилось - по форме
        if not poi_type:
            poi_type = detect_by_geometry(obj)
        if not poi_type:
            continue
        ##Настройки для текущего объекта
        obj_size = obj.dimensions.length ##Размер объекта
        min_dist = obj_size * 0.25 ##Минимальная дистанция между точками
        max_points = 1 ##Максимальное количество точек на объект
        ##Объект в удобный формат
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        ##массив важных граней
        scored_faces = []
        ##Перебор граней
        for face in bm.faces:
            ##Убираем слишком маленькие грани
            if face.calc_area() < area_threshold:
                continue
            normal_world = obj.matrix_world.to_3x3() @ face.normal
            ##Отсеиваем горизонтальные грани
            if abs(normal_world.z) > 0.8:
                continue
            ##Переменные центра грани в локальных и мировых координатах
            center_local = face.calc_center_median()
            center_world = obj.matrix_world @ center_local
            ##Вычисляем важность грани на основе типа
            type_weight = TYPE_PRIORITY.get(poi_type, 1.0)
            ##Вычисляем кривизну
            curvature = compute_face_curvature(face)
            if curvature < 0.03:
                continue
            ##Финальный счет 
            score = (curvature * 3.0 + face.calc_area() * 0.2) * type_weight
            ##Усиливаем грани, направленные в сторону текущего взгляда во вьюпорте
            rv3d = context.region_data
            if rv3d and rv3d.view_rotation:
                view_dir = rv3d.view_rotation @ Vector((0.0, 0.0, 1.0))
                
                facing = normal_world.normalized().dot(view_dir)
                
                # Проверка, что грань смотрит наружу от центра объекта
                to_center = (center_world - obj.location).normalized()
                is_outward = normal_world.normalized().dot(to_center) > -0.1
                
                # Усиливаем только внешние и видимые грани
                if facing > 0.2 and is_outward:
                    score *= (1.0 + facing * 1.5)
            scored_faces.append((face, score, center_world, normal_world))
        ##Сортируем по важности
        scored_faces.sort(key=lambda x: x[1], reverse=True)
        ##Массив с позициями POI в одном объекте
        poi_positions = []
        ##Проходимся по граням
        for face, _, center_world, normal_world in scored_faces:
            if not is_far_enough(center_world, poi_positions, min_dist):
                continue
            ##Отступ по нормали
            offset = normal_world.normalized() * (obj_size * 0.008)
            final_position = center_world + offset
            ##Формируем имя и комментарий
            poi_name = f"POI_{poi_type}"
            if poi_type.lower() in obj.name.lower():
                poi_comment = obj.name
            else:
                poi_comment = f"{poi_type} • {obj.name}"
            ##Создаем POI
            poi = create_poi(context, name=poi_name, comment=poi_comment, parent_obj=obj)
            ##Перемещаем в рассчитанную позицию
            poi.location = final_position
            ##Дополнительные свойства
            poi["poi_type"] = poi_type
            ##Перемещаем в коллекцию
            move_to_poi_collection(context, poi)
            created_pois.append(poi)
            poi_positions.append(center_world)
            if len(poi_positions) >= max_points:
                break
        bm.free()
    return created_pois