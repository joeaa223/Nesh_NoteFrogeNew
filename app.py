import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from google import genai
from google.genai import types

# 本地运行时自动读取 .env；在 AI Studio 等云端环境若未安装 python-dotenv 也不会报错
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
PRODUCTS_FILE = BASE_DIR / "nesh_products.txt"
api_key = os.environ.get("NESH_API_KEY") or os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)


def load_product_data():
    """读取 nesh_products.txt，并自动提取所有【产品】名称。"""
    full_text = PRODUCTS_FILE.read_text(encoding="utf-8")
    product_names = []
    for line in full_text.splitlines():
        line = line.strip()
        if line.startswith("【产品"):
            product_names.append(line.strip("【】"))
    return full_text, product_names


def generate_topics(selected_products, content_style):
    product_info, _ = load_product_data()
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
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=topic_prompt,
    )
    topics = [line.strip() for line in res.text.splitlines() if line.strip()]
    return topics[:5]


def generate_note(selected_products, content_style, promo_detail, include_long_life, topic):
    product_info, _ = load_product_data()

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
    selected_style_rule = style_rules.get(content_style, style_rules["日常化分享"])
    promo_instruction = (
        f"销售补充的当前优惠信息：{promo_detail}"
        if (content_style == "宣传优惠活动" and promo_detail.strip())
        else ""
    )

    system_prompt = f"""
    你是一位做了好几年 Nesh 净水顾问的真实销售，平时会在小红书分享日常工作和真实生活体验。
    请严格根据以下【Nesh 真实产品资料】写一篇短笔记，严禁编造不存在的参数或优惠。

    【本次内容风格定位（核心要求）】：
    {selected_style_rule}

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
    return response.text


HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nesh · 自然有机内容工坊</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,500&family=Inter:wght@400;500&display=swap" rel="stylesheet" />
  <style>
    :root {
      --color-bark: #5c4033;
      --color-bark-70: rgba(92, 64, 51, 0.72);
      --color-bark-20: rgba(92, 64, 51, 0.20);
      --color-cream: #faf6f1;
      --color-linen: #e9e0d4;
      --color-sage: #8b9d77;
      --color-sage-12: rgba(139, 157, 119, 0.14);
      --color-sage-20: rgba(139, 157, 119, 0.22);
      --color-terracotta: #d4a373;
      --color-lake: #75a191;
      --font-serif: 'Fraunces', Georgia, 'Songti SC', serif;
      --font-sans: 'Inter', -apple-system, 'Segoe UI', system-ui, sans-serif;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background-color: var(--color-cream);
      background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.03'/%3E%3C/svg%3E");
      color: var(--color-bark);
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.7;
    }

    .container {
      max-width: 1180px;
      margin: 0 auto;
      padding: 40px 24px 80px;
    }

    .hero {
      margin-bottom: 40px;
    }

    .hero h1 {
      font-family: var(--font-serif);
      font-weight: 500;
      font-size: clamp(30px, 4vw, 44px);
      line-height: 1.2;
      letter-spacing: -0.01em;
      margin: 14px 0 10px;
    }

    .hero p {
      margin: 0;
      color: var(--color-bark-70);
      font-size: 16px;
    }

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
    .blob-warm { background-color: rgba(212, 163, 115, 0.22); }
    .blob-lake { background-color: rgba(117, 161, 145, 0.20); }

    /* 5:7 不对称两栏布局 */
    .grid {
      display: grid;
      grid-template-columns: 5fr 7fr;
      gap: 32px;
      align-items: start;
    }

    @media (max-width: 900px) {
      .grid { grid-template-columns: 1fr; }
    }

    .stack {
      display: flex;
      flex-direction: column;
      gap: 24px;
    }

    /* Paper Card */
    .card {
      background-color: var(--color-linen);
      border-radius: 32px;
      padding: 32px;
      box-shadow: 0 8px 24px rgba(92, 64, 51, 0.08);
      transition: background-color 300ms ease-out;
    }

    .card:hover {
      background-color: rgba(139, 157, 119, 0.14);
    }

    .card h2 {
      font-family: var(--font-serif);
      font-weight: 500;
      font-size: 24px;
      line-height: 1.3;
      margin: 12px 0 18px;
    }

    .field-label {
      display: block;
      font-size: 14px;
      font-weight: 500;
      margin: 16px 0 10px;
    }

    /* 产品多选胶囊 */
    .product-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .product-chip {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 12px 16px;
      background-color: var(--color-cream);
      border: 1px solid var(--color-bark-20);
      border-radius: 20px;
      cursor: pointer;
      transition: background-color 300ms ease-out, border-color 300ms ease-out;
      user-select: none;
    }

    .product-chip.selected {
      background-color: var(--color-bark);
      border-color: var(--color-bark);
      color: var(--color-cream);
    }

    .product-chip input { display: none; }

    /* 开关与单选 */
    .checkbox-row {
      display: flex;
      align-items: center;
      gap: 10px;
      margin-top: 16px;
      cursor: pointer;
    }

    .checkbox-row input {
      width: 18px;
      height: 18px;
      accent-color: var(--color-bark);
    }

    .style-group {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
    }

    .style-pill {
      padding: 9px 18px;
      border-radius: 999px;
      background-color: var(--color-cream);
      border: 1px solid var(--color-bark-20);
      color: var(--color-bark);
      cursor: pointer;
      font-size: 14px;
      font-weight: 500;
      transition: background-color 300ms ease-out;
    }

    .style-pill.active {
      background-color: var(--color-bark);
      border-color: var(--color-bark);
      color: var(--color-cream);
    }

    /* Rounded Input */
    .text-input {
      width: 100%;
      background-color: var(--color-cream);
      border: 1px solid var(--color-bark-20);
      border-radius: 20px;
      padding: 14px 18px;
      font-size: 15px;
      font-family: var(--font-sans);
      color: var(--color-bark);
      outline: none;
      transition: border-color 200ms ease-out, box-shadow 200ms ease-out;
    }

    .text-input:focus {
      border-color: var(--color-sage);
      box-shadow: 0 0 0 3px var(--color-sage-20);
    }

    /* Handmade Button */
    .btn-primary {
      width: 100%;
      background-color: var(--color-bark);
      color: var(--color-cream);
      border: none;
      border-radius: 999px;
      padding: 14px 28px;
      font-size: 15px;
      font-weight: 500;
      letter-spacing: 0.02em;
      cursor: pointer;
      transition: background-color 300ms ease-out;
    }
    .btn-primary:hover { background-color: rgba(92, 64, 51, 0.88); }
    .btn-primary:active { background-color: var(--color-sage); }
    .btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }

    .btn-secondary {
      background-color: var(--color-cream);
      color: var(--color-bark);
      border: 1px solid var(--color-bark-20);
      border-radius: 999px;
      padding: 11px 22px;
      font-size: 14px;
      font-weight: 500;
      cursor: pointer;
      transition: background-color 300ms ease-out;
    }
    .btn-secondary:hover { background-color: var(--color-sage-12); }
    .btn-secondary:disabled { opacity: 0.6; cursor: not-allowed; }

    .topic-list {
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin: 14px 0;
    }

    .topic-item {
      padding: 10px 16px;
      border-radius: 16px;
      background-color: var(--color-cream);
      border: 1px solid var(--color-bark-20);
      cursor: pointer;
      font-size: 14px;
      transition: background-color 250ms ease-out;
    }
    .topic-item:hover { background-color: var(--color-sage-12); }
    .topic-item.active {
      background-color: var(--color-bark);
      color: var(--color-cream);
      border-color: var(--color-bark);
    }

    .preview-content {
      white-space: pre-wrap;
      line-height: 1.85;
      min-height: 220px;
    }

    .empty-hint {
      text-align: center;
      padding: 48px 16px;
      color: var(--color-bark-70);
    }

    .actions {
      display: flex;
      gap: 12px;
      margin-top: 20px;
      flex-wrap: wrap;
    }

    .tips {
      margin-top: 24px;
      padding: 20px 24px;
      background-color: rgba(233, 224, 212, 0.6);
      border-radius: 24px;
      font-size: 13px;
      color: var(--color-bark-70);
    }
    .tips ul { margin: 8px 0 0; padding-left: 18px; }

    .status-msg {
      margin-top: 10px;
      font-size: 14px;
      color: var(--color-bark-70);
    }

    @media (prefers-reduced-motion: reduce) {
      * { transition: none !important; }
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="hero">
      <span class="blob-badge">NESH · LIFE WATER STUDIO</span>
      <h1>Nesh 小红书内容工坊</h1>
      <p>以真实产品资料与生活感口吻，为销售团队打磨安全、有人味的日常分享笔记。</p>
    </div>

    <div class="grid">
      <!-- 左侧 5fr：配置面板 -->
      <div class="stack">
        <div class="card">
          <span class="blob-badge blob-warm">STEP 01</span>
          <h2>选择推广产品与风格</h2>

          <span class="field-label">选择要推广的产品（可单选或多选）：</span>
          <div id="productList" class="product-list">加载产品资料中...</div>

          <label class="checkbox-row">
            <input type="checkbox" id="longLifeCheck" />
            <span>加入卖点：户外滤水器滤芯 7-9 年都不用换</span>
          </label>

          <span class="field-label">选择内容风格定位：</span>
          <div class="style-group" id="styleGroup">
            <button type="button" class="style-pill active" data-style="日常化分享">日常化分享</button>
            <button type="button" class="style-pill" data-style="商业化宣传">商业化宣传</button>
            <button type="button" class="style-pill" data-style="宣传优惠活动">宣传优惠活动</button>
          </div>

          <div id="promoBox" style="display:none; margin-top: 14px;">
            <span class="field-label">补充当前优惠内容（可选，留空按资料促销价）：</span>
            <input type="text" id="promoInput" class="text-input" placeholder="例如：本月预约免费上门评估 + 限时促销价" />
          </div>
        </div>

        <div class="card">
          <span class="blob-badge">STEP 02</span>
          <h2>确定笔记主题</h2>
          <button type="button" id="recommendBtn" class="btn-secondary" style="width:100%;">
            为所选产品推荐 5 个主题
          </button>
          <div id="topicList" class="topic-list"></div>

          <span class="field-label">或输入自定义主题：</span>
          <input type="text" id="topicInput" class="text-input" placeholder="例如：Condo 空间小怎么装户外过滤机" />
        </div>

        <button type="button" id="generateBtn" class="btn-primary">生成小红书笔记</button>
        <div id="statusMsg" class="status-msg"></div>
      </div>

      <!-- 右侧 7fr：预览区 -->
      <div class="stack">
        <div class="card">
          <span class="blob-badge blob-lake">PREVIEW</span>
          <h2>生成结果预览</h2>
          <div id="previewArea" class="preview-content">
            <div class="empty-hint">
              <p><strong>等待灵感落纸</strong></p>
              <p>在左侧选好产品与主题，点击「生成小红书笔记」，成稿会展示在这里。</p>
            </div>
          </div>
          <div class="actions" id="previewActions" style="display:none;">
            <button type="button" id="copyBtn" class="btn-secondary">复制全文</button>
            <button type="button" id="downloadBtn" class="btn-secondary">下载为 TXT 草稿</button>
            <button type="button" id="clearBtn" class="btn-secondary">清空内容</button>
          </div>
        </div>

        <div class="tips">
          <strong>发布前防限流自查：</strong>
          <ul>
            <li>实拍图注意遮挡机器上的售后电话与二维码，尽量用手机自然光实拍。</li>
            <li>避免多台销售账号在同一 Wi-Fi 下互刷点赞或搬运官网图。</li>
            <li>文案已自动屏蔽站外导流词、极限词与医疗功效词。</li>
          </ul>
        </div>
      </div>
    </div>
  </div>

  <script>
    let selectedProducts = [];
    let selectedStyle = "日常化分享";
    let currentNote = "";

    async function loadProducts() {
      const res = await fetch("/api/products");
      const data = await res.json();
      const container = document.getElementById("productList");
      container.innerHTML = "";

      data.products.forEach((name, idx) => {
        const label = document.createElement("label");
        label.className = "product-chip" + (idx === 0 ? " selected" : "");
        if (idx === 0) selectedProducts.push(name);

        label.innerHTML = `<input type="checkbox" ${idx === 0 ? "checked" : ""} /><span>${name}</span>`;
        label.addEventListener("click", (e) => {
          e.preventDefault();
          const exists = selectedProducts.includes(name);
          if (exists) {
            selectedProducts = selectedProducts.filter((p) => p !== name);
            label.classList.remove("selected");
          } else {
            selectedProducts.push(name);
            label.classList.add("selected");
          }
        });
        container.appendChild(label);
      });
    }

    document.querySelectorAll(".style-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".style-pill").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        selectedStyle = btn.dataset.style;
        document.getElementById("promoBox").style.display =
          selectedStyle === "宣传优惠活动" ? "block" : "none";
      });
    });

    document.getElementById("recommendBtn").addEventListener("click", async () => {
      if (selectedProducts.length === 0) {
        alert("请先至少选择一个产品！");
        return;
      }
      const btn = document.getElementById("recommendBtn");
      btn.disabled = true;
      btn.textContent = "正在构思 5 个主题...";
      try {
        const res = await fetch("/api/topics", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ products: selectedProducts, style: selectedStyle }),
        });
        const data = await res.json();
        const listEl = document.getElementById("topicList");
        listEl.innerHTML = "";
        (data.topics || []).forEach((t) => {
          const item = document.createElement("div");
          item.className = "topic-item";
          item.textContent = t;
          item.addEventListener("click", () => {
            document.querySelectorAll(".topic-item").forEach((el) => el.classList.remove("active"));
            item.classList.add("active");
            document.getElementById("topicInput").value = t;
          });
          listEl.appendChild(item);
        });
      } catch (err) {
        alert("推荐主题失败：" + err);
      } finally {
        btn.disabled = false;
        btn.textContent = "为所选产品推荐 5 个主题";
      }
    });

    document.getElementById("generateBtn").addEventListener("click", async () => {
      const topic = document.getElementById("topicInput").value.trim();
      if (selectedProducts.length === 0) {
        alert("请先至少选择一个产品！");
        return;
      }
      if (!topic) {
        alert("请先输入或点选一个主题！");
        return;
      }

      const btn = document.getElementById("generateBtn");
      const status = document.getElementById("statusMsg");
      btn.disabled = true;
      btn.textContent = "正在撰写笔记...";
      status.textContent = "AI 正在结合 Nesh 真实资料生成文案，请稍候...";

      try {
        const res = await fetch("/api/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            products: selectedProducts,
            style: selectedStyle,
            promo: document.getElementById("promoInput").value.trim(),
            long_life: document.getElementById("longLifeCheck").checked,
            topic: topic,
          }),
        });
        const data = await res.json();
        if (data.error) throw new Error(data.error);

        currentNote = data.note || "";
        document.getElementById("previewArea").textContent = currentNote;
        document.getElementById("previewActions").style.display = "flex";
        status.textContent = "生成完成！";
      } catch (err) {
        status.textContent = "生成出错：" + err.message;
      } finally {
        btn.disabled = false;
        btn.textContent = "生成小红书笔记";
      }
    });

    document.getElementById("copyBtn").addEventListener("click", async () => {
      if (!currentNote) return;
      await navigator.clipboard.writeText(currentNote);
      const btn = document.getElementById("copyBtn");
      btn.textContent = "已复制！";
      setTimeout(() => (btn.textContent = "复制全文"), 1500);
    });

    document.getElementById("downloadBtn").addEventListener("click", () => {
      if (!currentNote) return;
      const blob = new Blob([currentNote], { type: "text/plain;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "nesh_xhs_note.txt";
      a.click();
      URL.revokeObjectURL(url);
    });

    document.getElementById("clearBtn").addEventListener("click", () => {
      currentNote = "";
      document.getElementById("previewArea").innerHTML = `
        <div class="empty-hint">
          <p><strong>等待灵感落纸</strong></p>
          <p>在左侧选好产品与主题，点击「生成小红书笔记」，成稿会展示在这里。</p>
        </div>`;
      document.getElementById("previewActions").style.display = "none";
      document.getElementById("statusMsg").textContent = "";
    });

    loadProducts();
  </script>
</body>
</html>
"""


class NeshHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/products":
            _, products = load_product_data()
            self._send_json({"products": products})
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        payload = json.loads(raw)

        try:
            if self.path == "/api/topics":
                topics = generate_topics(
                    payload.get("products", []),
                    payload.get("style", "日常化分享"),
                )
                self._send_json({"topics": topics})
            elif self.path == "/api/generate":
                note = generate_note(
                    payload.get("products", []),
                    payload.get("style", "日常化分享"),
                    payload.get("promo", ""),
                    bool(payload.get("long_life", False)),
                    payload.get("topic", ""),
                )
                self._send_json({"note": note})
            else:
                self._send_json({"error": "Not found"}, status=404)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=500)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    server = ThreadingHTTPServer(("0.0.0.0", port), NeshHandler)
    print(f"Nesh 自然有机内容工坊已启动：http://localhost:{port}")
    server.serve_forever()
