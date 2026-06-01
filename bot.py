"""


import ccxt
import config  
import pandas as pd
import pandas_ta as ta 
import warnings
import time      
import datetime  
from datetime import UTC 
import traceback 

warnings.simplefilter(action='ignore', category=FutureWarning)

# --- RİSK VE STRATEJİ AYARLARI (PROFESYONEL SÜRÜM) ---
KALDIRAC = 5
ISLEM_MIKTARI_USDT = 35  # Binance 100 USDT (Kaldıraçlı Hacim) limitini geçmek için
SYMBOL_NATIVE = 'BTCUSDT'
SYMBOL_CCXT = 'BTC/USDT:USDT'    
 

STOP_LOSS_YUZDE = 0.01    # %1 Sabit Zararı Kes (Güvenlik Kalkanı)
CALLBACK_RATE = 1.2       # %1.2 İzleyen Stop (Trailing Stop) Esneme Payı
# -----------------------------------------------------

def get_sleep_seconds(timeframe_str='5m'):
    if 'm' in timeframe_str: minutes = int(timeframe_str.replace('m', ''))
    elif 'h' in timeframe_str: minutes = int(timeframe_str.replace('h', '')) * 60
    else: minutes = 5 
    now_utc = datetime.datetime.now(UTC) 
    next_run_minute = (now_utc.minute // minutes + 1) * minutes
    if next_run_minute >= 60:
        next_run_hour = now_utc.hour + 1
        next_run_minute = 0
        if next_run_hour >= 24:
            next_run_hour = 0
            now_utc = now_utc + datetime.timedelta(days=1)
        next_run_utc = now_utc.replace(hour=next_run_hour, minute=next_run_minute, second=0, microsecond=0).astimezone(UTC)
    else:
        next_run_utc = now_utc.replace(minute=next_run_minute, second=0, microsecond=0).astimezone(UTC)
        
    buffer_seconds = 3
    sleep_seconds = (next_run_utc - now_utc).total_seconds() + buffer_seconds
    next_run_display = next_run_utc + datetime.timedelta(seconds=buffer_seconds)

    if sleep_seconds < 0:
        sleep_seconds += (minutes * 60)
        next_run_display += datetime.timedelta(minutes=minutes) 
        
    return sleep_seconds, next_run_display

def check_strategy(exchange_instance):
    print("-------------------------------------------------")
    print(f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Strateji kontrol ediliyor...")
    
    timeframe = '5m'      
    limit = 100          
    short_ema_period = 9  
    long_ema_period = 21  
    adx_period = 14
    adx_threshold = 25    
    rsi_period = 14
    rsi_centerline = 50
    
    try:
        ohlcv = exchange_instance.fetch_ohlcv(SYMBOL_CCXT, timeframe, limit=limit)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        if df.empty or len(df) < long_ema_period:
            print("  Hata: Yeterli mum verisi çekilemedi.")
            return "TUT", 0

        ticker = exchange_instance.fetch_ticker(SYMBOL_CCXT)
        current_price = ticker['last']
        print(f"  BTC/USDT ANLIK FİYAT: {current_price:.2f} USDT")
        
        df['EMA_short'] = ta.ema(df['close'], length=short_ema_period)
        df['EMA_long'] = ta.ema(df['close'], length=long_ema_period)
        adx_data = ta.adx(df['high'], df['low'], df['close'], length=adx_period)
        
        if adx_data is not None and not adx_data.empty:
             df['ADX'] = adx_data[f'ADX_{adx_period}']
        else:
             df['ADX'] = 0 
             
        df['RSI'] = ta.rsi(df['close'], length=rsi_period)
        last_row = df.iloc[-2] 
        print(f"  En son kapanan mum ({last_row['timestamp']}): EMA_9={last_row['EMA_short']:.2f}, EMA_21={last_row['EMA_long']:.2f}, ADX={last_row['ADX']:.2f}, RSI={last_row['RSI']:.2f}")

        recent_golden_cross = False
        recent_death_cross = False
        
        for i in range(2, 6): 
            if df.iloc[-i-1]['EMA_short'] < df.iloc[-i-1]['EMA_long'] and df.iloc[-i]['EMA_short'] > df.iloc[-i]['EMA_long']:
                recent_golden_cross = True
                print(f"  * Bilgi: Son 20 dk içinde Golden Cross (Yükseliş) yakalandı.")
                break
            
        for i in range(2, 6):
            if df.iloc[-i-1]['EMA_short'] > df.iloc[-i-1]['EMA_long'] and df.iloc[-i]['EMA_short'] < df.iloc[-i]['EMA_long']:
                recent_death_cross = True
                print(f"  * Bilgi: Son 20 dk içinde Death Cross (Düşüş) yakalandı.")
                break

        is_trend_strong = last_row['ADX'] > adx_threshold
        is_momentum_bullish = last_row['RSI'] > rsi_centerline
        is_momentum_bearish = last_row['RSI'] < rsi_centerline

        if recent_golden_cross and is_trend_strong and is_momentum_bullish:
            print("#################### SİNYAL: AL (Long Pozisyon Aç) ####################")
            return "AL", current_price
            
        elif recent_death_cross and is_trend_strong and is_momentum_bearish:
            print("#################### SİNYAL: SAT (Short Pozisyon Aç) ####################")
            return "SAT", current_price
        
        else:
            print("  SİNYAL: TUT (Şartlar tam olgunlaşmadı, pusuya devam)")
            return "TUT", current_price

    except Exception as e:
        print(f"  HATA: Strateji kontrolü: {e}")
        return "TUT", 0

def main():
    print("Bot başlatılıyor... (GERÇEK MOD - ÇİFT YÖNLÜ ÇALIŞMA)")
    print("Zaman aralığı: 5 Dakika (Scalping) | Strateji: EMA(9,21) + ADX + RSI")
    print(f"Risk Ayarları: {ISLEM_MIKTARI_USDT} USDT, {KALDIRAC}x Kaldıraç, %{STOP_LOSS_YUZDE*100} Stop-Loss, %{CALLBACK_RATE} İzleyen Stop (Trailing)")
    
    global exchange 
    try:
        api_key = config.API_KEY
        api_secret = config.API_SECRET
        exchange = ccxt.binanceusdm({
            'apiKey': api_key, 'secret': api_secret, 'enableRateLimit': True, 
            'options': {'adjustForTimeDifference': True}
        })
        exchange.load_markets() 
        balance = exchange.fetch_balance()
        usdt_balance = balance.get('total', {}).get('USDT', 0)
        print(f"Toplam USDT Bakiyeniz: {usdt_balance:.2f} USDT")
        try: exchange.set_leverage(KALDIRAC, SYMBOL_CCXT)
        except: pass
        try: exchange.set_position_mode(hedged=False, symbol=SYMBOL_NATIVE)
        except: pass
        print("\nBot ana döngüye giriyor...")

    except Exception as e:
        print(f"Kritik hata: {e}")
        return

    while True:
        try:
            print("=================================================")
            positions = exchange.fetch_positions([SYMBOL_CCXT])
            my_position = next((p for p in positions if p['symbol'] == SYMBOL_CCXT), None)
            
            in_position = False
            position_size_contracts = 0.0
            current_side = None
            
            if my_position and float(my_position.get('contracts', 0)) > 0:
                in_position = True
                position_size_contracts = float(my_position['contracts'])
                current_side = my_position.get('side', '').lower()
                if not current_side and 'info' in my_position:
                    amt = float(my_position['info'].get('positionAmt', 0))
                    current_side = 'long' if amt > 0 else 'short'
                    
                print(f"DURUM: Pozisyonda ({current_side.upper()}). Büyüklük: {position_size_contracts} BTC")
            else:
                print("DURUM: Pozisyonda Değil.")

            current_signal, current_price = check_strategy(exchange)
            if current_price == 0: continue 

            amount_btc = (ISLEM_MIKTARI_USDT * KALDIRAC) / current_price
            amount_btc = exchange.amount_to_precision(SYMBOL_CCXT, amount_btc)

            if current_signal == "AL":
                if in_position and current_side == 'long':
                    print("  AKSİYON: Zaten Long pozisyondayız, pozisyon korunuyor.")
                else:
                    print("  -> Açık emirler (SL/Trailing) iptal ediliyor...")
                    try: exchange.cancel_all_orders(SYMBOL_CCXT)
                    except: pass

                    if in_position and current_side == 'short':
                        print(f"  -> Mevcut SHORT pozisyon kapatılıyor...")
                        exchange.create_market_buy_order(SYMBOL_CCXT, position_size_contracts, {'reduceOnly': True})
                        time.sleep(1) 
                    
                    print(f"  -> Piyasa LONG (Alış) emri gönderiliyor: {amount_btc} BTC")
                    order_entry = exchange.create_market_buy_order(SYMBOL_CCXT, amount_btc)
                    
                    entry_price = order_entry.get('price', current_price) or current_price 
                    
                    # 1. Sabit Zararı Kes (Stop-Loss)
                    stop_loss_price = exchange.price_to_precision(SYMBOL_CCXT, entry_price * (1 - STOP_LOSS_YUZDE))
                    exchange.create_order(SYMBOL_CCXT, 'STOP_MARKET', 'sell', amount_btc, price=None, params={'stopPrice': stop_loss_price, 'reduceOnly': True})
                    
                    # 2. İZLEYEN STOP (Trailing Stop)
                    exchange.create_order(SYMBOL_CCXT, 'TRAILING_STOP_MARKET', 'sell', amount_btc, price=None, params={'callbackRate': CALLBACK_RATE, 'reduceOnly': True})
                    
                    print(f"  -> LONG için Sabit SL: {stop_loss_price} ve %{CALLBACK_RATE} İzleyen Stop (Trailing) ayarlandı.")

            elif current_signal == "SAT":
                if in_position and current_side == 'short':
                    print("  AKSİYON: Zaten Short pozisyondayız, pozisyon korunuyor.")
                else:
                    print("  -> Açık emirler (SL/Trailing) iptal ediliyor...")
                    try: exchange.cancel_all_orders(SYMBOL_CCXT)
                    except: pass

                    if in_position and current_side == 'long':
                        print(f"  -> Mevcut LONG pozisyon kapatılıyor...")
                        exchange.create_market_sell_order(SYMBOL_CCXT, position_size_contracts, {'reduceOnly': True})
                        time.sleep(1)
                    
                    print(f"  -> Piyasa SHORT (Satış) emri gönderiliyor: {amount_btc} BTC")
                    order_entry = exchange.create_market_sell_order(SYMBOL_CCXT, amount_btc)
                    
                    entry_price = order_entry.get('price', current_price) or current_price 
                    
                    # 1. Sabit Zararı Kes (Stop-Loss)
                    stop_loss_price = exchange.price_to_precision(SYMBOL_CCXT, entry_price * (1 + STOP_LOSS_YUZDE))
                    exchange.create_order(SYMBOL_CCXT, 'STOP_MARKET', 'buy', amount_btc, price=None, params={'stopPrice': stop_loss_price, 'reduceOnly': True})
                    
                    # 2. İZLEYEN STOP (Trailing Stop)
                    exchange.create_order(SYMBOL_CCXT, 'TRAILING_STOP_MARKET', 'buy', amount_btc, price=None, params={'callbackRate': CALLBACK_RATE, 'reduceOnly': True})
                    
                    print(f"  -> SHORT için Sabit SL: {stop_loss_price} ve %{CALLBACK_RATE} İzleyen Stop (Trailing) ayarlandı.")

            else:
                print(f"  AKSİYON: Yok.")
            
            timeframe_to_use = '5m' 
            sleep_time, next_run = get_sleep_seconds(timeframe_to_use)
            print(f"  UYKU MODU: {int(sleep_time)} saniye. Sonraki: {next_run.strftime('%Y-%m-%d %H:%M:%S')}")
            time.sleep(sleep_time)
 
        except ccxt.NetworkError as e:
            time.sleep(60)
        except KeyboardInterrupt:
            print("\nDurduruldu.")
            break
        except Exception as e:
            print(f"BEKLENMEDİK HATA: {e}")
            traceback.print_exc()
            time.sleep(60)

if __name__ == "__main__":
    main()

"""

import ccxt
import config  
import pandas as pd
import pandas_ta as ta 
import warnings
import time      
import datetime  
from datetime import UTC 

warnings.simplefilter(action='ignore', category=FutureWarning)

# --- MİKRO TEST AYARLARI (CANLI PİYASA) ---
KALDIRAC = 15
ISLEM_MIKTARI_USDT = 10  # SADECE 10 DOLARLIK RİSK!
SYMBOL_NATIVE = 'BTCUSDT'
SYMBOL_CCXT = 'BTC/USDT:USDT'    
STOP_LOSS_YUZDE = 0.005  # %0.5 Daracık Stop (Maksimum zarar ~25 Cent)
# ------------------------------------------

def check_test_strategy(exchange_instance):
    print(f"\n{datetime.datetime.now().strftime('%H:%M:%S')} - 1 Dakikalık Test Sinyali Aranıyor...")
    
    try:
        ohlcv = exchange_instance.fetch_ohlcv(SYMBOL_CCXT, '1m', limit=50)
        df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        current_price = exchange_instance.fetch_ticker(SYMBOL_CCXT)['last']
        
        df['EMA_3'] = ta.ema(df['close'], length=3)
        df['EMA_7'] = ta.ema(df['close'], length=7)
        
        prev = -3
        curr = -2
        
        if df['EMA_3'].iloc[prev] <= df['EMA_7'].iloc[prev] and df['EMA_3'].iloc[curr] > df['EMA_7'].iloc[curr]:
            print("🚀 HIZLI SİNYAL: AL (LONG)")
            return "AL", current_price
            
        elif df['EMA_3'].iloc[prev] >= df['EMA_7'].iloc[prev] and df['EMA_3'].iloc[curr] < df['EMA_7'].iloc[curr]:
            print("🩸 HIZLI SİNYAL: SAT (SHORT)")
            return "SAT", current_price
            
        else:
            print("⏳ Sinyal bekleniyor...")
            return "TUT", current_price

    except Exception as e:
        print(f"Hata: {e}")
        return "TUT", 0

def main():
    print("TEST BOTU BAŞLATILIYOR... (GERÇEK BİNANCE BAĞLANTISI)")
    print("DİKKAT: Bu bot sadece API'nin çalışıp çalışmadığını test etmek için çok sık işlem açar!\n")
    
    try:
        exchange = ccxt.binanceusdm({
            'apiKey': config.API_KEY, 
            'secret': config.API_SECRET, 
            'enableRateLimit': True, 
            'options': {'adjustForTimeDifference': True}
        })
        
        balance = exchange.fetch_balance()
        usdt_balance = balance.get('total', {}).get('USDT', 0)
        print(f"💰 Vadeli İşlemler Cüzdan Bakiyesi: {usdt_balance:.2f} USDT")
        
        if usdt_balance < ISLEM_MIKTARI_USDT:
            print(f"⚠️ HATA: Cüzdanda en az {ISLEM_MIKTARI_USDT} USDT olmalı!")
            return

        # KALDIRAÇ AYARI
        exchange.set_leverage(KALDIRAC, SYMBOL_CCXT)
        
        # 🛡️ YENİ EKLENEN İZOLE (ISOLATED) MARJİN KORUMASI 🛡️
        try:
            exchange.set_margin_mode('isolated', SYMBOL_CCXT)
            print("🔒 Marjin Modu: ISOLATED (İzole) olarak ayarlandı!")
        except Exception as e:
            # Binance bazen "Zaten izole moddasın" diye uyarı verir, bunu atlıyoruz
            pass

        try: exchange.set_position_mode(hedged=False, symbol=SYMBOL_NATIVE)
        except: pass

    except Exception as e:
        print(f"Borsaya bağlanılamadı. API anahtarlarını kontrol et: {e}")
        return

    while True:
        try:
            positions = exchange.fetch_positions([SYMBOL_CCXT])
            my_position = next((p for p in positions if p['symbol'] == SYMBOL_CCXT), None)
            
            in_position = False
            current_side = None
            position_size_contracts = 0.0
            
            if my_position and float(my_position.get('contracts', 0)) > 0:
                in_position = True
                position_size_contracts = float(my_position['contracts'])
                current_side = my_position.get('side', '').lower()
                print(f"[{current_side.upper()} POZİSYONUNDAYIZ] - Büyüklük: {position_size_contracts} BTC")

            current_signal, current_price = check_test_strategy(exchange)
            if current_price == 0: continue 

            amount_btc = (ISLEM_MIKTARI_USDT * KALDIRAC) / current_price
            amount_btc = exchange.amount_to_precision(SYMBOL_CCXT, amount_btc)

            if current_signal == "AL":
                if not (in_position and current_side == 'long'):
                    print("🔄 Eski emirler temizleniyor...")
                    try: exchange.cancel_all_orders(SYMBOL_CCXT)
                    except: pass

                    if in_position and current_side == 'short':
                        print("❌ Mevcut SHORT kapatılıyor...")
                        exchange.create_market_buy_order(SYMBOL_CCXT, position_size_contracts, {'reduceOnly': True})
                        time.sleep(1) 
                    
                    print(f"🟢 CANLI PİYASAYA LONG EMRİ GİDİYOR! ({amount_btc} BTC)")
                    order = exchange.create_market_buy_order(SYMBOL_CCXT, amount_btc)
                    
                    entry_price = order.get('price', current_price) or current_price 
                    stop_loss_price = exchange.price_to_precision(SYMBOL_CCXT, entry_price * (1 - STOP_LOSS_YUZDE))
                    exchange.create_order(SYMBOL_CCXT, 'stop_market', 'sell', amount_btc, None, {'stopPrice': stop_loss_price, 'reduceOnly': True})
                    print(f"🛡️ LONG için %0.5 Güvenlik Stop'u konuldu: {stop_loss_price}")

            elif current_signal == "SAT":
                if not (in_position and current_side == 'short'):
                    print("🔄 Eski emirler temizleniyor...")
                    try: exchange.cancel_all_orders(SYMBOL_CCXT)
                    except: pass

                    if in_position and current_side == 'long':
                        print("❌ Mevcut LONG kapatılıyor...")
                        exchange.create_market_sell_order(SYMBOL_CCXT, position_size_contracts, {'reduceOnly': True})
                        time.sleep(1)
                    
                    print(f"🔴 CANLI PİYASAYA SHORT EMRİ GİDİYOR! ({amount_btc} BTC)")
                    order = exchange.create_market_sell_order(SYMBOL_CCXT, amount_btc)
                    
                    entry_price = order.get('price', current_price) or current_price 
                    stop_loss_price = exchange.price_to_precision(SYMBOL_CCXT, entry_price * (1 + STOP_LOSS_YUZDE))
                    exchange.create_order(SYMBOL_CCXT, 'stop_market', 'buy', amount_btc, None, {'stopPrice': stop_loss_price, 'reduceOnly': True})
                    print(f"🛡️ SHORT için %0.5 Güvenlik Stop'u konuldu: {stop_loss_price}")

            time.sleep(20)
 
        except Exception as e:
            print(f"DÖNGÜ HATASI: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()