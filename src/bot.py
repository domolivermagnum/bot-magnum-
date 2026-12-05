import os
import re
import asyncio
import random
import logging
from datetime import datetime
import aiohttp
from aiohttp import web
from bs4 import BeautifulSoup
from google import genai
from telegram import Bot
from telegram.constants import ParseMode

# Configuração de Logs detalhados
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("BotMagnum")

# Variáveis de Ambiente
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CANAL_ID = os.getenv("CANAL_ID")  # Ex: @achadosmagnum ou -100...
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PORT = int(os.getenv("PORT", 10000))

# Filtros e Configurações
PRECO_MINIMO = float(os.getenv("PRECO_MINIMO", 300.0))
INTERVALO_MINUTOS = int(os.getenv("INTERVALO_MINUTOS", 58))

# Inicialização do cliente Gemini (SDK google-genai)
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Cache em memória para não repetir ofertas já postadas enquanto o container estiver vivo
itens_postados = set()

HEADERS_NAVEGADOR = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.google.com.br/"
}


def extrair_valor_float(texto_preco: str) -> float:
    """Converte strings como 'R$ 1.299,90' ou '1299.90' em float."""
    if not texto_preco:
        return 0.0
    limpo = re.sub(r"[^\d,\.]", "", texto_preco)
    if "," in limpo and "." in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        return 0.0


async def gerar_copy_oferta(titulo: str, preco: float, loja: str) -> str:
    """Usa o Gemini para criar uma chamada persuasiva e limpa para o Telegram."""
    preco_formatado = f"R$ {preco:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    fallback = (
        f"🔥 <b>ACHADO {loja.upper()}</b>\n\n"
        f"🛠️ <b>{titulo}</b>\n\n"
        f"💰 Por: <b>{preco_formatado}</b>\n"
        f"⚠️ <i>Preço sujeito a alteração a qualquer momento!</i>"
    )

    if not client:
        return fallback

    prompt = (
        f"Crie uma postagem curta, direta e persuasiva para um canal de ofertas no Telegram.\n"
        f"Produto: {titulo}\n"
        f"Preço: {preco_formatado}\n"
        f"Loja: {loja}\n"
        f"Regras: Use no máximo 4 linhas, destaque o benefício/oportunidade, use HTML básico "
        f"(apenas <b> e <i>), sem hashtags exageradas e sem inventar descontos falsos."
    )

    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-2.5-flash",
            contents=prompt,
        )
        if response and response.text:
            return response.text.strip()
    except Exception as e:
        logger.warning(f"Falha ao gerar copy com Gemini (usando padrão): {e}")

    return fallback


async def varrer_loja_do_mecanico(session: aiohttp.ClientSession) -> list[dict]:
    """Busca ofertas na Loja do Mecânico com diagnóstico completo no log."""
    loja = "Loja do Mecânico"
    urls_busca = [
        "https://www.lojadomecanico.com.br/busca?q=ferramentas",
        "https://www.lojadomecanico.com.br/categorias/ferramentas-eletricas"
    ]
    encontrados = []

    for url in urls_busca:
        logger.info(f"[{loja}] Acessando: {url}")
        try:
            async with session.get(url, headers=HEADERS_NAVEGADOR, timeout=25) as resp:
                html = await resp.text()
                logger.info(f"[{loja}] Status HTTP: {resp.status} | Tamanho HTML: {len(html)} bytes")

                if resp.status != 200:
                    logger.warning(f"[{loja}] Bloqueio ou erro HTTP {resp.status}. Trecho: {html[:200]!r}")
                    continue

                soup = BeautifulSoup(html, "html.parser")

                # Seletores variados para capturar cards de produtos mesmo se o layout mudar
                cards = (
                    soup.select("[data-testid='product-card']")
                    or soup.select(".product-card")
                    or soup.select(".item-product")
                    or soup.select("li.product")
                    or soup.select("article")
                )
                logger.info(f"[{loja}] Total de cards brutos identificados na página: {len(cards)}")

                if not cards:
                    # Log de diagnóstico para ver o título da página (ex: Cloudflare / Captcha)
                    page_title = soup.title.string.strip() if soup.title and soup.title.string else "Sem título"
                    logger.warning(f"[{loja}] Nenhum card encontrado! Título da página retornada: '{page_title}'")
                    continue

                for idx, card in enumerate(cards[:15], start=1):
                    # Busca título
                    el_titulo = (
                        card.select_one("h2")
                        or card.select_one("h3")
                        or card.select_one(".product-name")
                        or card.select_one("[title]")
                    )
                    titulo = ""
                    if el_titulo:
                        titulo = el_titulo.get("title") or el_titulo.get_text(strip=True)

                    # Busca preço (tenta seletores específicos ou regex R$ no texto do card)
                    el_preco = (
                        card.select_one(".best-price")
                        or card.select_one(".price-box")
                        or card.select_one("[class*='price']")
                        or card.select_one("[class*='valor']")
                    )
                    texto_preco = el_preco.get_text(" ", strip=True) if el_preco else ""
                    if "R$" not in texto_preco:
                        match_rs = re.search(r"R\$\s*[\d\.,]+", card.get_text(" ", strip=True))
                        if match_rs:
                            texto_preco = match_rs.group(0)

                    preco = extrair_valor_float(texto_preco)

                    # Busca link
                    el_link = card.select_one("a[href]")
                    href = el_link["href"] if el_link else ""
                    if href.startswith("/"):
                        href = f"https://www.lojadomecanico.com.br{href}"

                    logger.info(
                        f"[{loja}] Item #{idx:02d} -> Título: '{titulo[:55]}' | "
                        f"Preço lido: '{texto_preco}' (R$ {preco:.2f})"
                    )

                    if not titulo or preco <= 0 or not href:
                        logger.info(f"[{loja}]   ↳ Ignorado: dados incompletos (título/preço/link).")
                        continue

                    if preco < PRECO_MINIMO:
                        logger.info(f"[{loja}]   ↳ Ignorado: abaixo do mínimo (R$ {PRECO_MINIMO:.2f}).")
                        continue

                    if href in itens_postados:
                        logger.info(f"[{loja}]   ↳ Ignorado: já postado anteriormente.")
                        continue

                    logger.info(f"[{loja}]   ✅ APROVADO PARA FILA DE POSTAGEM!")
                    encontrados.append({
                        "loja": loja,
                        "titulo": titulo.strip(),
                        "preco": preco,
                        "url": href
                    })

        except Exception as e:
            logger.error(f"[{loja}] Erro durante varredura em {url}: {e}")

    return encontrados


async def publicar_no_telegram(bot: Bot, item: dict) -> bool:
    """Formata e envia a oferta para o canal do Telegram."""
    if not CANAL_ID:
        logger.error("CANAL_ID não configurado nas variáveis de ambiente do Render!")
        return False

    try:
        copy = await gerar_copy_oferta(item["titulo"], item["preco"], item["loja"])
        mensagem = f"{copy}\n\n🛒 <a href='{item['url']}'>Conferir oferta na {item['loja']}</a>"

        await bot.send_message(
            chat_id=CANAL_ID,
            text=mensagem,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=False
        )
        itens_postados.add(item["url"])
        logger.info(f"🚀 PUBLICADO COM SUCESSO no canal {CANAL_ID}: {item['titulo'][:50]}")
        return True
    except Exception as e:
        logger.error(f"❌ Erro ao publicar no Telegram ({CANAL_ID}): {e}")
        return False


async def loop_varredura():
    """Loop principal que executa as varreduras e publica os itens aprovados."""
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_TOKEN não encontrado! Verifique as Environment Variables no Render.")
        return

    bot = Bot(token=TELEGRAM_TOKEN)
    await asyncio.sleep(3)

    while True:
        logger.info("==================================================")
        logger.info(f"Iniciando nova varredura nas plataformas (Filtro mínimo: R$ {PRECO_MINIMO:.2f})...")

        fila_postagem = []
        async with aiohttp.ClientSession() as session:
            itens_mecanico = await varrer_loja_do_mecanico(session)
            fila_postagem.extend(itens_mecanico)

        logger.info(f"Varredura concluída. Itens na fila para postar: {len(fila_postagem)}")

        # Publica até 3 itens por ciclo com pequeno intervalo para não dar flood
        for item in fila_postagem[:3]:
            await publicar_no_telegram(bot, item)
            await asyncio.sleep(random.randint(8, 15))

        logger.info(f"Próxima varredura em {INTERVALO_MINUTOS} minutos.")
        await asyncio.sleep(INTERVALO_MINUTOS * 60)


async def health_check(request):
    """Endpoint simples para manter o Web Service do Render saudável."""
    return web.Response(text="Bot Magnum ativo e operando.")


async def main():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info(f"Servidor web iniciado na porta {PORT}")

    await loop_varredura()


if __name__ == "__main__":
    asyncio.run(main())
