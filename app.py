import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline
from datetime import datetime, timedelta
import feedparser
import os
import urllib.parse

# ---------------------------------------------------------
# ページ設定
# ---------------------------------------------------------
st.set_page_config(page_title="投資分析スーパーアプリ", layout="wide")
st.title("🚀 投資分析スーパーアプリ (Ultimate Ver.6)")

# ---------------------------------------------------------
# データ保存用ファイル名
# ---------------------------------------------------------
PORTFOLIO_FILE = "my_portfolio.csv"

# ---------------------------------------------------------
# 関数定義
# ---------------------------------------------------------
@st.cache_data
def get_stock_data(code, period):
    ticker = yf.Ticker(code)
    hist = ticker.history(period=period)
    info = ticker.info
    financials = ticker.financials
    balance_sheet = ticker.balance_sheet
    return hist, info, financials, balance_sheet

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def get_news(query):
    if not query: return []
    encoded_query = urllib.parse.quote(query)
    rss_url = f"https://news.google.com/rss/search?q={encoded_query}&hl=ja&gl=JP&ceid=JP:ja"
    feed = feedparser.parse(rss_url)
    return feed.entries[:5]

# ---------------------------------------------------------
# サイドバー
# ---------------------------------------------------------
st.sidebar.header("メニュー")
mode = st.sidebar.radio(
    "機能を選んでください",
    [
        "🔍 個別銘柄を深掘り (+ニュース)",
        "⚔️ ライバル比較 (バトル)",
        "💎 全自動お宝発掘 (スクリーニング)",
        "🤖 AI株価予測 (未来予知・改)",
        "🧪 バックテスト (戦略検証)", # 新規追加！
        "💰 仮想ポートフォリオ (収支管理)"
    ]
)
st.sidebar.markdown("---")

# =========================================================
# モード1: 個別銘柄を深掘り
# =========================================================
if mode == "🔍 個別銘柄を深掘り (+ニュース)":
    st.header("🔍 個別企業の徹底分析 & ニュース")
    col1, col2 = st.columns([1, 2])
    with col1:
        input_code = st.text_input("銘柄コード (例: 1925)", "1925")
        if ".T" not in input_code and input_code != "": input_code += ".T"
    with col2:
        period = st.selectbox("期間", ["6mo", "1y", "2y", "5y", "10y"], index=1)

    if st.button("分析実行 🚀"):
        try:
            hist, info, financials, balance_sheet = get_stock_data(input_code, period)
            if hist.empty:
                st.error("❌ データが見つかりません")
            else:
                name = info.get('longName', input_code)
                current = hist['Close'].iloc[-1]
                hist['RSI'] = calculate_rsi(hist['Close'])
                rsi = hist['RSI'].iloc[-1]

                st.subheader(f"■ {name} ({input_code})")
                m1, m2, m3 = st.columns(3)
                m1.metric("現在株価", f"{current:,.0f}円")
                col = "inverse" if rsi <= 30 else "normal"
                m2.metric("RSI", f"{rsi:.1f}", delta_color=col)
                pbr = info.get('priceToBook', '-')
                m3.metric("PBR", f"{pbr:.2f}倍" if isinstance(pbr, float) else "-")

                tab1, tab2, tab3, tab4 = st.tabs(["📈 チャート", "💰 業績", "⚖️ 財務", "📰 最新ニュース"])
                with tab1:
                    hist['MA25'] = hist['Close'].rolling(25).mean()
                    hist['MA75'] = hist['Close'].rolling(75).mean()
                    fig = go.Figure()
                    fig.add_trace(go.Candlestick(x=hist.index, open=hist['Open'], high=hist['High'], low=hist['Low'], close=hist['Close'], name='株価'))
                    fig.add_trace(go.Scatter(x=hist.index, y=hist['MA25'], mode='lines', name='MA25', line=dict(color='orange')))
                    fig.add_trace(go.Scatter(x=hist.index, y=hist['MA75'], mode='lines', name='MA75', line=dict(color='blue')))
                    fig.update_layout(height=500, template="plotly_dark")
                    st.plotly_chart(fig, use_container_width=True)
                with tab2:
                    if not financials.empty:
                        fin_T = financials.T.sort_index()
                        fig_fin = go.Figure()
                        if "Total Revenue" in financials.index: fig_fin.add_trace(go.Bar(x=fin_T.index, y=fin_T["Total Revenue"], name="売上", marker_color="blue"))
                        if "Net Income" in financials.index: fig_fin.add_trace(go.Bar(x=fin_T.index, y=fin_T["Net Income"], name="利益", marker_color="orange"))
                        fig_fin.update_layout(height=500, barmode='group')
                        st.plotly_chart(fig_fin, use_container_width=True)
                    else: st.info("データなし")
                with tab3:
                    if not balance_sheet.empty:
                        bs_T = balance_sheet.T.sort_index()
                        fig_bs = go.Figure()
                        if "Total Assets" in balance_sheet.index: fig_bs.add_trace(go.Scatter(x=bs_T.index, y=bs_T["Total Assets"], name="資産", line=dict(color="green")))
                        debt = "Total Debt" if "Total Debt" in balance_sheet.index else "Total Liab"
                        if debt in balance_sheet.index: fig_bs.add_trace(go.Scatter(x=bs_T.index, y=bs_T[debt], name="負債", line=dict(color="red")))
                        fig_bs.update_layout(height=500)
                        st.plotly_chart(fig_bs, use_container_width=True)
                    else: st.info("データなし")
                with tab4:
                    st.write(f"**{name}** に関連する最新ニュース")
                    try:
                        news_list = get_news(name)
                        if news_list:
                            for news in news_list:
                                st.markdown(f"**[{news.title}]({news.link})**")
                                st.caption(f"📅 {news.published}")
                                st.write("---")
                        else: st.info("関連ニュースなし")
                    except: st.error("ニュース取得エラー")
        except Exception as e: st.error(f"エラー: {e}")

# =========================================================
# モード2: ライバル比較
# =========================================================
elif mode == "⚔️ ライバル比較 (バトル)":
    st.header("⚔️ 銘柄パフォーマンス比較")
    default_list = {"大成": "1801.T", "大林": "1802.T", "清水": "1803.T", "鹿島": "1812.T", "大和H": "1925.T", "イオン": "8267.T", "トヨタ": "7203.T", "日経平均": "^N225"}
    selected = st.multiselect("銘柄選択", list(default_list.keys()), default=["大和H", "鹿島", "大成"])
    extra = st.text_input("追加コード", "")
    period = st.selectbox("期間", ["6mo", "1y", "3y", "5y", "10y"], index=2)

    if st.button("バトル開始 🏁"):
        targets = [{"name": n, "code": default_list[n]} for n in selected]
        if extra: targets.append({"name": extra, "code": extra if ".T" in extra else f"{extra}.T"})
        fig = go.Figure()
        for t in targets:
            try:
                h = yf.Ticker(t["code"]).history(period=period)
                if h.empty: continue
                h['Return'] = ((h['Close'] - h['Close'].iloc[0]) / h['Close'].iloc[0]) * 100
                fig.add_trace(go.Scatter(x=h.index, y=h['Return'], name=f"{t['name']} ({h['Return'].iloc[-1]:+.1f}%)"))
            except: pass
        fig.update_layout(height=600, template="plotly_dark", title="累積リターン比較")
        fig.add_hline(y=0, line_dash="dash", line_color="white")
        st.plotly_chart(fig, use_container_width=True)

# =========================================================
# モード3: 全自動スクリーニング
# =========================================================
elif mode == "💎 全自動お宝発掘 (スクリーニング)":
    st.header("💎 全自動お宝発掘ツール")
    targets = {
        "1801.T": "大成建設", "1802.T": "大林組", "1803.T": "清水建設", "1812.T": "鹿島建設",
        "1925.T": "大和ハウス", "1928.T": "積水ハウス", "1414.T": "ショーボンド", "8267.T": "イオン",
        "8591.T": "オリックス", "8306.T": "三菱UFJ", "7203.T": "トヨタ", "5401.T": "日本製鉄"
    }
    if st.button("発掘開始 ⛏️"):
        res = []
        bar = st.progress(0)
        for i, (c, n) in enumerate(targets.items()):
            bar.progress((i+1)/len(targets))
            try:
                t = yf.Ticker(c)
                h = t.history(period="3mo")
                if h.empty: continue
                rsi = calculate_rsi(h['Close']).iloc[-1]
                div = (t.info.get('dividendYield') or 0) * 100
                pbr = t.info.get('priceToBook') or 0
                res.append({"企業": n, "株価": f"{h['Close'].iloc[-1]:,.0f}", "RSI": round(rsi, 1), "配当%": round(div, 2), "PBR": round(pbr, 2)})
            except: continue
        bar.empty()
        df = pd.DataFrame(res)
        t1, t2, t3 = st.tabs(["🔥 売られすぎ順", "💰 高配当順", "🏢 全リスト"])
        with t1: st.dataframe(df.sort_values("RSI").style.background_gradient(subset=["RSI"], cmap="RdYlGn_r"))
        with t2: st.dataframe(df.sort_values("配当%", ascending=False).style.background_gradient(subset=["配当%"], cmap="Greens"))
        with t3: st.dataframe(df)

# =========================================================
# モード4: AI株価予測
# =========================================================
elif mode == "🤖 AI株価予測 (未来予知・改)":
    st.header("🤖 AIによる株価トレンド予測 (Curve Edition)")
    col1, col2 = st.columns([1, 2])
    with col1:
        input_code_ai = st.text_input("銘柄コード", "7203")
        code = input_code_ai + ".T" if ".T" not in input_code_ai and input_code_ai != "" else input_code_ai
    with col2:
        days_to_predict = st.slider("日数", 10, 90, 30)

    if st.button("AI予測開始 🔮"):
        try:
            t = yf.Ticker(code)
            hist = t.history(period="1y")
            if hist.empty:
                st.error("データなし")
            else:
                name = t.info.get('longName', code)
                hist = hist.reset_index()
                hist['DateNum'] = hist['Date'].map(datetime.toordinal)
                X = hist[['DateNum']]
                y = hist['Close']
                degree = 2
                model = make_pipeline(PolynomialFeatures(degree), LinearRegression())
                model.fit(X, y)
                last_date = hist['Date'].iloc[-1]
                future_dates = [last_date + timedelta(days=i) for i in range(1, days_to_predict + 1)]
                future_dates_num = np.array([d.toordinal() for d in future_dates]).reshape(-1, 1)
                future_prices = model.predict(future_dates_num)
                st.subheader(f"■ {name} のAI予測")
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=hist['Date'], y=hist['Close'], mode='lines', name='実績', line=dict(color='green')))
                fig.add_trace(go.Scatter(x=future_dates, y=future_prices, mode='lines', name='予測(曲線)', line=dict(color='red', dash='dot', width=3)))
                fig.update_layout(template="plotly_dark", height=500)
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e: st.error(f"エラー: {e}")

# =========================================================
# モード6: バックテスト (新規追加！)
# =========================================================
elif mode == "🧪 バックテスト (戦略検証)":
    st.header("🧪 投資戦略バックテスト")
    st.write("「もし過去にこのルールで売買していたら、いくら儲かっていたか？」を検証します。")

    # --- 設定エリア ---
    c1, c2, c3 = st.columns(3)
    bt_code = c1.text_input("検証する銘柄", "1925") # 大和ハウス
    bt_period = c2.selectbox("検証期間", ["1y", "2y", "5y", "10y"], index=2)
    bt_cash = c3.number_input("初期資金 (円)", value=1000000, step=100000)
    
    # 戦略選択
    st.subheader("🛠️ ルール設定")
    strategy = st.radio("売買ルールを選んでください", 
        ["📉 RSI逆張り (安値拾い)", "📈 ゴールデンクロス (トレンドフォロー)"]
    )
    
    if strategy == "📉 RSI逆張り (安値拾い)":
        col_s1, col_s2 = st.columns(2)
        rsi_buy = col_s1.slider("RSIがこれ以下なら「買い」", 10, 50, 30)
        rsi_sell = col_s2.slider("RSIがこれ以上なら「売り」", 50, 90, 70)
    else:
        st.info("ℹ️ 短期移動平均線(25日) が 長期移動平均線(75日) を上抜けたら買い、下抜けたら売ります。")

    if st.button("検証スタート 🏁"):
        code_bt = bt_code + ".T" if ".T" not in bt_code and bt_code != "" else bt_code
        
        try:
            # データ取得
            t = yf.Ticker(code_bt)
            df = t.history(period=bt_period)
            
            if df.empty:
                st.error("データが取得できませんでした。")
            else:
                # --- 指標計算 ---
                if strategy == "📉 RSI逆張り (安値拾い)":
                    df['RSI'] = calculate_rsi(df['Close'])
                else:
                    df['MA_Short'] = df['Close'].rolling(25).mean()
                    df['MA_Long'] = df['Close'].rolling(75).mean()

                # --- シミュレーション実行 ---
                cash = bt_cash
                holdings = 0
                history = [] # 資産推移
                trade_log = [] # 売買履歴
                
                # バイ・アンド・ホールド用（比較用）
                bh_holdings = bt_cash // df['Close'].iloc[0] # 初日に買えるだけ買う
                bh_cash_left = bt_cash - (bh_holdings * df['Close'].iloc[0])

                # 日々のループ処理
                for i in range(len(df)):
                    date = df.index[i]
                    price = df['Close'].iloc[i]
                    row = df.iloc[i]
                    
                    action = "HOLD"
                    
                    # --- 売買判定 ---
                    # RSI戦略
                    if strategy == "📉 RSI逆張り (安値拾い)" and i > 15:
                        rsi = row['RSI']
                        if rsi <= rsi_buy and cash >= price: # 買い条件
                            buy_num = cash // price
                            holdings += buy_num
                            cash -= buy_num * price
                            action = "BUY"
                            trade_log.append(f"{date.date()} 🔵 買い: {price:.0f}円 ({buy_num}株)")
                        elif rsi >= rsi_sell and holdings > 0: # 売り条件
                            cash += holdings * price
                            trade_log.append(f"{date.date()} 🔴 売り: {price:.0f}円 ({holdings}株)")
                            holdings = 0
                            action = "SELL"
                            
                    # GC戦略
                    elif strategy == "📈 ゴールデンクロス (トレンドフォロー)" and i > 75:
                        ma_s_prev = df['MA_Short'].iloc[i-1]
                        ma_l_prev = df['MA_Long'].iloc[i-1]
                        ma_s = row['MA_Short']
                        ma_l = row['MA_Long']
                        
                        # GC: 前日は短期<長期、今日は短期>長期
                        if ma_s_prev < ma_l_prev and ma_s > ma_l and cash >= price:
                            buy_num = cash // price
                            holdings += buy_num
                            cash -= buy_num * price
                            action = "BUY"
                            trade_log.append(f"{date.date()} 🔵 GC買い: {price:.0f}円")
                        # DC: 前日は短期>長期、今日は短期<長期
                        elif ma_s_prev > ma_l_prev and ma_s < ma_l and holdings > 0:
                            cash += holdings * price
                            trade_log.append(f"{date.date()} 🔴 DC売り: {price:.0f}円")
                            holdings = 0
                            action = "SELL"

                    # 資産計算
                    total_value = cash + (holdings * price)
                    bh_value = bh_cash_left + (bh_holdings * price)
                    history.append({"Date": date, "MyStrategy": total_value, "BuyAndHold": bh_value})

                # --- 結果表示 ---
                res_df = pd.DataFrame(history)
                final_val = res_df['MyStrategy'].iloc[-1]
                final_bh = res_df['BuyAndHold'].iloc[-1]
                
                profit = final_val - bt_cash
                profit_rate = (profit / bt_cash) * 100
                bh_profit = final_bh - bt_cash
                
                st.subheader(f"📊 検証結果: {t.info.get('longName', bt_code)}")
                
                # メトリクス
                m1, m2, m3 = st.columns(3)
                m1.metric("初期資金", f"{bt_cash:,.0f}円")
                
                color = "normal"
                if profit > 0: color = "normal" 
                else: color = "inverse"
                
                m2.metric("あなたの戦略の結果", f"{final_val:,.0f}円", f"{profit:+,.0f}円 ({profit_rate:+.1f}%)", delta_color=color)
                
                # ガチホとの勝敗判定
                winner = "あなたの勝ち！🎉" if final_val > final_bh else "ガチホ(放置)の勝ち... 🐢"
                m3.metric("VS ガチホ(放置)", f"{final_bh:,.0f}円", winner)

                # グラフ
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=res_df['Date'], y=res_df['MyStrategy'], mode='lines', name='あなたの戦略', line=dict(color='orange', width=2)))
                fig.add_trace(go.Scatter(x=res_df['Date'], y=res_df['BuyAndHold'], mode='lines', name='ガチホ(放置)', line=dict(color='gray', dash='dot')))
                fig.update_layout(title="資産推移シミュレーション", template="plotly_dark", height=500)
                st.plotly_chart(fig, use_container_width=True)
                
                # ログ
                with st.expander("📜 売買記録を見る"):
                    if len(trade_log) > 0:
                        for log in trade_log:
                            st.write(log)
                    else:
                        st.write("売買は一度も発生しませんでした。（条件が厳しすぎるかも？）")

        except Exception as e:
            st.error(f"エラーが発生しました: {e}")

# =========================================================
# モード5: 仮想ポートフォリオ
# =========================================================
elif mode == "💰 仮想ポートフォリオ (収支管理)":
    st.header("💰 仮想ポートフォリオ管理")
    
    if 'pf_name' not in st.session_state: st.session_state.pf_name = ""
    if 'pf_price' not in st.session_state: st.session_state.pf_price = 0.0

    with st.expander("📂 前回のデータを復元する (CSV読み込み)"):
        uploaded_file = st.file_uploader("保存した my_portfolio.csv をアップロード", type="csv")
        if uploaded_file is not None:
            try:
                pd.read_csv(uploaded_file).to_csv(PORTFOLIO_FILE, index=False)
                st.success("復元成功！")
                st.rerun()
            except: st.error("復元失敗")

    if not os.path.exists(PORTFOLIO_FILE):
        df_portfolio = pd.DataFrame(columns=["購入日", "コード", "銘柄名", "購入単価", "株数"])
        df_portfolio.to_csv(PORTFOLIO_FILE, index=False)
    else:
        df_portfolio = pd.read_csv(PORTFOLIO_FILE)
        if "購入日" not in df_portfolio.columns:
            df_portfolio["購入日"] = "不明" 

    st.subheader("➕ 新規購入 (シミュレーション)")
    c1, c2 = st.columns([1, 2])
    with c1:
        input_c = st.text_input("コードを入力 (例: 1801)", key="input_pf_code")
    with c2:
        st.write("") 
        st.write("")
        if st.button("株価・名称を自動取得 🔍"):
            if input_c:
                c_fixed = input_c + ".T" if ".T" not in input_c else input_c
                try:
                    t = yf.Ticker(c_fixed)
                    st.session_state.pf_name = t.info.get('longName', "名称不明")
                    st.session_state.pf_price = t.history(period="1d")['Close'].iloc[-1]
                    st.success(f"取得: {st.session_state.pf_name} / {st.session_state.pf_price:,.0f}円")
                except: st.error("取得失敗")
    
    with st.form("add_pf_form"):
        c1, c2, c3 = st.columns(3)
        f_name = c1.text_input("銘柄名", value=st.session_state.pf_name)
        f_price = c2.number_input("購入株価", value=float(st.session_state.pf_price), min_value=0.0)
        f_qty = c3.number_input("株数", min_value=100, step=100, value=100)
        
        if st.form_submit_button("ポートフォリオに追加する 📝"):
            if input_c:
                c_fixed = input_c + ".T" if ".T" not in input_c else input_c
                today = datetime.now().strftime('%Y-%m-%d')
                new_data = pd.DataFrame({
                    "購入日": [today],
                    "コード": [c_fixed], "銘柄名": [f_name],
                    "購入単価": [f_price], "株数": [f_qty]
                })
                if not df_portfolio.empty: new_data = new_data[df_portfolio.columns] 
                df_portfolio = pd.concat([df_portfolio, new_data], ignore_index=True)
                df_portfolio.to_csv(PORTFOLIO_FILE, index=False)
                st.success(f"{f_name} を追加しました！")
                st.session_state.pf_name = ""
                st.session_state.pf_price = 0.0
                st.rerun()

    if not df_portfolio.empty:
        st.subheader("📊 あなたの資産状況")
        if st.button("現在の損益を計算 🔄"):
            total_invest = 0
            total_value = 0
            rows = []
            bar = st.progress(0)
            for i, row in df_portfolio.iterrows():
                bar.progress((i+1)/len(df_portfolio))
                code = row["コード"]
                try: cur_price = yf.Ticker(code).history(period="1d")['Close'].iloc[-1]
                except: cur_price = row["購入単価"]
                invest = row["購入単価"] * row["株数"]
                value = cur_price * row["株数"]
                profit = value - invest
                total_invest += invest
                total_value += value
                rows.append({
                    "購入日": row.get("購入日", "-"),
                    "銘柄": row["銘柄名"], "コード": code,
                    "取得単価": f"{row['購入単価']:,.0f}円", "現在株価": f"{cur_price:,.0f}円",
                    "株数": row["株数"], "損益": profit,
                    "損益率": f"{(profit/invest)*100:+.2f}%"
                })
            bar.empty()
            diff = total_value - total_invest
            st.metric("評価損益", f"{diff:+,.0f}円", f"元本 {total_invest:,.0f}円 → {total_value:,.0f}円")
            st.dataframe(pd.DataFrame(rows).style.format({"損益": "{:+,.0f}円"}).map(lambda v: f'color: {"red" if v < 0 else "green"}', subset=["損益"]))
        
        st.write("---")
        csv_data = df_portfolio.to_csv(index=False).encode('utf-8')
        st.download_button("💾 データを保存 (CSV)", csv_data, "my_portfolio.csv", "text/csv")
    else: st.info("銘柄を追加してください")