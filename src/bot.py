import os
import re
import time
import json
import html
import hashlib
import asyncio
import random
import logging
from urllib.parse import urlencode, urlparse, urlunparse, parse_qs

import aiohttp
from aiohttp import web
from bs4 import BeautifulSoup
from google import genai
from telegram import Bot
from telegram.constants import ParseMode

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("BotMagnum")

# Variáveis de Ambiente (Render)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CANAL_ID = os.getenv("CANAL_ID", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
PORT = int(os.getenv("PORT", "10000"))

# Afiliados
SHOPEE_APP_ID = os.getenv("SHOPEE_APP_ID", "").strip()
SHOPEE_SECRET = os.getenv("SHOPEE_SECRET", "").strip()
LOJA_MECANICO_ID = os.getenv("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==").strip()

# Regras MAGNUM: foco Ticket Alto (>= R$ 300)
PRECO_MINIMO = float(os.getenv("PRECO_MINIMO", "300.0"))
INTERVALO_MINUTOS = int(os.getenv("INTERVALO_MINUTOS", "45"))

client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

itens_postados: set[str] = set()
ultimo_erro: str = "Nenhum erro registrado ainda."
total_postagens: int = 0

TERMOS_CURVA_A = [
    "parafusadeira furadeira impacto",
    "jogo de soquetes catraca",
    "compressor de ar",
    "lavadora de alta pressao",
    "esmerilhadeira angular",
    "serra circular",
    "solda inversora",
    "macaco hidraulico",
]

URLS_LOJA_MECANICO = [
    "https://www.lojadomecanico.com.br/subcategoria/furadeiras-e-parafusadeiras",
    "https://www.lojadomecanico.com.br/subcategoria/compressores-de-ar",
    "https://www.lojadomecanico.com.br/subcategoria/maquinas-de-solda",
    "https://www.lojadomecanico.com.br/subcategoria/jogos-de-ferramentas",
]

HEADERS_NAVEGADOR = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def montar_link_loja_mecanico(url_produto: str) -> str:
    if not LOJA_MECANICO_ID:
        return url_produto
    parsed = urlparse(url_produto)
    qs = parse_qs(parsed.query)
    qs["utm_campaign"] = [f"afiliado-{LOJA_MECANICO_ID}"]
    qs["utm_source"] = ["afiliado"]
    qs["utm_medium"] = ["site"]
    nova_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=nova_query))


def limpar_html_telegram(texto: str) -> str:
    texto = texto.replace("<b>", "[[B_OPEN]]").replace("</b>", "[[B_CLOSE]]")
    texto = texto.replace("<i>", "[[I_OPEN]]").replace("</i>", "[[I_CLOSE]]")
    texto = html.escape(texto)
    texto = texto.replace("[[B_OPEN]]", "<b>").replace("[[B_CLOSE]]", "</b>")
    texto = texto.replace("[[I_OPEN]]", "<i>").replace("[[I_CLOSE]]", "</i>")
    return texto


async def gerar_copy_oferta(titulo: str, preco: float, loja: str, desconto: str = "") -> str:
    preco_fmt = formatar_brl(preco)
    titulo_seguro = html.escape(titulo)
    tag_desc = f" ({html.escape(desconto)})" if desconto else ""

    fallback = (
        f"🔥 <b>CURVA A {html.escape(loja.upper())}</b>{tag_desc}\n\n"
        f"🛠️ <b>{titulo_seguro}</b>\n\n"
        f"💰 Por apenas: <b>{preco_fmt}</b>\n"
        f"⚡ <i>Estoque promocional sujeito a alteração sem aviso.</i>"
    )

    if not client:
        return fallback

    prompt = (
        f"Crie uma mensagem curta de vendas (máximo 4 linhas) para canal de ofertas no Telegram.\n"
        f"Produto: {titulo}\n"
        f"Preço: {preco_fmt}\n"
        f"Destaque: {desconto or 'Ticket Alto Curva A'}\n"
        f"Loja: {loja}\n"
        f"Regras: Use apenas HTML <b> e <i>, sem hashtags, sem inventar outro preço e foco em leitura rápida no celular."
    )

    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-2.5-flash",
            contents=prompt,
        )
        if response and response.text:
            return limpar_html_telegram(response.text.strip())
    except Exception as exc:
        logger.warning(f"[Gemini] Erro ao gerar copy (usando padrão): {exc}")

    return fallback


async def buscar_shopee_api_oficial(session: aiohttp.ClientSession, termo: str) -> list[dict]:
    if not SHOPEE_APP_ID or not SHOPEE_SECRET:
        return []

    url = "https://open-api.affiliate.shopee.com.br/graphql"
    timestamp = int(time.time())
    query_graphql = """
    query GetProducts($keyword: String!) {
      productOfferV2(keyword: $keyword, listType: 0, sortType: 2, page: 1, limit: 15) {
        nodes {
          productName
          priceMin
          priceDiscountRate
          offerLink
          productLink
          imageUrl
        }
      }
    }
    """
    payload_str = json.dumps(
        {"query": query_graphql, "variables": {"keyword": termo}},
        separators=(",", ":"),
    )
    fator = f"{SHOPEE_APP_ID}{timestamp}{payload_str}{SHOPEE_SECRET}"
    assinatura = hashlib.sha256(fator.encode("utf-8")).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={SHOPEE_APP_ID}, Timestamp={timestamp}, Signature={assinatura}",
    }

    encontrados = []
    try:
        async with session.post(url, data=payload_str, headers=headers, timeout=25) as resp:
            if resp.status != 200:
                logger.warning(f"[Shopee API] HTTP {resp.status} para '{termo}'")
                return []
            dados = await resp.json()
            nodes = dados.get("data", {}).get("productOfferV2", {}).get("nodes", [])
            for item in nodes:
                titulo = (item.get("productName") or "").strip()
                preco = float(item.get("priceMin") or 0)
                desc = item.get("priceDiscountRate") or 0
                link = item.get("offerLink") or item.get("productLink") or ""
                if not titulo or preco < PRECO_MINIMO or not link or link in itens_postados:
                    continue
                encontrados.append(
                    {
                        "loja": "Shopee",
                        "titulo": titulo,
                        "preco": preco,
                        "desconto": f"{desc}% OFF" if desc else "",
                        "url": link,
                        "imagem": item.get("imageUrl") or "",
                    }
                )
    except Exception as exc:
        logger.error(f"[Shopee API] Falha em '{termo}': {exc}")

    return encontrados


def parsear_preco_br(texto: str) -> float:
    m = re.search(r"(\d{1,3}(?:\.\d{3})*,\d{2})", texto)
    if not m:
        return 0.0
    num = m.group(1).replace(".", "").replace(",", ".")
    try:
        return float(num)
    except ValueError:
        return 0.0


async def buscar_loja_do_mecanico(session: aiohttp.ClientSession) -> list[dict]:
    url_categoria = random.choice(URLS_LOJA_MECANICO)
    encontrados = []
    try:
        async with session.get(url_categoria, headers=HEADERS_NAVEGADOR, timeout=25) as resp:
            logger.info(f"[Loja do Mecânico] {url_categoria} -> HTTP {resp.status}")
            if resp.status != 200:
                return []
            html_doc = await resp.text()
            soup = BeautifulSoup(html_doc, "html.parser")

            cards = soup.select(".product-card, .card-produto, .product-item, li.item")
            for card in cards[:20]:
                a_tag = card.select_one("a[href]")
                title_el = card.select_one("h2, h3, .product-name, .title, .name")
                price_el = card.select_one(".price, .product-price, .valor, [class*='price']")
                if not a_tag or not title_el or not price_el:
                    continue

                href = a_tag.get("href", "").strip()
                if href.startswith("/"):
                    href = "https://www.lojadomecanico.com.br" + href
                if not href.startswith("http"):
                    continue

                titulo = title_el.get_text(" ", strip=True)
                preco = parsear_preco_br(price_el.get_text(" ", strip=True))
                if not titulo or preco < PRECO_MINIMO:
                    continue

                link_afiliado = montar_link_loja_mecanico(href)
                if link_afiliado in itens_postados:
                    continue

                encontrados.append(
                    {
                        "loja": "Loja do Mecânico",
                        "titulo": titulo,
                        "preco": preco,
                        "desconto": "Ferramenta Profissional",
                        "url": link_afiliado,
                        "imagem": "",
                    }
                )
    except Exception as exc:
        logger.error(f"[Loja do Mecânico] Erro ao varrer categoria: {exc}")

    return encontrados


async def publicar_no_telegram(bot: Bot, item: dict) -> tuple[bool, str]:
    global ultimo_erro, total_postagens
    if not CANAL_ID:
        ultimo_erro = "CANAL_ID não configurado no Render."
        logger.error(ultimo_erro)
        return False, ultimo_erro

    try:
        copy = await gerar_copy_oferta(
            item["titulo"],
            item["preco"],
            item["loja"],
            item.get("desconto", ""),
        )
        url_segura = html.escape(item["url"], quote=True)
        mensagem = f"{copy}\n\n🔗 <a href='{url_segura}'>Garantir oferta na {html.escape(item['loja'])}</a>"

        if item.get("imagem"):
            await bot.send_photo(
                chat_id=CANAL_ID,
                photo=item["imagem"],
                caption=mensagem,
                parse_mode=ParseMode.HTML,
            )
        else:
            await bot.send_message(
                chat_id=CANAL_ID,
                text=mensagem,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=False,
            )

        itens_postados.add(item["url"])
        total_postagens += 1
        ultimo_erro = "Sem erros."
        logger.info(f"PUBLICADO em {CANAL_ID}: {item['titulo'][:55]}")
        return True, "Publicado com sucesso!"
    except Exception as exc:
        ultimo_erro = f"Erro Telegram ({CANAL_ID}): {exc}"
        logger.error(ultimo_erro)
        return False, ultimo_erro


async def loop_varredura():
    global ultimo_erro
    await asyncio.sleep(5)

    while True:
        if not TELEGRAM_TOKEN or not CANAL_ID:
            ultimo_erro = "Falta TELEGRAM_TOKEN ou CANAL_ID nas Environment Variables."
            logger.error(ultimo_erro)
            await asyncio.sleep(60)
            continue

        try:
            bot = Bot(token=TELEGRAM_TOKEN)
            fila: list[dict] = []

            async with aiohttp.ClientSession() as session:
                if SHOPEE_APP_ID and SHOPEE_SECRET:
                    for termo in random.sample(TERMOS_CURVA_A, k=2):
                        fila.extend(await buscar_shopee_api_oficial(session, termo))
                        await asyncio.sleep(2)
                else:
                    logger.info("[Shopee] Aguardando SHOPEE_SECRET para API Oficial. Pulando Shopee.")

                fila.extend(await buscar_loja_do_mecanico(session))

            logger.info(f"Ciclo concluído. Ofertas válidas (>= R$ {PRECO_MINIMO:.2f}): {len(fila)}")
            random.shuffle(fila)

            for item in fila[:3]:
                await publicar_no_telegram(bot, item)
                await asyncio.sleep(15)

        except Exception as exc:
            ultimo_erro = f"Erro no ciclo: {exc}"
            logger.error(ultimo_erro)

        await asyncio.sleep(INTERVALO_MINUTOS * 60)


async def health_check(_request):
    return web.Response(text="OK - Bot Magnum ativo")


async def status_handler(_request):
    return web.json_response(
        {
            "telegram_token_ok": bool(TELEGRAM_TOKEN),
            "canal_id_configurado": CANAL_ID or "AUSENTE",
            "gemini_key_ok": bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza")),
            "shopee_api_pronta": bool(SHOPEE_APP_ID and SHOPEE_SECRET),
            "loja_mecanico_id": LOJA_MECANICO_ID,
            "preco_minimo": PRECO_MINIMO,
            "total_postagens": total_postagens,
            "ultimo_erro": ultimo_erro,
        }
    )


async def disparar_teste_handler(_request):
    if not TELEGRAM_TOKEN or not CANAL_ID:
        return web.json_response(
            {"ok": False, "erro": "Configure TELEGRAM_TOKEN e CANAL_ID no Render."},
            status=400,
        )
    bot = Bot(token=TELEGRAM_TOKEN)
    item_teste = {
        "loja": "Loja do Mecânico",
        "titulo": "Teste de Integração MAGNUM — Ferramenta Ticket Alto",
        "preco": 499.90,
        "desconto": "Validação de Disparo",
        "url": f"https://www.lojadomecanico.com.br/parceiro/{LOJA_MECANICO_ID}?utm_campaign=afiliado-{LOJA_MECANICO_ID}&utm_source=afiliado&utm_medium=site",
        "imagem": "",
    }
    ok, detalhe = await publicar_no_telegram(bot, item_teste)
    return web.json_response({"ok": ok, "detalhe": detalhe}, status=200 if ok else 500)


async def main():
    app = web.Application()
    app.router.add_get("/", health_check)
    app.router.add_get("/health", health_check)
    app.router.add_get("/status", status_handler)
    app.router.add_get("/disparar-teste", disparar_teste_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info(f"Servidor HTTP ativo na porta {PORT}")

    await loop_varredura()


if __name__ == "__main__":
    asyncio.run(main())
