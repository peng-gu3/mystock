from flask import Flask, render_template, request, jsonify
import FinanceDataReader as fdr
import pandas as pd
import datetime

app = Flask(__name__)

# 한국 주식 전 종목 코드 로딩 (서버 켤 때 1번만 실행됨)
print(">>> 주식 정보를 불러오는 중입니다... (약 5초 소요)")
try:
    krx = fdr.StockListing('KRX')
    stock_map = dict(zip(krx['Name'], krx['Code']))
    print(f">>> 로딩 완료! 총 {len(stock_map)}개 종목 준비됨.")
except Exception as e:
    print(f">>> 오류 발생: {e}")
    stock_map = {}

@app.route('/')
def home():
    # templates 폴더에 있는 index.html을 보여줍니다.
    return render_template('index.html')

@app.route('/get_prices', methods=['POST'])
def get_prices():
    # HTML(자바스크립트)에서 보낸 내 보유종목 리스트를 받음
    data = request.json
    holdings = data.get('holdings', [])
    
    result = []
    total_market_value = 0
    total_invested = 0
    
    # [핵심] 오늘 날짜 기준으로 "7일 전"부터 데이터를 요청 (주말/연초 에러 방지)
    week_ago = (datetime.datetime.now() - datetime.timedelta(days=7)).strftime('%Y-%m-%d')
    
    for item in holdings:
        name = item['name']
        qty = float(item['qty'])
        avg_price = float(item['avg'])
        
        current_price = avg_price # 기본값 (조회 실패시 평단가 유지)
        
        code = stock_map.get(name)
        if code:
            try:
                # 최근 일주일치 데이터를 요청 -> 그 중 맨 마지막(-1)이 현재가
                df = fdr.DataReader(code, week_ago)
                if not df.empty:
                    current_price = int(df.iloc[-1]['Close'])
            except:
                pass
        
        # 평가금액 및 수익 계산
        market_value = current_price * qty
        invested_value = avg_price * qty
        profit = market_value - invested_value
        rate = ((current_price - avg_price) / avg_price) * 100 if avg_price > 0 else 0
        
        total_market_value += market_value
        total_invested += invested_value
        
        result.append({
            'name': name,
            'current_price': current_price,
            'profit': profit,
            'rate': round(rate, 2)
        })

    total_profit = total_market_value - total_invested
    total_rate = (total_profit / total_invested * 100) if total_invested > 0 else 0

    return jsonify({
        'items': result,
        'total_profit': int(total_profit),
        'total_rate': round(total_rate, 2),
        'total_valuation': int(total_market_value)
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)