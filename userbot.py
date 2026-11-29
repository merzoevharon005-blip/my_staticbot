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

# Путь к сессии (сохраняется на сервере)
SESSION_PATH = '/app/sessions/my_session'
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

# Папка для модулей
MODULES_DIR = '/app/modules'
os.makedirs(MODULES_DIR, exist_ok=True)

# Словарь для хранения команд модулей
module_commands = {}

# Базовый URL вашего репозитория с модулями (для коротких команд .dlm AFK)
MODULES_REPO = "https://raw.githubusercontent.com/merzoevharon005-blip/my_static_modules/main/"

# Функция загрузки модулей
def load_modules():
    print("[System] Загрузка модулей...")
    # Очищаем старые модули из памяти
    for module_name in list(sys.modules.keys()):
        if module_name not in ['__main__', 'asyncio', 'os', 'sys', 'time', 'importlib', 'aiohttp', 'staticgram', 'telethon', 'config'] and not module_name.startswith('telethon.'):
            del sys.modules[module_name]

    module_commands.clear() # Очищаем список команд перед загрузкой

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
                    
                # Если модуль объявил свои команды в переменной __commands__
                if hasattr(module, '__commands__'):
                    module_commands[module_name] = module.__commands__
                    
                print(f'[Module] Загружен: {module_name}')
            except Exception as e:
                print(f'[Error] Ошибка загрузки {module_name}: {e}')

# --- БАЗОВЫЕ КОМАНДЫ ---

@client.on(events.NewMessage(pattern=r'\.help'))
async def help_handler(event):
    await asyncio.sleep(0.3)
    
    text = (
        "╔══════════════════════╗\n"
        "   👾 <b>Hikka-Style Bot</b> 👾\n"
        "╚══════════════════════╝\n\n"
        "📜 <b>Команды ядра:</b>\n"
        "┣ <code>.help</code> — Показать меню\n"
        "┣ <code>.info</code> — Данные об аккаунте\n"
        "┣ <code>.ping</code> — Замер пинга\n"
        "┣ <code>.dlm <ссылка или имя></code> — Скачать модуль\n"
        "┣ <code>.lm</code> (ответом на файл) — Скачать модуль\n"
        "┣ <code>.unload <имя></code> — Удалить модуль\n"
        "┗ <code>.reload</code> — Обновить модули\n"
    )
    
    # Добавляем команды из модулей
    if module_commands:
        text += "\n🧩 <b>Команды модулей:</b>\n"
        for mod_name, commands in module_commands.items():
            text += f"<b>[{mod_name}]</b>\n"
            for cmd, desc in commands.items():
                text += f" ┣ <code>.{cmd}</code> — {desc}\n"
                
    text += "\n💡 <i>Пиши команды прямо в чат.</i>"
    
    await event.edit(text, parse_mode='html')

@client.on(events.NewMessage(pattern=r'\.info'))
async def info_handler(event):
    await asyncio.sleep(0.3)
    me = await client.get_me()
    text = (
        f"ℹ️ <b>Информация</b> ℹ️\n\n"
        f"👤 <b>Аккаунт:</b> {me.first_name}\n"
        f"🆔 <b>ID:</b> <code>{me.id}</code>\n"
        f"📦 <b>Модулей:</b> <code>{len([f for f in os.listdir(MODULES_DIR) if f.endswith('.py')])} шт.</code>\n"
        f"⚙️ <b>Версия ядра:</b> <code>1.3.0</code>"
    )
    await event.edit(text, parse_mode='html')

@client.on(events.NewMessage(pattern=r'\.ping'))
async def ping_handler(event):
    start_time = time.time()
    msg = await event.edit("🏓 <i>Измеряю пинг...</i>", parse_mode='html')
    end_time = time.time()
    ping_ms = round((end_time - start_time) * 1000)
    await msg.edit(f'🏓 <b>Pong!</b>\nЗадержка: <code>{ping_ms} ms</code>', parse_mode='html')

# --- УПРАВЛЕНИЕ МОДУЛЯМИ ---

@client.on(events.NewMessage(pattern=r'\.dlm (\S+)'))
async def dlm_handler(event):
    await asyncio.sleep(0.3)
    arg = event.pattern_match.group(1)
    
    # Если ввели полную ссылку
    if arg.startswith("http"):
        url = arg
    # Если ввели просто имя (например, AFK)
    else:
        filename = arg if arg.endswith('.py') else f"{arg}.py"
        url = f"{MODULES_REPO}{filename}"
        
    await event.edit(f'⏳ <i>Скачиваю модуль...</i>', parse_mode='html')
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
                    await event.edit(f'✅ Модуль <code>{filename}</code> скачан!\nНапишите <code>.reload</code> для активации.', parse_mode='html')
                else:
                    await event.edit(f'❌ Ошибка: HTTP {response.status} (Модуль не найден)', parse_mode='html')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}', parse_mode='html')

@client.on(events.NewMessage(pattern=r'\.lm'))
async def lm_handler(event):
    await asyncio.sleep(0.3)
    reply = await event.get_reply_message()
    if not reply:
        await event.edit("❌ Эту команду нужно писать <b>ответом</b> на сообщение с файлом модуля.", parse_mode='html')
        return
    if not reply.document:
        await event.edit("❌ В сообщении, на которое вы ответили, нет файла (документа).", parse_mode='html')
        return

    file_name = reply.file.name or "module.py"
    if not file_name.endswith('.py'):
        file_name += '.py'
    file_path = os.path.join(MODULES_DIR, file_name)
    
    await event.edit(f"⏳ <i>Скачиваю <code>{file_name}</code>...</i>", parse_mode='html')
    try:
        await client.download_media(reply, file=file_path)
        await event.edit(f'✅ Модуль <code>{file_name}</code> скачан!\nНапишите <code>.reload</code> для активации.', parse_mode='html')
    except Exception as e:
        await event.edit(f'❌ Ошибка при скачивании: {e}', parse_mode='html')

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
            module_name_without_ext = module_name[:-3]
            if module_name_without_ext in sys.modules:
                del sys.modules[module_name_without_ext]
            await event.edit(f'🗑️ Модуль <code>{module_name}</code> успешно удален!\nНапишите <code>.reload</code> для обновления.', parse_mode='html')
        except Exception as e:
            await event.edit(f'❌ Ошибка при удалении: {e}', parse_mode='html')
    else:
        await event.edit(f'❌ Модуль <code>{module_name}</code> не найден в папке.', parse_mode='html')

@client.on(events.NewMessage(pattern=r'\.reload'))
async def reload_handler(event):
    await asyncio.sleep(0.3)
    await event.edit('🔄 <i>Перезагружаю...</i>', parse_mode='html')
    try:
        load_modules()
        await event.edit('✅ <b>Модули перезагружены!</b>', parse_mode='html')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}', parse_mode='html')

async def main():
    print("Запуск юзербота...")
    await client.start()
    me = await client.get_me()
    print(f'Юзербот запущен: {me.first_name}')
    load_modules()
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
