from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()

# 1. 描述你想要的画面（这里先写死一句测试用）
prompt = "温馨现代的厨房台面，一台简约白色桌面净水饮水机，旁边放着一杯清澈的温水和几片柠檬，清晨阳光洒进来，小红书家居生活博主摄影风格，高清质感"

print("正在请 AI 画图中，请稍等几秒...")

# 2. 调用支持生图的 Gemini 模型
response = client.models.generate_content(
    model="gemini-3.1-flash-image",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_modalities=["IMAGE"],
    ),
)

# 3. 把 AI 返回的图片数据保存成电脑里的 cover.png 文件
for part in response.candidates[0].content.parts:
    if part.inline_data:
        with open("cover.png", "wb") as f:
            f.write(part.inline_data.data)
        print("成功！图片已保存为 cover.png")