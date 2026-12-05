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

# Cache em memória para não repetir ofertas já postadas
itens_postados = set()

LISTA_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
]


def obter_headers(referer: str = "https://www.google.com.br/") -> dict:
    return {
        "User-Agent": random.choice(LISTA_USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": referer,
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "cross-site",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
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
    """Busca ofertas na Loja do Mecânico com aquecimento de sessão e diagnóstico completo."""
    loja = "Loja do Mecânico"
    home_url = "https://www.lojadomecanico.com.br/"
    urls_busca = [
        "https://www.lojadomecanico.com.br/categorias/ferramentas-eletricas",
        "https://www.lojadomecanico.com.br/busca?q=ferramentas",
        "https://www.lojadomecanico.com.br/categorias/maquinas-e-equipamentos"
    ]
    encontrados = []

    # Aquecimento de sessão acessando a página inicial para coletar cookies legítimos
    try:
        logger.info(f"[{loja}] Aquecendo sessão na página inicial...")
        async with session.get(home_url, headers=obter_headers(), timeout=25) as resp_home:
            logger.info(f"[{loja}] Home Status: {resp_home.status}")
        await asyncio.sleep(random.uniform(3.0, 6.0))
    except Exception as e:
        logger.warning(f"[{loja}] Falha no aquecimento da home: {e}")

    for url in urls_busca:
        tentativas = 3
        sucesso = False
        html = ""

        while tentativas > 0 and not sucesso:
            await asyncio.sleep(random.uniform(2.5, 5.5))
            logger.info(f"[{loja}] Acessando (Tentativa {4 - tentativas}/3): {url}")
            try:
                headers = obter_headers(referer=home_url)
                async with session.get(url, headers=headers, timeout=30) as resp:
                    html = await resp.text()
                    logger.info(f"[{loja}] Status HTTP: {resp.status} | Tamanho HTML: {len(html)} bytes")

                    if resp.status == 200:
                        if "radware" not in html.lower() and "bot manager captcha" not in html.lower():
                            sucesso = True
                        else:
                            logger.warning(f"[{loja}] Bloqueio Radware Bot Manager Captcha detectado!")
                    else:
                        logger.warning(f"[{loja}] Erro HTTP {resp.status}")
            except Exception as e:
                logger.error(f"[{loja}] Exceção na requisição: {e}")

            tentativas -= 1
            if not sucesso and tentativas > 0:
                espera_erro = random.randint(12, 22)
                logger.info(f"[{loja}] Aguardando {espera_erro}s antes de nova tentativa...")
                await asyncio.sleep(espera_erro)

        if not sucesso:
            logger.error(f"[{loja}] Acesso bloqueado após todas as tentativas em {url}")
            continue

        soup = BeautifulSoup(html, "html.parser")
        cards = (
            soup.select("[data-testid='product-card']")
            or soup.select(".product-card")
            or soup.select(".item-product")
            or soup.select("li.product")
            or soup.select("article")
        )
        logger.info(f"[{loja}] Total de cards brutos identificados na página: {len(cards)}")

        if not cards:
            page_title = soup.title.string.strip() if soup.title and soup.title.string else "Sem título"
            logger.warning(f"[{loja}] Nenhum card encontrado! Título da página retornada: '{page_title}'")
            continue

        for idx, card in enumerate(cards[:15], start=1):
            el_titulo = (
                card.select_one("h2")
                or card.select_one("h3")
                or card.select_one(".product-name")
                or card.select_one("[title]")
            )
            titulo = ""
            if el_titulo:
                titulo = el_titulo.get("title") or el_titulo.get_text(strip=True)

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

            el_link = card.select_one("a[href]")
            href = el_link["href"] if el_link else ""
            if href.startswith("/"):
                href = f"https://www.lojadomecanico.com.br{href}"

            logger.info(
                f"[{loja}] Item #{idx:02d} -> Título: '{titulo[:55]}' | "
                f"Preço lido: '{texto_preco}' (R$ {preco:.2f})"
            )

            if not titulo or preco <= 0 or not href:
                logger.info(f"[{loja}]   ↳ Ignorado: dados incompletos.")
                continue

            if preco < PRECO_MINIMO:
                logger.info(f"[{loja}]   ↳ Ignorado: abaixo de R$ {PRECO_MINIMO:.2f}.")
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
    await asyncio.sleep(5)

    while True:
        logger.info("==================================================")
        logger.info(f"Iniciando nova varredura nas plataformas (Filtro mínimo: R$ {PRECO_MINIMO:.2f})...")

        fila_postagem = []
        cookie_jar = aiohttp.CookieJar(unsafe=True)
        async with aiohttp.ClientSession(cookie_jar=cookie_jar) as session:
            itens_mecanico = await varrer_loja_do_mecanico(session)
            fila_postagem.extend(itens_mecanico)

        logger.info(f"Varredura concluída. Itens na fila para postar: {len(fila_postagem)}")

        for item in fila_postagem[:3]:
            await publicar_no_telegram(bot, item)
            await asyncio.sleep(random.randint(10, 20))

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
