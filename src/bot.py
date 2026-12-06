import asyncio
import html
import json
import logging
import os
import re
from pathlib import Path
from urllib.parse import parse_qsl, quote_plus, urlencode, urljoin, urlparse, urlunparse

from aiohttp import ClientSession, ClientTimeout, web

# ==============================================================================
# LOGGING SEGURO (Silencia URLs com token do Telegram)
# ==============================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - BotMagnum - %(levelname)s - %(message)s",
)
logger = logging.getLogger("BotMagnum")
for noisy in ("httpx", "httpcore", "telegram", "telegram.ext"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

# ==============================================================================
# CONFIGURAÇÕES E CREDENCIAIS (via Variáveis de Ambiente do Render)
# ==============================================================================
PORT = int(os.getenv("PORT", "10000"))
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com").rstrip("/")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CANAL_ID = os.getenv("CANAL_ID", "-1005729333678").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY", "").strip()
PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

TICKET_MINIMO = float(os.getenv("TICKET_MINIMO", "120.0"))
TICKET_CURVA_A = float(os.getenv("TICKET_CURVA_A", "300.0"))
INTERVALO_MINUTOS = int(os.getenv("INTERVALO_MINUTOS", "60"))
MAX_POSTS_POR_CICLO = int(os.getenv("MAX_POSTS_POR_CICLO", "3"))

MAGALU_SCRAPER_ATIVO = os.getenv("MAGALU_SCRAPER_ATIVO", "false").lower() == "true"
SHOPEE_SCRAPER_PREMIUM = os.getenv("SHOPEE_SCRAPER_PREMIUM", "false").lower() == "true"

_raw_amz = os.getenv("AMAZON_TAG", "domoliver7-20").strip()
AMAZON_TAG = _raw_amz.split()[0] if _raw_amz else "domoliver7-20"

_raw_meli = os.getenv("MELI_AFFILIATE", "").strip()
MELI_AFFILIATE = _raw_meli if "matt_" in _raw_meli else "matt_word=adrianomotosdeoliveira&matt_tool=50876663"

_raw_mec = os.getenv("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==").strip()
if "parceiro=" in _raw_mec:
    _qs = dict(parse_qsl(urlparse(_raw_mec).query))
    LOJA_MECANICO_ID = _qs.get("parceiro", _raw_mec)
else:
    LOJA_MECANICO_ID = _raw_mec

MAGALU_LOJA = os.getenv("MAGALU_LOJA", "magazinein_33035").strip().strip("/")
if "/" in MAGALU_LOJA:
    MAGALU_LOJA = [p for p in urlparse(MAGALU_LOJA).path.split("/") if p][0] if "http" in MAGALU_LOJA else MAGALU_LOJA.split("/")[-1]

SHOPEE_AFFILIATE_ID = (
    os.getenv("SHOPEE_AFFILIATE_ID", "").strip()
    or os.getenv("SHOPEE_APPEE_APP_ID", "").strip()
    or "18325650199"
)

HISTORICO_PATH = Path("/tmp/magnum_enviados.json")
HEADERS_BROWSER = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
}

TERMOS_MECANICO = [
    "jogo ferramentas",
    "parafusadeira",
    "solda inversora",
    "compressor ar",
    "martelete",
    "esmerilhadeira",
    "lavadora alta pressao",
    "chave catraca",
    "gerador energia",
    "macaco jacare",
    "aspirador po agua",
    "serra circular",
]

TERMOS_MAGALU = [
    "parafusadeira",
    "lavadora alta pressao",
    "air fryer",
    "esmerilhadeira",
    "smart tv",
    "furadeira impacto",
]

URLS_AMAZON_ROTACAO = [
    "https://www.amazon.com.br/gp/bestsellers/hi",
    "https://www.amazon.com.br/gp/bestsellers/beauty",
    "https://www.amazon.com.br/gp/bestsellers/kitchen",
    "https://www.amazon.com.br/gp/bestsellers/appliances",
    "https://www.amazon.com.br/gp/bestsellers/home",
    "https://www.amazon.com.br/gp/bestsellers/furniture",
    "https://www.amazon.com.br/gp/bestsellers/electronics",
    "https://www.amazon.com.br/gp/bestsellers/computers",
    "https://www.amazon.com.br/gp/bestsellers/automotive",
    "https://www.amazon.com.br/gp/bestsellers/lawn-and-garden",
    "https://www.amazon.com.br/gp/bestsellers/sports",
    "https://www.amazon.com.br/gp/bestsellers/pet-supplies",
    "https://www.amazon.com.br/gp/bestsellers/hpc",
]

ANGULOS_COPY = [
    "Foque em potência real e resistência para quem não quer ferramenta ou aparelho arriando no meio do uso.",
    "Foque em independência e economia prática: ter o item certo resolve o problema na hora sem depender de ninguém.",
    "Foque em custo-benefício raro no valor à vista e durabilidade de longo prazo para casa, carro ou trabalho.",
    "Foque em desejo imediato e padrão elevado (ótimo para uso próprio exigente ou presente marcante sem errar).",
    "Foque em eficiência e agilidade na rotina: faz o dia render muito mais com resultado profissional.",
]

BeautifulSoup = None
genai = None
Bot = None
_ciclo_contador = 0
_ciclo_lock = asyncio.Lock()


# ==============================================================================
# UTILITÁRIOS DE TEXTO, PREÇO, URL E PERSISTÊNCIA
# ==============================================================================
def carregar_dependencias():
    global BeautifulSoup, genai, Bot
    if BeautifulSoup is None:
        from bs4 import BeautifulSoup as _BS4
        from google import genai as _genai
        from telegram import Bot as _Bot

        BeautifulSoup = _BS4
        genai = _genai
        Bot = _Bot
        logger.info("Dependências (Gemini, Telegram, BS4) carregadas com sucesso.")


def carregar_historico() -> dict:
    if HISTORICO_PATH.exists():
        try:
            data = json.loads(HISTORICO_PATH.read_text(encoding="utf-8"))
            return {
                "urls": list(data.get("urls", []))[-800:],
                "titulos": list(data.get("titulos", []))[-800:],
            }
        except Exception:
            pass
    return {"urls": [], "titulos": []}


def salvar_historico(hist: dict):
    try:
        payload = {
            "urls": hist["urls"][-800:],
            "titulos": hist["titulos"][-800:],
        }
        HISTORICO_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        logger.warning(f"Falha ao salvar histórico: {exc}")


def limpar_texto_puro(texto: str) -> str:
    if not texto:
        return ""
    sem_tags = re.sub(r"<[^>]+>", " ", str(texto))
    sem_placeholders = re.sub(r"\b(LINK_AQUI|URL_AQUI)\b", "", sem_tags, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", html.unescape(sem_placeholders)).strip()


def limpar_titulo_produto(titulo: str) -> str:
    t = limpar_texto_puro(titulo)
    t = re.sub(r"\s+\d(?:[.,]\d{1,2})?\s*\(\s*\d+\s*\).*$", "", t)
    t = re.sub(r"\s+Entrega\s+Frete.*$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+Frete\s+Gr[aá]t(?:is)?.*$", "", t, flags=re.IGNORECASE)
    return t.strip(" -|·")


def normalizar_titulo_chave(titulo: str) -> str:
    limpo = re.sub(r"[^a-z0-9]", "", limpar_titulo_produto(titulo).lower())
    return limpo[:65]


def normalizar_url_canonica(url: str) -> str:
    p = urlparse(url)
    return urlunparse((p.scheme or "https", p.netloc.lower(), p.path.rstrip("/"), "", "", ""))


def garantir_url_vitrine_magalu(href: str) -> str:
    p = urlparse(urljoin("https://www.magazinevoce.com.br", href))
    path = p.path.strip("/")
    if path.startswith("magazine"):
        partes = path.split("/", 1)
        resto = partes[1] if len(partes) > 1 else ""
    else:
        resto = path
    if not resto or "/p/" not in f"/{resto}":
        return ""
    return f"https://www.magazinevoce.com.br/{MAGALU_LOJA}/{resto}".rstrip("/") + "/"


def parse_preco_brl_estrito(texto: str) -> float | None:
    if not texto:
        return None
    limpo = re.sub(
        r"\b\d{1,2}\s*x\s*(?:de\s*)?R\$\s*[\d\.]+,\d{2}(?:\s*(?:s/|sem|com)?\s*juros)?",
        " ",
        texto,
        flags=re.IGNORECASE,
    )
    limpo = re.sub(
        r"em\s+at[eé]\s+\d{1,2}\s*x[^R\n]{0,25}R\$\s*[\d\.]+,\d{2}",
        " ",
        limpo,
        flags=re.IGNORECASE,
    )
    encontrados = re.findall(r"R\$\s*([\d]{1,3}(?:\.[\d]{3})*,[\d]{2}|[\d]+,[\d]{2})", limpo)
    valores = []
    for raw in encontrados:
        try:
            v = float(raw.replace(".", "").replace(",", "."))
            if v >= 50.0:
                valores.append(v)
        except ValueError:
            continue
    if not valores:
        return None
    return min(valores)


def formatar_brl(valor: float) -> str:
    inteiro, dec = f"{valor:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{dec}"


def montar_link_afiliado(url_base: str, loja: str) -> str:
    if loja == "Magalu":
        return url_base
    p = urlparse(url_base)
    params = dict(parse_qsl(p.query))
    if loja == "Amazon Brasil":
        params["tag"] = AMAZON_TAG
    elif loja == "Loja do Mecânico":
        params["parceiro"] = LOJA_MECANICO_ID
    elif loja == "Mercado Livre":
        for k, v in parse_qsl(MELI_AFFILIATE):
            params[k] = v
    elif loja == "Shopee":
        params["af_siteid"] = SHOPEE_AFFILIATE_ID
    return urlunparse((p.scheme or "https", p.netloc, p.path, p.params, urlencode(params), ""))


# ==============================================================================
# HTTP CLIENT COM SCRAPERAPI / RETRY ANTI-499
# ==============================================================================
async def fetch_html(session: ClientSession, url: str, usar_scraperapi: bool = True) -> tuple[int, str]:
    if usar_scraperapi and SCRAPER_API_KEY:
        api_url = (
            f"https://api.scraperapi.com/?api_key={SCRAPER_API_KEY}"
            f"&url={quote_plus(url)}"
        )
        for tentativa in range(2):
            try:
                async with session.get(api_url, timeout=ClientTimeout(total=55)) as resp:
                    body = await resp.text(errors="ignore")
                    if resp.status in (429, 499) and tentativa == 0:
                        logger.info(f"[ScraperAPI] HTTP {resp.status} em {url}; repetindo em 3s...")
                        await asyncio.sleep(3)
                        continue
                    return resp.status, body
            except Exception as exc:
                logger.warning(f"Erro ScraperAPI em {url}: {exc}")
                if tentativa == 0:
                    await asyncio.sleep(2)
                    continue
                return 599, ""

    try:
        async with session.get(
            url,
            headers=HEADERS_BROWSER,
            proxy=PROXY_URL,
            timeout=ClientTimeout(total=25),
        ) as resp:
            body = await resp.text(errors="ignore")
            return resp.status, body
    except Exception as exc:
        logger.warning(f"Erro HTTP direto em {url}: {exc}")
        return 599, ""


# ==============================================================================
# SCRAPERS SEQUENCIAIS POR LOJA
# ==============================================================================
async def raspar_loja_mecanico(session: ClientSession, ciclo_idx: int) -> list[dict]:
    ofertas = []
    termo = TERMOS_MECANICO[ciclo_idx % len(TERMOS_MECANICO)]
    url = f"https://www.lojadomecanico.com.br/busca?q={quote_plus(termo)}"

    status, html_text = await fetch_html(session, url, usar_scraperapi=bool(SCRAPER_API_KEY))
    if status != 200 or not html_text:
        logger.info(f"[Loja do Mecânico] {url} -> HTTP {status}")
        return ofertas
    if "radware" in html_text.lower() or "shieldsquare" in html_text.lower():
        logger.warning(f"[Loja do Mecânico] Bloqueio Radware detectado em {url}")
        return ofertas

    soup = BeautifulSoup(html_text, "html.parser")
    links = soup.select('a[href*="/produto/"]')
    validas = 0
    vistos_pagina = set()

    for a_tag in links:
        href = a_tag.get("href", "").strip()
        if not href:
            continue
        full_url = normalizar_url_canonica(urljoin("https://www.lojadomecanico.com.br", href))
        if full_url in vistos_pagina:
            continue

        container = a_tag
        for _ in range(5):
            parent = container.parent
            if parent is None:
                break
            urls_no_bloco = {
                normalizar_url_canonica(urljoin("https://www.lojadomecanico.com.br", l.get("href", "")))
                for l in parent.select('a[href*="/produto/"]')
                if l.get("href")
            }
            if len(urls_no_bloco) > 1:
                break
            container = parent

        texto_card = container.get_text(" ", strip=True)
        preco = parse_preco_brl_estrito(texto_card)
        if not preco or preco < TICKET_MINIMO:
            continue

        titulo = ""
        for sel in ("h2", "h3", ".product-name", "[class*='name']", "[class*='title']"):
            el = container.select_one(sel)
            if el and len(el.get_text(strip=True)) >= 8:
                titulo = limpar_titulo_produto(el.get_text(" ", strip=True))
                break
        if not titulo:
            titulo = limpar_titulo_produto(a_tag.get("title") or a_tag.get_text(" ", strip=True))
        if len(titulo) < 10:
            continue

        vistos_pagina.add(full_url)
        validas += 1
        ofertas.append(
            {
                "loja": "Loja do Mecânico",
                "titulo": titulo[:130],
                "preco": preco,
                "url": montar_link_afiliado(full_url, "Loja do Mecânico"),
                "url_canonica": full_url,
            }
        )

    logger.info(f"[Loja do Mecânico] {url} -> HTTP {status} | links={len(links)} | validas={validas}")
    return ofertas


async def raspar_amazon_br(session: ClientSession, ciclo_idx: int, urls_enviadas: set[str]) -> list[dict]:
    ofertas = []
    for offset in range(2):
        url = URLS_AMAZON_ROTACAO[(ciclo_idx + offset) % len(URLS_AMAZON_ROTACAO)]
        if offset > 0:
            await asyncio.sleep(2)

        status, html_text = await fetch_html(session, url, usar_scraperapi=bool(SCRAPER_API_KEY))
        if status != 200 or not html_text:
            logger.info(f"[Amazon Brasil] {url} -> HTTP {status}")
            continue

        soup = BeautifulSoup(html_text, "html.parser")
        cards = soup.select('div.zg-grid-general-faceout, div[data-component-type="s-search-result"]')
        if not cards:
            page_title = limpar_texto_puro(soup.title.string) if soup.title and soup.title.string else "sem_title"
            tem_captcha = any(k in html_text.lower() for k in ("opfcaptcha", "validatecaptcha", "digite os caracteres"))
            logger.info(f"[Amazon Brasil] {url} -> HTTP 200 | cards=0 | captcha={tem_captcha} | title='{page_title[:60]}'")
            continue

        validas = 0
        novas_nesta_url = 0
        for card in cards:
            a_tag = card.select_one('a[href*="/dp/"]')
            if not a_tag:
                continue
            m_asin = re.search(r"/dp/([A-Z0-9]{10})", a_tag.get("href", ""))
            if not m_asin:
                continue
            url_prod = f"https://www.amazon.com.br/dp/{m_asin.group(1)}"

            preco = None
            for p_sel in ("span.a-price span.a-offscreen", "span.p13n-sc-price", "span[class*='p13n-sc-price']"):
                el_p = card.select_one(p_sel)
                if el_p:
                    preco = parse_preco_brl_estrito(el_p.get_text(" ", strip=True))
                    if preco:
                        break
            if not preco:
                preco = parse_preco_brl_estrito(card.get_text(" ", strip=True))
            if not preco or preco < TICKET_MINIMO:
                continue

            titulo_el = card.select_one("h2, ._cDEzb_p13n-sc-css-line-clamp-3_g3dy1, span.a-size-base-plus")
            titulo = limpar_titulo_produto(titulo_el.get_text(" ", strip=True) if titulo_el else a_tag.get_text(" ", strip=True))
            if len(titulo) < 10:
                continue

            validas += 1
            if url_prod not in urls_enviadas:
                novas_nesta_url += 1
            ofertas.append(
                {
                    "loja": "Amazon Brasil",
                    "titulo": titulo[:130],
                    "preco": preco,
                    "url": montar_link_afiliado(url_prod, "Amazon Brasil"),
                    "url_canonica": url_prod,
                }
            )

        logger.info(f"[Amazon Brasil] {url} -> HTTP 200 | cards={len(cards)} | validas={validas} | ineditas={novas_nesta_url}")
        if novas_nesta_url >= 2:
            break

    return ofertas


async def raspar_magalu(session: ClientSession, ciclo_idx: int) -> list[dict]:
    if not PROXY_URL and not MAGALU_SCRAPER_ATIVO:
        logger.info("[Magalu] Em standby (economizando créditos até proxy/API).")
        return []
    if not MAGALU_LOJA:
        return []

    ofertas = []
    termo = TERMOS_MAGALU[ciclo_idx % len(TERMOS_MAGALU)]
    url = f"https://www.magazinevoce.com.br/{MAGALU_LOJA}/busca/{quote_plus(termo)}/"

    status, html_text = await fetch_html(session, url, usar_scraperapi=bool(SCRAPER_API_KEY) and not PROXY_URL)
    if status != 200 or not html_text:
        logger.info(f"[Magalu] {url} -> HTTP {status}")
        return ofertas

    soup = BeautifulSoup(html_text, "html.parser")
    page_title = limpar_texto_puro(soup.title.string) if soup.title and soup.title.string else "sem_title"
    if "captcha magalu" in page_title.lower() or "az-request-verify" in html_text.lower():
        logger.info(f"[Magalu] {url} -> HTTP {status} | bloqueio='{page_title[:50]}'")
        return ofertas

    vistos_pagina = set()
    validas = 0
    links = soup.select('a[href*="/p/"]')
    for a_tag in links:
        href = a_tag.get("href", "").strip()
        full_url = garantir_url_vitrine_magalu(href)
        if not full_url or full_url in vistos_pagina:
            continue

        container = a_tag
        for _ in range(5):
            parent = container.parent
            if parent is None:
                break
            urls_no_bloco = {
                garantir_url_vitrine_magalu(l.get("href", ""))
                for l in parent.select('a[href*="/p/"]')
                if l.get("href")
            }
            urls_no_bloco.discard("")
            if len(urls_no_bloco) > 1:
                break
            container = parent

        preco = parse_preco_brl_estrito(container.get_text(" ", strip=True))
        if not preco or preco < TICKET_MINIMO:
            continue

        titulo_el = container.select_one('h2, h3, [data-testid="product-title"]')
        titulo = limpar_titulo_produto(titulo_el.get_text(" ", strip=True) if titulo_el else a_tag.get_text(" ", strip=True))
        if len(titulo) < 10:
            continue

        vistos_pagina.add(full_url)
        validas += 1
        ofertas.append(
            {
                "loja": "Magalu",
                "titulo": titulo[:130],
                "preco": preco,
                "url": full_url,
                "url_canonica": normalizar_url_canonica(full_url),
            }
        )

    logger.info(f"[Magalu] {url} -> HTTP {status} | links={len(links)} | validas={validas}")
    return ofertas


async def raspar_mercado_livre(session: ClientSession) -> list[dict]:
    if not PROXY_URL:
        logger.info("[Mercado Livre] Em standby (sem PROXY_URL BR configurada).")
        return []
    return []


async def raspar_shopee(session: ClientSession) -> list[dict]:
    if not PROXY_URL and not SHOPEE_SCRAPER_PREMIUM:
        logger.info("[Shopee] Em standby (sem PROXY_URL BR configurada).")
        return []
    return []


# ==============================================================================
# INTELIGÊNCIA GEMINI (Curadoria de Ofertas + Copy de Alto Impacto)
# ==============================================================================
def distribuir_por_loja(candidatas: list[dict], limite: int) -> list[dict]:
    grupos: dict[str, list[dict]] = {}
    for o in candidatas:
        grupos.setdefault(o["loja"], []).append(o)
    selecionadas = []
    while len(selecionadas) < limite and any(grupos.values()):
        for loja in list(grupos.keys()):
            if grupos[loja] and len(selecionadas) < limite:
                selecionadas.append(grupos[loja].pop(0))
    return selecionadas


async def curar_ofertas_com_gemini(candidatas: list[dict], limite: int) -> list[dict]:
    if len(candidatas) <= limite or not GEMINI_API_KEY:
        return distribuir_por_loja(candidatas, limite)

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        amostra = distribuir_por_loja(candidatas, 24)
        lista_txt = "\n".join(
            f"{i} | {o['loja']} | {o['titulo']} | {formatar_brl(o['preco'])}"
            for i, o in enumerate(amostra)
        )
        prompt = (
            f"Você é o curador comercial do canal Achados Magnum (casa, eletrodomésticos, ferramentas, tech, beleza, cama mesa e banho).\n"
            f"Escolha exatamente {limite} índices da lista abaixo para publicar agora.\n"
            f"Regras:\n"
            f"- Misture obrigatoriamente as lojas disponíveis (se houver mais de uma loja, pegue itens de lojas diferentes).\n"
            f"- Varie categorias e prefira produtos fortes de alto desejo a acessórios simples.\n"
            f"- Responda APENAS um JSON com os índices escolhidos, exemplo: [0, 1, 2]\n\n"
            f"LISTA:\n{lista_txt}"
        )
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
        )
        raw = (resp.text or "").strip()
        m = re.search(r"\[[\d,\s]+\]", raw)
        if m:
            indices = json.loads(m.group(0))
            escolhidas = [amostra[i] for i in indices if isinstance(i, int) and 0 <= i < len(amostra)]
            unicas = []
            seen = set()
            for o in escolhidas:
                if o["url_canonica"] not in seen:
                    seen.add(o["url_canonica"])
                    unicas.append(o)
            if unicas:
                return unicas[:limite]
    except Exception as exc:
        logger.warning(f"Curadoria Gemini falhou, usando distribuição padrão: {exc}")

    return distribuir_por_loja(candidatas, limite)


async def gerar_gancho_impacto(titulo: str, preco: float, loja: str, idx: int) -> str:
    fallback = "Item de alta procura filtrado no menor valor à vista — oportunidade forte antes de virar estoque."
    if not GEMINI_API_KEY:
        return fallback
    angulo = ANGULOS_COPY[idx % len(ANGULOS_COPY)]
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Você é um copywriter afiado de ofertas para o canal Achados Magnum.\n"
            f"Escreva 1 frase de impacto forte, direta e magnética em português (entre 12 e 22 palavras) que desperte vontade imediata de clicar.\n"
            f"Diretriz deste post: {angulo}\n"
            f"Proibições: NÃO use frases genéricas tipo 'oferece praticidade', NÃO cite preço, loja, links, emojis, aspas ou HTML, e NÃO invente descontos falsos.\n"
            f"Produto: {titulo}"
        )
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
        )
        frase = limpar_texto_puro(resp.text or "").strip(' "\'')
        return frase if len(frase) >= 14 else fallback
    except Exception as exc:
        logger.warning(f"Gemini hook falhou: {exc}")
        return fallback


def montar_mensagem_telegram(oferta: dict, gancho: str, idx: int) -> str:
    if oferta["preco"] >= TICKET_CURVA_A:
        selos = [
            "🔥 <b>CURVA A · PESO PESADO</b>",
            "💎 <b>CURVA A · TICKET ALTO</b>",
            "🎯 <b>CURVA A · ESCOLHA PRO</b>",
        ]
    else:
        selos = [
            "⚡ <b>ACHADO DE ALTO GIRO</b>",
            "🚀 <b>GIRO RÁPIDO · OPORTUNIDADE</b>",
            "💥 <b>RADAR MAGNUM · DESTAQUE</b>",
        ]
    selo = selos[idx % len(selos)]

    titulo_seguro = html.escape(oferta["titulo"])
    gancho_seguro = html.escape(gancho)
    loja_segura = html.escape(oferta["loja"])
    url_segura = html.escape(oferta["url"], quote=True)
    preco_txt = formatar_brl(oferta["preco"])

    return (
        f"{selo}\n"
        f"<b>{titulo_seguro}</b>\n\n"
        f"🎯 {gancho_seguro}\n\n"
        f"💰 <b>À vista: {preco_txt}</b>\n"
        f"🏪 Loja oficial: {loja_segura}\n\n"
        f"👉 <a href=\"{url_segura}\">Ver preço e garantir na {loja_segura}</a>"
    )


# ==============================================================================
# CICLO PRINCIPAL DE COLETA E PUBLICAÇÃO
# ==============================================================================
async def executar_ciclo(origem: str = "agendado"):
    global _ciclo_contador
    if _ciclo_lock.locked():
        logger.info(f"Ciclo ({origem}) ignorado: outro ciclo já está em andamento.")
        return

    async with _ciclo_lock:
        carregar_dependencias()
        ciclo_idx = _ciclo_contador
        _ciclo_contador += 1

        hist = carregar_historico()
        urls_enviadas = set(hist["urls"])
        titulos_enviados = set(hist["titulos"])

        async with ClientSession() as session:
            amz = await raspar_amazon_br(session, ciclo_idx, urls_enviadas)
            await asyncio.sleep(2)
            mec = await raspar_loja_mecanico(session, ciclo_idx)
            mag = await raspar_magalu(session, ciclo_idx)
            ml = await raspar_mercado_livre(session)
            shp = await raspar_shopee(session)

        todas = amz + mec + mag + ml + shp
        novas = []
        vistos_agora = set()
        for item in todas:
            uc = item["url_canonica"]
            tk = normalizar_titulo_chave(item["titulo"])
            if uc in urls_enviadas or tk in titulos_enviados or uc in vistos_agora or tk in vistos_agora:
                continue
            vistos_agora.add(uc)
            vistos_agora.add(tk)
            novas.append(item)

        selecionadas = await curar_ofertas_com_gemini(novas, MAX_POSTS_POR_CICLO)
        publicadas = 0

        if selecionadas and TELEGRAM_TOKEN:
            bot = Bot(token=TELEGRAM_TOKEN)
            for pos, oferta in enumerate(selecionadas):
                idx_global = ciclo_idx * MAX_POSTS_POR_CICLO + pos
                gancho = await gerar_gancho_impacto(oferta["titulo"], oferta["preco"], oferta["loja"], idx_global)
                msg = montar_mensagem_telegram(oferta, gancho, idx_global)
                try:
                    await bot.send_message(
                        chat_id=CANAL_ID,
                        text=msg,
                        parse_mode="HTML",
                        disable_web_page_preview=False,
                    )
                    hist["urls"].append(oferta["url_canonica"])
                    hist["titulos"].append(normalizar_titulo_chave(oferta["titulo"]))
                    publicadas += 1
                    await asyncio.sleep(2)
                except Exception as exc:
                    logger.error(f"Erro ao enviar no Telegram: {exc}")

            salvar_historico(hist)

        logger.info(
            f"Ciclo ({origem}) concluído. Amazon={len(amz)}, Mecânico={len(mec)}, "
            f"Magalu={len(mag)}, ML={len(ml)}, Shopee={len(shp)} | Novas={len(novas)} | Publicadas={publicadas}"
        )


# ==============================================================================
# SERVIDOR HTTP + KEEP-ALIVE RENDER
# ==============================================================================
async def handle_health(request):
    return web.Response(text="Bot Magnum Online", status=200)


async def handle_no_content(request):
    return web.Response(status=204)


async def loop_ciclos():
    await asyncio.sleep(3)
    while True:
        try:
            await executar_ciclo("agendado")
        except Exception as exc:
            logger.error(f"Erro no ciclo agendado: {exc}")
        await asyncio.sleep(INTERVALO_MINUTOS * 60)


async def loop_keep_alive():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(f"{RENDER_URL}/Health", timeout=ClientTimeout(total=15)) as resp:
                    logger.info(f"[Keep-Alive Self-Ping] {RENDER_URL}/Health -> HTTP {resp.status}")
            except Exception as exc:
                logger.warning(f"[Keep-Alive Self-Ping] Falha: {exc}")
            await asyncio.sleep(240)


async def start_background_tasks(app):
    app["ciclos_task"] = asyncio.create_task(loop_ciclos())
    app["keepalive_task"] = asyncio.create_task(loop_keep_alive())


async def cleanup_background_tasks(app):
    for key in ("ciclos_task", "keepalive_task"):
        task = app.get(key)
        if task:
            task.cancel()


def main():
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/Health", handle_health)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/favicon.ico", handle_no_content)
    app.router.add_get("/favicon.png", handle_no_content)
    app.router.add_get("/favicon.gif", handle_no_content)
    app.router.add_get("/apple-touch-icon.png", handle_no_content)

    app.on_startup.append(start_background_tasks)
    app.on_cleanup.append(cleanup_background_tasks)

    logger.info(f"Servidor HTTP aberto IMEDIATAMENTE na porta {PORT}")
    web.run_app(app, host="0.0.0.0", port=PORT, print=None)


if __name__ == "__main__":
    main()
