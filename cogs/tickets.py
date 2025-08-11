import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import config
import os
import datetime
import io
import html

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Create Ticket", style=discord.ButtonStyle.primary, custom_id="create_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        
        # Get the bot instance from the client
        bot = interaction.client
        
        # Check if user already has an open ticket
        user_id = interaction.user.id
        bot.cursor.execute("SELECT channel_id FROM tickets WHERE user_id = ? AND status = 'open'", (user_id,))
        existing_ticket = bot.cursor.fetchone()
        
        if existing_ticket:
            channel = interaction.guild.get_channel(existing_ticket[0])
            if channel:
                await interaction.followup.send(f"You already have an open ticket: {channel.mention}", ephemeral=True)
                return
        
        # Create the ticket channel
        guild = interaction.guild
        category = guild.get_channel(config.TICKET_CATEGORY_ID)
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        
        channel_name = f"ticket-{interaction.user.name.lower()}"
        ticket_channel = await guild.create_text_channel(
            name=channel_name,
            category=category,
            overwrites=overwrites
        )
        
        # Create ticket in database
        ticket_id = bot.db.create_ticket(interaction.user.id, ticket_channel.id)
        
        # Send confirmation message
        embed = discord.Embed(
            title=f"Ticket #{ticket_id}",
            description=f"Thank you for creating a ticket, {interaction.user.mention}!\nA staff member will assist you shortly.",
            color=discord.Color.green()
        )
        
        await ticket_channel.send(embed=embed)
        await interaction.followup.send(f"Ticket created: {ticket_channel.mention}", ephemeral=True)

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # Create transcripts directory if it doesn't exist
        os.makedirs("transcripts", exist_ok=True)
    
    @commands.Cog.listener()
    async def on_ready(self):
        self.bot.add_view(TicketView())
        print("Ticket system is ready!")
    
    @app_commands.command(name="setup", description="Setup the ticket system")
    @app_commands.default_permissions(administrator=True)
    async def setup(self, interaction: discord.Interaction):
        # Try multiple methods to find the channel
        channel = None
        
        # Debug information
        print(f"Looking for channel ID: {config.TICKET_CHANNEL_ID}")
        
        # Method 1: Try direct get_channel
        channel = interaction.guild.get_channel(config.TICKET_CHANNEL_ID)
        
        # Method 2: Try discord.utils.get if method 1 failed
        if not channel:
            channel = discord.utils.get(interaction.guild.channels, id=config.TICKET_CHANNEL_ID)
        
        # Method 3: As a fallback, use the current channel
        if not channel:
            print("Could not find configured channel, using current channel instead")
            channel = interaction.channel
            
        # Create and send the embed with the ticket button
        embed = discord.Embed(
            title="Support Tickets",
            description="Click the button below to create a support ticket",
            color=discord.Color.blue()
        )
        
        await channel.send(embed=embed, view=TicketView())
        await interaction.response.send_message(f"Ticket system setup complete in {channel.mention}!", ephemeral=True)
    
    async def generate_transcript(self, channel, ticket_id):
        """Generate an HTML transcript of the ticket conversation"""
        messages = []
        
        # Get all messages in the channel (up to 100 for simplicity)
        async for message in channel.history(limit=100, oldest_first=True):
            messages.append(message)
        
        # Create the HTML content
        html_content = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Ticket #{ticket_id} Transcript</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    margin: 0;
                    padding: 20px;
                    color: #333;
                    background-color: #f9f9f9;
                }}
                .container {{
                    max-width: 800px;
                    margin: 0 auto;
                    background-color: white;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    padding: 20px;
                }}
                .header {{
                    text-align: center;
                    padding-bottom: 20px;
                    border-bottom: 1px solid #eee;
                    margin-bottom: 20px;
                }}
                .message {{
                    padding: 10px 0;
                    border-bottom: 1px solid #f0f0f0;
                }}
                .message:last-child {{
                    border-bottom: none;
                }}
                .message-header {{
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 5px;
                }}
                .author {{
                    font-weight: bold;
                    color: #5865F2;
                }}
                .timestamp {{
                    color: #999;
                    font-size: 0.8em;
                }}
                .content {{
                    margin-left: 10px;
                }}
                .avatar {{
                    border-radius: 50%;
                    margin-right: 10px;
                }}
                .message-container {{
                    display: flex;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Ticket #{ticket_id} Transcript</h1>
                    <p>Generated on {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                </div>
        """
        
        # Add each message to the transcript
        for message in messages:
            avatar_url = message.author.display_avatar.url
            
            # Escape HTML special characters
            author_name = html.escape(message.author.display_name)
            content = html.escape(message.content) if message.content else "[No Text Content]"
            
            # Handle embeds
            if message.embeds:
                for embed in message.embeds:
                    if embed.title:
                        content += f"<br><strong>Embed Title: {html.escape(embed.title)}</strong>"
                    if embed.description:
                        content += f"<br>{html.escape(embed.description)}"
            
            # Format timestamp
            timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S")
            
            html_content += f"""
                <div class="message">
                    <div class="message-header">
                        <div class="author">{author_name}</div>
                        <div class="timestamp">{timestamp}</div>
                    </div>
                    <div class="message-container">
                        <img src="{avatar_url}" alt="Avatar" width="40" height="40" class="avatar">
                        <div class="content">{content}</div>
                    </div>
                </div>
            """
        
        # Close the HTML content
        html_content += """
            </div>
        </body>
        </html>
        """
        
        # Save the transcript
        filename = f"transcripts/ticket-{ticket_id}-{int(datetime.datetime.now().timestamp())}.html"
        with open(filename, 'w', encoding='utf-8') as file:
            file.write(html_content)
        
        return filename, html_content
    
    @app_commands.command(name="close", description="Close a ticket")
    async def close(self, interaction: discord.Interaction):
        # Check if this is a ticket channel
        ticket = self.bot.db.get_ticket(interaction.channel.id)
        
        if not ticket or ticket[3] == 'closed':
            return await interaction.response.send_message("This is not an open ticket channel!", ephemeral=True)
        
        # Close the ticket
        self.bot.db.close_ticket(interaction.channel.id)
        
        # Acknowledge the close command
        embed = discord.Embed(
            title="Ticket Closing",
            description=f"This ticket is now being closed by {interaction.user.mention}.\nGenerating transcript...",
            color=discord.Color.orange()
        )
        await interaction.response.send_message(embed=embed)
        
        # Get the ticket user ID and ticket ID
        ticket_id = ticket[0]
        user_id = ticket[1]
        user = await self.bot.fetch_user(user_id)
        
        # Generate transcript
        try:
            transcript_path, html_content = await self.generate_transcript(interaction.channel, ticket_id)
            
            # Create file object from HTML content
            transcript_file = discord.File(
                io.BytesIO(html_content.encode('utf-8')),
                filename=f"ticket-{ticket_id}-transcript.html"
            )
            
            # Send thank you message with transcript to user
            thank_you_embed = discord.Embed(
                title="Thank You For Using Our Ticket System!",
                description="Your ticket has been closed. Here's a transcript of your conversation for your records.",
                color=discord.Color.blue()
            )
            
            thank_you_embed.add_field(
                name="Ticket Information",
                value=f"Ticket ID: #{ticket_id}\nClosed on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            # Send DM with transcript
            try:
                await user.send(embed=thank_you_embed, file=transcript_file)
                await interaction.followup.send(f"Transcript sent to {user.mention}.")
            except discord.errors.Forbidden:
                await interaction.followup.send(f"Could not send transcript to {user.mention}. They may have DMs disabled.")
        
        except Exception as e:
            print(f"Error generating transcript: {e}")
            await interaction.followup.send(f"Error generating transcript: {e}")
        
        # Closing message
        closing_embed = discord.Embed(
            title="Ticket Closed",
            description=f"This ticket has been closed by {interaction.user.mention}. The channel will be deleted in 5 seconds.",
            color=discord.Color.red()
        )
        await interaction.channel.send(embed=closing_embed)
        
        # Wait before deleting
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete(reason=f"Ticket #{ticket_id} closed")
        except Exception as e:
            print(f"Error deleting channel: {e}")
            await interaction.channel.send(f"Error deleting channel: {e}")
    
    @app_commands.command(name="create", description="Create a new ticket manually")
    async def create(self, interaction: discord.Interaction):
        # Simulate clicking the button
        view = TicketView()
        await view.create_ticket(interaction, view.children[0])

# This is the setup function that Discord.py looks for
async def setup(bot):
    await bot.add_cog(Tickets(bot))
