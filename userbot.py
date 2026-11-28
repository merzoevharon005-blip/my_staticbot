import asyncio
import os
import sys
import time
import importlib
import importlib.util
import aiohttp
import staticgram
from telethon import TelegramClient, events
from config import API_ID, API_HASH

# Путь к сессии
SESSION_PATH = '/app/sessions/my_session'
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

MODULES_DIR = 'modules'
os.makedirs(MODULES_DIR, exist_ok=True)

def load_modules():
    print("[System] Загрузка модулей...")
    for filename in os.listdir(MODULES_DIR):
        if filename.endswith('.py'):
            module_name = filename[:-3]
            file_path = os.path.join(MODULES_DIR, filename)
            try:
                spec = importlib.util.spec_from_file_location(module_name, file_path)
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)
                if hasattr(module, 'setup'):
                    module.setup(client)
                    print(f'[Module] Загружен: {module_name}')
            except Exception as e:
                print(f'[Error] Ошибка загрузки {module_name}: {e}')

# --- БАЗОВЫЕ КОМАНДЫ ---

@client.on(events.NewMessage(pattern=r'\.help'))
async def help_handler(event):
    await asyncio.sleep(0.3)
    text = (
        "╔══════════════════════╗\n"
        "   👾 **Hikka-Style Bot** 👾\n"
        "╚══════════════════════╝\n\n"
        "📜 **Доступные команды:**\n"
        "┣ `.help` — Показать меню\n"
        "┣ `.info` — Данные об аккаунте\n"
        "┣ `.ping` — Замер пинга\n"
        "┣ `.dlm <ссылка>` — Скачать модуль по ссылке\n"
        "┣ `.lm` (ответом на файл) — Скачать модуль из ответа\n"
        "┣ `.unload <имя>` — Удалить модуль\n"
        "┗ `.reload` — Обновить модули\n\n"
        "💡 *Пиши команды прямо в чат.*"
    )
    await event.edit(text)

@client.on(events.NewMessage(pattern=r'\.info'))
async def info_handler(event):
    await asyncio.sleep(0.3)
    me = await client.get_me()
    text = (
        f"ℹ️ **Информация** ℹ️\n\n"
        f"👤 **Аккаунт:** {me.first_name}\n"
        f"🆔 **ID:** `{me.id}`\n"
        f"📦 **Модулей:** `{len([f for f in os.listdir(MODULES_DIR) if f.endswith('.py')])} шт.`\n"
        f"⚙️ **Версия ядра:** `1.3.0`"
    )
    await event.edit(text)

@client.on(events.NewMessage(pattern=r'\.ping'))
async def ping_handler(event):
    start_time = time.time()
    msg = await event.edit("🏓 *Измеряю пинг...*")
    end_time = time.time()
    ping_ms = round((end_time - start_time) * 1000)
    await msg.edit(f'🏓 **Pong!**\nЗадержка: `{ping_ms} ms`')

# --- УПРАВЛЕНИЕ МОДУЛЯМИ ---

async def download_and_save_module(event, url):
    await event.edit('⏳ *Скачиваю модуль...*')
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.text()
                    filename = url.split('/')[-1]
                    if not filename.endswith('.py'):
                        filename += '.py'
                    filepath = os.path.join(MODULES_DIR, filename)
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(content)
                    await event.edit(f'✅ Модуль `{filename}` скачан!\nНапишите `.reload` для активации.')
                else:
                    await event.edit(f'❌ Ошибка: HTTP {response.status}')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}')

@client.on(events.NewMessage(pattern=r'\.dlm (https?://\S+)'))
async def dlm_handler(event):
    await asyncio.sleep(0.3)
    url = event.pattern_match.group(1)
    await download_and_save_module(event, url)

@client.on(events.NewMessage(pattern=r'\.lm'))
async def lm_handler(event):
    await asyncio.sleep(0.3)
    reply = await event.get_reply_message()
    if not reply:
        await event.edit("❌ Эту команду нужно писать **ответом** на сообщение с файлом модуля.")
        return
    if not reply.document:
        await event.edit("❌ В сообщении, на которое вы ответили, нет файла (документа).")
        return

    file_name = reply.file.name or "module.py"
    if not file_name.endswith('.py'):
        file_name += '.py'
    file_path = os.path.join(MODULES_DIR, file_name)
    
    await event.edit(f"⏳ *Скачиваю `{file_name}`...*")
    try:
        await client.download_media(reply, file=file_path)
        await event.edit(f'✅ Модуль `{file_name}` скачан!\nНапишите `.reload` для активации.')
    except Exception as e:
        await event.edit(f'❌ Ошибка при скачивании: {e}')

@client.on(events.NewMessage(pattern=r'\.unload (\S+)'))
async def unload_handler(event):
    await asyncio.sleep(0.3)
    module_name = event.pattern_match.group(1)
    if not module_name.endswith('.py'):
        module_name += '.py'
    
    file_path = os.path.join(MODULES_DIR, module_name)
    
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            # Удаляем модуль из памяти, если он загружен
            module_name_without_ext = module_name[:-3]
            if module_name_without_ext in sys.modules:
                del sys.modules[module_name_without_ext]
            await event.edit(f'🗑️ Модуль `{module_name}` успешно удален!\nНапишите `.reload` для обновления.')
        except Exception as e:
            await event.edit(f'❌ Ошибка при удалении: {e}')
    else:
        await event.edit(f'❌ Модуль `{module_name}` не найден в папке.')

@client.on(events.NewMessage(pattern=r'\.reload'))
async def reload_handler(event):
    await asyncio.sleep(0.3)
    await event.edit('🔄 *Перезагружаю...*')
    try:
        for module_name in list(sys.modules.keys()):
            if module_name not in ['__main__', 'asyncio', 'os', 'sys', 'importlib', 'aiohttp', 'staticgram', 'telethon', 'config'] and not module_name.startswith('telethon.'):
                del sys.modules[module_name]
        load_modules()
        await event.edit('✅ **Модули перезагружены!**')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}')

async def main():
    print("Запуск юзербота...")
    await client.start()
    me = await client.get_me()
    print(f'Юзербот запущен: {me.first_name}')
    load_modules()
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
