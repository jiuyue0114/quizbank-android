#!/usr/bin/env python3
"""生成“母题”题库：数据表 + 计算题生成器，保证答案可验证、选项不重复。

用法：
    python3 tools/gen_bank.py --out /tmp/gen.json
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

RNG = random.Random(20261219)
OUT: list[dict] = []
SEEN: set[str] = set()


def add(stage: str, subject: str, grade: str, stem: str, options: list[str], answer: int, expl: str) -> None:
    key = "".join(stem.split())
    if not key or key in SEEN:
        return
    if len(options) != 4 or len(set(options)) != 4:
        return
    if not (0 <= answer < 4):
        return
    SEEN.add(key)
    OUT.append({
        "stage": stage, "subject": subject, "grade": grade, "type": "single",
        "stem": stem, "options": options, "answer": [answer], "explanation": expl,
    })


def mcq(stage: str, subject: str, grade: str, stem: str, correct: str, pool: list[str], expl: str) -> None:
    """correct 与 pool 中的干扰项组成四选一，随机打乱"""
    ds = []
    for d in pool:
        if d != correct and d not in ds:
            ds.append(d)
        if len(ds) == 3:
            break
    if len(ds) < 3:
        return
    opts = ds + [correct]
    RNG.shuffle(opts)
    add(stage, subject, grade, stem, opts, opts.index(correct), expl)


def numq(stage: str, subject: str, grade: str, stem: str, value, unit: str, expl: str, near=(1, 2, 3)) -> None:
    """数值型四选一：正确答案 + 邻近干扰值"""
    def fmt(v):
        if isinstance(v, float):
            v = round(v, 2)
            return (f"{v:g}") + unit
        return f"{v}{unit}"
    opts = [value + near[0], value + near[1], value - near[2], value]
    opts = [o for o in opts if o >= 0]
    if len({fmt(o) for o in opts}) != 4:
        opts = [value + 1, value + 2, value + 3, value]
    texts = [fmt(o) for o in opts]
    if len(set(texts)) != 4:
        return
    add(stage, subject, grade, stem, texts, texts.index(fmt(value)), expl)


# ---------------------------------------------------------------- 地理：省份
PROVINCE_ABBR = {
    "河北": "冀", "山西": "晋", "辽宁": "辽", "吉林": "吉", "黑龙江": "黑", "江苏": "苏",
    "浙江": "浙", "安徽": "皖", "福建": "闽", "江西": "赣", "山东": "鲁", "河南": "豫",
    "湖北": "鄂", "湖南": "湘", "广东": "粤", "海南": "琼", "四川": "川", "贵州": "黔",
    "云南": "滇", "陕西": "陕", "甘肃": "甘", "青海": "青", "台湾": "台",
}
PROVINCE_CAPITAL = {
    "河北": "石家庄", "山西": "太原", "辽宁": "沈阳", "吉林": "长春", "黑龙江": "哈尔滨",
    "江苏": "南京", "浙江": "杭州", "安徽": "合肥", "福建": "福州", "江西": "南昌",
    "山东": "济南", "河南": "郑州", "湖北": "武汉", "湖南": "长沙", "广东": "广州",
    "海南": "海口", "四川": "成都", "贵州": "贵阳", "云南": "昆明", "陕西": "西安",
    "甘肃": "兰州", "青海": "西宁", "台湾": "台北", "内蒙古": "呼和浩特",
    "广西": "南宁", "西藏": "拉萨", "宁夏": "银川", "新疆": "乌鲁木齐",
}
ABBR_ALL = list(PROVINCE_ABBR.values())
CAP_ALL = list(PROVINCE_CAPITAL.values())

for prov, abbr in PROVINCE_ABBR.items():
    mcq("初中", "地理", "八年级", f"{prov}省的简称是？", abbr, ABBR_ALL, f"{prov}简称{abbr}。")
for prov, cap in PROVINCE_CAPITAL.items():
    mcq("初中", "地理", "八年级", f"{prov}自治区的首府是？" if prov in {"内蒙古", "广西", "西藏", "宁夏", "新疆"} else f"{prov}省的省会是？",
        cap, CAP_ALL, f"{prov}的行政中心是{cap}。")

# ---------------------------------------------------------------- 地理：国家首都
CAPITALS = {
    "日本": "东京", "韩国": "首尔", "印度": "新德里", "泰国": "曼谷", "越南": "河内",
    "英国": "伦敦", "法国": "巴黎", "德国": "柏林", "意大利": "罗马", "西班牙": "马德里",
    "俄罗斯": "莫斯科", "美国": "华盛顿", "加拿大": "渥太华", "巴西": "巴西利亚",
    "澳大利亚": "崰培拉", "埃及": "开罗", "南非": "比勒陀利亚", "阿根廷": "布宜诺斯艾利斯",
    "墨西哥": "墨西哥城", "土耳其": "安卡拉",
}
CAP_WORLD = list(CAPITALS.values())
for c, cap in CAPITALS.items():
    mcq("初中", "地理", "七年级", f"{c}的首都是？", cap, CAP_WORLD, f"{c}首都{cap}。")

# ---------------------------------------------------------------- 化学：元素与化学式
ELEMENTS = {
    "氢": "H", "氦": "He", "碳": "C", "氮": "N", "氧": "O", "氟": "F", "钠": "Na",
    "镁": "Mg", "铝": "Al", "硅": "Si", "磷": "P", "硫": "S", "氯": "Cl", "钾": "K",
    "钙": "Ca", "铁": "Fe", "铜": "Cu", "锰": "Zn", "银": "Ag", "钡": "Ba",
}
SYMS = list(ELEMENTS.values())
for name, sym in ELEMENTS.items():
    mcq("初中", "化学", "九年级", f"元素“{name}”的符号是？", sym, SYMS, f"{name}的元素符号为{sym}。")

FORMULAS = {
    "水": "H₂O", "二氧化碳": "CO₂", "氧气": "O₂", "氯化钠": "NaCl", "硫酸": "H₂SO₄",
    "氢氧化钠": "NaOH", "碳酸钙": "CaCO₃", "氧化铁": "Fe₂O₃", "甲烷": "CH₄",
    "氨气": "NH₃", "硝酸": "HNO₃", "氢氧化钙": "Ca(OH)₂",
}
FORMS = list(FORMULAS.values())
for name, f in FORMULAS.items():
    mcq("初中", "化学", "九年级", f"{name}的化学式是？", f, FORMS, f"{name}写作{f}。")

# ---------------------------------------------------------------- 历史：事件年份
YEARS = {
    "秦统一六国": "公元前221年", "陈胜吴广起义": "公元前209年", "汉武帝派张骞出使西域": "公元前138年",
    "赤壁之战": "208年", "隋朝建立": "581年", "唐朝建立": "618年", "安史之乱爆发": "755年",
    "北宋建立": "960年", "元朝建立": "1271年", "明朝建立": "1368年", "郑和首次下西洋": "1405年",
    "清朝建立": "1636年", "鸦片战争爆发": "1840年", "甲午中日战争爆发": "1894年",
    "戊戌变法": "1898年", "辛亥革命": "1911年", "五四运动": "1919年", "中国共产党成立": "1921年",
    "南昌起义": "1927年", "九一八事变": "1931年", "西安事变": "1936年", "七七事变": "1937年",
    "新中国成立": "1949年", "抗美援朝开始": "1950年", "改革开放开始": "1978年",
    "香港回归": "1997年", "澳门回归": "1999年", "中国加入世界贸易组织": "2001年",
}
YEAR_VALS = list(YEARS.values())
for ev, y in YEARS.items():
    mcq("初中", "历史", "八年级", f"{ev}发生在哪一年？", y, YEAR_VALS, f"{ev}：{y}。")

# ---------------------------------------------------------------- 语文：作品作者
AUTHORS = {
    "《论语》": "孔子及其弟子", "《孟子》": "孟子及其弟子", "《史记》": "司马迁",
    "《桃花源记》": "陶渊明", "《岳阳楼记》": "范仲淹", "《醉翁亭记》": "欧阳修",
    "《陋室铭》": "刘禹锡", "《爱莲说》": "周敦颐", "《背影》": "朱自清",
    "《骆驼祥子》": "老舍", "《朝花夕拾》": "鲁迅", "《家》": "巴金",
    "《雷雨》": "曹禺", "《边城》": "沈从文", "《围城》": "钱钟书",
    "《平凡的世界》": "路遥", "《红岩》": "罗广斌、杨益言",
    "《西游记》": "吴承恩", "《水浒传》": "施耐庵", "《三国演义》": "罗贯中",
    "《红楼梦》": "曹雪芹", "《聊斋志异》": "蒲松龄", "《儒林外史》": "吴敬梓",
}
AUTHOR_NAMES = [v for v in AUTHORS.values() if "、" not in v and "及其弟子" not in v]
for work, author in AUTHORS.items():
    if "、" in author or "及其弟子" in author:
        continue
    mcq("初中", "语文", "九年级", f"{work}的作者是？", author, AUTHOR_NAMES, f"{work}为{author}所作。")

# ---------------------------------------------------------------- 语文：诗句接龙
POEMS = [
    ("床前明月光", "疑是地上霜", "李白《静夜思》"),
    ("举头望明月", "低头思故乡", "李白《静夜思》"),
    ("春眠不觉晓", "处处闻啼鸟", "孟浩然《春晓》"),
    ("夜来风雨声", "花落知多少", "孟浩然《春晓》"),
    ("白日依山尽", "黄河入海流", "王之涣《登鸜雀楼》"),
    ("欲穷千里目", "更上一层楼", "王之涣《登鸜雀楼》"),
    ("国破山河在", "城春草木深", "杜甫《春望》"),
    ("海内存知己", "天涯若比邻", "王勃《送杜少府之任蜀州》"),
    ("会当凌绝顶", "一览众山小", "杜甫《望岳》"),
    ("沉舟侧畔千帆过", "病树前头万木春", "刘禹锡《酬乐天杨州初逢席上见赠》"),
    ("不畏浮云遮望眼", "自缘身在最高层", "王安石《登飞来峰》"),
    ("山重水复疑无路", "柳暗花明又一村", "陆游《游山西村》"),
    ("长风破浪会有时", "直挂云帆济沧海", "李白《行路难》"),
    ("落红不是无情物", "化作春泥更护花", "龚自珍《己亥杂诗》"),
    ("但愿人长久", "千里共婵娟", "苏轼《水调歌头》"),
    ("大漠孤烟直", "长河落日圆", "王维《使至塞上》"),
    ("野火烧不尽", "春风吹又生", "白居易《赋得古原草送别》"),
    ("千山鸟飞绝", "万径人踪灭", "柳宗元《江雪》"),
    ("接天莲叶无穷碧", "映日荷花别样红", "杨万里《晓出净慈寺送林子方》"),
    ("停车坐爱枫林晚", "霜叶红于二月花", "杜牧《山行》"),
]
POEM_NEXT = [b for _, b, _ in POEMS]
for first, second, src in POEMS:
    mcq("小学", "语文", "五年级", f"“{first}”的下一句是？", second, POEM_NEXT, f"出自{src}。")

# ---------------------------------------------------------------- 英语：词汇
WORDS = {
    "apple": "苹果", "banana": "香蕉", "orange": "橙子", "water": "水", "bread": "面包",
    "school": "学校", "teacher": "教师", "student": "学生", "doctor": "医生", "nurse": "护士",
    "family": "家庭", "friend": "朋友", "weather": "天气", "summer": "夏天", "winter": "冬天",
    "mountain": "山", "river": "河流", "ocean": "海洋", "forest": "森林", "desert": "沙漠",
    "animal": "动物", "plant": "植物", "insect": "昆虫", "bird": "鸟", "fish": "鱼",
    "hospital": "医院", "library": "图书馆", "restaurant": "餐馆", "airport": "机场", "station": "车站",
    "important": "重要的", "difficult": "困难的", "easy": "容易的", "beautiful": "美丽的", "dangerous": "危险的",
    "borrow": "借入", "lend": "借出", "buy": "买", "sell": "卖", "choose": "选择",
    "improve": "改善", "protect": "保护", "pollute": "污染", "invent": "发明", "discover": "发现",
    "ancient": "古代的", "modern": "现代的", "famous": "著名的", "quiet": "安静的", "noisy": "吵闹的",
    "answer": "回答", "question": "问题", "problem": "难题", "reason": "原因", "result": "结果",
    "advice": "建议", "opinion": "观点", "culture": "文化", "history": "历史", "science": "科学",
}
MEANINGS = list(WORDS.values())
for w, m in WORDS.items():
    mcq("初中", "英语", "八年级", f"单词“{w}”的意思是？", m, MEANINGS, f"{w} 意为“{m}”。")

# ---------------------------------------------------------------- 小学：口算与单位
for _ in range(40):
    a, b = RNG.randint(10, 99), RNG.randint(1, 9)
    numq("小学", "数学", "二年级", f"计算：{a}×{b}=？", a * b, "", f"{a}×{b}={a*b}。", near=(b, 2 * b, 1))
for _ in range(30):
    a, b = RNG.randint(30, 200), RNG.randint(10, 29)
    numq("小学", "数学", "三年级", f"计算：{a}+{b}=？", a + b, "", f"{a}+{b}={a+b}。", near=(10, 20, 30))
for _ in range(25):
    a, b = RNG.randint(50, 200), RNG.randint(10, 49)
    numq("小学", "数学", "三年级", f"计算：{a}-{b}=？", a - b, "", f"{a}-{b}={a-b}。", near=(10, 20, 1))
for _ in range(25):
    b, q = RNG.choice([3, 4, 5, 6, 7, 8, 9]), RNG.randint(3, 20)
    numq("小学", "数学", "四年级", f"计算：{b*q}÷{b}=？", q, "", f"{b}×{q}={b*q}，所以商是{q}。", near=(1, 2, 3))

UNITS = [
    ("1米等于多少厘米？", 100, "厘米", "1米=100厘米。"),
    ("1千米等于多少米？", 1000, "米", "1千米=1000米。"),
    ("1千克等于多少克？", 1000, "克", "1千克=1000克。"),
    ("1吨等于多少千克？", 1000, "千克", "1吨=1000千克。"),
    ("1小时等于多少分钟？", 60, "分钟", "1小时=60分钟。"),
    ("1分钟等于多少秒？", 60, "秒", "1分钟=60秒。"),
    ("1平方米等于多少平方分米？", 100, "平方分米", "1平方米=100平方分米。"),
    ("1升等于多少毫升？", 1000, "毫升", "1升=1000毫升。"),
    ("1元等于多少角？", 10, "角", "1元=10角。"),
    ("1角等于多少分？", 10, "分", "1角=10分。"),
]
for stem, val, unit, expl in UNITS:
    opts = [val, val * 10, val * 100, max(1, val // 10)]
    texts = [f"{o}{unit}" for o in opts]
    if len(set(texts)) == 4:
        RNG.shuffle(opts)
        add("小学", "数学", "三年级", stem, [f"{o}{unit}" for o in opts], opts.index(val), expl)

# ---------------------------------------------------------------- 初中：有理数/方程/根式
for _ in range(20):
    a, b = RNG.randint(-20, -1), RNG.randint(-20, -1)
    numq("初中", "数学", "七年级", f"计算：({a})+({b})=？", a + b, "", f"同号相加，绝对值相加取相同符号：{a+b}。", near=(1, 2, 3))
for _ in range(20):
    a, b = RNG.randint(2, 12), RNG.randint(1, 9)
    numq("初中", "数学", "七年级", f"解方程：{a}x+{b}={a*3+b}，x=？", 3, "", f"移项得{a}x={a*3}，x=3。", near=(1, 2, 4))
for _ in range(15):
    r = RNG.randint(3, 12)
    numq("初中", "数学", "八年级", f"√{r*r} 的值是？", r, "", f"{r}²={r*r}，故平方根为{r}。", near=(1, 2, 3))
for _ in range(15):
    a, b = RNG.randint(2, 9), RNG.randint(2, 9)
    numq("初中", "数学", "八年级", f"计算：{a}²+{b}²=？", a*a + b*b, "", f"{a}²={a*a}，{b}²={b*b}，和为{a*a+b*b}。", near=(2, 4, 6))

# ---------------------------------------------------------------- 面积/周长
for _ in range(15):
    w, h = RNG.randint(3, 15), RNG.randint(3, 15)
    numq("小学", "数学", "四年级", f"长方形长{w}厘米、宽{h}厘米，面积是多少平方厘米？", w*h, "", f"面积=长×宽={w*h}平方厘米。", near=(w, h, 2))
for _ in range(10):
    s = RNG.randint(3, 12)
    numq("小学", "数学", "三年级", f"正方形边长{s}厘米，周长是多少厘米？", s*4, "", f"周长=边长×4={s*4}厘米。", near=(s, s*2, 4))


# ---------------------------------------------------------------- 语文：成语释义
IDIOMS = {
    "胸有成竹": "做事前已有通盘考虑", "画蛇添足": "做了多余的事反而不好",
    "守株待兔": "死守经验，不知变通", "刻舟求剑": "不知事物已变化，方法僵化",
    "掩耳盗铃": "自己欺骗自己", "亡羊补牢": "出了问题及时补救",
    "对牛弹琴": "对不懂的人讲道理，白费口舌", "拔苗助长": "违背规律急于求成",
    "卧薪尝胆": "刻苦自励、发愤图强", "破釜沉舟": "下定决心不留退路",
    "一鼓作气": "趁劲头足时一口气做完", "画龙点睛": "在关键处点明要旨",
    "南辕北辙": "行动与目的相反", "杯弓蛇影": "疑神疑鬼、自相惊扰",
    "举一反三": "由一件事推知同类事", "循序渐进": "按步骤逐步深入",
    "水滴石穿": "坚持不懈终能成功", "熟能生巧": "练得多自然熟练",
    "锦上添花": "好上加好", "雪中送炭": "在别人急需时给予帮助",
}
IDIOM_MEANINGS = list(IDIOMS.values())
for idiom, mean in IDIOMS.items():
    mcq("小学", "语文", "六年级", f"成语“{idiom}”的意思是？", mean, IDIOM_MEANINGS, f"{idiom}：{mean}。")

# ---------------------------------------------------------------- 高中英语词汇
WORDS_HS = {
    "achieve": "实现", "ancient": "古代的", "benefit": "益处", "challenge": "挑战",
    "conclusion": "结论", "confident": "自信的", "contribute": "贡献", "develop": "发展",
    "environment": "环境", "evidence": "证据", "experiment": "实验", "generation": "一代人",
    "independent": "独立的", "influence": "影响", "knowledge": "知识", "method": "方法",
    "opportunity": "机会", "organization": "组织", "perform": "表演、执行", "population": "人口",
    "prevent": "阻止", "progress": "进步", "recognize": "认出", "reduce": "减少",
    "require": "需要", "resource": "资源", "responsible": "负责的", "situation": "形势",
    "solution": "解决办法", "standard": "标准", "technology": "技术", "tradition": "传统",
}
HS_MEANINGS = list(WORDS_HS.values())
for w, m in WORDS_HS.items():
    mcq("高中", "英语", "高一", f"单词“{w}”的意思是？", m, HS_MEANINGS, f"{w} 意为“{m}”。")

# ---------------------------------------------------------------- 生物：基础事实
BIO = {
    "细胞的控制中心": "细胞核", "植物细胞的能量转换器": "叶绿体", "细胞的“动力车间”": "线粒体",
    "人体最大的消化腺": "肝脏", "呼吸系统进行气体交换的器官": "肺", "血液中运输氧的细胞": "红细胞",
    "人体的“泵”": "心脏", "神经系统的基本单位": "神经元", "人体最大的器官": "皮肤",
    "遗传信息的携带者": "DNA",
}
BIO_ANS = list(BIO.values())
for q_, a_ in BIO.items():
    mcq("初中", "生物", "七年级", f"{q_}是？", a_, BIO_ANS, f"{q_}是{a_}。")

# ---------------------------------------------------------------- 历史：人物与成就
PEOPLE = {
    "改进蒸汽机，推动工业革命": "瓦特", "提出万有引力定律": "牛顿", "提出进化论": "达尔文",
    "发现万有引力并创立经典力学体系": "牛顿", "发明电灯": "爱迪生", "发现镭": "居里夫人",
    "编写《本草纲目》": "李时珍", "主持修建都江堰": "李冰", "改进造纸术": "蔡伦",
    "发明活字印刷术": "毕昇", "七下西洋": "郑和", "翻译《几何原本》": "徐光启",
}
PEOPLE_ANS = list(dict.fromkeys(PEOPLE.values()))
for deed, person in PEOPLE.items():
    mcq("初中", "历史", "九年级", f"“{deed}”的是？", person, PEOPLE_ANS, f"{deed}——{person}。")

# ---------------------------------------------------------------- 物理：公式计算
for _ in range(8):
    t = RNG.choice([2, 3, 4, 5])
    v = RNG.choice([40, 60, 80, 100])
    numq("初中", "物理", "八年级", f"物体做匀速直线运动，{t}小时通过{v*t}千米，速度是多少千米/时？", v, "", f"v=s/t={v*t}÷{t}={v}千米/时。", near=(10, 20, 5))
for _ in range(6):
    vol = RNG.choice([2, 4, 5, 10])
    rho = RNG.choice([2, 3, 4, 5])
    numq("初中", "物理", "八年级", f"某物体体积{vol}立方厘米、质量{vol*rho}克，密度是多少克/立方厘米？", rho, "", f"ρ=m/V={vol*rho}÷{vol}={rho}克/立方厘米。", near=(1, 2, 3))
for _ in range(6):
    u, r = RNG.choice([6, 9, 12, 24]), RNG.choice([2, 3, 4, 6])
    numq("初中", "物理", "九年级", f"导体两端电压{u}伏、电阻{r}欧，通过它的电流是多少安？", round(u / r, 2), "", f"I=U/R={u}÷{r}={round(u/r,2)}安。")

# ---------------------------------------------------------------- 高中：一次函数与数列
for _ in range(12):
    k, b, x = RNG.randint(2, 5), RNG.randint(-5, 5), RNG.randint(1, 6)
    val = k * x + b
    numq("高中", "数学", "高一", f"已知 f(x)={k}x{'+' if b>=0 else ''}{b}，f({x})=？", val, "", f"代入得{k}×{x}{'+' if b>=0 else ''}{b}={val}。", near=(1, 2, k))
for _ in range(10):
    a1, d, n = RNG.randint(1, 5), RNG.randint(2, 5), RNG.randint(5, 12)
    val = a1 + (n - 1) * d
    numq("高中", "数学", "高二", f"等差数列首项{a1}、公差{d}，第{n}项是？", val, "", f"aₙ=a₁+(n-1)d={val}。", near=(1, d, 2))

# ---------------------------------------------------------------- 小学：分数与百分数
from fractions import Fraction

for _ in range(15):
    den = RNG.choice([5, 8, 10, 12])
    a, b = RNG.randint(1, den - 1), RNG.randint(1, den - 1)
    if a + b >= den:
        continue
    s = Fraction(a + b, den)
    txt = f"{s.numerator}/{s.denominator}" if s.denominator != 1 else str(s.numerator)
    opts = [txt, f"{a+b}/{den*2}", f"{a+b+1}/{den}", f"{max(1,a+b-1)}/{den}"]
    if len(set(opts)) == 4:
        RNG.shuffle(opts)
        add("小学", "数学", "五年级", f"计算：{a}/{den}+{b}/{den}=？", opts, opts.index(txt), f"同分母相加，分子相加：{txt}。")

for _ in range(15):
    base = RNG.choice([40, 60, 80, 120, 200])
    pct = RNG.choice([10, 20, 25, 50])
    val = base * pct // 100
    numq("小学", "数学", "六年级", f"{base}的{pct}%是多少？", val, "", f"{base}×{pct}%={val}。", near=(2, 5, 10))

for _ in range(10):
    nums = [RNG.randint(60, 100) for _ in range(4)]
    total = sum(nums)
    if total % 4:
        continue
    numq("小学", "数学", "四年级", f"{('、'.join(map(str,nums)))} 的平均数是多少？", total // 4, "", f"总和{total}÷4={total//4}。", near=(1, 2, 3))


# ---------------------------------------------------------------- 化学：实验现象
CHEM_FACT = {
    "硫在氧气中燃烧": "发出明亮的蓝紫色火焰",
    "铁在氧气中燃烧": "火星四射，生成黑色固体",
    "镁条在空气中燃烧": "发出耀眼的白光",
    "红磷在空气中燃烧": "产生大量白烟",
    "氢气在空气中燃烧": "产生淡蓝色火焰",
    "木炭在氧气中燃烧": "发出白光，生成使石灰水变浑浊的气体",
    "铁放入稀盐酸中": "产生气泡，溶液变为浅绿色",
    "铜片插入硝酸银溶液": "铜片表面析出银白色固体，溶液变蓝",
    "生石灰加入水中": "放出大量热",
    "硝酸铵溶于水": "溶液温度降低",
    "紫色石蕊溶液遇酸": "变红",
    "无色酚酞溶液遇碱": "变红",
}
CHEM_ANS = list(CHEM_FACT.values())
for k, v in CHEM_FACT.items():
    mcq("初中", "化学", "九年级", f"{k}时，现象是？", v, CHEM_ANS, f"{k}：{v}。")

# ---------------------------------------------------------------- 中国地理常识
GEO_FACT = {
    "我国最大的岛屿": "台湾岛", "我国最大的淡水湖": "鄱阳湖", "我国最大的沙漠": "塔克拉玛干沙漠",
    "我国最大的盆地": "塔里木盆地", "我国最高的高原": "青藏高原", "我国最长的内流河": "塔里木河",
    "我国最大的平原": "东北平原", "长江注入的海洋": "东海", "黄河注入的海洋": "渤海",
    "我国最大的渔场": "舟山渔场", "我国最大的盐场": "长芦盐场", "被称为“聚宝盆”的盆地": "柴达木盆地",
    "我国面积最小的省级行政区": "澳门", "我国跨经度最广的省级行政区": "内蒙古",
    "我国纬度最高的省级行政区": "黑龙江", "我国最南端的省": "海南",
}
GEO_ANSS = list(GEO_FACT.values())
for k, v in GEO_FACT.items():
    mcq("初中", "地理", "八年级", f"{k}是？", v, GEO_ANSS, f"{k}：{v}。")

# ---------------------------------------------------------------- 物理常识
PHY_FACT = {
    "我国家庭电路的电压": "220伏", "一节干电池的电压": "1.5伏", "人体的安全电压": "不高于36伏",
    "我国家用电的频率": "50赫兹", "光在真空中的传播速度": "3×10⁸米/秒",
    "声音在15℃空气中的传播速度": "340米/秒", "标准大气压": "1.013×10⁵帕",
    "水的密度": "1.0×10③千克/立方米", "冰的熔点": "0℃",
    "水的比热容": "4.2×10③焦/(千克·℃)",
}
PHY_ANSS = list(PHY_FACT.values())
for k, v in PHY_FACT.items():
    mcq("初中", "物理", "八年级", f"{k}约为？", v, PHY_ANSS, f"{k}：{v}。")

# ---------------------------------------------------------------- 小学英语基础词
WORDS_PS = {
    "dog": "狗", "cat": "猫", "pig": "猪", "duck": "鸭子", "tiger": "老虎",
    "red": "红色", "blue": "蓝色", "green": "绿色", "yellow": "黄色", "black": "黑色",
    "one": "一", "two": "二", "three": "三", "four": "四", "five": "五",
    "mother": "母亲", "father": "父亲", "sister": "姐妹", "brother": "兄弟", "grandma": "奶奶",
    "desk": "书桌", "chair": "椅子", "door": "门", "window": "窗户", "bed": "床",
    "rice": "米饭", "noodle": "面条", "egg": "鸡蛋", "milk": "牛奶", "cake": "蛋糕",
    "spring": "春天", "autumn": "秋天", "morning": "早上", "evening": "傍晚", "night": "夜晚",
    "run": "跑", "jump": "跳", "swim": "游泳", "sing": "唱歌", "dance": "跳舞",
    "happy": "快乐的", "sad": "悲伤的", "hot": "热的", "cold": "冷的", "tall": "高的",
}
PS_MEANINGS = list(WORDS_PS.values())
for w, m in WORDS_PS.items():
    mcq("小学", "英语", "三年级", f"单词“{w}”的意思是？", m, PS_MEANINGS, f"{w} 意为“{m}”。")

# ---------------------------------------------------------------- 两位数乘法
for _ in range(30):
    a, b = RNG.randint(11, 29), RNG.randint(11, 19)
    numq("小学", "数学", "四年级", f"计算：{a}×{b}=？", a * b, "", f"{a}×{b}={a*b}。", near=(a, b, 10))

print("生成题数：", len(OUT))



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/gen_bank.json")
    args = ap.parse_args()
    Path(args.out).write_text(json.dumps(OUT, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("学段：", dict(Counter(q["stage"] for q in OUT)))
    print("科目：", dict(Counter(q["subject"] for q in OUT)))
    print("写入", args.out)


if __name__ == "__main__":
    main()
