import asyncio
import discord
import os  # Standard Python library to read environment variables

# ─── INTENTS SETUP (REQUIRED BY DISCORD) ───
intents = discord.Intents.default()
intents.members = True          # Required to track who reacts and manage their roles
intents.message_content = True  # Required to see messages and reactions properly
intents.presences = True        # Required to match your Developer Portal intent settings

client = discord.Client(intents=intents)

# ─── CONFIGURATION ───
# This pulls the hidden token securely from Render's settings
TOKEN = os.environ.get('TOKEN')

# Your Server ID remains the same
GUILD_ID = 1518208182177239120

# Track the generated setup messages to listen for reactions
menu_messages = {}

@client.event
async def on_ready():
    print(f"🚀 Reaction Roles Bot is now online as {client.user}!")
    
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("❌ Error: Server not found.")
        return

    # ─── STEP 1: CREATE THE ROLES CHANNEL WITH PERMISSIONS ───
    everyone_role = guild.default_role
    channel_permissions = {
        everyone_role: discord.PermissionOverwrite(
            read_messages=True, 
            send_messages=False, 
            add_reactions=False  # Prevents users from adding random non-setup emojis
        )
    }

    # Find or create the channel
    channel = discord.utils.get(guild.text_channels, name="get-roles")
    if not channel:
        channel = await guild.create_text_channel(
            name="🎭┃get-roles", 
            overwrites=channel_permissions,
            topic="🎭 React below to claim your roles and customize your profile!"
        )
        print(f"✅ Created channel: {channel.name}")
    else:
        print("ℹ️ Using existing #get-roles channel.")
        await channel.purge() # Clear previous configuration messages to avoid duplication

    # ─── STEP 2: DEFINE THE QUESTIONS & REACTIONS ───
    # We find the role objects dynamically from your server by their exact names
    role_map = {
        "🪐": discord.utils.get(guild.roles, name="🪐┃Male"),
        "🌸": discord.utils.get(guild.roles, name="🌸┃Female"),
        "✨": discord.utils.get(guild.roles, name="✨┃Other"),
        "📢": discord.utils.get(guild.roles, name="📢┃Announcement Ping"),
        "🎁": discord.utils.get(guild.roles, name="🎁┃Giveaway Ping"),
        "👀": discord.utils.get(guild.roles, name="👀┃Sneak Peek Ping")
    }

    # Format the interactive question menus
    menus = [
        {
            "text": "╔════════════════════════════════════════╗\n║         🪐 WHAT IS YOUR GENDER? 🌸      ║\n╚════════════════════════════════════════╝\n\n> React underneath to display your identity profile on your card.\n\n🪐 ┃ **Male**\n🌸 ┃ **Female**\n✨ ┃ **Other**",
            "emojis": ["🪐", "🌸", "✨"],
            "single_choice": True, # User can only have ONE of these at a time
            "group_emojis": ["🪐", "🌸", "✨"]
        },
        {
            "text": "╔════════════════════════════════════════╗\n║       📢 CHOOSE YOUR NOTIFICATIONS 🎁    ║\n╚════════════════════════════════════════╝\n\n> Select what you want to be pinged for inside the studio.\n\n📢 ┃ **Announcements**\n🎁 ┃ **Giveaways**\n👀 ┃ **Sneak Peeks & Leaks**",
            "emojis": ["📢", "🎁", "👀"],
            "single_choice": False, # User can select multiple choices
            "group_emojis": []
        }
    ]

    # Send messages and add tracking reactions
    for menu in menus:
        msg = await channel.send(menu["text"])
        menu_messages[msg.id] = menu
        
        for emoji in menu["emojis"]:
            await msg.add_reaction(emoji)
            await asyncio.sleep(0.3)
            
    print("✨ All reaction menus successfully deployed into the channel.")


# ─── STEP 3: REACTION ADDED LIFECYCLE (GIVE ROLE) ───
@client.event
async def on_raw_reaction_add(payload):
    # Ignore the bot's own reactions
    if payload.user_id == client.user.id:
        return
        
    if payload.message_id in menu_messages:
        menu = menu_messages[payload.message_id]
        emoji_str = str(payload.emoji)
        
        if emoji_str in menu["emojis"]:
            guild = client.get_guild(payload.guild_id)
            member = guild.get_member(payload.user_id)
            
            # Find the role that goes with this emoji name
            target_role = discord.utils.get(guild.roles, name=[r.name for r in guild.roles if r.name.startswith(emoji_str)][0])
            
            if target_role:
                # If this question only allows a single choice, remove the other choices first
                if menu["single_choice"]:
                    for other_emoji in menu["group_emojis"]:
                        if other_emoji != emoji_str:
                            old_role = discord.utils.get(guild.roles, name=[r.name for r in guild.roles if r.name.startswith(other_emoji)][0])
                            if old_role in member.roles:
                                await member.remove_roles(old_role)
                                # Remove the user's reaction visually from the old choices
                                msg = await client.get_channel(payload.channel_id).fetch_message(payload.message_id)
                                await msg.remove_reaction(other_emoji, member)

                # Add the new role
                await member.add_roles(target_role)
                print(f"Assigning role {target_role.name} -> {member.display_name}")


# ─── STEP 4: REACTION REMOVED LIFECYCLE (TAKE ROLE) ───
@client.event
async def on_raw_reaction_remove(payload):
    if payload.message_id in menu_messages:
        menu = menu_messages[payload.message_id]
        emoji_str = str(payload.emoji)
        
        if emoji_str in menu["emojis"]:
            guild = client.get_guild(payload.guild_id)
            member = guild.get_member(payload.user_id)
            
            target_role = discord.utils.get(guild.roles, name=[r.name for r in guild.roles if r.name.startswith(emoji_str)][0])
            if target_role and target_role in member.roles:
                await member.remove_roles(target_role)
                print(f"Removing role {target_role.name} <- {member.display_name}")

# Run the persistent listener bot
client.run(TOKEN)
