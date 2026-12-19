import json
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# 1. 页面全局配置
st.set_page_config(
    page_title="Nesh · 自然有机内容工坊",
    page_icon="🌿",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_FILE = BASE_DIR / "nesh_products.txt"


def get_api_key():
    """优先读取 Streamlit Cloud Secrets，其次读取本地环境变量 / .env。"""
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return st.secrets["GEMINI_API_KEY"]
        if "NESH_API_KEY" in st.secrets:
            return st.secrets["NESH_API_KEY"]
    except Exception:
        pass
    return os.environ.get("NESH_API_KEY") or os.environ.get("GEMINI_API_KEY")


api_key = get_api_key()
client = genai.Client(api_key=api_key) if api_key else None

# 2. 注入「自然有机风」字体与样式（严格遵循 design.md）
st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Inter:wght@400;500&display=swap" rel="stylesheet">

    <style>
    :root {
        --color-bark: #5c4033;
        --color-bark-70: rgba(92, 64, 51, 0.72);
        --color-bark-20: rgba(92, 64, 51, 0.20);
        --color-cream: #faf6f1;
        --color-linen: #e9e0d4;
        --color-sage: #8b9d77;
        --color-sage-12: rgba(139, 157, 119, 0.14);
        --color-sage-20: rgba(139, 157, 119, 0.20);
        --color-terracotta: #d4a373;
        --color-lake: #75a191;
        --font-serif: 'Fraunces', Georgia, 'Songti SC', serif;
        --font-sans: 'Inter', -apple-system, 'Segoe UI', system-ui, sans-serif;
    }

    /* 暖米画布 + 极淡纸纹噪点 */
    .stApp, [data-testid="stAppViewContainer"] {
        background-color: var(--color-cream);
        background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.03'/%3E%3C/svg%3E");
        color: var(--color-bark);
        font-family: var(--font-sans);
    }

    [data-testid="stHeader"] {
        background-color: transparent;
    }

    /* 页面最大宽度 1180px */
    .main .block-container {
        max-width: 1180px;
        padding: 32px 24px 64px 24px;
    }

    /* 全局标题使用衬线体 + 深棕色（正文颜色交由 .stApp 继承与 config.toml 控制，避免覆盖深色标签上的白字） */
    h1, h2, h3, .serif-title {
        font-family: var(--font-serif) !important;
        color: var(--color-bark) !important;
        font-weight: 500 !important;
    }

    /* 侧边栏亚麻底 */
    [data-testid="stSidebar"] {
        background-color: var(--color-linen);
        border-right: 1px solid var(--color-bark-20);
    }

    /* 顶部自然有机风标题区 */
    .organic-hero {
        padding: 16px 0 28px 0;
        margin-bottom: 16px;
    }
    .organic-hero h1 {
        font-size: clamp(28px, 3.6vw, 40px) !important;
        line-height: 1.2 !important;
        letter-spacing: -0.01em;
        margin: 12px 0 8px 0 !important;
    }
    .organic-hero p {
        font-size: 16px;
        line-height: 1.7;
        color: var(--color-bark-70);
        margin: 0;
    }

    /* Blob 不规则徽标 */
    .blob-badge {
        display: inline-block;
        padding: 6px 16px;
        font-size: 13px;
        font-weight: 500;
        letter-spacing: 0.08em;
        color: var(--color-bark);
        background-color: rgba(139, 157, 119, 0.18);
        border-radius: 60% 40% 55% 45% / 45% 55% 45% 55%;
    }
    .blob-badge-warm {
        background-color: rgba(212, 163, 115, 0.22);
    }
    .blob-badge-lake {
        background-color: rgba(117, 161, 145, 0.20);
    }

    /* Paper Card：亚麻底、32px 圆角、无描边、柔和阴影 */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: var(--color-linen) !important;
        border-radius: 32px !important;
        border: none !important;
        padding: 24px !important;
        box-shadow: 0 8px 24px rgba(92, 64, 51, 0.08) !important;
        transition: background-color 300ms ease-out !important;
    }
    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        background-color: #e3dbce !important;
    }

    /* 预览结果 Paper Card */
    .paper-card {
        background-color: var(--color-linen);
        border-radius: 32px;
        padding: 32px;
        box-shadow: 0 8px 24px rgba(92, 64, 51, 0.08);
        line-height: 1.75;
        font-size: 15px;
        color: var(--color-bark);
        transition: background-color 300ms ease-out;
    }
    .paper-card:hover {
        background-color: rgba(139, 157, 119, 0.14);
    }

    .empty-paper {
        background-color: var(--color-linen);
        border-radius: 32px;
        padding: 56px 32px;
        text-align: center;
        color: var(--color-bark-70);
        box-shadow: 0 8px 24px rgba(92, 64, 51, 0.05);
    }

    /* Handmade Button：999px 全圆角、深棕主按钮、hover 仅变浅不位移 */
    button[kind="primary"] {
        background-color: var(--color-bark) !important;
        color: var(--color-cream) !important;
        border: none !important;
        border-radius: 999px !important;
        padding: 14px 28px !important;
        font-size: 15px !important;
        font-weight: 500 !important;
        letter-spacing: 0.02em !important;
        transition: background-color 300ms ease-out !important;
        box-shadow: none !important;
    }
    button[kind="primary"]:hover {
        background-color: rgba(92, 64, 51, 0.88) !important;
        transform: none !important;
        box-shadow: none !important;
    }
    button[kind="primary"]:active {
        background-color: var(--color-sage) !important;
    }
    button[kind="primary"] *,
    button[kind="primary"] p,
    button[kind="primary"] span {
        color: var(--color-cream) !important;
    }

    /* 次级按钮 & 下载按钮 */
    button[kind="secondary"], [data-testid="stDownloadButton"] button {
        background-color: var(--color-cream) !important;
        color: var(--color-bark) !important;
        border: 1px solid var(--color-bark-20) !important;
        border-radius: 999px !important;
        padding: 10px 22px !important;
        font-size: 14px !important;
        font-weight: 500 !important;
        transition: background-color 300ms ease-out !important;
        box-shadow: none !important;
    }
    button[kind="secondary"]:hover, [data-testid="stDownloadButton"] button:hover {
        background-color: var(--color-sage-12) !important;
        border-color: var(--color-sage) !important;
        transform: none !important;
    }

    /* Rounded Input：暖米底、20px 圆角、聚焦鼠尾草绿外环 */
    .stTextInput input,
    .stTextArea textarea,
    [data-baseweb="select"] > div {
        background-color: var(--color-cream) !important;
        border: 1px solid var(--color-bark-20) !important;
        border-radius: 20px !important;
        color: var(--color-bark) !important;
    }
    .stTextInput input:focus,
    .stTextArea textarea:focus {
        border-color: var(--color-sage) !important;
        box-shadow: 0 0 0 3px var(--color-sage-20) !important;
    }

    /* 多选已选中的标签：深棕底 + 暖米白字 */
    [data-testid="stMultiSelect"] span[data-baseweb="tag"],
    [data-baseweb="tag"] {
        background-color: var(--color-bark) !important;
        color: var(--color-cream) !important;
        border-radius: 999px !important;
    }
    [data-testid="stMultiSelect"] span[data-baseweb="tag"] *,
    [data-baseweb="tag"] * {
        color: var(--color-cream) !important;
    }
    [data-testid="stMultiSelect"] span[data-baseweb="tag"] svg,
    [data-baseweb="tag"] svg {
        fill: var(--color-cream) !important;
    }

    /* 下拉菜单弹窗暖米底 + 深棕字 */
    [data-baseweb="popover"],
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    ul[role="listbox"] {
        background-color: var(--color-cream) !important;
        color: var(--color-bark) !important;
        border-radius: 20px !important;
        border: 1px solid var(--color-bark-20) !important;
    }
    li[role="option"],
    li[role="option"] span,
    li[role="option"] div {
        background-color: transparent !important;
        color: var(--color-bark) !important;
    }
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background-color: var(--color-sage-12) !important;
    }

    @media (prefers-reduced-motion: reduce) {
        * {
            transition: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def load_product_data():
    """读取 nesh_products.txt，并自动提取所有【产品】名称。"""
    full_text = PRODUCTS_FILE.read_text(encoding="utf-8")
    product_names = []
    for line in full_text.splitlines():
        line = line.strip()
        if line.startswith("【产品"):
            product_names.append(line.strip("【】"))
    return full_text, product_names


if "suggested_topics" not in st.session_state:
    st.session_state["suggested_topics"] = []
if "generated_note" not in st.session_state:
    st.session_state["generated_note"] = ""

product_info, product_names = load_product_data()

# 侧边栏：状态与防限流自查
with st.sidebar:
    st.markdown('<span class="blob-badge blob-badge-lake">Nesh · 净水顾问</span>', unsafe_allow_html=True)
    st.subheader("工作台状态")
    st.write(f"已加载产品资料：**{len(product_names)}** 款")
    if not client:
        st.error("未检测到 GEMINI_API_KEY，请在 Streamlit Secrets 中配置。")
    st.divider()
    st.subheader("发布前防限流自查")
    st.markdown(
        """
        - 实拍图注意遮挡机器上的**售后电话与二维码**
        - 避免多台销售账号在同一 Wi-Fi 下**互刷点赞**
        - 尽量用手机自然光实拍，不直接搬运官网图
        - 文案已自动屏蔽**导流词、极限词与医疗词**
        """
    )

# 顶部自然有机风横幅
st.markdown(
    """
    <div class="organic-hero">
        <span class="blob-badge">NESH · LIFE WATER STUDIO</span>
        <h1>Nesh 小红书内容工坊</h1>
        <p>以真实产品资料与生活感口吻，为销售团队打磨安全、有人味的日常分享笔记。</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 5:7 不对称两栏布局
left_col, right_col = st.columns([5, 7], gap="large")

with left_col:
    with st.container(border=True):
        st.markdown('<span class="blob-badge blob-badge-warm">STEP 01</span>', unsafe_allow_html=True)
        st.subheader("选择推广产品与卖点")
        selected_products = st.multiselect(
            "选择要推广的产品（可单选或多选）：",
            options=product_names,
            default=product_names[:1] if product_names else [],
        )
        include_long_life = st.checkbox(
            "加入卖点：户外滤水器滤芯 7-9 年都不用换",
            value=False,
        )
        content_style = st.radio(
            "选择内容风格定位：",
            options=["日常化分享", "商业化宣传", "宣传优惠活动"],
            horizontal=True,
        )
        use_my_tone = False
        if content_style == "日常化分享":
            use_my_tone = st.checkbox(
                "使用自然马来西亚口吻（不过度当地化/方言化）",
                value=True,
            )
        promo_detail = ""
        if content_style == "宣传优惠活动":
            promo_detail = st.text_input(
                "补充当前优惠内容（可选，留空则按产品资料中的参考促销价来写）：",
                placeholder="例如：本月预约免费上门评估 + 限时促销价",
            )

    st.write("")

    with st.container(border=True):
        st.markdown('<span class="blob-badge">STEP 02</span>', unsafe_allow_html=True)
        st.subheader("确定笔记主题")
        if st.button("为所选产品推荐 5 个主题", use_container_width=True):
            if not client:
                st.error("请先在 Streamlit Secrets 中配置 GEMINI_API_KEY。")
            elif not selected_products:
                st.warning("请先在上方至少选择一个产品。")
            else:
                with st.spinner("正在构思贴近日常生活的选题..."):
                    topic_prompt = f"""
                    你是一位做了好几年 Nesh 净水顾问的资深销售。
                    请根据以下【Nesh 产品资料】，针对销售选中的产品：{', '.join(selected_products)}
                    以及选定的内容风格：【{content_style}】
                    构思 5 个最容易引起大马屋主/家庭共鸣的小红书笔记主题。

                    要求：
                    1. 贴合所选风格：日常化分享偏生活痛点与体验；商业化宣传偏品牌实力、技术亮点与选型科普；宣传优惠活动偏高性价比、省钱算账与趁优惠入手时机。
                    2. 如果选中了多个产品，可以包含“对比选购”或“全屋+厨下搭配”的主题。
                    3. 严禁医疗功效词、极限词和导流词。
                    4. 每行只输出一个主题，不要加序号（不要写 1. 2. 3.），不要多余解释，一共 5 行。

                    【Nesh 产品资料】：
                    {product_info}
                    """
                    try:
                        res = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=topic_prompt,
                        )
                        topics_list = [line.strip() for line in res.text.splitlines() if line.strip()]
                        st.session_state["suggested_topics"] = topics_list[:5]
                    except Exception as exc:
                        st.error(f"调用 Gemini 推荐主题失败：{exc}")

        topic = ""
        if st.session_state["suggested_topics"]:
            choice = st.radio(
                "点选一个推荐主题，或自己输入：",
                options=["自己输入主题"] + st.session_state["suggested_topics"],
            )
            if choice == "自己输入主题":
                topic = st.text_input("输入自定义主题：", placeholder="例如：Condo 空间小怎么装户外过滤机")
            else:
                topic = choice
        else:
            topic = st.text_input("输入你想写的主题：", placeholder="例如：新房装修一定要装过滤机吗")

    st.write("")
    generate_clicked = st.button("生成小红书笔记", type="primary", use_container_width=True)

    if generate_clicked:
        if not client:
            st.error("请先在 Streamlit Secrets 中配置 GEMINI_API_KEY。")
        elif not selected_products:
            st.warning("请先至少选择一个产品。")
        elif not topic:
            st.warning("请先输入或选择一个主题。")
        else:
            with st.spinner("正在结合 Nesh 资料撰写笔记..."):
                style_rules = {
                    "日常化分享": (
                        "本次定位为【日常化分享】：像真人随手记日记或和朋友聊天，从真实生活小细节切入，"
                        "重点聊使用后的安心感与生活变化，不要堆砌产品参数表，也不要硬报价，软性自然种草。"
                    ),
                    "商业化宣传": (
                        "本次定位为【商业化宣传】：以专业 Nesh 净水顾问的身份进行品牌与产品推介，"
                        "清晰、有条理地突出 Nesh 真实品牌背书（如 1989 年创立、SIRIM 测试或纪录大全认证等资料中有的内容）、"
                        "核心技术优势、适用户型与原厂售后服务，让读者觉得专业可靠，但语气依然要自然真诚，不要像僵硬的机器人广告。"
                    ),
                    "宣传优惠活动": (
                        "本次定位为【宣传优惠活动】：围绕高性价比、促销福利与省钱算账来写（可结合资料中的参考促销价或销售补充的优惠信息），"
                        "让有净水需求的家庭觉得现在入手很划算。注意：哪怕是优惠宣传，也绝对不能出现“PM发价”、“私信领报价单”、“加微信/WhatsApp”等站外导流违规词！"
                    ),
                }
                selected_style_rule = style_rules[content_style]
                promo_instruction = (
                    f"销售补充的当前优惠信息：{promo_detail}"
                    if (content_style == "宣传优惠活动" and promo_detail.strip())
                    else ""
                )
                tone_instruction = ""
                if content_style == "日常化分享":
                    if use_my_tone:
                        tone_instruction = (
                            "【语言口吻（轻度马来西亚华人日常感）】：请用自然、亲切的马来西亚华人日常中文口吻来写。"
                            "可以自然使用大马生活常见词（例如：屋主、排屋、Condo、水喉、冲凉、煲汤、RM、老实讲、蛮省心的），"
                            "但【绝对不要过度当地化或口音过重】：严禁频繁使用“walao、lah、leh、lor、meh、liao、shiok、geng”等重口音尾音或 Manglish 俚语，保持句子干净流畅、自然好读。"
                        )
                    else:
                        tone_instruction = (
                            "【语言口吻】：使用通用、自然的标准中文口吻来写，不需要刻意加入地区口音。"
                        )

                system_prompt = f"""
                你是一位做了好几年 Nesh 净水顾问的真实销售，平时会在小红书分享日常工作和真实生活体验。
                请严格根据以下【Nesh 真实产品资料】写一篇短笔记，严禁编造不存在的参数或优惠。

                【本次内容风格定位（核心要求）】：
                {selected_style_rule}
                {tone_instruction}

                【平台安全与合规红线（绝对不能违反）】：
                1. 严禁站外导流：绝对不能出现电话、微信号、WhatsApp、二维码，也绝对禁止出现“V信”、“绿泡泡”、“+我”、“PM发价”、“私信领报价单”、“看主页简介”等谐音或诱导私下交易的词。
                2. 严禁极限词：绝对不能出现“全网第一”、“最好”、“100%过滤”、“绝对有效”、“顶级”、“销量冠军”等词。
                3. 严禁医疗功效：绝对不能写过滤水或饮水机能“治病”、“降三高”、“预防癌症”、“改善肠胃疾病”等医疗保健功效。
                4. 拒绝无关蹭流：结尾只给 3 个与净水/家居高度相关的标签，严禁蹭明星或无关热点。

                【写作风格要求（有人味、去 AI 腔）】：
                1. 语言自然口语，读起来轻松真诚，避免僵硬的“1. 2. 3.”说明书式排版。
                2. 严禁营销号套话：不要出现“家人们谁懂啊”、“绝绝子”、“神器”、“冲鸭”、“YYDS”等词。
                3. 分散使用 Emoji（非常重要）：全文使用 3~5 个贴合生活感的 Emoji，必须均匀分散在标题（最多 1 个）和正文的不同段落里（正文里也要自然穿插 2~4 个，每段最多 1~2 个）。绝对禁止两个或以上的 Emoji 连续紧挨在一起（例如严禁出现“💧🏠✨”这种扎堆写法）。
                4. 篇幅精简：正文控制在 150~280 字左右，分段自然。

                【参考语气范例（以日常化为例）】：
                标题：装完过滤机半年，说点大实话 💧
                正文：以前总觉得自来水烧开就能喝，直到上次帮客户拆旧水龙头看到里面的铁锈，我自己回家也默默装了一台 🏠
                说实话，刚开始也担心台面占地方，或者换滤芯麻烦。但用下来最大的感受不是水有多神奇，而是煮汤、洗菜心里踏实很多，也不用天天扛桶装水了 ✨ 家里有小孩或者平时自己做饭多的，可以多对比看看。

                【输出格式】：
                - 标题（简短自然）
                - 正文
                - 结尾 3 个相关标签（#开头）
                - 最后附一句【配图拍摄与避坑建议】（提醒销售拍真实生活场景，注意避开或遮挡机器贴纸上的售后电话、名片和二维码，不要直接搬运官网图）

                【Nesh 真实产品资料】：
                {product_info}
                """

                products_str = "、".join(selected_products)
                long_life_instruction = (
                    "请在正文中用自然口语的方式，顺便提到“户外滤水器里面的滤芯 7-9 年都不用换，平时只要简单反冲洗就行，很省心”。"
                    if include_long_life
                    else "本次文案不要提及“滤芯 7-9 年不用换”这个信息。"
                )
                try:
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                        ),
                        contents=(
                            f"本次销售重点推广的产品是：【{products_str}】。\n"
                            f"内容风格定位：【{content_style}】。\n"
                            f"{promo_instruction}\n"
                            f"如果选中了多个产品，请自然地把它们结合起来写（比如对比适合什么户型，或者全屋+厨下怎么搭配）。\n"
                            f"{long_life_instruction}\n"
                            f"请围绕这个主题写一篇小红书笔记：{topic}"
                        ),
                    )
                    st.session_state["generated_note"] = response.text
                except Exception as exc:
                    st.error(f"调用 Gemini 生成笔记失败：{exc}")

with right_col:
    st.markdown('<span class="blob-badge blob-badge-lake">PREVIEW</span>', unsafe_allow_html=True)
    st.subheader("生成结果预览")
    if st.session_state["generated_note"]:
        st.markdown(
            f'<div class="paper-card">{st.session_state["generated_note"].replace(chr(10), "<br>")}</div>',
            unsafe_allow_html=True,
        )
        st.write("")
        col_copy, col_dl, col_clear = st.columns([1, 1, 1])
        with col_copy:
            safe_note_json = json.dumps(st.session_state["generated_note"])
            components.html(
                f"""
                <style>
                body {{ margin: 0; padding: 0; background: transparent; }}
                .copy-btn {{
                    width: 100%;
                    background-color: #faf6f1;
                    color: #5c4033;
                    border: 1px solid rgba(92, 64, 51, 0.20);
                    border-radius: 999px;
                    padding: 10px 18px;
                    font-size: 14px;
                    font-weight: 500;
                    font-family: 'Inter', -apple-system, 'Segoe UI', system-ui, sans-serif;
                    cursor: pointer;
                    transition: background-color 300ms ease-out, border-color 300ms ease-out;
                }}
                .copy-btn:hover {{
                    background-color: rgba(139, 157, 119, 0.14);
                    border-color: #8b9d77;
                }}
                </style>
                <button class="copy-btn" id="copyBtn" onclick="copyNote()">复制文案</button>
                <script>
                const noteText = {safe_note_json};
                async function copyNote() {{
                    const btn = document.getElementById("copyBtn");
                    try {{
                        await navigator.clipboard.writeText(noteText);
                    }} catch (err) {{
                        const ta = document.createElement("textarea");
                        ta.value = noteText;
                        document.body.appendChild(ta);
                        ta.select();
                        document.execCommand("copy");
                        document.body.removeChild(ta);
                    }}
                    btn.textContent = "已复制！";
                    setTimeout(() => {{ btn.textContent = "复制文案"; }}, 1500);
                }}
                </script>
                """,
                height=46,
            )
        with col_dl:
            st.download_button(
                label="下载为 TXT 草稿",
                data=st.session_state["generated_note"],
                file_name="nesh_xhs_note.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with col_clear:
            if st.button("清空当前内容", use_container_width=True):
                st.session_state["generated_note"] = ""
                st.rerun()
    else:
        st.markdown(
            """
            <div class="empty-paper">
                <h3 style="margin-bottom: 8px;">等待灵感落纸</h3>
                <p style="margin: 0; opacity: 0.8;">在左侧选好产品与主题，点击「生成小红书笔记」，成稿会展示在这里。</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
