# -*- coding: utf-8 -*-
"""把 cook 后网格的 RefSkeleton 旋转改成帕鲁原版值，同时保持每个关节的“世界位置”不变。

原因：Blender 侧骨架的骨骼朝向（roll）与帕鲁原版不同，直接换绑后
动画会把身体扭错位。做法：局部旋转取原版值，局部位移重新换算到新的父级坐标系，
使所有关节的世界坐标保持不变（= 保留我们按模型比例做的对位）。
"""
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_namemap import read_names

VANILLA_JSON = r"C:\Users\Administrator\Doubao\chats\2026-12-18\new-chat-1\涂山小玉\palworld\pal_skeleton.json"
COOKED = r"E:\UE\Pal\Saved\Cooked\Windows\Pal\Content\Pal\Model\Character"
MIN_BONES, MAX_BONES = 40, 400


def parse_refskel(uexp_path, names):
    """返回 (data, tpos, bones, parents, locals)，locals 为 [(quat4, pos3, scale3)]。"""
    data = open(uexp_path, "rb").read()
    n_names = len(names)
    for off in range(0, len(data) - 16):
        (count,) = struct.unpack_from("<i", data, off)
        if not (MIN_BONES <= count <= MAX_BONES):
            continue
        pos = off + 4
        if pos + count * 12 > len(data):
            continue
        parents, bones, ok = [], [], True
        for i in range(count):
            idx, num, parent = struct.unpack_from("<iii", data, pos + i * 12)
            if not (0 <= idx < n_names) or num != 0 or \
               (i == 0 and parent != -1) or (i > 0 and not (0 <= parent < i)):
                ok = False
                break
            bones.append(names[idx])
            parents.append(parent)
        if not ok:
            continue
        tpos = pos + count * 12
        (tcount,) = struct.unpack_from("<i", data, tpos)
        if tcount != count:
            continue
        tpos += 4
        vals0 = struct.unpack_from("<10d", data, tpos)
        if not (0.99 < sum(v * v for v in vals0[0:4]) < 1.01):
            continue
        locals_ = []
        for i in range(count):
            q = struct.unpack_from("<4d", data, tpos + i * 80)
            t = struct.unpack_from("<3d", data, tpos + i * 80 + 32)
            s = struct.unpack_from("<3d", data, tpos + i * 80 + 56)
            locals_.append((q, t, s))
        return data, tpos, bones, parents, locals_
    raise RuntimeError(f"没找到 RefSkeleton: {uexp_path}")


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qinv(q):
    x, y, z, w = q
    n = x * x + y * y + z * z + w * w
    return (-x / n, -y / n, -z / n, w / n)


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx = 2 * (y * vz - z * vy)
    ty = 2 * (z * vx - x * vz)
    tz = 2 * (x * vy - y * vx)
    return (vx + w * tx + y * tz - z * ty,
            vy + w * ty + z * tx - x * tz,
            vz + w * tz + x * ty - y * tx)


def patch_file(uexp_path, vanilla):
    names = read_names(uexp_path[:-5] + ".uasset")
    data, tpos, bones, parents, locals_ = parse_refskel(uexp_path, names)

    n = len(bones)
    # 旧的世界旋转/位置（scale 记为 1，我们的模型没有骨骼缩放）
    gq_old, gp_old = [None] * n, [None] * n
    for i in range(n):
        q, t, _s = locals_[i]
        p = parents[i]
        if p < 0:
            gq_old[i], gp_old[i] = q, t
        else:
            gq_old[i] = qmul(gq_old[p], q)
            r = qrot(gq_old[p], t)
            gp_old[i] = (gp_old[p][0] + r[0], gp_old[p][1] + r[1], gp_old[p][2] + r[2])

    # 新局部：旋转取原版，位移换算保持世界位置
    gq_new = [None] * n
    new_local = []
    for i in range(n):
        vb = vanilla.get(bones[i])
        q_new = tuple(vb["quat"]) if vb else locals_[i][0]
        p = parents[i]
        if p < 0:
            gq_new[i] = q_new
            t_new = gp_old[i]
        else:
            gq_new[i] = qmul(gq_new[p], q_new)
            d = (gp_old[i][0] - gp_old[p][0], gp_old[i][1] - gp_old[p][1],
                 gp_old[i][2] - gp_old[p][2])
            t_new = qrot(qinv(gq_new[p]), d)
        new_local.append((q_new, t_new, locals_[i][2]))

    buf = bytearray(data)
    for i, (q, t, s) in enumerate(new_local):
        struct.pack_into("<4d", buf, tpos + i * 80, *q)
        struct.pack_into("<3d", buf, tpos + i * 80 + 32, *t)
        struct.pack_into("<3d", buf, tpos + i * 80 + 56, *s)
    if bytes(buf) != data:
        open(uexp_path, "wb").write(bytes(buf))
    return n


def main():
    vanilla = json.load(open(VANILLA_JSON, encoding="utf-8"))
    targets = []
    for sub in ("Player\\Outfit", "Player\\Head", "Player\\Hair"):
        targets += glob.glob(os.path.join(COOKED, sub, "**", "SK_*.uexp"), recursive=True)
    if not targets:
        print("[FATAL] 没有目标网格")
        return 1
    ok = 0
    for t in targets:
        try:
            patch_file(t, vanilla)
            ok += 1
        except Exception as e:
            print(f"[ERR] {os.path.basename(t)}: {e}")
    print(f"[patch] 已处理 {ok}/{len(targets)} 个网格")
    return 0 if ok == len(targets) else 1


if __name__ == "__main__":
    sys.exit(main())
