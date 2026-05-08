# main.py
import telebot
import time
import signal
import sys
from datetime import datetime
from market_checker import MarketAnalyzer
from config import BOT_TOKEN
import warnings
warnings.filterwarnings('ignore')

bot = telebot.TeleBot(BOT_TOKEN)
analyzer = MarketAnalyzer()

def format_report(result):
    """Format simple dan padat"""
    report = "📊 *MARKET REPORT*\n"
    report += f"📅 {datetime.now().strftime('%d/%m/%Y %H:%M')} WIB\n\n"
    
    for alert in result['alerts']:
        report += f"{alert}\n"
    
    return report

def signal_handler(sig, frame):
    """Handle Ctrl+C"""
    print('\n🛑 Mematikan bot...')
    bot.stop_polling()
    sys.exit(0)

# ========== COMMANDS ==========

@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = """
🤖 *Market Report Alert Bot*

📋 *Command:*
/marketreport - Cek kondisi market

⚠️ Bukan saran keuangan!
    """
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

@bot.message_handler(commands=['marketreport'])
def send_market_report(message):
    """Command /marketreport"""
    processing_msg = bot.reply_to(
        message, 
        "🔍 Menganalisa market...\n_Mohon tunggu ~30 detik_",
        parse_mode='Markdown'
    )
    
    try:
        result = analyzer.check_market_conditions()
        report = format_report(result)
        
        bot.delete_message(message.chat.id, processing_msg.message_id)
        bot.send_message(message.chat.id, report, parse_mode='Markdown')
        
    except Exception as e:
        try:
            bot.delete_message(message.chat.id, processing_msg.message_id)
        except:
            pass
        bot.send_message(message.chat.id, f"❌ Error: {str(e)[:200]}")

@bot.message_handler(commands=['help'])
def send_help(message):
    help_text = """
📚 *BANTUAN*

🎯 /marketreport - Cek kondisi market

📊 Indikator:
• Fear & Greed Index
• BTC Trend 4H
• BTC Dominance
• Market Cap Change

🛑 Aturan:
• BTC dump → JANGAN trade
• BTC sideways → Boleh screening
• BTC naik → Ikuti momentum

⚠️ Bukan saran keuangan!
    """
    bot.reply_to(message, help_text, parse_mode='Markdown')

# ========== MAIN ==========

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=" * 40)
    print("🤖 MARKET REPORT ALERT BOT")
    print("=" * 40)
    print("📋 Command: /marketreport")
    print()
    
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN tidak ditemukan!")
        print("Pastikan sudah di-set di Railway Environment Variables")
    else:
        print("✅ BOT_TOKEN ditemukan")
    
    print("🧹 Membersihkan session...")
    try:
        bot.remove_webhook()
        print("✅ Session bersih!")
    except:
        pass
    
    print("✅ Bot siap!")
    print()
    
    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=30, skip_pending=True)
        except KeyboardInterrupt:
            print("\n🛑 Bot dihentikan")
            break
        except Exception as e:
            print(f"⚠️ Error: {e}")
            time.sleep(5)
            try:
                bot.remove_webhook()
            except:
                pass