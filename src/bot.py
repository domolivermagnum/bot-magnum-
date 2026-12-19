"""
bot.py — Achados Magnum & Dom Oliver | Estoicismo (Versao 2026-12-19-v14)
Arquivo UNICO completo para Render Free (512 MB RAM, Python 3.14, custo R$ 0).
"""

import asyncio
import base64
import datetime
import html
import io
import json
import math
import os
import re
import subprocess
import tempfile
import textwrap
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

try:
    import edge_tts
except Exception:
    edge_tts = None

try:
    import imageio_ffmpeg
except Exception:
    imageio_ffmpeg = None

try:
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
except Exception:
    Image = ImageDraw = ImageEnhance = ImageFilter = ImageFont = None


VERSAO = "2026-12-19-v14"
TZ_BRT = ZoneInfo("America/Sao_Paulo")
BOOT_BRT = datetime.datetime.now(TZ_BRT)

# Chaves secretas (SOMENTE via Environment do Render)
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

SCRAPINGANT_API_KEY = os.environ.get("SCRAPINGANT_API_KEY", "").strip()
ZENROWS_API_KEY = os.environ.get("ZENROWS_API_KEY", "").strip()
SCRAPEDO_TOKEN = os.environ.get("SCRAPEDO_TOKEN", "").strip()
SCRAPER_API_KEY = os.environ.get("SCRAPER_API_KEY", "").strip()

CANAL_ID = os.environ.get("CANAL_ID", "-1005729333678").strip()
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "1602279196").strip()
CANAL_TELEGRAM_URL = os.environ.get("CANAL_TELEGRAM_URL", "https://t.me/achadosmagnum").strip()
CANAL_WHATSAPP_URL = os.environ.get(
    "CANAL_WHATSAPP_URL",
    "https://whatsapp.com/channel/0029VbEAO3k6xCSXJKyy7i29",
).strip()

AMAZON_TAG = os.environ.get("AMAZON_TAG", "domoliver7-20").strip()
MELI_AFFILIATE = os.environ.get(
    "MELI_AFFILIATE",
    "matt_word=adrianomotosdeoliveira&matt_tool=50876663",
).strip()
MAGALU_LOJA = os.environ.get("MAGALU_LOJA", "magazinein_33035").strip()
SHOPEE_AFFILIATE_ID = os.environ.get("SHOPEE_AFFILIATE_ID", "18325650199").strip()
LOJA_MECANICO_ID = os.environ.get("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==").strip()

PORT = int(os.environ.get("PORT", "10000"))
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com").rstrip("/")
HORARIOS_OFERTA = [7, 12, 16, 20]
HORARIOS_COMUNIDADE = [7, 16]
HORA_ENQUETE = 12
HORA_GATILHO_ALMOCO = (13, 41)
HORA_RESUMO_DOMINGO = (20, 15)
PRECO_MINIMO = float(os.environ.get("PRECO_MINIMO", "59"))
MAX_LOJA_SEGUIDA = 2
SHOPEE_ATIVA_AUTO = False
AVISO_CONAR = "#publicidade · Link de afiliado Achados Magnum (você não paga nada a mais por isso)."
ARQ_PRECOS = "/tmp/magnum_precos.json"

VIDEO_W = 540
VIDEO_H = 960
VIDEO_FPS = 15
VIDEO_MAX_DURACAO_S = 26.0
VIDEO_FLASH_FRAMES = 2

VIDEO_AUTO_ATIVO = os.environ.get("VIDEO_AUTO_ATIVO", "true").strip().lower() in ("1", "true", "sim", "yes")
VIDEO_VOICE = os.environ.get("VIDEO_VOICE", "pt-BR-AntonioNeural").strip() or "pt-BR-AntonioNeural"
VIDEO_VOICE_FALLBACK = "pt-BR-FranciscaNeural"
VIDEO_RATE = os.environ.get("VIDEO_RATE", "+12%").strip() or "+12%"

YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET", "").strip()
YT_ACHADOS_REFRESH_TOKEN = os.environ.get("YT_ACHADOS_REFRESH_TOKEN", "").strip()
YT_PRIVACY_STATUS = os.environ.get("YT_PRIVACY_STATUS", "public").strip().lower()
if YT_PRIVACY_STATUS not in ("public", "unlisted", "private"):
    YT_PRIVACY_STATUS = "public"
try:
    YT_MAX_SHORTS_DIA = max(1, min(10, int(os.environ.get("YT_MAX_SHORTS_DIA", "4"))))
except ValueError:
    YT_MAX_SHORTS_DIA = 4

ESTOICO_FPS = 24
MAX_TG_DOWNLOAD_BYTES = 20 * 1024 * 1024
ESTOICO_MAX_DURACAO_S = 180.0
ESTOICO_SILENCE_DB = os.environ.get("ESTOICO_SILENCE_DB", "-32dB").strip() or "-32dB"
ESTOICO_SILENCE_MIN_DUR = 0.60
ESTOICO_SPEECH_PAD_S = 0.16

YT_ESTOICO_REFRESH_TOKEN = os.environ.get("YT_ESTOICO_REFRESH_TOKEN", "").strip()
YT_ESTOICO_PRIVACY = os.environ.get("YT_ESTOICO_PRIVACY", "unlisted").strip().lower()
if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):
    YT_ESTOICO_PRIVACY = "unlisted"

FB_ESTOICO_PAGE_ID = os.environ.get("FB_ESTOICO_PAGE_ID", "").strip()
FB_ESTOICO_PAGE_TOKEN = os.environ.get("FB_ESTOICO_PAGE_TOKEN", "").strip()

TIKTOK_CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
TIKTOK_CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
TIKTOK_REFRESH_TOKEN = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()
TIKTOK_ACCESS_TOKEN = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()

ESTOICO_MARCACOES = os.environ.get("ESTOICO_MARCACOES", "").strip()

_FONTS_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]
_FONTS_REG = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
]

COR_FUNDO = (14, 17, 24)
COR_CARD = (20, 25, 36, 232)
COR_AMBER = (251, 191, 36)
COR_DOURADO = (245, 198, 102)
COR_CREME = (252, 248, 236)
COR_BRANCO = (248, 250, 252)
COR_CINZA = (203, 213, 225)
COR_VERDE = (34, 197, 94)
COR_VERMELHO = (239, 68, 68)
COR_PRETO_ALPHA = (8, 10, 14, 218)

TERMOS_AUTO = [
    "parafusadeira furadeira",
    "fone bluetooth",
    "cafeteira eletrica",
    "air fryer",
    "kit ferramentas",
    "smartwatch",
    "lavadora alta pressao",
    "chaleira eletrica",
    "caixa de som bluetooth",
    "esmerilhadeira",
    "aspirador portatil",
    "suporte celular moto carro",
]

DICAS_COMUNIDADE = [
    "💡 Antes de clicar em qualquer promoção, confira sempre se o vendedor é confiável e se o valor final no carrinho continua compensando. Preço pode mudar rápido!",
    "💡 Dica rápida de economia: compare o preço à vista no Pix com o parcelado sem juros. Em ferramentas e eletrônicos, às vezes a diferença paga o frete.",
    "💡 Ative as notificações do @achadosmagnum para pegar as quedas de preço logo cedo — estoque de oferta real costuma acabar primeiro.",
    "💡 Ferramenta boa para uso doméstico não precisa ser industrial: bateria 12V já resolve a maioria dos reparos de casa com ótimo custo-benefício.",
]

ENQUETES_DIA = [
    ("Qual categoria você quer ver mais aqui hoje?", ["Ferramentas", "Eletrônicos/Tech", "Casa & Cozinha", "Moto/Carro"]),
    ("Qual faixa de preço mais te interessa?", ["R$ 60 a R$ 150", "R$ 150 a R$ 350", "R$ 350 a R$ 800", "Acima de R$ 800"]),
    ("Onde você prefere comprar online?", ["Amazon", "Mercado Livre", "Magalu", "Loja do Mecânico"]),
]

HEADERS_WEB = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.7,en;q=0.5",
}

_SCRAPINGANT_LOCK = threading.Lock()
_AMAZON_SESSION_LOCK = threading.Lock()
_AMAZON_SESSION = None
_AMAZON_WARMED = False

_MEDIA_LOCK = threading.Lock()
_ESTADO_LOCK = threading.Lock()
_PENDENTES_LOCK = threading.Lock()
_PENDENTES_ESTOICO = {}
_TTL_PENDENTE_S = 3600 * 6

_ESTADO = {
    "data": "",
    "ofertas_hoje": [],
    "comunidade_hoje": [],
    "enquete_hoje": False,
    "almoco_enviado": False,
    "resumo_domingo_enviado": False,
    "ultimo_ciclo": "iniciando",
    "ultimo_ping": "iniciando",
    "ultimo_erro": "nenhum",
    "erro_scraper": "nenhum",
    "ultimas_lojas": [],
    "links_postados": set(),
    "ofertas_semana": [],
    "alerta_proxy_data": {},
    "proxy_cooldown": {},
    "shorts_hoje": 0,
    "ultimo_short_status": "aguardando",
    "ultimo_short_link": "",
}


def agora_brt():
    return datetime.datetime.now(TZ_BRT)


def em_silencio_noturno(dt=None):
    dt = dt or agora_brt()
    return dt.hour >= 22 or dt.hour < 7


def _reset_dia_se_preciso():
    hoje = agora_brt().strftime("%Y-%m-%d")
    with _ESTADO_LOCK:
        if _ESTADO["data"] != hoje:
            _ESTADO["data"] = hoje
            _ESTADO["ofertas_hoje"] = []
            _ESTADO["comunidade_hoje"] = []
            _ESTADO["enquete_hoje"] = False
            _ESTADO["almoco_enviado"] = False
            _ESTADO["shorts_hoje"] = 0
            if agora_brt().weekday() != 6:
                _ESTADO["resumo_domingo_enviado"] = False


def registrar_erro(msg):
    ts = agora_brt().strftime("%d/%m %H:%M")
    limpo = re.sub(r"bot\d+:[A-Za-z0-9_-]+", "bot***", str(msg))
    with _ESTADO_LOCK:
        _ESTADO["ultimo_erro"] = f"{ts} - {limpo[:180]}"


def formatar_brl(valor):
    try:
        v = float(valor or 0)
    except (TypeError, ValueError):
        return ""
    if v <= 0:
        return ""
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def preco_falado(valor):
    try:
        v = round(float(valor or 0), 2)
    except (TypeError, ValueError):
        return ""
    if v <= 0:
        return ""
    reais = int(v)
    centavos = int(round((v - reais) * 100))
    return f"{reais} reais" if centavos == 0 else f"{reais} reais e {centavos} centavos"


def parse_preco_brl(texto):
    if texto is None:
        return 0.0
    if isinstance(texto, (int, float)):
        return float(texto)
    s = str(texto).replace("\xa0", " ").replace("R$", "").strip()
    m = re.search(r"(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2}|\d+\.\d{2}|\d+)", s)
    if not m:
        return 0.0
    num = m.group(1)
    if "," in num and "." in num:
        num = num.replace(".", "").replace(",", ".")
    elif "," in num:
        num = num.replace(",", ".")
    try:
        return float(num)
    except ValueError:
        return 0.0


def limpar_texto_tts(texto):
    t = re.sub(r"[*_`#~|]+", " ", str(texto or ""))
    t = re.sub(r"https?://\S+", "", t)
    return re.sub(r"\s+", " ", t).strip()


def carregar_fonte(tamanho, bold=True):
    for p in (_FONTS_BOLD if bold else _FONTS_REG):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, tamanho)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()


def _oauth_yt_achados_ok():
    return bool(YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ACHADOS_REFRESH_TOKEN)


def _oauth_yt_estoico_ok():
    return bool(YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ESTOICO_REFRESH_TOKEN)


def _deps_video_ok():
    return bool(edge_tts is not None and imageio_ffmpeg is not None and Image is not None)


def _deps_estoico_ok():
    return bool(imageio_ffmpeg is not None and Image is not None)


def tg_api(metodo, payload=None, files=None, timeout=25):
    if not TELEGRAM_TOKEN:
        return {"ok": False, "description": "TELEGRAM_TOKEN vazio"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        if files:
            r = requests.post(url, data=payload or {}, files=files, timeout=timeout)
        else:
            r = requests.post(url, json=payload or {}, timeout=timeout)
        return r.json()
    except Exception as e:
        registrar_erro(f"{metodo}: {e}")
        return {"ok": False, "description": str(e)}


def tg_enviar_html(chat_id, texto_html, reply_markup=None, disable_preview=False):
    payload = {
        "chat_id": chat_id,
        "text": texto_html,
        "parse_mode": "HTML",
        "disable_web_page_preview": disable_preview,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    res = tg_api("sendMessage", payload)
    if not res.get("ok"):
        puro = html.unescape(re.sub(r"<[^>]+>", "", texto_html))
        payload["text"] = puro[:4000]
        payload.pop("parse_mode", None)
        res = tg_api("sendMessage", payload)
    return res


def tg_admin(texto_html, reply_markup=None):
    if not ADMIN_CHAT_ID:
        return {"ok": False}
    return tg_enviar_html(ADMIN_CHAT_ID, texto_html, reply_markup=reply_markup)


def montar_link_whatsapp_curto(oferta, short_url=""):
    titulo_full = str(oferta.get("titulo") or "").strip()
    preco_fmt = formatar_brl(oferta.get("preco"))
    desc = int(oferta.get("desconto_pct") or 0)
    loja = str(oferta.get("loja") or "").strip()
    link = str(oferta.get("link") or "").strip()
    desc_txt = f" (-{desc}%)" if desc > 0 else ""

    titulo = titulo_full[:65].rstrip()
    while True:
        partes = [titulo, f"{preco_fmt}{desc_txt} | {loja}".strip(" |")]
        if short_url:
            partes.append(f"Video: {short_url}")
        if link and len(link) <= 220:
            partes.append(link)
        partes.append("#publicidade | Achados Magnum")
        texto = "\n".join(p for p in partes if p)
        enc = urllib.parse.quote(texto, safe="")
        if len(enc) <= 850 or len(titulo) <= 18:
            return f"https://wa.me/?text={enc}"
        titulo = titulo[:-8].rstrip() + "..."


def montar_texto_copia_curta(oferta):
    t = str(oferta.get("titulo") or "")[:60].rstrip()
    p = formatar_brl(oferta.get("preco"))
    l = str(oferta.get("link") or "")
    base = f"{t} — {p}\n{l}\n#publicidade"
    if len(base) <= 256:
        return base
    return (f"{p} | {l}\n#publicidade")[:256]


def registrar_e_comparar_preco(chave, preco):
    if not chave or preco <= 0:
        return ""
    hoje_str = agora_brt().strftime("%d/%m")
    dados = {}
    try:
        if os.path.exists(ARQ_PRECOS):
            with open(ARQ_PRECOS, "r", encoding="utf-8") as fp:
                dados = json.load(fp)
    except Exception:
        dados = {}

    info = dados.get(chave)
    aviso = ""
    if info:
        menor_ant = float(info.get("menor", preco))
        desde = info.get("desde", hoje_str)
        if preco < menor_ant:
            aviso = f"📉 Menor preço visto aqui desde {desde}"
            dados[chave] = {"menor": preco, "desde": desde}
    else:
        dados[chave] = {"menor": preco, "desde": hoje_str}

    try:
        with open(ARQ_PRECOS, "w", encoding="utf-8") as fp:
            json.dump(dados, fp)
    except Exception:
        pass
    return aviso


def _proxy_em_cooldown(nome):
    with _ESTADO_LOCK:
        info = _ESTADO["proxy_cooldown"].get(nome)
    if not info:
        return None
    ate, motivo = info
    if time.time() < ate:
        return motivo
    with _ESTADO_LOCK:
        _ESTADO["proxy_cooldown"].pop(nome, None)
    return None


def _colocar_cooldown(nome, minutos, motivo):
    with _ESTADO_LOCK:
        _ESTADO["proxy_cooldown"][nome] = (time.time() + minutos * 60, motivo)
        _ESTADO["erro_scraper"] = f"{nome} {motivo}"


def _alerta_proxy_diario(nome, detalhe):
    hoje = agora_brt().strftime("%Y-%m-%d")
    with _ESTADO_LOCK:
        if _ESTADO["alerta_proxy_data"].get(nome) == hoje:
            return
        _ESTADO["alerta_proxy_data"][nome] = hoje
    tg_admin(
        f"⚠️ <b>Alerta Proxy ({html.escape(nome)}):</b> {html.escape(detalhe[:160])}\n"
        "Entrou em cooldown automático para não travar a fila. Confira créditos ou variáveis no Render."
    )


def status_proxies_health():
    partes = []
    for nome, key in [
        ("scrapingant", SCRAPINGANT_API_KEY),
        ("zenrows", ZENROWS_API_KEY),
        ("scrapedo", SCRAPEDO_TOKEN),
        ("scraperapi", SCRAPER_API_KEY),
    ]:
        if not key:
            partes.append(f"{nome}(nao_configurado)")
        else:
            cd = _proxy_em_cooldown(nome)
            partes.append(f"{nome}(cooldown_{cd})" if cd else f"{nome}(ok)")
    return " | ".join(partes)


def eh_pagina_bloqueio(loja, html_txt):
    low = (html_txt or "").lower()
    if len(low) < 600:
        return "corpo_curto"
    if loja == "amazon":
        if "validatecaptcha" in low or "type the characters you see in this image" in low or "automated access to amazon data" in low:
            return "amazon_captcha"
    elif loja == "mercadolivre":
        if "suspicious-traffic" in low or "account-verification" in low or "gz-account-verification" in low:
            return "ml_antibot"
    elif loja == "magalu":
        if "captcha magalu" in low or "<title>captcha" in low:
            return "magalu_captcha"
    elif loja == "mecanico":
        if "radware" in low or "ssjsinternal" in low or "__uzdbm_" in low:
            return "radware_antibot"
    return ""


def _extrair_detalhe_erro(resp):
    try:
        j = resp.json()
        d = j.get("detail") or j.get("message") or j.get("title") or ""
        if d:
            return str(d)[:70]
    except Exception:
        pass
    return (resp.text or "")[:60].replace("\n", " ")


def _get_amazon_session():
    global _AMAZON_SESSION, _AMAZON_WARMED
    with _AMAZON_SESSION_LOCK:
        if _AMAZON_SESSION is None:
            _AMAZON_SESSION = requests.Session()
            _AMAZON_SESSION.headers.update(HEADERS_WEB)
            _AMAZON_WARMED = False
        if not _AMAZON_WARMED:
            try:
                _AMAZON_SESSION.get("https://www.amazon.com.br/", timeout=12)
                _AMAZON_WARMED = True
            except Exception:
                pass
        return _AMAZON_SESSION


def _chamar_proxy(provedor, url_alvo, browser_js=False, super_proxy=False):
    if provedor == "scrapingant":
        with _SCRAPINGANT_LOCK:
            params = {
                "url": url_alvo,
                "x-api-key": SCRAPINGANT_API_KEY,
                "browser": "true" if browser_js else "false",
            }
            return requests.get("https://api.scrapingant.com/v2/general", params=params, timeout=45)
    if provedor == "zenrows":
        return requests.get("https://api.zenrows.com/v1/", params={"url": url_alvo, "apikey": ZENROWS_API_KEY}, timeout=40)
    if provedor == "scrapedo":
        params = {"token": SCRAPEDO_TOKEN, "url": url_alvo}
        if super_proxy:
            params["super"] = "true"
        if browser_js:
            params["render"] = "true"
        return requests.get("https://api.scrape.do/", params=params, timeout=45)
    if provedor == "scraperapi":
        return requests.get("https://api.scraperapi.com/", params={"api_key": SCRAPER_API_KEY, "url": url_alvo}, timeout=40)
    raise ValueError(f"Provedor desconhecido: {provedor}")


def buscar_html_resiliente(loja, url_alvo, permitir_js=True):
    tentativas, diag = [], []
    if loja == "amazon":
        tentativas.append(("direto", False, False))
        if SCRAPEDO_TOKEN:
            tentativas.append(("scrapedo", False, False))
            tentativas.append(("scrapedo", False, True))
        if ZENROWS_API_KEY:
            tentativas.append(("zenrows", False, False))
        if SCRAPER_API_KEY:
            tentativas.append(("scraperapi", False, False))
    else:
        if SCRAPINGANT_API_KEY:
            tentativas.append(("scrapingant", False, False))
        if ZENROWS_API_KEY:
            tentativas.append(("zenrows", False, False))
        if SCRAPEDO_TOKEN:
            tentativas.append(("scrapedo", False, False))
            tentativas.append(("scrapedo", False, True))
        if SCRAPER_API_KEY:
            tentativas.append(("scraperapi", False, False))
        tentativas.append(("direto", False, False))
        if permitir_js and SCRAPINGANT_API_KEY:
            tentativas.append(("scrapingant", True, False))

    for prov, js_flag, super_flag in tentativas:
        label = f"{prov}{'_js' if js_flag else ''}{'_super' if super_flag else ''}"
        if prov != "direto" and _proxy_em_cooldown(prov):
            continue
        try:
            if prov == "direto":
                if loja == "amazon":
                    sess = _get_amazon_session()
                    resp = sess.get(url_alvo, timeout=18)
                    if resp.status_code == 503:
                        time.sleep(2.5)
                        resp = sess.get(url_alvo, timeout=18)
                else:
                    resp = requests.get(url_alvo, headers=HEADERS_WEB, timeout=18)
            else:
                resp = _chamar_proxy(prov, url_alvo, browser_js=js_flag, super_proxy=super_flag)

            if resp.status_code == 200:
                bloq = eh_pagina_bloqueio(loja, resp.text)
                if not bloq:
                    return resp.text, label, diag
                diag.append(f"{label}_{bloq}")
                continue

            det = _extrair_detalhe_erro(resp)
            diag.append(f"{label}_http_{resp.status_code}{(':' + det) if det else ''}")
            if prov != "direto":
                if resp.status_code in (401, 402, 403):
                    _colocar_cooldown(prov, 30, str(resp.status_code))
                    _alerta_proxy_diario(prov, f"HTTP {resp.status_code} (len={len(resp.text or '')})")
                elif resp.status_code == 429:
                    _colocar_cooldown(prov, 15, "429")
        except Exception as e:
            diag.append(f"{label}_exc:{str(e)[:45]}")
    return "", "", diag


def _parse_amazon(html_txt):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    for card in soup.select('div[data-component-type="s-search-result"]'):
        asin = (card.get("data-asin") or "").strip()
        if not asin:
            continue
        t_el = card.select_one("h2 a span") or card.select_one("h2 span")
        titulo = t_el.get_text(" ", strip=True) if t_el else ""
        if not titulo:
            continue
        p_whole = card.select_one(".a-price .a-offscreen")
        preco = parse_preco_brl(p_whole.get_text(strip=True)) if p_whole else 0.0
        if preco < PRECO_MINIMO:
            continue
        p_old_el = card.select_one(".a-text-price .a-offscreen")
        preco_antigo = parse_preco_brl(p_old_el.get_text(strip=True)) if p_old_el else 0.0
        desc = int(round((1 - preco / preco_antigo) * 100)) if preco_antigo > preco > 0 else 0
        img_el = card.select_one("img.s-image")
        itens.append({
            "chave": f"amz:{asin}",
            "loja": "Amazon",
            "titulo": titulo,
            "preco": preco,
            "preco_antigo": preco_antigo if desc > 0 else 0.0,
            "desconto_pct": max(0, min(90, desc)),
            "link": f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_TAG}",
            "imagem": (img_el.get("src") or "").strip() if img_el else "",
        })
        if len(itens) >= 12:
            break
    return itens


def _parse_mercadolivre(html_txt):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    for card in soup.select("li.ui-search-layout__item, div.poly-card"):
        a_el = card.select_one("a.poly-component__title, a.ui-search-link, h2 a")
        if not a_el:
            continue
        titulo = a_el.get_text(" ", strip=True)
        href = (a_el.get("href") or "").split("#")[0].split("?")[0]
        if not titulo or not href.startswith("http"):
            continue
        p_el = card.select_one(".poly-price__current .andes-money-amount__fraction, .ui-search-price__second-line .andes-money-amount__fraction")
        c_el = card.select_one(".poly-price__current .andes-money-amount__cents, .ui-search-price__second-line .andes-money-amount__cents")
        if not p_el:
            continue
        preco = parse_preco_brl(p_el.get_text(strip=True) + "," + (c_el.get_text(strip=True) if c_el else "00"))
        if preco < PRECO_MINIMO:
            continue
        old_el = card.select_one("s.andes-money-amount .andes-money-amount__fraction")
        preco_antigo = parse_preco_brl(old_el.get_text(strip=True)) if old_el else 0.0
        desc = int(round((1 - preco / preco_antigo) * 100)) if preco_antigo > preco > 0 else 0
        img_el = card.select_one("img")
        sep = "&" if "?" in href else "?"
        itens.append({
            "chave": f"ml:{href[-25:]}",
            "loja": "Mercado Livre",
            "titulo": titulo,
            "preco": preco,
            "preco_antigo": preco_antigo if desc > 0 else 0.0,
            "desconto_pct": max(0, min(90, desc)),
            "link": f"{href}{sep}{MELI_AFFILIATE}" if MELI_AFFILIATE else href,
            "imagem": (img_el.get("data-src") or img_el.get("src") or "").strip() if img_el else "",
        })
        if len(itens) >= 12:
            break
    return itens


def _parse_magalu(html_txt):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    for card in soup.select('a[data-testid="product-card-container"], li a[href*="/p/"]'):
        t_el = card.select_one('[data-testid="product-title"], h2')
        titulo = t_el.get_text(" ", strip=True) if t_el else ""
        href = (card.get("href") or "").strip()
        if not titulo or not href:
            continue
        if href.startswith("/"):
            href = f"https://www.magazinevoce.com.br/{MAGALU_LOJA}{href}"
        p_el = card.select_one('[data-testid="price-value"]')
        preco = parse_preco_brl(p_el.get_text(strip=True)) if p_el else 0.0
        if preco < PRECO_MINIMO:
            continue
        old_el = card.select_one('[data-testid="price-original"]')
        preco_antigo = parse_preco_brl(old_el.get_text(strip=True)) if old_el else 0.0
        desc = int(round((1 - preco / preco_antigo) * 100)) if preco_antigo > preco > 0 else 0
        img_el = card.select_one("img")
        itens.append({
            "chave": f"mag:{href[-25:]}",
            "loja": "Magalu",
            "titulo": titulo,
            "preco": preco,
            "preco_antigo": preco_antigo if desc > 0 else 0.0,
            "desconto_pct": max(0, min(90, desc)),
            "link": href,
            "imagem": (img_el.get("src") or "").strip() if img_el else "",
        })
        if len(itens) >= 12:
            break
    return itens


def _parse_mecanico(html_txt):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    for sc in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(sc.string or "")
        except Exception:
            continue
        for obj in (data if isinstance(data, list) else [data]):
            entries = []
            if isinstance(obj, dict) and obj.get("@type") == "ItemList":
                entries = [el.get("item", el) if isinstance(el, dict) else {} for el in obj.get("itemListElement", [])]
            elif isinstance(obj, dict) and obj.get("@type") == "Product":
                entries = [obj]
            for prod in entries:
                if not isinstance(prod, dict):
                    continue
                titulo = str(prod.get("name") or "").strip()
                url = str(prod.get("url") or "").strip()
                offers = prod.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                preco = parse_preco_brl(offers.get("price"))
                if not titulo or preco < PRECO_MINIMO:
                    continue
                if url.startswith("/"):
                    url = "https://www.lojadomecanico.com.br" + url
                img = prod.get("image") or ""
                if isinstance(img, list):
                    img = img[0] if img else ""
                if LOJA_MECANICO_ID and url:
                    sep = "&" if "?" in url else "?"
                    url = f"{url}{sep}utm_source=afiliado&afiliado={urllib.parse.quote(LOJA_MECANICO_ID)}"
                itens.append({
                    "chave": f"mec:{titulo[:24]}",
                    "loja": "Loja do Mecânico",
                    "titulo": titulo,
                    "preco": preco,
                    "preco_antigo": 0.0,
                    "desconto_pct": 0,
                    "link": url,
                    "imagem": str(img),
                })
    if itens:
        return itens[:12]

    vistos = set()
    for a in soup.select('a[href*="/produto/"]'):
        href = (a.get("href") or "").strip()
        if href.startswith("/"):
            href = "https://www.lojadomecanico.com.br" + href
        if href in vistos:
            continue
        card = a.parent
        txt_card = card.get_text(" ", strip=True) if card else a.get_text(" ", strip=True)
        titulo = a.get("title") or a.get_text(" ", strip=True)
        if not titulo or len(titulo) < 8:
            continue
        m = re.search(r"R\$\s*[\d.]+,\d{2}", txt_card)
        preco = parse_preco_brl(m.group(0)) if m else 0.0
        if preco < PRECO_MINIMO:
            continue
        vistos.add(href)
        img_el = card.select_one("img") if card else None
        if LOJA_MECANICO_ID:
            sep = "&" if "?" in href else "?"
            href = f"{href}{sep}utm_source=afiliado&afiliado={urllib.parse.quote(LOJA_MECANICO_ID)}"
        itens.append({
            "chave": f"mec:{href[-25:]}",
            "loja": "Loja do Mecânico",
            "titulo": titulo,
            "preco": preco,
            "preco_antigo": 0.0,
            "desconto_pct": 0,
            "link": href,
            "imagem": (img_el.get("src") or img_el.get("data-src") or "") if img_el else "",
        })
        if len(itens) >= 12:
            break
    return itens


def buscar_ofertas_todas_lojas(termo):
    q = urllib.parse.quote_plus(termo)
    alvos = [
        ("amazon", "Amazon", f"https://www.amazon.com.br/s?k={q}", _parse_amazon),
        ("mercadolivre", "Mercado Livre", f"https://lista.mercadolivre.com.br/{urllib.parse.quote(termo.replace(' ', '-'))}", _parse_mercadolivre),
        ("magalu", "Magalu", f"https://www.magazinevoce.com.br/{MAGALU_LOJA}/busca/{q}/", _parse_magalu),
        ("mecanico", "Loja do Mecânico", f"https://www.lojadomecanico.com.br/busca?q={q}", _parse_mecanico),
    ]
    resultados, diagnostico = [], []
    for slug, nome, url, parser in alvos:
        html_txt, via, diag = buscar_html_resiliente(slug, url)
        if not html_txt:
            diagnostico.append(f"{nome}: 0 ({' | '.join(diag) or 'sem_resposta'})")
            continue
        try:
            itens = parser(html_txt)
        except Exception as e:
            itens = []
            diag.append(f"parse_err:{str(e)[:35]}")
        resultados.extend(itens)
        diagnostico.append(f"{nome}: {len(itens)} ({via or 'ok'}{(' | ' + ' | '.join(diag)) if diag and not itens else ''})")
    return resultados, " | ".join(diagnostico)


def escolher_melhor_oferta(itens, exigir_rotacao=True):
    if not itens:
        return None
    with _ESTADO_LOCK:
        postados = set(_ESTADO["links_postados"])
        ultimas = list(_ESTADO["ultimas_lojas"][-MAX_LOJA_SEGUIDA:])
    bloqueada = ultimas[-1] if (exigir_rotacao and len(ultimas) == MAX_LOJA_SEGUIDA and len(set(ultimas)) == 1) else ""
    candidatos = [i for i in itens if i.get("link") not in postados and i.get("preco", 0) >= PRECO_MINIMO]
    if not candidatos:
        candidatos = [i for i in itens if i.get("preco", 0) >= PRECO_MINIMO]
    if bloqueada:
        alt = [i for i in candidatos if i.get("loja") != bloqueada]
        if alt:
            candidatos = alt
    candidatos.sort(key=lambda x: (x.get("desconto_pct", 0), 1 if x.get("imagem") else 0, -x.get("preco", 0)), reverse=True)
    return candidatos[0] if candidatos else None


_PROIBIDOS_FABRICACAO = re.compile(
    r"(frete\s*gr[aá]tis|cupom|c[oó]digo\s*promocional|menor\s*pre[cç]o\s*da\s*hist[oó]ria|"
    r"[uú]ltimas?\s*unidades?|acaba\s*em\s*\d+)",
    re.IGNORECASE,
)


def gerar_copy_oferta(oferta):
    fallback = {
        "resumo": f"{oferta['titulo'][:90]} na {oferta['loja']} por {formatar_brl(oferta['preco'])}.",
        "para_quem": "quem busca praticidade e bom custo-benefício no dia a dia.",
        "por_que": "valor competitivo verificado agora na loja oficial.",
    }
    if not GEMINI_API_KEY:
        return fallback
    prompt = (
        "Gere JSON curto em portugues do Brasil para um card de oferta.\n"
        f"Produto: {oferta['titulo']}\nLoja: {oferta['loja']}\n"
        f"Preco: {formatar_brl(oferta['preco'])}\nDesconto real: {oferta.get('desconto_pct', 0)}%\n"
        "PROIBIDO inventar frete gratis, cupom, estoque limitado ou menor preco da historia.\n"
        "Campos: resumo (1 frase), para_quem (1 frase curta), por_que (1 frase curta)."
    )
    for modelo in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}",
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.4, "response_mime_type": "application/json"},
                },
                timeout=18,
            )
            if r.status_code != 200:
                continue
            dados = json.loads(r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", ""))
            junto = " ".join(str(dados.get(k, "")) for k in ("resumo", "para_quem", "por_que"))
            if _PROIBIDOS_FABRICACAO.search(junto):
                continue
            return {
                "resumo": limpar_texto_tts(dados.get("resumo") or fallback["resumo"])[:180],
                "para_quem": limpar_texto_tts(dados.get("para_quem") or fallback["para_quem"])[:140],
                "por_que": limpar_texto_tts(dados.get("por_que") or fallback["por_que"])[:140],
            }
        except Exception:
            continue
    return fallback


def publicar_oferta_telegram(oferta, chat_id=None, registrar_historico=True):
    destino = chat_id or CANAL_ID
    copy_info = gerar_copy_oferta(oferta)
    oferta_completa = {**oferta, **copy_info}
    preco_fmt = formatar_brl(oferta["preco"])
    linha_preco = f"💰 <b>{html.escape(preco_fmt)}</b>"
    if oferta.get("desconto_pct", 0) > 0 and oferta.get("preco_antigo", 0) > oferta["preco"]:
        linha_preco += f"  <s>{html.escape(formatar_brl(oferta['preco_antigo']))}</s> · <b>-{oferta['desconto_pct']}% OFF</b>"
    aviso_hist = registrar_e_comparar_preco(oferta.get("chave", ""), oferta["preco"]) if registrar_historico else ""
    texto = (
        f"🔥 <b>{html.escape(oferta['titulo'])}</b>\n"
        f"{linha_preco}\n"
        f"🏪 Loja: {html.escape(oferta['loja'])}\n"
        + (f"{html.escape(aviso_hist)}\n" if aviso_hist else "")
        + f"\n{html.escape(copy_info['resumo'])}\n"
        f"<b>Para quem serve:</b> {html.escape(copy_info['para_quem'])}\n"
        f"<b>Por que compensa:</b> {html.escape(copy_info['por_que'])}\n\n"
        f"🔗 {html.escape(oferta['link'])}\n\n"
        f"ℹ️ {html.escape(AVISO_CONAR)}"
    )
    wa_url = montar_link_whatsapp_curto(oferta_completa)
    markup = {
        "inline_keyboard": [
            [{"text": "🛒 Ver Oferta", "url": oferta["link"]}],
            [
                {"text": "📲 WhatsApp", "url": wa_url},
                {"text": "📋 Copiar", "copy_text": {"text": montar_texto_copia_curta(oferta_completa)}},
            ],
        ]
    }
    res = tg_enviar_html(destino, texto, reply_markup=markup)
    if res.get("ok") and registrar_historico and destino == CANAL_ID:
        with _ESTADO_LOCK:
            _ESTADO["links_postados"].add(oferta["link"])
            _ESTADO["ultimas_lojas"].append(oferta["loja"])
            _ESTADO["ofertas_semana"].append({
                "loja": oferta["loja"], "titulo": oferta["titulo"][:50], "preco": oferta["preco"],
            })
    return res.get("ok", False), oferta_completa


def _yt_access_token(refresh_token):
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and refresh_token):
        raise RuntimeError("OAuth YouTube nao configurado (YOUTUBE_API_KEY sozinha nao faz upload)")
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": YT_CLIENT_ID, "client_secret": YT_CLIENT_SECRET,
            "refresh_token": refresh_token, "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise RuntimeError(f"OAuth HTTP {r.status_code}: {r.text[:180]}")
    tok = r.json().get("access_token", "")
    if not tok:
        raise RuntimeError("OAuth sem access_token")
    return tok


def _yt_upload_resumable(mp4_path, titulo, descricao, tags, refresh_token, privacy):
    token = _yt_access_token(refresh_token)
    fsize = os.path.getsize(mp4_path)
    meta = {
        "snippet": {
            "title": str(titulo)[:100], "description": str(descricao)[:4900],
            "tags": tags, "categoryId": "22",
            "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR",
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    init_r = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(fsize),
            "X-Upload-Content-Type": "video/mp4",
        },
        data=json.dumps(meta).encode("utf-8"), timeout=30,
    )
    if init_r.status_code not in (200, 201):
        raise RuntimeError(f"YT init HTTP {init_r.status_code}: {init_r.text[:180]}")
    upload_url = init_r.headers.get("Location", "")
    if not upload_url:
        raise RuntimeError("YT init sem Location")
    with open(mp4_path, "rb") as fp:
        put_r = requests.put(
            upload_url,
            headers={"Authorization": f"Bearer {token}", "Content-Length": str(fsize), "Content-Type": "video/mp4"},
            data=fp, timeout=180,
        )
    if put_r.status_code not in (200, 201):
        raise RuntimeError(f"YT upload HTTP {put_r.status_code}: {put_r.text[:180]}")
    vid_id = put_r.json().get("id", "")
    if not vid_id:
        raise RuntimeError("YT upload sem video id")
    return vid_id, f"https://youtube.com/shorts/{vid_id}"


def _duracao_midia_ffmpeg(ffmpeg_exe, caminho):
    try:
        p = subprocess.run([ffmpeg_exe, "-i", caminho], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=20)
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr or "")
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def gerar_roteiro_short_achados(oferta):
    preco_txt = preco_falado(oferta.get("preco"))
    antigo_txt = preco_falado(oferta.get("preco_antigo"))
    desc = int(oferta.get("desconto_pct") or 0)
    loja = str(oferta.get("loja") or "loja")
    titulo_raw = re.sub(r"\s+", " ", str(oferta.get("titulo") or "")).strip()
    titulo_curto = titulo_raw[:52].rsplit(" ", 1)[0] if len(titulo_raw) > 52 else titulo_raw
    titulo_curto = (titulo_curto or "Esse achado").rstrip(" ,-/")

    if GEMINI_API_KEY:
        prompt = (
            "Escreva APENAS o texto falado (sem emojis, sem asteriscos, sem titulo) de um Shorts de 17-21s "
            "(45-60 palavras) para Achados Magnum.\n"
            f"Produto: {titulo_raw}\nLoja: {loja}\nPreco: {formatar_brl(oferta.get('preco'))}\n"
            f"Anterior: {formatar_brl(oferta.get('preco_antigo')) or 'nao informado'}\n"
            f"Desconto: {desc}% OFF\nContexto: {oferta.get('para_quem','')} {oferta.get('por_que','')}\n"
            "REGRAS: 1) Gancho forte no 1o segundo. 2) Frases curtas. "
            "3) PROIBIDO inventar frete gratis, cupom, estoque ou menor preco historico. "
            "4) Terminar mandando para o link no perfil (Telegram e WhatsApp Achados Magnum) e dizendo 'Publicidade'."
        )
        for modelo in ("gemini-2.5-flash", "gemini-2.0-flash"):
            try:
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}",
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"temperature": 0.65, "maxOutputTokens": 220},
                    },
                    timeout=18,
                )
                if r.status_code == 200:
                    txt = limpar_texto_tts(
                        r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                    )
                    if 28 <= len(txt.split()) <= 78 and not _PROIBIDOS_FABRICACAO.search(txt):
                        if "publicidade" not in txt.lower():
                            txt = txt.rstrip(".") + ". Publicidade."
                        return txt
            except Exception:
                continue

    benef = limpar_texto_tts(oferta.get("por_que") or oferta.get("para_quem") or f"boa opcao na {loja}")[:90].rstrip(".,; ")
    idx = (agora_brt().timetuple().tm_yday + int(oferta.get("preco") or 0)) % 3
    if desc >= 10 and antigo_txt:
        return limpar_texto_tts(
            f"Para tudo! Caiu {desc} por cento agora na {loja}. {titulo_curto}: baixou de {antigo_txt} para {preco_txt}. "
            f"{benef}. Quer o link? Esta no perfil do canal! Entra no Telegram e WhatsApp do Achados Magnum. Publicidade."
        )
    ganchos = [
        f"Olha o preco que eu achei hoje na {loja}!",
        f"Voce pagaria isso? Olha essa oferta na {loja}.",
        f"Achado direto na {loja} pra quem quer economizar.",
    ]
    return limpar_texto_tts(
        f"{ganchos[idx]} {titulo_curto} saindo por {preco_txt}. {benef}. "
        "Quer o link? Esta no perfil do canal! Entra no Telegram e WhatsApp do Achados Magnum. Publicidade."
    )


def _agrupar_legendas(word_events, max_palavras=3, max_chars=22):
    grupos, atual, chars = [], [], 0
    for item in word_events:
        w = item[2]
        quebra = bool(atual and atual[-1][2].endswith((".", "!", "?", ":")))
        if atual and (quebra or len(atual) >= max_palavras or chars + len(w) + 1 > max_chars):
            grupos.append({"start": atual[0][0], "end": atual[-1][1], "words": list(atual)})
            atual, chars = [], 0
        atual.append(item)
        chars += len(w) + (1 if chars else 0)
    if atual:
        grupos.append({"start": atual[0][0], "end": atual[-1][1], "words": list(atual)})
    for i in range(len(grupos) - 1):
        if 0 < grupos[i + 1]["start"] - grupos[i]["end"] <= 0.35:
            grupos[i]["end"] = grupos[i + 1]["start"]
    return grupos


async def _edge_tts_stream(texto, voz, rate, audio_path):
    comm = edge_tts.Communicate(texto, voz, rate=rate)
    events = []
    with open(audio_path, "wb") as fp:
        async for ch in comm.stream():
            if ch.get("type") == "audio":
                fp.write(ch["data"])
            elif ch.get("type") == "WordBoundary":
                st = float(ch.get("offset", 0)) / 10_000_000.0
                du = max(0.08, float(ch.get("duration", 1_500_000)) / 10_000_000.0)
                p = str(ch.get("text", "")).strip()
                if p:
                    events.append((st, st + du, p))
    return events


def _render_short_achados(oferta, roteiro, output_mp4):
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="mag_vid_") as tmpdir:
        audio_mp3 = os.path.join(tmpdir, "voz.mp3")
        events, ultimo_e = [], None
        for voz in (VIDEO_VOICE, VIDEO_VOICE_FALLBACK):
            try:
                events = asyncio.run(_edge_tts_stream(roteiro, voz, VIDEO_RATE, audio_mp3))
                if os.path.exists(audio_mp3) and os.path.getsize(audio_mp3) > 1024:
                    break
            except Exception as e:
                ultimo_e = e
        else:
            raise RuntimeError(f"edge-tts falhou: {ultimo_e}")

        duracao = min(VIDEO_MAX_DURACAO_S, _duracao_midia_ffmpeg(ffmpeg_exe, audio_mp3) or (len(roteiro.split()) * 0.34))
        if not events:
            palavras = roteiro.split()
            pesos = [max(2, len(p)) for p in palavras]
            tot, t_cur = float(sum(pesos) or 1), 0.05
            for p, ps in zip(palavras, pesos):
                d = max(0.5, duracao - 0.1) * (ps / tot)
                events.append((t_cur, t_cur + d, p))
                t_cur += d
        grupos = _agrupar_legendas(events)

        fg, bg = None, None
        img_url = str(oferta.get("imagem") or "")
        if img_url.startswith("http"):
            try:
                r = requests.get(img_url, headers={"User-Agent": HEADERS_WEB["User-Agent"]}, timeout=12)
                if r.status_code == 200 and len(r.content) > 1500:
                    img_p = Image.open(io.BytesIO(r.content)).convert("RGB")
                    iw, ih = img_p.size
                    esc_bg = max(VIDEO_W / max(1, iw), VIDEO_H / max(1, ih))
                    bw, bh = max(VIDEO_W, int(iw * esc_bg)), max(VIDEO_H, int(ih * esc_bg))
                    bg = img_p.resize((bw, bh), Image.Resampling.BILINEAR)
                    bg = bg.crop(((bw - VIDEO_W) // 2, (bh - VIDEO_H) // 2, (bw + VIDEO_W) // 2, (bh + VIDEO_H) // 2))
                    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(14))).enhance(0.32)
                    esc_fg = min(680 / max(1, iw), 680 / max(1, ih))
                    fg = img_p.resize((max(120, int(iw * esc_fg)), max(120, int(ih * esc_fg))), Image.Resampling.BILINEAR)
            except Exception:
                bg = None
        if bg is None:
            bg = Image.new("RGB", (VIDEO_W, VIDEO_H), COR_FUNDO)
            dg = ImageDraw.Draw(bg)
            for y in range(VIDEO_H):
                tf = y / float(VIDEO_H)
                dg.line([(0, y), (VIDEO_W, y)], fill=(int(12 + 24 * tf), int(15 + 18 * tf), int(24 + 28 * (1 - tf))))

        f_badge, f_tag, f_tit = carregar_fonte(18, True), carregar_fonte(20, True), carregar_fonte(24, True)
        f_preco, f_ant, f_cta, f_leg = carregar_fonte(48, True), carregar_fonte(22, False), carregar_fonte(24, True), carregar_fonte(30, True)

        total_frames = max(VIDEO_FPS * 6, int(round(duracao * VIDEO_FPS)))
        limites = [int(total_frames * 0.16), int(total_frames * 0.40), int(total_frames * 0.64), int(total_frames * 0.82), total_frames]
        desc = int(oferta.get("desconto_pct") or 0)
        labels = ["ACHADO DO DIA", str(oferta.get("loja") or "").upper()[:20], f"-{desc}% OFF" if desc > 0 else "OFERTA ATIVA", "VALE A PENA?", "LINK NO PERFIL"]
        linhas_tit = textwrap.wrap(str(oferta.get("titulo") or "")[:52], width=28)[:2]
        preco_fmt = formatar_brl(oferta.get("preco"))
        antigo_fmt = formatar_brl(oferta.get("preco_antigo")) if desc > 0 else ""

        cmd = [
            ffmpeg_exe, "-y", "-loglevel", "error",
            "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{VIDEO_W}x{VIDEO_H}", "-r", str(VIDEO_FPS), "-i", "pipe:0",
            "-i", audio_mp3,
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
            "-pix_fmt", "yuv420p", "-threads", "1",
            "-c:a", "aac", "-b:a", "96k", "-ar", "24000", "-ac", "1",
            "-shortest", "-movflags", "+faststart", output_mp4,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        idx_g = 0
        try:
            for n in range(total_frames):
                t = n / float(VIDEO_FPS)
                ci, ini, fim = 0, 0, limites[0]
                for k, lim in enumerate(limites):
                    if n < lim:
                        ci, fim = k, lim
                        break
                    ini = lim
                prog = (n - ini) / float(max(1, fim - ini))
                e = 1.0 - (1.0 - prog) ** 3

                frame = bg.copy()
                draw = ImageDraw.Draw(frame, "RGBA")
                draw.rectangle([0, 0, VIDEO_W, 8], fill=(30, 41, 59, 255))
                draw.rectangle([0, 0, int(VIDEO_W * ((n + 1) / float(total_frames))), 8], fill=COR_AMBER)
                draw.rounded_rectangle([20, 22, 232, 60], radius=12, fill=COR_PRETO_ALPHA)
                draw.text((34, 30), "ACHADOS MAGNUM", font=f_badge, fill=COR_AMBER)
                draw.rounded_rectangle([376, 22, 520, 60], radius=12, fill=COR_PRETO_ALPHA)
                draw.text((391, 30), "#publicidade", font=f_badge, fill=COR_BRANCO)

                lbl = labels[ci]
                lw = int(draw.textlength(lbl, font=f_tag))
                lx0 = (VIDEO_W - lw) // 2 - 22
                ct = COR_VERMELHO if (ci == 2 and desc > 0) else COR_AMBER
                draw.rounded_rectangle([lx0, 82, lx0 + lw + 44, 122], radius=14, fill=ct)
                draw.text((lx0 + 22, 90), lbl, font=f_tag, fill=COR_BRANCO if ct == COR_VERMELHO else (15, 23, 42))

                if fg is not None:
                    movs = [
                        (1.26 - 0.18 * e, 0.50, 0.48),
                        (1.02 + 0.18 * e, 0.46 + 0.08 * e, 0.50),
                        (1.15 + 0.10 * math.sin(prog * math.pi), 0.55 - 0.10 * e, 0.45),
                        (1.28 - 0.10 * e, 0.50, 0.42 + 0.12 * e),
                        (1.14 - 0.12 * e, 0.50, 0.50),
                    ]
                    zoom, cx, cy = movs[ci]
                    fw, fh = fg.size
                    cw_c, ch_c = min(fw, max(80, int(fw / zoom))), min(fh, max(80, int(fh / zoom)))
                    rec = fg.crop((int((fw - cw_c) * cx), int((fh - ch_c) * cy), int((fw - cw_c) * cx) + cw_c, int((fh - ch_c) * cy) + ch_c))
                    sc = min(468 / max(1, rec.size[0]), 420 / max(1, rec.size[1]))
                    rec = rec.resize((max(1, int(rec.size[0] * sc)), max(1, int(rec.size[1] * sc))), Image.Resampling.BILINEAR)
                    bx, by = (VIDEO_W - 468) // 2, 148
                    ov = Image.new("RGBA", (484, 436), (0, 0, 0, 0))
                    ImageDraw.Draw(ov).rounded_rectangle([0, 0, 483, 435], radius=22, fill=(255, 255, 255, 245))
                    frame.paste(ov.convert("RGB"), (bx - 8, by - 8), mask=ov.split()[3])
                    frame.paste(rec, (bx + (468 - rec.size[0]) // 2, by + (420 - rec.size[1]) // 2))

                draw = ImageDraw.Draw(frame, "RGBA")
                if ci == 4:
                    draw.rounded_rectangle([24, 594, VIDEO_W - 24, 668], radius=16, fill=COR_AMBER)
                    cw = draw.textlength("TELEGRAM + WHATSAPP", font=f_cta)
                    draw.text(((VIDEO_W - cw) / 2, 606), "TELEGRAM + WHATSAPP", font=f_cta, fill=(15, 23, 42))
                    sw = draw.textlength("Link clicavel no perfil do canal", font=f_badge)
                    draw.text(((VIDEO_W - sw) / 2, 639), "Link clicavel no perfil do canal", font=f_badge, fill=(30, 41, 59))
                elif ci == 2 and preco_fmt:
                    draw.rounded_rectangle([24, 586, VIDEO_W - 24, 666], radius=16, fill=COR_CARD)
                    if antigo_fmt:
                        aw = draw.textlength(f"de {antigo_fmt}", font=f_ant)
                        ax = (VIDEO_W - aw) / 2
                        draw.text((ax, 591), f"de {antigo_fmt}", font=f_ant, fill=COR_CINZA)
                        draw.line([(ax, 604), (ax + aw, 604)], fill=COR_VERMELHO, width=3)
                    draw.text(((VIDEO_W - draw.textlength(preco_fmt, font=f_preco)) / 2, 611), preco_fmt, font=f_preco, fill=COR_VERDE)
                else:
                    draw.rounded_rectangle([24, 588, VIDEO_W - 24, 666], radius=16, fill=COR_CARD)
                    ty = 598 if len(linhas_tit) == 2 else 614
                    for ln in linhas_tit:
                        draw.text(((VIDEO_W - draw.textlength(ln, font=f_tit)) / 2, ty), ln, font=f_tit, fill=COR_BRANCO)
                        ty += 29

                while idx_g < len(grupos) - 1 and t > grupos[idx_g]["end"]:
                    idx_g += 1
                grp = grupos[idx_g] if grupos else None
                if grp and grp["start"] - 0.12 <= t <= grp["end"] + 0.45:
                    ws = grp["words"]
                    full = " ".join(w[2].upper() for w in ws)
                    bb = draw.textbbox((0, 0), full, font=f_leg)
                    tw_f, th_f = bb[2] - bb[0], bb[3] - bb[1]
                    linhas_w = [ws[: max(1, len(ws) // 2)], ws[max(1, len(ws) // 2):]] if (tw_f > VIDEO_W - 64 and len(ws) > 1) else [ws]
                    lh = th_f + 14
                    th_tot = lh * len(linhas_w) + 18
                    yb = 708 - th_tot // 2
                    draw.rounded_rectangle([24, yb - 8, VIDEO_W - 24, yb + th_tot - 4], radius=16, fill=COR_PRETO_ALPHA)
                    yc, esp = yb + 4, draw.textlength(" ", font=f_leg)
                    for lin in linhas_w:
                        largs = [draw.textlength(w[2].upper(), font=f_leg) for w in lin]
                        xc = (VIDEO_W - (sum(largs) + esp * max(0, len(lin) - 1))) / 2.0
                        for (w_st, w_en, pal), wl in zip(lin, largs):
                            ut = pal.upper()
                            draw.text((xc + 2, yc + 2), ut, font=f_leg, fill=(0, 0, 0))
                            draw.text((xc, yc), ut, font=f_leg, fill=COR_AMBER if (w_st <= t <= w_en + 0.08) else COR_BRANCO)
                            xc += wl + esp
                        yc += lh

                rodape = "t.me/achadosmagnum  •  Link no perfil"
                draw.text(((VIDEO_W - draw.textlength(rodape, font=f_badge)) / 2, 818), rodape, font=f_badge, fill=COR_CINZA)

                if ci > 0 and (n - ini) < VIDEO_FLASH_FRAMES:
                    alpha = int(115 * (1 - (n - ini) / float(VIDEO_FLASH_FRAMES)))
                    fl = Image.new("RGBA", (VIDEO_W, VIDEO_H), (255, 255, 255, alpha))
                    frame = Image.alpha_composite(frame.convert("RGBA"), fl).convert("RGB")
                proc.stdin.write(frame.tobytes())

            proc.stdin.close()
            err = proc.stderr.read()
            proc.stderr.close()
            proc.wait(timeout=180)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg Short erro {proc.returncode}: {(err or b'').decode('utf-8','ignore')[-350:]}")
        except Exception:
            proc.kill()
            proc.wait()
            raise
    return duracao


def publicar_short_achados(oferta, forcar=False, apenas_preview=False):
    _reset_dia_se_preciso()
    if not forcar and not VIDEO_AUTO_ATIVO:
        return
    with _ESTADO_LOCK:
        if not forcar and not apenas_preview and _ESTADO["shorts_hoje"] >= YT_MAX_SHORTS_DIA:
            return
    if not _deps_video_ok():
        with _ESTADO_LOCK:
            _ESTADO["ultimo_short_status"] = "faltam_deps"
        return
    if not _MEDIA_LOCK.acquire(blocking=False):
        return

    tmp_mp4 = None
    try:
        roteiro = gerar_roteiro_short_achados(oferta)
        fd, tmp_mp4 = tempfile.mkstemp(prefix="mag_short_", suffix=".mp4")
        os.close(fd)
        with _ESTADO_LOCK:
            _ESTADO["ultimo_short_status"] = "renderizando"
        dur = _render_short_achados(oferta, roteiro, tmp_mp4)
        kb = os.path.getsize(tmp_mp4) // 1024
        wa_url = montar_link_whatsapp_curto(oferta)

        if apenas_preview or not _oauth_yt_achados_ok():
            cap = (
                f"🎬 <b>Preview Short Achados Magnum</b> ({dur:.1f}s · {kb} KB)\n"
                f"📌 {html.escape(str(oferta.get('titulo',''))[:60])}\n"
                f"🗣️ <i>{html.escape(roteiro[:350])}</i>\n\n"
                + ("⚠️ Falta OAuth YouTube no Render (<code>YT_CLIENT_ID</code>, <code>YT_CLIENT_SECRET</code>, <code>YT_ACHADOS_REFRESH_TOKEN</code>)." if not _oauth_yt_achados_ok() else "Modo preview.")
            )
            with open(tmp_mp4, "rb") as vf:
                tg_api(
                    "sendVideo",
                    {"chat_id": ADMIN_CHAT_ID, "caption": cap[:1020], "parse_mode": "HTML",
                     "reply_markup": json.dumps({"inline_keyboard": [[{"text": "📲 WhatsApp", "url": wa_url}]]})},
                    files={"video": ("achados_short.mp4", vf, "video/mp4")},
                    timeout=90,
                )
            with _ESTADO_LOCK:
                _ESTADO["ultimo_short_status"] = "preview_enviado"
            return

        preco_fmt = formatar_brl(oferta.get("preco"))
        desc = int(oferta.get("desconto_pct") or 0)
        t_curto = str(oferta.get("titulo") or "")[:50].strip()
        titulo_yt = (f"{t_curto} -{desc}% por {preco_fmt}" if desc >= 10 else f"{t_curto} por {preco_fmt} na {oferta.get('loja','')}")[:78] + " #Shorts #publicidade"
        desc_yt = (
            f"Achado do dia na {oferta.get('loja','')}: {oferta.get('titulo','')}\n"
            f"Preco visto: {preco_fmt}" + (f" (-{desc}% OFF)" if desc > 0 else "") + "\n\n"
            f"Links clicaveis no PERFIL do canal (em Shorts, descricao nao e clicavel):\n"
            f"Telegram 24/7: {CANAL_TELEGRAM_URL}\nCanal WhatsApp: {CANAL_WHATSAPP_URL}\n\n"
            "#publicidade | Link de afiliado Achados Magnum (voce nao paga nada a mais por isso).\n"
            "#Shorts #AchadosMagnum #Ofertas #Promocao #publicidade"
        )
        _, short_url = _yt_upload_resumable(
            tmp_mp4, titulo_yt, desc_yt,
            ["Shorts", "AchadosMagnum", "Ofertas", "Promocao", "publicidade"],
            YT_ACHADOS_REFRESH_TOKEN, YT_PRIVACY_STATUS,
        )
        wa_url = montar_link_whatsapp_curto(oferta, short_url=short_url)
        with _ESTADO_LOCK:
            _ESTADO["shorts_hoje"] += 1
            _ESTADO["ultimo_short_status"] = f"ok_{YT_PRIVACY_STATUS}"
            _ESTADO["ultimo_short_link"] = short_url
        tg_admin(
            f"✅ <b>Short publicado no Achados Magnum!</b> ({YT_PRIVACY_STATUS})\n"
            f"📌 {html.escape(t_curto)} · {html.escape(preco_fmt)}\n"
            f"🔗 {html.escape(short_url)}",
            reply_markup={"inline_keyboard": [[{"text": "▶️ Abrir Short", "url": short_url}], [{"text": "📲 WhatsApp", "url": wa_url}]]},
        )
    except Exception as e:
        with _ESTADO_LOCK:
            _ESTADO["ultimo_short_status"] = f"erro:{str(e)[:60]}"
        registrar_erro(f"short_achados: {e}")
        tg_admin(f"⚠️ <b>Erro no Short Achados Magnum:</b>\n<code>{html.escape(str(e)[:300])}</code>")
    finally:
        if tmp_mp4 and os.path.exists(tmp_mp4):
            try:
                os.remove(tmp_mp4)
            except Exception:
                pass
        _MEDIA_LOCK.release()


def disparar_short_achados_bg(oferta, forcar=False, apenas_preview=False):
    threading.Thread(target=publicar_short_achados, args=(oferta, forcar, apenas_preview), daemon=True).start()


def _limpar_estoico_expirados():
    agora = time.time()
    remover = []
    with _PENDENTES_LOCK:
        for jid, info in list(_PENDENTES_ESTOICO.items()):
            if agora - info.get("criado_em", agora) > _TTL_PENDENTE_S:
                remover.append(info.get("mp4_path"))
                _PENDENTES_ESTOICO.pop(jid, None)
    for p in remover:
        if p and os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


def _detectar_silencios(ffmpeg_exe, video_path):
    p = subprocess.run(
        [ffmpeg_exe, "-hide_banner", "-i", video_path, "-af", f"silencedetect=noise={ESTOICO_SILENCE_DB}:d={ESTOICO_SILENCE_MIN_DUR}", "-f", "null", "-"],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=90,
    )
    txt = p.stderr or ""
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", txt)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", txt)]
    return [(st, ends[i] if i < len(ends) else None) for i, st in enumerate(starts)]


def _segmentos_fala(dur_total, silencios, pad=ESTOICO_SPEECH_PAD_S, min_seg=0.45):
    if dur_total <= 0:
        return []
    if not silencios:
        return [(0.0, dur_total)]
    cursor, segs = 0.0, []
    for st, en in silencios:
        if st - cursor >= min_seg:
            a = max(0.0, cursor - pad) if cursor > 0 else 0.0
            b = min(dur_total, st + pad)
            if b - a >= min_seg:
                segs.append((round(a, 3), round(b, 3)))
        if en is None:
            cursor = dur_total
            break
        cursor = max(cursor, en)
    if dur_total - cursor >= min_seg:
        segs.append((round(max(0.0, cursor - pad) if cursor > 0 else 0.0, 3), round(dur_total, 3)))
    fund = []
    for a, b in segs:
        if fund and a - fund[-1][1] <= 0.28:
            fund[-1] = (fund[-1][0], max(fund[-1][1], b))
        else:
            fund.append((a, b))
    if not fund or len(fund) > 10 or (dur_total - sum(b - a for a, b in fund)) < 0.8:
        return [(0.0, dur_total)]
    return fund


def _filtro_cor_estoico():
    return (
        "colorbalance=rs=0.05:gs=0.02:bs=-0.06:rm=0.07:gm=0.03:bm=-0.08:rh=0.05:gh=0.02:bh=-0.05,"
        "eq=contrast=1.07:brightness=0.01:saturation=0.92,vignette=angle=PI/5"
    )


def _crop_rosto_seguro(zoom=1.0):
    sw, sh = int(round(VIDEO_W * zoom)), int(round(VIDEO_H * zoom))
    sw += sw % 2
    sh += sh % 2
    return f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={VIDEO_W}:{VIDEO_H}:{(sw - VIDEO_W) // 2}:{int((sh - VIDEO_H) * 0.34)}"


def _transcrever_estoico_gemini(audio_mp3, tema_hint=""):
    fb = {
        "titulo": (tema_hint.strip()[:65] or "Reflexao Estoica") + " #Shorts",
        "legenda": ((tema_hint.strip() + "\n\n") if tema_hint.strip() else "")
        + "Controle o que depende de voce. O resto e ruido."
        + (f"\n\n{ESTOICO_MARCACOES}" if ESTOICO_MARCACOES else ""),
        "hashtags": "#estoicismo #filosofia #disciplina #mentalidade #reflexao",
        "segmentos": [],
    }
    if not GEMINI_API_KEY or not os.path.exists(audio_mp3):
        return fb
    with open(audio_mp3, "rb") as fp:
        b64 = base64.b64encode(fp.read()).decode("utf-8")
    if len(b64) > 6_000_000:
        return fb
    schema = {
        "type": "OBJECT",
        "properties": {
            "titulo": {"type": "STRING"},
            "legenda": {"type": "STRING"},
            "hashtags": {"type": "STRING"},
            "segmentos": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {"start": {"type": "NUMBER"}, "end": {"type": "NUMBER"}, "text": {"type": "STRING"}},
                    "required": ["start", "end", "text"],
                },
            },
        },
        "required": ["titulo", "legenda", "hashtags", "segmentos"],
    }
    prompt = (
        "Transcreva fielmente o audio em portugues do Brasil em segmentos curtos (3 a 6 palavras) "
        "com timestamps em segundos (start, end, text). Gere tambem titulo (<=65 chars), "
        "legenda reflexiva (2-4 linhas) e 5-7 hashtags de estoicismo. Tema: " + (tema_hint or "nao informado")
    )
    for modelo in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}",
                json={
                    "contents": [{"parts": [{"inline_data": {"mime_type": "audio/mp3", "data": b64}}, {"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json", "response_schema": schema},
                },
                timeout=45,
            )
            if r.status_code != 200:
                continue
            dados = json.loads(r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", ""))
            segs = [
                {"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2), "text": re.sub(r"\s+", " ", str(s["text"])).strip()}
                for s in dados.get("segmentos", [])
                if s.get("text") and float(s.get("end", 0)) > float(s.get("start", 0))
            ]
            leg = str(dados.get("legenda") or fb["legenda"]).strip()
            if ESTOICO_MARCACOES and ESTOICO_MARCACOES not in leg:
                leg = f"{leg}\n\n{ESTOICO_MARCACOES}"
            tit = str(dados.get("titulo") or fb["titulo"]).strip()[:90]
            if "#Shorts" not in tit:
                tit = (tit[:90].rstrip() + " #Shorts")[:100]
            return {"titulo": tit, "legenda": leg, "hashtags": str(dados.get("hashtags") or fb["hashtags"]).strip(), "segmentos": segs[:45]}
        except Exception:
            continue
    return fb


def _png_legenda_estoica(texto, out_png, f_leg):
    img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    linhas = textwrap.wrap(texto.upper(), width=24)[:2]
    if not linhas:
        img.save(out_png)
        return
    bbs = [draw.textbbox((0, 0), ln, font=f_leg) for ln in linhas]
    lws, lhs = [b[2] - b[0] for b in bbs], [b[3] - b[1] for b in bbs]
    bw, bh = max(lws) + 44, sum(lhs) + 8 * (len(linhas) - 1) + 24
    x0, y0 = (VIDEO_W - bw) // 2, 755 - bh // 2
    draw.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=14, fill=(12, 10, 8, 200))
    yc = y0 + 12
    for ln, lw, lh in zip(linhas, lws, lhs):
        tx = (VIDEO_W - lw) // 2
        draw.text((tx + 2, yc + 2), ln, font=f_leg, fill=(0, 0, 0, 230))
        draw.text((tx, yc), ln, font=f_leg, fill=COR_CREME)
        yc += lh + 8
    img.save(out_png)


def _editar_video_estoico(in_path, out_path, tema_hint=""):
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    dur_orig = min(ESTOICO_MAX_DURACAO_S, _duracao_midia_ffmpeg(ffmpeg_exe, in_path))
    if dur_orig <= 0.5:
        raise RuntimeError("Duracao do video invalida")
    sils = _detectar_silencios(ffmpeg_exe, in_path)
    segs = _segmentos_fala(dur_orig, sils)

    with tempfile.TemporaryDirectory(prefix="est_ed_") as tmpdir:
        base_mp4 = os.path.join(tmpdir, "base.mp4")
        cor = _filtro_cor_estoico()
        fc, ci = [], []
        for i, (a, b) in enumerate(segs):
            z = 1.07 if (len(segs) > 1 and i % 2 == 1) else 1.00
            fc.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{_crop_rosto_seguro(z)},fps={ESTOICO_FPS},{cor},setsar=1[v{i}]")
            fc.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.04[a{i}]")
            ci.append(f"[v{i}][a{i}]")
        fc.append("".join(ci) + f"concat=n={len(segs)}:v=1:a=1[vcat][acat]")
        fc.append("[acat]loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
        p1 = subprocess.run([
            ffmpeg_exe, "-y", "-loglevel", "error", "-i", in_path, "-filter_complex", ";".join(fc),
            "-map", "[vcat]", "-map", "[aout]", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1", base_mp4,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
        if p1.returncode != 0:
            raise RuntimeError(f"FFmpeg edicao: {(p1.stderr or b'').decode('utf-8','ignore')[-300:]}")

        audio_mp3 = os.path.join(tmpdir, "fala.mp3")
        subprocess.run([ffmpeg_exe, "-y", "-loglevel", "error", "-i", base_mp4, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", audio_mp3], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)
        copy_info = _transcrever_estoico_gemini(audio_mp3, tema_hint=tema_hint)
        dur_final = _duracao_midia_ffmpeg(ffmpeg_exe, base_mp4) or dur_orig

        sig_png = os.path.join(tmpdir, "sig.png")
        s_img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(s_img)
        fs = carregar_fonte(16, True)
        stxt = "DOM OLIVER  •  ESTOICISMO"
        stw = sd.textlength(stxt, font=fs)
        sd.rounded_rectangle([(VIDEO_W - stw) / 2 - 16, 26, (VIDEO_W + stw) / 2 + 16, 56], radius=12, fill=(14, 11, 7, 165))
        sd.text(((VIDEO_W - stw) / 2, 32), stxt, font=fs, fill=COR_DOURADO)
        s_img.save(sig_png)

        f_leg = carregar_fonte(25, True)
        inps, ov, last, idx = ["-i", base_mp4, "-i", sig_png], ["[0:v][1:v]overlay=0:0[vo0]"], "vo0", 2
        for si, sg in enumerate(copy_info.get("segmentos", [])[:28]):
            sa, sb = max(0.0, float(sg["start"])), min(dur_final, float(sg["end"]))
            if sb - sa < 0.25 or not sg.get("text"):
                continue
            pp = os.path.join(tmpdir, f"l_{si}.png")
            _png_legenda_estoica(sg["text"], pp, f_leg)
            inps.extend(["-i", pp])
            nx = f"vo{idx - 1}"
            ov.append(f"[{last}][{idx}:v]overlay=0:0:enable='between(t,{sa:.2f},{sb:.2f})'[{nx}]")
            last, idx = nx, idx + 1

        p2 = subprocess.run([
            ffmpeg_exe, "-y", "-loglevel", "error", *inps, "-filter_complex", ";".join(ov),
            "-map", f"[{last}]", "-map", "0:a", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "copy", "-movflags", "+faststart", out_path,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
        if p2.returncode != 0:
            raise RuntimeError(f"FFmpeg legendas: {(p2.stderr or b'').decode('utf-8','ignore')[-300:]}")
    return {"dur_orig": dur_orig, "dur_final": dur_final, "cortes": len(segs), "legendas": idx - 2, **copy_info}


def _fb_reel_estoico(mp4_path, descricao):
    if not (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN):
        return "nao_configurado"
    base = f"https://graph.facebook.com/v21.0/{FB_ESTOICO_PAGE_ID}/video_reels"
    r1 = requests.post(base, data={"upload_phase": "start", "access_token": FB_ESTOICO_PAGE_TOKEN}, timeout=20)
    if r1.status_code != 200:
        raise RuntimeError(f"FB start HTTP {r1.status_code}")
    vid, up_url = r1.json().get("video_id", ""), r1.json().get("upload_url", "")
    fsize = os.path.getsize(mp4_path)
    with open(mp4_path, "rb") as fp:
        r2 = requests.post(up_url, headers={"Authorization": f"OAuth {FB_ESTOICO_PAGE_TOKEN}", "offset": "0", "file_size": str(fsize)}, data=fp, timeout=180)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"FB upload HTTP {r2.status_code}")
    r3 = requests.post(base, data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": descricao[:2200], "access_token": FB_ESTOICO_PAGE_TOKEN}, timeout=30)
    if r3.status_code != 200:
        raise RuntimeError(f"FB finish HTTP {r3.status_code}")
    return f"ok (id={vid})"


def _tiktok_rascunho(mp4_path):
    tok = TIKTOK_ACCESS_TOKEN
    if not tok and (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN):
        rr = requests.post(
            "https://open.tiktokapis.com/v2/oauth/token/",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={"client_key": TIKTOK_CLIENT_KEY, "client_secret": TIKTOK_CLIENT_SECRET, "grant_type": "refresh_token", "refresh_token": TIKTOK_REFRESH_TOKEN},
            timeout=20,
        )
        if rr.status_code == 200:
            tok = rr.json().get("access_token", "")
    if not tok:
        return "nao_configurado"
    fsize = os.path.getsize(mp4_path)
    ir = requests.post(
        "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"},
        json={"source_info": {"source": "FILE_UPLOAD", "video_size": fsize, "chunk_size": fsize, "total_chunk_count": 1}},
        timeout=25,
    )
    if ir.status_code != 200:
        raise RuntimeError(f"TikTok init HTTP {ir.status_code}")
    up_url = ir.json().get("data", {}).get("upload_url", "")
    if not up_url:
        raise RuntimeError("TikTok sem upload_url")
    with open(mp4_path, "rb") as fp:
        pr = requests.put(up_url, headers={"Content-Type": "video/mp4", "Content-Length": str(fsize), "Content-Range": f"bytes 0-{fsize - 1}/{fsize}"}, data=fp, timeout=180)
    if pr.status_code not in (200, 201, 202):
        raise RuntimeError(f"TikTok upload HTTP {pr.status_code}")
    return "enviado_para_rascunhos"


def processar_video_estoico(file_id, file_size=0, tema_hint=""):
    _limpar_estoico_expirados()
    if file_size and file_size > MAX_TG_DOWNLOAD_BYTES:
        tg_admin("⚠️ Vídeo acima de <b>20 MB</b> (limite do Telegram). Reenvie comprimido normal ou em 720p/1080p 30fps.")
        return
    if not _deps_estoico_ok():
        tg_admin("⚠️ Faltam imageio-ffmpeg ou Pillow no Render (confira o requirements.txt).")
        return
    if not _MEDIA_LOCK.acquire(blocking=False):
        tg_admin("⏳ Outro vídeo está sendo processado agora. Tente novamente em ~1 minuto.")
        return
    raw_p = out_p = None
    try:
        tg_admin("🎬 Recebi seu vídeo de estoicismo! Editando com cuidado (cortes suaves, tom dourado, zoom leve e legendas)...")
        info = tg_api("getFile", {"file_id": file_id})
        if not info.get("ok"):
            raise RuntimeError("Nao foi possivel obter o arquivo (confira se <= 20 MB)")
        fpath = info["result"]["file_path"]
        fd1, raw_p = tempfile.mkstemp(prefix="est_raw_", suffix=".mp4")
        os.close(fd1)
        fd2, out_p = tempfile.mkstemp(prefix="est_out_", suffix=".mp4")
        os.close(fd2)
        with requests.get(f"https://api.telegram.org/file/bot{TELEGRAM_TOKEN}/{fpath}", stream=True, timeout=90) as rd:
            rd.raise_for_status()
            with open(raw_p, "wb") as fp:
                for ch in rd.iter_content(131072):
                    if ch:
                        fp.write(ch)

        res = _editar_video_estoico(raw_p, out_p, tema_hint=tema_hint)
        jid = uuid.uuid4().hex[:10]
        legenda = f"{res['legenda']}\n\n{res['hashtags']}".strip()
        with _PENDENTES_LOCK:
            _PENDENTES_ESTOICO[jid] = {"mp4_path": out_p, "titulo": res["titulo"], "legenda": legenda, "criado_em": time.time()}
        kb = {
            "inline_keyboard": [
                [{"text": "✅ Aprovar e Publicar (YT · FB · TikTok)", "callback_data": f"est_ok:{jid}"}],
                [{"text": "🗑️ Descartar", "callback_data": f"est_no:{jid}"}],
            ]
        }
        cap = (
            f"🏛️ <b>Prévia — Dom Oliver | Estoicismo</b>\n"
            f"⏱️ {res['dur_orig']:.1f}s → <b>{res['dur_final']:.1f}s</b> ({res['cortes']} blocos · {res['legendas']} legendas)\n"
            f"🎨 Tom quente dourado + aproximação suave pro rosto\n\n"
            f"<b>Título:</b> {html.escape(res['titulo'])}\n"
            f"<b>Legenda:</b> {html.escape(legenda[:430])}"
        )
        with open(out_p, "rb") as vf:
            tg_api("sendVideo", {"chat_id": ADMIN_CHAT_ID, "caption": cap[:1020], "parse_mode": "HTML", "reply_markup": json.dumps(kb)}, files={"video": ("estoicismo.mp4", vf, "video/mp4")}, timeout=120)
        out_p = None
    except Exception as e:
        registrar_erro(f"estoico: {e}")
        tg_admin(f"⚠️ Erro ao editar vídeo:\n<code>{html.escape(str(e)[:300])}</code>")
    finally:
        for p in (raw_p, out_p):
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass
        _MEDIA_LOCK.release()


def tratar_callback_estoico(cb_id, data):
    if not data.startswith(("est_ok:", "est_no:")):
        return False
    tg_api("answerCallbackQuery", {"callback_query_id": cb_id, "text": "Processando..."})
    acao, jid = data.split(":", 1)
    with _PENDENTES_LOCK:
        info = _PENDENTES_ESTOICO.pop(jid, None)
    if not info or not os.path.exists(info["mp4_path"]):
        tg_admin("⚠️ Prévia expirada ou já processada.")
        return True
    mp4 = info["mp4_path"]
    if acao == "est_no":
        try:
            os.remove(mp4)
        except Exception:
            pass
        tg_admin("🗑️ Vídeo descartado.")
        return True

    def _pub():
        linhas = []
        try:
            if _oauth_yt_estoico_ok():
                try:
                    _, url = _yt_upload_resumable(
                        mp4, info["titulo"], info["legenda"],
                        ["Estoicismo", "DomOliver", "Disciplina", "Filosofia", "Shorts"],
                        YT_ESTOICO_REFRESH_TOKEN, YT_ESTOICO_PRIVACY,
                    )
                    linhas.append(f"• <b>YouTube Estoicismo:</b> ok ({html.escape(url)})")
                except Exception as e:
                    linhas.append(f"• <b>YouTube Estoicismo:</b> erro ({html.escape(str(e)[:120])})")
            else:
                linhas.append("• <b>YouTube Estoicismo:</b> nao_configurado (falta YT_ESTOICO_REFRESH_TOKEN)")
            try:
                linhas.append(f"• <b>Facebook:</b> {html.escape(_fb_reel_estoico(mp4, info['legenda']))}")
            except Exception as e:
                linhas.append(f"• <b>Facebook:</b> erro ({html.escape(str(e)[:120])})")
            try:
                linhas.append(f"• <b>TikTok:</b> {html.escape(_tiktok_rascunho(mp4))}")
            except Exception as e:
                linhas.append(f"• <b>TikTok:</b> erro ({html.escape(str(e)[:120])})")
            tg_admin(
                "🏛️ <b>Publicação — Dom Oliver | Estoicismo</b>\n" + "\n".join(linhas)
                + f"\n\n📋 <i>Legenda pronta para grupos:</i>\n<pre>{html.escape(info['legenda'][:900])}</pre>"
            )
        finally:
            if os.path.exists(mp4):
                try:
                    os.remove(mp4)
                except Exception:
                    pass

    threading.Thread(target=_pub, daemon=True).start()
    return True


def enviar_resumo_domingo():
    with _ESTADO_LOCK:
        itens = list(_ESTADO["ofertas_semana"])
        _ESTADO["ofertas_semana"] = []
    por_loja = {}
    for it in itens:
        por_loja[it["loja"]] = por_loja.get(it["loja"], 0) + 1
    det = " | ".join(f"{k}: {v}" for k, v in por_loja.items()) or "nenhuma registrada desde o boot"
    tg_admin(
        f"📊 <b>Resumo Semanal — Achados Magnum</b>\n"
        f"Ofertas postadas na sessão: <b>{len(itens)}</b>\n"
        f"Por loja: {html.escape(det)}\n\n"
        "Revise seus cliques reais nos painéis oficiais (Amazon / ML / Magalu / Loja do Mecânico) "
        "e os inscritos no @achadosmagnum."
    )


def executar_slot_oferta(hora):
    termo = TERMOS_AUTO[(agora_brt().timetuple().tm_yday + hora) % len(TERMOS_AUTO)]
    itens, diag = buscar_ofertas_todas_lojas(termo)
    escolhida = escolher_melhor_oferta(itens)
    if not escolhida:
        itens2, diag2 = buscar_ofertas_todas_lojas("ferramenta")
        escolhida = escolher_melhor_oferta(itens2)
        diag = f"{diag} || B:{diag2}"
    if not escolhida:
        registrar_erro(f"slot {hora}h sem oferta ({diag[:100]})")
        return False
    ok, oferta_full = publicar_oferta_telegram(escolhida, CANAL_ID, registrar_historico=True)
    if ok:
        with _ESTADO_LOCK:
            if hora not in _ESTADO["ofertas_hoje"]:
                _ESTADO["ofertas_hoje"].append(hora)
        disparar_short_achados_bg(oferta_full)
    return ok


def loop_agendador():
    while True:
        try:
            _reset_dia_se_preciso()
            dt = agora_brt()
            if em_silencio_noturno(dt):
                with _ESTADO_LOCK:
                    _ESTADO["ultimo_ciclo"] = f"{dt.strftime('%H:%M:%S')} BRT (silencio_noturno)"
                time.sleep(45)
                continue

            with _ESTADO_LOCK:
                _ESTADO["ultimo_ciclo"] = f"{dt.strftime('%H:%M:%S')} BRT (ativo)"
                ofertas_h = list(_ESTADO["ofertas_hoje"])
                com_h = list(_ESTADO["comunidade_hoje"])
                enq_ok = _ESTADO["enquete_hoje"]
                alm_ok = _ESTADO["almoco_enviado"]
                dom_ok = _ESTADO["resumo_domingo_enviado"]

            if dt.hour in HORARIOS_OFERTA and dt.hour not in ofertas_h and dt.minute <= 15:
                executar_slot_oferta(dt.hour)

            if dt.hour in HORARIOS_COMUNIDADE and dt.hour not in com_h and dt.minute >= 25:
                dica = DICAS_COMUNIDADE[(dt.timetuple().tm_yday + dt.hour) % len(DICAS_COMUNIDADE)]
                if tg_enviar_html(CANAL_ID, html.escape(dica)).get("ok"):
                    with _ESTADO_LOCK:
                        _ESTADO["comunidade_hoje"].append(dt.hour)

            if dt.hour == HORA_ENQUETE and not enq_ok and dt.minute >= 15:
                perg, opcs = ENQUETES_DIA[dt.timetuple().tm_yday % len(ENQUETES_DIA)]
                res = tg_api("sendPoll", {"chat_id": CANAL_ID, "question": perg, "options": opcs, "is_anonymous": True})
                if res.get("ok"):
                    with _ESTADO_LOCK:
                        _ESTADO["enquete_hoje"] = True

            if (dt.hour, dt.minute) >= HORA_GATILHO_ALMOCO and not alm_ok and dt.hour == HORA_GATILHO_ALMOCO[0]:
                tg_admin(
                    "🎥 <b>Lembrete pós-almoço (@dom_oliver_7 / Estoicismo):</b>\n"
                    "Se quiser gravar um vídeo de estoicismo agora, é só mandar direto aqui no chat "
                    "(comprimido normal, até 20 MB) que eu edito com tom dourado, cortes suaves e legendas!"
                )
                with _ESTADO_LOCK:
                    _ESTADO["almoco_enviado"] = True

            if dt.weekday() == 6 and (dt.hour, dt.minute) >= HORA_RESUMO_DOMINGO and not dom_ok:
                enviar_resumo_domingo()
                with _ESTADO_LOCK:
                    _ESTADO["resumo_domingo_enviado"] = True
        except Exception as e:
            registrar_erro(f"agendador: {e}")
        time.sleep(35)


def loop_auto_ping():
    time.sleep(25)
    while True:
        try:
            r = requests.get(f"{RENDER_URL}/ping", timeout=15)
            with _ESTADO_LOCK:
                _ESTADO["ultimo_ping"] = f"{agora_brt().strftime('%H:%M')} BRT ({r.status_code} · ativo)"
        except Exception as e:
            with _ESTADO_LOCK:
                _ESTADO["ultimo_ping"] = f"{agora_brt().strftime('%H:%M')} BRT (erro:{str(e)[:30]})"
        time.sleep(480)


def _tratar_comando_admin(texto):
    t = texto.strip()
    tl = t.lower()
    if tl.startswith("/garimpo"):
        termo = t[len("/garimpo"):].strip()
        if not termo:
            tg_admin("Use: <code>/garimpo furadeira</code>")
            return
        tg_admin(f"🔎 <b>GARIMPO SOB DEMANDA</b>\nBuscando <b>{html.escape(termo)}</b> nas 4 lojas...")
        itens, diag = buscar_ofertas_todas_lojas(termo)
        if not itens:
            tg_admin(f"⚠️ Nenhuma loja retornou produtos para <b>{html.escape(termo)}</b>.\n<code>{html.escape(diag)}</code>")
            return
        escolhida = escolher_melhor_oferta(itens, exigir_rotacao=False)
        publicar_oferta_telegram(escolhida, ADMIN_CHAT_ID, registrar_historico=False)
    elif tl == "/testeshort":
        tg_admin("🎬 Gerando prévia de Short (Achados Magnum) — aguarde ~20-40s...")
        disparar_short_achados_bg({
            "titulo": "Parafusadeira e Furadeira 12V Teste Magnum",
            "loja": "Amazon",
            "preco": 116.10,
            "preco_antigo": 129.00,
            "desconto_pct": 10,
            "link": CANAL_TELEGRAM_URL,
            "para_quem": "quem precisa de ferramenta versatil para casa",
            "por_que": "kit compacto com bom custo-beneficio",
        }, forcar=True, apenas_preview=True)
    elif tl == "/resumo":
        enviar_resumo_domingo()
    elif tl in ("/status", "/health"):
        tg_admin(f"<pre>{html.escape(texto_health())}</pre>")
    else:
        tg_admin(
            "Comandos disponíveis:\n"
            "• <code>/garimpo [termo]</code> — busca oferta nas 4 lojas\n"
            "• <code>/testeshort</code> — testa vídeo automático Achados Magnum\n"
            "• <code>/resumo</code> — resumo semanal\n"
            "• <code>/status</code> — saúde do bot\n"
            "• <b>Envie um vídeo aqui</b> (<= 20 MB) para editar no padrão Dom Oliver | Estoicismo"
        )


def loop_telegram_polling():
    offset = 0
    while True:
        if not TELEGRAM_TOKEN:
            time.sleep(10)
            continue
        try:
            res = tg_api("getUpdates", {"offset": offset, "timeout": 25}, timeout=35)
            for upd in res.get("result", []):
                offset = max(offset, upd.get("update_id", 0) + 1)
                cq = upd.get("callback_query")
                if cq and str(cq.get("message", {}).get("chat", {}).get("id")) == str(ADMIN_CHAT_ID):
                    tratar_callback_estoico(cq.get("id", ""), cq.get("data", ""))
                    continue
                msg = upd.get("message") or {}
                if str(msg.get("chat", {}).get("id", "")) != str(ADMIN_CHAT_ID):
                    continue
                if msg.get("video"):
                    vid = msg["video"]
                    threading.Thread(
                        target=processar_video_estoico,
                        args=(vid["file_id"], vid.get("file_size", 0), msg.get("caption", "")),
                        daemon=True,
                    ).start()
                elif msg.get("text"):
                    threading.Thread(target=_tratar_comando_admin, args=(msg["text"],), daemon=True).start()
        except Exception as e:
            registrar_erro(f"polling: {e}")
            time.sleep(5)


def texto_health():
    _reset_dia_se_preciso()
    with _ESTADO_LOCK:
        of_h = list(_ESTADO["ofertas_hoje"])
        co_h = list(_ESTADO["comunidade_hoje"])
        enq = _ESTADO["enquete_hoje"]
        alm = _ESTADO["almoco_enviado"]
        dom = _ESTADO["resumo_domingo_enviado"]
        uc = _ESTADO["ultimo_ciclo"]
        up = _ESTADO["ultimo_ping"]
        es = _ESTADO["erro_scraper"]
        ue = _ESTADO["ultimo_erro"]
        sh = _ESTADO["shorts_hoje"]
        sh_st = _ESTADO["ultimo_short_status"]

    yt_a = f"oauth_ok({YT_PRIVACY_STATUS})" if _oauth_yt_achados_ok() else ("so_api_key_falta_oauth" if os.environ.get("YOUTUBE_API_KEY", "").strip() else "off")
    yt_e = f"oauth_ok({YT_ESTOICO_PRIVACY})" if _oauth_yt_estoico_ok() else "off"
    fb_e = "ok" if (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN) else "off"
    tt_e = "ok" if (TIKTOK_ACCESS_TOKEN or (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN)) else "off"
    deps_a = "ok" if _deps_video_ok() else "faltam_deps"
    deps_e = "ok" if _deps_estoico_ok() else "faltam_deps"

    return "\n".join([
        f"Bot Magnum Online ({VERSAO})",
        f"BRT: {agora_brt().strftime('%d/%m/%Y %H:%M:%S BRT')}",
        f"Boot: {BOOT_BRT.strftime('%d/%m %H:%M:%S BRT')}",
        f"Ultimo ciclo: {uc}",
        f"Auto-ping 24h: {up}",
        f"Proxies: {status_proxies_health()}",
        f"Ofertas hoje: {of_h} | Comunidade: {co_h} | Enquete 12h: {enq} | Almoco 13h41: {alm} | Dom: {dom}",
        f"Video Achados (auto={'on' if VIDEO_AUTO_ATIVO else 'off'}): deps={deps_a} | yt={yt_a} | shorts={sh}/{YT_MAX_SHORTS_DIA} | ultimo={sh_st}",
        f"Video Estoico (aprovacao): deps={deps_e} | yt={yt_e} | fb={fb_e} | tt={tt_e}",
        f"Erro Scraper: {es}",
        f"Ultimo erro: {ue}",
    ])


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        path = self.path.split("?")[0].lower()
        if path == "/ping":
            body = b"OK"
        elif path == "/health":
            body = texto_health().encode("utf-8")
        else:
            body = f"Bot Magnum Online ({VERSAO})".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    threading.Thread(target=loop_agendador, daemon=True).start()
    threading.Thread(target=loop_auto_ping, daemon=True).start()
    threading.Thread(target=loop_telegram_polling, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), _Handler)
    print(f"Bot Magnum ({VERSAO}) iniciado na porta {PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
