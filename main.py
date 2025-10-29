import discord
import asyncio
import aiohttp
from datetime import datetime
import os

# ==================== BOT DISCORD ====================
class UGPhoneBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        
        self.channel_id = 1432013262404190260  
        self.status_message_id = None
        self.check_url = "https://hoang.cloud/status_trial_ugphone"
        self.servers = {
            "Singapore": False,
            "Hongkong": False,
            "Japan": False,
            "Germany": False,
            "America": False
        }
        self.last_available = []
        self.auto_tag_enabled = True

    # Saat bot online
    async def on_ready(self):
        print(f'✅ {self.user} sudah online!')
        await self.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="Status UGPhone"))
        await self.setup_status_message()
        self.loop.create_task(self.monitor_servers())

    # Setup embed status awal
    async def setup_status_message(self):
        channel = self.get_channel(self.channel_id)
        if not channel:
            return
            
        async for message in channel.history(limit=50):
            if message.author == self.user and message.embeds:
                self.status_message_id = message.id
                break
        
        await self.update_status_message()

    # Update embed status
    async def update_status_message(self):
        channel = self.get_channel(self.channel_id)
        if not channel:
            return
            
        # Warna embed hijau jika ada stock, merah jika habis
        embed_color = 0x2ecc71 if any(self.servers.values()) else 0xe74c3c
        
        embed = discord.Embed(
            title="📱 Status Trial UGPhone",
            color=embed_color,
            timestamp=datetime.now()
        )
        
        status_lines = []
        for server, available in self.servers.items():
            checkbox = "🟢" if available else "🔴"
            status_lines.append(f"{checkbox} **{server}**")
        
        embed.add_field(name="🌍 Status Server UGPhone", value="\n".join(status_lines), inline=False)
        embed.add_field(name="ℹ️ Keterangan", value="🟢 Masih ada stok\n🔴 Stok habis", inline=False)
        embed.add_field(name="🔔 Auto Tag", value="✅ AKTIF" if self.auto_tag_enabled else "❌ NONAKTIF", inline=True)
        embed.add_field(name="🕐 Terakhir Diperbarui", value=f"{datetime.now().strftime('%H:%M • %d/%m/%Y')}", inline=True)
        embed.add_field(name="🔗 Link Cek Langsung", value=f"[Klik di sini untuk cek langsung]({self.check_url})", inline=False)
        embed.set_footer(text="UGPhone Auto Monitor • Railway 24/7")

        try:
            if self.status_message_id:
                message = await channel.fetch_message(self.status_message_id)
                await message.edit(embed=embed)
            else:
                message = await channel.send(embed=embed)
                self.status_message_id = message.id
        except Exception as e:
            print(f"Gagal update embed: {e}")

    # Monitor otomatis tiap 60 detik
    async def monitor_servers(self):
        await self.wait_until_ready()
        while not self.is_closed():
            try:
                await self.check_hoang_cloud()
                await self.update_status_message()

                available_servers = [s for s, a in self.servers.items() if a]
                
                # AUTO TAG JIKA ADA STOCK BARU
                if (available_servers != self.last_available and 
                    available_servers and 
                    self.auto_tag_enabled):
                    
                    channel = self.get_channel(self.channel_id)
                    if channel:
                        # Buat embed khusus notifikasi
                        notify_embed = discord.Embed(
                            title="🚨 TRIAL TERSEDIA! 🚨",
                            description="**Cepat claim sebelum habis!**",
                            color=0x00ff00,
                            timestamp=datetime.now()
                        )
                        
                        notify_embed.add_field(
                            name="🌍 Server Tersedia", 
                            value="\n".join([f"✅ **{server}**" for server in available_servers]), 
                            inline=False
                        )
                        notify_embed.add_field(
                            name="🔗 Link Cepat", 
                            value=f"[🎯 KLIK DISINI UNTUK CLAIM]({self.check_url})", 
                            inline=False
                        )
                        notify_embed.add_field(
                            name="⏰ Waktu", 
                            value=datetime.now().strftime('%H:%M • %d/%m/%Y'), 
                            inline=True
                        )
                        notify_embed.set_footer(text="UGPhone Auto Notifier")
                        
                        # Kirim tag everyone + embed
                        await channel.send("@everyone **🎉 ADA STOCK TRIAL! CEPAT CEK!**")
                        await channel.send(embed=notify_embed)
                        print(f"🔔 Auto tag dikirim untuk server: {available_servers}")
                
                self.last_available = available_servers.copy()

            except Exception as e:
                print(f"Monitor error: {e}")
            await asyncio.sleep(60)

    # Cek HTML dari hoang.cloud
    async def check_hoang_cloud(self):
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            async with aiohttp.ClientSession() as session:
                async with session.get(self.check_url, headers=headers, timeout=10) as resp:
                    if resp.status == 200:
                        html = await resp.text()
                        html_lower = html.lower()

                        # Deteksi "Còn máy" (ada stok) / "Hết máy" (habis)
                        # Singapore
                        if "singapore" in html_lower:
                            singapore_section = html_lower.split("singapore")[1]
                            self.servers["Singapore"] = "còn máy" in singapore_section
                        else:
                            self.servers["Singapore"] = False

                        # Hongkong
                        if "hong kong" in html_lower:
                            hongkong_section = html_lower.split("hong kong")[1]
                            self.servers["Hongkong"] = "còn máy" in hongkong_section
                        else:
                            self.servers["Hongkong"] = False

                        # Japan
                        if "japan" in html_lower:
                            japan_section = html_lower.split("japan")[1]
                            self.servers["Japan"] = "còn máy" in japan_section
                        else:
                            self.servers["Japan"] = False

                        # Germany
                        if "germany" in html_lower:
                            germany_section = html_lower.split("germany")[1]
                            self.servers["Germany"] = "còn máy" in germany_section
                        else:
                            self.servers["Germany"] = False

                        # America
                        if "america" in html_lower or "usa" in html_lower:
                            america_section = html_lower.split("america")[1] if "america" in html_lower else html_lower.split("usa")[1]
                            self.servers["America"] = "còn máy" in america_section
                        else:
                            self.servers["America"] = False

                        print("✅ Status terbaru:", self.servers)
        except Exception as e:
            print(f"Error cek hoang.cloud: {e}")
            for server in self.servers:
                self.servers[server] = False

    # Command manual di Discord
    async def on_message(self, message):
        if message.author == self.user:
            return
            
        if message.content.lower() == '!status':
            await self.check_hoang_cloud()
            await self.update_status_message()
            await message.reply("✅ Status berhasil diperbarui!")

        elif message.content.lower() == '!cek':
            await self.check_hoang_cloud()
            result = "**📋 Hasil Cek UGPhone Trial:**\n"
            for server, available in self.servers.items():
                result += f"{server}: {'🟢 ADA' if available else '🔴 HABIS'}\n"
            await message.reply(result)

        elif message.content.lower() == '!tag on':
            self.auto_tag_enabled = True
            await self.update_status_message()
            await message.reply("✅ **Auto Tag diaktifkan!** Bot akan tag @everyone ketika ada stock.")

        elif message.content.lower() == '!tag off':
            self.auto_tag_enabled = False
            await self.update_status_message()
            await message.reply("❌ **Auto Tag dimatikan!** Bot tidak akan tag ketika ada stock.")

        elif message.content.lower() == '!tag test':
            if self.auto_tag_enabled:
                channel = self.get_channel(self.channel_id)
                if channel:
                    await channel.send("@everyone **TEST TAG - Fitur auto tag aktif!** ✅")
                    await message.reply("✅ Test tag berhasil dikirim!")
            else:
                await message.reply("❌ Auto tag sedang dimatikan. Ketik `!tag on` untuk mengaktifkan.")

        elif message.content.lower() == '!help':
            help_embed = discord.Embed(title="🆘 Bantuan UGPhone Bot", color=0x3498db)
            help_embed.add_field(name="!status", value="Perbarui status display", inline=False)
            help_embed.add_field(name="!cek", value="Cek stock manual", inline=False)
            help_embed.add_field(name="!tag on/off", value="Aktif/matikan auto tag", inline=False)
            help_embed.add_field(name="!tag test", value="Test tag @everyone", inline=False)
            help_embed.add_field(name="!help", value="Tampilkan bantuan ini", inline=False)
            await message.reply(embed=help_embed)


# ==================== JALANKAN BOT ====================
if __name__ == "__main__":
    bot = UGPhoneBot()
    # Gunakan environment variable untuk token di Railway
    bot.run(os.getenv('BOT_TOKEN', "MTQzMjAxNjg2MzQ2NTgzMjYxMg.GOUQRg.j0cjnChe4aAVEaOJBlfesNyr302ksbXbT5F7Jw"))
