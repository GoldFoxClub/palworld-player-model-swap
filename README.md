# 幻兽帕鲁 · 玩家换模管线

**中文** | [English](README.en.md)

**Palworld Player Model Swap Pipeline** — 把任意外部角色模型（MMD/PMX、Blender 数模等）改造成《幻兽帕鲁》里可用的「女性玩家替换」mod，一条从建模到 `.pak` 的可复现流程。

> 本仓库**只有流程脚本与文档**，不包含任何游戏原始资产、第三方角色模型或贴图。详见第 9 节。

---

## 1. 这个是做什么的

游戏里替换玩家外观的 mod，社区里常叫「换模 / model replacement」。做起来不难懂，难在细节：帕鲁只认它自己那套 **65 根骨骼**，你手上的模型骨骼名字、编号、朝向、关节长度、静止姿态，和游戏骨架几乎每一项都不一样。

这套管线的能力边界很清楚：

| | 输入 | 输出 |
|---|---|---|
| 做什么 | 一个 A 字姿态的外来角色模型（例：MMD 的 PMX 转成 Blender 工程）+ 游戏原版女性素体骨架数据 | 一个约 66 MB 的 `.pak`，丢进 `Pal\Content\Paks\~Mods\` 就能把游戏里的女性玩家换成你的模型 |
| 不做 | 不做服装拼接、不做换脸、不碰男性玩家、不做只替换某个部件的「局部换装」；也不处理版权——模型能不能用是你自己的事 |

实测结果：用它做出过两个 Steam 创意工坊条目（旧方案 `3858351542`，骨架基准版 `3859369422`），覆盖待机、跑动、持枪、抚摸、握拳、挥砍六类动作。

---

## 2. 原理（为什么必须这么干）

一句话概括：**把外来模型「改造」成游戏骨架的形状，而不是把游戏骨架「拉伸」成模型的形状。**

游戏侧的逻辑是死的：动画曲线按原版 65 骨的局部旋转/位移播放，武器挂在 `hand` 骨的 socket 上，身高比例、镜头高度、碰撞体都按原版素体。所以能动的只有我们的模型。管线就是围绕这一点分四层：

### ① 骨名重映射

MMD 骨名（`上半身`、`ひじ`、`手首`、`人指１`…）逐条映射到帕鲁骨名（`spine_01`、`lowerarm`、`hand`、`index_01`…），左右后缀 `.L/.R` → `_l/_r`。没命中的骨（头发物理、裙摆、手指修正骨等）不丢，把权重合并到最近的已映射祖先，否则蒙皮会出现空洞。完整映射表在 `blender/build_pal_v13.py` 的 `BONE_MAP`。

### ② 静止姿态必须真的烘成 T 字

外来模型通常是 **A 字**（手臂自然下垂），游戏骨架是 **T 字**（手臂水平）。如果只把骨架摆成 T 字而网格还是 A 字，进游戏后骨骼按动画弯、网格垂着，差值被放大成「手臂甩到身后、前臂手指被拉成条状」——这是这条路线上最常见的翻车现场。

> **关键坑**：`bpy.ops.object.modifier_apply` 作用在**带 shape keys 的网格上会报错但流程继续**（`Modifier cannot be applied to a mesh with shape keys`）。于是「骨架抬手、网格还垂着」，而日志看上去只是「有个错误」。我们在这上面白跑了十几个版本。
>
> 现在的做法是**手算 LBS**：对每个顶点按骨骼权重加权 `DELTA = pose.matrix @ rest.matrix_local.inverted()`，直接把静止姿态烘进顶点坐标，不依赖任何修改器求值。

### ③ 关节位置对表，不是凑比例

- 建完 65 骨骨架后，把每根骨的 **head 平移到原版 glb 里的精确关节位置**（骨骼朝向/roll 保持游戏资产约定）。这是「对表」。
- 上半身 14 个关节做最小二乘，求出统一缩放 `s ≈ 1.0399` 与平移 `t = (0, 0.009, −0.153)`，缩放网格；腿脚 6 骨逐顶点贴合。
- **手部 32 根骨（`hand` + 四指各 3 节 + 拇指 3 节，左右）的支点改回模型自己的关节位置**。原因是游戏素体腕→第一指节约 115.6 mm，而外来模型常只有 70 mm，差 4 cm；支点留在游戏位置，一握拳手指就被拉长。

### ④ UE 侧：导入 → 材质 → cook → 骨架补丁 → 打包

Blender 里的骨骼 roll 和 UE 资产里的约定不一致，直接导入会「动画一放，身体扭错位」。所以多一道**cook 后补丁**：把每个网格 `RefSkeleton` 的局部旋转换成原版值、位移换算保持世界位置不变，再打 pak。细节见 `docs/PIPELINE.md`。

---

## 3. 两套路径的差异（选哪条）

| | 路径 A：整体缩放（旧） | 路径 B：骨架基准（现用） |
|---|---|---|
| 关节位置 | 只按 json 建骨架，不回填 | 回填原版 glb 精确关节位置 |
| 静止姿态 | 靠 `modifier_apply` 烘 | 手算 LBS 烘 |
| 手部骨骼 | 用原版手指长度 | 支点改回模型自身关节 |
| 外观 | 更修长，接近原模型比例 | **身高矮约 14%、腿短一截** |
| 动作 | 特定动作手臂撕裂 | 待机/跑动/持枪/抚摸/握拳/挥砍全部正常 |

路径 B 是本仓库的默认路径：`blender/build_pal_v13.py` 即路径 B 的实现。路径 A 的问题复现方法和差别记录在 `docs/PIPELINE.md` 第 2 节，留作反面参考。

**取舍**：动作正确性优先于身高还原。腿短一截在游戏里表现为镜头稍高、比例偏可爱，不影响任何交互。

---

## 4. 基础软件与环境要求

| 项 | 要求 | 说明 |
|---|---|---|
| 系统 | Windows 10/11 x64 | 全程只用 Windows 工具链 |
| Blender | **4.5.x**（作者用 4.5.9） | 3.x 的 armature/pose API 有差异，脚本未适配 |
| Unreal Engine | **5.1** | 必须和游戏当前大版本一致，否则资产版本对不上；用 `UnrealEditor-Cmd.exe` 无头跑 |
| UE 工程 | 一个空工程（如 `Pal.uproject`），装好 UE 内置 Python | 只用来 cook 出自己的资产 |
| Python | 3.9+（UE 内置 python 版本亦可） | `tools/` 下的 pak 工具是纯 Python，无第三方依赖 |
| 游戏本体 | Steam 版《幻兽帕鲁》 | 只用来取原版骨架、装机验证 |
| 解包工具（**仅换游戏大版本时需要**） | .NET 10 SDK + CUE4Parse | 源码与重建说明在 `tools/dump_pak_Program.cs`、`tools/dump_pak_README.md` |
| 发布（可选） | Palworld Mod Uploader（Steam 自带工具） | GUI，无命令行；步骤见 `uploader/README.md` |

若只是修改已有工程的模型（不换游戏版本），**不需要**解包工具：原版骨架的 `SK_Player_Female.glb`（65 骨）与 `pal_skeleton.json` 是长期有效的输入件，只需在游戏换骨架时重新取一次。

磁盘占用参考：UE 5.1 引擎 + 空工程约 40 GB，Blender 约 1 GB，cook 产物单个约 0.5 GB。

---

## 5. 快速开始（七步）

先按 `docs/PATHS.md` 把所有脚本里的作者绝对路径改成你自己的。以下命令以占位符 `%WORK%`（工作根）、`%UE%`（UE 引擎）表示。

```powershell
# 0) 准备：源模型先删干净 shape keys，确认主网格没挂多余骨骼

# 1) Blender：骨名映射 + 建 65 骨 + 对表 + 手算 LBS 烘 T 字 + 手部支点回写
& "%BLENDER%" -b --python %WORK%\blender\build_pal_v13.py
#    判据：[v13] delta bones 30~40 / hand-finger pivots -> ours: 32 / 烘焙前后手 z 明显不同

# 2) Blender：导出 cm 单位 FBX（含两个空头/空发 dummy，用来顶掉原版头发）
& "%BLENDER%" -b --python %WORK%\blender\export_cm.py

# 3) UE：无头导入 + 建材质 + 复制全档位 + 贴图 NeverStream
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" -run=pythonscript -script=%WORK%\ue\run_all_headless.py -unattended -nopause -nosplash -stdout
#    判据：Success - 0 error(s)，36 个 "Not valid bind pose … Recreating bind pose succeeded" 属正常

# 4) UE：cook
& "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%PROJ%\Pal.uproject" -run=cook -TargetPlatform=Windows -cookall -unattended -nopause -nosplash -stdout
#    判据：Success - 0 error(s)，Cooked 下 120 个 uasset

# 5) 骨架补丁（把 cook 后的 RefSkeleton 局部旋转换回原版值）
python %WORK%\tools\patch_cooked_skel.py
#    判据：[patch] 已处理 102/102 个网格

# 6) 打 pak（Oodle 压缩，剔除 Skeleton 与 Body）
python %WORK%\tools\build_mod_pak.py
#    判据：OK ... 约 66 MB

# 7) 装机验证：只放本地 ~Mods，实机过一遍六类动作
Copy-Item %WORK%\build\*_P.pak "C:\steam\steamapps\common\Palworld\Pal\Content\Paks\~Mods\" -Force
```

每一步的判据、失败怎么回退、为什么要这个顺序，见 `docs/PIPELINE.md`。

---

## 6. 目录结构

```
blender/    build_pal_v13.py   路径 B 主力：映射 + 建骨 + 对表 + 手算 LBS + 手部支点回写
            export_cm.py       导出 cm 单位 FBX，含空头/空发 dummy
ue/         run_all_headless.py 无头串起 00→07
            tx_config.py       资产落点、9 个材质槽、贴图与渲染属性、档位 CSV 路径
            00…07              建目录 / 导入建材质 / 复制档位 / 打标签 / 清理重导 / 贴图 NeverStream
            csv/               OldCloth001 各 tier 的资产清单
tools/      patch_cooked_skel.py  cook 后骨架补丁
            build_mod_pak.py     打 pak
            cmp_pak_skel.py      校验 pak 内外骨架是否一致
            ue_namemap.py        cooked uasset 的 NameMap 读取（补丁/校验的上游）
            dump_pak_*           解包工具源码与重建说明（仅换游戏大版本时用）
diag/       diag_apply.py / diag_fingerlen.py / diag_armpos2.py  三个定位脚本（见下）
uploader/   发布到 Steam 创意工坊的步骤与坑
docs/       PIPELINE.md（完整八步与判据）、PATHS.md（要改的绝对路径）、TROUBLESHOOTING.md
```

三个诊断脚本的用途：`diag_apply.py` 证实「带 shape keys 的网格 `modifier_apply` 会失败」；`diag_fingerlen.py` 量腕→第一指节长度，判断要不要改手部支点；`diag_armpos2.py` 量手部顶点质心到 `hand` 骨距离，判断网格和骨头是否真的在同一个位置。

---

## 7. 会踩的坑（先看这张表）

| 现象 | 真因 | 处理 |
|---|---|---|
| 手臂甩到身后 / 前臂手指被拉成条状 | 静止姿态没真烘成 T 字（`modifier_apply` 遇 shape keys 静默失败） | 删 shape keys，改手算 LBS 烘 |
| 手指一握拳就被拉长 | 游戏素体手指比模型长 ~4 cm，支点用了游戏值 | 手部 32 骨支点改回模型自身关节 |
| 进游戏身体扭错位、动作幅度对不上 | Blender 骨骼 roll 与 UE 资产约定不同 | 跑 cook 后骨架补丁 |
| 模型整体变棋盘格 / 材质发白 | 材质没勾 `used_with_skeletal_mesh`，cook 不出 GPUSkin 排列 | 勾上，重导重 cook |
| 头上多出一大坨原版头发 | 只换了 outfit，没顶掉 Head/Hair | 走 `export_cm.py` 的空头空发 dummy |
| 装进去直接崩 / 原版角色也坏了 | pak 里收了 `Skeleton` 或 `Player\Body` | 打包时剔除，只收 Outfit/Head/Hair/ModelMaterials |
| 模型变成 100 倍大小或缩成米粒 | Blender 与 UE 单位换算错位 | FBX 按 cm 导出（几何直接 ×100），导入端别再乘 |
| 阶段报错但日志只看得到 warning | 很多失败是「打印错误、流程继续」 | 每一步都对判据，不只看最后一行 |

更多按症状排查的流程见 `docs/TROUBLESHOOTING.md`。

---

## 8. 已知问题（如实说明）

**握持武器时，手和武器把手有轻微错位，近景可能有轻微穿模。**

原因：武器挂在游戏骨架 `hand` 骨的 socket 上，偏移量按原版大手设计；我们的手短约 4 cm，握点落到掌外，手指包络也小于把手直径。而 pak 只能改骨骼的**静止**位置/朝向，改不了「只在握持动画生效」——任何调整都会同时影响待机、抚摸、跑动。

**不影响游玩，修了可能会有更大的 bug，所以没动。** 摆在桌面上的备选方案（按风险排序）与为什么不做的理由，记在 `docs/TROUBLESHOOTING.md` 末尾，留给后来者判断。

其他已知限制：身高比原版矮约 14%（路径 B 的必然代价）；只支持女性玩家；男性玩家、NPC 未处理。

---

## 9. 不包含什么（版权与合规）

仓库里**没有**：

- 游戏《幻兽帕鲁》的任何原始资产（骨架 glb、贴图、uasset、pak）；
- 任何第三方角色模型、贴图或 PMX 文件；
- 已发布的成品 mod 包。

需要这些请自己从自己的游戏安装目录提取（骨架提取脚本在 `tools/`，用法见其 README），并遵守游戏与模型各自的授权条款。仓库里的 `csv/` 只是游戏内资产路径清单（纯文本标识符），不含资产内容。

如果你用这套管线发布 mod，请自行确认你所用的角色模型允许二次分发与改造。

---

## 10. 许可

代码与文档以 **MIT** 发布，见 `LICENSE`。使用本管线产出的模型与 mod，版权归各自的模型作者所有。

## 11. 致谢

思路参考了社区里已有的换模项目（骨架映射与 pak 挂载点的公共知识）；两个验证用的工坊条目已公开，可以直接对照看效果差异。
