import asyncio
import os
import sys
import importlib
import aiohttp
import staticgram
from telethon import TelegramClient, events
from config import API_ID, API_HASH

# Путь к сессии
SESSION_PATH = '/app/sessions/my_session'
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

MODULES_DIR = 'modules'
os.makedirs(MODULES_DIR, exist_ok=True)

# Функция для загрузки модулей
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
    # Красивый текстовый вывод вместо кнопок
    text = (
        "╔══════════════════════╗\n"
        "   👾 **Hikka-Style Bot** 👾\n"
        "╚══════════════════════╝\n\n"
        "📜 **Доступные команды:**\n"
        "┣ `.help` — Показать меню\n"
        "┣ `.info` — Данные об аккаунте\n"
        "┣ `.ping` — Проверка скорости\n"
        "┣ `.dlm <ссылка>` — Скачать модуль\n"
        "┗ `.reload` — Обновить модули\n\n"
        "💡 *Пиши команды прямо в чат.*"
    )
    await event.respond(text)

@client.on(events.NewMessage(pattern=r'\.info'))
async def info_handler(event):
    me = await client.get_me()
    text = (
        f"ℹ️ **Информация** ℹ️\n\n"
        f"👤 **Аккаунт:** {me.first_name}\n"
        f"🆔 **ID:** `{me.id}`\n"
        f"📦 **Модулей:** `{len([f for f in os.listdir(MODULES_DIR) if f.endswith('.py')])} шт.`\n"
        f"⚙️ **Версия ядра:** `1.1.0`"
    )
    await event.respond(text)

@client.on(events.NewMessage(pattern=r'\.ping'))
async def ping_handler(event):
    await event.respond('🏓 **Pong!** Я на месте.')

# --- УПРАВЛЕНИЕ МОДУЛЯМИ ---

@client.on(events.NewMessage(pattern=r'\.dlm (https?://\S+)'))
async def download_module(event):
    url = event.pattern_match.group(1)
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

@client.on(events.NewMessage(pattern=r'\.reload'))
async def reload_handler(event):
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
