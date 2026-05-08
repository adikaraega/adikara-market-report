# market_checker.py
import ccxt
import pandas as pd
import ta
import requests
from datetime import datetime
from fear_and_greed import FearAndGreedIndex
import warnings
warnings.filterwarnings('ignore')

class MarketAnalyzer:
    def __init__(self):
        # Inisialisasi exchange
        try:
            self.exchange = ccxt.kraken({'enableRateLimit': True})
            print("✅ Menggunakan Kraken")
        except:
            self.exchange = ccxt.bybit({'enableRateLimit': True})
            print("✅ Menggunakan Bybit")
        
        self.exchange.timeout = 30000
        self.coingecko_url = "https://api.coingecko.com/api/v3"
        
    def get_fear_greed_index(self):
        """Ambil Fear & Greed Index"""
        try:
            fng = FearAndGreedIndex()
            value = fng.get_current_value()
            classification = fng.get_current_classification()
            return {'value': value, 'classification': classification}
        except Exception as e:
            print(f"Error FnG: {e}")
            return None
    
    def get_btc_4h_data(self):
        """Ambil data OHLC Bitcoin 4H"""
        try:
            exchanges = [
                self.exchange,
                ccxt.bybit({'enableRateLimit': True}),
            ]
            
            ohlcv = None
            for ex in exchanges:
                try:
                    ohlcv = ex.fetch_ohlcv('BTC/USDT', timeframe='4h', limit=100)
                    if ohlcv and len(ohlcv) > 0:
                        print(f"✅ Data BTC dari {ex.name}")
                        break
                except:
                    continue
            
            if not ohlcv:
                return None
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            return df
            
        except Exception as e:
            print(f"Error BTC data: {e}")
            return None
    
    def analyze_btc_trend_4h(self, df):
        """Analisa trend BTC 4H"""
        if df is None or len(df) < 20:
            return "data_tidak_cukup"
        
        try:
            df['EMA20'] = ta.trend.ema_indicator(df['close'], window=20)
            df['EMA50'] = ta.trend.ema_indicator(df['close'], window=50)
            
            if len(df) >= 7:
                price_change = ((df['close'].iloc[-1] - df['close'].iloc[-7]) / df['close'].iloc[-7]) * 100
            else:
                price_change = 0
            
            df['range'] = ((df['high'] - df['low']) / df['low']) * 100
            avg_vol = df['range'].tail(10).mean()
            
            price = df['close'].iloc[-1]
            ema20 = df['EMA20'].iloc[-1]
            ema50 = df['EMA50'].iloc[-1]
            
            if price_change < -5 and price < ema50:
                return "dump_tajam"
            elif abs(price_change) < 2 and avg_vol < 3:
                return "sideways"
            elif price_change > 3 and price > ema20 and ema20 > ema50:
                return "naik_kuat"
            elif price_change > 0 and price > ema50:
                return "naik_biasa"
            elif price_change < 0 and price < ema50:
                return "turun_biasa"
            else:
                return "sideways"
                
        except Exception as e:
            print(f"Error analisa: {e}")
            return "error_analisa"
    
    def get_global_data(self):
        """Ambil data global dari CoinGecko"""
        try:
            response = requests.get(f"{self.coingecko_url}/global", timeout=15)
            data = response.json()['data']
            
            return {
                'btc_dominance': data['market_cap_percentage']['btc'],
                'total_market_cap': data['total_market_cap']['usd'],
                'total_volume': data['total_volume']['usd'],
                'market_cap_change': data.get('market_cap_change_percentage_24h_usd', 0)
            }
        except Exception as e:
            print(f"Error CoinGecko: {e}")
            return None
    
    def check_market_conditions(self):
        """Cek kondisi market - format simpel"""
        alerts = []
        
        # 1. Fear & Greed
        print("[1/3] Fear & Greed...")
        fng_data = self.get_fear_greed_index()
        fg_value = fng_data['value'] if fng_data else None
        
        if fng_data:
            if fg_value < 25:
                alerts.append(f"😱 Fear: {fg_value} | EXTREME FEAR ✅")
            elif fg_value > 75:
                alerts.append(f"😱 Fear: {fg_value} | EXTREME GREED ⚠️")
            else:
                alerts.append(f"😱 Fear: {fg_value} | {fng_data['classification']}")
        else:
            alerts.append("😱 Fear: Error ❌")
        
        # 2. BTC Trend
        print("[2/3] BTC Trend...")
        df = self.get_btc_4h_data()
        btc_trend = self.analyze_btc_trend_4h(df)
        
        trend_map = {
            "dump_tajam": "🩸 DUMP TAJAM",
            "sideways": "↔️ SIDEWAYS",
            "naik_kuat": "🚀 NAIK KUAT",
            "naik_biasa": "📈 NAIK",
            "turun_biasa": "📉 TURUN",
        }
        alerts.append(f"BTC 4H: {trend_map.get(btc_trend, '❓ ERROR')}")
        
        # 3. Global Data
        print("[3/3] Global Market...")
        global_data = self.get_global_data()
        
        if global_data:
            btc_dom = global_data['btc_dominance']
            change = global_data['market_cap_change']
            
            # BTC Dominance
            if btc_dom > 55:
                alerts.append(f"BTC.D: {btc_dom:.1f}% 🔺 | Altcoin lemah")
                dom_trend = "up"
            elif btc_dom < 45:
                alerts.append(f"BTC.D: {btc_dom:.1f}% 🔻 | Altseason potencial")
                dom_trend = "down"
            else:
                alerts.append(f"BTC.D: {btc_dom:.1f}% ➖ | Stabil")
                dom_trend = "stable"
            
            # Market Cap Change
            if change > 2:
                alerts.append(f"Mkt Cap: {change:+.1f}% 📈 | Risk-ON")
                usdt_trend = "down"
            elif change < -2:
                alerts.append(f"Mkt Cap: {change:+.1f}% 📉 | Risk-OFF")
                usdt_trend = "up"
            else:
                alerts.append(f"Mkt Cap: {change:+.1f}% ➖ | Netral")
                usdt_trend = "stable"
        else:
            alerts.append("Global Data: Error ❌")
            dom_trend = "data_tidak_tersedia"
            usdt_trend = "data_tidak_tersedia"
        
        # Kesimpulan
        alerts.append("")
        
        trade_altcoin = True
        if btc_trend == "dump_tajam":
            alerts.append("⛔ JANGAN TRADE ALTCOIN!")
            trade_altcoin = False
        elif btc_trend == "sideways":
            alerts.append("✅ BOLEH screening altcoin")
        elif btc_trend in ["naik_kuat", "naik_biasa"]:
            alerts.append("✅ Ikuti momentum BTC")
        elif btc_trend == "turun_biasa":
            alerts.append("⚠️ Hati-hati, screening ketat")
        else:
            alerts.append("⚠️ Tunda trading dulu")
            trade_altcoin = False
        
        alerts.append("⚠️ _Bukan saran keuangan_")
        
        return {
            'alerts': alerts,
            'trade_altcoin': trade_altcoin,
            'btc_trend': btc_trend,
            'fear_greed': fng_data,
            'btc_dominance': dom_trend,
            'usdt_dominance': usdt_trend
        }