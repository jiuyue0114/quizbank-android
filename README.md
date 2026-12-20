# 全科题库练习（Android）

一个纯本地、离线可用的刷题 App：小学—初中—高中，只给参考答案与解析，不代答、不联网提交。题库可自由迭代。

包名 `com.doubao.quizbank`，minSdk 26，targetSdk 35，Kotlin + Jetpack Compose，无任何第三方依赖。

## 三种题源

| 题源 | 规模 | 存储 | 说明 |
|---|---|---|---|
| 精编题库 | 1,021 题 | assets/bank.json（316KB） | 手写稿，覆盖各学段主干知识点 |
| 扩充题库 | **101,196 题** | assets/gen/（25MB，NDJSON） | 随包离线，按学段/科目随机抽题 |
| 无限生成 | 亿级组合 | **0 字节** | 运行时按参数出题，答案现算 |

首页可切换题源，学段 × 科目 × 题量（10/20/50/全部）× 时长（不限时 / 5–60 分）自由组合。

## 扩充题库的规模与分布

| 学段 | 题量 |
|---|---|
| 小学 | 37,216 |
| 初中 | 34,855 |
| 高中 | 29,125 |

| 科目 | 题量 |
|---|---|
| 数学 | 75,000 |
| 物理 | 13,500 |
| 化学 | 11,500 |
| 历史 | 527 |
| 英语 | 272 |
| 地理 | 261 |
| 语文 | 103 |
| 生物 | 33 |

生成时做三项校验，异常 0 题：四选项互不重复、答案下标不越界、题干去重。

**为什么数学占比高**：数值型题目可以由算式和参数区间无限扩张；文科必须有真实语料（古诗文、词表、常识条目）才能出题，凭空生成会变成假题。所以扩充库以数理化为主，文科靠精编题库补。

## 为什么不做“一亿道实体题”

一道四选一题（题干 + 4 选项 + 答案 + 解析）约 310 字节：

- 1 亿题 ≈ 31 GB，手机装不下，SQLite 索引还要再吃 15–20 GB；
- 全国十年高考真题总量只有几十万道，“一亿道真题”在现实中不存在；
- 按每天 100 题算，1 亿题要做 2,740 年。

所以走两条并行路线：随包 10 万实体题（可离线、可检索、有解析）+ 运行时亿级生成（不占存储、答案现算）。

## 目录结构

```
app/src/main/
├── assets/
│   ├── bank.json               # 精编 1021 题
│   └── gen/
│       ├── bank.ndjson         # 扩充 101,196 题，一行一题
│       ├── meta.json           # 总数 / 学段 / 科目 / 学段-科目 分布
│       └── groups.json         # 每个 学段|科目 对应的行号列表
└── java/com/doubao/quizbank/
    ├── Bank.kt                 # 精编题库加载与 SAF 导入
    ├── BigBank.kt              # NDJSON 随机读取（行偏移 + 频道定位）
    ├── GenBank.kt              # 运行时出题（数理化模板族）
    └── MainActivity.kt         # 首页 / 答题 / 结果 三屏
tools/
├── gen_big.py                  # 扩充题库生成器
├── gen_bank.py                 # 早期小样例题生成
├── merge_bank.py               # 合并多个题库文件
└── extract_bank_from_apk.py    # 从旧 APK 里反解题库
```

## 关键实现点

**为什么 NDJSON + 行偏移**：10 万题全解析进内存要 60MB 以上。改成一行一题、按行偏移随机定位后，取 20 题只读 20 行，冷启动峰值内存不到 2MB。

**必须关闭资源压缩**：`app/build.gradle.kts` 里

```kotlin
androidResources { noCompress += listOf("ndjson", "json") }
```

否则 `AssetManager.openFd()` 拿不到真实偏移。

**App 端取题**：`BigBank.pick()` 按 groups.json 取行号 → 随机 → `FileInputStream.channel.position(offset)` 定位 → 只解码该行 UTF-8。

## 构建

```bash
export JAVA_HOME=$HOME/android/jdk17
export ANDROID_HOME=$HOME/android/sdk
gradle assembleDebug     # 产物约 34MB
```

## 重新生成扩充题库

```bash
python3 tools/gen_big.py --out-dir app/src/main/assets/gen --seed 20261220 --min-group 25
```

- `--min-group`：题量不足 N 的“学段|科目”整组剔除，避免残组；
- `--limit`：只生成前 N 题，用于调试；
- 输出后同步写入 `meta.json` 与 `groups.json`。

## 题库格式

```json
{"id":"小学-数学-000001","stage":"小学","subject":"数学","grade":"","type":"single","stem":"计算：24×13=？","options":["312","336","324","288"],"answer":[0],"explanation":"24×13=312。"}
```

App 内“导入题库”接受同样结构的 JSON 数组（至少 5 题），导入后整体替换内置题库，“恢复内置”可撤回。

## 边界

- 只给参考答案，不做代答、代交作业，不接入任何在线答题平台；
- 不含也不会抓取他方付费题库或未授权真题扫描件；要加真题，请自行把授权文件按上面的 JSON 结构放进来；
- 本仓库不放 APK 与 25MB 题库二进制，只放源码与生成脚本，安装包另行分发。
