# -*- coding: utf-8 -*-
"""最腕→第一指节、指节→指节的长度：判断手部支点要不要改回模型自己的。

先打印游戏素体的手指长度，再打印我们模型的手指长度，两者差多少一目了然。
（实测：游戏腕→第一指节约 115.6 mm，MMD 模型常只有 70 mm，差 4 cm。）

改两处：GLB 路径、下面的模型 blend 路径。
"""
import bpy, json, struct
from mathutils import Vector, Matrix
# 游戏骨架手指长度
GLB=r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\ref\vanilla_glb\SK_Player_Female.glb"
raw=open(GLB,"rb").read(); off=12; js=None
while off<len(raw):
    ln,ty=struct.unpack_from("<II",raw,off)
    if ty==0x4E4F534A: js=json.loads(raw[off+8:off+8+ln].decode()); break
    off+=8+ln+((4-ln%4)%4)
nodes=js["nodes"]; idx={n.get("name"):i for i,n in enumerate(nodes)}; par={}
for i,n in enumerate(nodes):
    for c in n.get("children",[]): par[c]=i
def qmat(q):
    x,y,z,w=q
    return Matrix(((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),(2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),(2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y))))
C=Matrix(((1,0,0),(0,0,-1),(0,1,0)))
cache={}
def gnode(i):
    if i in cache: return cache[i]
    n=nodes[i]; t=Vector(n.get("translation",[0,0,0])); R=qmat(n.get("rotation",[0,0,0,1]))
    if i in par:
        pR,pt=gnode(par[i]); cache[i]=(pR@R, pt+pR@t)
    else: cache[i]=(R,t)
    return cache[i]
J=set(js["skins"][0]["joints"])
G={n:C@gnode(i)[1] for n,i in idx.items() if i in J}
for f in ["index","middle","ring","pinky"]:
    ch=[f+"_01_l",f+"_02_l",f+"_03_l"]
    seg=[(G[ch[k+1]]-G[ch[k]]).length for k in range(2)]
    print("[len] game %-7s seg1=%.1fmm seg2=%.1fmm"%(f,seg[0]*1000,seg[1]*1000))

# 我们的手指长度（原始 A 字工程 rest）
bpy.ops.wm.open_mainfile(filepath=r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\blend\涂山小玉_桃兔绮乐.blend")
arm=next(o for o in bpy.data.objects if o.type=="ARMATURE")
M={"人指":"index","中指":"middle","薬指":"ring","小指":"pinky"}
for jp,en in M.items():
    ch=[jp+"１"+".L",jp+"２"+".L",jp+"３"+".L"]
    h=[arm.data.bones[n].head_local for n in ch]
    print("[len] ours %-7s seg1=%.1fmm seg2=%.1fmm  手腕-第一指节 %.1fmm"%(en,(h[1]-h[0]).length*1000,(h[2]-h[1]).length*1000,(h[0]-arm.data.bones["手首.L"].head_local).length*1000))
print("[len] game 手腕-第一指节 index %.1fmm"%((G["index_01_l"]-G["hand_l"]).length*1000))
