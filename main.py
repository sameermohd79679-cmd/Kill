import asyncio, logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
import config as C, http_client, proxy, webserver, antisleep, weekly, storage
from harvest import ensure, supervisor, revalidate
import handlers_user, handlers_admin, callbacks

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("main")

async def swap(bot):
    p = proxy.stable()
    if not p: return
    try:
        old = bot.session
        bot.session = AiohttpSession(proxy=p)
        await old.close()
    except Exception as e:
        log.warning("swap: %s", e)

async def main():
    if not C.BOT_TOKEN: raise SystemExit("BOT_TOKEN missing")
    await webserver.start()
    await proxy.ensure()
    bot = Bot(C.BOT_TOKEN, session=AiohttpSession(proxy=proxy.stable()),
              default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(handlers_user.router)
    dp.include_router(handlers_admin.router)
    dp.include_router(callbacks.router)
    log.info("up as @%s", (await bot.get_me()).username)
    asyncio.create_task(webserver.watchdog())
    asyncio.create_task(antisleep.loop(bot))
    asyncio.create_task(proxy.health_loop())
    asyncio.create_task(proxy.rotate_loop(lambda: swap(bot)))
    asyncio.create_task(supervisor())
    asyncio.create_task(revalidate())
    asyncio.create_task(weekly.loop(bot))
    await ensure(storage.MIN_KEYS)
    try:
        await dp.start_polling(bot, drop_pending_updates=True)
    finally:
        await http_client.close()

if __name__ == "__main__":
    asyncio.run(main())