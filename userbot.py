import asyncio
import os
import aiohttp
import importlib.util
import sys
import staticgram
from telethon import TelegramClient, events, Button
from config import API_ID, API_HASH

client = TelegramClient('/app/sessions/my_session', API_ID, API_HASH)

MODULES_DIR = 'modules'
os.makedirs(MODULES_DIR, exist_ok=True)

# Функция загрузки модулей
def load_modules():
    for filename in os.listdir(MODULES_DIR):
        if filename.endswith('.py'):
            module_name = filename[:-3]
            file_path = os.path.join(MODULES_DIR, filename)
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = module
            spec.loader.exec_module(module)
            if hasattr(module, 'setup'):
                module.setup(client)
                print(f'[Module] Загружен: {module_name}')

# --- КОМАНДЫ ---

@client.on(events.NewMessage(outgoing=True, pattern=r'\.help'))
async def help_handler(event):
    text = (
        "👾 **Помощник Hikka-style** 👾\n\n"
        "📜 **Доступные команды:**\n"
        "`.help` — Показать это меню\n"
        "`.info` — Информация о юзерботе\n"
        "`.ping` — Проверка скорости ответа\n"
        "`.dlm <ссылка>` — Скачать модуль из GitHub\n\n"
        "👇 *Нажми на кнопку ниже, чтобы посмотреть свои данные:*"
    )
    # Создаем инлайн-кнопку
    buttons = [
        [Button.inline("👤 Мой профиль", data=b"profile")]
    ]
    await event.edit(text, buttons=buttons)

@client.on(events.CallbackQuery(data=b"profile"))
async def profile_callback(event):
    me = await client.get_me()
    text = (
        f"👤 **Твой профиль**\n\n"
        f"🆔 **ID:** `{me.id}`\n"
        f"📛 **Имя:** {me.first_name}\n"
        f"🔗 **Юзернейм:** @{me.username if me.username else 'Нет'}\n"
    )
    await event.answer("Данные получены!", alert=False)
    await event.edit(text, buttons=[[Button.inline("⬅️ Назад", data=b"back")]])

@client.on(events.CallbackQuery(data=b"back"))
async def back_callback(event):
    await event.delete()  # Просто удаляем сообщение с профилем

@client.on(events.NewMessage(outgoing=True, pattern=r'\.info'))
async def info_handler(event):
    text = (
        "ℹ️ **Информация о боте**\n\n"
        "Этот юзербот работает на базе `Telethon` и `StaticGram`.\n"
        "Версия ядра: **1.0.0**\n"
        "Автор: **Вы**\n\n"
        "💡 *Чтобы изменить эту информацию, отредактируйте файл* `userbot.py` *на GitHub.*"
    )
    await event.edit(text)

@client.on(events.NewMessage(outgoing=True, pattern=r'\.ping'))
async def ping_handler(event):
    await event.edit('🏓 **Pong!** Юзербот работает стабильно.')

@client.on(events.NewMessage(outgoing=True, pattern=r'\.dlm (https?://\S+)'))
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
                    await event.edit(f'✅ Модуль `{filename}` успешно скачан!\n⚠️ *Перезапустите контейнер в Portainer, чтобы он заработал.*')
                else:
                    await event.edit(f'❌ Ошибка скачивания: HTTP {response.status}')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}')

async def main():
    print("Запуск юзербота...")
    await client.start()
    me = await client.get_me()
    print(f'Юзербот успешно запущен от имени: {me.first_name}')
    load_modules()
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
