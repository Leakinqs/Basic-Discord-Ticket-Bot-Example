import discord
from discord.ext import commands
import asyncio
import os
import config
from database import Database

class TicketBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        
        super().__init__(command_prefix="!", intents=intents)
        self.db = Database()
        self.conn = self.db.conn
        self.cursor = self.db.cursor
    
    async def setup_hook(self):
        # Load the tickets cog
        await self.load_extension("cogs.tickets")
        
        # Sync commands with Discord
        guild = discord.Object(id=config.GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
    
    async def on_ready(self):
        print(f"{self.user} is connected to Discord!")
        print(f"Connected to {len(self.guilds)} guild(s)")
        
        # Set custom status
        await self.change_presence(activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="for tickets"
        ))

async def main():
    bot = TicketBot()
    async with bot:
        await bot.start(config.TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
