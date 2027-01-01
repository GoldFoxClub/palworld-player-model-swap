# -*- coding: utf-8 -*-
"""在 UE 编辑器里执行(第 4 步): 建 PrimaryAssetLabel 把 /Game/Pal 全部塞进 cook 包(chunk 900)。"""

import unreal

LABEL_DIR = "/Game/Pal"
LABEL_NAME = "Label_XiaoyuPlayerSwap"

path = f"{LABEL_DIR}/{LABEL_NAME}"
if unreal.EditorAssetLibrary.does_asset_exist(path):
    label = unreal.EditorAssetLibrary.load_asset(path)
    unreal.log("标签已存在，更新规则")
else:
    label = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        LABEL_NAME, LABEL_DIR, unreal.PrimaryAssetLabel, unreal.DataAssetFactory())

rules = unreal.PrimaryAssetRules()
rules.set_editor_property("priority", 1)
rules.set_editor_property("chunk_id", 900)
rules.set_editor_property("cook_rule", unreal.PrimaryAssetCookRule.ALWAYS_COOK)
label.set_editor_property("rules", rules)
label.set_editor_property("label_assets_in_my_directory", True)
unreal.EditorAssetLibrary.save_asset(path)
unreal.log(f"[03_make_label] done: {path} (chunk 900)")
