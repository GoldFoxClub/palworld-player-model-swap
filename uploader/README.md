# 发布到 Steam 创意工坊

工具：Palworld Mod Uploader（Steam 自带，GUI，**没有命令行**）。
路径通常在 `C:\steam\steamapps\common\PalworldModUploader\PalworldModUploader.exe`。

## 步骤

1. **Create New Mod** → 只勾 `Paks` → OK。状态栏会给出 `Published ID`（新条目）。要更新已有条目，直接在列表里选旧 ID，不要新建。
2. 填 **Mod Name**（可中英并列）、**Version**、**Author**。
   - 注意：**Package Name 只能用字母数字**。带下划线会被拦：`PackageName must contain only alphanumeric characters`。
3. 点缩略图区选图。Steam 限 1 MB，工具会自动压；**1024×1024 最稳**。
4. **Save Info.json** —— 会在 `<workshop>\content\1623730\<ID>\` 下生成 `Info.json` 与 `thumbnail.png`。
5. 手动把 `.pak` 放进 `<ID>\Paks\`。
   - `Info.json` 里的 `Tags` 可以手补 `Model Replacement`。
   - 注意：**每次点 Save 都会把 Tags 重置**，所以「改 Tags」必须放在最后一次 Save 之后。
6. **Upload To Steam** → 确认内容政策 → 填更新说明（建议中英双语）→ 等 `Workshop item submitted successfully.`
7. 等几分钟再看页面刷新出来。刚上传完立刻开页面可能显示旧内容。

## 三个必须知道的限制

1. **介绍正文不在上传器里**。`Info.json` 没有 Description 字段，正文只能上传后在 Steam 页面「编辑标题和描述」里补。
2. **第二张及以后的附图也不在上传器里**，同样要在页面上补。上传器只管封面缩略图。
3. **短时间内连续建条目 + 传 70 MB 会触发限流**：页面报「您最近作出的请求太多了，请稍候，然后重试」。等几分钟再操作，不要在限流期内反复点，越点等得越久。

## 发布前自检清单

- [ ] 六类动作在本机 `~Mods` 全部验过（待机 / 跑动 / 持枪 / 抚摸 / 握拳 / 挥砍）
- [ ] pak 名以 `_P.pak` 结尾，且不含 `Skeleton`、`Player\Body`
- [ ] 缩略图 1024×1024、体积 < 1 MB
- [ ] README/介绍里**如实写了已知问题**（握持错位、身高差 14%）
- [ ] 介绍里说明了需要的游戏大版本与安装方式（放进 `Paks\~Mods\`）
- [ ] 若与旧条目并存，写清两版差异，别让用户以为新版是纯升级

## 玩家手动安装（写进介绍用）

把 `xxx_P.pak` 复制到：

```
<Steam>\steamapps\common\Palworld\Pal\Content\Paks\~Mods\
```

没有 `~Mods` 目录就自己建。卸载就是删掉这个 pak。
