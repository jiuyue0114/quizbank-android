> 小学—高中全科题库练习 App。离线、零权限、**只给参考答案与解析，不代答、不自动提交**。

## 这是什么

一个自己写题、自己刷题的安卓 App（Kotlin + Jetpack Compose），题库存在手机本地，不联网、不埋点、不申请任何权限。

| 功能 | 说明 |
| --- | --- |
| 选题 | 学段（小学/初中/高中）→ 科目 → 题量（10 / 20 / 50 / 全部） |
| 时长自由选 | 不限时、5、10、15、20、30、45、60 分钟；到点自动收卷 |
| 答题 | 自己选，点“查看参考答案”后绿/红标出对错并展开解析 |
| 错题本 | 答错自动入库，可一键重做；答对后自动移出 |
| 题库迭代 | 导入 JSON 整体替换题库，或“恢复内置”，不用重装 App |

## 题库

完整题库 1021 题，学段分布：小学 364 / 初中 462 / 高中 195；科目：数学 347、英语 175、地理 118、语文 104、化学 78、历史 72、物理 63、生物 33、道德与法治 19、科学 12。

由于仓库只适合放文本，**仓库自带的 `app/src/main/assets/bank.json` 是 69 道分层样例题**（每个学段-科目组抽 3 题），直接 clone 就能编译运行。拿全量 1021 题有两种方式：

1. 从 APK 里取（一条命令）：
```bash
python3 tools/extract_bank_from_apk.py 全科题库练习-1021题.apk -o app/src/main/assets/bank.json
```
2. 自己重新生成：
```bash
python3 tools/gen_bank.py --out /tmp/gen.json
python3 tools/merge_bank.py --base app/src/main/assets/bank.json /tmp/gen.json --out app/src/main/assets/bank.json
```

### 题库字段

```json
[
 {
  "id": "Q0001",
  "stage": "小学",
  "subject": "数学",
  "grade": "三年级",
  "type": "single",
  "stem": "一箱苹果有48个，平均分给6个小朋友，每人分到多少个？",
  "options": ["6个", "8个", "9个", "12个"],
  "answer": [1],
  "explanation": "48÷6=8。"
 }
]
```

`answer` 是正确选项的**下标**（0 起），多选就写多个；`type` 支持 `single` / `multiple`。导入时 App 会校验，少于 5 题或字段不对会拒收。

## 构建

需要 JDK 17 + Android SDK（platform 35、build-tools 35.0.0）+ Gradle 8.13。

```bash
export JAVA_HOME=/path/to/jdk17
export ANDROID_HOME=/path/to/android-sdk
gradle assembleDebug
# 产物：app/build/outputs/apk/debug/app-debug.apk
```

`local.properties` 需自己建，内容 `sdk.dir=/path/to/android-sdk`（已在 .gitignore）。

## 目录

```
app/src/main/assets/bank.json          题库（仓库内为 69 题样例）
app/src/main/java/.../Bank.kt          题库解析、导入与恢复内置
app/src/main/java/.../MainActivity.kt  首页 / 答题页 / 结果页、时长、错题本
tools/gen_bank.py                      母题生成器（数据表 + 算式，可加行扩题）
tools/merge_bank.py                    多题源合并（支持 txt 里的 A.选项 / 答案：A）
tools/extract_bank_from_apk.py         从 APK 扒出完整题库
```

## 加题

* **改表批量出题**：`tools/gen_bank.py` 里的 `PROVINCE_ABBR`、`CAPITALS`、`ELEMENTS`、`YEARS`、`IDIOMS` 等字典直接加行；算式类调 `range()` 数量。生成器内置去重与“四选项不重复、答案不越界”校验。
* **用自己的题源**：`tools/merge_bank.py` 吃 `.txt`，一块一题，选项写 `A. …`，答案写 `答案：A` / `【答案】AC` / `答案：对`。

## 边界

* 没有自动答题、自动提交、浏览器/ADB 自动化，也不提供任何绕过考试或竞赛风控的手段。
* 不收录他人平台的付费题库，题库请用自己的题源或获授权内容。
* debug 签名包，自己装没问题，不能上应用商店。

## License

个人学习使用；商业使用请联系仓库作者。
