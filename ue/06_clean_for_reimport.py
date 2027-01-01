# -*- coding: utf-8 -*-
"""在 UE 编辑器里执行(重新导入前清理): 删除上一轮生成的全部资产，避免重名/旧引用。
保留 /Game/Pal 下的 PrimaryAssetLabel。"""

import os

import csv
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_config as C

EAL = unreal.EditorAssetLibrary

DIRS = [C.DIR_OUTFIT, C.DIR_HEAD, C.DIR_HAIR, C.DIR_MATERIALS]
for csv_path in (C.CSV_OUTFIT, C.CSV_HEAD, C.CSV_HAIR):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        DIRS.extend(sorted({row["Folder"].strip() for row in csv.DictReader(f)}))

for d in DIRS:
    if EAL.does_directory_exist(d):
        if EAL.delete_directory(d):
            unreal.log(f"[06_clean] deleted dir: {d}")
        else:
            unreal.log_error(f"[06_clean] delete failed: {d}")

ASSETS = [
    f"{C.DIR_SKELETON}/{C.NAME_SKELETON}",
    f"{C.DIR_PHYSICS}/{C.NAME_PHYSICS}",
]
for a in ASSETS:
    if EAL.does_asset_exist(a):
        if EAL.delete_asset(a):
            unreal.log(f"[06_clean] deleted asset: {a}")
        else:
            unreal.log_error(f"[06_clean] delete failed: {a}")

unreal.log("[06_clean_for_reimport] done")
