#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""题库管线：把「题源文本 / 技能格式题库」变成 App 能直接吃的题库。

内核取自 geo-quiz-auto 技能的 bank.py / bank_tool.py（同作者，已内联），
所以本文件零第三方依赖，拷走即可用：题干归一化、模糊匹配、反义冲突降分、题源文本解析。

子命令
    import-text  练习册.txt --out patch.json
                 题源文本 → 技能格式 entries（题干 / 选项 / 答案文本），顺手抽出「解析：…」
    to-app       patch.json --out app.json --stage 初中 --subject 数学 --id-prefix SX
                 技能格式 → App 格式（答案换成选项下标，判断题转「正确/错误」，填空题跳过并计数）
    to-skill     app/src/main/assets/bank.json --out bank.skill.json
                 App 格式 → 技能格式（下标还原成选项文本，可直接喂 quiz_bot）
    merge        bank.json patch.json --out bank.json --fuzzy 0.9
                 模糊去重合并：题干对上的只补解析，绝不覆盖已有答案，冲突单独列清单
    validate     bank.json --strict
                 按 App 题库红线体检（短题干 / 选项重复 / 答案越界 / 重复题干 / 重复题号）
    stats        bank.json
    check        app/src/main/assets
                 全库对账：精编 + 扩充 NDJSON + meta/groups 索引
    ndjson       --in a.ndjson --out a.json（或反向）

App 题库格式（JSON 数组，一行一题也行）：
    {"id","stage","subject","grade","type","stem","options":[...],"answer":[下标],"explanation"}
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any, Sequence


def norm(text: Any) -> str:
    """归一化：全角转半角、去空白标点与占位符、统一小写。"""
    if text is None:
        return ""
    s = unicodedata.normalize("NFKC", str(text))
    s = _PLACEHOLDER_RE.sub("", s)
    s = _PUNCT_RE.sub("", s)
    return s.lower()


_PUNCT_RE = re.compile(r"[\s\u00a0\u3000!-/:-@\[-`{-~，。、；：？！…—–－～·」『』「《》〈〉“”‘’【】〖〗〔〕]+")
_PLACEHOLDER_RE = re.compile(r"(（\s*）|\(\s*\)|_{2,}|＿{2,}|\.{3,}|…{2,})")
_TRUE_WORDS = {"对", "正确", "是", "√", "✓", "t", "true", "y", "yes", "a", "1"}
_FALSE_WORDS = {"错", "错误", "否", "×", "✗", "f", "false", "n", "no", "b", "0"}
_CONFLICT_PAIRS = (("最大", "最小"), ("最高", "最低"), ("最长", "最短"), ("最多", "最少"),
                   ("最南", "最北"), ("最东", "最西"), ("最热", "最冷"), ("最早", "最晚"),
                   ("最深", "最浅"), ("最宽", "最窄"), ("上游", "下游"), ("东半球", "西半球"),
                   ("南半球", "北半球"), ("冬季", "夏季"), ("陆地", "海洋"), ("增加", "减少"),
                   ("上升", "下降"), ("自转", "公转"))

_OPT_PREFIX_RE = re.compile(r"^\s*[A-Ha-h]\s*[.、．)）:：]\s*")


def strip_prefix(text: Any) -> str:
    return _OPT_PREFIX_RE.sub("", str(text or "")).strip()


def opt_norm(text: Any) -> str:
    s = norm(text)
    if len(s) >= 3 and s[0] in "abcdefgh" and s[0].isascii():
        s = s[1:]
    return s


def _bigrams(s: str) -> set[str]:
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else {s}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _has_conflict(a: str, b: str) -> bool:
    for x, y in _CONFLICT_PAIRS:
        if (x in a and y in b and y not in a) or (y in a and x in b and x not in a):
            return True
    return False


def similarity(a: Any, b: Any) -> float:
    """题干相似度：字面比 + 二字组重叠，反义对压分（最大≠最小）。"""
    na, nb = norm(a), norm(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    ratio = difflib.SequenceMatcher(None, na, nb).ratio()
    grams = _jaccard(_bigrams(na), _bigrams(nb))
    score = 0.65 * ratio + 0.35 * grams
    if _has_conflict(na, nb):
        score *= 0.65
    return score


def pick_option(options: Sequence[str], answer: Sequence[str], threshold: float = 0.78) -> int | None:
    """答案文本 → 选项下标（模糊，用于跨题库对齐）。"""
    best, best_score = None, 0.0
    for i, o in enumerate(options):
        for a in answer:
            s = similarity(o, a)
            if s > best_score:
                best, best_score = i, s
    return best if best_score >= threshold else None


def as_judge(answer: Sequence[str]) -> bool | None:
    for a in answer:
        c = norm(a)
        if c in _TRUE_WORDS:
            return True
        if c in _FALSE_WORDS:
            return False
    return None


_Q_START = re.compile(r"^\s*(?:第\s*)?(\d{1,4})\s*[题.、．)）]\s*")
_OPT_MARK = re.compile(r"(?m)(?:^|[\s\u3000])([A-Ha-h])\s*[.、．)）:：]\s*")
_ANS_MARK = re.compile(r"(?:【\s*答案\s*】|参考答案|正确答案|答案|Answer)\s*[：:]?\s*([^\n]*)")
_LETTER_SET = re.compile(r"^[A-Ha-h](?:[\s,，、;；/]*[A-Ha-h])*$")
_EXPL_MARK = re.compile(r"(?:【\s*(?:解析|分析|详解)\s*】|(?:解析|分析|详解)\s*[：:])\s*(.*)")
_JUDGE_WORDS = {"对", "错", "正确", "错误", "是", "否", "√", "×", "t", "f", "true", "false"}


def _split_blocks(text: str) -> list[list[str]]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks: list[list[str]] = []
    cur: list[str] = []
    for line in lines:
        if _Q_START.match(line):
            if cur:
                blocks.append(cur)
            cur = [line]
        elif cur:
            cur.append(line)
    if cur:
        blocks.append(cur)
    if blocks:
        return blocks
    buf: list[str] = []
    for line in lines:
        if line.strip():
            buf.append(line)
        elif buf:
            blocks.append(buf)
            buf = []
    if buf:
        blocks.append(buf)
    return blocks


def parse_text_bank(text: str) -> tuple[list[dict], dict[str, str]]:
    """题源文本 → entries，同时把「解析：…」抽出来单独返回（题干指纹 → 解析）。

    认得：题号 1. / 1、 / 第1题；选项同行或分行；答案写「答案：B」「【答案】AC」「答案：唐古拉山」。
    """
    entries: list[dict] = []
    expl: dict[str, str] = {}
    seen: set[str] = set()
    for blk in _split_blocks(text):
        raw = "\n".join(blk).strip()
        if not raw:
            continue
        m_expl = _EXPL_MARK.search(raw)
        if m_expl:
            note = m_expl.group(1).strip()
            raw = (raw[: m_expl.start()] + raw[m_expl.end():]).strip()
        else:
            note = ""
        ans_raw = ""
        m_ans = _ANS_MARK.search(raw)
        if m_ans:
            ans_raw = m_ans.group(1).strip()
            raw = (raw[: m_ans.start()] + raw[m_ans.end():]).strip()
        raw = _Q_START.sub("", raw, count=1).strip()

        marks = list(_OPT_MARK.finditer(raw))
        options: list[str] = []
        stem = raw
        if marks:
            stem = raw[: marks[0].start()].strip()
            for i, mk in enumerate(marks):
                end = marks[i + 1].start() if i + 1 < len(marks) else len(raw)
                options.append(raw[mk.end(): end].strip(" \t\u3000\n，,、;；"))
        stem = stem.strip()
        if not stem or len(norm(stem)) < 4:
            continue
        key = norm(stem)
        if key in seen:
            continue
        seen.add(key)

        answer: list[str] = []
        a = ans_raw.strip(" 。.；;")
        if a and _LETTER_SET.match(a) and options:
            letters = [c.upper() for c in a if c.isalpha()]
            answer = [options[ord(c) - 65] for c in letters if ord(c) - 65 < len(options)]
        elif a:
            if options:
                idx = pick_option(options, [a])
                answer = [options[idx]] if idx is not None else [a]
            else:
                answer = [a]

        if options and all(opt_norm(o) in _JUDGE_WORDS for o in options):
            qtype = "judge"
            if answer:
                flag = as_judge(answer)
                if flag is not None:
                    answer = ["对" if flag else "错"]
        elif options:
            qtype = "multiple" if len(answer) > 1 else "single"
        else:
            qtype = "judge" if as_judge(answer) is not None else "fill"

        if note:
            expl[key] = note
        entries.append({
            "qid": f"TEXT{len(entries) + 1:04d}",
            "stem": stem,
            "type": qtype,
            "options": options,
            "answer": answer,
            "explanation": note,
            "source": "import-text",
        })
    return entries, expl


def load_any(path: Path) -> list[dict]:
    """兼容 JSON 数组、{entries:[...]}、NDJSON。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    stripped = text.strip()
    if stripped.startswith("[") or stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict):
            return list(obj.get("entries") or obj.get("questions") or [])
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def write_json(path: Path, items: list[dict], version: str = "", source: str = "") -> None:
    payload: object = items
    if version or source:
        payload = {"version": version, "source": source, "entries": items}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


JUDGE_OPTIONS = ["正确", "错误"]
VALID_TYPES = {"single", "multiple", "judge", "fill"}
_MIN_STEM = 4

_OPT_KEY_DROP = re.compile(r"[^0-9a-z\u4e00-\u9fff+\-×÷*/=<>≤≥±°√%．.]")


def opt_key(text: Any) -> str:
    """选项指纹：保留正负号与运算符。

    技能的 norm() 会把 ＋－×÷ 当标点清掉（「－8」和「8」归一后一样），
    数学题会被误判成选项重复、答案下标也会错位，所以这里单独做一份保守归一。
    """
    s = unicodedata.normalize("NFKC", str(text or "")).strip()
    s = _OPT_PREFIX_RE.sub("", s)
    s = s.replace(" ", "").replace("\u3000", "")
    return _OPT_KEY_DROP.sub("", s.lower())


def answer_to_index(options: list[str], answers: list[str]) -> list[int]:
    """答案文本 / 字母 → 选项下标。"""
    idx: list[int] = []
    keys = [opt_key(o) for o in options]
    for raw in answers:
        a = str(raw).strip()
        if not a:
            continue
        if a.isascii() and a.replace(" ", "").isalpha() and len(a) <= len(options):
            for ch in a.upper():
                i = ord(ch) - 65
                if 0 <= i < len(options) and i not in idx:
                    idx.append(i)
            continue
        target = opt_key(a)
        for i, k in enumerate(keys):
            if k == target and i not in idx:
                idx.append(i)
                break
    return sorted(idx)


def to_app(entry: dict, stage: str, subject: str, grade: str, qid: str) -> tuple[dict | None, str]:
    """技能格式 → App 格式。第二个返回值是丢弃原因（给体检报告用）。"""
    stem = str(entry.get("stem") or "").strip()
    if len(norm(stem)) < _MIN_STEM:
        return None, "题干过短"
    qtype = str(entry.get("type") or "single").lower()
    options = [str(o).strip() for o in (entry.get("options") or []) if str(o).strip()]
    answers = [str(a) for a in (entry.get("answer") or []) if str(a).strip()]

    if qtype == "judge":
        flag = as_judge(answers)
        if flag is None:
            return None, "判断题答案无法识别"
        options = JUDGE_OPTIONS[:]
        answers = [JUDGE_OPTIONS[0] if flag else JUDGE_OPTIONS[1]]
    elif qtype == "fill" or not options:
        return None, "填空题（App 只练选择题）"

    if len(options) < 2:
        return None, "选项不足"
    if len(set(opt_key(o) for o in options)) != len(options):
        return None, "选项重复"
    idx = answer_to_index(options, answers)
    if not idx:
        return None, "答案对不上任何选项"

    return {
        "id": qid,
        "stage": stage,
        "subject": subject,
        "grade": grade,
        "type": "multiple" if len(idx) > 1 else "single",
        "stem": stem,
        "options": options,
        "answer": idx,
        "explanation": str(entry.get("explanation") or entry.get("note") or "").strip(),
    }, ""


def cmd_import_text(args) -> int:
    src = Path(args.path)
    raw = src.read_text(encoding="utf-8", errors="ignore")
    if raw.count("\ufffd") > 20:
        raw = src.read_text(encoding="gbk", errors="ignore")
    entries, _expl = parse_text_bank(raw)
    if not entries:
        print("没解析出题目。检查格式：题号 1. / 1、，选项 A. B.，答案写「答案：B」或「答案：文本」")
        return 1
    write_json(Path(args.out), entries, version="import-text", source=src.name)
    kinds = Counter(e["type"] for e in entries)
    print(f"解析出 {len(entries)} 条 -> {args.out}  类型 "
          + ", ".join(f"{k}={v}" for k, v in sorted(kinds.items())))
    return 0


def cmd_to_app(args) -> int:
    entries = load_any(Path(args.path))
    out, dropped = [], Counter()
    for i, e in enumerate(entries):
        qid = (f"{args.id_prefix}{i + 1:05d}" if args.id_prefix
               else str(e.get("id") or e.get("qid") or f"X{i + 1:05d}"))
        q, why = to_app(e, args.stage, args.subject, args.grade, qid)
        if q is None:
            dropped[why] += 1
            continue
        out.append(q)
    write_json(Path(args.out), out, version=args.version, source=Path(args.path).name)
    tail = ("；丢弃 %d 条：" % sum(dropped.values()) + "，".join(f"{k}×{v}" for k, v in dropped.most_common())) if dropped else ""
    print(f"转换 {len(out)} 条 -> {args.out}{tail}")
    return 0


def cmd_to_skill(args) -> int:
    items = load_any(Path(args.bank))
    out = []
    for i, d in enumerate(items):
        opts = [str(o) for o in (d.get("options") or [])]
        ans = [a for a in (d.get("answer") or []) if isinstance(a, int) and 0 <= a < len(opts)]
        if not opts or not ans:
            continue
        entry = {
            "qid": str(d.get("id") or f"E{i:05d}"),
            "stem": str(d.get("stem") or ""),
            "type": str(d.get("type") or "single"),
            "options": opts,
            "answer": [opts[a] for a in ans],
            "source": "quizbank",
            "subject": str(d.get("subject") or ""),
            "grade": str(d.get("stage") or ""),
        }
        if d.get("explanation"):
            entry["explanation"] = str(d["explanation"])
        out.append(entry)
    write_json(Path(args.out), out, version=args.version or "from-quizbank", source=Path(args.bank).name)
    print(f"转换 {len(out)} 条 -> {args.out}（answer 已还原成选项文本，可直接给 quiz_bot 用）")
    return 0


def _fuzzy_index(bank: list[dict], threshold: float):
    """题干指纹 + 模糊匹配：全条比对取最高分，低于阈值算没中。"""
    pairs = [(norm(d.get("stem", "")), d) for d in bank if norm(d.get("stem", ""))]

    def match(stem: str):
        k = norm(stem)
        if not k:
            return None, 0.0
        best, best_score = None, 0.0
        for key, d in pairs:
            score = similarity(k, key)
            if score > best_score:
                best, best_score = d, score
        return (best, best_score) if best is not None and best_score >= threshold else (None, best_score)

    return match


def cmd_merge(args) -> int:
    base = load_any(Path(args.bank))
    patch = load_any(Path(args.patch))
    if base and isinstance((base[0].get("answer") or [None])[0], str):
        print("基线看起来是技能格式（answer 为文本），请先 to-app 再 merge")
        return 2

    exact = {norm(d.get("stem", "")): d for d in base}
    matcher = _fuzzy_index(base, args.fuzzy) if args.fuzzy else None

    added = filled = same = 0
    conflicts: list[str] = []
    for e in patch:
        key = norm(e.get("stem", ""))
        if not key:
            continue
        target = exact.get(key)
        if target is None and matcher is not None:
            hit, _score = matcher(e.get("stem", ""))
            if hit is not None:
                target = hit
        if target is None:
            base.append(e)
            exact[key] = e
            added += 1
            continue
        if isinstance(e.get("answer"), list) and e["answer"] and isinstance(e["answer"][0], int):
            if list(e["answer"]) != list(target.get("answer") or []):
                conflicts.append(f"答案不一致：{target.get('id', '?')} {target.get('stem', '')[:28]}")
            else:
                same += 1
        if not target.get("explanation") and e.get("explanation"):
            target["explanation"] = e["explanation"]
            filled += 1

    write_json(Path(args.out), base, version=args.version, source=args.source or "merged")
    print(f"新增 {added} 条，补解析 {filled} 条，已存在且一致 {same} 条 -> {args.out}（共 {len(base)} 条）")
    if conflicts:
        print(f"答案冲突 {len(conflicts)} 条（已保留基线答案，请人工核对）：")
        for c in conflicts[:20]:
            print(" -", c)
    return 0


def cmd_validate(args) -> int:
    items = load_any(Path(args.bank))
    problems: list[str] = []
    seen_stem: dict[str, str] = {}
    seen_id: dict[str, str] = {}
    for i, d in enumerate(items):
        tag = str(d.get("id") or f"#{i}")
        stem = str(d.get("stem") or "")
        opts = list(d.get("options") or [])
        ans = list(d.get("answer") or [])
        if not stem:
            problems.append(f"{tag}: 题干为空")
        elif len(norm(stem)) < _MIN_STEM:
            problems.append(f"{tag}: 题干过短「{stem[:16]}」")
        if str(d.get("type") or "single") not in VALID_TYPES:
            problems.append(f"{tag}: 未知题型 {d.get('type')!r}")
        if args.strict and not (2 <= len(opts) <= 6):
            problems.append(f"{tag}: 选项数 {len(opts)} 不在 2~6")
        if len(set(opt_key(o) for o in opts)) != len(opts):
            problems.append(f"{tag}: 选项有重复")
        if not ans:
            problems.append(f"{tag}: 答案为空")
        elif any((not isinstance(a, int)) or a < 0 or a >= len(opts) for a in ans):
            problems.append(f"{tag}: 答案下标越界 {ans}")
        elif len(set(ans)) != len(ans):
            problems.append(f"{tag}: 答案重复 {ans}")
        if d.get("type") == "multiple" and len(ans) < 2:
            problems.append(f"{tag}: 多选题答案不足 2 项")
        k = norm(stem)
        if k:
            if k in seen_stem:
                problems.append(f"{tag}: 与 {seen_stem[k]} 题干重复")
            else:
                seen_stem[k] = tag
        tid = str(d.get("id") or "")
        if tid:
            if tid in seen_id:
                problems.append(f"{tag}: 题号重复（另见 {seen_id[tid]}）")
            else:
                seen_id[tid] = tag
    if problems:
        print(f"发现 {len(problems)} 个问题（共 {len(items)} 条）：")
        for p in problems[:args.limit]:
            print(" -", p)
        if len(problems) > args.limit:
            print(f" …… 其余 {len(problems) - args.limit} 条同上，用 --limit 0 看全部")
        return 1
    print(f"校验通过，共 {len(items)} 条")
    return 0


def cmd_stats(args) -> int:
    items = load_any(Path(args.bank))
    print(f"题库：{args.bank}")
    print(f"条目数：{len(items)}")
    print("题型：" + ", ".join(f"{k}={v}" for k, v in sorted(Counter(str(d.get('type')) for d in items).items())))
    print("学段：" + ", ".join(f"{k}={v}" for k, v in Counter(str(d.get("stage")) for d in items).most_common()))
    print("科目：" + ", ".join(f"{k}={v}" for k, v in Counter(str(d.get("subject")) for d in items).most_common(15)))
    print(f"无解析：{sum(1 for d in items if not str(d.get('explanation') or '').strip())}")
    return 0


def cmd_check(args) -> int:
    root = Path(args.assets)
    ok = True
    print("— 题库全库体检 —")
    bank_path = root / "bank.json"
    if bank_path.exists():
        items = load_any(bank_path)
        dup_id = [k for k, v in Counter(str(d.get("id")) for d in items).items() if v > 1]
        dup_stem = [k for k, v in Counter(norm(str(d.get("stem"))) for d in items).items() if v > 1]
        print(f"  精编 bank.json：{len(items)} 条，重复题号 {len(dup_id)}，重复题干 {len(dup_stem)}")
        ok = ok and not dup_id and not dup_stem
    else:
        print("  精编 bank.json 不存在")
        ok = False

    nd = root / "gen" / "bank.ndjson"
    if nd.exists():
        rows = load_any(nd)
        meta = json.loads((root / "gen" / "meta.json").read_text(encoding="utf-8")) if (root / "gen" / "meta.json").exists() else {}
        groups = json.loads((root / "gen" / "groups.json").read_text(encoding="utf-8")) if (root / "gen" / "groups.json").exists() else {}
        total = meta.get("total")
        print(f"  扩充 bank.ndjson：{len(rows)} 条，meta.total={total}" + ("（一致）" if total == len(rows) else "（不一致！）"))
        ok = ok and total in (None, len(rows))
        by_stage = Counter(str(r.get("stage")) for r in rows)
        for k, v in (meta.get("byStage") or {}).items():
            if by_stage.get(k, 0) != v:
                print(f"    meta.byStage[{k}]={v} 实际 {by_stage.get(k, 0)}")
                ok = False
        flat = [i for lst in groups.values() for i in lst] if groups else []
        if groups and len(flat) != len(rows):
            print(f"    groups.json 行号数 {len(flat)} ≠ 题数 {len(rows)}")
            ok = False
        if groups and flat and max(flat) >= len(rows):
            print(f"    groups.json 有越界行号 {max(flat)} ≥ {len(rows)}")
            ok = False
        empty = sum(1 for r in rows if not r.get("options") or not r.get("answer"))
        print(f"    空选项/空答案：{empty}")
        ok = ok and empty == 0
    else:
        print("  扩充 gen/bank.ndjson 不存在（用 tools/gen_big.py 生成）")

    print("结论：" + ("全部自洽" if ok else "存在问题，见上面标出的项"))
    return 0 if ok else 1


def cmd_ndjson(args) -> int:
    items = load_any(Path(args.input))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix == ".ndjson":
        with out.open("w", encoding="utf-8") as f:
            for d in items:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
    else:
        out.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    print(f"{len(items)} 条 -> {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="题库管线（题源导入 / 模糊合并 / 体检）")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("import-text", help="题源文本 → 技能格式 entries")
    s.add_argument("path")
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_import_text)

    s = sub.add_parser("to-app", help="技能格式 → App 格式（答案文本转下标）")
    s.add_argument("path")
    s.add_argument("--out", required=True)
    s.add_argument("--stage", default="未分类")
    s.add_argument("--subject", default="未分类")
    s.add_argument("--grade", default="")
    s.add_argument("--id-prefix", default="")
    s.add_argument("--version", default="")
    s.set_defaults(func=cmd_to_app)

    s = sub.add_parser("to-skill", help="App 格式 → 技能格式（下标还原成文本）")
    s.add_argument("bank")
    s.add_argument("--out", required=True)
    s.add_argument("--version", default="")
    s.set_defaults(func=cmd_to_skill)

    s = sub.add_parser("merge", help="并进 App 题库，模糊去重，只补不覆盖")
    s.add_argument("bank")
    s.add_argument("patch")
    s.add_argument("--out", required=True)
    s.add_argument("--fuzzy", type=float, default=0.9)
    s.add_argument("--version", default="")
    s.add_argument("--source", default="")
    s.set_defaults(func=cmd_merge)

    s = sub.add_parser("validate", help="按 App 题库红线体检")
    s.add_argument("bank")
    s.add_argument("--strict", action="store_true")
    s.add_argument("--limit", type=int, default=40)
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("stats", help="分布统计")
    s.add_argument("bank")
    s.set_defaults(func=cmd_stats)

    s = sub.add_parser("check", help="全库对账：精编 + 扩充 + 索引")
    s.add_argument("assets", nargs="?", default="app/src/main/assets")
    s.set_defaults(func=cmd_check)

    s = sub.add_parser("ndjson", help="NDJSON ↔ JSON 数组")
    s.add_argument("--in", dest="input", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_ndjson)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
