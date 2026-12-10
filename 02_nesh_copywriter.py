from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

# 1. 读取 Nesh 产品资料（encoding="utf-8" 是为了正确读取中文）
with open("nesh_products.txt", "r", encoding="utf-8") as f:
    product_info = f.read()

# 2. 设定 AI 的“人设与规则”（系统指令）
system_prompt = f"""
你是一位懂小红书流量密码的 Nesh 净水产品资深销售顾问。
你的任务是根据以下【Nesh 真实产品资料】写小红书种草笔记。

规则：
1. 严禁胡编乱造资料里没有的型号、价格或功能。
2. 标题要吸引人（带痛点或好奇心），正文口语化、分段清晰、适当使用 Emoji。
3. 结尾给出 3~5 个小红书热门标签（#开头）。
4. 最后单独附上一句【配图画面建议（中文描述）】，方便我们下一步用 AI 画图。

【Nesh 真实产品资料】：
{product_info}
"""

# 3. 让销售输入今天想写的主题
topic = input("请输入今天想写的小红书主题（例如：宝妈半夜冲奶太累）：")

# 4. 把“人设”和“主题”一起发给 Gemini
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        system_instruction=system_prompt,
    ),
    contents=f"请围绕这个主题写一篇小红书笔记：{topic}",
)

print("\n====== 生成的小红书笔记 ======\n")
print(response.text)