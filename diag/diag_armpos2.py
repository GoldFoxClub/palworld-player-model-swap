# -*- coding: utf-8 -*-
"""看手臂到底水平了没有：按高度带统计 x>0.2 的顶点数与最大 x。

T 字姿态下手臂应从肩一直延伸到最大 x；如果手臂还垂着，某些高度带上 顶点数会异常少或 最大 x 很小。
用法：把路径改成你上一步输出的 blend。
"""
import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"E:\UE\PalMod\build\final65_v10.blend")
ours=bpy.data.objects["tushanxiaoyu_peachbunny_mesh"]
co=[ours.matrix_world @ v.co for v in ours.data.vertices]
for zlo,zhi in [(0.9,1.0),(1.0,1.1),(1.1,1.2),(1.2,1.3),(1.3,1.4)]:
    sub=[c for c in co if zlo<=c.z<zhi and c.x>0.2]
    if sub:
        print("[d] z %.1f~%.1f  x>0.2 顶点 %5d  最大x=%.3f" % (zlo,zhi,len(sub),max(c.x for c in sub)))
    else:
        print("[d] z %.1f~%.1f  x>0.2 无" % (zlo,zhi))
mx=max(co,key=lambda c:c.x)
print("[d] 最右顶点", tuple(round(v,3) for v in mx))
