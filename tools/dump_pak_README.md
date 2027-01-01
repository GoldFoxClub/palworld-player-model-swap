# 从游戏 pak 里导出原版素体骨架（PakDump）

用途：从帕鲁的游戏 pak 里导出 `SK_Player_Female` 之类资产。**只有游戏大版本更新、骨架变了才需要重跑**；日常换模直接用已经提取好的 `SK_Player_Female.glb` 与 `skeleton_bones.txt` 就够。

## 重建步骤

1. 装 .NET 10 SDK（`dotnet --list-sdks` 能看到 10.x）
2. 新建控制台工程，`TargetFramework=net10.0`，加两个包：`CUE4Parse`、`CUE4Parse-Conversion`
3. 把 `dump_pak_Program.cs` 放进去，改三处硬编码：
   - `paks` = 游戏 Paks 目录
   - `outDir` = 输出目录
   - `provider.MappingsContainer` = usmap 映射文件（取 FModel 安装目录下的 `Mappings.usmap`，或从 FModel 的映射仓库下对应 UE5.1 版本）
4. `dotnet run`，参数可传要导出的资产路径，默认导出 `Pal/Content/Pal/Model/Character/Player/Body/Female/SK_Player_Female`

关键设置：`EGame.GAME_UE5_1`、`SearchOption.TopDirectoryOnly`、`MeshFormat = EMeshFormat.Gltf2`、`ExportMaterials = false`。

## 注意

- 这段是作者当时可用的版本快照，不是最终修订版；重新编译时若 CUE4Parse 接口变了，按新版 API 调。
- 导出后记得挑 `SK_Player_Female`，同包里还有个 42 顶点的 `Icosphere`，选错会得到 0 替换。
- FModel / umodel 读不了自己打的 pak（只能读游戏 pak），不要指望用它们验证产物。
