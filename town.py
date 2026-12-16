#!/usr/bin/env python3
"""云杉镇日报：虚构小镇模拟小报。人物与事件均为虚构，状态跨日延续（state.json）。"""
import hashlib, json, os, random, re
from datetime import date, datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))

RESIDENTS = [
    ("沈青禾", "面包房老板", "手巧话不多"),
    ("陆大锤", "铁匠", "嗓门大心肠软"),
    ("白小满", "小学老师", "爱收集落叶"),
    ("何阿婆", "杂货铺掌柜", "记性极好"),
    ("顾长风", "邮递员", "骑车飞快"),
    ("林晚晴", "图书管理员", "轻声细语"),
    ("石磊", "修桥队长", "做事较真"),
    ("苏蔓", "花农", "笑声爽朗"),
    ("程野", "兽医", "对动物有耐心"),
    ("唐小满", "裁缝", "针线活精细"),
    ("江枫", "渔夫", "起得最早"),
    ("叶知秋", "茶馆说书人", "故事讲不完"),
    ("罗星河", "天文爱好者", "夜里不睡觉"),
    ("梅朵", "小学生", "好奇心旺盛"),
]
GOODS = ["云杉蜂蜜", "梯田苹果", "手工面包", "溪鱼干", "羊毛线", "松子", "山茶油"]
BASE_PRICE = {"云杉蜂蜜": 38.0, "梯田苹果": 6.5, "手工面包": 4.0, "溪鱼干": 22.0, "羊毛线": 15.0, "松子": 46.0, "山茶油": 28.0}

WEATHER = {
    "春": ["微风，柳絮轻飘", "细雨润物", "晴空万里", "多云转晴", "晨雾弥漫"],
    "夏": ["烈日当空，溪水清凉", "雷阵雨后彩虹", "多云，晚风习习", "晴热，蝉鸣阵阵", "午后阵雨"],
    "秋": ["天高云淡", "桂花飘香", "微凉，落叶铺地", "晴朗，霜降初现", "多云，风起"],
    "冬": ["小雪，屋顶积白", "晴冷，呵气成霜", "阴沉，北风紧", "雪后初晴", "寒雾锁镇"],
}
SEASON_OF = {12: "冬", 1: "冬", 2: "冬", 3: "春", 4: "春", 5: "春", 6: "夏", 7: "夏", 8: "夏", 9: "秋", 10: "秋", 11: "秋"}

GENERIC_EVENTS = [
    ("market-day", "{a}在集市上支起小摊，{b}成了头一个顾客，两人聊了半天家常。"),
    ("library", "{a}把一本旧书捐给了镇图书馆，{b}说这本书正好补上缺的那一册。"),
    ("garden", "{a}的花圃开了新花，路过的{b}停下来看了好一会儿。"),
    ("repair", "{a}帮{b}修好了漏水的屋檐，只收了一碗热汤作谢。"),
    ("school", "小学的孩子们在{a}的带领下做了手工，{b}的作品被贴在了教室墙上。"),
    ("tea", "茶馆里{a}讲了个老故事，{b}听得入了迷，茶都凉了。"),
    ("fishing", "{a}清晨去溪边，钓上两条肥鱼，分了一条给{b}。"),
    ("letter", "{a}收到一封远方的信，{b}陪着一起在邮局门口拆开看。"),
    ("stars", "{a}昨夜观测到流星雨，今早把记录分享给{b}，两人约好下次一起看。"),
    ("baking", "{a}试做了新点心，请{b}先尝，{b}说甜度刚好。"),
    ("cat-visit", "镇上的橘猫又溜进了{a}的院子，{b}拿小鱼干把它哄了出来。"),
    ("workshop", "{a}的工坊里叮叮当当一整天，{b}路过时探头看了一眼新活计。"),
    ("walk", "傍晚{a}和{b}沿着溪边散步，聊起小时候的夏天。"),
    ("harvest", "{a}的菜地收了新菜，装了一篮子送到{b}家门口。"),
    ("music", "{a}在广场上拉起二胡，{b}跟着轻轻打拍子，围了一圈人。"),
]

def load_state():
    if os.path.exists("state.json"):
        return json.load(open("state.json", encoding="utf-8"))
    return {
        "prices": dict(BASE_PRICE),
        "bridge": 12,
        "cat": "home",
        "bakery": "idle",
        "recent": [],
        "market_day_counter": 0,
    }

def main():
    today_env = os.environ.get("TOWN_DATE")
    today = date.fromisoformat(today_env) if today_env else datetime.now(CST).date()
    seed = int(hashlib.sha256(today.isoformat().encode()).hexdigest()[:12], 16)
    rng = random.Random(seed)
    state = load_state()
    season = SEASON_OF[today.month]

    # 天气（带惯性：三成概率沿用昨日天气类型）
    wlist = WEATHER[season]
    weather = rng.choice(wlist)
    if state.get("weather") in wlist and rng.random() < 0.3:
        weather = state["weather"]
    temp_base = {"春": 14, "夏": 27, "秋": 16, "冬": 2}[season]
    temp = temp_base + rng.randint(-4, 4)
    state["weather"] = weather

    # 集市行情
    prices = state["prices"]
    moves = []
    for g in rng.sample(GOODS, 4):
        old = prices[g]
        delta = round(old * rng.uniform(-0.12, 0.12), 1)
        new = max(0.5, round(old + delta, 1))
        prices[g] = new
        arrow = "↑" if new > old else ("↓" if new < old else "→")
        moves.append(f"{g} {new:.1f} 元/斤 {arrow}")
    state["prices"] = prices

    # 事件链
    events = []
    used = []
    # 修桥进度
    if state["bridge"] < 100:
        inc = rng.randint(3, 9)
        state["bridge"] = min(100, state["bridge"] + inc)
        if state["bridge"] >= 100:
            events.append("溪桥修缮今日完工！石磊带着修桥队敲锣打鼓走过新桥，何阿婆在桥头摆了免费茶水，镇上人来人往，热闹得像过节。")
            used.append("bridge-done")
        elif rng.random() < 0.55:
            events.append(f"修桥队又往前赶了一截，溪桥修缮进度已达 {state['bridge']}%。石磊说照这个速度，月底前准能通车。")
            used.append("bridge")
    # 猫走失链
    if state["cat"] == "lost":
        events.append("好消息：走失的橘猫找到了！程野在柴房角落发现它睡得正香，梅朵抱着它挨家报平安，虚惊一场。")
        state["cat"] = "home"; used.append("cat-found")
    elif rng.random() < 0.12:
        events.append("镇上的橘猫不见了踪影，梅朵急得挨家挨户问，程野说它多半是躲到哪里睡午觉了，镇民们帮忙留意着。")
        state["cat"] = "lost"; used.append("cat-lost")
    # 面包房新品链
    if state["bakery"] == "tasting":
        events.append("沈青禾的新品桂花糕正式上架，头一炉不到中午就卖完了，白小满说配茶正好。")
        state["bakery"] = "idle"; used.append("bakery-launch")
    elif rng.random() < 0.15:
        events.append("沈青禾在面包房试做桂花糕，请街坊们免费试吃，何阿婆尝了一块，说要订十盒送亲戚。")
        state["bakery"] = "tasting"; used.append("bakery-taste")
    # 集市日
    state["market_day_counter"] = state.get("market_day_counter", 0) + 1
    if state["market_day_counter"] >= 5:
        state["market_day_counter"] = 0
        events.append("今日逢五集市日，广场上摊位排开，苏蔓的花、江枫的鱼干、何阿婆的杂货都摆了出来，人来人往好不热闹。")
        used.append("big-market")
    # 通用事件补足到 3 条（避开近期用过的）
    pool = [e for e in GENERIC_EVENTS if e[0] not in state.get("recent", [])]
    rng.shuffle(pool)
    for eid, tpl in pool:
        if len(events) >= 3:
            break
        a, b = rng.sample(RESIDENTS, 2)
        events.append(tpl.format(a=a[0], b=b[0]))
        used.append(eid)
    state["recent"] = (state.get("recent", []) + used)[-10:]

    # 明日预告
    previews = []
    if state["cat"] == "lost":
        previews.append("橘猫还没找回来，明日继续留意柴房与粮仓一带")
    if state["bakery"] == "tasting":
        previews.append("桂花糕明日正式上架，面包房说头炉限量")
    if state["bridge"] < 100:
        previews.append(f"修桥队明日继续赶工，进度有望突破 {min(100, state['bridge'] + 5)}%")
    if state["market_day_counter"] == 4:
        previews.append("明日逢五集市日，广场摊位记得早点占位")
    if not previews:
        previews.append("明日天气平稳，茶馆说书照常开场")
    preview = "；".join(previews[:2]) + "。"

    lines = [
        f"# 云杉镇日报 · {today.isoformat()}",
        "",
        "> 本报为虚构模拟，人物与事件均为虚构，如有雷同纯属巧合。",
        "",
        f"## 今日天气",
        "",
        f"{season}日{weather}，气温约 {temp}℃。",
        "",
        "## 集市行情",
        "",
    ] + [f"- {m}" for m in moves] + [
        "",
        "## 镇民小事",
        "",
    ] + [f"- {e}" for e in events] + [
        "",
        "## 明日预告",
        "",
        preview,
        "",
        "---",
        "",
        "云杉镇日报 · 每日清晨与镇民见面（虚构小镇，自动生成）",
    ]
    out = f"gazette/{today:%Y}/{today:%m}/{today.isoformat()}.md"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    readme = open("README.md", encoding="utf-8").read()
    block = f"<!-- TODAY:START -->\n" + "\n".join(lines[4:]) + "\n<!-- TODAY:END -->"
    if "<!-- TODAY:START -->" in readme:
        readme = re.sub(r"<!-- TODAY:START -->.*?<!-- TODAY:END -->", block, readme, flags=re.S)
    arch = []
    for root, _, files in os.walk("gazette"):
        for fn in files:
            if fn.endswith(".md"):
                arch.append(os.path.join(root, fn).replace(os.sep, "/"))
    arch_lines = "\n".join(f"- [{p.split('/')[-1][:-3]}]({p})" for p in sorted(arch, reverse=True))
    if "<!-- ARCHIVE:START -->" in readme:
        readme = re.sub(r"<!-- ARCHIVE:START -->.*?<!-- ARCHIVE:END -->",
                        f"<!-- ARCHIVE:START -->\n{arch_lines}\n<!-- ARCHIVE:END -->", readme, flags=re.S)
    open("README.md", "w", encoding="utf-8").write(readme)
    json.dump(state, open("state.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{today}: weather={weather} events={len(events)} bridge={state['bridge']}% cat={state['cat']}")

if __name__ == "__main__":
    main()
