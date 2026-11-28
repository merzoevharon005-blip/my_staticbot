import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.types import Message

TOKEN = '1780248405:0onkQWhUwfUB6t3PMi9MxpKgF0I3-96panS'
API_SERVER = TelegramAPIServer.from_base('https://api.staticgram.top')
session = AiohttpSession(api=API_SERVER)
bot = Bot(token=TOKEN, session=session)
dp = Dispatcher()

@dp.message(F.text)
async def echo(message: Message):
    await message.answer(f'Вы написали: {message.text}')

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
