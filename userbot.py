import asyncio
import os
import sys
import time
import importlib
import importlib.util
import aiohttp
import staticgram
from aiohttp import web
from telethon import TelegramClient, events
from config import API_ID, API_HASH

SESSION_PATH = '/app/sessions/my_session'
client = TelegramClient(SESSION_PATH, API_ID, API_HASH)

MODULES_DIR = '/app/modules'
os.makedirs(MODULES_DIR, exist_ok=True)

module_commands = {}
MODULES_REPO = "https://raw.githubusercontent.com/merzoevharon005-blip/my_static_modules/main/"

# --- ВЕБ-ПАНЕЛЬ АВТОРИЗАЦИИ ---

async def handle_auth_page(request):
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Авторизация Юзербота</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { font-family: Arial, sans-serif; background: #1e1e2e; color: #cdd6f4; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
            .container { background: #313244; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.3); width: 100%; max-width: 400px; }
            h2 { text-align: center; color: #89b4fa; }
            input { width: 100%; padding: 10px; margin: 10px 0; border-radius: 5px; border: 1px solid #45475a; background: #1e1e2e; color: #cdd6f4; box-sizing: border-box; }
            button { width: 100%; padding: 10px; background: #89b4fa; color: #1e1e2e; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; font-size: 16px; }
            button:hover { background: #b4befe; }
            .hidden { display: none; }
            #status { text-align: center; margin-top: 15px; color: #a6e3a1; }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Вход в StaticGram</h2>
            <div id="step1">
                <input type="text" id="phone" placeholder="Номер телефона (+7...)">
                <button onclick="sendCode()">Отправить код</button>
            </div>
            <div id="step2" class="hidden">
                <input type="text" id="code" placeholder="Код из Telegram">
                <input type="password" id="password" placeholder="Пароль (если есть 2FA)">
                <button onclick="signIn()">Войти</button>
            </div>
            <div id="status"></div>
        </div>
        <script>
            async function sendCode() {
                const phone = document.getElementById('phone').value;
                const res = await fetch('/send_code', { method: 'POST', body: phone });
                if (res.ok) {
                    document.getElementById('step1').classList.add('hidden');
                    document.getElementById('step2').classList.remove('hidden');
                    document.getElementById('status').innerText = "Код отправлен! Проверьте Telegram.";
                } else {
                    document.getElementById('status').innerText = "Ошибка отправки кода.";
                }
            }
            async function signIn() {
                const code = document.getElementById('code').value;
                const password = document.getElementById('password').value;
                const res = await fetch('/sign_in', { method: 'POST', body: JSON.stringify({ code, password }) });
                if (res.ok) {
                    document.getElementById('status').innerText = "Успешный вход! Бот запущен. Можете закрыть эту страницу.";
                    setTimeout(() => { window.location.href = '/'; }, 3000);
                } else {
                    document.getElementById('status').innerText = "Неверный код или пароль.";
                }
            }
        </script>
    </body>
    </html>
    """
    return web.Response(text=html, content_type='text/html')

async def handle_send_code(request):
    phone = await request.text()
    try:
        await client.send_code_request(phone)
        return web.Response(status=200)
    except Exception as e:
        return web.Response(status=400, text=str(e))

async def handle_sign_in(request):
    data = await request.json()
    try:
        await client.sign_in(code=data['code'])
        if data.get('password'):
            await client.sign_in(password=data['password'])
        return web.Response(status=200)
    except Exception as e:
        return web.Response(status=400, text=str(e))

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle_auth_page)
    app.router.add_post('/send_code', handle_send_code)
    app.router.add_post('/sign_in', handle_sign_in)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080) # Внутри контейнера всегда 8080
    await site.start()
    print("[Web] Панель авторизации запущена на порту 8080")

# --- ОСНОВНАЯ ЛОГИКА ---

def load_modules():
    print("[System] Загрузка модулей...")
    for module_name in list(sys.modules.keys()):
        if module_name not in ['__main__', 'asyncio', 'os', 'sys', 'time', 'importlib', 'aiohttp', 'staticgram', 'telethon', 'config'] and not module_name.startswith('telethon.'):
            del sys.modules[module_name]
    module_commands.clear()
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
                if hasattr(module, '__commands__'):
                    module_commands[module_name] = module.__commands__
                print(f'[Module] Загружен: {module_name}')
            except Exception as e:
                print(f'[Error] Ошибка загрузки {module_name}: {e}')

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
        "┣ <code>.dlm <ссылка></code> — Скачать модуль\n"
        "┣ <code>.lm</code> (ответом на файл) — Скачать модуль\n"
        "┣ <code>.unload <имя></code> — Удалить модуль\n"
        "┗ <code>.reload</code> — Обновить модули\n"
    )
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

@client.on(events.NewMessage(pattern=r'\.dlm (\S+)'))
async def dlm_handler(event):
    await asyncio.sleep(0.3)
    arg = event.pattern_match.group(1)
    if arg.startswith("http"):
        url = arg
    else:
        filename = arg if arg.endswith('.py') else f"{arg}.py"
        url = f"{MODULES_REPO}{filename}"
    await event.edit(f'⏳ <i>Скачиваю модуль...</i>', parse_mode='html')
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.text()
                    if "<!DOCTYPE html>" in content or "<html>" in content:
                        await event.edit("❌ Ошибка: Скачалась HTML-страница. Убедитесь, что ссылка ведет на Raw-файл.", parse_mode='html')
                        return
                    filename = url.split('/')[-1]
                    if not filename.endswith('.py'):
                        filename += '.py'
                    filepath = os.path.join(MODULES_DIR, filename)
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(content)
                    await event.edit(f'✅ Модуль <code>{filename}</code> скачан!\nНапишите <code>.reload</code> для активации.', parse_mode='html')
                else:
                    await event.edit(f'❌ Ошибка: HTTP {response.status}', parse_mode='html')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}', parse_mode='html')

@client.on(events.NewMessage(pattern=r'\.lm'))
async def lm_handler(event):
    await asyncio.sleep(0.3)
    reply = await event.get_reply_message()
    if not reply or not reply.document:
        await event.edit("❌ Эту команду нужно писать <b>ответом</b> на файл модуля.", parse_mode='html')
        return
    file_name = reply.file.name or "module.py"
    if not file_name.endswith('.py'):
        file_name += '.py'
    file_path = os.path.join(MODULES_DIR, file_name)
    await event.edit(f"⏳ <i>Скачиваю <code>{file_name}</code>...</i>", parse_mode='html')
    try:
        await client.download_media(reply, file=file_path)
        await event.edit(f'✅ Модуль <code>{file_name}</code> скачан!\nНапишите <code>.reload</code>.', parse_mode='html')
    except Exception as e:
        await event.edit(f'❌ Ошибка: {e}', parse_mode='html')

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
            await event.edit(f'🗑️ Модуль <code>{module_name}</code> удален!\nНапишите <code>.reload</code>.', parse_mode='html')
        except Exception as e:
            await event.edit(f'❌ Ошибка: {e}', parse_mode='html')
    else:
        await event.edit(f'❌ Модуль <code>{module_name}</code> не найден.', parse_mode='html')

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
    
    # Проверяем, существует ли файл сессии
    if not os.path.exists(SESSION_PATH + '.session'):
        print("[Web] Файл сессии не найден. Запускаю веб-панель авторизации...")
        await start_web_server()
        # Ждем, пока пользователь авторизуется (проверяем каждые 2 секунды)
        while not await client.is_user_authorized():
            await asyncio.sleep(2)
        print("[Web] Авторизация успешна! Выключаю веб-панель...")
    else:
        print("[System] Файл сессии найден. Пропускаю авторизацию.")

    await client.start()
    me = await client.get_me()
    print(f'Юзербот запущен: {me.first_name}')
    load_modules()
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
