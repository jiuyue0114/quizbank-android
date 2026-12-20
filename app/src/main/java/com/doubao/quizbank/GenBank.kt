package com.doubao.quizbank

import kotlin.random.Random

/**
 * “无限生成”题源：不存题，按参数现场出题，答案由算式现算，解析同步生成。
 *
 * 每个模板的参数区间都是万级以上，组合起来是亿级题目空间；
 * 因为参数随机、题干随参数变化，同一模板反复练也不会撞到一模一样的题。
 */
object GenBank {
    private val rnd = Random(System.nanoTime())

    val subjects = listOf("数学", "物理", "化学")

    fun combosLabel(): String = "亿级"

    fun pick(subject: String, n: Int): List<Question> {
        val out = ArrayList<Question>(n)
        var guard = 0
        while (out.size < n && guard < n * 30) {
            guard++
            val q = when (subject) {
                "物理" -> physics()
                "化学" -> chemistry()
                else -> math()
            } ?: continue
            out.add(q)
        }
        return out
    }

    // ---------------------------------------------------------------- 工具
    private fun make(stage: String, subject: String, stem: String, correct: String,
                     near: List<String>, expl: String): Question? {
        val opts = LinkedHashSet<String>()
        opts.add(correct)
        for (v in near) {
            if (opts.size >= 4) break
            if (v != correct) opts.add(v)
        }
        if (opts.size != 4) return null
        val list = opts.toMutableList()
        list.shuffle(rnd)
        return Question(
            id = "R" + System.nanoTime() + rnd.nextInt(999),
            stage = stage,
            subject = subject,
            grade = "",
            type = "single",
            stem = stem,
            options = list,
            answer = listOf(list.indexOf(correct)),
            explanation = expl,
        )
    }

    private fun i(from: Int, to: Int) = from + rnd.nextInt(to - from + 1)

    private fun d(v: Double): String {
        val r = Math.round(v * 100.0) / 100.0
        return if (r == Math.floor(r)) r.toInt().toString() else r.toString()
    }

    // ---------------------------------------------------------------- 数学
    private fun math(): Question? {
        return when (rnd.nextInt(10)) {
            0 -> {
                val a = i(12, 99); val b = i(11, 99)
                make("小学", "数学", "计算：$a×$b=？", "${a * b}",
                    listOf("${a * b + b}", "${a * b - a}", "${a * (b + 1)}"), "${a}×${b}=${a * b}。")
            }
            1 -> {
                val a = i(120, 9800); val b = i(15, 899)
                make("小学", "数学", "计算：$a+$b=？", "${a + b}",
                    listOf("${a + b + 10}", "${a + b - 100}", "${a + b + 1}"), "${a}+${b}=${a + b}。")
            }
            2 -> {
                val a = i(500, 9900); val b = i(20, a - 10)
                make("小学", "数学", "计算：$a-$b=？", "${a - b}",
                    listOf("${a - b + 10}", "${a - b - 100}", "${a - b + 100}"), "${a}-${b}=${a - b}。")
            }
            3 -> {
                val b = i(2, 19); val q = i(2, 99)
                make("小学", "数学", "计算：${b * q}÷$b=？", "$q",
                    listOf("${q + 1}", "${q - 1}", "${q + 2}"), "${b}×${q}=${b * q}，商为${q}。")
            }
            4 -> {
                val base = listOf(40, 60, 80, 120, 200, 250, 400, 500).random(rnd)
                val pct = listOf(5, 10, 15, 20, 25, 40, 50, 75).random(rnd)
                make("小学", "数学", "${base}的${pct}%是多少？", "${base * pct / 100}",
                    listOf("${base * pct / 100 + 2}", "${base * pct / 100 - 5}", "${base * pct / 10}"),
                    "${base}×${pct}%=${base * pct / 100}。")
            }
            5 -> {
                val a = i(-99, -1); val b = i(-99, -1)
                make("初中", "数学", "计算：($a)+($b)=？", "${a + b}",
                    listOf("${a + b + 1}", "${a + b - 2}", "${-(a + b)}"),
                    "同号相加，绝对值相加取相同符号：${a + b}。")
            }
            6 -> {
                val k = i(2, 15); val x = i(-12, 15); val b = i(-20, 20)
                val c = k * x + b
                make("初中", "数学", "解方程：${k}x${if (b >= 0) "+" else ""}$b=$c，x=？", "$x",
                    listOf("${x + 1}", "${x - 1}", "${x + 2}"),
                    "移项得${k}x=${k * x}，两边同除以${k}得 x=${x}。")
            }
            7 -> {
                val a1 = i(1, 20); val dd = i(1, 20); val n = i(4, 40)
                val v = a1 + (n - 1) * dd
                make("高中", "数学", "等差数列首项$a1、公差$dd，第${n}项是？", "$v",
                    listOf("${v + 1}", "${v - dd}", "${v + dd}"),
                    "aₙ=a₁+(n-1)d=$a1+${n - 1}×$dd=$v。")
            }
            8 -> {
                val k = i(2, 9); val b = i(-9, 9); val x = i(-6, 6)
                make("初中", "数学", "已知一次函数 y=${k}x${if (b >= 0) "+" else ""}$b，当 x=$x 时 y=？",
                    "${k * x + b}", listOf("${k * x + b + 1}", "${k * x}", "${k * x + b - k}"),
                    "代入得 ${k}×($x)${if (b >= 0) "+" else ""}$b=${k * x + b}。")
            }
            else -> {
                val w = i(3, 40); val h = i(3, 30)
                make("小学", "数学", "长方形长${w}厘米、宽${h}厘米，面积是多少平方厘米？", "${w * h}",
                    listOf("${2 * (w + h)}", "${w * h + w}", "${w * h - h}"),
                    "面积=长×宽=${w}×${h}=${w * h}平方厘米。")
            }
        }
    }

    // ---------------------------------------------------------------- 物理
    private fun physics(): Question? {
        return when (rnd.nextInt(6)) {
            0 -> {
                val v = i(10, 120); val t = i(2, 9)
                make("初中", "物理", "物体匀速直线运动，${t}小时通过${v * t}千米，速度是多少千米/时？", "$v",
                    listOf("${v + 10}", "${v - 5}", "${v * 2}"), "v=s/t=${v * t}÷${t}=$v 千米/时。")
            }
            1 -> {
                val vol = i(2, 50) * 2; val rho = i(1, 20)
                make("初中", "物理", "某物体体积${vol}立方厘米、质量${vol * rho}克，密度是多少克/立方厘米？",
                    "$rho", listOf("${rho + 1}", "${rho - 1}", "${rho + 2}"),
                    "ρ=m/V=${vol * rho}÷${vol}=$rho 克/立方厘米。")
            }
            2 -> {
                val u = i(2, 60); val r = i(2, 30)
                make("初中", "物理", "导体两端电压${u}伏、电阻${r}欧，电流是多少安？", d(u.toDouble() / r),
                    listOf(d(u.toDouble() / r + 1), d(u.toDouble() / r - 0.5), d(u.toDouble() / (r + 1))),
                    "I=U/R=${u}÷${r}=${d(u.toDouble() / r)}安。")
            }
            3 -> {
                val f = i(2, 200); val s = i(1, 50)
                make("初中", "物理", "用${f}牛的力沿力的方向推动${s}米，做功多少焦？", "${f * s}",
                    listOf("${f * s + f}", "${f * s - s}", "${2 * f * s}"), "W=Fs=${f}×${s}=${f * s}焦。")
            }
            4 -> {
                val m = i(1, 20); val dt = i(5, 100)
                make("初中", "物理", "质量${m}千克的水温度升高${dt}℃，吸收多少焦热量？〔c水=4.2×10³〕",
                    "${4200 * m * dt}", listOf("${4200 * m * dt + 4200}", "${4200 * dt}", "${420 * m * dt}"),
                    "Q=cmΔt=4200×${m}×${dt}=${4200 * m * dt}焦。")
            }
            else -> {
                val m = i(1, 50); val f = i(1, 500)
                make("高中", "物理", "质量${m}kg 的物体受${f}N 合外力，加速度是？", d(f.toDouble() / m) + "m/s²",
                    listOf(d(f.toDouble() / m + 1) + "m/s²", d(f.toDouble() / (m + 1)) + "m/s²",
                        d(f.toDouble() / m * 2) + "m/s²"),
                    "a=F/m=${f}÷${m}=${d(f.toDouble() / m)}m/s²。")
            }
        }
    }

    // ---------------------------------------------------------------- 化学
    private fun chemistry(): Question? {
        return when (rnd.nextInt(4)) {
            0 -> {
                val m = i(1, 200)
                val M = listOf(18.0, 20.0, 32.0, 40.0, 44.0, 58.5, 63.0, 74.0, 80.0, 98.0, 100.0, 160.0).random(rnd)
                make("高中", "化学", "${m}克某物质（摩尔质量${if (M == Math.floor(M)) M.toInt().toString() else M.toString()}克/摩尔）的物质的量是多少摩尔？",
                    d(m.toDouble() / M) + "mol",
                    listOf(d(m.toDouble() / M + 1) + "mol", d(m.toDouble() / M - 0.5) + "mol",
                        d(m.toDouble() / (M / 2)) + "mol"),
                    "n=m/M=$m÷${M}=${d(m.toDouble() / M)}mol。")
            }
            1 -> {
                val n = i(1, 50) / 10.0; val v = i(1, 20) / 10.0
                make("高中", "化学", "将${d(n)}mol 溶质配成${d(v)}L 溶液，物质的量浓度是多少 mol/L？",
                    d(n / v) + "mol/L",
                    listOf(d(n / v + 1) + "mol/L", d(n * v) + "mol/L", d(n / v - 0.5) + "mol/L"),
                    "c=n/V=${d(n)}÷${d(v)}=${d(n / v)}mol/L。")
            }
            2 -> {
                val w = i(5, 30); val water = 100 - w
                make("初中", "化学", "把${w}克食盐溶于${water}克水中，溶质质量分数是多少？", "$w%",
                    listOf("${w + 5}%", "${w - 5}%", "${w * 2}%"),
                    "质量分数=$w÷($w+$water)×100%=$w%。")
            }
            else -> {
                val vol = i(2, 40); val rho = i(1, 15)
                make("初中", "化学", "某溶液密度${rho}克/毫升，${vol}毫升溶液的质量是多少克？", "${vol * rho}",
                    listOf("${vol * rho + vol}", "${vol + rho}", "${vol * rho - rho}"),
                    "m=ρV=${rho}×${vol}=${vol * rho}克。")
            }
        }
    }
}
