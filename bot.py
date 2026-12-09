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

# ========== SEGURANÇA DE ARQUIVOS ==========

ARQUIVOS_PERMITIDOS = {
    # Imagens
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".jfif": {"image/jpeg"},
    ".png": {"image/png"},
    ".gif": {"image/gif"},
    ".webp": {"image/webp"},
    ".avif": {"image/avif"},

    # Vídeos
    ".mp4": {"video/mp4"},
    ".mov": {"video/quicktime"},
    ".webm": {"video/webm"},
    ".m4v": {"video/x-m4v", "video/mp4"},

    # Áudios
    ".mp3": {"audio/mpeg", "audio/mp3"},
    ".wav": {"audio/wav", "audio/x-wav", "audio/wave"},
    ".ogg": {"audio/ogg", "application/ogg"},
    ".opus": {"audio/opus", "audio/ogg"},
    ".flac": {"audio/flac", "audio/x-flac"},
    ".aac": {"audio/aac", "audio/x-aac"},
    ".m4a": {"audio/mp4", "audio/x-m4a"},
    ".wma": {"audio/x-ms-wma"},
    ".aiff": {"audio/aiff", "audio/x-aiff"},
    ".aif": {"audio/aiff", "audio/x-aiff"},
    ".mid": {"audio/midi", "audio/x-midi"},
    ".midi": {"audio/midi", "audio/x-midi"},

    # Torrents
    ".torrent": {"application/x-bittorrent"},
}

# ===========================================

intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)

# ========== KEEP ALIVE (Render) ==========

web_server_started = False

async def keep_alive(request):
    return web.Response(text="Bot online!")

async def start_web_server():
    global web_server_started

    if web_server_started:
        return

    app = web.Application()
    app.router.add_get("/", keep_alive)

    runner = web.AppRunner(app)
    await runner.setup()

    port = int(os.getenv("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)

    await site.start()
    web_server_started = True

    print(f"🌐 Servidor web rodando na porta {port}")

# ========================================


@bot.event
async def on_ready():
    print(f'🤖 Bot conectado como {bot.user}')

    # Inicia o servidor web em segundo plano
    asyncio.create_task(start_web_server())


@bot.event
async def on_message(message):

    # Ignora mensagens do próprio bot
    if message.author == bot.user:
        return

    # ========== VERIFICAÇÃO DE ARQUIVOS ==========

    for arquivo in message.attachments:

        nome = arquivo.filename
        extensao = os.path.splitext(nome)[1].lower()
        tipo_mime = (arquivo.content_type or "").lower().split(";")[0].strip()

        tipos_aceitos = ARQUIVOS_PERMITIDOS.get(extensao)

        # PNG sempre permitido
        if extensao == ".png":
            permitido = True

        # Torrent permitido mesmo com MIME vazio
        elif extensao == ".torrent":
            permitido = (
                not tipo_mime
                or tipo_mime in tipos_aceitos
            )

        # Demais formatos
        else:
            permitido = (
                tipos_aceitos is not None
                and (
                    not tipo_mime
                    or tipo_mime in tipos_aceitos
                )
            )

        if not permitido:

            print(
                f"🚨 ARQUIVO BLOQUEADO | "
                f"Usuário: {message.author} | "
                f"Arquivo: {nome} | "
                f"Canal: {message.channel}"
            )

            try:
                await message.delete()

                await message.channel.send(
                    f"⚠️ {message.author.mention}, seu arquivo foi removido!\n"
                    f"Este servidor permite somente imagens, vídeos, áudios e torrents.",
                    delete_after=10
                )

            except discord.Forbidden:
                print(
                    "❌ ERRO: O bot não tem permissão "
                    "para excluir mensagens neste canal."
                )

            except discord.HTTPException as e:
                print(f"❌ Erro ao excluir mensagem: {e}")

            return

    # =============================================

    # ========== INTELIGÊNCIA ARTIFICIAL ==========

    if bot.user in message.mentions:

        user_message = message.content.replace(
            f'<@{bot.user.id}>', ''
        ).replace(
            f'<@!{bot.user.id}>', ''
        ).strip()

        if not user_message:
            user_message = "Oi! Como posso te ajudar hoje?"

        try:
            response = client_ai.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "Você é Lucia, uma assistente mulher, porém fala um pouco de palavrão. Responda sempre em até 400 caracteres."
                    },
                    {
                        "role": "user",
                        "content": user_message
                    }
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
            await message.reply(
                "Desculpa, tive um probleminha agora... Tenta de novo!"
            )

    # =============================================


bot.run(DISCORD_TOKEN)
