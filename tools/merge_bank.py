#!/usr/bin/env python3
"""把多份题源合并成 App 用的 bank.json。

用法：
    python3 tools/merge_bank.py --out app/src/main/assets/bank.json 题源1.txt 题源2.json

支持的输入：
  * .json   —— 已经是 bank.json 结构的数组
  * .txt/.md —— 按题块书写，块之间用空行分隔：
        1. 长江发源于（ ）山脉
        A. 唐古拉山
        B. 昆仑山
        答案：A
        解析：……
    答案支持 `答案：A` / `【答案】AC` / `答案：唐古拉山`；
    没有选项且答案是“对/错”时按判断题处理，其余按填空处理（填空会把答案放进选项里）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NUM_PREFIX = re.compile(r"^\s*(?:第\s*\d+\s*题|\d+\s*[.、．)）])\s*")
OPT_LINE = re.compile(r"^\s*([A-Ha-h])\s*[.、．)）:：]\s*(.+?)\s*$")
ANSWER_LINE = re.compile(r"^\s*(?:【答案】|答案\s*[:：]?)\s*(.+?)\s*$")
EXPLAIN_LINE = re.compile(r"^\s*(?:【解析】|解析\s*[:：]?)\s*(.+?)\s*$")
INLINE_OPTS = re.compile(r"([A-H])\s*[.、．)）]\s*([^A-H]+?)(?=\s*[A-H]\s*[.、．)）]|$)")


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def parse_block(block: str) -> dict | None:
    lines = [ln.rstrip() for ln in block.strip().splitlines() if ln.strip()]
    if not lines:
        return None

    stem, options, answer_raw, explanation = "", [], "", ""
    for ln in lines:
        m = ANSWER_LINE.match(ln)
        if m:
            answer_raw = m.group(1).strip()
            continue
        m = EXPLAIN_LINE.match(ln)
        if m:
            explanation = m.group(1).strip()
            continue
        # 一行里写了多个选项：A. 甲 B. 乙 C. 丙
        inline = INLINE_OPTS.findall(ln)
        if len(inline) >= 2:
            if not stem:
                stem = NUM_PREFIX.sub("", INLINE_OPTS.split(ln)[0]).strip()
            options.extend(t.strip() for _, t in inline)
            continue
        m = OPT_LINE.match(ln)
        if m:
            options.append(m.group(2).strip())
            continue
        if not stem:
            stem = NUM_PREFIX.sub("", ln).strip()
        elif not explanation:
            explanation += ln.strip()

    if not stem or not answer_raw:
        return None

    letters = re.sub(r"[^A-Ha-h]", "", answer_raw).upper()
    is_judge = answer_raw.strip() in {"对", "错", "正确", "错误", "√", "×", "T", "F"}

    if options and letters and len(letters) <= len(options):
        idx = [ord(ch) - 65 for ch in letters]
        kind = "multiple" if len(idx) > 1 else "single"
        return {
            "type": kind,
            "stem": stem,
            "options": options,
            "answer": sorted(idx),
            "explanation": explanation or "（暂无解析）",
        }

    if is_judge:
        right = answer_raw.strip() in {"对", "正确", "√", "T"}
        return {
            "type": "judge",
            "stem": stem,
            "options": ["正确", "错误"],
            "answer": [0 if right else 1],
            "explanation": explanation or "（暂无解析）",
        }

    # 填空：把答案本身当唯一选项，App 里按单选呈现
    return {
        "type": "fill",
        "stem": stem,
        "options": [answer_raw.strip()],
        "answer": [0],
        "explanation": explanation or "（暂无解析）",
    }


def parse_text(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\n\s*\n", raw)
    out = []
    for b in blocks:
        q = parse_block(b)
        if q:
            q["_src"] = path.name
            out.append(q)
    return out


def parse_json(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise SystemExit(f"{path} 不是数组")
    out = []
    for q in data:
        if not isinstance(q, dict) or "stem" not in q or "options" not in q or "answer" not in q:
            continue
        q.setdefault("type", "single")
        q.setdefault("explanation", "（暂无解析）")
        q["_src"] = path.name
        out.append(q)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="app/src/main/assets/bank.json")
    ap.add_argument("--stage", default="", help="给没有 stage 的题统一填学段")
    ap.add_argument("--subject", default="", help="给没有 subject 的题统一填科目")
    ap.add_argument("--grade", default="", help="给没有 grade 的题统一填年级")
    ap.add_argument("--base", default="", help="先读入已有题库再合并，例如 app/src/main/assets/bank.json")
    args = ap.parse_args()

    items: list[dict] = []
    if args.base and Path(args.base).exists():
        items = parse_json(Path(args.base))
        print(f"基底题库 {args.base}：{len(items)} 题")

    for p in args.inputs:
        path = Path(p)
        if not path.exists():
            print(f"跳过不存在的文件：{p}")
            continue
        got = parse_json(path) if path.suffix.lower() == ".json" else parse_text(path)
        print(f"{path.name}：解析出 {len(got)} 题")
        items += got

    seen, merged = set(), []
    for q in items:
        key = norm(q["stem"])
        if not key or key in seen:
            continue
        seen.add(key)
        for field, val in (("stage", args.stage), ("subject", args.subject), ("grade", args.grade)):
            if val and not q.get(field):
                q[field] = val
        merged.append(q)

    clean = []
    for n, q in enumerate(merged, 1):
        clean.append({
            "id": q.get("id") or f"Q{n:04d}",
            "stage": q.get("stage", "未分类"),
            "subject": q.get("subject", "未分类"),
            "grade": q.get("grade", ""),
            "type": q.get("type", "single"),
            "stem": q["stem"].strip(),
            "options": [str(o).strip() for o in q["options"]],
            "answer": [int(a) for a in q["answer"] if 0 <= int(a) < len(q["options"])],
            "explanation": str(q.get("explanation", "")).strip() or "（暂无解析）",
        })
    clean = [q for q in clean if q["options"] and q["answer"]]

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(clean, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"写入 {out}：{len(clean)} 题")
    print("下一步：重新打包 bash <apk-builder>/scripts/build_apk.sh <本项目目录>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
