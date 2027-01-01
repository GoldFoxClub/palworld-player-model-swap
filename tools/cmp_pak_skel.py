# -*- coding: utf-8 -*-
"""示例：对比两个 pak 里玩家网格的 RefSkeleton（骨名 / 局部旋转 / 局部位移）。

用法：把 PAKS 改成你要对比的两个包，跑它就得到逐骨差异。
典型场景：改完骨架补丁后，用“改前 / 改后”两个包对比，确认局部旋转真变成了原版值。
"""
import json, os, struct, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_namemap import read_names

PAKS = {
    "v6": r"E:\UE\PalMod\build\release_v600\TushanXiaoyu_PlayerSwap_P.pak",
    "v9": r"E:\UE\PalMod\build\release_v900\TushanXiaoyu_PlayerSwap_P.pak",
}
UNPAK = r"E:\UE\UE_5.1\Engine\Binaries\Win64\UnrealPak.exe"
MIN_BONES, MAX_BONES = 40, 400


def parse_refskel(uexp, names):
    data = open(uexp, "rb").read()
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
            if not (0 <= idx < n_names) or num != 0 or (i == 0 and parent != -1) or (i > 0 and not (0 <= parent < i)):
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
        locs = []
        for i in range(count):
            q = struct.unpack_from("<4d", data, tpos + i * 80)
            t = struct.unpack_from("<3d", data, tpos + i * 80 + 32)
            s = struct.unpack_from("<3d", data, tpos + i * 80 + 56)
            locs.append((q, t, s))
        return bones, parents, locs
    return None


out = {}
for tag, pak in PAKS.items():
    d = os.path.join(tempfile.gettempdir(), "pak_" + tag)
    os.makedirs(d, exist_ok=True)
    subprocess.run([UNPAK, pak, "-Extract", d], capture_output=True)
    hit = None
    for root, _dirs, files in os.walk(d):
        for f in files:
            if f.lower().endswith(".uexp") and "female_outfit" in root.lower() and "xiaoyu" in f.lower():
                hit = os.path.join(root, f)
            elif f.lower().endswith(".uexp") and "xiaoyu" in f.lower() and f.lower().startswith("sk_"):
                hit = os.path.join(root, f)
    if not hit:
        for root, _dirs, files in os.walk(d):
            for f in files:
                if f.lower().endswith(".uexp") and f.lower().startswith("sk_"):
                    hit = os.path.join(root, f)
    print("[cmp]", tag, "uexp:", hit)
    if not hit:
        continue
    names = read_names(hit[:-5] + ".uasset")
    r = parse_refskel(hit, names)
    if r is None:
        print("[cmp]", tag, "RefSkeleton 未找到")
        continue
    bones, parents, locs = r
    out[tag] = (bones, parents, locs)
    print("[cmp]", tag, "bones:", len(bones), "first5:", bones[:5])

if len(out) == 2:
    b6, p6, l6 = out["v6"]
    b9, p9, l9 = out["v9"]
    print("[cmp] 骨名序列相同:", b6 == b9)
    if b6 != b9:
        for i, (a, b) in enumerate(zip(b6, b9)):
            if a != b:
                print("[cmp] 第%d个不同: v6=%s v9=%s" % (i, a, b))
    print("[cmp] 父级相同:", p6 == p9)
    for i, name in enumerate(b6 if b6 == b9 else b6):
        if i >= len(l9):
            break
        q6, t6, s6 = l6[i]
        q9, t9, s9 = l9[i]
        dq = max(abs(x - y) for x, y in zip(q6, q9))
        dt = max(abs(x - y) for x, y in zip(t6, t9))
        ds = max(abs(x - y) for x, y in zip(s6, s9))
        if dq > 1e-4 or dt > 1e-3 or ds > 1e-4:
            print("[cmp] %-22s dq=%.4f dt=%.3f ds=%.4f | v6 t=%s | v9 t=%s" % (
                name, dq, dt, ds, tuple(round(v, 2) for v in t6), tuple(round(v, 2) for v in t9)))
