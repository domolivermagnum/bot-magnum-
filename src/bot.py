import asyncio
import html
import json
import logging
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from urllib.parse import parse_qs, quote_plus, urlencode, urlparse, urlunparse

import aiohttp
from aiohttp import ClientTimeout, web

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - BotMagnum - %(levelname)s - %(message)s",
    stream=sys.stdout,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger("BotMagnum")

# =========================
# CONFIGURAÇÕES (ENV VARS)
# =========================
PORT = int(os.environ.get("PORT", "10000"))
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
CANAL_ID_RAW = os.environ.get("CANAL_ID", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
SCRAPER_API_KEY = os.environ.get("SCRAPER_API_KEY", "").strip()

LOJA_MECANICO_ID_RAW = os.environ.get("LOJA_MECANICO_ID", "").strip()
AMAZON_TAG = os.environ.get("AMAZON_TAG", "").strip()
SHOPEE_AFFILIATE_ID = (
    os.environ.get("SHOPEE_AFFILIATE_ID") or os.environ.get("SHOPEE_APPEE_APP_ID", "")
).strip()
MELI_AFFILIATE = os.environ.get("MELI_AFFILIATE", "").strip()
MELI_TOOL = os.environ.get("MELI_TOOL", "").strip()

KEEP_ALIVE_URL = os.environ.get(
    "KEEP_ALIVE_URL", os.environ.get("RENDER_EXTERNAL_URL", "")
).strip().rstrip("/")
PING_INTERVALO_SEGUNDOS = int(os.environ.get("PING_INTERVALO_SEGUNDOS", "240"))

PROXY_URL = os.environ.get("PROXY_URL", "").strip()
SHOPEE_SCRAPER_PREMIUM = os.environ.get("SHOPEE_SCRAPER_PREMIUM", "false").lower() == "true"

# Piso padrão R$ 120 (Curva B Giro Rápido + Curva A >= R$ 300)
TICKET_MINIMO = float(os.environ.get("TICKET_MINIMO", "120.0"))
INTERVALO_MINUTOS = int(os.environ.get("INTERVALO_MINUTOS", "60"))
MAX_POSTS_POR_CICLO = int(os.environ.get("MAX_POSTS_POR_CICLO", "3"))
CACHE_ARQUIVO = os.environ.get("CACHE_ARQUIVO", "/tmp/magnum_enviados.json")

PALAVRAS_CHAVE_CURVA_A = [
    "parafusadeira impacto",
    "trena laser",
    "kit ferramentas",
    "solda inversora",
]

DEPS = {
    "carregado": False,
    "BeautifulSoup": None,
    "genai_client": None,
    "Bot": None,
    "ParseMode": None,
}


def carregar_cache() -> tuple[set, set]:
    try:
        if os.path.exists(CACHE_ARQUIVO):
            with open(CACHE_ARQUIVO, "r", encoding="utf-8") as f:
                dados = json.load(f)
                return set(dados.get("urls", [])), set(dados.get("titulos", []))
    except Exception as exc:
        logger.warning(f"Falha ao ler cache: {exc}")
    return set(), set()


def salvar_cache(urls: set, titulos: set) -> None:
    try:
        with open(CACHE_ARQUIVO, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "urls": list(urls)[-400:],
                    "titulos": list(titulos)[-400:],
                },
                f,
            )
    except Exception as exc:
        logger.warning(f"Falha ao salvar cache: {exc}")


urls_init, titulos_init = carregar_cache()

ESTADO = {
    "iniciado_em": datetime.now(timezone.utc).isoformat(),
    "ultimo_ciclo": None,
    "ultimo_health_check": None,
    "total_pings_health": 0,
    "ofertas_enviadas": 0,
    "ultimo_erro_telegram": None,
    "ultimo_resumo_lojas": {},
    "urls_enviadas": urls_init,
    "titulos_enviados": titulos_init,
    "ciclo_em_andamento": False,
}


# =========================
# NORMALIZAÇÃO E CONVERSORES DE AFILIADO
# =========================
def normalizar_canal_id(valor: str) -> tuple[str, str | None]:
    v = (valor or "").strip()
    if not v:
        return "", "CANAL_ID está vazio nas variáveis de ambiente."

    if "t.me/" in v:
        caminho = v.split("t.me/", 1)[-1].split("?")[0].strip("/")
        if caminho.startswith("+") or caminho.startswith("joinchat/"):
            return v, "Links de convite (t.me/+...) não servem como CANAL_ID. Use /descobrir-chats para pegar o ID -100..."
        if caminho.startswith("c/"):
            partes = caminho.split("/")
            if len(partes) >= 2 and partes[1].isdigit():
                return f"-100{partes[1]}", None
        if caminho:
            return f"@{caminho.lstrip('@')}", None

    return v, None


def normalizar_url_chave(url: str) -> str:
    return (url or "").split("#")[0].split("?")[0].rstrip("/").lower()


def normalizar_titulo_chave(titulo: str) -> str:
    txt = unicodedata.normalize("NFKD", (titulo or "").lower())
    txt = "".join(c for c in txt if not unicodedata.combining(c))
    txt = re.sub(r"[^a-z0-9]", "", txt)
    return txt[:55]


def cortar_titulo_limpo(titulo: str, limite: int = 120) -> str:
    titulo = (titulo or "").strip()
    if len(titulo) <= limite:
        return titulo
    cortado = titulo[:limite].rsplit(" ", 1)[0].strip(" -|,.")
    return cortado if len(cortado) >= 20 else titulo[:limite].strip()


def extrair_codigo_mecanico(valor: str) -> str:
    if not valor:
        return ""
    if "utm_campaign=" in valor:
        qs = parse_qs(urlparse(valor).query)
        camp = qs.get("utm_campaign", [""])[0]
        if camp.startswith("afiliado-"):
            return camp.replace("afiliado-", "", 1).strip()
        return camp.strip()
    if "/parceiro/" in valor:
        return valor.split("/parceiro/")[-1].split("?")[0].strip("/")
    return valor.strip()


def extrair_config_meli(raw_value: str, tool_override: str = "") -> tuple[str, str]:
    matt_word = ""
    matt_tool = tool_override.strip()

    if not raw_value:
        return matt_word, matt_tool

    val = raw_value.strip()

    if "matt_word=" in val or "matt_tool=" in val:
        query_part = urlparse(val).query if val.startswith("http") else val.lstrip("?")
        qs = parse_qs(query_part)
        matt_word = qs.get("matt_word", [""])[0].strip()
        if not matt_tool:
            matt_tool = qs.get("matt_tool", [""])[0].strip()
        return matt_word, matt_tool

    for sep in ("|", ",", ";", ":"):
        if sep in val and not val.startswith("http"):
            partes = [p.strip() for p in val.split(sep) if p.strip()]
            if partes:
                matt_word = partes[0]
            if len(partes) > 1 and not matt_tool:
                matt_tool = partes[1]
            return matt_word, matt_tool

    return val, matt_tool


def converter_link_amazon(url_produto: str) -> str:
    if not url_produto:
        return url_produto
    parsed = urlparse(url_produto)
    if "amazon.com" not in parsed.netloc:
        return url_produto

    match_asin = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})", parsed.path, flags=re.IGNORECASE)
    if match_asin:
        asin = match_asin.group(1).upper()
        base = f"https://www.amazon.com.br/dp/{asin}"
        return f"{base}?tag={quote_plus(AMAZON_TAG)}" if AMAZON_TAG else base

    qs = parse_qs(parsed.query)
    if AMAZON_TAG:
        qs["tag"] = [AMAZON_TAG]
    return urlunparse(("https", parsed.netloc, parsed.path, "", urlencode(qs, doseq=True), ""))


def converter_link_mercadolivre(url_produto: str) -> str:
    if not url_produto:
        return url_produto

    parsed = urlparse(url_produto)
    if "mercadolivre.com" not in parsed.netloc and "mercadolibre.com" not in parsed.netloc:
        return url_produto

    matt_word, matt_tool = extrair_config_meli(MELI_AFFILIATE, MELI_TOOL)
    if not matt_word and not matt_tool:
        return url_produto

    params_lixo = {
        "pdp_filters",
        "searchVariation",
        "position",
        "search_layout",
        "type",
        "tracking_id",
        "is_advertising",
        "ad_domain",
        "ad_position",
        "ad_click_id",
        "recos_listing",
        "c_id",
        "c_uid",
        "wid",
        "sid",
        "matt_word",
        "matt_tool",
    }
    qs = parse_qs(parsed.query)
    qs_limpa = {k: v for k, v in qs.items() if k not in params_lixo}

    if matt_word:
        qs_limpa["matt_word"] = [matt_word]
    if matt_tool:
        qs_limpa["matt_tool"] = [matt_tool]

    nova_query = urlencode(qs_limpa, doseq=True)
    return urlunparse((parsed.scheme or "https", parsed.netloc, parsed.path, "", nova_query, ""))


def montar_link_loja_mecanico(url_produto: str) -> str:
    codigo = extrair_codigo_mecanico(LOJA_MECANICO_ID_RAW)
    if not codigo:
        return url_produto
    parsed = urlparse(url_produto)
    qs = parse_qs(parsed.query)
    qs["utm_campaign"] = [f"afiliado-{codigo}"]
    qs["utm_source"] = ["afiliado"]
    qs["utm_medium"] = ["site"]
    nova_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=nova_query, fragment=""))


def montar_link_shopee(url_produto: str) -> str:
    if not SHOPEE_AFFILIATE_ID:
        return url_produto
    return (
        f"https://s.shopee.com.br/an_redir"
        f"?origin_link={quote_plus(url_produto)}"
        f"&affiliate_id={quote_plus(SHOPEE_AFFILIATE_ID)}"
        f"&sub_id=bot_magnum"
    )


def converter_link_afiliado(url_produto: str, loja: str = "") -> str:
    dominio = urlparse(url_produto).netloc.lower()
    if "amazon.com" in dominio or loja == "Amazon Brasil":
        return converter_link_amazon(url_produto)
    if "mercadolivre.com" in dominio or "mercadolibre.com" in dominio or loja == "Mercado Livre":
        return converter_link_mercadolivre(url_produto)
    if "lojadomecanico.com" in dominio or loja == "Loja do Mecânico":
        return montar_link_loja_mecanico(url_produto)
    if "shopee.com" in dominio or loja == "Shopee":
        return montar_link_shopee(url_produto)
    return url_produto


def limpar_texto_puro(texto: str) -> str:
    if not texto:
        return ""

    texto = re.sub(r"<a\b[^>]*>.*?</a>", "", texto, flags=re.IGNORECASE | re.DOTALL)
    texto = re.sub(r"<[^>]+>", "", texto)
    texto = re.sub(r"\[[^\]]*\](\([^\)]*\))?", "", texto)
    texto = re.sub(r"https?://\S+", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\bLINK_AQUI\b", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"[*_`#]+", "", texto)

    linhas_limpas = []
    for linha in texto.splitlines():
        l = linha.strip()
        if not l:
            continue
        if re.match(r"^[👉🔗🛒👇]+\s*$", l):
            continue
        if re.search(r"(garanta já|compre agora|garantir o meu|clique aqui)", l, re.IGNORECASE) and len(l) < 60:
            continue
        linhas_limpas.append(re.sub(r"\s{2,}", " ", l))

    return " ".join(linhas_limpas).strip()


def formatar_brl(valor: float) -> str:
    texto = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def parse_preco_brl_estrito(texto: str) -> float:
    """
    Remove valores de parcelas (ex: '10x de R$ 162,23', '9x R$ 488,88')
    antes de extrair o menor preço cheio à vista.
    """
    if not texto:
        return 0.0

    # Remove expressões de parcelamento ("em até 10x de R$ 162,23", "9x R$ 488,88", etc.)
    texto_limpo = re.sub(
        r"\b\d{1,2}\s*x\s*(?:de\s*)?R\$\s*\d{1,3}(?:\.\d{3})*,\d{2}",
        " ",
        texto,
        flags=re.IGNORECASE,
    )
    matches = re.findall(r"R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})", texto_limpo, flags=re.IGNORECASE)
    if not matches:
        return 0.0
    valores = []
    for m in matches:
        try:
            valores.append(float(m.replace(".", "").replace(",", ".")))
        except ValueError:
            pass
    return min(valores) if valores else 0.0


# =========================
# CARREGAMENTO DE DEPENDÊNCIAS
# =========================
def _carregar_sync():
    from bs4 import BeautifulSoup
    from google import genai
    from telegram import Bot
    from telegram.constants import ParseMode

    client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
    return BeautifulSoup, client, Bot, ParseMode


async def garantir_dependencias():
    if DEPS["carregado"]:
        return
    bs, client, bot_cls, parse_mode = await asyncio.to_thread(_carregar_sync)
    DEPS["BeautifulSoup"] = bs
    DEPS["genai_client"] = client
    DEPS["Bot"] = bot_cls
    DEPS["ParseMode"] = parse_mode
    DEPS["carregado"] = True
    logger.info("Dependências (Gemini, Telegram, BS4) carregadas com sucesso.")


# =========================
# REQUISIÇÕES HTTP
# =========================
async def fetch_html(
    session, url: str, usar_scraper_api: bool = True, headers: dict = None, timeout_seg: int = 65
) -> tuple[int, str]:
    req_headers = headers or {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
    }

    alvo = url
    if usar_scraper_api and SCRAPER_API_KEY:
        alvo = f"https://api.scraperapi.com?api_key={SCRAPER_API_KEY}&url={quote_plus(url)}"

    try:
        async with session.get(alvo, headers=req_headers, timeout=ClientTimeout(total=timeout_seg)) as resp:
            texto = await resp.text(errors="ignore")
            return resp.status, texto
    except Exception as exc:
        logger.warning(f"Erro HTTP em {url}: {type(exc).__name__}: {exc}")
        return 0, ""


# =========================
# GARIMPO AMAZON BRASIL
# =========================
async def buscar_amazon(session) -> list[dict]:
    if not AMAZON_TAG:
        logger.info("[Amazon Brasil] AMAZON_TAG não definida; pulando busca.")
        return []

    BeautifulSoup = DEPS["BeautifulSoup"]
    ofertas = []
    titulos_vistos = set()
    urls_vistas = set()

    urls_busca = [
        "https://www.amazon.com.br/s?k=kit+ferramentas+parafusadeira",
        "https://www.amazon.com.br/s?k=trena+laser+camera+wifi",
    ]

    for url in urls_busca:
        status, html_doc = await fetch_html(session, url, usar_scraper_api=bool(SCRAPER_API_KEY), timeout_seg=65)
        if status in (0, 499, 500, 502, 503) and SCRAPER_API_KEY:
            status, html_doc = await fetch_html(session, url, usar_scraper_api=False, timeout_seg=15)

        if status != 200 or not html_doc:
            logger.info(f"[Amazon Brasil] {url} -> HTTP {status}")
            continue

        soup = BeautifulSoup(html_doc, "html.parser")
        cards = soup.select("div.s-result-item[data-asin]")
        achados_url = 0

        for card in cards:
            asin = (card.get("data-asin") or "").strip()
            if not asin or len(asin) != 10:
                continue
            if "AdHolder" in (card.get("class") or []):
                continue

            title_el = card.select_one("h2 span, h2 a span")
            if not title_el:
                continue
            titulo = cortar_titulo_limpo(limpar_texto_puro(title_el.get_text(" ", strip=True)), 120)
            titulo_chave = normalizar_titulo_chave(titulo)
            if len(titulo) < 10 or titulo_chave in titulos_vistos:
                continue

            whole_el = card.select_one(".a-price .a-price-whole")
            frac_el = card.select_one(".a-price .a-price-fraction")
            preco = 0.0
            if whole_el:
                inteiro = re.sub(r"[^\d]", "", whole_el.get_text(strip=True))
                cents = re.sub(r"[^\d]", "", frac_el.get_text(strip=True)) if frac_el else "00"
                if inteiro:
                    try:
                        preco = float(f"{inteiro}.{cents[:2].ljust(2, '0')}")
                    except ValueError:
                        preco = 0.0
            if preco < TICKET_MINIMO:
                continue

            url_canonica = f"https://www.amazon.com.br/dp/{asin}"
            url_chave = normalizar_url_chave(url_canonica)
            if url_chave in urls_vistas:
                continue

            urls_vistas.add(url_chave)
            titulos_vistos.add(titulo_chave)
            achados_url += 1
            ofertas.append(
                {
                    "loja": "Amazon Brasil",
                    "titulo": titulo,
                    "titulo_chave": titulo_chave,
                    "preco": preco,
                    "url_base": url_chave,
                    "link_afiliado": converter_link_amazon(url_canonica),
                }
            )

        logger.info(f"[Amazon Brasil] {url} -> HTTP {status} | cards={len(cards)} | validas={achados_url}")
        if len(ofertas) >= 6:
            break

    return ofertas


# =========================
# GARIMPO LOJA DO MECÂNICO
# =========================
def _encontrar_card_unico(a_tag, url_alvo_chave: str):
    melhor = None
    atual = a_tag
    for _ in range(5):
        pai = atual.parent
        if not pai or pai.name in ("body", "html", "[document]"):
            break
        links_distintos = {
            normalizar_url_chave(x.get("href", ""))
            for x in pai.select("a[href*='/produto/']")
            if x.get("href")
        }
        texto = pai.get_text(" ", strip=True)
        if len(links_distintos) == 1 and url_alvo_chave in links_distintos and len(texto) <= 550:
            melhor = pai
            atual = pai
        else:
            break
    return melhor or a_tag.parent


async def buscar_loja_mecanico(session) -> list[dict]:
    BeautifulSoup = DEPS["BeautifulSoup"]
    ofertas = []
    titulos_vistos = set()
    urls_vistas = set()

    urls_busca = [
        "https://www.lojadomecanico.com.br/ofertas",
        "https://www.lojadomecanico.com.br/busca?q=jogo+ferramentas",
    ]

    for url in urls_busca:
        status, html_doc = await fetch_html(session, url, usar_scraper_api=bool(SCRAPER_API_KEY), timeout_seg=60)
        if status != 200 or not html_doc:
            logger.info(f"[Loja do Mecânico] {url} -> HTTP {status}")
            continue

        if "radware" in html_doc.lower() or "bot manager" in html_doc.lower():
            logger.warning(f"[Loja do Mecânico] Bloqueio Radware detectado em {url}")
            continue

        soup = BeautifulSoup(html_doc, "html.parser")
        links_prod = soup.select("a[href*='/produto/']")
        achados_url = 0

        for a_tag in links_prod:
            href = a_tag.get("href", "").strip()
            if not href or "/produto/" not in href:
                continue

            link_limpo = href if href.startswith("http") else f"https://www.lojadomecanico.com.br{href}"
            url_chave = normalizar_url_chave(link_limpo)
            if url_chave in urls_vistas:
                continue

            card = _encontrar_card_unico(a_tag, url_chave)
            if not card:
                continue

            # Lê o texto completo do card para o filtro anti-parcela comparar à vista vs parcelado
            preco = parse_preco_brl_estrito(card.get_text(" ", strip=True))
            if preco < TICKET_MINIMO:
                continue

            titulo_el = card.select_one("h2, h3, .product-name, .name, [class*='title'], [title]")
            titulo = ""
            if titulo_el:
                titulo = titulo_el.get("title") or titulo_el.get_text(" ", strip=True)
            if not titulo:
                titulo = a_tag.get("title") or a_tag.get_text(" ", strip=True)
            titulo = limpar_texto_puro(titulo)
            titulo = re.sub(r"R\$\s*[\d\.,]+.*$", "", titulo).strip(" -|")
            titulo = cortar_titulo_limpo(titulo, 120)

            titulo_chave = normalizar_titulo_chave(titulo)
            if len(titulo) < 10 or titulo_chave in titulos_vistos:
                continue

            urls_vistas.add(url_chave)
            titulos_vistos.add(titulo_chave)
            achados_url += 1
            ofertas.append(
                {
                    "loja": "Loja do Mecânico",
                    "titulo": titulo,
                    "titulo_chave": titulo_chave,
                    "preco": preco,
                    "url_base": url_chave,
                    "link_afiliado": montar_link_loja_mecanico(link_limpo.split("?")[0]),
                }
            )

        logger.info(f"[Loja do Mecânico] {url} -> HTTP {status} | links={len(links_prod)} | validas={achados_url}")
        if len(ofertas) >= 6:
            break

    return ofertas


# =========================
# GARIMPO MERCADO LIVRE
# =========================
async def buscar_mercadolivre(session) -> list[dict]:
    BeautifulSoup = DEPS["BeautifulSoup"]
    ofertas = []
    titulos_vistos = set()
    urls_vistas = set()

    urls_busca = [
        "https://lista.mercadolivre.com.br/kit-ferramentas",
        "https://lista.mercadolivre.com.br/parafusadeira-impacto",
    ]

    for url in urls_busca:
        status, html_doc = await fetch_html(session, url, usar_scraper_api=bool(SCRAPER_API_KEY), timeout_seg=65)
        if status in (0, 499, 500, 502, 503) and SCRAPER_API_KEY:
            logger.info(f"[Mercado Livre] ScraperAPI retornou HTTP {status}; tentando fallback direto em {url}...")
            status, html_doc = await fetch_html(session, url, usar_scraper_api=False, timeout_seg=15)

        if status != 200 or not html_doc:
            logger.info(f"[Mercado Livre] {url} -> HTTP {status}")
            continue

        soup = BeautifulSoup(html_doc, "html.parser")
        cards = soup.select("li.ui-search-layout__item, div.poly-card")
        achados_url = 0

        for card in cards:
            link_el = card.select_one("a.poly-component__title, h2 a, h3 a, a.ui-search-link")
            if not link_el:
                continue

            href = (link_el.get("href") or "").strip()
            if not href or "click1.mercadolivre.com" in href or "mercadolivre.com" not in href:
                continue

            url_chave = normalizar_url_chave(href)
            if url_chave in urls_vistas:
                continue

            preco_el = card.select_one(
                ".poly-price__current .andes-money-amount__fraction, .andes-money-amount__fraction"
            )
            centavos_el = card.select_one(
                ".poly-price__current .andes-money-amount__cents, .andes-money-amount__cents"
            )
            preco = 0.0
            if preco_el:
                inteiro = re.sub(r"[^\d]", "", preco_el.get_text(strip=True))
                cents = re.sub(r"[^\d]", "", centavos_el.get_text(strip=True)) if centavos_el else "00"
                if inteiro:
                    try:
                        preco = float(f"{inteiro}.{cents[:2].ljust(2, '0')}")
                    except ValueError:
                        preco = 0.0
            if preco < TICKET_MINIMO:
                continue

            titulo = cortar_titulo_limpo(limpar_texto_puro(link_el.get_text(" ", strip=True)), 120)
            titulo_chave = normalizar_titulo_chave(titulo)
            if len(titulo) < 10 or titulo_chave in titulos_vistos:
                continue

            urls_vistas.add(url_chave)
            titulos_vistos.add(titulo_chave)
            achados_url += 1
            ofertas.append(
                {
                    "loja": "Mercado Livre",
                    "titulo": titulo,
                    "titulo_chave": titulo_chave,
                    "preco": preco,
                    "url_base": url_chave,
                    "link_afiliado": converter_link_mercadolivre(href),
                }
            )

        logger.info(f"[Mercado Livre] {url} -> HTTP {status} | cards={len(cards)} | validas={achados_url}")
        if len(ofertas) >= 6:
            break

    return ofertas


# =========================
# GARIMPO SHOPEE (OPCIONAL COM PROXY RESIDENCIAL)
# =========================
async def buscar_shopee(session) -> list[dict]:
    if not PROXY_URL and not SHOPEE_SCRAPER_PREMIUM:
        return []

    ofertas = []
    headers_shopee = {
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 13; SM-S918B) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
        ),
        "Accept": "application/json",
        "Referer": "https://shopee.com.br/",
        "X-Requested-With": "XMLHttpRequest",
    }

    for termo in PALAVRAS_CHAVE_CURVA_A[:1]:
        api_url = (
            f"https://shopee.com.br/api/v4/search/search_items"
            f"?by=relevancy&keyword={quote_plus(termo)}&limit=15&newest=0&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2"
        )

        status = 0
        body = ""

        if PROXY_URL:
            try:
                async with session.get(
                    api_url, headers=headers_shopee, proxy=PROXY_URL, timeout=ClientTimeout(total=30)
                ) as resp:
                    status = resp.status
                    body = await resp.text(errors="ignore")
                logger.info(f"[Shopee PROXY_URL] '{termo}' -> HTTP {status}")
            except Exception as exc:
                logger.warning(f"[Shopee PROXY_URL] erro: {type(exc).__name__}: {exc}")

        elif SCRAPER_API_KEY and SHOPEE_SCRAPER_PREMIUM:
            alvo = (
                f"https://api.scraperapi.com?api_key={SCRAPER_API_KEY}"
                f"&country_code=br&premium=true&url={quote_plus(api_url)}"
            )
            try:
                async with session.get(alvo, timeout=ClientTimeout(total=45)) as resp:
                    status = resp.status
                    body = await resp.text(errors="ignore")
                logger.info(f"[Shopee Premium BR] '{termo}' -> HTTP {status}")
            except Exception as exc:
                logger.warning(f"[Shopee ScraperAPI] erro: {type(exc).__name__}: {exc}")

        if status != 200 or not body:
            continue

        try:
            dados = json.loads(body)
            for entry in dados.get("items") or []:
                info = entry.get("item_basic") or entry
                nome = cortar_titulo_limpo(limpar_texto_puro(info.get("name", "")), 120)
                raw_price = info.get("price") or 0
                preco = raw_price / 100000.0 if raw_price > 100000 else float(raw_price)
                itemid = info.get("itemid")
                shopid = info.get("shopid")
                if not nome or not itemid or not shopid or preco < TICKET_MINIMO:
                    continue

                url_prod = f"https://shopee.com.br/product/{shopid}/{itemid}"
                ofertas.append(
                    {
                        "loja": "Shopee",
                        "titulo": nome,
                        "titulo_chave": normalizar_titulo_chave(nome),
                        "preco": preco,
                        "url_base": normalizar_url_chave(url_prod),
                        "link_afiliado": montar_link_shopee(url_prod),
                    }
                )
        except Exception as exc:
            logger.warning(f"[Shopee Parse] Erro ao processar JSON: {exc}")

    return ofertas


# =========================
# COPYWRITING + FORMATAÇÃO
# =========================
def _chamar_gemini_beneficio(titulo: str, loja: str) -> str:
    client = DEPS["genai_client"]
    if not client:
        return "Excelente custo-benefício com alta procura e utilidade prática imediata."

    prompt = (
        f"Produto: {titulo}\n"
        f"Loja: {loja}\n\n"
        "Escreva EXATAMENTE 1 frase curta e direta (máximo 130 caracteres) destacando o principal "
        "benefício prático ou aplicação deste produto para o comprador.\n"
        "REGRAS RÍGIDAS:\n"
        "- NÃO inclua preço, nem nome da loja.\n"
        "- NÃO inclua links, URLs, tags HTML (<a>, <b>, <i>), nem colchetes [] ou asteriscos **.\n"
        "- NÃO escreva chamadas como 'Compre agora' ou 'Garanta o seu'.\n"
        "- Retorne apenas texto puro em português do Brasil."
    )

    try:
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        texto = limpar_texto_puro(resp.text or "")
        if len(texto) >= 15:
            return texto[:160]
    except Exception as exc:
        logger.warning(f"[Gemini] Erro ao gerar benefício (usando padrão): {exc}")

    return "Excelente custo-benefício com alta procura e utilidade prática imediata."


async def gerar_mensagem_formatada(produto: dict) -> str:
    beneficio = await asyncio.to_thread(_chamar_gemini_beneficio, produto["titulo"], produto["loja"])
    link_final = converter_link_afiliado(produto["link_afiliado"], produto["loja"])

    selo = "🔥 <b>CURVA A · TICKET ALTO</b>" if produto["preco"] >= 300.0 else "⚡ <b>ACHADO DE ALTO GIRO</b>"

    titulo_safe = html.escape(limpar_texto_puro(produto["titulo"]))
    beneficio_safe = html.escape(limpar_texto_puro(beneficio))
    preco_safe = html.escape(formatar_brl(produto["preco"]))
    loja_safe = html.escape(produto["loja"])
    url_safe = html.escape(link_final, quote=True)

    aviso_compliance = ""
    if produto["loja"] == "Amazon Brasil":
        aviso_compliance = "\n📌 <i>Preço sujeito a alteração · #publi (Associado Amazon)</i>"

    return (
        f"{selo}\n"
        f"<b>{titulo_safe}</b>\n\n"
        f"🛠️ {beneficio_safe}\n\n"
        f"💰 <b>Por apenas: {preco_safe}</b>\n"
        f"🏪 Loja: <i>{loja_safe}</i>"
        f"{aviso_compliance}\n\n"
        f"🔗 <a href=\"{url_safe}\">Garantir oferta na {loja_safe}</a>"
    )


# =========================
# ENVIO TELEGRAM E CICLO
# =========================
async def publicar_no_telegram(mensagem_html: str) -> tuple[bool, str | None]:
    if not TELEGRAM_TOKEN:
        erro = "TELEGRAM_TOKEN não configurado."
        ESTADO["ultimo_erro_telegram"] = erro
        return False, erro

    chat_id, aviso = normalizar_canal_id(CANAL_ID_RAW)
    if aviso:
        ESTADO["ultimo_erro_telegram"] = aviso
        return False, aviso

    Bot = DEPS["Bot"]
    ParseMode = DEPS["ParseMode"]

    try:
        async with Bot(token=TELEGRAM_TOKEN) as bot:
            await bot.send_message(
                chat_id=chat_id,
                text=mensagem_html,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=False,
            )
        ESTADO["ultimo_erro_telegram"] = None
        return True, None
    except Exception as exc:
        erro = f"chat_id='{chat_id}' -> {type(exc).__name__}: {exc}"
        ESTADO["ultimo_erro_telegram"] = erro
        logger.error(f"[Telegram] Falha ao enviar mensagem: {erro}")
        return False, erro


async def executar_ciclo_ofertas(origem: str = "agendado", forcar: bool = False) -> dict:
    if ESTADO["ciclo_em_andamento"]:
        return {"ok": False, "detalhe": "Ciclo já está em execução."}

    ESTADO["ciclo_em_andamento"] = True
    try:
        await garantir_dependencias()

        async with aiohttp.ClientSession() as session:
            ofertas_amazon, ofertas_meli, ofertas_mecanico, ofertas_shopee = await asyncio.gather(
                buscar_amazon(session),
                buscar_mercadolivre(session),
                buscar_loja_mecanico(session),
                buscar_shopee(session),
            )

        todas_brutas = []
        max_len = max(
            len(ofertas_amazon),
            len(ofertas_meli),
            len(ofertas_mecanico),
            len(ofertas_shopee),
            0,
        )
        for i in range(max_len):
            if i < len(ofertas_amazon):
                todas_brutas.append(ofertas_amazon[i])
            if i < len(ofertas_meli):
                todas_brutas.append(ofertas_meli[i])
            if i < len(ofertas_mecanico):
                todas_brutas.append(ofertas_mecanico[i])
            if i < len(ofertas_shopee):
                todas_brutas.append(ofertas_shopee[i])

        vistas_ciclo_titulo = set()
        vistas_ciclo_url = set()
        novas = []

        for o in todas_brutas:
            u_key = o["url_base"]
            t_key = o["titulo_chave"]
            if u_key in vistas_ciclo_url or t_key in vistas_ciclo_titulo:
                continue
            vistas_ciclo_url.add(u_key)
            vistas_ciclo_titulo.add(t_key)

            if not forcar:
                if u_key in ESTADO["urls_enviadas"] or t_key in ESTADO["titulos_enviados"]:
                    continue
            novas.append(o)

        limite_envio = 1 if forcar else MAX_POSTS_POR_CICLO
        enviadas_agora = 0
        ultimo_erro = None

        for oferta in novas[:limite_envio]:
            msg_html = await gerar_mensagem_formatada(oferta)
            sucesso, erro = await publicar_no_telegram(msg_html)
            if sucesso:
                ESTADO["urls_enviadas"].add(oferta["url_base"])
                ESTADO["titulos_enviados"].add(oferta["titulo_chave"])
                salvar_cache(ESTADO["urls_enviadas"], ESTADO["titulos_enviados"])
                ESTADO["ofertas_enviadas"] += 1
                enviadas_agora += 1
                await asyncio.sleep(3)
            else:
                ultimo_erro = erro
                break

        chat_id_norm, _ = normalizar_canal_id(CANAL_ID_RAW)
        ESTADO["ultimo_ciclo"] = datetime.now(timezone.utc).isoformat()
        ESTADO["ultimo_resumo_lojas"] = {
            "amazon": len(ofertas_amazon),
            "mercado_livre": len(ofertas_meli),
            "loja_mecanico": len(ofertas_mecanico),
            "shopee": len(ofertas_shopee),
        }
        logger.info(
            f"Ciclo ({origem}) concluído. Amazon={len(ofertas_amazon)}, ML={len(ofertas_meli)}, "
            f"Mecânico={len(ofertas_mecanico)}, Shopee={len(ofertas_shopee)} | Novas={len(novas)} | Publicadas={enviadas_agora}"
        )
        return {
            "ok": enviadas_agora > 0 or ultimo_erro is None,
            "origem": origem,
            "forcar": forcar,
            "canal_id_usado": chat_id_norm,
            "encontradas": len(todas_brutas),
            "novas_disponiveis": len(novas),
            "detalhe_lojas": ESTADO["ultimo_resumo_lojas"],
            "publicadas": enviadas_agora,
            "erro_telegram": ultimo_erro,
        }
    finally:
        ESTADO["ciclo_em_andamento"] = False


async def loop_agendador():
    await asyncio.sleep(20)
    while True:
        try:
            await executar_ciclo_ofertas(origem="agendado")
        except Exception as exc:
            logger.error(f"Erro inesperado no loop: {exc}")
        await asyncio.sleep(INTERVALO_MINUTOS * 60)


async def loop_keep_alive():
    if not KEEP_ALIVE_URL:
        return

    alvo = f"{KEEP_ALIVE_URL}/Health"
    await asyncio.sleep(30)
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(alvo, timeout=ClientTimeout(total=15)) as resp:
                    logger.info(f"[Keep-Alive Self-Ping] {alvo} -> HTTP {resp.status}")
            except Exception as exc:
                logger.warning(f"[Keep-Alive Self-Ping] Falha: {type(exc).__name__}: {exc}")
            await asyncio.sleep(PING_INTERVALO_SEGUNDOS)


# =========================
# ROTAS HTTP
# =========================
async def handle_health(request):
    ESTADO["ultimo_health_check"] = datetime.now(timezone.utc).isoformat()
    ESTADO["total_pings_health"] += 1
    return web.json_response(
        {
            "ok": True,
            "status": "healthy",
            "service": "bot-magnum",
            "uptime_since": ESTADO["iniciado_em"],
            "pings": ESTADO["total_pings_health"],
        }
    )


async def handle_status(request):
    meli_word, meli_tool = extrair_config_meli(MELI_AFFILIATE, MELI_TOOL)
    chat_id_norm, aviso_canal = normalizar_canal_id(CANAL_ID_RAW)
    return web.json_response(
        {
            "ok": True,
            "iniciado_em": ESTADO["iniciado_em"],
            "ultimo_ciclo": ESTADO["ultimo_ciclo"],
            "ultimo_health_check": ESTADO["ultimo_health_check"],
            "total_pings_health": ESTADO["total_pings_health"],
            "ofertas_enviadas_sessao": ESTADO["ofertas_enviadas"],
            "itens_no_cache": len(ESTADO["titulos_enviados"]),
            "ultimo_resumo_lojas": ESTADO["ultimo_resumo_lojas"],
            "ultimo_erro_telegram": ESTADO["ultimo_erro_telegram"] or aviso_canal,
            "ticket_minimo": TICKET_MINIMO,
            "intervalo_minutos": INTERVALO_MINUTOS,
            "config": {
                "telegram_ok": bool(TELEGRAM_TOKEN),
                "canal_id_usado": chat_id_norm,
                "gemini_ok": bool(GEMINI_API_KEY),
                "scraper_api_ok": bool(SCRAPER_API_KEY),
                "amazon_tag": AMAZON_TAG or None,
                "loja_mecanico_ok": bool(extrair_codigo_mecanico(LOJA_MECANICO_ID_RAW)),
                "meli_affiliate_ok": bool(meli_word),
                "meli_tool_ok": bool(meli_tool),
                "shopee_id_ok": bool(SHOPEE_AFFILIATE_ID),
                "proxy_url_ok": bool(PROXY_URL),
            },
        }
    )


async def handle_disparar_teste(request):
    forcar = request.query.get("forcar", "0") in ("1", "true", "sim")
    resultado = await executar_ciclo_ofertas(origem="manual", forcar=forcar)
    return web.json_response(resultado)


async def handle_limpar_cache(request):
    ESTADO["urls_enviadas"].clear()
    ESTADO["titulos_enviados"].clear()
    salvar_cache(set(), set())
    return web.json_response({"ok": True, "detalhe": "Cache de URLs e títulos zerado."})


async def handle_testar_envio(request):
    await garantir_dependencias()
    chat_id_norm, aviso = normalizar_canal_id(CANAL_ID_RAW)
    if aviso:
        return web.json_response({"ok": False, "canal_id": chat_id_norm, "erro": aviso}, status=400)

    msg = "🤖 <b>Teste de Transmissão MAGNUM</b>\n\nConexão e permissões validadas."
    ok, erro = await publicar_no_telegram(msg)
    return web.json_response({"ok": ok, "canal_id_usado": chat_id_norm, "erro_telegram": erro})


async def handle_descobrir_chats(request):
    await garantir_dependencias()
    if not TELEGRAM_TOKEN:
        return web.json_response({"ok": False, "erro": "TELEGRAM_TOKEN ausente."}, status=400)

    Bot = DEPS["Bot"]
    chats_encontrados = {}
    try:
        async with Bot(token=TELEGRAM_TOKEN) as bot:
            updates = await bot.get_updates(limit=30, timeout=5)
            for upd in updates:
                for msg_obj in (upd.message, upd.channel_post, upd.edited_message):
                    if msg_obj and msg_obj.chat:
                        c = msg_obj.chat
                        chats_encontrados[str(c.id)] = {
                            "chat_id": str(c.id),
                            "tipo": c.type,
                            "titulo": c.title or c.username or c.first_name,
                            "username": f"@{c.username}" if c.username else None,
                        }
                if upd.my_chat_member and upd.my_chat_member.chat:
                    c = upd.my_chat_member.chat
                    chats_encontrados[str(c.id)] = {
                        "chat_id": str(c.id),
                        "tipo": c.type,
                        "titulo": c.title or c.username or c.first_name,
                        "status_bot": upd.my_chat_member.new_chat_member.status,
                    }
        return web.json_response({"ok": True, "chats": list(chats_encontrados.values())})
    except Exception as exc:
        return web.json_response({"ok": False, "erro": f"{type(exc).__name__}: {exc}"}, status=500)


async def iniciar_app():
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/health/", handle_health)
    app.router.add_get("/Health", handle_health)
    app.router.add_get("/Health/", handle_health)
    app.router.add_get("/status", handle_status)
    app.router.add_get("/disparar-teste", handle_disparar_teste)
    app.router.add_get("/limpar-cache", handle_limpar_cache)
    app.router.add_get("/testar-envio", handle_testar_envio)
    app.router.add_get("/descobrir-chats", handle_descobrir_chats)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    logger.info(f"Servidor HTTP aberto IMEDIATAMENTE na porta {PORT}")

    asyncio.create_task(loop_agendador())
    asyncio.create_task(loop_keep_alive())
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(iniciar_app())
