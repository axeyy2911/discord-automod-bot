import discord
from discord.ext import commands
from collections import defaultdict
from datetime import datetime, timedelta

# ==========================
# CONFIGURATION
# ==========================

TOKEN = "YOUR_BOT_TOKEN"

LOG_CHANNEL_ID = 123456789012345678  # Replace with your log channel ID

BANNED_WORDS = [
    "badword1",
    "badword2",
    "badword3"
]

SPAM_LIMIT = 5          # messages
SPAM_TIME = 10          # seconds
MAX_WARNS = 3           # timeout after this many warnings
TIMEOUT_MINUTES = 10

# ==========================
# BOT SETUP
# ==========================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

warnings = defaultdict(int)
user_messages = defaultdict(list)

# ==========================
# EVENTS
# ==========================

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    print("Auto Moderation Bot Online")

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    # ----------------------
    # BANNED WORD FILTER
    # ----------------------
    content = message.content.lower()

    for word in BANNED_WORDS:
        if word in content:

            await message.delete()

            warnings[message.author.id] += 1

            await message.channel.send(
                f"{message.author.mention}, inappropriate language is not allowed.",
                delete_after=5
            )

            await log_action(
                message.guild,
                f"Deleted message from {message.author} "
                f"(banned word detected). "
                f"Warning {warnings[message.author.id]}/{MAX_WARNS}"
            )

            if warnings[message.author.id] >= MAX_WARNS:
                try:
                    until = datetime.utcnow() + timedelta(minutes=TIMEOUT_MINUTES)

                    await message.author.timeout(
                        until,
                        reason="Repeated auto moderation violations"
                    )

                    await log_action(
                        message.guild,
                        f"Timed out {message.author} for "
                        f"{TIMEOUT_MINUTES} minutes."
                    )

                except Exception as e:
                    print(e)

            return

    # ----------------------
    # ANTI-SPAM
    # ----------------------

    now = datetime.utcnow()

    user_messages[message.author.id].append(now)

    user_messages[message.author.id] = [
        t for t in user_messages[message.author.id]
        if (now - t).seconds < SPAM_TIME
    ]

    if len(user_messages[message.author.id]) >= SPAM_LIMIT:

        try:
            await message.author.timeout(
                now + timedelta(minutes=5),
                reason="Spam detected"
            )

            await message.channel.send(
                f"{message.author.mention} has been timed out for spamming."
            )

            await log_action(
                message.guild,
                f"{message.author} automatically timed out for spam."
            )

            user_messages[message.author.id].clear()

        except Exception as e:
            print(e)

    await bot.process_commands(message)

# ==========================
# LOGGING
# ==========================

async def log_action(guild, text):
    channel = guild.get_channel(LOG_CHANNEL_ID)

    if channel:
        embed = discord.Embed(
            title="Auto Moderation Log",
            description=text,
            color=discord.Color.red()
        )
        embed.timestamp = datetime.utcnow()

        await channel.send(embed=embed)

# ==========================
# MOD COMMANDS
# ==========================

@bot.command()
@commands.has_permissions(manage_messages=True)
async def warn(ctx, member: discord.Member):

    warnings[member.id] += 1

    await ctx.send(
        f"{member.mention} warned. "
        f"Total warnings: {warnings[member.id]}"
    )

@bot.command()
@commands.has_permissions(administrator=True)
async def clearwarns(ctx, member: discord.Member):

    warnings[member.id] = 0

    await ctx.send(
        f"Warnings reset for {member.mention}"
    )

@bot.command()
@commands.has_permissions(manage_messages=True)
async def purge(ctx, amount: int):

    await ctx.channel.purge(limit=amount + 1)

    msg = await ctx.send(
        f"Deleted {amount} messages."
    )

    await discord.utils.sleep_until(
        datetime.utcnow() + timedelta(seconds=3)
    )

    await msg.delete()

# ==========================
# START BOT
# ==========================

import os

TOKEN = os.getenv("TOKEN")