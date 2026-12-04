import json
import logging
import os
from pathlib import Path
from aiohttp import web
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Carrega o config.json que está na raiz do repositório (um nível acima da pasta src)
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Olá! Bot Magnum online e pronto para ajudar.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    user_text = update.message.text
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    try:
        response = client.models.generate_content(
            model=CONFIG.get("gemini_model", "gemini-2.5-flash"),
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=CONFIG.get("system_instruction"),
                temperature=CONFIG.get("temperature", 0.7),
                max_output_tokens=CONFIG.get("max_output_tokens", 2048),
            ),
        )
        reply = response.text or "Não consegui gerar uma resposta no momento."
    except Exception as e:
        logger.error("Erro ao consultar o Gemini: %s", e)
        reply = "Ocorreu um erro ao processar sua mensagem. Tente novamente em instantes."

    # Divide respostas muito longas para respeitar o limite de 4096 caracteres do Telegram
    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i : i + 4000])


async def health_check(request: web.Request) -> web.Response:
    return web.Response(text="Bot Magnum OK")


async def run_bot() -> None:
    if not TELEGRAM_TOKEN or not GEMINI_API_KEY:
        raise RuntimeError("Defina TELEGRAM_TOKEN e GEMINI_API_KEY nas variáveis de ambiente.")

    # Servidor HTTP leve para manter o serviço ativo no Render
    app_web = web.Application()
    app_web.router.add_get("/", health_check)
    runner = web.AppRunner(app_web)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Servidor web escutando na porta %s", port)

    # Inicializa o bot do Telegram
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    await application.initialize()
    await application.start()
    await application.updater.start_polling(drop_pending_updates=True)
    logger.info("Bot Magnum iniciado com sucesso.")

    try:
        while True:
            await __import__("asyncio").sleep(3600)
    finally:
        await application.updater.stop()
        await application.stop()
        await application.shutdown()
        await runner.cleanup()


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_bot())
