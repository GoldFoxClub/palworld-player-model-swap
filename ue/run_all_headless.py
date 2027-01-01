# -*- coding: utf-8 -*-
"""无头执行入口：一次启动跑完 清理→目录→导入→NeverStream→全档位复制→标签。

用 UnrealEditor-Cmd + -run=pythonscript 调本文件即可，见 README 第 5 节。
各子脚本路径由本文件所在目录推导，换位置不用改路径。
"""

import os
import traceback

import unreal

BASE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = [
    "06_clean_for_reimport.py",
    "00_setup_folders.py",
    "01_import_and_setup.py",
    "07_never_stream_textures.py",
    "02_duplicate_tiers.py",
    "03_make_label.py",
]

for name in SCRIPTS:
    path = os.path.join(BASE, name)
    unreal.log(f"===== RUN {path} =====")
    try:
        with open(path, encoding="utf-8") as f:
            code = f.read()
        exec(compile(code, path, "exec"), {"__name__": "__main__", "__file__": path})
        unreal.log(f"===== OK {path} =====")
    except Exception:
        unreal.log_error(f"===== FAILED {path} =====")
        unreal.log_error(traceback.format_exc())
        raise SystemExit(1)

unreal.log("===== ALL_SCRIPTS_DONE =====")
