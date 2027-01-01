# -*- coding: utf-8 -*-
"""在 UE 编辑器里执行(第 2.5 步): 所有贴图设为 NeverStream，避免 .ubulk 分离导致实机白块。"""
import os

import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tx_config as C

EAL = unreal.EditorAssetLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()

count = 0
for ad in ar.get_assets_by_path(C.DIR_MATERIALS, recursive=True):
    obj = ad.get_asset()
    if isinstance(obj, unreal.Texture2D):
        obj.set_editor_property("never_stream", True)
        EAL.save_asset(obj.get_path_name().split(".")[0])
        unreal.log(f"[07_never_stream] {obj.get_name()}")
        count += 1

if count == 0:
    unreal.log_error("[07_never_stream] 一张贴图都没找到")
    raise SystemExit(1)
unreal.log(f"[07_never_stream] done ({count} textures)")
