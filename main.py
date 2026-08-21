import asyncio
import json
import os
from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

# قراءة المتغيرات
API_ID = int(os.environ.get("API_ID"))
API_HASH = os.environ.get("API_HASH")
SESSION_STRING = os.environ.get("SESSION_STRING")
SOURCE_CHAT = int(os.environ.get("SOURCE_CHAT"))
TARGET_CHAT = int(os.environ.get("TARGET_CHAT"))

PROGRESS_FILE = "last_id.txt"
MAP_FILE = "id_map.json"

def get_last_id():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            content = f.read().strip()
            return int(content) if content.isdigit() else 0
    return 0

def save_last_id(msg_id):
    with open(PROGRESS_FILE, "w") as f:
        f.write(str(msg_id))

def load_id_map():
    if not os.path.exists(MAP_FILE):
        return {} # إذا لم يوجد الملف، أرجع قاموس فارغ فوراً
    try:
        with open(MAP_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_id_map(id_map):
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(id_map, f)

async def main():
    async with TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH) as client:
        print("Bot Started...")
        last_id = get_last_id()
        id_map = load_id_map()
        
        async for msg in client.iter_messages(SOURCE_CHAT, min_id=last_id, reverse=True):
            sent_msg = None # تعريف المتغير هنا لتجنب الخطأ
            reply_to_id = id_map.get(str(msg.reply_to_msg_id)) if msg.reply_to_msg_id else None
            
            try:
                if msg.media:
                    file_path = await client.download_media(msg)
                    
                    # معالجة طول الوصف (Caption)
                    caption = msg.message or ""
                    if len(caption) > 1024:
                        caption = caption[:1021] + "..."
                    
                    is_voice = getattr(msg, "voice", False)
                    is_video_note = getattr(msg, "video_note", False)
                    
                    sent_msg = await client.send_file(
                        TARGET_CHAT, file_path, caption=caption, 
                        reply_to=reply_to_id, voice_note=is_voice, video_note=is_video_note
                    )
                    if os.path.exists(file_path): os.remove(file_path)
                
                elif msg.message:
                    sent_msg = await client.send_message(TARGET_CHAT, msg.message, reply_to=reply_to_id)
                
                if sent_msg:
                    id_map[str(msg.id)] = sent_msg.id
                    save_id_map(id_map)
                save_last_id(msg.id)
                await asyncio.sleep(1) # تهدئة بين الرسائل
                
            except FloodWaitError as e:
                print(f"Sleeping for {e.seconds} seconds")
                await asyncio.sleep(e.seconds)
            except Exception as e:
                print(f"Error skipping message {msg.id}: {e}")

if __name__ == "__main__":
    asyncio.run(main())

