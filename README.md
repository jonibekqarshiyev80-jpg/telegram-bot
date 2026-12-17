# Fanlar bo'yicha Telegram test bot

Bot foydalanuvchiga fan tanlash, variantlardan javob berish va yakuniy natijani ko'rish imkonini beradi. Namunada matematika, ona tili va tarix fanlari bor.

## Ishga tushirish

1. Telegram'da [@BotFather](https://t.me/BotFather) orqali bot yarating va token oling.
2. `.env.example` faylidan nusxa olib `.env` nomi bilan saqlang. `BOT_TOKEN` qiymatiga o'z tokeningizni yozing.
3. Terminalda loyiha papkasida quyidagilarni bajaring:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python bot.py
   ```

## Savollarni o'zgartirish

`questions.json` faylida fan nomlarini va savollarni tahrirlang. Har savolda `question`, `options` va `answer` bo'lishi kerak. `answer` — to'g'ri javobning `options` ichidagi 0 dan boshlanadigan tartib raqami.
# telegram-bot
