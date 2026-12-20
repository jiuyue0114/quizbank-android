#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扩充题库生成器（仓库版）。

生成 NDJSON 题库 + meta.json + groups.json，App 端按行偏移随机取题。

说明：
- 本文件是数理化主线的独立可运行版本，一次运行产出 100,000 题（与随包题库同量级）；
- 随包发布的题库另外包含约 1,100 道文科小题（古诗文作者、近反义词、英语比较级、
  省级行政区、地形、政治制度等），那部分依赖一张较大的中文语料表，未随仓库上传；
- 每题都过四道校验：选项四个且互异、答案下标不越界、题干与解析非空、全局题干去重。

用法：
    python3 gen_big.py --out-dir app/src/main/assets/gen --seed 20261220 --min-group 25
"""

import argparse
import json
import pathlib
import random
import sys

# 学段|科目 → 目标题量（合计 100,000）
QUOTAS = {
    ("小学", "数学"): 37000,
    ("初中", "数学"): 21000,
    ("高中", "数学"): 17000,
    ("初中", "物理"): 7500,
    ("高中", "物理"): 6000,
    ("初中", "化学"): 6000,
    ("高中", "化学"): 5500,
}

RNG = random.Random(20261220)


def num(x):
    """把浮点结果收成好看的数字串。"""
    if isinstance(x, int):
        return str(x)
    r = round(x, 2)
    return str(int(r)) if r == int(r) else str(r)


def pack(stage, subject, stem, correct, wrongs, expl):
    """组装一道题；选项不足 4 个或不互异就丢弃。"""
    opts = [correct]
    for w in wrongs:
        if len(opts) >= 4:
            break
        if w not in opts:
            opts.append(w)
    if len(opts) != 4:
        return None
    RNG.shuffle(opts)
    return {
        "stage": stage,
        "subject": subject,
        "grade": "",
        "type": "single",
        "stem": stem,
        "options": opts,
        "answer": [opts.index(correct)],
        "explanation": expl,
    }


def ri(a, b):
    return RNG.randint(a, b)


# ----------------------------------------------------------------- 小学 数学
def ps_mul():
    a, b = ri(12, 99), ri(11, 99)
    return pack("小学", "数学", f"计算：{a}×{b}=？", str(a * b),
                [str(a * b + b), str(a * b - a), str(a * (b + 1))],
                f"{a}×{b}={a * b}。")


def ps_add():
    a, b = ri(120, 9800), ri(15, 899)
    return pack("小学", "数学", f"计算：{a}+{b}=？", str(a + b),
                [str(a + b + 10), str(a + b - 100), str(a + b + 1)],
                f"{a}+{b}={a + b}。")


def ps_sub():
    a = ri(500, 9900)
    b = ri(20, a - 10)
    return pack("小学", "数学", f"计算：{a}-{b}=？", str(a - b),
                [str(a - b + 10), str(a - b - 100), str(a - b + 100)],
                f"{a}-{b}={a - b}。")


def ps_div():
    b, q = ri(2, 19), ri(2, 99)
    return pack("小学", "数学", f"计算：{b * q}÷{b}=？", str(q),
                [str(q + 1), str(q - 1), str(q + 2)],
                f"{b}×{q}={b * q}，商为{q}。")


def ps_pct():
    base = RNG.choice([40, 60, 80, 120, 200, 250, 400, 500])
    pct = RNG.choice([5, 10, 15, 20, 25, 40, 50, 75])
    v = base * pct // 100
    return pack("小学", "数学", f"{base}的{pct}%是多少？", str(v),
                [str(v + 2), str(v - 5), str(base * pct // 10)],
                f"{base}×{pct}%={v}。")


def ps_area():
    w, h = ri(3, 40), ri(3, 30)
    return pack("小学", "数学", f"长方形长{w}厘米、宽{h}厘米，面积是多少平方厘米？", str(w * h),
                [str(2 * (w + h)), str(w * h + w), str(w * h - h)],
                f"面积=长×宽={w}×{h}={w * h}平方厘米。")


def ps_perim():
    w, h = ri(3, 45), ri(3, 35)
    return pack("小学", "数学", f"长方形长{w}厘米、宽{h}厘米，周长是多少厘米？", str(2 * (w + h)),
                [str(w * h), str(w + h), str(2 * w + h)],
                f"周长=2×(长+宽)=2×({w}+{h})={2 * (w + h)}厘米。")


def ps_unit():
    price, qty = ri(2, 90), ri(3, 40)
    return pack("小学", "数学", f"单价{price}元，买{qty}件需要多少元？", str(price * qty),
                [str(price * qty + price), str(price + qty), str(price * qty - qty)],
                f"总价=单价×数量={price}×{qty}={price * qty}元。")


# ----------------------------------------------------------------- 初中 数学
def ms_negadd():
    a, b = ri(-99, -1), ri(-99, -1)
    return pack("初中", "数学", f"计算：({a})+({b})=？", str(a + b),
                [str(a + b + 1), str(a + b - 2), str(-(a + b))],
                f"同号相加，绝对值相加取相同符号：{a + b}。")


def ms_lineq():
    k, x, b = ri(2, 15), ri(-12, 15), ri(-20, 20)
    c = k * x + b
    sign = "+" if b >= 0 else ""
    return pack("初中", "数学", f"解方程：{k}x{sign}{b}={c}，x=？", str(x),
                [str(x + 1), str(x - 1), str(x + 2)],
                f"移项得{k}x={k * x}，两边同除以{k}得 x={x}。")


def ms_square():
    a = ri(2, 30)
    return pack("初中", "数学", f"计算：{a}²=？", str(a * a),
                [str(a * 2), str(a * a + a), str(a * a - a)],
                f"{a}²={a}×{a}={a * a}。")


def ms_ratio():
    total, p, q = ri(20, 400), ri(1, 9), ri(1, 9)
    if p == q:
        q += 1
    parts = p + q
    if total % parts:
        total = (total // parts + 1) * parts
    v = total * p // parts
    ask = f"把{total}按{p}∶{q}分配，较小份额是多少？" if p < q else f"把{total}按{p}∶{q}分配，{p}份对应多少？"
    return pack("初中", "数学", ask, str(v),
                [str(total * q // parts), str(total // parts), str(v + parts)],
                f"总份数{p + q}，每份{total // parts}，{p}份为{v}。")


def ms_avg():
    n = ri(3, 8)
    xs = [ri(50, 100) for _ in range(n)]
    s = sum(xs)
    if s % n:
        xs[-1] += (n - s % n)
        s = sum(xs)
    return pack("初中", "数学", f"{n}次成绩分别为{'、'.join(map(str, xs))}，平均分是多少？", str(s // n),
                [str(s // n + 1), str(s // n - 2), str(s)],
                f"总分{s}，平均分{s}÷{n}={s // n}。")


def ms_func():
    k, b, x = ri(2, 9), ri(-9, 9), ri(-6, 6)
    sign = "+" if b >= 0 else ""
    y = k * x + b
    return pack("初中", "数学", f"已知一次函数 y={k}x{sign}{b}，当 x={x} 时 y=？", str(y),
                [str(y + 1), str(k * x), str(y - k)],
                f"代入得 {k}×({x}){sign}{b}={y}。")


def ms_power():
    a, n = ri(2, 9), ri(2, 4)
    v = a ** n
    return pack("初中", "数学", f"计算：{a}^{n}=？", str(v),
                [str(a * n), str(v * a), str(v + a)],
                f"{a}^{n}={v}。")


# ----------------------------------------------------------------- 高中 数学
def hs_arith():
    a1, d, n = ri(1, 20), ri(1, 20), ri(4, 40)
    v = a1 + (n - 1) * d
    return pack("高中", "数学", f"等差数列首项{a1}、公差{d}，第{n}项是？", str(v),
                [str(v + 1), str(v - d), str(v + d)],
                f"aₙ=a₁+(n-1)d={a1}+{n - 1}×{d}={v}。")


def hs_geo_term():
    a1, q, n = ri(1, 6), ri(2, 4), ri(3, 6)
    v = a1 * q ** (n - 1)
    return pack("高中", "数学", f"等比数列首项{a1}、公比{q}，第{n}项是？", str(v),
                [str(v * q), str(v // q if v % q == 0 else v + 1), str(v + a1)],
                f"aₙ=a₁·q^(n-1)={a1}×{q}^{n - 1}={v}。")


def hs_abs():
    a, b = ri(1, 20), ri(1, 30)
    lo, hi = a - b, a + b
    return pack("高中", "数学", f"不等式 |x-{a}|<{b} 的解集是？", f"({lo}, {hi})",
                [f"({a}, {hi})", f"({lo}, {a})", f"[-{b}, {b}]"],
                f"|x-{a}|<{b} 等价于 {lo}<x<{hi}。")


def hs_exp():
    a, b = ri(2, 6), ri(2, 4)
    return pack("高中", "数学", f"计算：{a}^{b}=？", str(a ** b),
                [str(a * b), str((a + 1) ** b), str(a ** b + a)],
                f"{a}^{b}={a ** b}。")


def hs_combo():
    n = ri(4, 10)
    m = ri(2, n)
    import math
    v = math.comb(n, m)
    return pack("高中", "数学", f"从{n}个不同元素中任取{m}个，组合数 C({n},{m})=？", str(v),
                [str(math.perm(n, m)), str(v + n), str(math.comb(n, m - 1))],
                f"C({n},{m})={v}。")


def hs_mul_poly():
    a, b = ri(2, 15), ri(2, 15)
    c, d = ri(2, 15), ri(2, 15)
    p, q = a * c, b * d
    return pack("高中", "数学", f"展开 ({a}x+{b})({c}x+{d})，常数项是？", str(q),
                [str(p), str(a * d + b * c), str(q + b)],
                f"常数项={b}×{d}={q}。")


# ----------------------------------------------------------------- 物理
def ph_speed():
    v, t = ri(10, 120), ri(2, 9)
    return pack("初中", "物理", f"物体匀速直线运动，{t}小时通过{v * t}千米，速度是多少千米/时？", str(v),
                [str(v + 10), str(v - 5), str(v * 2)],
                f"v=s/t={v * t}÷{t}={v} 千米/时。")


def ph_density():
    vol, rho = ri(2, 50) * 2, ri(1, 20)
    return pack("初中", "物理", f"某物体体积{vol}立方厘米、质量{vol * rho}克，密度是多少克/立方厘米？", str(rho),
                [str(rho + 1), str(rho - 1), str(rho + 2)],
                f"ρ=m/V={vol * rho}÷{vol}={rho} 克/立方厘米。")


def ph_ohm():
    u, r = ri(2, 60), ri(2, 30)
    v = u / r
    return pack("初中", "物理", f"导体两端电压{u}伏、电阻{r}欧，电流是多少安？", num(v),
                [num(v + 1), num(v - 0.5), num(u / (r + 1))],
                f"I=U/R={u}÷{r}={num(v)}安。")


def ph_work():
    f, s = ri(2, 200), ri(1, 50)
    return pack("初中", "物理", f"用{f}牛的力沿力的方向推动{s}米，做功多少焦？", str(f * s),
                [str(f * s + f), str(f * s - s), str(2 * f * s)],
                f"W=Fs={f}×{s}={f * s}焦。")


def ph_power():
    w, t = ri(100, 9000), ri(2, 60)
    return pack("初中", "物理", f"{t}秒内做功{w}焦，功率是多少瓦？", num(w / t),
                [num(w / t + 10), num(w * t), num(w / (t + 1))],
                f"P=W/t={w}÷{t}={num(w / t)}瓦。")


def ph_heat():
    m, dt = ri(1, 20), ri(5, 100)
    v = 4200 * m * dt
    return pack("初中", "物理", f"质量{m}千克的水温度升高{dt}℃，吸收多少焦热量？〔c水=4.2×10³〕", str(v),
                [str(v + 4200), str(4200 * dt), str(420 * m * dt)],
                f"Q=cmΔt=4200×{m}×{dt}={v}焦。")


def ph_pressure():
    f, s = ri(2, 500), ri(1, 30)
    return pack("初中", "物理", f"压力{f}牛作用在{s}平方米的面积上，压强是多少帕？", num(f / s),
                [num(f / s + 1), num(f * s), num(f / (s + 1))],
                f"p=F/S={f}÷{s}={num(f / s)}帕。")


def ph_accel():
    m, f = ri(1, 50), ri(1, 500)
    return pack("高中", "物理", f"质量{m}kg 的物体受{f}N 合外力，加速度是？", num(f / m) + "m/s²",
                [num(f / m + 1) + "m/s²", num(f / (m + 1)) + "m/s²", num(f / m * 2) + "m/s²"],
                f"a=F/m={f}÷{m}={num(f / m)}m/s²。")


def ph_kinetic():
    m, v = ri(1, 20), ri(1, 30)
    e = 0.5 * m * v * v
    return pack("高中", "物理", f"质量{m}kg 的物体以{v}m/s 运动，动能是多少焦？", num(e),
                [num(m * v), num(e * 2), num(e + m)],
                f"Ek=½mv²=0.5×{m}×{v}²={num(e)}焦。")


# ----------------------------------------------------------------- 化学
def ch_mole():
    m, M = ri(1, 600), RNG.choice([18, 20, 32, 40, 44, 58.5, 63, 74, 80, 98, 100, 160, 180, 342, 400])
    v = m / M
    return pack("高中", "化学", f"{m}克某物质（摩尔质量{M}克/摩尔）的物质的量是多少摩尔？", num(v) + "mol",
                [num(v + 1) + "mol", num(v - 0.5) + "mol", num(m / (M / 2)) + "mol"],
                f"n=m/M={m}÷{M}={num(v)}mol。")


def ch_conc():
    n, vol = ri(1, 400) / 10, ri(1, 60) / 10
    v = n / vol
    return pack("高中", "化学", f"将{num(n)}mol 溶质配成{num(vol)}L 溶液，物质的量浓度是多少 mol/L？",
                num(v) + "mol/L",
                [num(v + 1) + "mol/L", num(n * vol) + "mol/L", num(v - 0.5) + "mol/L"],
                f"c=n/V={num(n)}÷{num(vol)}={num(v)}mol/L。")


def ch_mass_frac():
    m1, m2 = ri(1, 60), ri(20, 400)
    frac = m1 / (m1 + m2) * 100
    return pack("初中", "化学", f"把{m1}克食盐溶于{m2}克水中，溶质质量分数约是多少？", num(frac) + "%",
                [num(frac + 2) + "%", num(frac - 3) + "%", num(frac * 2) + "%"],
                f"质量分数={m1}÷({m1}+{m2})×100%≈{num(frac)}%。")


def ch_solution_mass():
    vol, rho = ri(2, 300), ri(1, 20)
    return pack("初中", "化学", f"某溶液密度{rho}克/毫升，{vol}毫升溶液的质量是多少克？", str(vol * rho),
                [str(vol * rho + vol), str(vol + rho), str(vol * rho - rho)],
                f"m=ρV={rho}×{vol}={vol * rho}克。")


def ch_mol_mass():
    el1, m1 = RNG.choice([("H", 1), ("C", 12), ("N", 14), ("O", 16), ("Na", 23), ("S", 32), ("Cl", 35.5)])
    el2, m2 = RNG.choice([("H", 1), ("C", 12), ("N", 14), ("O", 16), ("S", 32)])
    n1, n2 = ri(1, 4), ri(1, 3)
    v = m1 * n1 + m2 * n2
    sub1 = "" if n1 == 1 else str(n1)
    sub2 = "" if n2 == 1 else str(n2)
    formula = f"{el1}{sub1}{el2}{sub2}"
    return pack("高中", "化学", f"化合物 {formula} 的相对分子质量是多少？", num(v),
                [num(v + m1), num(v - m2), num(v * 2)],
                f"{el1}×{n1}+{el2}×{n2}={num(v)}。")


FAMILIES = {
    ("小学", "数学"): [ps_mul, ps_add, ps_sub, ps_div, ps_pct, ps_area, ps_perim, ps_unit],
    ("初中", "数学"): [ms_negadd, ms_lineq, ms_square, ms_ratio, ms_avg, ms_func, ms_power],
    ("高中", "数学"): [hs_arith, hs_geo_term, hs_abs, hs_exp, hs_combo, hs_mul_poly],
    ("初中", "物理"): [ph_speed, ph_density, ph_ohm, ph_work, ph_power, ph_heat, ph_pressure],
    ("高中", "物理"): [ph_accel, ph_kinetic, ph_work, ph_power],
    ("初中", "化学"): [ch_mass_frac, ch_solution_mass, ch_mole],
    ("高中", "化学"): [ch_mole, ch_conc, ch_mol_mass],
}


def check(q):
    """四道校验，任一不过就丢弃。"""
    if len(q["options"]) != 4:
        return False
    if len(set(q["options"])) != 4:
        return False
    if not q["answer"] or not (0 <= q["answer"][0] < 4):
        return False
    if not q["stem"].strip() or not q["explanation"].strip():
        return False
    return True


def build(min_group):
    out, seen, bad = [], set(), 0
    drop = []
    for (stage, subject), quota in QUOTAS.items():
        fams = FAMILIES[(stage, subject)]
        got, guard = 0, 0
        while got < quota and guard < quota * 40:
            guard += 1
            q = RNG.choice(fams)()
            if not q or not check(q):
                bad += 1
                continue
            if q["stem"] in seen:
                continue
            seen.add(q["stem"])
            got += 1
            q["id"] = f"{stage}-{subject}-{got:06d}"
            out.append(q)
    if min_group > 1:
        counts, kept = {}, []
        for q in out:
            k = f"{q['stage']}|{q['subject']}"
            counts[k] = counts.get(k, 0) + 1
        drop = [k for k, c in counts.items() if c < min_group]
        for q in out:
            if f"{q['stage']}|{q['subject']}" not in drop:
                kept.append(q)
        out = kept
    return out, bad, drop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", type=int, default=20261220)
    ap.add_argument("--min-group", type=int, default=25)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    global RNG
    RNG = random.Random(args.seed)

    out, bad, drop = build(args.min_group)
    if args.limit:
        out = out[: args.limit]

    d = pathlib.Path(args.out_dir)
    d.mkdir(parents=True, exist_ok=True)
    with (d / "bank.ndjson").open("w", encoding="utf-8") as f:
        for q in out:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")

    by_stage, by_subject, by_ss = {}, {}, {}
    idx = {}
    for i, q in enumerate(out):
        by_stage[q["stage"]] = by_stage.get(q["stage"], 0) + 1
        by_subject[q["subject"]] = by_subject.get(q["subject"], 0) + 1
        k = f"{q['stage']}|{q['subject']}"
        by_ss[k] = by_ss.get(k, 0) + 1
        idx.setdefault(k, []).append(i)

    meta = {"total": len(out), "byStage": by_stage, "bySubject": by_subject, "byStageSubject": by_ss}
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "groups.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"总计 {len(out)} 题，丢弃 {bad} 条")
    print("学段：", by_stage)
    print("科目：", by_subject)
    if drop:
        print("剔除残组：", drop)


if __name__ == "__main__":
    sys.exit(main())
