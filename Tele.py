import asyncio
import json
import os
from telethon import TelegramClient
from telethon.errors import FloodWaitError
from telethon.sessions import StringSession

# ==================== طلب البيانات تفاعلياً عند التشغيل ====================
print("========================================")
print("   يرجى إدخال بيانات التشغيل بالترتيب   ")
print("========================================")

API_ID = int(input("1. أدخل API_ID: ").strip())
API_HASH = input("2. أدخل API_HASH: ").strip()
SESSION_STRING = input("3. أدخل SESSION_STRING: ").strip()
SOURCE_CHAT = int(input("4. أدخل ID القناة المصدر (مثال: -1001946605104): ").strip())
TARGET_CHAT = int(input("5. أدخل ID القناة الهدف (مثال: -1003909366421): ").strip())

print("\n[✓] تم تمكين البيانات بنجاح، جاري الاتصال...\n")

PROGRESS_FILE = "last_id.txt"
MAP_FILE = "id_map.json"
# =======================================================================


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
    if os.path.exists(MAP_FILE):
        try:
            with open(MAP_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_id_map(id_map):
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        json.dump(id_map, f)


def print_progress(current, total, action_name):
    percent = (current / total) * 100
    mb_current = current / (1024 * 1024)
    mb_total = total / (1024 * 1024)
    print(
        f"\r   - {action_name}: {percent:.1f}% ({mb_current:.1f}MB /"
        f" {mb_total:.1f}MB)",
        end="",
        flush=True,
    )


async def main():
    async with TelegramClient(
        StringSession(SESSION_STRING), API_ID, API_HASH
    ) as client:
        print("جاري الاتصال وتحديث قائمة القنوات...")
        await client.get_dialogs()

        last_id = get_last_id()
        id_map = load_id_map()

        print(f"بدء النقل الشامل من الرسالة رقم: {last_id}\n" + "-" * 35)

        async for msg in client.iter_messages(
            SOURCE_CHAT, min_id=last_id, reverse=True
        ):
            print(f"\n[+] الرسالة {msg.id}:", end=" ")

            reply_to_id = None
            if msg.reply_to_msg_id:
                reply_to_id = id_map.get(str(msg.reply_to_msg_id))

            sent_msg = None
            file_path = None

            try:
                if msg.media:
                    print("وسائط - جاري التحميل...")
                    file_path = await client.download_media(
                        msg,
                        progress_callback=lambda c, t: print_progress(
                            c, t, "تنزيل"
                        ),
                    )

                    if file_path:
                        print("\n   - جاري الرفع إلى قناتك...")
                        is_voice = getattr(msg, "voice", False)
                        is_video_note = getattr(msg, "video_note", False)

                        sent_msg = await client.send_file(
                            TARGET_CHAT,
                            file_path,
                            caption=msg.message or "",
                            formatting_entities=msg.entities,
                            reply_to=reply_to_id,
                            voice_note=is_voice,
                            video_note=is_video_note,
                            progress_callback=lambda c, t: print_progress(
                                c, t, "رفع"
                            ),
                        )
                        print("\n   [✓] تم النقل والرفع بنجاح!")
                        await asyncio.sleep(1)

                elif msg.message:
                    print("نص...")
                    sent_msg = await client.send_message(
                        TARGET_CHAT,
                        msg.message,
                        formatting_entities=msg.entities,
                        reply_to=reply_to_id,
                    )
                    print("   [✓] تم نقل النص بنجاح!")
                    await asyncio.sleep(0.3)

                if sent_msg:
                    id_map[str(msg.id)] = sent_msg.id
                    save_id_map(id_map)

                save_last_id(msg.id)

            except FloodWaitError as e:
                print(
                    f"\n[!] سيرفر تيليجرام طلب الانتظار {e.seconds} ثانية"
                    " للتهدئة..."
                )
                await asyncio.sleep(e.seconds)
            except Exception as e:
                print(f"\n[X] خطأ في الرسالة {msg.id}: {e}")
                await asyncio.sleep(2)
            finally:
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)


if __name__ == "__main__":
    asyncio.run(main())
