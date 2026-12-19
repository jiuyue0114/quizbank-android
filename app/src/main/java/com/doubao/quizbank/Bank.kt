package com.doubao.quizbank

import android.content.Context
import org.json.JSONArray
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
        val arr = runCatching { JSONArray(text) }.getOrNull() ?: return emptyList()
        val out = ArrayList<Question>(arr.length())
        for (i in 0 until arr.length()) {
            val o = arr.optJSONObject(i) ?: continue
            val optsJson = o.optJSONArray("options") ?: continue
            val opts = ArrayList<String>(optsJson.length())
            for (j in 0 until optsJson.length()) opts.add(optsJson.optString(j))

            val ansJson = o.optJSONArray("answer")
            val ans = ArrayList<Int>()
            if (ansJson != null) {
                for (j in 0 until ansJson.length()) {
                    val v = ansJson.optInt(j, -1)
                    if (v in opts.indices) ans.add(v)
                }
            }
            if (opts.isEmpty() || ans.isEmpty()) continue

            out.add(
                Question(
                    id = o.optString("id", "Q$i"),
                    stage = o.optString("stage", "未分类"),
                    subject = o.optString("subject", "未分类"),
                    grade = o.optString("grade"),
                    type = o.optString("type", "single"),
                    stem = o.optString("stem"),
                    options = opts,
                    answer = ans,
                    explanation = o.optString("explanation"),
                )
            )
        }
        return out
    }
}
