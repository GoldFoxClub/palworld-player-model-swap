# -*- coding: utf-8 -*-
"""玩家换模 — UE 自动化公共配置。所有脚本共用。

只需要改下面这一个 WORK_ROOT（指向本仓库所在目录的上级工作根），
其余全是相对推导，或者是不应改动的游戏内虚拟路径。
"""

# ===== 唯一需要改的地方 =====
WORK_ROOT = r"E:\UE\PalMod"

FBX_MAIN = WORK_ROOT + r"\assets\converted\<主模型>_cm.fbx"
FBX_DUMMY_HEAD = WORK_ROOT + r"\assets\converted\Dummy_Head_cm.fbx"
FBX_DUMMY_HAIR = WORK_ROOT + r"\assets\converted\Dummy_Hair_cm.fbx"
TEX_DIR = WORK_ROOT + r"\assets\for_ue\textures"

CSV_OUTFIT = WORK_ROOT + r"\ue\csv\Outfit_Female.csv"
CSV_HEAD = WORK_ROOT + r"\ue\csv\Head_Female.csv"
CSV_HAIR = WORK_ROOT + r"\ue\csv\Hair.csv"

# 与帕鲁 1.0 实机路径完全一致（游戏内虚拟路径，不要改）
DIR_OUTFIT = "/Game/Pal/Model/Character/Player/Outfit/SK_Player_Female_Outfit_OldCloth001"
DIR_SKELETON = "/Game/Pal/Model/Character/Skeleton/Human"
DIR_PHYSICS = "/Game/Pal/Model/Character/Player/Body/Female"
DIR_HEAD = "/Game/Pal/Model/Character/Player/Head/Head001"
DIR_HAIR = "/Game/Pal/Model/Character/Player/Hair/Hair001"
DIR_MATERIALS = "/Game/Pal/Model/Character/Player/ModelMaterials/MainShader"

NAME_SK_MAIN = "SK_Player_Female_Outfit_OldCloth001"
NAME_SKELETON = "SK_PalHuman_Skeleton"
NAME_PHYSICS = "SK_Player_Female_PhysicsAsset"
NAME_SK_HEAD = "SK_Player_Female_Head001"
NAME_SK_HAIR = "SK_Player_Hair001"

# 材质槽名 -> 贴图文件名；None 表示无贴图用纯色
# 槽名来自 Blender 工程实测：cloth/clothtrans/clothtrans01/eye/eyebrow/hair/hair01/顔/頭部細部
SLOT_TEXTURES = {
    "cloth": "cloth.png",
    "clothtrans": "clothtrans.png",
    "clothtrans01": "fur.png",
    "eye": "eye.png",
    "eyebrow": None,
    "hair": "hair.png",
    "hair01": "hair01.png",
    "顔": "face.png",
    "頭部細部": "face.png",
}

SLOT_COLORS = {
    "eyebrow": (0.05, 0.03, 0.03, 1.0),
}

# 每个槽的渲染属性: (blend_mode, two_sided)
SLOT_RENDER = {
    "cloth": ("OPAQUE", True),
    "clothtrans": ("MASKED", True),
    "clothtrans01": ("MASKED", True),
    "eye": ("OPAQUE", False),
    "eyebrow": ("MASKED", False),
    "hair": ("MASKED", True),
    "hair01": ("MASKED", True),
    "顔": ("MASKED", False),
    "頭部細部": ("MASKED", False),
}

# 槽顺序(= FBX 里的槽序)，用于槽名不匹配时按索引兜底
SLOT_ORDER = ["cloth", "clothtrans", "clothtrans01", "eye", "eyebrow",
              "hair", "hair01", "顔", "頭部細部"]
