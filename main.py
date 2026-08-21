import asyncio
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

async def get_saved_last_id(client):
    messages = await client.get_messages('me', limit=1)
    if messages and messages[0].message.isdigit():
        return int(messages[0].message)
    return 0

async def update_saved_last_id(client, msg_id):
    await client.delete_messages('me', await client.get_messages('me', limit=1))
    await client.send_message('me', str(msg_id))

async def main():
    async with TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH) as client:
        print("Bot Started...")
        last_id = await get_saved_last_id(client)
        print(f"تم العثور على آخر توقف عند الرسالة: {last_id}")

        async for msg in client.iter_messages(SOURCE_CHAT, min_id=last_id, reverse=True):
            try:
                sent_msg = None
                
                if msg.media:
                    file_path = await client.download_media(msg)
                    
                    # --- التعديل هنا: إذا فشل التحميل أو كان الرابط وهمي، تخطى الرسالة ---
                    if not file_path:
                        print(f"تخطي الرسالة {msg.id}: لا يوجد ملف قابل للتحميل.")
                        await update_saved_last_id(client, msg.id)
                        continue
                    # -------------------------------------------------------------

                    caption = msg.message or ""
                    if len(caption) > 1024: caption = caption[:1021] + "..."
                    
                    is_voice = getattr(msg, "voice", False)
                    is_video_note = getattr(msg, "video_note", False)
                    
                    sent_msg = await client.send_file(
                        TARGET_CHAT, file_path, caption=caption, 
                        voice_note=is_voice, video_note=is_video_note
                    )
                    if os.path.exists(file_path): os.remove(file_path)
                
                elif msg.message:
                    sent_msg = await client.send_message(TARGET_CHAT, msg.message)
                
                if sent_msg or msg.id:
                    await update_saved_last_id(client, msg.id)
                
                await asyncio.sleep(1)
                
            except FloodWaitError as e:
                print(f"Waiting for {e.seconds} seconds")
                await asyncio.sleep(e.seconds)
            except Exception as e:
                print(f"Error skipping message {msg.id}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
