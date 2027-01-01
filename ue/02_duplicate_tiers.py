# -*- coding: utf-8 -*-
"""在 UE 编辑器里执行(第 3 步): 按 CSV 把本体 / 空头 / 空发复制到全部档位。"""
import os

import csv
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_config as C

JOBS = [
    (f"{C.DIR_OUTFIT}/{C.NAME_SK_MAIN}", C.CSV_OUTFIT),
    (f"{C.DIR_HEAD}/{C.NAME_SK_HEAD}", C.CSV_HEAD),
    (f"{C.DIR_HAIR}/{C.NAME_SK_HAIR}", C.CSV_HAIR),
]

for source_path, csv_path in JOBS:
    if not unreal.EditorAssetLibrary.does_asset_exist(source_path):
        unreal.log_error(f"复制源不存在: {source_path}")
        continue
    ok = ng = 0
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            dest = f"{row['Folder'].strip()}/{row['Name'].strip()}"
            if unreal.EditorAssetLibrary.does_asset_exist(dest):
                continue
            if unreal.EditorAssetLibrary.duplicate_asset(source_path, dest):
                ok += 1
            else:
                ng += 1
                unreal.log_error(f"复制失败: {dest}")
    unreal.EditorAssetLibrary.save_directory("/Game/Pal", recursive=True)
    unreal.log(f"[02_duplicate_tiers] {source_path}: ok={ok} ng={ng}")

unreal.log("[02_duplicate_tiers] done")
