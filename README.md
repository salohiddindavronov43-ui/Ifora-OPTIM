# 🏬 IFORA MARKET - Telegram Bot

Premium kiyim-kechak do'koni uchun Telegram bot.

---

## 🚀 O'rnatish va Ishga Tushirish

### 1. Talablar
- Python 3.10+ o'rnatilgan bo'lishi kerak
- Telegram Bot Token (@BotFather dan)

### 2. Fayllarni yuklab oling
```bash
# Bot fayllarini bir joyga qo'ying
cd ifora_bot
```

### 3. Virtual muhit yarating
```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 4. Kerakli paketlarni o'rnating
```bash
pip install -r requirements.txt
```

### 5. .env fayl yarating
```bash
cp .env.example .env
```
Keyin `.env` faylni oching va `BOT_TOKEN` ga o'z tokeningizni kiriting.

### 6. Bot tokenini olish
1. Telegramda @BotFather ga yozing
2. `/newbot` buyrug'ini yuboring
3. Bot nomini kiriting: `IFORA MARKET`
4. Bot usernameni kiriting (masalan: `iforamarket_bot`)
5. Token nusxalab `.env` faylga joylashtiring

### 7. Botni ishga tushiring
```bash
python bot.py
```

---

## 👑 Admin Panel

Bot ishga tushgandan keyin Telegram da `/admin` yozing.

**Admin ID:** `8533821739` - bu ID avtomatik admin bo'ladi.

### Admin imkoniyatlari:
| Buyruq | Tavsif |
|--------|--------|
| 📦 Mahsulot qo'shish | Yangi kiyim qo'shish |
| ✏️ Mahsulotni o'zgartirish | Mavjud kiyimni tahrirlash |
| 🗑 Mahsulotni o'chirish | Kiyimni o'chirish |
| 📢 Hammaga xabar | Barcha userlarga xabar |
| 📡 Kanalga yuborish | Kanalga mahsulot post |
| 📝 Maxsus xabar | Kanalga ixtiyoriy xabar |
| 👮 Admin berish | Boshqaga admin berish |
| 📊 Statistika | Bot statistikasi |
| 🎁 Aksiya qo'shish | Mahsulotga chegirma |
| 🔥 Trendga chiqarish | Mahsulotni trendga |

---

## 🤖 AI Imkoniyatlari

Bot Anthropic Claude AI dan foydalanadi:
- ✅ Kiyim nomini tekshirish (noto'g'ri nomlar blokllanadi)
- 🎯 Mahsulot tavsiyalari (user ko'rgan narsalarga qarab)
- 🔍 Aqlli qidiruv
- 📝 Avtomatik mahsulot tavsifi

---

## 📂 Fayl Tuzilishi

```
ifora_bot/
├── bot.py           # Asosiy bot fayli
├── database.py      # SQLite database
├── ai_service.py    # AI xizmati
├── config.py        # Sozlamalar
├── requirements.txt # Paketlar
├── .env.example     # Environment misol
└── README.md        # Shu fayl
```

---

## 🔧 Server da Ishga Tushirish (24/7)

### systemd xizmati yaratish (Linux):
```bash
sudo nano /etc/systemd/system/ifora_bot.service
```

Quyidagini yozing:
```ini
[Unit]
Description=IFORA MARKET Telegram Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/ifora_bot
ExecStart=/path/to/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable ifora_bot
sudo systemctl start ifora_bot
sudo systemctl status ifora_bot
```

---

## 📞 Murojat

**Tel:** +998 87 848-98-68  
**Telegram:** @salokhiddindev  
**Kanal:** @iforaoptim

---

*IFORA MARKET © 2025 — Urgut, Samarqand viloyati*
