# 要改的绝对路径

脚本保留的是作者机器上的路径，第一次用请全部改成你自己的。**一共 15 处，集中在 4 个文件里**，改完就能跑。

## 1. 核心常量

| 文件 | 行 | 常量 | 含义 | 改成 |
|---|---|---|---|---|
| `blender/build_pal_v13.py` | 11 | `REF` | 原版骨架数据目录 | 你的 `pal_skeleton.json` / `vanilla_glb` 所在目录 |
| `blender/build_pal_v13.py` | 12 | `AVATAR` | 源模型 blend | 你的模型工程 |
| `blender/build_pal_v13.py` | 14 | `GLB` | 原版素体骨架 glb | 你的 `SK_Player_Female.glb` |
| `blender/build_pal_v13.py` | 15 | `OUT` | 输出 blend | 工作根 `build\` 下 |
| `blender/export_cm.py` | 7 | `SRC` | 待导出的装配 blend | 上一步的 `OUT`（复制成 `pal_retarget.blend`） |
| `blender/export_cm.py` | 8 | `OUT_DIR` | FBX 输出目录 | 工作根 `assets\converted` |
| `ue/tx_config.py` | 4 | `WORK_ROOT` | 工作根 | 你的工作根 |
| `ue/tx_config.py` | 5–8 | `FBX_MAIN` / `FBX_DUMMY_HEAD` / `FBX_DUMMY_HAIR` / `TEX_DIR` | 由 `WORK_ROOT` 派生 | 一般不用改，除非改了目录名 |
| `tools/patch_cooked_skel.py` | 17 | `VANILLA_JSON` | 原版骨参数 json | 与 `build_pal_v13.py` 的 `PAL_JSON` 同一份 |
| `tools/patch_cooked_skel.py` | 18 | `COOKED` | cook 产物根 | `<你的工程>\Saved\Cooked\Windows\Pal\Content\Pal\Model\Character` |
| `tools/build_mod_pak.py` | 8 | `UE_ROOT` | UE 安装目录 | 你的 UE 5.1 安装目录 |
| `tools/build_mod_pak.py` | 9 | `COOKED` | 同上 cook 产物根 | 同上 |
| `tools/build_mod_pak.py` | 10–11 | `BUILD` / `MOD_PAK` | 输出目录与 pak 文件名 | 工作根 `build\` + 你的 mod 名 |
| `diag/diag_fingerlen.py` | 4 | `GLB` | 原版素体骨架 glb | 同 `build_pal_v13.py` 的 `GLB` |

行号对应当前版本；改过文件后会漂，用下面的命令定位。

## 2. 一键列出来 / 一次性替换

```powershell
# 列出所有残留的作者路径
Select-String -Path .\**\*.py -Pattern 'E:\\UE\\|F:\\Blender|C:\\Users\\Administrator|C:\\steam' -Encoding UTF8

# 假设你的工作根是 D:\PalWork —— 按实际值替换
Get-ChildItem -Recurse -Filter *.py | ForEach-Object {
  (Get-Content -LiteralPath $_ -Raw -Encoding UTF8) -replace 'E:\\UE\\PalMod', 'D:\PalWork' |
    Set-Content -LiteralPath $_ -Encoding UTF8 -NoNewline
}
```

> 注意：脚本里的字符串是 Python raw string，Windows 反斜杠不用转义，替换时别把 `\` 改成 `\\`。

## 3. 不用改的路径

以下字符串出现在脚本里但只是**游戏内的虚拟路径**（uasset 落点、pak 挂载点），不是本机文件路径，别动：

- `/Game/Pal/Model/Character/...`（UE 资产路径）
- `../../../Pal/Content/Pal/Model/Character/`（pak 挂载点）

## 4. UE 工程与游戏路径

还有两处是**默认值但你多半也要看一眼**：

1. `ue/run_all_headless.py` 里没有硬编码工程路径；工程路径是在命令行传给 `UnrealEditor-Cmd.exe` 的（见 README 第 5 节），不用改脚本。
2. 装机验证的 `~Mods` 目录：默认 `C:\steam\steamapps\common\Palworld\Pal\Content\Paks\~Mods\`，Steam 装在别的盘就换。
