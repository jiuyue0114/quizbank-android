#!/usr/bin/env python3
"""从已安装/已下载的 APK 里把完整题库（assets/bank.json）扒出来。

用法：
    python3 tools/extract_bank_from_apk.py 全科题库练习.apk -o app/src/main/assets/bank.json

为什么需要它：仓库里只放了 69 道样例题（方便你直接 clone 就能跑），
完整 1021 题在 APK 包体里，用这个脚本一条命令就能取出并入库。
"""

import argparse
import json
import zipfile
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("apk")
    ap.add_argument("-o", "--out", default="app/src/main/assets/bank.json")
    args = ap.parse_args()

    with zipfile.ZipFile(args.apk) as z:
        with z.open("assets/bank.json") as f:
            raw = f.read().decode("utf-8")

    data = json.loads(raw)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"提取 {len(data)} 题 -> {out}")


if __name__ == "__main__":
    main()
