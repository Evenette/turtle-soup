# -*- coding: utf-8 -*-
"""
海龟汤推理游戏（Turtle Soup）· 人工智能课程作业
启动方式：python -m streamlit run turtle_soup_web.py
"""

import json
import os
import random
import string
import threading
from datetime import datetime
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "turtle_soup.json"
ROOM_FILE = BASE_DIR / "turtle_rooms.json"
LOCK = threading.Lock()

# ============================================================
# 内置题库
# keywords 的每一项是一组同义词，玩家提到其中任意一个，就认为命中了这个要点
# ============================================================
DEFAULT_STORIES = [
    {
        "id": "soup01",
        "title": "海龟汤",
        "level": "入门",
        "surface": "一个男人走进海边的小餐馆，点了一碗海龟汤。他只喝了一口，就放下勺子，走出餐馆，自杀了。为什么？",
        "bottom": "多年前他和同伴在海上遇难，几个人挤在救生艇上漂流。同伴死去后，船长说那是海龟肉，让他吃下去才有力气活命。他一直以为当年吃的是海龟。今天他第一次喝到真正的海龟汤，发现味道完全不同——他吃的其实是同伴的肉。他无法承受这个真相，选择自杀。",
        "keywords": [
            ["海难", "遇难", "海上", "漂流", "沉船"],
            ["救生艇", "船", "荒岛"],
            ["同伴", "朋友", "伙伴", "同行"],
            ["吃人", "吃了同伴", "人肉", "尸体"],
            ["味道不同", "味道不对", "味道不一样"],
            ["真相", "明白了", "意识到"],
            ["自杀", "内疚", "崩溃"]
        ]
    },
    {
        "id": "soup02",
        "title": "半根火柴",
        "level": "入门",
        "surface": "沙漠里躺着一个男人，已经死了。他身边散落着半根火柴，身上没有伤，周围没有任何脚印。他是怎么死的？",
        "bottom": "他和一群人坐热气球穿越沙漠，气球漏气不断下坠。众人把行李全扔了还是不够，于是抽火柴决定谁跳下去。他抽到了半根，被同伴扔出了吊篮，摔死在沙漠里。",
        "keywords": [
            ["热气球", "气球"],
            ["沙漠", "下坠", "降落", "超重"],
            ["抽签", "火柴", "抽"],
            ["扔下去", "跳下去", "牺牲"],
            ["同伴", "其他人", "一起"]
        ]
    },
    {
        "id": "soup03",
        "title": "姐姐的葬礼",
        "level": "入门",
        "surface": "姐妹俩去参加母亲的葬礼，妹妹在葬礼上遇见了一个陌生男人，一见钟情。葬礼结束后，那个男人却消失了。不久之后，妹妹杀死了自己的姐姐。为什么？",
        "bottom": "妹妹想再见到那个男人，她以为只要再办一次葬礼，那个男人就可能再次出现。而她能办葬礼的理由，只有姐姐的死。",
        "keywords": [
            ["葬礼", "丧礼"],
            ["陌生男人", "男人", "一见钟情", "喜欢"],
            ["再见", "再见到", "想见他"],
            ["姐姐", "杀死姐姐"],
            ["希望他出现", "他会来", "再次出现"]
        ]
    },
    {
        "id": "soup04",
        "title": "电梯里的男人",
        "level": "进阶",
        "surface": "一个男人住在12楼。每天早上他坐电梯到1楼去上班；晚上回家时，如果电梯里有人，或者当天下过雨，他就直接坐到12楼。如果电梯里没人、也没下雨，他只能坐到7楼，然后走楼梯上去。为什么？",
        "bottom": "他是个矮个子，只能够到7楼的按钮。有人时可以请别人帮忙按12楼；下雨天他带着伞，可以用伞尖按到12楼。",
        "keywords": [
            ["矮", "个子矮", "够不到", "太矮"],
            ["按钮", "够不着"],
            ["雨伞", "伞"],
            ["请别人按", "帮忙按"],
            ["身高", "高度"]
        ]
    },
    {
        "id": "soup05",
        "title": "一杯水",
        "level": "进阶",
        "surface": "一个男人走进酒吧，向酒保要了一杯水。酒保却突然掏出一把枪指着他。男人说了声谢谢，然后离开了。为什么？",
        "bottom": "男人打嗝不止，想喝水止嗝。酒保看出他是打嗝，故意拔枪吓他。男人被吓住，打嗝停了，于是道谢离开。",
        "keywords": [
            ["打嗝", "嗝"],
            ["吓", "惊吓", "恐惧"],
            ["止嗝", "停止打嗝", "治打嗝"],
            ["枪", "拔枪"],
            ["道谢", "谢谢"]
        ]
    }
]

# ============================================================
# 文件读写
# ============================================================
def save_json(path, data):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_json(path, default):
    if not path.exists():
        save_json(path, default)
        return json.loads(json.dumps(default))
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return json.loads(json.dumps(default))


def load_stories():
    return load_json(DATA_FILE, DEFAULT_STORIES)


def load_rooms():
    return load_json(ROOM_FILE, {})


def save_rooms(rooms):
    save_json(ROOM_FILE, rooms)


# ============================================================
# 规则解答引擎
# ============================================================
PUNC = "，。！？、；：“”‘’（）《》【】…—,.!?;:\"'()[]{}<>~`@#$%^&*+-=/_\\| \t\r\n"


def normalize(text):
    text = str(text).lower()
    for ch in PUNC:
        text = text.replace(ch, "")
    return text


# 表示否定的词：出现在关键词前面，就把答案判成"否"
NEG_MARKERS = ("不是", "没有", "不会", "不需要", "并非", "不对", "不是的")
# 这些是正常的疑问句式，不能当成否定
QUESTION_MARKERS = ("是不是", "有没有", "会不会", "能不能", "是否", "要不要")


def answer_question(question, kw_groups):
    """返回 (回答, 命中的要点列表)"""
    q = normalize(question)
    if not q:
        return "无关紧要", []

    hit_points = []
    negative = False

    for group in kw_groups:
        for word in group:
            w = normalize(word)
            if w and w in q:
                hit_points.append(group[0])
                idx = q.find(w)
                window = q[max(0, idx - 4):idx]
                # 先排除"是不是 / 有没有"这类正常问法
                is_question_form = any(m in window for m in QUESTION_MARKERS)
                if not is_question_form and any(m in window for m in NEG_MARKERS):
                    negative = True
                break

    if not hit_points:
        return "无关紧要", []
    return ("否" if negative else "是"), hit_points


def score_guess(guess, kw_groups):
    """返回 (命中的要点列表, 覆盖率 0~1)"""
    g = normalize(guess)
    hit = []
    for group in kw_groups:
        if any(normalize(w) and normalize(w) in g for w in group):
            hit.append(group[0])
    coverage = len(hit) / max(1, len(kw_groups))
    return hit, coverage


def make_code(n=6):
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(random.choice(alphabet) for _ in range(n))


def now_str():
    return datetime.now().strftime("%H:%M:%S")


def parse_keywords(raw):
    """把用户输入的关键词解析成同义词组：顿号/逗号分隔为不同要点"""
    groups = []
    for part in raw.replace("；", "、").replace(";", "、").replace(",", "、").split("、"):
        part = part.strip()
        if part:
            groups.append([part])
    return groups


# ============================================================
# 页面配置
# ============================================================
st.set_page_config(page_title="海龟汤推理游戏", page_icon="🐢", layout="wide")

st.markdown(
    """
    <style>
    .big-code {
        font-size: 46px; font-weight: 700; letter-spacing: 10px;
        color: #1f6feb; text-align: center; padding: 10px 0;
    }
    .story-box {
        background: #f6f8fa; border-left: 5px solid #1f6feb;
        padding: 16px 20px; border-radius: 6px; font-size: 18px; line-height: 1.8;
    }
    .answer-yes { color: #1a7f37; font-weight: 700; font-size: 20px; }
    .answer-no { color: #cf222e; font-weight: 700; font-size: 20px; }
    .answer-na { color: #6e7781; font-weight: 700; font-size: 20px; }
    </style>
    """,
    unsafe_allow_html=True,
)

stories = load_stories()
story_map = {s["id"]: s for s in stories}

# 初始化会话状态
defaults = {
    "mode": "单人模式",
    "solo_id": None,
    "solo_started": False,
    "solo_logs": [],
    "solo_solved": False,
    "nickname": "",
    "room_code": "",
    "is_host": False,
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)

st.title("🐢 海龟汤推理游戏")
st.caption("Turtle Soup · 人工智能课程作业 —— 用最少的提问还原故事背后的真相")


def render_answer(ans):
    cls = {"是": "answer-yes", "否": "answer-no"}.get(ans, "answer-na")
    st.markdown(f'<span class="{cls}">{ans}</span>', unsafe_allow_html=True)


# ============================================================
# 侧边栏
# ============================================================
with st.sidebar:
    st.header("游戏设置")
    mode = st.radio("选择模式", ["单人模式", "多人房间"], key="mode")
    st.divider()
    st.markdown("**玩法说明**")
    st.markdown(
        "- 你只能看到**汤面**（故事表面）\n"
        "- 通过提问还原**汤底**（真相）\n"
        "- 提问只能用是 / 否 来回答\n"
        "- 猜中足够多的关键要点就算通关"
    )
    st.divider()
    if st.button("重置本局", use_container_width=True):
        st.session_state.solo_started = False
        st.session_state.solo_logs = []
        st.session_state.solo_solved = False
        st.session_state.solo_id = None
        st.rerun()
    st.caption("题库文件：turtle_soup.json")


# ============================================================
# 单人模式
# ============================================================
if mode == "单人模式":
    st.subheader("单人模式")

    if not st.session_state.solo_started:
        st.info("先选一道题。选中后才会显示汤面。")
        options = [f'{s["title"]}（{s["level"]}）' for s in stories]
        idx = st.selectbox("选择故事标题", range(len(options)), format_func=lambda i: options[i])
        if st.button("开始这道题", type="primary"):
            st.session_state.solo_id = stories[idx]["id"]
            st.session_state.solo_started = True
            st.session_state.solo_logs = []
            st.session_state.solo_solved = False
            st.rerun()
        st.stop()

    story = story_map.get(st.session_state.solo_id)
    if story is None:
        st.error("这道题找不到了，请重置本局。")
        st.stop()

    st.markdown(f"### {story['title']}　<span style='font-size:14px;color:#6e7781'>{story['level']}</span>", unsafe_allow_html=True)
    st.markdown(f'<div class="story-box">{story["surface"]}</div>', unsafe_allow_html=True)
    st.write("")

    left, right = st.columns([3, 2])

    with left:
        st.markdown("#### 提问区")
        with st.form("solo_q_form", clear_on_submit=True):
            q = st.text_input("输入你的问题", placeholder="例如：他以前在海上遇难过吗？")
            submitted = st.form_submit_button("提问", type="primary")
        if submitted and q.strip():
            ans, hits = answer_question(q, story["keywords"])
            st.session_state.solo_logs.append(
                {"type": "q", "text": q.strip(), "answer": ans, "hits": hits, "time": now_str()}
            )
            st.rerun()

        st.markdown("#### 猜想区")
        with st.form("solo_g_form", clear_on_submit=True):
            g = st.text_input("说说你的猜想（越接近汤底越好）", placeholder="例如：他吃过同伴的肉，喝到真海龟汤才发现真相")
            submitted_g = st.form_submit_button("提交猜想")
        if submitted_g and g.strip():
            hit, cov = score_guess(g, story["keywords"])
            solved = cov >= 0.6
            st.session_state.solo_logs.append(
                {"type": "g", "text": g.strip(), "answer": f"{cov:.0%}", "hits": hit, "time": now_str()}
            )
            if solved and not st.session_state.solo_solved:
                st.session_state.solo_solved = True
            st.rerun()

        if st.session_state.solo_solved:
            st.success("🎉 恭喜！你已经还原出故事的核心真相。")
            with st.expander("查看完整汤底", expanded=True):
                st.write(story["bottom"])

    with right:
        st.markdown("#### 记录")
        q_count = sum(1 for x in st.session_state.solo_logs if x["type"] == "q")
        g_count = sum(1 for x in st.session_state.solo_logs if x["type"] == "g")
        c1, c2 = st.columns(2)
        c1.metric("提问次数", q_count)
        c2.metric("猜想次数", g_count)

        for item in reversed(st.session_state.solo_logs):
            if item["type"] == "q":
                with st.container(border=True):
                    st.caption(item["time"])
                    st.markdown(f"**问：** {item['text']}")
                    if item["answer"] == "是":
                        st.markdown('<span class="answer-yes">答：是</span>', unsafe_allow_html=True)
                    elif item["answer"] == "否":
                        st.markdown('<span class="answer-no">答：否</span>', unsafe_allow_html=True)
                    else:
                        st.markdown('<span class="answer-na">答：无关紧要</span>', unsafe_allow_html=True)
            else:
                cov_text = item["answer"]
                with st.container(border=True):
                    st.caption(item["time"])
                    st.markdown(f"**猜：** {item['text']}")
                    st.markdown(f"命中要点数：**{len(item['hits'])} / {len(story['keywords'])}**　精确率：**{cov_text}**")
                    if item["hits"]:
                        st.caption("命中：" + "、".join(item["hits"]))

        with st.expander("我卡住了"):
            if st.session_state.solo_logs:
                st.write("提示：本题一共要点数是", len(story["keywords"]), "个。")
            st.write("再想想：故事里最反常的那个细节是什么？")
            if st.checkbox("放弃并查看汤底", key="give_up"):
                st.write(story["bottom"])


# ============================================================
# 多人房间
# ============================================================
else:
    st.subheader("多人房间")
    rooms = load_rooms()

    in_room = bool(st.session_state.room_code) and st.session_state.room_code in rooms

    if not in_room:
        tab1, tab2 = st.tabs(["创建房间（出题人）", "加入房间（玩家）"])

        with tab1:
            st.markdown("##### 出题人录入故事后，不能参与问答")
            nick = st.text_input("出题人昵称", key="host_nick")
            source = st.radio("题目来源", ["从题库选择", "自己编写"], horizontal=True)

            custom = {}
            if source == "从题库选择":
                opts = [f'{s["title"]}（{s["level"]}）' for s in stories]
                i = st.selectbox("选择题库故事", range(len(opts)), format_func=lambda x: opts[x])
                chosen = stories[i]
                st.text_area("汤面预览", chosen["surface"], height=90, disabled=True)
            else:
                custom["title"] = st.text_input("故事标题", "我的海龟汤")
                custom["surface"] = st.text_area("汤面（玩家能看到的部分）", height=110)
                custom["bottom"] = st.text_area("汤底（真相，玩家不可见）", height=110)
                kw_raw = st.text_area("关键要点（用顿号分隔，例如：海难、同伴、吃人肉、味道不同）", height=80)

            if st.button("创建房间", type="primary"):
                if not nick.strip():
                    st.warning("先填出题人昵称。")
                else:
                    if source == "从题库选择":
                        story_data = dict(chosen)
                    else:
                        story_data = {
                            "id": "custom_" + make_code(4),
                            "title": custom.get("title") or "我的海龟汤",
                            "level": "自定义",
                            "surface": custom.get("surface", ""),
                            "bottom": custom.get("bottom", ""),
                            "keywords": parse_keywords(kw_raw),
                        }
                    if not story_data.get("surface"):
                        st.warning("汤面不能为空。")
                    elif not story_data.get("keywords"):
                        st.warning("至少要写一个关键要点，否则无法判断对不对。")
                    else:
                        code = make_code()
                        with LOCK:
                            all_rooms = load_rooms()
                            while code in all_rooms:
                                code = make_code()
                            all_rooms[code] = {
                                "code": code,
                                "host": nick.strip(),
                                "story": story_data,
                                "players": [nick.strip()],
                                "logs": [],
                                "solved": False,
                                "created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            }
                            save_rooms(all_rooms)
                        st.session_state.room_code = code
                        st.session_state.nickname = nick.strip()
                        st.session_state.is_host = True
                        st.rerun()

        with tab2:
            st.markdown("##### 输入出题人给你的房间码")
            nick2 = st.text_input("你的昵称", key="player_nick")
            code2 = st.text_input("房间码", max_chars=6).strip().upper()
            if st.button("加入房间", type="primary"):
                all_rooms = load_rooms()
                if code2 not in all_rooms:
                    st.error("没有这个房间，检查一下房间码。")
                elif not nick2.strip():
                    st.warning("先填昵称。")
                else:
                    with LOCK:
                        all_rooms = load_rooms()
                        room = all_rooms[code2]
                        if nick2.strip() not in room["players"]:
                            room["players"].append(nick2.strip())
                            save_rooms(all_rooms)
                    st.session_state.room_code = code2
                    st.session_state.nickname = nick2.strip()
                    st.session_state.is_host = (nick2.strip() == room["host"])
                    st.rerun()

    else:
        code = st.session_state.room_code
        room = rooms[code]
        story = room["story"]
        is_host = st.session_state.nickname == room["host"]

        top_l, top_r = st.columns([4, 1], vertical_alignment="center")
        with top_l:
            st.markdown(f"### 房间码：{code}")
            st.caption(f"出题人：{room['host']}　｜　把房间码发给同学，他们用手机打开同一个网址就能加入")
        with top_r:
            if st.button("离开房间", use_container_width=True):
                st.session_state.room_code = ""
                st.session_state.nickname = ""
                st.rerun()

        st.markdown(f"#### {story['title']}")
        st.markdown(f'<div class="story-box">{story["surface"]}</div>', unsafe_allow_html=True)
        st.write("")

        if is_host:
            st.warning("你是本局出题人，不能参与问答。你的任务是看进度、必要时给提示、最后揭晓汤底。")
            c1, c2 = st.columns(2)
            if c1.button("揭晓汤底", type="primary", use_container_width=True):
                with LOCK:
                    all_rooms = load_rooms()
                    all_rooms[code]["solved"] = True
                    save_rooms(all_rooms)
                st.rerun()
            if c2.button("清空记录", use_container_width=True):
                with LOCK:
                    all_rooms = load_rooms()
                    all_rooms[code]["logs"] = []
                    save_rooms(all_rooms)
                st.rerun()
        else:
            c1, c2 = st.columns(2)
            with c1:
                with st.form("room_q_form", clear_on_submit=True):
                    q = st.text_input("提问", placeholder="例如：他以前出过海吗？")
                    ok = st.form_submit_button("发送提问", type="primary")
                if ok and q.strip():
                    ans, hits = answer_question(q, story["keywords"])
                    with LOCK:
                        all_rooms = load_rooms()
                        all_rooms[code]["logs"].append(
                            {"who": st.session_state.nickname, "type": "q",
                             "text": q.strip(), "answer": ans, "hits": hits, "time": now_str()}
                        )
                        save_rooms(all_rooms)
                    st.rerun()
            with c2:
                with st.form("room_g_form", clear_on_submit=True):
                    g = st.text_input("猜想", placeholder="说说你推理出的真相")
                    ok2 = st.form_submit_button("发送猜想")
                if ok2 and g.strip():
                    hit, cov = score_guess(g, story["keywords"])
                    with LOCK:
                        all_rooms = load_rooms()
                        all_rooms[code]["logs"].append(
                            {"who": st.session_state.nickname, "type": "g", "text": g.strip(),
                             "answer": f"{cov:.0%}", "hits": hit, "time": now_str()}
                        )
                        save_rooms(all_rooms)
                    st.rerun()

        st.markdown("#### 共享记录（所有人同步）")

        @st.fragment(run_every="2s")
        def render_feed(room_code):
            current = load_rooms().get(room_code)
            if not current:
                st.info("房间已关闭。")
                return
            logs = current["logs"]
            st.caption(f'当前在房间：{len(current["players"])} 人　（每 2 秒自动刷新）')
            if not logs:
                st.caption("还没有人提问……")
            for item in reversed(logs):
                with st.container(border=True):
                    st.caption(f'{item["time"]}　{item["who"]}')
                    if item["type"] == "q":
                        st.markdown(f"**问：** {item['text']}")
                        a = item["answer"]
                        if a == "是":
                            st.markdown('<span class="answer-yes">答：是</span>', unsafe_allow_html=True)
                        elif a == "否":
                            st.markdown('<span class="answer-no">答：否</span>', unsafe_allow_html=True)
                        else:
                            st.markdown('<span class="answer-na">答：无关紧要</span>', unsafe_allow_html=True)
                    else:
                        st.markdown(f"**猜：** {item['text']}")
                        st.markdown(f"精确率：**{item['answer']}**　命中要点：{len(item['hits'])} / {len(current['story']['keywords'])}")
            if current.get("solved"):
                st.success("本局已揭晓，汤底如下：")
                st.write(current["story"]["bottom"])

        render_feed(code)
