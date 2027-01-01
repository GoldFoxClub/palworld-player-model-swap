# 完整流程与判据

本文件是详细版：每一步做什么、为什么、怎么看它成功、失败怎么退。路径用占位符；实际要改哪几处见 `PATHS.md`。

占位符约定：

| 占位符 | 含义 | 例 |
|---|---|---|
| `%WORK%` | 本管线工作根 | `E:\UE\PalMod` |
| `%PROJ%` | UE 空工程目录 | `E:\UE\Pal` |
| `%UE%` | UE 5.1 安装目录 | `E:\UE\UE_5.1` |
| `%BLENDER%` | Blender 可执行文件 | `F:\Blender\blender-4.5.9-windows-x64\blender.exe` |
| `%AVATAR%` | 源模型 blend（A 字姿态） | 你的模型工程 |
| `%REF%` | 原版骨架数据目录 | 含 `pal_skeleton.json`、`vanilla_glb\SK_Player_Female.glb` |

---

## 0. 输入件准备

需要四个东西，缺一不可：

| 输入件 | 从哪来 | 说明 |
|---|---|---|
| 源模型 blend | 你自己的模型（PMX 用 MMD-Blender 插件导入） | 必须是**单骨架 + 主网格**结构，A 字姿态 |
| `pal_skeleton.json` | 从游戏资产导出的 65 骨骨架参数 | UE 厘米约定；可长期复用 |
| `SK_Player_Female.glb` | 游戏原版女性素体骨架（65 骨） | 只取关节世界位置；同包里的 `Icosphere`（42 顶点）**不要**，导入时必须选 `SK_Player_Female` |
| UE 5.1 + 空工程 | 官方安装 | 与游戏大版本一致 |

源模型的预处理（不做会踩坑）：

1. **删掉全部 shape keys**（表情、口型、皱眉…）。带 shape keys 的网格无法真烘姿态，是本管线第一大坑。
2. 确认主网格没挂多余骨骼（头发物理骨、裙摆骨、手指修正骨可以有，但会被合并权重；越多越容易出意外）。
3. 确认模型是 A 字（手臂下垂约 30~45°）而不是 T 字，也不要是已经做过奇怪姿势的摆拍件。

---

## 1. Blender 侧：映射 + 建骨 + 对表 + 烘 T 字

```powershell
& "%BLENDER%" -b --python %WORK%\blender\build_pal_v13.py
```

脚本按顺序做 8 件事，**顺序不能换**：

1. 打开源 blend，清掉所有网格的 shape keys
2. MMD 骨名 → 帕鲁骨名映射（`BONE_MAP`）；未命中的骨把权重合并到最近的已映射祖先
3. 按 `pal_skeleton.json` 建 65 骨骨架（骨骼帧来自游戏资产约定）
4. 骨架整体旋正到「左 = +X、上 = +Z、前 = −Y」
5. 每根骨 head 平移到 glb 里的原版关节位置（**对表，不是凑**）
6. 分四段链（肩 → 腕 → ひじ → 手首 → 中指１）把 A 字摆成 T 字，再**手算 LBS** 真正烘到顶点
7. 上半身 14 个关节最小二乘求 `s / t`，缩放网格
8. 手部 32 骨（`hand` + 四指各 3 节 + 拇指 3 节，左右）head/tail 平移到本模型关节位置；腿脚 6 骨逐顶点贴合

**判据**（控制台 `[v13]` 日志）：

- `delta bones` 落在 30~40 之间
- 「烘焙前 手z」「烘焙后 手z」两次数值明显不同（相同 = 没烘上）
- `hand/finger pivots -> ours: 32`
- `bbox z` 与模型实际高度相符

**第 6 步是整条链的核心。** 不要再用 `modifier_apply`：它对带 shape keys 的网格报错但流程继续，我们在这上面白跑了十几个版本。

输出：`%WORK%\build\finalXX.blend`（一个已摆成 T 字、骨架已是帕鲁 65 骨、手部支点已回写的工程）。

---

## 2. 路径 A 为什么不行（反面参考）

| | 路径 A | 路径 B（现用） |
|---|---|---|
| 骨架关节位置 | 只按 json 建，不回填精确坐标 | 回填 glb 精确关节位置 |
| 静止姿态 | 依赖 `modifier_apply` | 手算 LBS |
| 手部骨骼 | 沿用原版手指长度 | 支点改回模型自身关节 |
| 外观 | 更修长 | 矮约 14% |
| 动作 | 待机手臂甩到身后，前臂手指被拉成条状 | 六类动作全部正常 |

路径 A 的致命点在于**失败是静默的**：`Modifier cannot be applied to a mesh with shape keys` 只是一条报错，流程照常往下走，导出、导入、cook、打包全是 `Success`，直到进游戏才看见手臂被拉成条。躯干和腿没问题，是因为那部分几何本来就和骨骼对得上——所以症状只出现在手臂，很容易被误判成「手部骨骼不对」而去改缩放，越改越糟。

如果你接手的是别人的旧工程并看到手臂撕裂，先按第 8 节自检，别先动缩放。

---

## 3. 导出 FBX

```powershell
Copy-Item %WORK%\build\finalXX.blend "%AVATAR_DIR%\pal_retarget.blend" -Force
& "%BLENDER%" -b --python %WORK%\blender\export_cm.py
```

要点：

- **XYZ 各放大 100 倍后再按默认单位导出**，让几何的数值本身就等于厘米。不这样做，Blender→UE 会在某处多乘或少乘 100，得到 100 倍巨人或米粒小人。
- 同时导出 `Dummy_Head_cm.fbx`、`Dummy_Hair_cm.fbx`：两个只有三角面、100% 绑到 `head` 的空网格，用来把游戏原版的头和头发「顶掉」。不做这一步，模型头上会多出一大坨原版发型。
- `keep = {"Armature", "<主网格名>"}` 决定导出哪些对象，换模型时必改。

---

## 4. UE 侧：导入 + 材质 + 全档位

```powershell
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" `
  -run=pythonscript -script="%WORK%\ue\run_all_headless.py" `
  -unattended -nopause -nosplash -stdout 2>&1 | Tee-Object %WORK%\build\logs\import.txt
```

`run_all_headless.py` 依次跑 `00 → 07`：清理旧资产 → 建目录 → 导入 FBX / 贴图 / 建材质 / 换槽 → 贴图 NeverStream → 复制全档位 → 打标签。

落点与命名必须和游戏实际资产路径一致（见 `ue/tx_config.py`）：

- `/Game/Pal/Model/Character/Player/Outfit/SK_Player_Female_Outfit_OldCloth001`（及各 tier 衍生名）
- Skeleton → `/Game/Pal/Model/Character/Skeleton/Human/SK_PalHuman_Skeleton`
- Head → `Head001/SK_Player_Female_Head001`，Hair → `Hair001/SK_Player_Hair001`
- 材质 → `/Game/Pal/Model/Character/Player/ModelMaterials/MainShader`

9 个材质槽（`cloth / clothtrans / clothtrans01 / eye / eyebrow / hair / hair01 / 顔 / 頭部細部`）各自的不透明度、双面、贴图在 `tx_config.py` 的 `SLOT_TEXTURES` / `SLOT_RENDER` 里定义。

**材质务必勾 `used_with_skeletal_mesh = True`**，否则 cook 不出 GPUSkin 排列，实机直接变棋盘格。

**判据**：日志 `Success - 0 error(s)`；36 个 warning 是历次都有的 `Not valid bind pose … Recreating bind pose succeeded`，非致命，不要被它吓到；`SK_Player_Female_Outfit_OldCloth001.uasset` 约 14~15 MB。

---

## 5. Cook、骨架补丁、打包

```powershell
# cook
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" `
  -run=cook -TargetPlatform=Windows -cookall -unattended -nopause -nosplash -stdout
# 判据：Success - 0 error(s)；Cooked\Windows\Pal\Content 下 120 个 uasset

python %WORK%\tools\patch_cooked_skel.py
# 判据：[patch] 已处理 102/102 个网格

python %WORK%\tools\build_mod_pak.py
# 判据：OK ... 约 66 MB
```

为什么必须补丁：Blender 里的骨骼 roll 与 UE 资产里的约定不同，直接 cook 出来的 `RefSkeleton` 局部旋转和原版不一致，进游戏动画一放身体就扭错位。补丁把每个网格 `RefSkeleton` 的局部旋**转换成原版值**、位移换算保持世界位置不变。

打包规则（`build_mod_pak.py`）：

- 只收 `Player\Outfit`、`Player\Head`、`Player\Hair`、`ModelMaterials`
- **剔除 `Skeleton` 和 `Player\Body`**——收进去会覆盖原版骨架/身体，影响全局，直接崩
- 挂载点固定 `../../../Pal/Content/Pal/Model/Character/`
- Oodle 压缩

`cmp_pak_skel.py` 用来校验 pak 内外的骨架数据是否一致，改完补丁可以先跑它再装机。

---

## 6. 装机验证

```powershell
Copy-Item %WORK%\build\*_P.pak "C:\steam\steamapps\common\Palworld\Pal\Content\Paks\~Mods\" -Force
```

只在本地 `~Mods` 测，别先在工坊发。六项动作都要过一遍：**待机 / 跑动 / 持枪 / 抚摸 / 握拳 / 挥砍**。这六项覆盖了手臂骨骼的三种极端幅度和手部两种极值姿态，任何一个出问题都说明第 1 节没烘对。

---

## 7. 换新模型时只改这几处

| 位置 | 改什么 |
|---|---|
| `blender/build_pal_v13.py` | `AVATAR`（源 blend）、`OUT`（输出 blend）、`BONE_MAP`（不是 MMD 骨名就重写映射表） |
| 同上 `meshes` 过滤 | `len(v.data.vertices) > 200` 用来排除刚体/辅助网格；新模型顶点分布不同要复查 |
| `blender/export_cm.py` | `SRC`、`OUT_DIR`、`keep = {"Armature", "<主网格名>"}` |
| `ue/tx_config.py` | `NAME_SK_MAIN` 等资产名、`SLOT_TEXTURES`（槽→贴图）、`SLOT_RENDER`（透明度/双面） |
| `tools/build_mod_pak.py` | `MOD_PAK` 文件名 |
| `tools/patch_cooked_skel.py` | `VANILLA_JSON`（原版骨参数路径） |

---

## 8. 自检：到底是不是骨骼问题

症状：手臂位置怪、前臂或手指被拉长、模型看起来「垂着胳膊却在被摆动手」。按顺序看三件事，别急着改缩放：

1. **网格静止姿态是否真的和骨架一致**——渲染一张 rest 正视图，手臂应该水平（T 字）。还垂着，就是烘焙没生效，回去查 shape keys 和 LBS。
2. **手部顶点质心到 `hand` 骨的距离**（`diag/diag_armpos2.py`）——超过约 0.3 m 说明网格和骨头不在同一个位置。
3. **指节长度对比**（`diag/diag_fingerlen.py`）——游戏素体腕→第一指节约 115.6 mm，外来模型常只有 70 mm，差 4 cm 就意味着手指支点必须改回自己的，否则一握就被拉长。

---

## 9. 什么时候需要重新取原版骨架

只有当**游戏大版本更新、骨架本身变了**（新增骨骼、改关节位置）时才需要。届时按 `tools/dump_pak_README.md` 重建解包工具（.NET 10 SDK + CUE4Parse + FModel 的 Mappings.usmap），重新导出 glb 与 json。平时改模型、调材质、调缩放都不需要碰它。
