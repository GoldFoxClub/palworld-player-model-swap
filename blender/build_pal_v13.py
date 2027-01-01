# -*- coding: utf-8 -*-
"""路径 B（骨架基准版）：关节位置用原版 glb 的精确值，骨骼朝向/roll 沿用 pal_skeleton.json
（与 cook 后补丁一致的约定）。
- 先按 pal_skeleton.json 建骨架（帧 = 游戏骨骼资产约定）
- 再把每根骨的 head 平移到 glb 里的原版关节位置（保持帧不变）
- 模型 A 字烘 T（手算 LBS）、上半身最小二乘对齐、四肢逐关节对位
"""
import json, os, struct
import bpy
from mathutils import Matrix, Quaternion, Vector

REF = r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\ref"
AVATAR = r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\blend\涂山小玉_桃兔绮乐.blend"
PAL_JSON = os.path.join(REF, "pal_skeleton.json")
GLB = r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\ref\vanilla_glb\SK_Player_Female.glb"
OUT = r"E:\UE\PalMod\build\final80_v13.blend"
M_UE2BL = Matrix(((0, -1, 0), (-1, 0, 0), (0, 0, 1)))
CM = 0.01
C_GF = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))

BONE_MAP = {
    "全ての親": "root", "腰": "pelvis", "上半身": "spine_01", "上半身1": "spine_02",
    "上半身2": "spine_03", "首": "neck_01", "頭": "head", "肩": "clavicle",
    "腕": "upperarm", "ひじ": "lowerarm", "手首": "hand", "足": "thigh",
    "ひざ": "calf", "足首": "foot", "つま先": "ball",
    "親指０": "thumb_01", "親指１": "thumb_02", "親指２": "thumb_03",
    "人指１": "index_01", "人指２": "index_02", "人指３": "index_03",
    "中指１": "middle_01", "中指２": "middle_02", "中指３": "middle_03",
    "薬指１": "ring_01", "薬指２": "ring_02", "薬指３": "ring_03",
    "小指１": "pinky_01", "小指２": "pinky_02", "小指３": "pinky_03",
    "目": "eyes",
}
SIDE = {".L": "_l", ".R": "_r"}


def log(*a): print("[v13]", *a)


def mmd_to_pal(name):
    if name in BONE_MAP:
        return BONE_MAP[name]
    for suf, psuf in SIDE.items():
        if name.endswith(suf) and name[:-len(suf)] in BONE_MAP:
            return BONE_MAP[name[:-len(suf)]] + psuf
    return None


def nearest_mapped(arm, bone):
    p = bone.parent
    while p is not None:
        if mmd_to_pal(p.name):
            return p.name
        p = p.parent
    return None


# ---------- glb 关节世界位置 ----------
raw = open(GLB, "rb").read()
off, js = 12, None
while off < len(raw):
    ln, ty = struct.unpack_from("<II", raw, off)
    if ty == 0x4E4F534A:
        js = json.loads(raw[off + 8: off + 8 + ln].decode("utf-8"))
        break
    off += 8 + ln + ((4 - ln % 4) % 4)
nodes = js["nodes"]
idx = {n.get("name"): i for i, n in enumerate(nodes)}
par = {}
for i, n in enumerate(nodes):
    for c in n.get("children", []):
        par[c] = i


def qmat(q):
    x, y, z, w = q
    return Matrix(((1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
                   (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
                   (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))))


cache = {}
def gnode(i):
    if i in cache:
        return cache[i]
    n = nodes[i]
    t = Vector(n.get("translation", [0, 0, 0]))
    R = qmat(n.get("rotation", [0, 0, 0, 1]))
    if i in par:
        pR, pt = gnode(par[i])
        cache[i] = (pR @ R, pt + pR @ t)
    else:
        cache[i] = (R, t)
    return cache[i]


JOINT_SET = set(js["skins"][0]["joints"])
GPOS = {}
for name, i in idx.items():
    if i in JOINT_SET:
        GPOS[name] = C_GF @ gnode(i)[1]
log("glb joints", len(GPOS))

# ---------- 打开模型 ----------
bpy.ops.wm.open_mainfile(filepath=AVATAR)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and len(o.data.vertices) > 200]
for m in meshes:
    if m.data.shape_keys:
        m.shape_key_clear()

rename, merge = {}, {}
for b in arm.data.bones:
    p = mmd_to_pal(b.name)
    if p:
        rename[b.name] = p
    else:
        merge[b.name] = nearest_mapped(arm, b) or "腰"
rev = {v: k for k, v in rename.items()}

for obj in meshes:
    for src, dst in merge.items():
        vg = obj.vertex_groups.get(src)
        if vg is None:
            continue
        dvg = obj.vertex_groups.get(dst) or obj.vertex_groups.new(name=dst)
        si = vg.index
        acc = {}
        for v in obj.data.vertices:
            for g in v.groups:
                if g.group == si and g.weight > 0:
                    acc[v.index] = acc.get(v.index, 0.0) + g.weight
        for vi, w in acc.items():
            dvg.add([vi], w, "ADD")
        obj.vertex_groups.remove(vg)
    for src, dst in rename.items():
        vg = obj.vertex_groups.get(src)
        if vg is not None:
            vg.name = dst

# ---------- 按旧约定建骨架（帧来自 pal_skeleton.json）----------
data = json.load(open(PAL_JSON, encoding="utf-8"))
world = {}
def rec(n):
    if n in world:
        return world[n]
    b = data[n]
    q = Quaternion((b["quat"][3], b["quat"][0], b["quat"][1], b["quat"][2]))
    p = Vector(b["pos"]) * CM
    if b["parent"] is None:
        world[n] = (q, p)
    else:
        pq, pp = rec(b["parent"])
        world[n] = (pq @ q, pp + pq @ p)
    return world[n]
for n in data:
    rec(n)

pal_data = bpy.data.armatures.new("PalSkeleton")
pal = bpy.data.objects.new("Armature", pal_data)
bpy.context.collection.objects.link(pal)
bpy.context.view_layer.objects.active = pal
bpy.ops.object.mode_set(mode="EDIT")
ebs = pal_data.edit_bones
for name, b in data.items():
    q, p = world[name]
    e = ebs.new(name)
    head = M_UE2BL @ p
    rot = M_UE2BL @ q.to_matrix() @ M_UE2BL.inverted()
    kids = [c for c, cb in data.items() if cb["parent"] == name]
    d = rot @ Vector((1, 0, 0))
    if kids:
        tail = M_UE2BL @ world[kids[0]][1]
        if (tail - head).length > 1e-4:
            d = (tail - head).normalized()
    e.head = head
    e.tail = head + d.normalized() * 0.05
    up = rot @ Vector((0, 0, 1))
    if up.length > 1e-5:
        e.align_roll(up)
for name, b in data.items():
    if b["parent"]:
        ebs[name].parent = ebs[b["parent"]]
        ebs[name].use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

# 骨架整体旋正（左=+X，上=+Z，前=-Y）
def h(n):
    return pal.matrix_world @ pal.data.bones[n].head_local
left_c = (h("hand_l") - h("hand_r")).normalized()
up_c = (h("head") - h("pelvis")).normalized()
fwd_c = left_c.cross(up_c).normalized()
left_c = up_c.cross(fwd_c).normalized()
cur = Matrix(((left_c.x, fwd_c.x, up_c.x), (left_c.y, fwd_c.y, up_c.y), (left_c.z, fwd_c.z, up_c.z)))
tgt = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))
R = tgt @ cur.transposed()
pal.matrix_world = R.to_4x4()
bpy.ops.object.select_all(action="DESELECT")
pal.select_set(True)
bpy.context.view_layer.objects.active = pal
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# ---------- 把每根骨的 head 平移到 glb 原版位置（帧不变）----------
bpy.ops.object.mode_set(mode="EDIT")
ebs = pal.data.edit_bones
shifted, missing = 0, []
for e in ebs:
    g = GPOS.get(e.name)
    if g is None:
        missing.append(e.name)
        continue
    d = g - e.head
    e.head = e.head + d
    e.tail = e.tail + d
    e.roll = e.roll
bpy.ops.object.mode_set(mode="OBJECT")
log("joints moved to glb:", shifted if False else len(ebs) - len(missing), "missing", missing[:5])

# ---------- A 字 → T 字 ----------
chains = [("肩", "腕"), ("腕", "ひじ"), ("ひじ", "手首"), ("手首", "中指１")]
for side in (".L", ".R"):
    for pb_base, cb_base in chains:
        pb = arm.pose.bones.get(pb_base + side)
        cb = arm.pose.bones.get(cb_base + side)
        pp = mmd_to_pal(pb_base + side)
        pc = mmd_to_pal(cb_base + side)
        if not (pb and cb and pp in pal.data.bones and pc in pal.data.bones):
            continue
        target = (pal.data.bones[pc].head_local - pal.data.bones[pp].head_local).normalized()
        head = arm.matrix_world @ pb.head
        cur2 = (arm.matrix_world @ cb.head - head).normalized()
        rot = cur2.rotation_difference(target).to_matrix().to_4x4()
        mw = arm.matrix_world @ pb.matrix
        t0 = mw.translation.copy()
        new = rot @ mw
        new.translation = t0
        pb.matrix = arm.matrix_world.inverted() @ new
        bpy.context.view_layer.update()

# ---- 用手算 LBS 把 A 字烘焙成 T 字（不依赖 modifier_apply）----
arm.data.pose_position = "POSE"
bpy.context.view_layer.update()
DELTA = {}
for name, palname in rename.items():
    pb = arm.pose.bones.get(name)
    if pb is None or palname not in pal.data.bones:
        continue
    DELTA[palname] = pb.matrix @ arm.data.bones[name].matrix_local.inverted()
log("delta bones", len(DELTA))

def hand_z(objs):
    ids = {"hand_l", "index_01_l", "middle_01_l"}
    zs = []
    for o in objs:
        nm = [g.name for g in o.vertex_groups]
        for v in o.data.vertices:
            if not v.groups:
                continue
            gi = max(v.groups, key=lambda g: g.weight).group
            if nm[gi] in ids:
                zs.append((o.matrix_world @ v.co).z)
    zs.sort()
    return (round(zs[len(zs) // 2], 3), len(zs)) if zs else (None, 0)

log("烘焙前 手z", hand_z(meshes))
for obj in meshes:
    mw = obj.matrix_world
    inv = mw.inverted()
    aw = arm.matrix_world
    awi = aw.inverted()
    names = [g.name for g in obj.vertex_groups]
    for v in obj.data.vertices:
        acc = Vector((0, 0, 0))
        ws = 0.0
        p_arm = awi @ (mw @ v.co)
        for g in v.groups:
            if g.weight <= 0:
                continue
            D = DELTA.get(names[g.group])
            if D is None:
                continue
            acc += (D @ p_arm) * g.weight
            ws += g.weight
        if ws > 1e-6:
            obj.data.vertices[v.index].co = inv @ (aw @ (acc / ws))
log("烘焙后 手z", hand_z(meshes))

# ---------- 关节拟合 ----------
JOINTS = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
          "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
          "lowerarm_l", "lowerarm_r", "hand_l", "hand_r",
          "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r"]
FIT = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
       "clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r",
       "lowerarm_l", "lowerarm_r", "hand_l", "hand_r"]
av_j = {j: arm.matrix_world @ arm.pose.bones[rev[j]].head for j in JOINTS}
pal_j = {j: pal.data.bones[j].head_local.copy() for j in JOINTS}
for j in JOINTS:
    log("  %-11s ours=(%6.3f,%6.3f,%6.3f) game=(%6.3f,%6.3f,%6.3f)" % (j, *av_j[j], *pal_j[j]))

A = [av_j[j] for j in FIT]
P = [pal_j[j] for j in FIT]
ca = sum(A, Vector()) / len(A)
cp = sum(P, Vector()) / len(P)
s = sum((a - ca).dot(p - cp) for a, p in zip(A, P)) / sum((a - ca).length_squared for a in A)
t = cp - ca * s
log("fit s=%.4f t=(%.3f,%.3f,%.3f)" % (s, t.x, t.y, t.z))

# ---------- 手部骨骼支点：改用我们自己的腕/指节位置（保留游戏骨骼朝向）----------
HAND_BONES = ["hand", "thumb_01", "thumb_02", "thumb_03"]
for f in ("index", "middle", "ring", "pinky"):
    for k in ("01", "02", "03"):
        HAND_BONES.append("%s_%s" % (f, k))
fixed = 0
bpy.context.view_layer.objects.active = pal
bpy.ops.object.mode_set(mode="EDIT")
ebs = pal.data.edit_bones
for pname in HAND_BONES:
    for suf in ("_l", "_r"):
        nm = pname + suf
        if nm not in ebs or nm not in rev:
            continue
        src = arm.pose.bones.get(rev[nm])
        if src is None:
            continue
        target = (arm.matrix_world @ src.head) * s + t
        e = ebs[nm]
        d = e.tail - e.head
        e.head = target
        e.tail = target + d
        fixed += 1
bpy.ops.object.mode_set(mode="OBJECT")
log("hand/finger pivots -> ours:", fixed)

bpy.ops.object.select_all(action="DESELECT")
for m in meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
for m in meshes:
    m.scale = (s, s, s)
    m.location = t
bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)

LEGS = ["thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r"]
delta = {}
for j in JOINTS:
    if j in LEGS:
        delta[j] = Matrix.Translation(pal_j[j]) @ Matrix.Translation(av_j[j] * s + t).inverted()
    else:
        delta[j] = Matrix.Identity(4)
follow = {}
for b in pal.data.bones:
    if b.name in delta:
        continue
    p = b.parent
    while p is not None and p.name not in delta:
        p = p.parent
    follow[b.name] = p.name if p else "pelvis"
for b, src in follow.items():
    delta[b] = delta[src]

moved, maxd = 0, 0.0
for m in meshes:
    mw = m.matrix_world
    inv = mw.inverted()
    names = [g.name for g in m.vertex_groups]
    for v in m.data.vertices:
        p = mw @ v.co
        acc = Vector((0, 0, 0))
        ws = 0.0
        for g in v.groups:
            if g.weight <= 0:
                continue
            d = delta.get(names[g.group])
            if d is None:
                continue
            acc += (d @ p) * g.weight
            ws += g.weight
        if ws > 1e-6:
            q2 = acc / ws
            maxd = max(maxd, (q2 - p).length)
            m.data.vertices[v.index].co = inv @ q2
            moved += 1
log("warped（v10 已跳过逐顶点贴合）", moved, "max move %.3f" % maxd)

for m in meshes:
    for mod in list(m.modifiers):
        if mod.type == "ARMATURE":
            m.modifiers.remove(mod)
    m.parent = pal
    m.matrix_parent_inverse.identity()
    mod = m.modifiers.new("Armature", "ARMATURE")
    mod.object = pal
bpy.data.objects.remove(arm, do_unlink=True)
palnames = {b.name for b in pal.data.bones}
for m in meshes:
    for vg in list(m.vertex_groups):
        if vg.name not in palnames:
            m.vertex_groups.remove(vg)
zs = [(m.matrix_world @ v.co).z for m in meshes for v in m.data.vertices]
log("bbox z %.4f .. %.4f" % (min(zs), max(zs)))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
log("SAVED", OUT)
