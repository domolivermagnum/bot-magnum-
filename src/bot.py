import os
import sys
import re
import time
import json
import html
import hashlib
import asyncio
import random
import logging
from urllib.parse import quote_plus, urlencode, urlparse, urlunparse, parse_qs

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("BotMagnum")

from aiohttp import web
import aiohttp

# Variáveis de Ambiente (Render)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CANAL_ID = os.getenv("CANAL_ID", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
PORT = int((os.getenv("PORT") or "10000").strip())

# Afiliados
SHOPEE_APP_ID = os.getenv("SHOPEE_APP_ID", "18325650199").strip()
SHOPEE_SECRET = os.getenv("SHOPEE_SECRET", "").strip()
SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY", "").strip()


def extrair_codigo_mecanico(valor: str) -> str:
    v = (valor or "").strip()
    if "/parceiro/" in v:
        parte = v.split("/parceiro/", 1)[1]
        return parte.split("?", 1)[0].strip("/")
    return v or "JGiUTfgEWyeGBD3x3GMujw=="


LOJA_MECANICO_ID = extrair_codigo_mecanico(os.getenv("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw=="))
PRECO_MINIMO = float((os.getenv("PRECO_MINIMO") or "300.0").strip())
INTERVALO_MINUTOS = int((os.getenv("INTERVALO_MINUTOS") or "45").strip())

itens_postados: set[str] = set()
ultimo_erro: str = "Inicializando..."
total_postagens: int = 0
modulos_prontos: bool = False

BeautifulSoup = None
genai = None
Bot = None
ParseMode = None
client = None

TERMOS_CURVA_A = [
    "parafusadeira furadeira impacto",
    "jogo de soquetes catraca",
    "compressor de ar",
    "lavadora de alta pressao",
    "esmerilhadeira angular",
    "serra circular",
    "solda inversora",
    "multimidia carplay",
]

URLS_LOJA_MECANICO = [
    "https://www.lojadomecanico.com.br/ofertas",
    "https://www.lojadomecanico.com.br/busca?q=parafusadeira",
    "https://www.lojadomecanico.com.br/busca?q=compressor",
    "https://www.lojadomecanico.com.br/busca?q=solda",
    "https://www.lojadomecanico.com.br/busca?q=lavadora",
    "https://www.lojadomecanico.com.br/",
]

HEADERS_NAVEGADOR = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def carregar_dependencias():
    global BeautifulSoup, genai, Bot, ParseMode, client, modulos_prontos, ultimo_erro
    try:
        from bs4 import BeautifulSoup as _BS
        from google import genai as _genai
        from telegram import Bot as _Bot
        from telegram.constants import ParseMode as _ParseMode

        BeautifulSoup = _BS
        genai = _genai
        Bot = _Bot
        ParseMode = _ParseMode
        client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
        modulos_prontos = True
        ultimo_erro = "Módulos carregados. Nenhum erro."
        logger.info("Dependências (Gemini, Telegram, BS4) carregadas com sucesso.")
    except Exception as exc:
        ultimo_erro = f"Erro ao importar dependências: {exc}"
        logger.error(ultimo_erro)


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


def montar_link_shopee_cpf(shopid: int | str, itemid: int | str) -> str:
    base = f"https://shopee.com.br/product/{shopid}/{itemid}"
    if not SHOPEE_APP_ID:
        return base
    params = urlencode(
        {
            "utm_source": f"an_{SHOPEE_APP_ID}",
            "utm_medium": "affiliates",
            "utm_campaign": "-",
            "utm_content": "botmagnum",
        }
    )
    return f"{base}?{params}"


def limpar_html_telegram(texto: str) -> str:
    texto = texto.replace("<b>", "[[B_OPEN]]").replace("</b>", "[[B_CLOSE]]")
    texto = texto.replace("<i>", "[[I_OPEN]]").replace("</i>", "[[I_CLOSE]]")
    texto = html.escape(texto)
    texto = texto.replace("[[B_OPEN]]", "<b>").replace("[[B_CLOSE]]", "</b>")
    texto = texto.replace("[[I_OPEN]]", "<i>").replace("[[I_CLOSE]]", "</i>")
    return texto


def parsear_preco_br(texto: str) -> float:
    m = re.search(r"R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2})", texto)
    if not m:
        m = re.search(r"(\d{1,3}(?:\.\d{3})*,\d{2})", texto)
    if not m:
        return 0.0
    num = m.group(1).replace(".", "").replace(",", ".")
    try:
        return float(num)
    except ValueError:
        return 0.0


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
            model="gemini-3.5-flash-lite",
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


async def buscar_shopee_sem_api(
    session: aiohttp.ClientSession, termo: str
) -> tuple[list[dict], dict]:
    shopee_url = (
        "https://shopee.com.br/api/v4/search/search_items"
        f"?by=relevancy&keyword={quote_plus(termo)}&limit=15&newest=0"
        "&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2"
    )

    if SCRAPER_API_KEY:
        target_url = (
            f"https://api.scraperapi.com?api_key={SCRAPER_API_KEY}"
            f"&url={quote_plus(shopee_url)}"
        )
        headers = {"Accept": "application/json"}
        modo = "ScraperAPI Proxy"
    else:
        target_url = shopee_url
        headers = {
            **HEADERS_NAVEGADOR,
            "Referer": f"https://shopee.com.br/search?keyword={quote_plus(termo)}",
            "X-Requested-With": "XMLHttpRequest",
        }
        modo = "Direto (sem proxy)"

    debug_info = {
        "termo": termo,
        "modo": modo,
        "http_status": 0,
        "itens_brutos": 0,
        "validos_encontrados": 0,
        "error_body": "",
    }
    encontrados = []

    try:
        async with session.get(target_url, headers=headers, timeout=45) as resp:
            debug_info["http_status"] = resp.status
            logger.info(f"[Shopee {modo}] '{termo}' -> HTTP {resp.status}")
            if resp.status != 200:
                debug_info["error_body"] = (await resp.text())[:220]
                return [], debug_info

            dados = await resp.json(content_type=None)
            items = dados.get("items") or []
            debug_info["itens_brutos"] = len(items)

            for entry in items:
                basic = entry.get("item_basic") or {}
                titulo = (basic.get("name") or "").strip()
                preco_raw = basic.get("price") or 0
                preco = preco_raw / 100000.0 if preco_raw > 10000 else float(preco_raw)
                itemid = basic.get("itemid")
                shopid = basic.get("shopid")
                desconto = basic.get("discount") or ""
                img_hash = basic.get("image") or ""

                if not titulo or preco < PRECO_MINIMO or not itemid or not shopid:
                    continue

                link_afiliado = montar_link_shopee_cpf(shopid, itemid)
                if link_afiliado in itens_postados:
                    continue

                imagem = f"https://down-br.img.susercontent.com/file/{img_hash}" if img_hash else ""
                encontrados.append(
                    {
                        "loja": "Shopee",
                        "titulo": titulo,
                        "preco": preco,
                        "desconto": f"{desconto} OFF" if desconto else "Oferta Shopee",
                        "url": link_afiliado,
                        "imagem": imagem,
                    }
                )

            debug_info["validos_encontrados"] = len(encontrados)
    except Exception as exc:
        logger.error(f"[Shopee {modo}] Erro: {exc}")
        debug_info["erro"] = str(exc)

    return encontrados, debug_info


def extrair_ld_json(soup) -> list[dict]:
    achados = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (script.string or script.get_text() or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue

        blocos = data if isinstance(data, list) else [data]
        for bloco in blocos:
            if not isinstance(bloco, dict):
                continue
            if bloco.get("@type") == "ItemList":
                for el in bloco.get("itemListElement", []):
                    item = el.get("item", el) if isinstance(el, dict) else {}
                    if isinstance(item, dict) and item.get("name") and item.get("url"):
                        offers = item.get("offers") or {}
                        if isinstance(offers, list) and offers:
                            offers = offers[0]
                        preco = float(offers.get("price") or 0) if isinstance(offers, dict) else 0.0
                        if preco >= PRECO_MINIMO:
                            achados.append(
                                {
                                    "titulo": str(item["name"]).strip(),
                                    "preco": preco,
                                    "url": str(item["url"]).strip(),
                                    "imagem": str(item.get("image") or ""),
                                }
                            )
            elif bloco.get("@type") == "Product":
                offers = bloco.get("offers") or {}
                if isinstance(offers, list) and offers:
                    offers = offers[0]
                preco = float(offers.get("price") or 0) if isinstance(offers, dict) else 0.0
                if preco >= PRECO_MINIMO and bloco.get("name") and bloco.get("url"):
                    achados.append(
                        {
                            "titulo": str(bloco["name"]).strip(),
                            "preco": preco,
                            "url": str(bloco["url"]).strip(),
                            "imagem": str(bloco.get("image") or ""),
                        }
                    )
    return achados


def extrair_por_links_produto(soup) -> list[dict]:
    achados = []
    vistos = set()

    candidatos = soup.select("a[href*='/produto/'], a[href*='/p/'], a[href]")
    for a_tag in candidatos:
        href = (a_tag.get("href") or "").strip()
        if not href or href.startswith("#") or href.startswith("javascript"):
            continue
        if any(x in href for x in ["/busca", "/ofertas", "/categorias", "/login", "/carrinho", "/parceiro"]):
            continue
        if href.startswith("/"):
            href = "https://www.lojadomecanico.com.br" + href
        if "lojadomecanico.com.br" not in href or href in vistos:
            continue

        titulo = (a_tag.get("title") or "").strip()
        if not titulo:
            img = a_tag.find("img", alt=True)
            if img and img.get("alt"):
                titulo = img["alt"].strip()
        if not titulo:
            titulo = a_tag.get_text(" ", strip=True)

        preco = 0.0
        container = a_tag
        for _ in range(4):
            if container is None:
                break
            texto_bloco = container.get_text(" ", strip=True)
            if "R$" in texto_bloco:
                p = parsear_preco_br(texto_bloco)
                if p > 0:
                    preco = p
                    if not titulo or len(titulo) < 10:
                        heading = container.find(["h2", "h3", "h4", "span", "p"])
                        if heading:
                            t = heading.get_text(" ", strip=True)
                            if len(t) >= 10 and "R$" not in t:
                                titulo = t
                    break
            container = container.parent

        if titulo and len(titulo) >= 10 and preco >= PRECO_MINIMO and "R$" not in titulo:
            vistos.add(href)
            achados.append({"titulo": titulo[:140], "preco": preco, "url": href, "imagem": ""})

    return achados


async def buscar_loja_do_mecanico(
    session: aiohttp.ClientSession, url_especifica: str = ""
) -> tuple[list[dict], dict]:
    url_categoria = url_especifica or random.choice(URLS_LOJA_MECANICO)
    if SCRAPER_API_KEY:
        target_url = (
            f"https://api.scraperapi.com?api_key={SCRAPER_API_KEY}"
            f"&url={quote_plus(url_categoria)}"
        )
        headers = {"Accept": "text/html"}
        modo = "ScraperAPI Proxy"
    else:
        target_url = url_categoria
        headers = HEADERS_NAVEGADOR
        modo = "Direto (sem proxy)"

    encontrados = []
    debug_info = {
        "url": url_categoria,
        "modo": modo,
        "http_status": 0,
        "html_bytes": 0,
        "page_title": "",
        "links_produto_brutos": 0,
        "ld_json_count": 0,
        "validos_encontrados": 0,
        "error_body": "",
    }

    if BeautifulSoup is None:
        debug_info["erro"] = "BeautifulSoup ainda carregando."
        return [], debug_info

    try:
        async with session.get(target_url, headers=headers, timeout=50) as resp:
            debug_info["http_status"] = resp.status
            logger.info(f"[Loja do Mecânico {modo}] {url_categoria} -> HTTP {resp.status}")
            if resp.status != 200:
                debug_info["error_body"] = (await resp.text())[:220]
                return [], debug_info

            html_doc = await resp.text()
            debug_info["html_bytes"] = len(html_doc)
            soup = BeautifulSoup(html_doc, "html.parser")
            debug_info["page_title"] = (soup.title.string or "").strip() if soup.title else ""
            debug_info["links_produto_brutos"] = len(soup.select("a[href*='/produto/']"))

            brutos = extrair_ld_json(soup)
            debug_info["ld_json_count"] = len(brutos)

            if not brutos:
                brutos = extrair_por_links_produto(soup)

            for item in brutos:
                link_afiliado = montar_link_loja_mecanico(item["url"])
                if link_afiliado in itens_postados:
                    continue
                encontrados.append(
                    {
                        "loja": "Loja do Mecânico",
                        "titulo": item["titulo"],
                        "preco": item["preco"],
                        "desconto": "Ferramenta Profissional",
                        "url": link_afiliado,
                        "imagem": item.get("imagem", ""),
                    }
                )

            debug_info["validos_encontrados"] = len(encontrados)
    except Exception as exc:
        logger.error(f"[Loja do Mecânico {modo}] Erro: {exc}")
        debug_info["erro"] = str(exc)

    return encontrados, debug_info


async def publicar_no_telegram(bot, item: dict) -> tuple[bool, str]:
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
    await asyncio.sleep(2)
    await asyncio.to_thread(carregar_dependencias)

    while True:
        if not modulos_prontos:
            await asyncio.sleep(30)
            continue

        if not TELEGRAM_TOKEN or not CANAL_ID:
            ultimo_erro = "Falta TELEGRAM_TOKEN ou CANAL_ID nas Environment Variables."
            logger.error(ultimo_erro)
            await asyncio.sleep(60)
            continue

        try:
            bot = Bot(token=TELEGRAM_TOKEN)
            fila: list[dict] = []

            async with aiohttp.ClientSession() as session:
                termo = random.choice(TERMOS_CURVA_A)
                if SHOPEE_APP_ID and SHOPEE_SECRET:
                    fila.extend(await buscar_shopee_api_oficial(session, termo))
                else:
                    itens_sh, _ = await buscar_shopee_sem_api(session, termo)
                    fila.extend(itens_sh)

                itens_loja, _ = await buscar_loja_do_mecanico(session)
                fila.extend(itens_loja)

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


async def favicon_handler(_request):
    return web.Response(status=204)


async def status_handler(_request):
    return web.json_response(
        {
            "modulos_prontos": modulos_prontos,
            "porta": PORT,
            "telegram_token_ok": bool(TELEGRAM_TOKEN),
            "canal_id_configurado": CANAL_ID or "AUSENTE",
            "gemini_key_ok": bool(GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza")),
            "shopee_app_id": SHOPEE_APP_ID,
            "shopee_secret_ok": bool(SHOPEE_SECRET),
            "scraper_api_configurada": bool(SCRAPER_API_KEY),
            "loja_mecanico_id": LOJA_MECANICO_ID,
            "preco_minimo": PRECO_MINIMO,
            "total_postagens": total_postagens,
            "ultimo_erro": ultimo_erro,
        }
    )


async def debug_loja_handler(_request):
    async with aiohttp.ClientSession() as session:
        itens, debug_info = await buscar_loja_do_mecanico(session, URLS_LOJA_MECANICO[0])
    return web.json_response({"diagnostico": debug_info, "amostra_itens": itens[:3]})


async def debug_shopee_handler(_request):
    async with aiohttp.ClientSession() as session:
        itens, debug_info = await buscar_shopee_sem_api(session, TERMOS_CURVA_A[0])
    return web.json_response({"diagnostico": debug_info, "amostra_itens": itens[:3]})


async def disparar_teste_handler(_request):
    if not modulos_prontos:
        return web.json_response({"ok": False, "erro": "Módulos ainda carregando, tente em 10s."}, status=503)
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
    app.router.add_get("/favicon.ico", favicon_handler)
    app.router.add_get("/status", status_handler)
    app.router.add_get("/debug-loja", debug_loja_handler)
    app.router.add_get("/debug-shopee", debug_shopee_handler)
    app.router.add_get("/disparar-teste", disparar_teste_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info(f"Servidor HTTP aberto IMEDIATAMENTE na porta {PORT}")

    await loop_varredura()


if __name__ == "__main__":
    asyncio.run(main())
