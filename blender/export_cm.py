# -*- coding: utf-8 -*-
"""按 UE 的厘米约定重新导出：把模型整体放大 100 倍（几何真正变成 cm 数值），
再以默认单位导出 FBX，避免导入端缩放导致的 100 倍误差。"""
import bpy
from mathutils import Vector

SRC = r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\palworld\pal_retarget.blend"
OUT_DIR = r"E:\UE\PalMod\assets\converted"

bpy.ops.wm.open_mainfile(filepath=SRC)
scene = bpy.context.scene
scene.cursor.location = (0, 0, 0)

# 只保留骨架 + 主体网格，其余刚体辅助网格全删（cook 不需要）
keep = {"Armature", "tushanxiaoyu_peachbunny_mesh"}
for ob in list(bpy.data.objects):
    if ob.name not in keep:
        bpy.data.objects.remove(ob, do_unlink=True)

bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = bpy.data.objects["Armature"]
bpy.ops.transform.resize(value=(100, 100, 100), orient_type='GLOBAL')
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

arm = bpy.data.objects["Armature"]
head = arm.data.bones["head"]
print("HEAD_POS_CM", [round(v, 1) for v in (arm.matrix_world @ head.head_local)])

bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.fbx(
    filepath=OUT_DIR + r"\Xiaoyu_on_pal_skeleton_cm.fbx",
    use_selection=True, global_scale=1.0, apply_scale_options='FBX_SCALE_ALL',
    add_leaf_bones=False, armature_nodetype='NULL', bake_anim=False,
    mesh_smooth_type='FACE', path_mode='COPY', embed_textures=True)
print("EXPORT_MAIN_DONE")

# 空头 / 空发：同一套已放大的骨架
for name in ("Dummy_Head", "Dummy_Hair"):
    bpy.ops.wm.open_mainfile(filepath=SRC)
    scene = bpy.context.scene
    scene.cursor.location = (0, 0, 0)
    for ob in list(bpy.data.objects):
        if ob.name not in keep:
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = bpy.data.objects["Armature"]
    bpy.ops.transform.resize(value=(100, 100, 100), orient_type='GLOBAL')
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    arm = bpy.data.objects["Armature"]
    for ob in [o for o in bpy.data.objects if o.type == 'MESH']:
        bpy.data.objects.remove(ob, do_unlink=True)
    pos = arm.matrix_world @ arm.data.bones["head"].head_local
    mesh = bpy.data.meshes.new(name)
    s = 0.1
    mesh.from_pydata([pos, pos + Vector((s, 0, 0)), pos + Vector((0, s, 0))], [], [(0, 1, 2)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    vg = obj.vertex_groups.new(name="head")
    vg.add([0, 1, 2], 1.0, "REPLACE")
    obj.parent = arm
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm
    bpy.ops.object.select_all(action='SELECT')
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=f"{OUT_DIR}\\{name}_cm.fbx",
        use_selection=True, global_scale=1.0, apply_scale_options='FBX_SCALE_ALL',
        add_leaf_bones=False, armature_nodetype='NULL', bake_anim=False,
        mesh_smooth_type='FACE', path_mode='COPY', embed_textures=False)
    print(f"EXPORT_{name}_DONE")
print("ALL_DONE")
