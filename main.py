from fastapi import FastAPI
import requests

# 创建 API 引擎
app = FastAPI(title="CIO Agent Middleware")

# 你的 Finnhub 专属钥匙
FINNHUB_KEY = "d42og31r01qorlesbsh0d42og31r01qorlesbshg"

@app.get("/")
def home():
    return {"message": "太棒了！你的云端中转站已经成功运行！"}

@app.get("/api/stock-deep-dive")
def get_stock_data(symbol: str):
    # 极简测试：先只抓取一个实时价格，验证管道通畅
    url = f"https://finnhub.io/api/v1/quote?symbol={symbol.upper()}&token={FINNHUB_KEY}"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        return {
            "symbol": symbol.upper(),
            "current_price": data.get("c"),
            "status": "第一阶段管道测试成功！等待植入复杂算法..."
        }
    else:
        return {"error": "请求 Finnhub 失败"}
