import asyncio
import json
import os
import urllib.request

import discord
from discord.ext import commands, tasks

# GitHub repository containing version.json
OWNER = "MILKcloud988"
REPOSITORY = "IDK-THING-Updates"
BRANCH = "main"
VERSION_URL = (
    f"https://raw.githubusercontent.com/{OWNER}/{REPOSITORY}/{BRANCH}/version.json"
)
RELEASES_URL = f"https://github.com/{OWNER}/{REPOSITORY}/releases"

DISCORD_TOKEN = os.getenv("MTU3ODM0NjE4NDIxNTYzNDAyMA.G4sVT2.Nlwrqz5DEPvu18iSBlZmSIxqyfXmQZzV7of-tU")
DISCORD_CHANNEL_ID = os.getenv("1579451683929333831")

if not DISCORD_TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable.")

if not DISCORD_CHANNEL_ID:
    raise RuntimeError("Missing DISCORD_CHANNEL_ID environment variable.")

try:
    CHANNEL_ID = int(DISCORD_CHANNEL_ID)
except ValueError as exc:
    raise RuntimeError("DISCORD_CHANNEL_ID must be a numeric channel ID.") from exc

intents = discord.Intents.none()
bot = commands.Bot(command_prefix="!", intents=intents)

last_version = None


def get_latest_version():
    request = urllib.request.Request(
        VERSION_URL,
        headers={"User-Agent": "THING-UPDATE-Discord-Bot"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.loads(response.read().decode("utf-8"))

    version = str(data.get("version", "")).strip()
    if not version:
        raise ValueError("version.json does not contain a version.")

    download_url = str(data.get("download_url", "")).strip()
    if not download_url:
        tag = version if version.startswith("v") else f"v{version}"
        download_url = f"{RELEASES_URL}/tag/{tag}"

    return version, download_url


@tasks.loop(seconds=5)
async def check_for_updates():
    global last_version

    try:
        version, update_url = await asyncio.to_thread(get_latest_version)

        # First successful check establishes the current version without
        # posting an announcement for an already-existing release.
        if last_version is None:
            last_version = version
            print(f"Watching GitHub. Current version: {version}")
            return

        if version != last_version:
            channel = bot.get_channel(CHANNEL_ID)
            if channel is None:
                channel = await bot.fetch_channel(CHANNEL_ID)

            await channel.send(
                f"**A new IDK THING update is available!**\n"
                f"**Version:** `{version}`\n"
                f"**Release:** {update_url}"
            )
            last_version = version
            print(f"Announced new version: {version}")

    except Exception as error:
        print(f"Update check failed: {error}")


@check_for_updates.before_loop
async def before_update_checks():
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    print(f"THING UPDATE is online as {bot.user}.")
    if not check_for_updates.is_running():
        check_for_updates.start()


bot.run(DISCORD_TOKEN)
