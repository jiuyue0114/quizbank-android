package com.doubao.quizbank

import android.content.Context
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.FileInputStream

/**
 * 扩充题库（约 10 万题）读取器。
 *
 * 题库打包成 NDJSON（一行一题，assets 里设为不压缩），随包携带 24MB 左右；
 * 启动时只读 meta.json（几百字节），真正取题时按行偏移随机读，不会把 10 万题全解析进内存。
 */
object BigBank {
    private const val NDJSON = "gen/bank.ndjson"
    private const val META = "gen/meta.json"
    private const val GROUPS = "gen/groups.json"

    @Volatile
    private var offsets: LongArray? = null
    private var metaObj: JSONObject? = null
    private var groupsObj: JSONObject? = null

    fun available(ctx: Context): Boolean = runCatching { ctx.assets.open(META).close() }.isSuccess

    fun meta(ctx: Context): JSONObject {
        metaObj?.let { return it }
        val text = ctx.assets.open(META).bufferedReader().use { it.readText() }
        val obj = JSONObject(text)
        metaObj = obj
        return obj
    }

    fun total(ctx: Context): Int = meta(ctx).optInt("total", 0)

    /** 某学段下各科目及题量，按题量降序 */
    fun subjects(ctx: Context, stage: String): List<Pair<String, Int>> {
        val by = meta(ctx).optJSONObject("byStageSubject") ?: return emptyList()
        val out = ArrayList<Pair<String, Int>>()
        val keys = by.keys()
        while (keys.hasNext()) {
            val k = keys.next()
            val parts = k.split("|")
            if (parts.size == 2 && parts[0] == stage) out.add(parts[1] to by.optInt(k))
        }
        return out.sortedByDescending { it.second }
    }

    fun count(ctx: Context, stage: String, subject: String): Int =
        meta(ctx).optJSONObject("byStageSubject")?.optInt("$stage|$subject", 0) ?: 0

    private fun groups(ctx: Context): JSONObject {
        groupsObj?.let { return it }
        val text = ctx.assets.open(GROUPS).bufferedReader().use { it.readText() }
        val obj = JSONObject(text)
        groupsObj = obj
        return obj
    }

    /** 扫一遍文件，记下每行起始偏移（24MB 只读一次，约几百毫秒） */
    private fun ensureOffsets(ctx: Context) {
        if (offsets != null) return
        synchronized(this) {
            if (offsets != null) return
            val fd = ctx.assets.openFd(NDJSON)
            FileInputStream(fd.fileDescriptor).use { fis ->
                val list = ArrayList<Long>(120_000)
                list.add(0L)
                val buf = ByteArray(1 shl 16)
                var pos = 0L
                while (true) {
                    val read = fis.read(buf)
                    if (read <= 0) break
                    for (i in 0 until read) {
                        if (buf[i] == '\n'.code.toByte()) list.add(pos + i + 1)
                    }
                    pos += read
                }
                offsets = list.toLongArray()
            }
        }
    }

    private fun readLine(ctx: Context, start: Long): String? {
        val fd = ctx.assets.openFd(NDJSON)
        FileInputStream(fd.fileDescriptor).use { fis ->
            fis.channel.position(start)
            val out = ByteArrayOutputStream(512)
            val buf = ByteArray(4096)
            while (true) {
                val read = fis.read(buf)
                if (read <= 0) break
                var end = -1
                for (i in 0 until read) {
                    if (buf[i] == '\n'.code.toByte()) {
                        end = i
                        break
                    }
                }
                if (end >= 0) {
                    out.write(buf, 0, end)
                    break
                }
                out.write(buf, 0, read)
            }
            val bytes = out.toByteArray()
            if (bytes.isEmpty()) return null
            return String(bytes, Charsets.UTF_8)
        }
    }

    fun pick(ctx: Context, stage: String, subject: String, n: Int): List<Question> {
        val key = "$stage|$subject"
        val lines = groups(ctx).optJSONArray(key) ?: return emptyList()
        if (lines.length() == 0) return emptyList()
        ensureOffsets(ctx)
        val offs = offsets ?: return emptyList()

        val idx = ArrayList<Int>(lines.length())
        for (i in 0 until lines.length()) idx.add(lines.optInt(i, -1))
        idx.shuffle()

        val out = ArrayList<Question>(n)
        for (lineNo in idx) {
            if (out.size >= n) break
            if (lineNo < 0 || lineNo >= offs.size) continue
            val text = readLine(ctx, offs[lineNo]) ?: continue
            val q = parse(text) ?: continue
            out.add(q)
        }
        return out
    }

    private fun parse(text: String): Question? = runCatching {
        val o = JSONObject(text)
        val optsJson = o.optJSONArray("options") ?: return null
        if (optsJson.length() < 2) return null
        val opts = ArrayList<String>(optsJson.length())
        for (i in 0 until optsJson.length()) opts.add(optsJson.optString(i))
        val ansJson = o.optJSONArray("answer") ?: return null
        val ans = ArrayList<Int>()
        for (i in 0 until ansJson.length()) {
            val v = ansJson.optInt(i, -1)
            if (v in opts.indices) ans.add(v)
        }
        if (ans.isEmpty()) return null
        Question(
            id = o.optString("id", "G"),
            stage = o.optString("stage", "未分类"),
            subject = o.optString("subject", "未分类"),
            grade = o.optString("grade"),
            type = o.optString("type", "single"),
            stem = o.optString("stem"),
            options = opts,
            answer = ans,
            explanation = o.optString("explanation"),
        )
    }.getOrNull()
}
