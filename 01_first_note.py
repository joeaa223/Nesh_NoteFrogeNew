from dotenv import load_dotenv
from google import genai

# 1. 打开密码保险箱，读取 .env 里的 API Key
load_dotenv()

# 2. 召唤 Gemini 客户端（它会自动使用刚才读取的 Key）
client = genai.Client()

# 3. 给 Gemini 下达第一个任务
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents="你是一名 Nesh 过滤机与饮水机的销售顾问。请写一篇小红书种草笔记，主题是：家里为什么一定要装一台过滤机。要求包含：吸引人的标题、口语化正文、结尾标签。",
)

# 4. 把 AI 生成的结果打印到屏幕上
print(response.text)