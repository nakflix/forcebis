from datetime import datetime

import pyromod.listen
from pyrogram import Client
from pyrogram.enums import ParseMode

from config import API_HASH, APP_ID, LOGGER, TG_BOT_WORKERS
from database.database import Database


class Bot(Client):
    def __init__(self, cfg):
        name = cfg["name"]
        super().__init__(
            name=name,
            api_hash=API_HASH,
            api_id=APP_ID,
            plugins={
                "root": "plugins"
            },
            workers=TG_BOT_WORKERS,
            bot_token=cfg["token"],
        )
        self.LOGGER = LOGGER
        self.label = name
        # Every bot has its own database and channel settings (see config.py)
        self.db = Database(cfg["database_url"], cfg["database_name"])
        self.channel_id = cfg["channel_id"]
        self.force_sub_channels = [c for c in cfg["force_sub_channels"] if c]
        self.start_message = cfg["start_message"]
        self.custom_caption = cfg["custom_caption"]
        self.invite_links = {}

    async def start(self):
        await super().start()
        usr_bot_me = await self.get_me()
        self.uptime = datetime.now()

        for channel_id in self.force_sub_channels:
            try:
                link = (await self.get_chat(channel_id)).invite_link
                if not link:
                    await self.export_chat_invite_link(channel_id)
                    link = (await self.get_chat(channel_id)).invite_link
                self.invite_links[channel_id] = link
            except Exception as e:
                await super().stop()
                raise RuntimeError(
                    f"Can't get the invite link for force sub channel {channel_id}. "
                    f"Make sure the bot is admin there with 'Invite Users via Link'. ({e})"
                )

        try:
            db_channel = await self.get_chat(self.channel_id)
            self.db_channel = db_channel
            test = await self.send_message(chat_id=db_channel.id, text="Test Message")
            await test.delete()
        except Exception as e:
            await super().stop()
            raise RuntimeError(
                f"Can't use database channel {self.channel_id}. "
                f"Check channel_id and make sure the bot is admin there. ({e})"
            )

        self.set_parse_mode(ParseMode.HTML)
        self.username = usr_bot_me.username
        self.LOGGER(__name__).info(f"[{self.label}] Bot Running..! @{self.username}\n\nCreated by \nhttps://t.me/Ahjin_Sprt")
        self.LOGGER(__name__).info(f"Developer:- @LeviAckerman1709")
        # NOTE: no web server is started here anymore. Running one aiohttp
        # web server per bot instance (each trying to bind the same PORT)
        # is exactly what caused the "port is already in use" error when
        # deploying multiple bots. A single shared web server for the
        # whole process is started once in main.py instead.

    async def stop(self, *args):
        await super().stop()
        self.LOGGER(__name__).info(f"[{self.label}] Bot stopped.")
