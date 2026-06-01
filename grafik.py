"""
***** RSI-EMA-ADX *****

import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

print("Binance'ten veriler çekiliyor ve grafik hazırlanıyor. Lütfen bekleyin...")

# 1. Veriyi Çek (Son 200 adet 5 dakikalık mum)
exchange = ccxt.binanceusdm()
ohlcv = exchange.fetch_ohlcv('BTC/USDT:USDT', '5m', limit=1000)
df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

# 2. İndikatörleri Hesapla
df['EMA_9'] = ta.ema(df['close'], length=9)
df['EMA_21'] = ta.ema(df['close'], length=21)
adx_data = ta.adx(df['high'], df['low'], df['close'], length=14)
df['ADX'] = adx_data['ADX_14'] if adx_data is not None else 0
df['RSI'] = ta.rsi(df['close'], length=14)

# 3. Sinyalleri Bul (Geçmişe Yönelik Tarama)
buy_signals = []
sell_signals = []

for i in range(5, len(df)):
    # Son 4 mumu (hafızayı) kontrol et
    recent_golden_cross = False
    recent_death_cross = False
    
    for j in range(0, 4):
        idx = i - j
        if df['EMA_9'].iloc[idx-1] < df['EMA_21'].iloc[idx-1] and df['EMA_9'].iloc[idx] > df['EMA_21'].iloc[idx]:
            recent_golden_cross = True
        if df['EMA_9'].iloc[idx-1] > df['EMA_21'].iloc[idx-1] and df['EMA_9'].iloc[idx] < df['EMA_21'].iloc[idx]:
            recent_death_cross = True

    # Güncel Onaylar (O anki mum için)
    is_trend_strong = df['ADX'].iloc[i] > 25
    is_momentum_bullish = df['RSI'].iloc[i] > 50
    is_momentum_bearish = df['RSI'].iloc[i] < 50

    if recent_golden_cross and is_trend_strong and is_momentum_bullish:
        buy_signals.append((df['timestamp'].iloc[i], df['low'].iloc[i] - 50)) # Mumun biraz altına koy
    elif recent_death_cross and is_trend_strong and is_momentum_bearish:
        sell_signals.append((df['timestamp'].iloc[i], df['high'].iloc[i] + 50)) # Mumun biraz üstüne koy

# 4. Grafiği Çizdir (Plotly)
fig = go.Figure()

# Mum Grafiği (Candlestick)
fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'))

# EMA Çizgileri
fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_9'], line=dict(color='blue', width=2), name='EMA 9'))
fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_21'], line=dict(color='orange', width=2), name='EMA 21'))

# AL Sinyalleri (Yeşil Oklar)
if buy_signals:
    x_buys, y_buys = zip(*buy_signals)
    fig.add_trace(go.Scatter(x=x_buys, y=y_buys, mode='markers', marker=dict(symbol='triangle-up', color='green', size=15), name='AL Sinyali'))

# SAT Sinyalleri (Kırmızı Oklar)
if sell_signals:
    x_sells, y_sells = zip(*sell_signals)
    fig.add_trace(go.Scatter(x=x_sells, y=y_sells, mode='markers', marker=dict(symbol='triangle-down', color='red', size=15), name='SAT Sinyali'))

# Grafik Ayarları
fig.update_layout(
    title='Bot Stratejisi Backtest Grafiği (EMA 9-21 + ADX + RSI)',
    yaxis_title='BTC/USDT Fiyatı',
    xaxis_title='Zaman (UTC)',
    template='plotly_dark', # Havalı karanlık tema
    xaxis_rangeslider_visible=False
)

# Tarayıcıda Aç
fig.show()
print("Grafik tarayıcınızda açıldı!")


"""
"""
#****************************************************************************************************************************
#****************************************************************************************************************************


import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten son 1000 mum (yaklaşık 3.5 gün) çekiliyor...")
    exchange = ccxt.binance()
    
    # Geçmişi daha geniş görmek için limiti 1000 yaptık
    limit = 1000
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=limit)
    
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    
    # Türkiye saatine (+3) göre ayarlandı
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("Yeni İndikatörler Hesaplanıyor (EMA + VWAP + StochRSI)...")
    
    # 1. EMA'lar
    df['EMA_9'] = ta.ema(df['close'], length=9)
    df['EMA_21'] = ta.ema(df['close'], length=21)

    # 2. VWAP (Hacim Ağırlıklı Fiyat) - Hesaplanması için zaman damgasının index olması gerekir
    df.set_index('timestamp', inplace=True)
    df['VWAP'] = ta.vwap(df['high'], df['low'], df['close'], df['volume'])
    df.reset_index(inplace=True)

    # 3. Stokastik RSI (Hızlı Tetik)
    stoch = ta.stochrsi(df['close'], length=14, rsi_length=14, k=3, d=3)
    # StochRSI iki çizgi üretir: K (Hızlı olan) ve D (Yavaş olan)
    df['StochRSI_K'] = stoch.iloc[:, 0]
    df['StochRSI_D'] = stoch.iloc[:, 1]

    # Sinyalleri Bulma
    buy_signals = []
    sell_signals = []

    for i in range(1, len(df)):
        # Değerlerin boş (NaN) olmasını engelleme
        if pd.isna(df['EMA_21'].iloc[i]) or pd.isna(df['VWAP'].iloc[i]) or pd.isna(df['StochRSI_K'].iloc[i]):
            continue

        # -- AL (LONG) ŞARTLARI --
        # 1. EMA 9, EMA 21'i YUKARI kesmeli (Golden Cross)
        ema_cross_up = (df['EMA_9'].iloc[i-1] <= df['EMA_21'].iloc[i-1]) and (df['EMA_9'].iloc[i] > df['EMA_21'].iloc[i])
        # 2. Kapanış fiyatı VWAP çizgisinin ÜSTÜNDE olmalı (Hacimli yükseliş teyidi)
        price_above_vwap = df['close'].iloc[i] > df['VWAP'].iloc[i]
        # 3. StochRSI K çizgisi, D çizgisinin ÜSTÜNDE olmalı (Yukarı yönlü hızlı momentum)
        stoch_up = df['StochRSI_K'].iloc[i] > df['StochRSI_D'].iloc[i]

        if ema_cross_up and price_above_vwap and stoch_up:
            buy_signals.append((df['timestamp'].iloc[i], df['close'].iloc[i]))

        # -- SAT (SHORT) ŞARTLARI --
        # 1. EMA 9, EMA 21'i AŞAĞI kesmeli (Death Cross)
        ema_cross_down = (df['EMA_9'].iloc[i-1] >= df['EMA_21'].iloc[i-1]) and (df['EMA_9'].iloc[i] < df['EMA_21'].iloc[i])
        # 2. Kapanış fiyatı VWAP çizgisinin ALTINDA olmalı (Hacimli düşüş teyidi)
        price_below_vwap = df['close'].iloc[i] < df['VWAP'].iloc[i]
        # 3. StochRSI K çizgisi, D çizgisinin ALTINDA olmalı (Aşağı yönlü hızlı momentum)
        stoch_down = df['StochRSI_K'].iloc[i] < df['StochRSI_D'].iloc[i]

        if ema_cross_down and price_below_vwap and stoch_down:
            sell_signals.append((df['timestamp'].iloc[i], df['close'].iloc[i]))

    print(f"Toplam {len(buy_signals)} AL sinyali ve {len(sell_signals)} SAT sinyali bulundu.")

    # Grafik Çizimi
    fig = go.Figure()

    # Mumlar
    fig.add_trace(go.Candlestick(
        x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'
    ))

    # İndikatör Çizgileri
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_9'], line=dict(color='blue', width=1.5), name='EMA 9'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_21'], line=dict(color='orange', width=1.5), name='EMA 21'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['VWAP'], line=dict(color='purple', width=2, dash='dot'), name='VWAP (Hacim)'))

    # Sinyal Okları
    if buy_signals:
        buy_dates, buy_prices = zip(*buy_signals)
        fig.add_trace(go.Scatter(
            x=buy_dates, y=buy_prices, mode='markers',
            marker=dict(symbol='triangle-up', color='green', size=15, line=dict(width=2, color='darkgreen')),
            name='AL Sinyali'
        ))

    if sell_signals:
        sell_dates, sell_prices = zip(*sell_signals)
        fig.add_trace(go.Scatter(
            x=sell_dates, y=sell_prices, mode='markers',
            marker=dict(symbol='triangle-down', color='red', size=15, line=dict(width=2, color='darkred')),
            name='SAT Sinyali'
        ))

    fig.update_layout(
        title='YENİ STRATEJİ BACKTEST: EMA 9/21 + VWAP + StochRSI',
        yaxis_title='BTC/USDT Fiyatı',
        xaxis_title='Tarih / Saat (TSİ)',
        template='plotly_dark',
        xaxis_rangeslider_visible=False,
        height=800
    )

    fig.show()

if __name__ == "__main__":
    main()

"""

"""
import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten son 1000 mum çekiliyor (5 Dakikalık Periyot)...")
    exchange = ccxt.binance()
    
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=1000)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("Kusursuz Melez Hesaplanıyor (EMA + ADX + StochRSI)...")
    
    df['EMA_9'] = ta.ema(df['close'], length=9)
    df['EMA_21'] = ta.ema(df['close'], length=21)

    adx = ta.adx(df['high'], df['low'], df['close'], length=14)
    df['ADX'] = adx.iloc[:, 0]

    stoch = ta.stochrsi(df['close'], length=14, rsi_length=14, k=3, d=3)
    df['Stoch_K'] = stoch.iloc[:, 0]
    df['Stoch_D'] = stoch.iloc[:, 1]

    buy_signals = []
    sell_signals = []
    
    # --- YENİ EKLENEN: CÜZDAN VE BACKTEST SİMÜLATÖRÜ ---
    initial_balance = 100.0  # Başlangıç Paramız: 100 Dolar
    balance = initial_balance
    leverage = 1  # Spot için 1, Vadeli için 5, 10 vs. (Şimdilik risksiz 1x Spot hesaplayalım)
    fee_rate = 0.001 # Binance standart komisyonu (Binde 1)
    
    current_position = 0 
    entry_price = 0
    trade_count = 0
    winning_trades = 0
    losing_trades = 0

    for i in range(2, len(df)):
        if pd.isna(df['EMA_21'].iloc[i]) or pd.isna(df['ADX'].iloc[i]) or pd.isna(df['Stoch_K'].iloc[i]):
            continue

        trend_up = df['EMA_9'].iloc[i] > df['EMA_21'].iloc[i]
        trend_down = df['EMA_9'].iloc[i] < df['EMA_21'].iloc[i]
        strong_trend = df['ADX'].iloc[i] > 20 

        stoch_crossed_up = (df['Stoch_K'].iloc[i-1] <= df['Stoch_D'].iloc[i-1]) and (df['Stoch_K'].iloc[i] > df['Stoch_D'].iloc[i])
        stoch_crossed_down = (df['Stoch_K'].iloc[i-1] >= df['Stoch_D'].iloc[i-1]) and (df['Stoch_K'].iloc[i] < df['Stoch_D'].iloc[i])

        current_price = df['close'].iloc[i]

        # --- AL (LONG) KURALI ---
        if trend_up and strong_trend and stoch_crossed_up:
            if current_position != 1:
                # Eğer önceden SHORT'taysak işlemi kapat ve kâr/zararı hesaba kat
                if current_position == -1:
                    profit_pct = (entry_price - current_price) / entry_price
                    balance = balance * (1 + (profit_pct * leverage)) * (1 - fee_rate)
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1

                # Yeni LONG pozisyon aç
                entry_price = current_price
                balance = balance * (1 - fee_rate) # Komisyon kes
                buy_signals.append((df['timestamp'].iloc[i], current_price))
                current_position = 1

        # --- SAT (SHORT) KURALI ---
        elif trend_down and strong_trend and stoch_crossed_down:
            if current_position != -1:
                # Eğer önceden LONG'taysak işlemi kapat ve kâr/zararı hesaba kat
                if current_position == 1:
                    profit_pct = (current_price - entry_price) / entry_price
                    balance = balance * (1 + (profit_pct * leverage)) * (1 - fee_rate)
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1

                # Yeni SHORT pozisyon aç
                entry_price = current_price
                balance = balance * (1 - fee_rate) # Komisyon kes
                sell_signals.append((df['timestamp'].iloc[i], current_price))
                current_position = -1

    # Açık kalan son işlemi de anlık fiyattan kapatmış gibi sayıp net bakiyeyi bulalım
    if current_position == 1:
        profit_pct = (df['close'].iloc[-1] - entry_price) / entry_price
        balance = balance * (1 + (profit_pct * leverage)) * (1 - fee_rate)
    elif current_position == -1:
        profit_pct = (entry_price - df['close'].iloc[-1]) / entry_price
        balance = balance * (1 + (profit_pct * leverage)) * (1 - fee_rate)

    # --- SİMÜLASYON RAPORUNU EKRANA YAZDIR ---
    print("\n" + "="*45)
    print("🎯 BACKTEST SONUÇLARI (100$ BAŞLANGIÇ) 🎯")
    print("="*45)
    print(f"Toplam İşlem Sayısı : {trade_count}")
    print(f"Başarılı İşlemler   : {winning_trades}")
    print(f"Başarısız İşlemler  : {losing_trades}")
    if trade_count > 0:
        print(f"Kazanma Oranı (Win) : %{(winning_trades/trade_count)*100:.2f}")
    print("-" * 45)
    print(f"💰 Başlangıç Bakiye : $100.00")
    print(f"💰 Final Bakiye     : ${balance:.2f}")
    print(f"📈 Net Kâr / Zarar  : %{((balance - initial_balance) / initial_balance) * 100:.2f}")
    print("="*45 + "\n")

    # Grafik Çizimi (Aynı kalıyor)
    fig = go.Figure()

    fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_9'], line=dict(color='blue', width=1.5), name='EMA 9'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_21'], line=dict(color='orange', width=1.5), name='EMA 21'))

    if buy_signals:
        buy_dates, buy_prices = zip(*buy_signals)
        fig.add_trace(go.Scatter(x=buy_dates, y=buy_prices, mode='markers', marker=dict(symbol='triangle-up', color='lime', size=16, line=dict(width=2, color='black')), name='AL Sinyali'))

    if sell_signals:
        sell_dates, sell_prices = zip(*sell_signals)
        fig.add_trace(go.Scatter(x=sell_dates, y=sell_prices, mode='markers', marker=dict(symbol='triangle-down', color='red', size=16, line=dict(width=2, color='black')), name='SAT Sinyali'))

    fig.update_layout(title='GELİŞTİRİLMİŞ KLASİK: EMA + ADX + StochRSI (5m)', yaxis_title='BTC/USDT Fiyatı', xaxis_title='Tarih / Saat (TSİ)', template='plotly_dark', xaxis_rangeslider_visible=False, height=800)
    fig.show()

if __name__ == "__main__":
    main()


"""

"""
import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten son 1000 mum çekiliyor (5 Dakikalık Periyot)...")
    exchange = ccxt.binance()
    
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=1000)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("10x KALDIRAÇLI (Gerçek Komisyonlu) Trend Avcısı Hesaplanıyor...")
    
    df['EMA_9'] = ta.ema(df['close'], length=9)
    df['EMA_21'] = ta.ema(df['close'], length=21)
    
    adx = ta.adx(df['high'], df['low'], df['close'], length=14)
    df['ADX'] = adx.iloc[:, 0]
    df['RSI'] = ta.rsi(df['close'], length=14)

    # ---------------------------------------------------------
    # 💥 RİSK YÖNETİMİ: 10X KALDIRAÇ MODU
    # ---------------------------------------------------------
    KALDIRAC = 10                
    STOP_LOSS_YUZDE = 0.008      # %0.8 Sabit Zarar Kes
    
    TRAILING_ACTIVATION = 0.008  # %0.8 Aktivasyon
    TRAILING_CALLBACK = 0.005    # %0.5 Takip
    # ---------------------------------------------------------
    
    # GERÇEK BİNANCE FUTURES KOMİSYONU (Taker/Piyasa Alıcı: %0.05)
    FEE_RATE = 0.0005        
    
    balance = 100.0         
    initial_balance = balance
    total_fee_paid = 0.0    # Borsaya ödediğimiz toplam komisyonu tutmak için

    buy_signals = []
    sell_signals = []
    exit_signals = []
    
    current_position = 0
    entry_price = 0
    highest_price = 0
    lowest_price = 0
    
    trade_count = 0
    winning_trades = 0
    losing_trades = 0

    for i in range(20, len(df)):
        if pd.isna(df['EMA_21'].iloc[i]) or pd.isna(df['ADX'].iloc[i]) or pd.isna(df['RSI'].iloc[i]):
            continue

        current_close = df['close'].iloc[i]
        current_high = df['high'].iloc[i]
        current_low = df['low'].iloc[i]
        timestamp = df['timestamp'].iloc[i]

        # ==================================
        # STOP PATLAMA / KAPANIŞ DURUMLARI
        # ==================================
        if current_position == 1: 
            fixed_sl_price = entry_price * (1 - STOP_LOSS_YUZDE)
            
            if highest_price >= entry_price * (1 + TRAILING_ACTIVATION):
                trailing_sl_price = highest_price * (1 - TRAILING_CALLBACK)
            else:
                trailing_sl_price = 0 
                
            trigger_price = max(fixed_sl_price, trailing_sl_price)
            
            if current_low <= trigger_price:
                # 1. Önce Kâr/Zararı Kasaya Ekle
                profit_pct = (trigger_price - entry_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                # 2. Kaldıraçlı Büyüklük Üzerinden ÇIKIŞ Komisyonunu Kes
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1
            else:
                highest_price = max(highest_price, current_high)

        elif current_position == -1: 
            fixed_sl_price = entry_price * (1 + STOP_LOSS_YUZDE)
            
            if lowest_price <= entry_price * (1 - TRAILING_ACTIVATION):
                trailing_sl_price = lowest_price * (1 + TRAILING_CALLBACK)
            else:
                trailing_sl_price = float('inf')
                
            trigger_price = min(fixed_sl_price, trailing_sl_price)
            
            if current_high >= trigger_price:
                profit_pct = (entry_price - trigger_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                # 2. Kaldıraçlı Büyüklük Üzerinden ÇIKIŞ Komisyonunu Kes
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1
            else:
                lowest_price = min(lowest_price, current_low)

        # ==================================
        # YENİ SİNYAL (GİRİŞ) DURUMLARI
        # ==================================
        recent_golden_cross = False
        recent_death_cross = False
        
        for j in range(0, 4):
            prev = i - j - 1
            curr = i - j
            if df['EMA_9'].iloc[prev] <= df['EMA_21'].iloc[prev] and df['EMA_9'].iloc[curr] > df['EMA_21'].iloc[curr]:
                recent_golden_cross = True
            if df['EMA_9'].iloc[prev] >= df['EMA_21'].iloc[prev] and df['EMA_9'].iloc[curr] < df['EMA_21'].iloc[curr]:
                recent_death_cross = True

        is_trend_strong = df['ADX'].iloc[i] > 25
        is_momentum_bullish = df['RSI'].iloc[i] > 50
        is_momentum_bearish = df['RSI'].iloc[i] < 50

        if recent_golden_cross and is_trend_strong and is_momentum_bullish:
            if current_position != 1:
                # Tersteysen önce çıkış yap
                if current_position == -1:
                    profit_pct = (entry_price - current_close) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni LONG Açılışı: Kaldıraçlı büyüklük üzerinden GİRİŞ Komisyonu Kes
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                highest_price = current_close
                current_position = 1
                buy_signals.append((timestamp, current_close))

        elif recent_death_cross and is_trend_strong and is_momentum_bearish:
            if current_position != -1:
                # Tersteysen önce çıkış yap
                if current_position == 1:
                    profit_pct = (current_close - entry_price) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni SHORT Açılışı: Kaldıraçlı büyüklük üzerinden GİRİŞ Komisyonu Kes
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                lowest_price = current_close
                current_position = -1
                sell_signals.append((timestamp, current_close))

    print("\n" + "="*45)
    print("🚀 10X KALDIRAÇLI GERÇEK PnL RAPORU 🚀")
    print("="*45)
    print(f"Toplam İşlem Sayısı : {trade_count}")
    print(f"Başarılı İşlemler   : {winning_trades}")
    print(f"Başarısız İşlemler  : {losing_trades}")
    if trade_count > 0:
        print(f"Kazanma Oranı (Win) : %{(winning_trades/trade_count)*100:.2f}")
    print("-" * 45)
    print(f"💰 Başlangıç Bakiye  : $100.00")
    print(f"💸 Ödenen Komisyon   : ${total_fee_paid:.2f} (Binance'in Kestiği)")
    print(f"💰 Final Bakiye      : ${balance:.2f} (Komisyonlar Düşülmüş)")
    print(f"📈 NET Kâr / Zarar   : %{((balance - initial_balance) / initial_balance) * 100:.2f}")
    print("="*45 + "\n")

    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'))
    if buy_signals:
        buy_dates, buy_prices = zip(*buy_signals)
        fig.add_trace(go.Scatter(x=buy_dates, y=buy_prices, mode='markers', marker=dict(symbol='triangle-up', color='lime', size=16, line=dict(width=2, color='black')), name='AL Sinyali'))
    if sell_signals:
        sell_dates, sell_prices = zip(*sell_signals)
        fig.add_trace(go.Scatter(x=sell_dates, y=sell_prices, mode='markers', marker=dict(symbol='triangle-down', color='red', size=16, line=dict(width=2, color='black')), name='SAT Sinyali'))
    if exit_signals:
        exit_dates, exit_prices = zip(*exit_signals)
        fig.add_trace(go.Scatter(x=exit_dates, y=exit_prices, mode='markers', marker=dict(symbol='x', color='yellow', size=12, line=dict(width=2, color='black')), name='ÇIKIŞ (Stop/Kâr Al)'))
    fig.update_layout(title='10X KALDIRAÇ (GERÇEK KOMİSYONLU)', yaxis_title='BTC/USDT', xaxis_title='Tarih / Saat (TSİ)', template='plotly_dark', xaxis_rangeslider_visible=False, height=800)
    fig.show()

if __name__ == "__main__":
    main()




"""

"""
import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

# Gereksiz uyarıları gizle
warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten veriler çekiliyor...")
    exchange = ccxt.binance()
    
    # 5 dakikalık periyotta 1000 mum çekiyoruz
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=1000)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("Strateji Hesaplanıyor (EMA + ADX + RSI | SABİT STOPLU)...")
    
    # İndikatörler
    df['EMA_9'] = ta.ema(df['close'], length=9)
    df['EMA_21'] = ta.ema(df['close'], length=21)
    adx = ta.adx(df['high'], df['low'], df['close'], length=14)
    df['ADX'] = adx.iloc[:, 0]
    df['RSI'] = ta.rsi(df['close'], length=14)

    # ---------------------------------------------------------
    # ⚙️ AYARLAR: 10X KALDIRAÇ VE SABİT STOP
    # ---------------------------------------------------------
    KALDIRAC = 10                
    STOP_LOSS_YUZDE = 0.01       # %1 Sabit Stop Loss
    FEE_RATE = 0.0005            # Binance Futures Komisyonu (%0.05)
    # ---------------------------------------------------------
    
    balance = 100.0              # Başlangıç parası
    initial_balance = balance
    total_fee_paid = 0.0

    buy_signals = []
    sell_signals = []
    exit_signals = []
    
    current_position = 0         # 0: Boşta, 1: Long, -1: Short
    entry_price = 0
    
    trade_count = 0
    winning_trades = 0
    losing_trades = 0

    for i in range(20, len(df)):
        if pd.isna(df['EMA_21'].iloc[i]) or pd.isna(df['ADX'].iloc[i]) or pd.isna(df['RSI'].iloc[i]):
            continue

        current_close = df['close'].iloc[i]
        current_high = df['high'].iloc[i]
        current_low = df['low'].iloc[i]
        timestamp = df['timestamp'].iloc[i]

        # ==================================
        # 1. AŞAMA: SABİT STOP KONTROLÜ
        # ==================================
        if current_position == 1: # Long Pozisyondayız
            trigger_price = entry_price * (1 - STOP_LOSS_YUZDE)
            
            if current_low <= trigger_price:
                # Stop Patladı
                profit_pct = (trigger_price - entry_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        elif current_position == -1: # Short Pozisyondayız
            trigger_price = entry_price * (1 + STOP_LOSS_YUZDE)
            
            if current_high >= trigger_price:
                # Stop Patladı
                profit_pct = (entry_price - trigger_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        # ==================================
        # 2. AŞAMA: SİNYAL VE GİRİŞ MANTIĞI
        # ==================================
        recent_golden_cross = (df['EMA_9'].iloc[i-1] <= df['EMA_21'].iloc[i-1] and df['EMA_9'].iloc[i] > df['EMA_21'].iloc[i])
        recent_death_cross = (df['EMA_9'].iloc[i-1] >= df['EMA_21'].iloc[i-1] and df['EMA_9'].iloc[i] < df['EMA_21'].iloc[i])

        is_trend_strong = df['ADX'].iloc[i] > 25
        is_momentum_bullish = df['RSI'].iloc[i] > 50
        is_momentum_bearish = df['RSI'].iloc[i] < 50

        # --- LONG GİRİŞ ---
        if recent_golden_cross and is_trend_strong and is_momentum_bullish:
            if current_position != 1:
                # Eğer Short'taysak kapat
                if current_position == -1:
                    profit_pct = (entry_price - current_close) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni Long Aç
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                entry_price = current_close
                current_position = 1
                buy_signals.append((timestamp, current_close))

        # --- SHORT GİRİŞ ---
        elif recent_death_cross and is_trend_strong and is_momentum_bearish:
            if current_position != -1:
                # Eğer Long'taysak kapat
                if current_position == 1:
                    profit_pct = (current_close - entry_price) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni Short Aç
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                entry_price = current_close
                current_position = -1
                sell_signals.append((timestamp, current_close))

    # SONUÇ RAPORU
    print("\n" + "="*45)
    print("📊 SABİT STOPLU BACKTEST RAPORU 📊")
    print("="*45)
    print(f"Toplam İşlem Sayısı : {trade_count}")
    print(f"Win/Loss Durumu     : {winning_trades} Başarılı / {losing_trades} Başarısız")
    if trade_count > 0:
        print(f"Kazanma Oranı       : %{(winning_trades/trade_count)*100:.2f}")
    print("-" * 45)
    print(f"💰 Başlangıç Bakiye  : $100.00")
    print(f"💸 Toplam Komisyon   : ${total_fee_paid:.2f}")
    print(f"💰 Final Bakiye      : ${balance:.2f}")
    print(f"📈 Net Kar / Zarar   : %{((balance - initial_balance) / initial_balance) * 100:.2f}")
    print("="*45 + "\n")

    # GRAFİK
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='BTC/USDT'))
    
    if buy_signals:
        bt, bp = zip(*buy_signals)
        fig.add_trace(go.Scatter(x=bt, y=bp, mode='markers', marker=dict(symbol='triangle-up', color='lime', size=14), name='AL (Long)'))
    if sell_signals:
        st, sp = zip(*sell_signals)
        fig.add_trace(go.Scatter(x=st, y=sp, mode='markers', marker=dict(symbol='triangle-down', color='red', size=14), name='SAT (Short)'))
    if exit_signals:
        et, ep = zip(*exit_signals)
        fig.add_trace(go.Scatter(x=et, y=ep, mode='markers', marker=dict(symbol='x', color='yellow', size=10), name='STOP ÇIKIŞ'))

    fig.update_layout(title='Sabit %1 Stoplu Strateji Testi', template='plotly_dark', xaxis_rangeslider_visible=False)
    fig.show()

if __name__ == "__main__":
    main()




"""







import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten son 1000 mum çekiliyor (5 Dakikalık Periyot)...")
    exchange = ccxt.binance()
    
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '5m', limit=1000)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("10x KALDIRAÇLI (SAR - %1 Sabit Stoplu) Strateji Hesaplanıyor...")
    
    df['EMA_9'] = ta.ema(df['close'], length=9)
    df['EMA_21'] = ta.ema(df['close'], length=21)
    
    adx = ta.adx(df['high'], df['low'], df['close'], length=14)
    df['ADX'] = adx.iloc[:, 0]
    df['RSI'] = ta.rsi(df['close'], length=14)

    # ---------------------------------------------------------
    # 💥 RİSK YÖNETİMİ: 10X KALDIRAÇ MODU
    # ---------------------------------------------------------
    KALDIRAC = 10                
    STOP_LOSS_YUZDE = 0.01       # %1 Sabit Zarar Kes (Güncellendi)
    # İzleyen Stop (Trailing) tamamen İPTAL edildi!
    # ---------------------------------------------------------
    
    # GERÇEK BİNANCE FUTURES KOMİSYONU (Taker/Piyasa Alıcı: %0.05)
    FEE_RATE = 0.0005        
    
    balance = 100.0         
    initial_balance = balance
    total_fee_paid = 0.0    

    buy_signals = []
    sell_signals = []
    exit_signals = []
    
    current_position = 0
    entry_price = 0
    
    trade_count = 0
    winning_trades = 0
    losing_trades = 0

    for i in range(20, len(df)):
        if pd.isna(df['EMA_21'].iloc[i]) or pd.isna(df['ADX'].iloc[i]) or pd.isna(df['RSI'].iloc[i]):
            continue

        current_close = df['close'].iloc[i]
        current_high = df['high'].iloc[i]
        current_low = df['low'].iloc[i]
        timestamp = df['timestamp'].iloc[i]

        # ==================================
        # 1. AŞAMA: %1 SABİT STOP KONTROLÜ (Felaket Önleyici)
        # ==================================
        if current_position == 1: 
            trigger_price = entry_price * (1 - STOP_LOSS_YUZDE)
            
            if current_low <= trigger_price:
                profit_pct = (trigger_price - entry_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        elif current_position == -1: 
            trigger_price = entry_price * (1 + STOP_LOSS_YUZDE)
            
            if current_high >= trigger_price:
                profit_pct = (entry_price - trigger_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        # ==================================
        # 2. AŞAMA: YENİ SİNYAL (Tersine Dönüş / SAR Beklentisi)
        # ==================================
        recent_golden_cross = False
        recent_death_cross = False
        
        for j in range(0, 4):
            prev = i - j - 1
            curr = i - j
            if df['EMA_9'].iloc[prev] <= df['EMA_21'].iloc[prev] and df['EMA_9'].iloc[curr] > df['EMA_21'].iloc[curr]:
                recent_golden_cross = True
            if df['EMA_9'].iloc[prev] >= df['EMA_21'].iloc[prev] and df['EMA_9'].iloc[curr] < df['EMA_21'].iloc[curr]:
                recent_death_cross = True

        is_trend_strong = df['ADX'].iloc[i] > 25
        is_momentum_bullish = df['RSI'].iloc[i] > 50
        is_momentum_bearish = df['RSI'].iloc[i] < 50

        # --- AL SİNYALİ GELDİ ---
        if recent_golden_cross and is_trend_strong and is_momentum_bullish:
            if current_position != 1:
                # Terste (Short'ta) isek, %1 Stop patlamadıysa zıt sinyal geldiği için kârı/zararı al ve çık
                if current_position == -1:
                    profit_pct = (entry_price - current_close) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni LONG Açılışı
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                current_position = 1
                buy_signals.append((timestamp, current_close))

        # --- SAT SİNYALİ GELDİ ---
        elif recent_death_cross and is_trend_strong and is_momentum_bearish:
            if current_position != -1:
                # Terste (Long'da) isek, %1 Stop patlamadıysa zıt sinyal geldiği için kârı/zararı al ve çık
                if current_position == 1:
                    profit_pct = (current_close - entry_price) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni SHORT Açılışı
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                current_position = -1
                sell_signals.append((timestamp, current_close))

    print("\n" + "="*45)
    print("🚀 SAR STRATEJİSİ PnL RAPORU (SADECE %1 STOP) 🚀")
    print("="*45)
    print(f"Toplam İşlem Sayısı : {trade_count}")
    print(f"Başarılı İşlemler   : {winning_trades}")
    print(f"Başarısız İşlemler  : {losing_trades}")
    if trade_count > 0:
        print(f"Kazanma Oranı (Win) : %{(winning_trades/trade_count)*100:.2f}")
    print("-" * 45)
    print(f"💰 Başlangıç Bakiye  : $100.00")
    print(f"💸 Ödenen Komisyon   : ${total_fee_paid:.2f} (Binance'in Kestiği)")
    print(f"💰 Final Bakiye      : ${balance:.2f} (Komisyonlar Düşülmüş)")
    print(f"📈 NET Kâr / Zarar   : %{((balance - initial_balance) / initial_balance) * 100:.2f}")
    print("="*45 + "\n")

    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'))
    if buy_signals:
        buy_dates, buy_prices = zip(*buy_signals)
        fig.add_trace(go.Scatter(x=buy_dates, y=buy_prices, mode='markers', marker=dict(symbol='triangle-up', color='lime', size=16, line=dict(width=2, color='black')), name='AL Sinyali'))
    if sell_signals:
        sell_dates, sell_prices = zip(*sell_signals)
        fig.add_trace(go.Scatter(x=sell_dates, y=sell_prices, mode='markers', marker=dict(symbol='triangle-down', color='red', size=16, line=dict(width=2, color='black')), name='SAT Sinyali'))
    if exit_signals:
        exit_dates, exit_prices = zip(*exit_signals)
        fig.add_trace(go.Scatter(x=exit_dates, y=exit_prices, mode='markers', marker=dict(symbol='x', color='yellow', size=12, line=dict(width=2, color='black')), name='ÇIKIŞ (Stop)'))
    
    fig.update_layout(title='SAR STRATEJİSİ: %1 STOP VE ZIT SİNYAL BEKLEMELİ (10X)', yaxis_title='BTC/USDT', xaxis_title='Tarih / Saat (TSİ)', template='plotly_dark', xaxis_rangeslider_visible=False, height=800)
    fig.show()

if __name__ == "__main__":
    main()







"""



import ccxt
import pandas as pd
import pandas_ta as ta
import plotly.graph_objects as go
import warnings

warnings.simplefilter(action='ignore', category=FutureWarning)

def main():
    print("Binance'ten son 1000 mum çekiliyor (1 DAKİKALIK Periyot)...")
    exchange = ccxt.binance()
    
    # DİKKAT: Artık 1 dakikalık (1m) mumlar çekiyoruz
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1m', limit=1000)
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms') + pd.Timedelta(hours=3)

    print("Seri Ateş Test Botu (EMA 3/7, %0.5 Stop) Hesaplanıyor...")
    
    # --- YENİ STRATEJİ: ÇOK HIZLI EMA'LAR ---
    df['EMA_3'] = ta.ema(df['close'], length=3)
    df['EMA_7'] = ta.ema(df['close'], length=7)

    # ---------------------------------------------------------
    # 💥 MİKRO RİSK YÖNETİMİ
    # ---------------------------------------------------------
    KALDIRAC = 5                
    STOP_LOSS_YUZDE = 0.005      # %0.5 Sabit Zarar Kes (Daracık Stop)
    FEE_RATE = 0.0005            # Komisyon oranı
    # ---------------------------------------------------------
    
    balance = 100.0         
    initial_balance = balance
    total_fee_paid = 0.0    

    buy_signals = []
    sell_signals = []
    exit_signals = []
    
    current_position = 0
    entry_price = 0
    
    trade_count = 0
    winning_trades = 0
    losing_trades = 0

    for i in range(10, len(df)):
        if pd.isna(df['EMA_7'].iloc[i]):
            continue

        current_close = df['close'].iloc[i]
        current_high = df['high'].iloc[i]
        current_low = df['low'].iloc[i]
        timestamp = df['timestamp'].iloc[i]

        # ==================================
        # 1. AŞAMA: %0.5 DAR STOP KONTROLÜ
        # ==================================
        if current_position == 1: 
            trigger_price = entry_price * (1 - STOP_LOSS_YUZDE)
            
            if current_low <= trigger_price:
                profit_pct = (trigger_price - entry_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        elif current_position == -1: 
            trigger_price = entry_price * (1 + STOP_LOSS_YUZDE)
            
            if current_high >= trigger_price:
                profit_pct = (entry_price - trigger_price) / entry_price
                balance = balance * (1 + (profit_pct * KALDIRAC))
                exit_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= exit_fee
                total_fee_paid += exit_fee
                
                exit_signals.append((timestamp, trigger_price))
                current_position = 0
                trade_count += 1
                if profit_pct > 0: winning_trades += 1
                else: losing_trades += 1

        # ==================================
        # 2. AŞAMA: EMA(3) VE EMA(7) KESİŞİMİ
        # ==================================
        prev = i - 1
        curr = i
        
        cross_up = df['EMA_3'].iloc[prev] <= df['EMA_7'].iloc[prev] and df['EMA_3'].iloc[curr] > df['EMA_7'].iloc[curr]
        cross_down = df['EMA_3'].iloc[prev] >= df['EMA_7'].iloc[prev] and df['EMA_3'].iloc[curr] < df['EMA_7'].iloc[curr]

        if cross_up:
            if current_position != 1:
                # Tersteysek kapat
                if current_position == -1:
                    profit_pct = (entry_price - current_close) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni AL
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                current_position = 1
                buy_signals.append((timestamp, current_close))

        elif cross_down:
            if current_position != -1:
                # Tersteysek kapat
                if current_position == 1:
                    profit_pct = (current_close - entry_price) / entry_price
                    balance = balance * (1 + (profit_pct * KALDIRAC))
                    exit_fee = (balance * KALDIRAC) * FEE_RATE
                    balance -= exit_fee
                    total_fee_paid += exit_fee
                    trade_count += 1
                    if profit_pct > 0: winning_trades += 1
                    else: losing_trades += 1
                
                # Yeni SAT
                entry_fee = (balance * KALDIRAC) * FEE_RATE
                balance -= entry_fee
                total_fee_paid += entry_fee
                
                entry_price = current_close
                current_position = -1
                sell_signals.append((timestamp, current_close))

    print("\n" + "="*45)
    print("🚀 SERİ ATEŞ TEST BOTU RAPORU (Son 16 Saat) 🚀")
    print("="*45)
    print(f"Toplam İşlem Sayısı : {trade_count}")
    print(f"Başarılı İşlemler   : {winning_trades}")
    print(f"Başarısız İşlemler  : {losing_trades}")
    if trade_count > 0:
        print(f"Kazanma Oranı (Win) : %{(winning_trades/trade_count)*100:.2f}")
    print("-" * 45)
    print(f"💰 Başlangıç Bakiye  : $100.00")
    print(f"💸 Ödenen Komisyon   : ${total_fee_paid:.2f} (Binance'in Kestiği)")
    print(f"💰 Final Bakiye      : ${balance:.2f} (Komisyonlar Düşülmüş)")
    print(f"📈 NET Kâr / Zarar   : %{((balance - initial_balance) / initial_balance) * 100:.2f}")
    print("="*45 + "\n")

    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df['timestamp'], open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Fiyat'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_3'], line=dict(color='blue', width=1.5), name='EMA 3'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['EMA_7'], line=dict(color='orange', width=1.5), name='EMA 7'))

    if buy_signals:
        buy_dates, buy_prices = zip(*buy_signals)
        fig.add_trace(go.Scatter(x=buy_dates, y=buy_prices, mode='markers', marker=dict(symbol='triangle-up', color='lime', size=12, line=dict(width=1, color='black')), name='AL Sinyali'))
    if sell_signals:
        sell_dates, sell_prices = zip(*sell_signals)
        fig.add_trace(go.Scatter(x=sell_dates, y=sell_prices, mode='markers', marker=dict(symbol='triangle-down', color='red', size=12, line=dict(width=1, color='black')), name='SAT Sinyali'))
    if exit_signals:
        exit_dates, exit_prices = zip(*exit_signals)
        fig.add_trace(go.Scatter(x=exit_dates, y=exit_prices, mode='markers', marker=dict(symbol='x', color='yellow', size=10, line=dict(width=1, color='black')), name='ÇIKIŞ (Stop)'))
    
    fig.update_layout(title='1 DAKİKALIK SERİ ATEŞ TESTİ (EMA 3/7, %0.5 STOP)', yaxis_title='BTC/USDT', xaxis_title='Tarih / Saat (TSİ)', template='plotly_dark', xaxis_rangeslider_visible=False, height=800)
    fig.show()

if __name__ == "__main__":
    main()
    
"""