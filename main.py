import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv
import discord
from discord.ext import commands, tasks
import config
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Render.com için Basit HTTP Sunucusu (Port Dinleyici)
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"WocsBot is alive!")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    logging.info(f"Web sunucusu {port} portunda baslatildi.")
    server.serve_forever()

# Web sunucusunu arka planda başlat
threading.Thread(target=run_web_server, daemon=True).start()

intents = discord.Intents.default()
intents.members = True
intents.presences = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

async def check_member_roles(member: discord.Member):
    if member.bot:
        return

    guild = member.guild
    double_boost_role = guild.get_role(config.DOUBLE_BOOST_ROLE_ID)
    status_role = guild.get_role(config.STATUS_ROLE_ID)
    tag_role = guild.get_role(config.TAG_ROLE_ID)

    # 1. BOOST KONTROLÜ
    if double_boost_role:
        is_boosting = member.premium_since is not None
        if is_boosting:
            if double_boost_role not in member.roles:
                try:
                    await member.add_roles(double_boost_role, reason="2x Boost Şartı Sağlandı")
                    logging.info(f"[BOOST] {member.display_name} kullanıcısına Boost rolü verildi.")
                except Exception as e:
                    pass
        else:
            if double_boost_role in member.roles:
                try:
                    await member.remove_roles(double_boost_role, reason="Boost Kaldirildi")
                    logging.info(f"[BOOST] {member.display_name} kullanıcısından Boost rolü alındı.")
                except Exception as e:
                    pass

    # 2. DURUM (CUSTOM STATUS) KONTROLÜ
    if status_role:
        has_status_text = False
        for activity in member.activities:
            if isinstance(activity, discord.CustomActivity):
                if activity.name and config.STATUS_TEXT in activity.name.lower():
                    has_status_text = True
                    break
                if activity.state and config.STATUS_TEXT in activity.state.lower():
                    has_status_text = True
                    break

        if has_status_text:
            if status_role not in member.roles:
                try:
                    await member.add_roles(status_role, reason=f"Durumda '{config.STATUS_TEXT}' var.")
                    logging.info(f"[DURUM] {member.display_name} kullanıcısına Durum Rolü verildi.")
                except Exception as e:
                    pass
        else:
            if status_role in member.roles:
                try:
                    await member.remove_roles(status_role, reason=f"Durumdan '{config.STATUS_TEXT}' kaldırıldı.")
                    logging.info(f"[DURUM] {member.display_name} kullanıcısından Durum Rolü alındı.")
                except Exception as e:
                    pass

    # 3. TAG KONTROLÜ
    if tag_role:
        name_to_check = f"{member.name} {member.display_name} {member.global_name or ''}".lower()
        has_tag = config.SERVER_TAG in name_to_check

        if has_tag:
            if tag_role not in member.roles:
                try:
                    await member.add_roles(tag_role, reason=f"Isminde '{config.SERVER_TAG}' var.")
                    logging.info(f"[TAG] {member.display_name} kullanıcısına Tag Rolü verildi.")
                except Exception as e:
                    pass
        else:
            if tag_role in member.roles:
                try:
                    await member.remove_roles(tag_role, reason=f"Isminden '{config.SERVER_TAG}' kaldırıldı.")
                    logging.info(f"[TAG] {member.display_name} kullanıcısından Tag Rolü alındı.")
                except Exception as e:
                    pass

@bot.event
async def on_ready():
    logging.info(f"Bot başarıyla giriş yaptı: {bot.user.name} ({bot.user.id})")
    print(f"Bot Aktif: {bot.user}")
    auto_scan_members.start()

@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    await check_member_roles(after)

@bot.event
async def on_presence_update(before: discord.Member, after: discord.Member):
    await check_member_roles(after)

@tasks.loop(minutes=5)
async def auto_scan_members():
    guild = bot.get_guild(config.GUILD_ID)
    if not guild:
        for g in bot.guilds:
            guild = g
            break
            
    if guild:
        for member in guild.members:
            if not member.bot:
                await check_member_roles(member)

@bot.command(name="sil", aliases=["temizle", "clear"])
@commands.has_permissions(manage_messages=True)
async def clear_messages(ctx, amount: int = 10):
    if amount <= 0:
        await ctx.send("❌ Lütfen 1'den büyük bir sayı girin.", delete_after=3)
        return

    try:
        deleted = await ctx.channel.purge(limit=amount + 1)
        confirm_msg = await ctx.send(f"🗑️ **{len(deleted) - 1}** adet mesaj başarıyla silindi.")
        await confirm_msg.delete(delay=3)
    except discord.Forbidden:
        await ctx.send("❌ Mesajları silmek için yeterli yetkim yok ('Mesajları Yönet' izni gerekli).")
    except discord.HTTPException as e:
        await ctx.send(f"❌ Mesajlar silinirken bir hata oluştu: {e}")

if __name__ == "__main__":
    if not config.BOT_TOKEN:
        print("HATA: BOT_TOKEN bilgisi bulunamadı!")
    else:
        bot.run(config.BOT_TOKEN)
