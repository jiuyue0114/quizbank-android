package com.doubao.quizbank

import android.content.Context
import android.os.Bundle
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

private val GREEN = Color(0xFF2E7D32)
private val RED = Color(0xFFC62828)
private val AMBER = Color(0xFFE65100)
private val STAGES = listOf("全部", "小学", "初中", "高中")
private val LETTERS = listOf("A", "B", "C", "D", "E", "F")
private val DURATIONS = listOf(0, 5, 10, 15, 20, 30, 45, 60)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { QuizApp() } }
    }
}

private fun durationLabel(minutes: Int): String = if (minutes == 0) "不限时" else "$minutes 分"

@Composable
private fun QuizApp() {
    val ctx = LocalContext.current
    val prefs = remember { ctx.getSharedPreferences("quizbank", Context.MODE_PRIVATE) }

    var questions by remember { mutableStateOf(Bank.load(ctx)) }
    var bankLabel by remember { mutableStateOf(Bank.label(ctx)) }
    var page by remember { mutableStateOf("home") }
    var queue by remember { mutableStateOf<List<Question>>(emptyList()) }
    var minutes by remember { mutableIntStateOf(0) }
    var wrongIds by remember { mutableStateOf(prefs.getStringSet("wrong", emptySet()) ?: emptySet()) }

    fun saveWrong(ids: Set<String>) {
        wrongIds = ids
        prefs.edit().putStringSet("wrong", ids).apply()
    }

    fun start(list: List<Question>, limitMinutes: Int) {
        if (list.isEmpty()) return
        queue = list
        minutes = limitMinutes
        page = "quiz"
    }

    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        val raw = runCatching {
            ctx.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
        }.getOrNull()
        if (raw.isNullOrBlank()) {
            Toast.makeText(ctx, "读不到文件内容", Toast.LENGTH_SHORT).show()
            return@rememberLauncherForActivityResult
        }
        val count = Bank.saveImport(ctx, raw)
        if (count == 0) {
            Toast.makeText(ctx, "题库格式不对（需要至少 5 题、含 options 与 answer）", Toast.LENGTH_LONG).show()
        } else {
            questions = Bank.load(ctx)
            bankLabel = Bank.label(ctx)
            Toast.makeText(ctx, "已导入 $count 题", Toast.LENGTH_SHORT).show()
        }
    }

    when (page) {
        "home" -> HomeScreen(
            all = questions,
            bankLabel = bankLabel,
            wrongCount = wrongIds.size,
            onStart = { list, mins -> start(list, mins) },
            onReviewWrong = { start(questions.filter { it.id in wrongIds }, 0) },
            onImport = { picker.launch(arrayOf("application/json", "text/plain", "*/*")) },
            onRestore = {
                Bank.useBuiltIn(ctx)
                questions = Bank.load(ctx)
                bankLabel = Bank.label(ctx)
                Toast.makeText(ctx, "已恢复内置题库", Toast.LENGTH_SHORT).show()
            },
        )
        "quiz" -> QuizScreen(
            queue = queue,
            minutes = minutes,
            onQuit = { page = "home" },
            onWrong = { id -> saveWrong(wrongIds + id) },
            onRight = { id -> if (id in wrongIds) saveWrong(wrongIds - id) },
            onFinish = { page = "result" },
        )
        else -> ResultScreen(
            queue = queue,
            wrongIds = wrongIds,
            onRetryWrong = { start(questions.filter { it.id in wrongIds }, 0) },
            onHome = { page = "home" },
        )
    }
}

@Composable
private fun HomeScreen(
    all: List<Question>,
    bankLabel: String,
    wrongCount: Int,
    onStart: (List<Question>, Int) -> Unit,
    onReviewWrong: () -> Unit,
    onImport: () -> Unit,
    onRestore: () -> Unit,
) {
    var stage by remember { mutableStateOf("全部") }
    var subject by remember { mutableStateOf("全部") }
    var size by remember { mutableIntStateOf(20) }
    var minutes by remember { mutableIntStateOf(0) }

    val byStage = all.filter { stage == "全部" || it.stage == stage }
    val subjects = listOf("全部") + byStage.map { it.subject }.distinct().sorted()
    val pool = byStage.filter { subject == "全部" || it.subject == subject }

    Scaffold { inner ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(inner)
                .verticalScroll(rememberScrollState())
                .padding(20.dp)
        ) {
            Text("全科题库练习", fontSize = 26.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(4.dp))
            Text(
                "$bankLabel · ${all.size} 题 · 只给参考答案，不代答不提交",
                fontSize = 13.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(Modifier.height(16.dp))

            Text("学段", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(STAGES) { s ->
                    FilterChip(
                        selected = stage == s,
                        onClick = {
                            stage = s
                            subject = "全部"
                        },
                        label = { Text(s) }
                    )
                }
            }

            Spacer(Modifier.height(12.dp))
            Text("科目", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(subjects) { s ->
                    FilterChip(
                        selected = subject == s,
                        onClick = { subject = s },
                        label = { Text(s) }
                    )
                }
            }

            Spacer(Modifier.height(12.dp))
            Text("题量", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(10, 20, 50, 9999).forEach { n ->
                    FilterChip(
                        selected = size == n,
                        onClick = { size = n },
                        label = { Text(if (n == 9999) "全部" else "$n 题") }
                    )
                }
            }

            Spacer(Modifier.height(12.dp))
            Text("时长（自己定）", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(DURATIONS) { m ->
                    FilterChip(
                        selected = minutes == m,
                        onClick = { minutes = m },
                        label = { Text(durationLabel(m)) }
                    )
                }
            }

            Spacer(Modifier.height(16.dp))
            Text(
                "当前可选 ${pool.size} 题" + if (minutes > 0) " · 限时 $minutes 分钟" else " · 不限时",
                fontSize = 13.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Spacer(Modifier.height(10.dp))

            Button(
                onClick = {
                    val picked = if (size >= pool.size) pool.shuffled() else pool.shuffled().take(size)
                    onStart(picked, minutes)
                },
                modifier = Modifier.fillMaxWidth(),
                enabled = pool.isNotEmpty()
            ) {
                Text("开始练习", fontSize = 16.sp)
            }

            Spacer(Modifier.height(10.dp))
            OutlinedButton(
                onClick = onReviewWrong,
                modifier = Modifier.fillMaxWidth(),
                enabled = wrongCount > 0
            ) {
                Text(if (wrongCount > 0) "只看错题（$wrongCount）" else "错题本是空的")
            }

            Spacer(Modifier.height(18.dp))
            Text("题库迭代", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedButton(onClick = onImport, modifier = Modifier.weight(1f)) {
                    Text("导入题库")
                }
                OutlinedButton(onClick = onRestore, modifier = Modifier.weight(1f)) {
                    Text("恢复内置")
                }
            }
            Spacer(Modifier.height(6.dp))
            Text(
                "导入一个 JSON 文件即可整体替换题库；题目字段见 README。",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Spacer(Modifier.height(18.dp))
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
                Column(Modifier.padding(14.dp)) {
                    Text("怎么用", fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "① 选题、选时长 → 自己作答 → 点“查看参考答案”\n" +
                            "② 答错自动进错题本，可单独重做\n" +
                            "③ 答案与解析只用于自学核对",
                        fontSize = 12.sp,
                        lineHeight = 18.sp
                    )
                }
            }
            Spacer(Modifier.height(10.dp))
        }
    }
}

@Composable
private fun QuizScreen(
    queue: List<Question>,
    minutes: Int,
    onQuit: () -> Unit,
    onWrong: (String) -> Unit,
    onRight: (String) -> Unit,
    onFinish: () -> Unit,
) {
    var index by remember { mutableIntStateOf(0) }
    var selected by remember { mutableStateOf<Set<Int>>(emptySet()) }
    var revealed by remember { mutableStateOf(false) }
    var elapsed by remember { mutableLongStateOf(0L) }
    var drained by remember { mutableStateOf(false) }

    val limitSec = minutes * 60L

    LaunchedEffect(Unit) {
        while (true) {
            delay(1000)
            elapsed += 1
            if (limitSec > 0 && elapsed >= limitSec && !drained) {
                drained = true
                onFinish()
                break
            }
        }
    }

    val q = queue.getOrNull(index) ?: return

    Scaffold { inner ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(inner)
                .padding(18.dp)
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("${index + 1}/${queue.size}", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.width(10.dp))
                Text(
                    "${q.stage} · ${q.subject} · ${q.grade}",
                    fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.weight(1f))
                Text(
                    if (limitSec > 0) "%d:%02d".format(
                        (limitSec - elapsed).coerceAtLeast(0) / 60,
                        (limitSec - elapsed).coerceAtLeast(0) % 60
                    ) else "%d:%02d".format(elapsed / 60, elapsed % 60),
                    fontSize = 14.sp,
                    fontWeight = FontWeight.SemiBold,
                    color = if (limitSec > 0 && limitSec - elapsed < 300) RED else MaterialTheme.colorScheme.onSurfaceVariant
                )
                Spacer(Modifier.width(4.dp))
                TextButton(onClick = onQuit) { Text("退出") }
            }

            Spacer(Modifier.height(10.dp))
            Column(
                Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
            ) {
                Text(q.stem, fontSize = 18.sp, lineHeight = 28.sp, fontWeight = FontWeight.Medium)
                Spacer(Modifier.height(16.dp))

                q.options.forEachIndexed { i, text ->
                    val isAnswer = i in q.answer
                    val isPicked = i in selected
                    val marker = when {
                        revealed && isAnswer -> GREEN
                        revealed && isPicked -> RED
                        isPicked -> MaterialTheme.colorScheme.primary
                        else -> MaterialTheme.colorScheme.outlineVariant
                    }
                    Card(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(bottom = 10.dp)
                            .clickable(enabled = !revealed) {
                                selected = if (q.type == "multiple") {
                                    if (isPicked) selected - i else selected + i
                                } else {
                                    setOf(i)
                                }
                            },
                        colors = CardDefaults.cardColors(
                            containerColor = if (revealed && isAnswer)
                                GREEN.copy(alpha = 0.10f)
                            else MaterialTheme.colorScheme.surface
                        ),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Row(Modifier.padding(14.dp), verticalAlignment = Alignment.Top) {
                            Box(
                                Modifier
                                    .background(marker, RoundedCornerShape(50))
                                    .padding(horizontal = 8.dp, vertical = 2.dp)
                            ) {
                                Text(
                                    if (i in LETTERS.indices) LETTERS[i] else "${i + 1}",
                                    fontSize = 12.sp,
                                    color = if (marker == MaterialTheme.colorScheme.outlineVariant)
                                        MaterialTheme.colorScheme.onSurface
                                    else Color.White
                                )
                            }
                            Spacer(Modifier.width(10.dp))
                            Text(text, fontSize = 15.sp, lineHeight = 22.sp)
                        }
                    }
                }

                if (revealed) {
                    Spacer(Modifier.height(6.dp))
                    val correct = selected == q.answer.toSet()
                    Text(
                        if (correct) "答对了"
                        else "答错了，参考答案：" + q.answer.joinToString("、") {
                            if (it in LETTERS.indices) LETTERS[it] else "${it + 1}"
                        },
                        fontSize = 15.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = if (correct) GREEN else RED
                    )
                    Spacer(Modifier.height(8.dp))
                    Card(
                        colors = CardDefaults.cardColors(containerColor = Color(0xFFFFF8E1)),
                        shape = RoundedCornerShape(12.dp)
                    ) {
                        Column(Modifier.padding(14.dp)) {
                            Text("解析（仅供参考）", fontSize = 12.sp, color = AMBER)
                            Spacer(Modifier.height(4.dp))
                            Text(q.explanation, fontSize = 14.sp, lineHeight = 21.sp)
                        }
                    }
                }
                Spacer(Modifier.height(12.dp))
            }

            Button(
                onClick = {
                    if (!revealed) {
                        revealed = true
                        if (selected == q.answer.toSet()) onRight(q.id) else onWrong(q.id)
                    } else if (index + 1 < queue.size) {
                        index += 1
                        selected = emptySet()
                        revealed = false
                    } else {
                        onFinish()
                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(50.dp),
                enabled = revealed || selected.isNotEmpty()
            ) {
                Text(
                    if (!revealed) "查看参考答案"
                    else if (index + 1 < queue.size) "下一题"
                    else "看结果",
                    fontSize = 16.sp
                )
            }
        }
    }
}

@Composable
private fun ResultScreen(
    queue: List<Question>,
    wrongIds: Set<String>,
    onRetryWrong: () -> Unit,
    onHome: () -> Unit,
) {
    val total = queue.size
    val wrong = queue.count { it.id in wrongIds }
    val right = total - wrong
    val rate = if (total == 0) 0 else right * 100 / total

    Scaffold { inner ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(inner)
                .padding(24.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Spacer(Modifier.height(40.dp))
            Text("本轮结果", fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.height(24.dp))
            Text(
                "$rate%",
                fontSize = 64.sp,
                fontWeight = FontWeight.Bold,
                color = if (rate >= 80) GREEN else AMBER
            )
            Text("正确 $right / $total", fontSize = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(20.dp))
            Text(
                if (wrong == 0) "没有错题，保持这个状态" else "错题 $wrong 道，已进错题本",
                fontSize = 14.sp
            )
            Spacer(Modifier.weight(1f))
            Button(onClick = onRetryWrong, modifier = Modifier.fillMaxWidth(), enabled = wrong > 0) {
                Text("重做错题")
            }
            Spacer(Modifier.height(10.dp))
            OutlinedButton(onClick = onHome, modifier = Modifier.fillMaxWidth()) {
                Text("回首页")
            }
        }
    }
}
