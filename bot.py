import asyncio
import logging
import json
import re
import os
from aiogram import Bot, Dispatcher, types
from aiogram.types import ReactionTypeEmoji
from aiogram.client.session.aiohttp import AiohttpSession # Session management ke liye

logging.basicConfig(level=logging.INFO)

# --- CONFIG ---
JSON_FILE = "bot_api.json"
REACTION_EMOJI = "❤️"
ADMIN_ID = 8138834246

def load_tokens():
    if not os.path.exists(JSON_FILE):
        return []
    with open(JSON_FILE, "r") as f:
        data = json.load(f)
        return data.get("tokens", [])

async def process_bot_task(token, index, chat_id, message_id):
    # Hum yahan custom session use karenge taaki 'paid' reaction error bypass ho jaye
    bot = Bot(token=token)
    try:
        await asyncio.sleep(index * 1.5)
        
        # FIX: Hum bot.get_chat() use NAHI karenge kyunki wahi 'paid' reaction error de raha hai
        # Views ke liye hum direct message reaction bhejenge
        
        await bot.set_message_reaction(
            chat_id=chat_id,
            message_id=message_id,
            reaction=[ReactionTypeEmoji(emoji=REACTION_EMOJI)]
        )
        return True
    except Exception as e:
        # Logs mein error kam dikhane ke liye print ko short rakha hai
        print(f"❌ Bot {index+1} Error: Reaction not sent")
        return False
    finally:
        await bot.session.close()

async def start_listener():
    tokens = load_tokens()
    if not tokens: 
        print("❌ No tokens found in JSON!")
        return

    # Main Bot ko bina validation ke chalane ke liye
    main_bot = Bot(token=tokens[0])
    dp = Dispatcher()

    @dp.channel_post()
    async def on_post(channel_post: types.Message):
        current_tokens = load_tokens()
        msg_id = channel_post.message_id
        # Channel title cleaning
        chat_title = re.sub(r'[_*`\[\]]', '', channel_post.chat.title or "Channel")
        
        print(f"🔔 Post Detected in {chat_title}: {msg_id}")

        tasks = []
        for i, token in enumerate(current_tokens):
            tasks.append(process_bot_task(token, i, channel_post.chat.id, msg_id))
        
        results = await asyncio.gather(*tasks)
        success_count = sum(1 for r in results if r is True)

        # Summary to Admin DM
        status_text = (
            f"📊 <b>𝐒𝐓𝐀𝐓𝐔𝐒 𝐑𝐄𝐏𝐎𝐑𝐓</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📍 <b>Channel:</b> {chat_title}\n"
            f"🔗 <b>Message ID:</b> {msg_id}\n\n"
            f"<b>𝐌𝐞𝐭𝐫𝐢𝐜𝐬</b>\n"
            f"├── ✅ सफल: {success_count}\n"
            f"├── ❤️ Reaction: {REACTION_EMOJI}\n"
            f"└── 👁️ Views: {success_count}/{len(current_tokens)}\n"
        )

        try:
            await main_bot.send_message(chat_id=ADMIN_ID, text=status_text, parse_mode="HTML")
        except Exception:
            print("❌ Could not send summary to Admin DM")

    print(f"🚀 Listener Active. Ready for 'Paid' Reaction Channels.")
    await dp.start_polling(main_bot)

if __name__ == "__main__":
    asyncio.run(start_listener())
