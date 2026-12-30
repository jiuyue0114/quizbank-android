package com.doubao.quizbank

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** 一道题：单选/多选，answer 为正确选项下标（0 起） */
data class Question(
    val id: String,
    val stage: String,
    val subject: String,
    val grade: String,
    val type: String,
    val stem: String,
    val options: List<String>,
    val answer: List<Int>,
    val explanation: String,
)

object Bank {
    private const val IMPORTED = "imported_bank.json"

    fun importedFile(ctx: Context): File = File(ctx.filesDir, IMPORTED)

    /** 有导入题库就用导入的，否则用内置 assets */
    fun load(ctx: Context): List<Question> {
        val custom = importedFile(ctx)
        if (custom.exists()) {
            val got = parse(custom.readText())
            if (got.isNotEmpty()) return got
        }
        val text = runCatching {
            ctx.assets.open("bank.json").bufferedReader().use { it.readText() }
        }.getOrNull() ?: return emptyList()
        return parse(text)
    }

    fun label(ctx: Context): String = if (importedFile(ctx).exists()) "自定义题库" else "内置题库"

    fun useBuiltIn(ctx: Context) {
        importedFile(ctx).delete()
    }

    fun validateCount(raw: String): Int = parse(raw).size

    /** 校验通过（至少 5 题）才落盘，返回题数；不通过返回 0 */
    fun saveImport(ctx: Context, raw: String): Int {
        val count = parse(raw).size
        if (count < 5) return 0
        importedFile(ctx).writeText(raw)
        return count
    }

    private fun parse(text: String): List<Question> {
        val trimmed = text.trim()
        val out = ArrayList<Question>()
        // 两种题型都能吃：JSON 数组（内置题库）与 NDJSON（题库管线导出的整库，一行一题）
        if (trimmed.startsWith("{")) {
            trimmed.lineSequence().forEach { line ->
                if (line.isNotBlank()) {
                    runCatching { JSONObject(line) }.getOrNull()?.let { toQuestion(it, out.size) }?.let { out.add(it) }
                }
            }
            return out
        }
        val arr = runCatching { JSONArray(trimmed) }.getOrNull() ?: return emptyList()
        for (i in 0 until arr.length()) {
            arr.optJSONObject(i)?.let { toQuestion(it, i) }?.let { out.add(it) }
        }
        return out
    }

    /** 单题解析：兼容题库管线的技能格式（answer 写选项文本 / 字母 / 对错），也兼容下标格式 */
    private fun toQuestion(o: JSONObject, index: Int): Question? {
        val stem = o.optString("stem").trim()
        if (stem.isEmpty()) return null

        val opts = ArrayList<String>()
        o.optJSONArray("options")?.let { arr ->
            for (j in 0 until arr.length()) opts.add(arr.optString(j).trim())
        }
        val rawType = o.optString("type", "single").lowercase()

        val ans = ArrayList<Int>()
        val ansJson = o.optJSONArray("answer")
        var textOnly = false
        if (ansJson != null) {
            for (j in 0 until ansJson.length()) {
                val v = ansJson.opt(j)
                when (v) {
                    is Int -> if (v in opts.indices) ans.add(v)
                    is Number -> { val k = v.toInt(); if (k in opts.indices) ans.add(k) }
                    else -> {
                        textOnly = true
                        val t = v.toString().trim()
                        val hit = indexOfOption(opts, t)
                        if (hit >= 0 && !ans.contains(hit)) ans.add(hit)
                    }
                }
            }
        }

        // 判断题：没有选项就补「正确 / 错误」，答案写成 对/错/√/× 也能落地
        if (opts.isEmpty() && (rawType == "judge" || textOnly || ansJson == null)) {
            val flag = judgeFlag(ansJson)
            if (flag != null) {
                opts.add("正确"); opts.add("错误")
                ans.clear(); ans.add(if (flag) 0 else 1)
            }
        }
        if (opts.isEmpty() || ans.isEmpty()) return null

        return Question(
            id = o.optString("id").ifEmpty { "Q$index" },
            stage = o.optString("stage").ifEmpty { "未分类" },
            subject = o.optString("subject").ifEmpty { "未分类" },
            grade = o.optString("grade"),
            type = if (ans.size > 1) "multiple" else "single",
            stem = stem,
            options = opts,
            answer = ans.sorted(),
            explanation = o.optString("explanation").ifEmpty { o.optString("note") },
        )
    }

    /** 选项文本 → 下标：先精确比，再忽略标点空白比，最后认单个字母 */
    private fun indexOfOption(opts: List<String>, answer: String): Int {
        if (answer.isEmpty()) return -1
        val key = normText(answer)
        opts.forEachIndexed { i, o -> if (normText(o) == key) return i }
        if (answer.length == 1) {
            val i = answer.uppercase()[0] - 'A'
            if (i in opts.indices) return i
        }
        return -1
    }

    private fun normText(s: String): String =
        s.trim().replace(Regex("^[A-Ha-h]\\s*[.、．)）:：]\\s*"), "").replace(Regex("[\\s\\u3000，。、；：？！（）()\\[\\]【】]"), "").lowercase()

    private fun judgeFlag(arr: JSONArray?): Boolean? {
        if (arr == null) return null
        for (j in 0 until arr.length()) {
            when (normText(arr.opt(j).toString())) {
                "对", "正确", "是", "√", "✓", "t", "true" -> return true
                "错", "错误", "否", "×", "✗", "f", "false" -> return false
            }
        }
        return null
    }

}
