## tools/bank_pipeline.py · 题库管线

把「真实题源」变成 App 能直接练的题库。零第三方依赖（题库内核内联自 geo-quiz-auto 技能），单文件跑全部环节：

```bash
# ① 练习册/试卷文本 → 条目（认得 1. 题干 / A. 选项 / 答案：B / 解析：…）
python3 tools/bank_pipeline.py import-text 练习册.txt --out patch.json

# ② 技能格式 → App 格式（答案换下标，判断题转「正确/错误」，填空题跳过并计数）
python3 tools/bank_pipeline.py to-app patch.json --out app_patch.json \
        --stage 初中 --subject 数学 --id-prefix SX

# ③ 模糊去重并入主库：题干对上的只补解析、不覆盖已有答案，冲突单列
python3 tools/bank_pipeline.py merge app/src/main/assets/bank.json app_patch.json \
        --out app/src/main/assets/bank.json --fuzzy 0.9 --version 2026.12

# ④ 体检
python3 tools/bank_pipeline.py validate app/src/main/assets/bank.json --strict
python3 tools/bank_pipeline.py check app/src/main/assets   # 精编 + 扩充 + 索引三方对账
python3 tools/bank_pipeline.py stats app/src/main/assets/gen/bank.ndjson
```

反向通道：`to-skill` 把 App 题库还原成技能格式（答案下标 → 选项文本），可直接喂给
`geo-quiz-auto` 的 `quiz_bot.py`，在你授权维护的测验站点上做回归。

## 两条已知边界

1. 技能原本的 `norm()` 把 ＋－×÷ 当标点清掉（「－8」和「8」归一后相同），数学题会误判选项重复、
   答案下标错位。管线里改用保留符号的 `opt_key()` 做选项去重与答案定位，负数题已实测正确。
2. App 只练选择题：填空题（无选项）保留在技能格式里、不进 App 库；判断题在 App 里统一成两选项单选。
