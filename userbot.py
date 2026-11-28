import asyncio
import staticgram
from telethon import TelegramClient, events
from config import API_ID, API_HASH

# Создаем клиент. Имя сессии 'my_session' сохранит авторизацию, чтобы не вводить код каждый раз.
client = TelegramClient('my_session', API_ID, API_HASH)

@client.on(events.NewMessage(outgoing=True, pattern=r'\.ping'))
async def ping_handler(event):
    await event.edit('🏓 Pong! Юзербот работает.')

@client.on(events.NewMessage(outgoing=True, pattern=r'\.help'))
async def help_handler(event):
    await event.edit('Доступные команды:\n.ping — проверка\n.help — помощь')

async def main():
    print("Запуск юзербота...")
    await client.start()
    me = await client.get_me()
    print(f'Юзербот успешно запущен от имени: {me.first_name}')
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
