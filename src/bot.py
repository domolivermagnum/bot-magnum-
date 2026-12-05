import os
import re
import time
import hmac
import json
import hashlib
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

# Variáveis de Ambiente (Render)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CANAL_ID = os.getenv("CANAL_ID")  # Ex: @achadosmagnum ou -100...
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PORT = int(os.getenv("PORT", 10000))

# Credenciais Shopee Afiliados (caso configuradas no Render)
SHOPEE_APP_ID = os.getenv("SHOPEE_APP_ID", "").strip()
SHOPEE_SECRET = os.getenv("SHOPEE_SECRET", "").strip()

# Filtros e Configurações
PRECO_MINIMO = float(os.getenv("PRECO_MINIMO", 50.0))
INTERVALO_MINUTOS = int(os.getenv("INTERVALO_MINUTOS", 45))

# Inicialização do cliente Gemini
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Cache em memória para não repetir ofertas já postadas
itens_postados = set()

TERMOS_BUSCA_SHOPEE = [
    "parafusadeira furadeira impacto",
    "caixa de ferramentas completa",
    "chave catraca jogo soquetes",
    "multimetro digital profissional",
    "lavadora de alta pressao",
    "compressor de ar portatil",
    "esmerilhadeira angular",
    "serra circular eletrica",
    "kit ferramentas mecanico",
    "smartwatch gps esportivo",
    "fone bluetooth cancelamento ruido"
]

HEADERS_NAVEGADOR = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}


async def gerar_copy_oferta(titulo: str, preco: float, loja: str, desconto: str = "") -> str:
    """Usa o Gemini para criar uma chamada persuasiva e limpa para o Telegram."""
    preco_formatado = f"R$ {preco:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    tag_desc = f" ({desconto})" if desconto else ""

    fallback = (
        f"🔥 <b>ACHADO {loja.upper()}</b>{tag_desc}\n\n"
        f"🛒 <b>{titulo}</b>\n\n"
        f"💰 Por apenas: <b>{preco_formatado}</b>\n"
        f"⚠️ <i>Estoque e preço sujeitos a alteração a qualquer momento!</i>"
    )

    if not client:
        return fallback

    prompt = (
        f"Crie uma postagem curta, direta e persuasiva para um canal de ofertas no Telegram.\n"
        f"Produto: {titulo}\n"
        f"Preço: {preco_formatado}\n"
        f"Desconto/Destaque: {desconto or 'Oferta selecionada'}\n"
        f"Loja: {loja}\n"
        f"Regras: Use no máximo 4 linhas, destaque o custo-benefício, use HTML básico "
        f"(apenas <b> e <i>), sem hashtags exageradas e sem inventar valores."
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


async def buscar_shopee_api_oficial(session: aiohttp.ClientSession, termo: str) -> list[dict]:
    """Consulta a API GraphQL Oficial de Afiliados da Shopee Brasil."""
    url = "https://open-api.affiliate.shopee.com.br/graphql"
    timestamp = int(time.time())

    query_graphql = """
    query GetProducts($keyword: String!) {
      productOfferV2(keyword: $keyword, listType: 0, sortType: 2, page: 1, limit: 15) {
        nodes {
          productName
          priceMin
          priceDiscountRate
          commissionRate
          offerLink
          productLink
          imageUrl
          sales
        }
      }
    }
    """

    payload_dict = {
        "query": query_graphql,
        "variables": {"keyword": termo}
    }
    payload_str = json.dumps(payload_dict, separators=(",", ":"))

    fator_assinatura = f"{SHOPEE_APP_ID}{timestamp}{payload_str}{SHOPEE_SECRET}"
    assinatura = hashlib.sha256(fator_assinatura.encode("utf-8")).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={SHOPEE_APP_ID}, Timestamp={timestamp}, Signature={assinatura}"
    }

    encontrados = []
    try:
        async with session.post(url, data=payload_str, headers=headers, timeout=25) as resp:
            texto = await resp.text()
            logger.info(f"[Shopee API] Termo '{termo}' | HTTP {resp.status}")

            if resp.status != 200:
                logger.warning(f"[Shopee API] Resposta inesperada: {texto[:250]}")
                return []

            dados = json.loads(texto)
            if "errors" in dados:
                logger.error(f"[Shopee API] Erro GraphQL: {dados['errors']}")
                return []

            nodes = dados.get("data", {}).get("productOfferV2", {}).get("nodes", [])
            logger.info(f"[Shopee API] Total de itens retornados para '{termo}': {len(nodes)}")

            for idx, item in enumerate(nodes, start=1):
                titulo = item.get("productName", "").strip()
                preco = float(item.get("priceMin") or 0)
                desconto_rate = item.get("priceDiscountRate") or 0
                link = item.get("offerLink") or item.get("productLink") or ""
                imagem = item.get("imageUrl") or ""

                logger.info(
                    f"[Shopee API] #{idx:02d} -> '{titulo[:50]}' | R$ {preco:.2f} | Desc: {desconto_rate}%"
                )

                if not titulo or preco < PRECO_MINIMO or not link:
                    continue

                if link in itens_postados:
                    continue

                encontrados.append({
                    "loja": "Shopee",
                    "titulo": titulo,
                    "preco": preco,
                    "desconto": f"{desconto_rate}% OFF" if desconto_rate else "",
                    "url": link,
                    "imagem": imagem
                })

    except Exception as e:
        logger.error(f"[Shopee API] Falha ao consultar termo '{termo}': {e}")

    return encontrados


async def buscar_shopee_fallback_publico(session: aiohttp.ClientSession, termo: str) -> list[dict]:
    """Busca alternativa caso SHOPEE_APP_ID e SHOPEE_SECRET ainda não estejam configurados."""
    logger.warning(
        "[Shopee] SHOPEE_APP_ID / SHOPEE_SECRET não encontrados no Render! "
        "Tentando consulta pública de vitrine..."
    )
    url = f"https://shopee.com.br/api/v4/search/search_items?by=relevancy&keyword={termo}&limit=15&newest=0&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2"
    encontrados = []

    try:
        headers = {
            **HEADERS_NAVEGADOR,
            "Referer": f"https://shopee.com.br/search?keyword={termo}",
            "X-Requested-With": "XMLHttpRequest"
        }
        async with session.get(url, headers=headers, timeout=25) as resp:
            logger.info(f"[Shopee Pública] Termo '{termo}' | HTTP {resp.status}")
            if resp.status != 200:
                return []

            dados = await resp.json(content_type=None)
            items = dados.get("items") or []
            logger.info(f"[Shopee Pública] Itens retornados: {len(items)}")

            for entry in items:
                basic = entry.get("item_basic") or {}
                titulo = basic.get("name", "").strip()
                preco_raw = basic.get("price") or 0
                preco = preco_raw / 100000.0 if preco_raw > 10000 else float(preco_raw)
                itemid = basic.get("itemid")
                shopid = basic.get("shopid")
                desconto = basic.get("discount") or ""

                if not titulo or preco < PRECO_MINIMO or not itemid or not shopid:
                    continue

                link = f"https://shopee.com.br/product/{shopid}/{itemid}"
                if link in itens_postados:
                    continue

                encontrados.append({
                    "loja": "Shopee",
                    "titulo": titulo,
                    "preco": preco,
                    "desconto": f"{desconto} OFF" if desconto else "",
                    "url": link,
                    "imagem": ""
                })
    except Exception as e:
        logger.error(f"[Shopee Pública] Erro na consulta pública: {e}")

    return encontrados


async def varrer_shopee(session: aiohttp.ClientSession) -> list[dict]:
    """Seleciona termos de busca e coleta ofertas válidas da Shopee."""
    termos_ciclo = random.sample(TERMOS_BUSCA_SHOPEE, k=3)
    todos_encontrados = []

    for termo in termos_ciclo:
        if SHOPEE_APP_ID and SHOPEE_SECRET:
            resultados = await buscar_shopee_api_oficial(session, termo)
        else:
            resultados = await buscar_shopee_fallback_publico(session, termo)

        todos_encontrados.extend(resultados)
        await asyncio.sleep(random.uniform(2.0, 4.0))

    return todos_encontrados


async def publicar_no_telegram(bot: Bot, item: dict) -> bool:
    """Formata e envia a oferta para o canal do Telegram."""
    if not CANAL_ID:
        logger.error("CANAL_ID não configurado nas variáveis de ambiente do Render!")
        return False

    try:
        copy = await gerar_copy_oferta(
            item["titulo"],
            item["preco"],
            item["loja"],
            item.get("desconto", "")
        )
        mensagem = f"{copy}\n\n👉 <a href='{item['url']}'>Pegar promoção na {item['loja']}</a>"

        if item.get("imagem"):
            await bot.send_photo(
                chat_id=CANAL_ID,
                photo=item["imagem"],
                caption=mensagem,
                parse_mode=ParseMode.HTML
            )
        else:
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
    """Loop principal que executa as varreduras na Shopee e publica os itens aprovados."""
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_TOKEN não encontrado! Verifique as Environment Variables no Render.")
        return

    bot = Bot(token=TELEGRAM_TOKEN)
    await asyncio.sleep(5)

    while True:
        logger.info("==================================================")
        logger.info(f"Iniciando nova varredura na Shopee (Filtro mínimo: R$ {PRECO_MINIMO:.2f})...")

        fila_postagem = []
        async with aiohttp.ClientSession() as session:
            itens_shopee = await varrer_shopee(session)
            fila_postagem.extend(itens_shopee)

        logger.info(f"Varredura concluída. Itens na fila para postar: {len(fila_postagem)}")

        # Embaralha e publica até 3 itens por ciclo
        random.shuffle(fila_postagem)
        for item in fila_postagem[:3]:
            await publicar_no_telegram(bot, item)
            await asyncio.sleep(random.randint(12, 25))

        logger.info(f"Próxima varredura em {INTERVALO_MINUTOS} minutos.")
        await asyncio.sleep(INTERVALO_MINUTOS * 60)


async def health_check(request):
    """Endpoint simples para manter o Web Service do Render saudável."""
    return web.Response(text="Bot Magnum ativo e operando (Shopee).")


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
