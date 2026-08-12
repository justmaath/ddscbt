import os
import discord
from openai import OpenAI
from dotenv import load_dotenv
from aiohttp import web
import asyncio

load_dotenv()

# Configurações
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

# Cliente DeepSeek
client_ai = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)

# ========== KEEP ALIVE (Render) ==========
async def keep_alive(request):
    return web.Response(text="Bot online!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", keep_alive)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"🌐 Servidor web rodando na porta {port}")
# ========================================

@bot.event
async def on_ready():
    print(f'🤖 Bot conectado como {bot.user}')
    # Inicia o servidor web em segundo plano
    asyncio.create_task(start_web_server())

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if bot.user in message.mentions:
        user_message = message.content.replace(f'<@{bot.user.id}>', '').replace(f'<@!{bot.user.id}>', '').strip()
       
        if not user_message:
            user_message = "Oi! Como posso te ajudar hoje?"

        try:
            response = client_ai.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "Você é uma assistente mulher, porém fala muito palavrão. Responda sempre em até 400 caracteres."},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=150,
                temperature=0.7,
            )
           
            ai_reply = response.choices[0].message.content.strip()
           
            if len(ai_reply) > 400:
                ai_reply = ai_reply[:397] + "..."
           
            await message.reply(ai_reply)
           
        except Exception as e:
            print(f"Erro: {e}")
            await message.reply("Desculpa, tive um probleminha agora... Tenta de novo!")

bot.run(DISCORD_TOKEN)

