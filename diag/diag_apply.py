# -*- coding: utf-8 -*-
"""验证一个事实：带 shape keys 的网格能不能 apply 修改器。

用途：复现「骨架抬手、网格还垂着」这个经典现象。跑完把两行日志对照：
如果打印 apply 失败，而后面网格质心却没变，就说明整条链从 v8 开始一直是在
“修改器没生效但流程继续”的状态下跑的。

改两处就能用在你的工程上：下面的 blend 路径、网格名。
"""
import bpy, mathutils
from mathutils import Vector, Quaternion
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\blend\涂山小玉_桃兔绮乐.blend")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
m=bpy.data.objects["tushanxiaoyu_peachbunny_mesh"]
pb=arm.pose.bones["上半身2"]; pb.rotation_mode='QUATERNION'
pb.rotation_quaternion=Quaternion((1,0,0), 0.6)
bpy.context.view_layer.update()
bpy.context.view_layer.objects.active=m
for o in bpy.data.objects: o.select_set(False)
m.select_set(True)
try:
    bpy.ops.object.modifier_apply(modifier=m.modifiers[0].name)
    print("[a] apply 成功, 剩余修改器", len(m.modifiers))
except Exception as e:
    print("[a] apply 失败:", e)
c=sum((m.matrix_world@v.co for v in m.data.vertices), Vector())/len(m.data.vertices)
print("[a] apply 后网格质心", tuple(round(v,3) for v in c))
