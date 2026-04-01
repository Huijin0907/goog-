from fastapi import FastAPI
import requests
import time
from datetime import datetime

app = FastAPI(title="CIO Agent Deep Dive API")

# 你的 Finnhub API Key
FINNHUB_KEY = "d42og31r01qorlesbsh0d42og31r01qorlesbshg"

def get_dynamic_levels(current_price, high_52w, low_52w, sma50, sma200):
    """动态计算 6 档支撑/压力位 (带强弱判定)"""
    levels = []
    
    # 简单的阻力位计算 (上方)
    if high_52w and current_price < high_52w:
        levels.append({"type": "压力位", "price": round(high_52w, 2), "strength": "（强）- 52周前高阻力"})
    if sma200 and current_price < sma200:
        levels.append({"type": "压力位", "price": round(sma200, 2), "strength": "（强）- 200日牛熊分界线压制"})
    if sma50 and current_price < sma50:
        levels.append({"type": "压力位", "price": round(sma50, 2), "strength": "（中）- 50日中期均线压制"})
        
    # 简单的支撑位计算 (下方)
    if sma50 and current_price > sma50:
        levels.append({"type": "支撑位", "price": round(sma50, 2), "strength": "（中）- 50日均线支撑"})
    if sma200 and current_price > sma200:
        levels.append({"type": "支撑位", "price": round(sma200, 2), "strength": "（强）- 200日均线铁底"})
    if low_52w and current_price > low_52w:
        levels.append({"type": "支撑位", "price": round(low_52w, 2), "strength": "（强）- 52周前低支撑"})

    # 凑齐 6 档逻辑 (模拟实战中的波段高低点补充)
    step = current_price * 0.05 # 5% 的波动步长
    while len(levels) < 6:
        if len([l for l in levels if l['type'] == '压力位']) < 3:
            levels.append({"type": "压力位", "price": round(current_price + step, 2), "strength": "（弱）- 整数/波段心理关口"})
        else:
            levels.append({"type": "支撑位", "price": round(current_price - step, 2), "strength": "（弱）- 整数/波段心理关口"})
        step += current_price * 0.03

    # 按价格从高到低排序输出
    levels_sorted = sorted(levels, key=lambda x: x['price'], reverse=True)
    return levels_sorted[:6]

@app.get("/")
def home():
    return {"message": "CIO Agent 核心计算引擎已上线！"}

@app.get("/api/stock-deep-dive")
def stock_deep_dive(symbol: str):
    symbol = symbol.upper()
    
    # 1. 获取实时价格
    quote_res = requests.get(f"https://finnhub.io/api/v1/quote?symbol={symbol}&token={FINNHUB_KEY}").json()
    current_price = quote_res.get("c", 0)
    
    # 2. 获取基本面画像
    profile_res = requests.get(f"https://finnhub.io/api/v1/stock/profile2?symbol={symbol}&token={FINNHUB_KEY}").json()
    
    # 3. 获取财务指标 (PE, Beta, 52周高低点等)
    metrics_res = requests.get(f"https://finnhub.io/api/v1/stock/metric?symbol={symbol}&metric=all&token={FINNHUB_KEY}").json()
    metric_data = metrics_res.get("metric", {})
    
    # 提取所需数据
    pe_ratio = metric_data.get("peBasicExclExtraTTM", "N/A")
    eps_growth = metric_data.get("epsGrowth5Y", 0) 
    
    # 后台计算 PEG (如果 PE 和 增速都有的话)
    calculated_peg = "N/A"
    if isinstance(pe_ratio, (int, float)) and isinstance(eps_growth, (int, float)) and eps_growth > 0:
        calculated_peg = round(pe_ratio / eps_growth, 2)

    # 获取均线和高低点用于支撑/压力位测算
    high_52w = metric_data.get("52WeekHigh")
    low_52w = metric_data.get("52WeekLow")
    sma50 = metric_data.get("50DayMovingAverage")
    sma200 = metric_data.get("200DayMovingAverage")
    
    # 运行动态 6 档算法
    key_levels = get_dynamic_levels(current_price, high_52w, low_52w, sma50, sma200)

    # 4. 组装发给 ChatGPT 的超级 JSON 包
    report_data = {
        "ticker": symbol,
        "company_name": profile_res.get("name", "N/A"),
        "sector": profile_res.get("finnhubIndustry", "N/A"),
        "market_cap_millions": profile_res.get("marketCapitalization", 0),
        "shares_outstanding_millions": profile_res.get("shareOutstanding", 0),
        "current_price": current_price,
        "beta": metric_data.get("beta", "N/A"),
        "pe_ratio": pe_ratio,
        "calculated_peg": calculated_peg,
        "technical_analysis": {
            "sma_50": sma50,
            "sma_200": sma200,
            "52_week_high": high_52w,
            "52_week_low": low_52w,
            "dynamic_6_levels": key_levels
        }
    }
    
    return report_data
