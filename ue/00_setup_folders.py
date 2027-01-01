# -*- coding: utf-8 -*-
"""在 UE 编辑器里执行(第 1 步): 建立与帕鲁 1.0 一致的目录结构。"""
import os

import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_config as C

DIRS = [C.DIR_OUTFIT, C.DIR_SKELETON, C.DIR_PHYSICS, C.DIR_HEAD, C.DIR_HAIR, C.DIR_MATERIALS]

for d in DIRS:
    if unreal.EditorAssetLibrary.does_directory_exist(d):
        unreal.log(f"exists: {d}")
    else:
        unreal.EditorAssetLibrary.make_directory(d)
        unreal.log(f"created: {d}")
unreal.log("[00_setup_folders] done")
