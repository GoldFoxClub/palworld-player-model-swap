# -*- coding: utf-8 -*-
"""从 cooked uasset 的头部读出 NameMap（FName 字符串表）。

只做一件事：给 patch_cooked_skel.py / cmp_pak_skel.py 提供骨名解析。
UE5 的 uasset 头部结构是公开格式，这里按 summary 顺序读：

    magic(-4 表示头尾各有一个) | LegacyFileVersion | (LegacyUE3Version) |
    FileVersionUE4 | (FileVersionUE5) | FileVersionLicenseeUE |
    CustomVersion 数组 | TotalHeaderSize | FolderName(FString) |
    PackageFlags | NameCount | NameOffset | ...

NameMap 每项：FString + 2 个 uint16 的哈希占位。
"""

import struct

MAGIC = 0x9E2A83C1


def _read_fstring(data, off):
    (length,) = struct.unpack_from("<i", data, off)
    off += 4
    if length >= 0:                       # 正数 = 结尾带 \0 的 ANSI 串
        raw = data[off:off + length - 1]
        off += length
        return raw.decode("ascii", errors="replace"), off
    n = -length * 2                       # 负数 = UTF-16LE，长度按字符算
    raw = data[off:off + n - 2]           # 末尾 2 字节是 \0
    off += n
    return raw.decode("utf-16-le", errors="replace"), off


def read_names(uasset_path):
    """返回 uasset 的 NameMap 字符串列表。"""
    with open(uasset_path, "rb") as f:
        data = f.read()

    if struct.unpack_from("<I", data, 0)[0] != MAGIC:
        raise RuntimeError("不是 uasset（magic 不符）: %s" % uasset_path)

    off = 4
    (legacy, ) = struct.unpack_from("<i", data, off)
    off += 4
    if legacy != -4:
        off += 4                          # LegacyUE3Version
    off += 4                              # FileVersionUE4
    if legacy <= -8:
        off += 4                          # FileVersionUE5
    off += 4                              # FileVersionLicenseeUE
    (cv_count, ) = struct.unpack_from("<i", data, off)
    off += 4 + cv_count * 20              # CustomVersion 数组
    off += 4                              # TotalHeaderSize
    _, off = _read_fstring(data, off)     # FolderName
    off += 4                              # PackageFlags

    name_count, name_offset = struct.unpack_from("<ii", data, off)
    names = []
    p = name_offset
    for _ in range(name_count):
        s, p = _read_fstring(data, p)
        p += 4                            # 2 个 uint16 的哈希占位
        names.append(s)
    return names
