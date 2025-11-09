import discord
from discord.ext import commands
import asyncio

# ⚠️ هام: تفعيل Intents المطلوبة
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

# 🔑 ضع توكن البوت هنا!
BOT_TOKEN = "MTM3MzgxOTkxNDA5MTEwNjM4NQ.Gtulz_.C-WR2JWxiKtQ2FzCaHGvWnaDBkJSsrmTQRTIzg" 

# ----------------------------------------------------
# 1. كلاس القائمة المنسدلة (Ticket Select)
# ----------------------------------------------------

class TicketSelect(discord.ui.Select):
    def __init__(self):
        # تعريف خيارات القائمة المنسدلة
        options = [
            discord.SelectOption(label="دعم عام", description="للاستفسارات العامة أو المساعدة البسيطة.", emoji="❓"),
            discord.SelectOption(label="مشكلة تقنية", description="لأي مشكلة تواجهك داخل السيرفر أو البوتات.", emoji="⚙️"),
            discord.SelectOption(label="إبلاغ عن مخالفة", description="للإبلاغ عن مستخدم أو محتوى مخالف.", emoji="🚨"),
            discord.SelectOption(label="اقتراح/ملاحظة", description="لتقديم اقتراح لتطوير السيرفر.", emoji="💡")
        ]
        
        super().__init__(
            placeholder="اختر نوع الدعم المطلوب...", # النص الذي يظهر قبل الاختيار
            min_values=1,
            max_values=1,
            options=options,
            custom_id="ticket_select_menu"
        )

    async def callback(self, interaction: discord.Interaction):
        """
        يتم استدعاؤه عند اختيار المستخدم لأحد الخيارات.
        """
        await interaction.response.defer(ephemeral=True) # تأجيل الاستجابة مؤقتاً
        
        guild = interaction.guild
        member = interaction.user
        selected_reason = self.values[0] # القيمة التي اختارها المستخدم (مثل "مشكلة تقنية")
        
        # 1. التحقق من عدم وجود تكت مفتوح مسبقاً
        existing_ticket = discord.utils.get(guild.text_channels, name=f'تكت-{member.name.lower()}')
        if existing_ticket:
            await interaction.followup.send(
                f"لديك بالفعل تكت مفتوح: {existing_ticket.mention}. يرجى إغلاقه أولاً.", 
                ephemeral=True
            )
            return

        # 2. إنشاء الفئة (Category) إذا لم تكن موجودة
        category = discord.utils.get(guild.categories, name="Tickets")
        if category is None:
            category = await guild.create_category("Tickets")

        # 3. تحديد الأذونات (Permissions)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False), 
            member: discord.PermissionOverwrite(read_messages=True, send_messages=True), 
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }

        try:
            # 4. إنشاء القناة مع تضمين سبب التكت في اسمها (للتنظيم)
            channel_name_suffix = selected_reason.split()[0] # نأخذ أول كلمة فقط من السبب
            ticket_channel = await guild.create_text_channel(
                name=f'{channel_name_suffix}-{member.name}',
                category=category,
                overwrites=overwrites
            )

            # 5. إرسال رسالة الترحيب في قناة التكت
            await ticket_channel.send(
                f'مرحباً {member.mention}! نوع التكت: **{selected_reason}**\n\n'
                'يرجى وصف مشكلتك بالتفصيل الآن.'
            )
            
            # 6. إبلاغ المستخدم
            await interaction.followup.send(f'تم إنشاء تكتك: {ticket_channel.mention}', ephemeral=True)
            
        except discord.Forbidden:
            await interaction.followup.send('عذراً، ليس لدي الأذونات الكافية لإنشاء قنوات.', ephemeral=True)


# ----------------------------------------------------
# 2. كلاس الـ View (وعاء القائمة المنسدلة)
# ----------------------------------------------------

class TicketSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None) # timeout=None يعني أن الـ View سيظل متاحاً بعد إعادة تشغيل البوت
        self.add_item(TicketSelect())


# ----------------------------------------------------
# 3. أوامر البوت
# ----------------------------------------------------

@bot.event
async def on_ready():
    """يتم تشغيله عند اتصال البوت بنجاح"""
    print('--------------------------------')
    print(f'البوت جاهز. تم تسجيل الدخول باسم: {bot.user}')
    print('--------------------------------')
    # تأكد من إضافة الـ View الدائم عند تشغيل البوت
    bot.add_view(TicketSelectView())


@bot.command(name='setup_ticket_panel')
@commands.has_permissions(manage_channels=True)
async def setup_ticket_panel(ctx):
    """ينشر رسالة Embed مع القائمة المنسدلة."""
    
    embed = discord.Embed(
        title="SUPPORT NOVA ",
        description="يرجى اختيار نوع الدعم الذي تحتاجه من القائمة المنسدلة أدناه لفتح تكت جديد.",
        color=0x2ecc71 # لون أخضر
    )
    
    # إرسال الرسالة مع الـ View الذي يحتوي على القائمة المنسدلة
    await ctx.send(embed=embed, view=TicketSelectView())
    await ctx.message.delete()


@bot.command(name='close')
async def close_ticket(ctx):
    """يغلق قناة التكت ويحذفها."""
    
    # التحقق من أن الأمر تم إصداره في قناة تكت
    if ctx.channel.name.startswith(('تكت-', 'ticket-', 'دعم-', 'مشكلة-', 'إبلاغ-', 'اقتراح-')):
        await ctx.send('جارٍ إغلاق التكت وحذف القناة خلال 5 ثوانٍ...')
        await asyncio.sleep(5)
        await ctx.channel.delete(reason=f"تم إغلاق التكت بواسطة {ctx.author}")
    else:
        await ctx.send('هذا الأمر يعمل فقط داخل قنوات التكت.')

# تشغيل البوت
if __name__ == '__main__':
    bot.run(BOT_TOKEN)
