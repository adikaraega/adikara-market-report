# config.py
import os

# Railway otomatis inject environment variables
# Jadi kita langsung baca dari os.environ
BOT_TOKEN = os.environ.get("BOT_TOKEN")