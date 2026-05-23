"""
Configuration for IFORA MARKET bot
"""
import os


class Config:
    # Bot token - .env fayldan yoki to'g'ridan-to'g'ri kiriting
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8883144652:AAF5Ns-2I0N5enkjEPzIhgZCZtKfPYGmPqE")
    
    # Main admin Telegram ID
    ADMIN_ID: int = int(os.getenv("ADMIN_ID", "8533821739"))
    
    # Channel username (@ belgisisiz)
    CHANNEL_USERNAME: str = os.getenv("CHANNEL_USERNAME", "iforaoptim")
    
    # Contact info
    CONTACT_USERNAME: str = "salokhiddindev"
    CONTACT_PHONE: str = "+998878489868"
    
    # Store info
    STORE_NAME: str = "IFORA MARKET"
    STORE_ADDRESS: str = "Urgut g'o's qishlog'i, Oqil bobo market 1-filiali yonida"
    STORE_LAT: float = 39.4051
    STORE_LON: float = 66.8274
    
    # Database
    DB_PATH: str = "ifora_market.db"
