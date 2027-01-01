# -*- coding: utf-8 -*-
"""从 cook 产物直接打 MOD pak：只收 Player/Outfit、Head、Hair、ModelMaterials，
剔除 Skeleton 与 Player/Body，挂载点固定到 Character/。"""
import os
import subprocess
import sys

UE_ROOT = r"E:\UE\UE_5.1"
COOKED = r"E:\UE\Pal\Saved\Cooked\Windows\Pal\Content\Pal\Model\Character"
BUILD = r"E:\UE\PalMod\build"
MOD_PAK = os.path.join(BUILD, "TushanXiaoyu_PlayerSwap_P.pak"
                       )
UPAK = os.path.join(UE_ROOT, r"Engine\Binaries\Win64\UnrealPak.exe")
MOUNT = "../../../Pal/Content/Pal/Model/Character/"

EXCLUDE_TOP = {"Skeleton", "Player\\Body", "Player/Body"}

anchor_src = os.path.join(BUILD, "mount_anchor.txt")
with open(anchor_src, "w", encoding="ascii") as f:
    f.write("Tushan Xiaoyu PlayerSwap MOD mount anchor\n")

lines = []
skipped = 0
for dirpath, dirnames, filenames in os.walk(COOKED):
    rel_dir = os.path.relpath(dirpath, COOKED)
    if rel_dir.startswith("Skeleton") or rel_dir.replace("/", "\\").startswith("Player\\Body"):
        dirnames[:] = []
        skipped += 1
        continue
    for fn in filenames:
        full = os.path.join(dirpath, fn)
        rel = os.path.relpath(full, COOKED).replace("/", "\\")
        lines.append(f'"{full}" "{MOUNT}{rel}"')

lines.append(f'"{anchor_src}" "{MOUNT}_Xiaoyu_mount_anchor.txt"')

rsp = os.path.join(BUILD, "pak_list.txt")
with open(rsp, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"清单 {len(lines)} 项（跳过目录 {skipped} 个）")

if os.path.exists(MOD_PAK):
    os.remove(MOD_PAK)
r = subprocess.run([UPAK, MOD_PAK, f"-Create={rsp}", "-compress",
                    "-compressionformats=Oodle"], capture_output=True, text=True)
print(r.stdout[-4000:])
if r.returncode != 0:
    print(r.stderr[-3000:])
    sys.exit(1)
print(f"OK {MOD_PAK} {os.path.getsize(MOD_PAK)/1048576:.1f} MB")
