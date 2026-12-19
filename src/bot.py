#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Magnum - Achados Magnum + Dom Oliver | Estoicismo (2026-12-19-v14.1)
Operacao gratuita (R$ 0,00) | Render Free (512 MB RAM, Python 3.14)
Silencio noturno: 22:00-06:59 BRT | Arquivo unico completo (src/bot.py)
"""

import asyncio
import base64
import gc
import html
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
from bs4 import BeautifulSoup

# Dependencias de midia opcionais (boot seguro + diagnostico real no /Health)
_DEP_ERROS = {}

try:
    import edge_tts  # type: ignore
except Exception as _exc:
    edge_tts = None
    _DEP_ERROS["edge-tts"] = f"{type(_exc).__name__}: {str(_exc)[:80]}"

try:
    import imageio_ffmpeg  # type: ignore
except Exception as _exc:
    imageio_ffmpeg = None
    _DEP_ERROS["imageio-ffmpeg"] = f"{type(_exc).__name__}: {str(_exc)[:80]}"

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps  # type: ignore
except Exception as _exc:
    Image = None
    ImageDraw = None
    ImageFont = None
    ImageOps = None
    _DEP_ERROS["Pillow"] = f"{type(_exc).__name__}: {str(_exc)[:80]}"

# ==============================================================================
# CONFIGURACAO E VARIAVEIS DE AMBIENTE (ZERO SEGREDOS NO CODIGO)
# ==============================================================================
VERSAO = "2026-12-19-v14.1"
BRT = timezone(timedelta(hours=-3))

PORT = int(os.environ.get("PORT", "10000"))
RENDER_EXTERNAL_URL = os.environ.get(
    "RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com"
).rstrip("/")

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "1602279196").strip()
CANAL_ID = os.environ.get("CANAL_ID", "-1005729333678").strip()

CANAL_TELEGRAM_URL = "https://t.me/achadosmagnum"
CANAL_WHATSAPP_URL = "https://whatsapp.com/channel/0029VbEAO3k6xCSXJKyy7i29"
INSTAGRAM_VITRINE = "@dom_oliver_7"
TIKTOK_PRINCIPAL = "@dom.oliver7"
CANAL_ESTOICO_NOME = "Dom Oliver | Estoicismo"

# Tags e IDs de afiliado (Render Environment)
AMAZON_TAG = os.environ.get("AMAZON_TAG", "domoliver7-20").strip()
MELI_AFFILIATE = os.environ.get(
    "MELI_AFFILIATE", "matt_word=adrianomotosdeoliveira&matt_tool=50876663"
).strip()
MAGALU_LOJA = os.environ.get("MAGALU_LOJA", "magazinein_33035").strip()
SHOPEE_AFFILIATE_ID = os.environ.get("SHOPEE_AFFILIATE_ID", "").strip()
LOJA_MECANICO_ID = os.environ.get("LOJA_MECANICO_ID", "").strip()

# Proxies gratuitos e IA (Render Environment)
SCRAPINGANT_API_KEY = os.environ.get("SCRAPINGANT_API_KEY", "").strip()
ZENROWS_API_KEY = os.environ.get("ZENROWS_API_KEY", "").strip()
SCRAPEDO_TOKEN = os.environ.get("SCRAPEDO_TOKEN", "").strip()
SCRAPER_API_KEY = os.environ.get("SCRAPER_API_KEY", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

# YouTube Data API v3 (OAuth 2.0 obrigatorio p/ upload; API_KEY nao faz upload)
YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "").strip()
YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET", "").strip()

# Canal 1: Achados Magnum (100% automatico)
YT_ACHADOS_REFRESH_TOKEN = os.environ.get("YT_ACHADOS_REFRESH_TOKEN", "").strip()
YT_PRIVACY_STATUS = os.environ.get("YT_PRIVACY_STATUS", "unlisted").strip().lower()
if YT_PRIVACY_STATUS not in ("public", "unlisted", "private"):
    YT_PRIVACY_STATUS = "unlisted"
YT_ACHADOS_AUTO_SHORT = os.environ.get("YT_ACHADOS_AUTO_SHORT", "1").strip() == "1"

# Canal 2: Dom Oliver | Estoicismo (edicao cuidadosa + aprovacao 1 toque)
YT_ESTOICO_REFRESH_TOKEN = os.environ.get("YT_ESTOICO_REFRESH_TOKEN", "").strip()
YT_ESTOICO_PRIVACY = os.environ.get("YT_ESTOICO_PRIVACY", "unlisted").strip().lower()
if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):
    YT_ESTOICO_PRIVACY = "unlisted"

# Facebook Page Estoicismo (1E8MDm4Rz7) — opcional Fase 2
FB_ESTOICO_PAGE_ID = os.environ.get("FB_ESTOICO_PAGE_ID", "").strip()
FB_ESTOICO_PAGE_TOKEN = os.environ.get("FB_ESTOICO_PAGE_TOKEN", "").strip()

# TikTok Upload to Inbox (rascunhos sem auditoria) — opcional Fase 2
TIKTOK_CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
TIKTOK_CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
TIKTOK_REFRESH_TOKEN = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()

# Ajustes de video (otimizados p/ Render Free 512 MB RAM)
VIDEO_W = 540
VIDEO_H = 960
VIDEO_FPS = 15
TTS_VOICE_PRINCIPAL = os.environ.get("TTS_VOICE", "pt-BR-AntonioNeural").strip()
TTS_VOICE_FALLBACK = "pt-BR-FranciscaNeural"
TTS_RATE = os.environ.get("TTS_RATE", "+12%").strip()
ESTOICO_SILENCE_DB = os.environ.get("ESTOICO_SILENCE_DB", "-32").strip()
ESTOICO_SILENCE_MIN_S = float(os.environ.get("ESTOICO_SILENCE_MIN_S", "0.60"))
ESTOICO_ZOOM_FACTOR = float(os.environ.get("ESTOICO_ZOOM_FACTOR", "1.07"))
ESTOICO_MAX_TG_BYTES = 20 * 1024 * 1024  # Limite Bot API getFile = 20 MB

# Regras inegociaveis
SILENCIO_INICIO = 22
SILENCIO_FIM = 7  # 22:00 ate 06:59 BRT
TICKET_MINIMO = 59.0
MAX_LOJA_SEGUIDA = 2
SHOPEE_ATIVA_AUTO = False

# Agenda: 4 ofertas/dia + 12h enquete + 13h41 pauta + domingo 20h15
HORARIOS_OFERTA = [7, 12, 16, 20]
HORARIOS_COMUNIDADE = [7, 16]
HORA_ENQUETE = 12
HORA_ALMOCO = 13
MINUTO_ALMOCO = 41
HORA_RESUMO_DOMINGO = 20
MINUTO_RESUMO_DOMINGO = 15

AVISO_CONAR = (
    "#publicidade · Link de afiliado Achados Magnum "
    "(você não paga nada a mais por isso)."
)

# Arquivos efemeros em /tmp/
ARQ_HISTORICO = "/tmp/magnum_historico.json"
ARQ_SLOTS = "/tmp/magnum_slots_dia.json"
ARQ_PRECOS = "/tmp/magnum_precos.json"
ARQ_SEMANAL = "/tmp/magnum_semanal.json"
DIR_MEDIA_TMP = "/tmp/magnum_media"
DIR_ESTOICO_DRAFTS = "/tmp/magnum_estoico_drafts"

USER_AGENTS = [
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
]

TERMOS_OFERTA = [
    "parafusadeira bosch",
    "furadeira de impacto",
    "air fryer",
    "fone bluetooth",
    "smartwatch",
    "cafeteira",
    "lavadora alta pressao",
    "jogo de ferramentas",
    "caixa de som bluetooth",
    "esmerilhadeira",
    "aspirador de po",
    "roteador wifi",
    "monitor gamer",
    "camera seguranca wifi",
]

ENQUETES_COMUNIDADE = [
    (
        "Qual categoria você quer ver com prioridade aqui no @achadosmagnum hoje?",
        ["Ferramentas e Garagem", "Casa e Cozinha", "Tech e Fones", "Moto e Carro"],
    ),
    (
        "Qual faixa de preço faz mais sentido para o seu bolso esta semana?",
        ["R$ 59 a R$ 150", "R$ 150 a R$ 350", "Acima de R$ 350 (custo-benefício)"],
    ),
    (
        "O que mais pesa na sua decisão antes de comprar uma oferta?",
        [
            "Desconto real no histórico",
            "Frete grátis / entrega rápida",
            "Nota alta e marca confiável",
            "Parcelamento sem juros",
        ],
    ),
    (
        "Você acompanha nossos vídeos curtos de teste e achados no @dom_oliver_7?",
        ["Sim, já sigo lá", "Ainda não, vou conferir", "Prefiro só os links aqui"],
    ),
]

DICAS_COMUNIDADE = [
    (
        "📌 <b>Radar Achados Magnum</b>\n"
        "Aqui filtramos ofertas a partir de R$ 59 focando em utilidade real e procedência.\n\n"
        f"🎥 Veja análises rápidas e bastidores no Instagram: {INSTAGRAM_VITRINE}\n"
        f"📲 Espelho WhatsApp: {CANAL_WHATSAPP_URL}"
    ),
    (
        "💡 <b>Dica de compra inteligente</b>\n"
        "Antes de clicar em qualquer promoção, confira sempre se o vendedor é oficial ou bem avaliado e se o frete compensa para o seu CEP.\n\n"
        f"🔎 Precisa de algo específico? Peça no nosso canal ou confira os vídeos no {INSTAGRAM_VITRINE}"
    ),
]

# ==============================================================================
# ESTADO GLOBAL EM MEMORIA (THREAD-SAFE)
# ==============================================================================
STATE_LOCK = threading.Lock()
SCRAPINGANT_LOCK = threading.Lock()
_MEDIA_LOCK = threading.Lock()
_AMAZON_SESSION = requests.Session() if hasattr(requests, "Session") else None
_AMAZON_SESSION_AQUECIDA = False

BOOT_DT = datetime.now(BRT)
ESTADO = {
    "boot_str": BOOT_DT.strftime("%d/%m %H:%M:%S BRT"),
    "boot_date": BOOT_DT.strftime("%d/%m/%Y"),
    "ultimo_ciclo": "aguardando",
    "auto_ping_str": "iniciando",
    "erro_scraper": "nenhum",
    "ultimo_erro": "nenhum",
    "ultimo_short_achados": "nenhum",
    "ultimo_video_estoico": "nenhum",
    "gemini_cooldown_until": 0.0,
    "proxies": {
        "scrapingant": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "zenrows": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "scrapedo": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "scraperapi": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
    },
    "alertas_proxy_hoje": {},
}


def inicializar_status_proxies():
    os.makedirs(DIR_MEDIA_TMP, exist_ok=True)
    os.makedirs(DIR_ESTOICO_DRAFTS, exist_ok=True)
    with STATE_LOCK:
        mapa = {
            "scrapingant": bool(SCRAPINGANT_API_KEY),
            "zenrows": bool(ZENROWS_API_KEY),
            "scrapedo": bool(SCRAPEDO_TOKEN),
            "scraperapi": bool(SCRAPER_API_KEY),
        }
        for nome, ativo in mapa.items():
            ESTADO["proxies"][nome]["status"] = "pronto" if ativo else "nao_configurado"


def _mascarar_segredos(texto):
    s = str(texto or "")
    segredos = [
        TELEGRAM_TOKEN,
        GEMINI_API_KEY,
        SCRAPINGANT_API_KEY,
        ZENROWS_API_KEY,
        SCRAPEDO_TOKEN,
        SCRAPER_API_KEY,
        YOUTUBE_API_KEY,
        YT_CLIENT_SECRET,
        YT_ACHADOS_REFRESH_TOKEN,
        YT_ESTOICO_REFRESH_TOKEN,
        FB_ESTOICO_PAGE_TOKEN,
        TIKTOK_CLIENT_SECRET,
        TIKTOK_REFRESH_TOKEN,
    ]
    for seg in segredos:
        if seg and len(seg) >= 6:
            s = s.replace(seg, "***")
    return s


def _headers_desktop():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;q=0.9,"
            "image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Upgrade-Insecure-Requests": "1",
    }


def _esc(texto):
    return html.escape(str(texto or ""))


def _obter_ffmpeg_exe():
    if imageio_ffmpeg is not None:
        try:
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.exists(exe):
                return exe
        except Exception as exc:
            _DEP_ERROS["ffmpeg_exe"] = f"{type(exc).__name__}: {str(_mascarar_segredos(exc))[:70]}"
    return shutil.which("ffmpeg") or ""


def _status_deps_achados():
    faltando = []
    if edge_tts is None:
        faltando.append("edge-tts")
    if Image is None:
        faltando.append("Pillow")
    if not _obter_ffmpeg_exe():
        faltando.append("ffmpeg")
    return "ok" if not faltando else f"faltando({','.join(faltando)})"


def _status_deps_estoico():
    faltando = []
    if Image is None:
        faltando.append("Pillow")
    if not _obter_ffmpeg_exe():
        faltando.append("ffmpeg")
    return "ok" if not faltando else f"faltando({','.join(faltando)})"


def _resumo_erros_deps():
    if not _DEP_ERROS:
        return "nenhum"
    return " | ".join(f"{k}: {_mascarar_segredos(v)}" for k, v in _DEP_ERROS.items())


def youtube_status_canal(canal="achados"):
    refresh = (
        YT_ACHADOS_REFRESH_TOKEN if canal == "achados" else YT_ESTOICO_REFRESH_TOKEN
    )
    priv = YT_PRIVACY_STATUS if canal == "achados" else YT_ESTOICO_PRIVACY
    if YT_CLIENT_ID and YT_CLIENT_SECRET and refresh:
        return f"oauth_ok({priv})"
    if YOUTUBE_API_KEY:
        return "so_api_key_falta_oauth"
    return "nao_configurado"


# ==============================================================================
# PERSISTENCIA EFEMERA EM /tmp/
# ==============================================================================
def _ler_json(caminho, padrao):
    try:
        if os.path.exists(caminho):
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return padrao


def _salvar_json(caminho, dados):
    try:
        tmp = caminho + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        os.replace(tmp, caminho)
    except Exception:
        pass


def obter_slots_hoje():
    hoje = datetime.now(BRT).strftime("%Y-%m-%d")
    dados = _ler_json(ARQ_SLOTS, {})
    if dados.get("data") != hoje:
        dados = {
            "data": hoje,
            "ofertas": [],
            "comunidade": [],
            "enquete": False,
            "almoco": False,
            "radar_privado": False,
        }
        _salvar_json(ARQ_SLOTS, dados)
    return dados


def salvar_slots_hoje(dados):
    _salvar_json(ARQ_SLOTS, dados)


def obter_historico():
    dados = _ler_json(ARQ_HISTORICO, {"itens": [], "ultimas_lojas": []})
    limite = time.time() - (7 * 86400)
    dados["itens"] = [x for x in dados.get("itens", []) if x.get("ts", 0) >= limite]
    dados["ultimas_lojas"] = dados.get("ultimas_lojas", [])[-10:]
    return dados


def registrar_oferta_historico(chave_id, loja, titulo, preco):
    dados = obter_historico()
    dados["itens"].append(
        {"id": chave_id, "loja": loja, "titulo": titulo[:80], "preco": preco, "ts": time.time()}
    )
    ult = dados.get("ultimas_lojas", [])
    ult.append(loja)
    dados["ultimas_lojas"] = ult[-10:]
    _salvar_json(ARQ_HISTORICO, dados)


def registrar_semanal(loja, erro=None):
    semana_id = datetime.now(BRT).strftime("%Y-W%W")
    dados = _ler_json(ARQ_SEMANAL, {})
    if dados.get("semana") != semana_id:
        dados = {
            "semana": semana_id,
            "ofertas_total": 0,
            "lojas": {},
            "erros": 0,
            "enviado_domingo": False,
        }
    if loja:
        dados["ofertas_total"] = dados.get("ofertas_total", 0) + 1
        lojas = dados.get("lojas", {})
        lojas[loja] = lojas.get(loja, 0) + 1
        dados["lojas"] = lojas
    if erro:
        dados["erros"] = dados.get("erros", 0) + 1
    _salvar_json(ARQ_SEMANAL, dados)


def registrar_e_comparar_preco(chave_produto, preco_atual):
    if not chave_produto or preco_atual <= 0:
        return None
    dados = _ler_json(ARQ_PRECOS, {"boot": ESTADO["boot_date"], "produtos": {}})
    prods = dados.get("produtos", {})
    hoje_str = datetime.now(BRT).strftime("%d/%m")
    reg = prods.get(chave_produto)
    selo = None
    if reg:
        menor_ant = float(reg.get("menor", preco_atual))
        obs = int(reg.get("obs", 1))
        if obs >= 1 and preco_atual < menor_ant:
            desde = reg.get("desde", dados.get("boot", hoje_str))
            selo = f"📉 Menor preço visto aqui desde {desde} (antes R$ {menor_ant:.2f})"
            reg["menor"] = round(preco_atual, 2)
        reg["ultimo"] = round(preco_atual, 2)
        reg["obs"] = obs + 1
    else:
        prods[chave_produto] = {
            "menor": round(preco_atual, 2),
            "ultimo": round(preco_atual, 2),
            "desde": hoje_str,
            "obs": 1,
        }
    if len(prods) > 400:
        chaves = list(prods.keys())[-300:]
        prods = {k: prods[k] for k in chaves}
    dados["produtos"] = prods
    _salvar_json(ARQ_PRECOS, dados)
    return selo


# ==============================================================================
# UTILITARIOS DE TEMPO, TEXTO E DETECCAO ANTI-BOT
# ==============================================================================
def agora_brt():
    return datetime.now(BRT)


def em_silencio_noturno(dt=None):
    dt = dt or agora_brt()
    return dt.hour >= SILENCIO_INICIO or dt.hour < SILENCIO_FIM


def limpar_preco(texto):
    if not texto:
        return 0.0
    t = str(texto).replace("\xa0", " ").strip()
    m = re.search(r"(\d{1,3}(?:\.\d{3})*(?:,\d{1,2})|\d+(?:[.,]\d{1,2})?)", t)
    if not m:
        return 0.0
    num = m.group(1)
    if "," in num and "." in num:
        num = num.replace(".", "").replace(",", ".")
    elif "," in num:
        num = num.replace(",", ".")
    try:
        return round(float(num), 2)
    except ValueError:
        return 0.0


def formatar_brl(valor):
    s = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {s}"


def extrair_beneficios_texto(texto_bruto):
    if not texto_bruto:
        return []
    low = texto_bruto.lower()
    sinais = []
    if any(p in low for p in ("frete grátis", "frete gratis", "envio grátis", "envio gratis")):
        sinais.append("Frete grátis informado no anúncio")
    if "full" in re.findall(r"\bfull\b", low):
        sinais.append("Entrega Full")
    if "prime" in re.findall(r"\bprime\b", low):
        sinais.append("Elegível Prime")
    m_parc = re.search(r"(\d{1,2}x\s*(?:de\s*r\$\s*[\d.,]+\s*)?sem juros)", low)
    if m_parc:
        sinais.append(f"Parcelamento {m_parc.group(1).strip()}")
    return sinais[:3]


def _extrair_imagem_valida(url):
    if not url or not isinstance(url, str):
        return ""
    u = url.strip()
    if u.startswith("//"):
        u = "https:" + u
    if not (u.startswith("http://") or u.startswith("https://")):
        return ""
    low = u.lower()
    bloqueios = (
        "transparent-pixel",
        "pixel",
        "sprite",
        "spacer",
        "blank.gif",
        "loading",
        ".svg",
        "data:image",
        "1x1",
    )
    if any(b in low for b in bloqueios):
        return ""
    return u


def eh_pagina_bloqueio(html_txt, loja=""):
    if not html_txt or len(html_txt.strip()) < 900:
        return "conteudo_curto"
    low = html_txt.lower()
    if (
        "validate.perfdrive.com" in low
        or "radware" in low
        or "ssjsinternal" in low
        or "__uzdbm_" in low
    ):
        return "radware_antibot"
    if "captcha magalu" in low or "<title>captcha" in low:
        return "magalu_captcha"
    if "just a moment..." in low and "cloudflare" in low:
        return "cloudflare_challenge"
    if "api-services-support@amazon" in low or "validatecaptcha" in low:
        return "amazon_captcha"
    if "digite os caracteres" in low or "type the characters you see" in low:
        return "captcha"
    if loja == "mercadolivre" and (
        "suspicious-traffic" in low
        or "suspicious traffic" in low
        or "account-verification" in low
        or "recaptcha" in low
    ):
        return "ml_antibot"
    if loja == "shopee" and ("/buyer/login" in low or "login to continue" in low):
        return "shopee_login"
    return None


def registrar_ultimo_erro(msg):
    limpo = _mascarar_segredos(msg)
    with STATE_LOCK:
        ESTADO["ultimo_erro"] = f"{agora_brt().strftime('%d/%m %H:%M')} - {limpo[:180]}"


def _resumir_erro_api(texto, limite=70):
    if not texto:
        return ""
    t = _mascarar_segredos(re.sub(r"\s+", " ", str(texto)).strip())
    try:
        j = json.loads(t)
        if isinstance(j, dict):
            det = j.get("detail") or j.get("message") or j.get("code") or j.get("error")
            if det:
                return _mascarar_segredos(str(det))[:limite]
    except Exception:
        pass
    return t[:limite]


def _limpar_arquivos_tmp(*caminhos):
    for c in caminhos:
        if not c:
            continue
        try:
            if os.path.isdir(c):
                shutil.rmtree(c, ignore_errors=True)
            elif os.path.exists(c):
                os.remove(c)
        except Exception:
            pass


# ==============================================================================
# TELEGRAM API (HTML LIMPO + ENVIO DE VIDEO + DOWNLOAD <= 20 MB)
# ==============================================================================
def telegram_api(metodo, payload=None, timeout=20):
    if not TELEGRAM_TOKEN:
        return {"ok": False, "description": "TELEGRAM_TOKEN ausente"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        r = requests.post(url, json=payload or {}, timeout=timeout)
        return r.json()
    except Exception as exc:
        return {"ok": False, "description": _mascarar_segredos(exc)}


def telegram_send_video(chat_id, video_path, caption="", reply_markup=None, timeout=90):
    if not TELEGRAM_TOKEN or not os.path.exists(video_path):
        return {"ok": False, "description": "token ou video ausente"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendVideo"
    data = {
        "chat_id": str(chat_id),
        "caption": (caption or "")[:1024],
        "parse_mode": "HTML",
        "supports_streaming": "true",
    }
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    try:
        with open(video_path, "rb") as f:
            r = requests.post(
                url,
                data=data,
                files={"video": ("video.mp4", f, "video/mp4")},
                timeout=timeout,
            )
        res = r.json()
        if not res.get("ok") and data.get("parse_mode"):
            data.pop("parse_mode", None)
            data["caption"] = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", data["caption"])
            with open(video_path, "rb") as f:
                r = requests.post(
                    url,
                    data=data,
                    files={"video": ("video.mp4", f, "video/mp4")},
                    timeout=timeout,
                )
            res = r.json()
        return res
    except Exception as exc:
        return {"ok": False, "description": _mascarar_segredos(exc)}


def telegram_baixar_arquivo(file_id, destino):
    info = telegram_api("getFile", {"file_id": file_id}, timeout=25)
    if not info.get("ok"):
        return False, info.get("description", "getFile falhou")
    fp = (info.get("result") or {}).get("file_path", "")
    fsize = int((info.get("result") or {}).get("file_size", 0) or 0)
    if fsize > ESTOICO_MAX_TG_BYTES:
        return False, "arquivo maior que 20 MB (limite Bot API)"
    if not fp:
        return False, "file_path vazio"
    url = f"https://api.telegram.org/file/bot{TELEGRAM_TOKEN}/{fp}"
    try:
        with requests.get(url, stream=True, timeout=60) as r:
            if r.status_code != 200:
                return False, f"HTTP {r.status_code}"
            total = 0
            with open(destino, "wb") as out:
                for chunk in r.iter_content(chunk_size=131072):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > ESTOICO_MAX_TG_BYTES + (2 * 1024 * 1024):
                        return False, "excedeu limite de 20 MB"
                    out.write(chunk)
        return True, "ok"
    except Exception as exc:
        return False, _mascarar_segredos(exc)


def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML"):
    if not ADMIN_CHAT_ID:
        return {"ok": False}
    payload = {
        "chat_id": ADMIN_CHAT_ID,
        "text": texto[:4000],
        "disable_web_page_preview": True,
    }
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if reply_markup:
        payload["reply_markup"] = reply_markup
    res = telegram_api("sendMessage", payload)
    if not res.get("ok") and parse_mode:
        payload.pop("parse_mode", None)
        payload["text"] = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", payload["text"])
        res = telegram_api("sendMessage", payload)
    return res


def alerta_proxy_privado(provedor, motivo):
    if em_silencio_noturno():
        return
    hoje = agora_brt().strftime("%Y-%m-%d")
    with STATE_LOCK:
        chave = f"{hoje}:{provedor}"
        if ESTADO["alertas_proxy_hoje"].get(chave):
            return
        ESTADO["alertas_proxy_hoje"][chave] = True
    enviar_mensagem_privada(
        f"⚠️ <b>Alerta Proxy ({_esc(provedor)}):</b> {_esc(_mascarar_segredos(motivo))}\n"
        "Entrou em cooldown automático para não travar a fila. "
        "Confira os créditos ou variáveis no Render."
    )


def enviar_telegram_oferta(chat_id, texto, imagem_url="", reply_markup=None):
    img = _extrair_imagem_valida(imagem_url)
    erro_anterior = ESTADO["ultimo_erro"]
    if img:
        payload_foto = {
            "chat_id": chat_id,
            "photo": img,
            "caption": texto[:1024],
            "parse_mode": "HTML",
        }
        if reply_markup:
            payload_foto["reply_markup"] = reply_markup
        res = telegram_api("sendPhoto", payload_foto, timeout=25)
        if res.get("ok"):
            return res

    payload_txt = {
        "chat_id": chat_id,
        "text": texto[:4000],
        "parse_mode": "HTML",
        "disable_web_page_preview": False,
    }
    if reply_markup:
        payload_txt["reply_markup"] = reply_markup
    res_txt = telegram_api("sendMessage", payload_txt, timeout=20)
    if not res_txt.get("ok"):
        payload_txt.pop("parse_mode", None)
        payload_txt["text"] = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", payload_txt["text"])
        res_txt = telegram_api("sendMessage", payload_txt, timeout=20)

    if res_txt.get("ok"):
        with STATE_LOCK:
            ESTADO["ultimo_erro"] = erro_anterior
    else:
        registrar_ultimo_erro(f"Telegram: {res_txt.get('description', 'falha envio')}")
    return res_txt


def montar_link_whatsapp_compacto(titulo, preco_fmt, loja, link_afiliado):
    tit_curto = re.sub(r"\s+", " ", str(titulo or "")).strip()[:72]
    msg = (
        f"🔥 {tit_curto}\n"
        f"💰 {preco_fmt} ({loja})\n"
        f"🔗 {link_afiliado}\n"
        "#publicidade"
    )
    enc = urllib.parse.quote(msg, safe="")
    if len(enc) > 880:
        msg_min = f"🔥 {tit_curto[:45]}\n💰 {preco_fmt}\n{link_afiliado}\n#publicidade"
        enc = urllib.parse.quote(msg_min, safe="")
    return f"https://wa.me/?text={enc}", msg


def montar_botoes_oferta(link_afiliado, texto_zap, oferta=None):
    if oferta:
        wa_url, texto_curto = montar_link_whatsapp_compacto(
            oferta.get("titulo", ""),
            formatar_brl(float(oferta.get("preco", 0))),
            oferta.get("loja", ""),
            link_afiliado,
        )
    else:
        texto_limpo = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", str(texto_zap or "")).strip()
        texto_curto = texto_limpo[:240]
        enc = urllib.parse.quote(texto_limpo[:320], safe="")
        wa_url = f"https://wa.me/?text={enc}"

    copiar_txt = texto_curto[:256]
    return {
        "inline_keyboard": [
            [{"text": "🛒 Abrir Oferta na Loja", "url": link_afiliado}],
            [
                {"text": "📲 Canal Whats", "url": CANAL_WHATSAPP_URL},
                {"text": "💬 Enviar Whats", "url": wa_url},
            ],
            [{"text": "📋 Copiar Oferta", "copy_text": {"text": copiar_txt}}],
        ]
    }


# ==============================================================================
# CAMADA MULTI-PROXY GRATUITA R$ 0
# ==============================================================================
def _proxy_em_cooldown(nome):
    with STATE_LOCK:
        p = ESTADO["proxies"].get(nome, {})
        return time.time() < p.get("cooldown_until", 0.0)


def _marcar_proxy_erro(nome, status_code, detalhe=""):
    agora = time.time()
    cd = 1800 if status_code in (401, 402, 403) else 900
    det_limpo = _mascarar_segredos(detalhe)
    with STATE_LOCK:
        p = ESTADO["proxies"][nome]
        p["cooldown_until"] = agora + cd
        p["status"] = f"cooldown_{status_code}"
        ESTADO["erro_scraper"] = f"{nome} HTTP {status_code} ({det_limpo[:60]})"
    if status_code in (401, 402, 403):
        alerta_proxy_privado(nome, f"HTTP {status_code} ({det_limpo[:80]})")


def _marcar_proxy_ok(nome):
    with STATE_LOCK:
        p = ESTADO["proxies"][nome]
        p["status"] = "ok"
        p["usos"] = p.get("usos", 0) + 1
        p["cooldown_until"] = 0.0


def _chamar_scrapingant(url, loja="", use_browser=False):
    # ScrapingAnt bloqueia dominio Amazon no plano gratuito (HTTP 422)
    if loja == "amazon":
        return None, "indisponivel"
    if not SCRAPINGANT_API_KEY or _proxy_em_cooldown("scrapingant"):
        return None, "indisponivel"
    params = {"url": url, "browser": "true" if use_browser else "false"}
    headers = {"x-api-key": SCRAPINGANT_API_KEY}
    with SCRAPINGANT_LOCK:
        try:
            r = requests.get(
                "https://api.scrapingant.com/v2/general",
                params=params,
                headers=headers,
                timeout=35 if use_browser else 20,
            )
            if r.status_code == 200:
                bloq = eh_pagina_bloqueio(r.text, loja)
                if bloq:
                    return None, f"scrapingant_{'js_' if use_browser else ''}{bloq}"
                _marcar_proxy_ok("scrapingant")
                return r.text, "ok"
            det = _resumir_erro_api(r.text, 55)
            if r.status_code in (401, 402, 403, 429):
                _marcar_proxy_erro("scrapingant", r.status_code, det)
            tag_b = "_js" if use_browser else ""
            return None, f"scrapingant{tag_b}_http_{r.status_code}" + (f":{det}" if det else "")
        except Exception as exc:
            return None, f"scrapingant_exc:{_mascarar_segredos(exc)[:45]}"


def _chamar_zenrows(url, loja=""):
    if not ZENROWS_API_KEY or _proxy_em_cooldown("zenrows"):
        return None, "indisponivel"
    params = {"apikey": ZENROWS_API_KEY, "url": url}
    try:
        r = requests.get("https://api.zenrows.com/v1/", params=params, timeout=25)
        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                return None, f"zenrows_{bloq}"
            _marcar_proxy_ok("zenrows")
            return r.text, "ok"
        det = _resumir_erro_api(r.text, 55)
        if r.status_code in (401, 402, 403, 429):
            _marcar_proxy_erro("zenrows", r.status_code, det)
        return None, f"zenrows_http_{r.status_code}" + (f":{det}" if det else "")
    except Exception as exc:
        return None, f"zenrows_exc:{_mascarar_segredos(exc)[:45]}"


def _chamar_scrapedo(url, loja="", super_mode=False):
    if not SCRAPEDO_TOKEN or _proxy_em_cooldown("scrapedo"):
        return None, "indisponivel"
    params = {"token": SCRAPEDO_TOKEN, "url": url}
    if super_mode:
        params["super"] = "true"
    try:
        r = requests.get("https://api.scrape.do/", params=params, timeout=28)
        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                if not super_mode:
                    return _chamar_scrapedo(url, loja, super_mode=True)
                return None, f"scrapedo_{bloq}"
            _marcar_proxy_ok("scrapedo")
            return r.text, "ok"
        if r.status_code in (401, 402, 403, 429):
            _marcar_proxy_erro("scrapedo", r.status_code, _resumir_erro_api(r.text, 55))
        return None, f"scrapedo_http_{r.status_code}"
    except Exception as exc:
        return None, f"scrapedo_exc:{_mascarar_segredos(exc)[:45]}"


def _chamar_scraperapi(url, loja=""):
    if not SCRAPER_API_KEY or _proxy_em_cooldown("scraperapi"):
        return None, "indisponivel"
    params = {"api_key": SCRAPER_API_KEY, "url": url}
    try:
        r = requests.get("https://api.scraperapi.com/", params=params, timeout=25)
        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                return None, f"scraperapi_{bloq}"
            _marcar_proxy_ok("scraperapi")
            return r.text, "ok"
        if r.status_code in (401, 402, 403, 429):
            _marcar_proxy_erro("scraperapi", r.status_code, f"len={len(r.text)}")
        return None, f"scraperapi_http_{r.status_code}"
    except Exception as exc:
        return None, f"scraperapi_exc:{_mascarar_segredos(exc)[:45]}"


def _chamar_direto(url, loja=""):
    global _AMAZON_SESSION_AQUECIDA
    try:
        if loja == "amazon" and _AMAZON_SESSION is not None:
            if not _AMAZON_SESSION_AQUECIDA:
                try:
                    _AMAZON_SESSION.get(
                        "https://www.amazon.com.br/", headers=_headers_desktop(), timeout=10
                    )
                    _AMAZON_SESSION_AQUECIDA = True
                except Exception:
                    pass
            r = _AMAZON_SESSION.get(
                url, headers=_headers_desktop(), timeout=15, allow_redirects=True
            )
            if r.status_code == 503:
                time.sleep(2.5)
                r = _AMAZON_SESSION.get(
                    url, headers=_headers_desktop(), timeout=15, allow_redirects=True
                )
        else:
            r = requests.get(
                url, headers=_headers_desktop(), timeout=15, allow_redirects=True
            )

        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                return None, f"direto_{bloq}"
            return r.text, "ok"
        return None, f"direto_http_{r.status_code}"
    except Exception as exc:
        return None, f"direto_exc:{_mascarar_segredos(exc)[:45]}"


def baixar_html_inteligente(url, loja="", permitir_browser_js=False):
    trilha = []
    if loja == "amazon":
        html_ok, mot = _chamar_direto(url, loja)
        if html_ok:
            return html_ok, "direto"
        trilha.append(mot)

    cadeia = (
        ("scrapingant", lambda: _chamar_scrapingant(url, loja, use_browser=False)),
        ("zenrows", lambda: _chamar_zenrows(url, loja)),
        ("scrapedo", lambda: _chamar_scrapedo(url, loja)),
        ("scraperapi", lambda: _chamar_scraperapi(url, loja)),
    )
    for nome, fn in cadeia:
        html_ok, mot = fn()
        if html_ok:
            return html_ok, nome
        if mot != "indisponivel":
            trilha.append(mot)

    if loja != "amazon":
        html_ok, mot = _chamar_direto(url, loja)
        if html_ok:
            return html_ok, "direto"
        trilha.append(mot)

    if (
        permitir_browser_js
        and loja != "amazon"
        and SCRAPINGANT_API_KEY
        and not _proxy_em_cooldown("scrapingant")
    ):
        html_ok, mot = _chamar_scrapingant(url, loja, use_browser=True)
        if html_ok:
            return html_ok, "scrapingant_js"
        trilha.append(mot)

    return None, " | ".join(trilha) if trilha else "sem_fonte"


# ==============================================================================
# SCRAPERS DAS LOJAS (PARSERS ROBUSTOS + FALLBACK JSON-LD MECANICO)
# ==============================================================================
def _link_afiliado_ml(url_bruta):
    if not url_bruta:
        return ""
    base = url_bruta.split("#")[0].split("?")[0]
    if not MELI_AFFILIATE:
        return base
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}{MELI_AFFILIATE}"


def _link_afiliado_magalu(url_bruta):
    if not url_bruta:
        return ""
    if "magazinevoce.com.br" in url_bruta:
        return url_bruta.split("?")[0]
    if MAGALU_LOJA and "magazineluiza.com.br" in url_bruta:
        return url_bruta.replace(
            "https://www.magazineluiza.com.br",
            f"https://www.magazinevoce.com.br/{MAGALU_LOJA}",
        ).split("?")[0]
    return url_bruta.split("?")[0]


def _link_afiliado_mecanico(url_bruta):
    if not url_bruta:
        return ""
    if not LOJA_MECANICO_ID:
        return url_bruta
    sep = "&" if "?" in url_bruta else "?"
    return f"{url_bruta}{sep}utm_source=afiliado&utm_campaign={urllib.parse.quote(LOJA_MECANICO_ID)}"


def _parse_amazon_html(html_txt, via):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    for card in soup.select('div[data-component-type="s-search-result"]'):
        asin = (card.get("data-asin") or "").strip()
        if not asin:
            continue
        classes = " ".join(card.get("class") or []).lower()
        if "adholder" in classes:
            continue
        h2 = card.select_one("h2")
        titulo = h2.get_text(" ", strip=True) if h2 else ""
        if not titulo:
            continue
        sp_preco = card.select_one("span.a-price span.a-offscreen")
        preco = limpar_preco(sp_preco.get_text(" ", strip=True) if sp_preco else "")
        if preco <= 0:
            continue
        sp_ant = card.select_one("span.a-price.a-text-price span.a-offscreen")
        preco_ant = limpar_preco(sp_ant.get_text(" ", strip=True) if sp_ant else "")
        desc_pct = int(round(((preco_ant - preco) / preco_ant) * 100)) if preco_ant > preco else 0
        img_el = card.select_one("img.s-image")
        img = img_el.get("src", "") if img_el else ""
        link = f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_TAG}"
        itens.append(
            {
                "id": f"amz_{asin}",
                "loja": "Amazon",
                "titulo": titulo[:140],
                "preco": preco,
                "preco_antigo": preco_ant,
                "desconto_pct": desc_pct,
                "link": link,
                "imagem": _extrair_imagem_valida(img),
                "beneficios": extrair_beneficios_texto(card.get_text(" ", strip=True)),
                "via": via,
            }
        )
        if len(itens) >= 12:
            break
    return itens


def buscar_amazon(termo):
    q = urllib.parse.quote_plus(termo)
    url = f"https://www.amazon.com.br/s?k={q}"
    html_txt, via = baixar_html_inteligente(url, loja="amazon", permitir_browser_js=False)
    if not html_txt:
        return [], via
    return _parse_amazon_html(html_txt, via), via


def _parse_ml_html(html_txt, via):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    cards = soup.select("div.poly-card, li.ui-search-layout__item")
    for idx, card in enumerate(cards):
        a_tit = card.select_one("a.poly-component__title, a.ui-search-link, h2 a, h3 a")
        if not a_tit:
            continue
        titulo = a_tit.get_text(" ", strip=True)
        href = a_tit.get("href", "")
        if not titulo or not href or "click1.mercadolivre" in href:
            continue
        preco_box = card.select_one(
            "div.poly-price__current span.andes-money-amount, "
            "div.ui-search-price__second-line span.andes-money-amount"
        )
        if not preco_box:
            preco_box = card.select_one("span.andes-money-amount")
        preco = 0.0
        if preco_box:
            frac = preco_box.select_one("span.andes-money-amount__fraction")
            cents = preco_box.select_one("span.andes-money-amount__cents")
            txt_p = (frac.get_text(strip=True) if frac else "") + (
                "," + cents.get_text(strip=True) if cents else ""
            )
            preco = limpar_preco(txt_p)
        if preco <= 0:
            continue
        ant_box = card.select_one("s.andes-money-amount")
        preco_ant = limpar_preco(ant_box.get_text(" ", strip=True) if ant_box else "")
        desc_pct = int(round(((preco_ant - preco) / preco_ant) * 100)) if preco_ant > preco else 0
        img_el = card.select_one("img")
        img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
        mlb = re.search(r"(MLB-?\d+)", href)
        chave_id = f"ml_{mlb.group(1).replace('-', '')}" if mlb else f"ml_{idx}_{hash(href) & 0xFFFF}"
        itens.append(
            {
                "id": chave_id,
                "loja": "Mercado Livre",
                "titulo": titulo[:140],
                "preco": preco,
                "preco_antigo": preco_ant,
                "desconto_pct": desc_pct,
                "link": _link_afiliado_ml(href),
                "imagem": _extrair_imagem_valida(img),
                "beneficios": extrair_beneficios_texto(card.get_text(" ", strip=True)),
                "via": via,
            }
        )
        if len(itens) >= 12:
            break
    return itens


def buscar_mercadolivre(termo):
    q = urllib.parse.quote(termo.strip().replace(" ", "-"))
    url = f"https://lista.mercadolivre.com.br/{q}"
    html_txt, via = baixar_html_inteligente(url, loja="mercadolivre", permitir_browser_js=True)
    if not html_txt:
        return [], via
    itens = _parse_ml_html(html_txt, via)
    if not itens and via != "scrapingant_js" and SCRAPINGANT_API_KEY and not _proxy_em_cooldown("scrapingant"):
        html_js, via_js = _chamar_scrapingant(url, loja="mercadolivre", use_browser=True)
        if html_js:
            itens = _parse_ml_html(html_js, "scrapingant_js")
            if itens:
                return itens, "scrapingant_js"
        return [], f"{via} -> 0_itens ({via_js})"
    return itens, via


def _parse_magalu_html(html_txt, via):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    next_tag = soup.select_one("script#__NEXT_DATA__")
    if next_tag and next_tag.string:
        try:
            ndata = json.loads(next_tag.string)
            pilha = [ndata]
            while pilha and len(itens) < 12:
                atual = pilha.pop()
                if isinstance(atual, dict):
                    if "title" in atual and "price" in atual and ("url" in atual or "path" in atual):
                        tit = str(atual.get("title", "")).strip()
                        p_info = atual.get("price") or {}
                        preco = 0.0
                        preco_ant = 0.0
                        if isinstance(p_info, dict):
                            preco = limpar_preco(str(p_info.get("bestPrice") or p_info.get("price") or ""))
                            preco_ant = limpar_preco(str(p_info.get("listPrice") or ""))
                        else:
                            preco = limpar_preco(str(p_info))
                        rel = str(atual.get("url") or atual.get("path") or "")
                        if tit and preco > 0 and rel:
                            if rel.startswith("/"):
                                base = (
                                    f"https://www.magazinevoce.com.br/{MAGALU_LOJA}"
                                    if MAGALU_LOJA
                                    else "https://www.magazineluiza.com.br"
                                )
                                rel = base + rel
                            desc = int(round(((preco_ant - preco) / preco_ant) * 100)) if preco_ant > preco else 0
                            img = str(atual.get("image") or "")
                            itens.append(
                                {
                                    "id": f"mag_{atual.get('id', hash(tit) & 0xFFFF)}",
                                    "loja": "Magalu",
                                    "titulo": tit[:140],
                                    "preco": preco,
                                    "preco_antigo": preco_ant,
                                    "desconto_pct": desc,
                                    "link": _link_afiliado_magalu(rel),
                                    "imagem": _extrair_imagem_valida(img),
                                    "beneficios": [],
                                    "via": via,
                                }
                            )
                    else:
                        pilha.extend(atual.values())
                elif isinstance(atual, list):
                    pilha.extend(atual)
        except Exception:
            pass

    if not itens:
        for idx, card in enumerate(soup.select('a[data-testid="product-card-container"], li a[href*="/p/"]')):
            href = card.get("href", "")
            h_tit = card.select_one('[data-testid="product-title"], h2, h3')
            titulo = h_tit.get_text(" ", strip=True) if h_tit else ""
            p_el = card.select_one('[data-testid="price-value"], [data-testid="price-default"]')
            preco = limpar_preco(p_el.get_text(" ", strip=True) if p_el else card.get_text(" ", strip=True))
            if not titulo or preco <= 0 or not href:
                continue
            if href.startswith("/"):
                base = (
                    f"https://www.magazinevoce.com.br/{MAGALU_LOJA}"
                    if MAGALU_LOJA
                    else "https://www.magazineluiza.com.br"
                )
                href = base + href
            img_el = card.select_one("img")
            img = img_el.get("src", "") if img_el else ""
            itens.append(
                {
                    "id": f"mag_{idx}_{hash(href) & 0xFFFF}",
                    "loja": "Magalu",
                    "titulo": titulo[:140],
                    "preco": preco,
                    "preco_antigo": 0.0,
                    "desconto_pct": 0,
                    "link": _link_afiliado_magalu(href),
                    "imagem": _extrair_imagem_valida(img),
                    "beneficios": extrair_beneficios_texto(card.get_text(" ", strip=True)),
                    "via": via,
                }
            )
            if len(itens) >= 12:
                break
    return itens


def buscar_magalu(termo):
    q = urllib.parse.quote(termo.strip())
    if MAGALU_LOJA:
        url = f"https://www.magazinevoce.com.br/{MAGALU_LOJA}/busca/{q}/"
    else:
        url = f"https://www.magazineluiza.com.br/busca/{q}/"
    html_txt, via = baixar_html_inteligente(url, loja="magalu", permitir_browser_js=True)
    if not html_txt:
        return [], via
    itens = _parse_magalu_html(html_txt, via)
    if not itens and via != "scrapingant_js" and SCRAPINGANT_API_KEY and not _proxy_em_cooldown("scrapingant"):
        html_js, via_js = _chamar_scrapingant(url, loja="magalu", use_browser=True)
        if html_js:
            itens = _parse_magalu_html(html_js, "scrapingant_js")
            if itens:
                return itens, "scrapingant_js"
        return [], f"{via} -> 0_itens ({via_js})"
    return itens, via


def _parse_mecanico_html(html_txt, via):
    soup = BeautifulSoup(html_txt, "html.parser")
    itens = []
    # 1) Seletores classicos
    for idx, card in enumerate(soup.select(".product-card, .product-item, li.item, div[data-product-id]")):
        a_tit = card.select_one("a[title], h2 a, h3 a, .product-name a")
        if not a_tit:
            continue
        titulo = (a_tit.get("title") or a_tit.get_text(" ", strip=True)).strip()
        href = a_tit.get("href", "").strip()
        if href.startswith("/"):
            href = "https://www.lojadomecanico.com.br" + href
        p_el = card.select_one(".price, .special-price, .product-price")
        preco = limpar_preco(p_el.get_text(" ", strip=True) if p_el else "")
        if not titulo or preco <= 0 or not href:
            continue
        img_el = card.select_one("img")
        img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
        itens.append(
            {
                "id": f"mec_{idx}_{hash(href) & 0xFFFF}",
                "loja": "Loja do Mecânico",
                "titulo": titulo[:140],
                "preco": preco,
                "preco_antigo": 0.0,
                "desconto_pct": 0,
                "link": _link_afiliado_mecanico(href),
                "imagem": _extrair_imagem_valida(img),
                "beneficios": extrair_beneficios_texto(card.get_text(" ", strip=True)),
                "via": via,
            }
        )
        if len(itens) >= 10:
            return itens

    # 2) Fallback JSON-LD (ItemList / Product)
    for sc in soup.select('script[type="application/ld+json"]'):
        raw = sc.string or ""
        if not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except Exception:
            continue
        pilha = [data]
        while pilha and len(itens) < 10:
            obj = pilha.pop(0)
            if isinstance(obj, list):
                pilha.extend(obj)
            elif isinstance(obj, dict):
                if obj.get("@type") == "Product" and obj.get("name"):
                    offers = obj.get("offers") or {}
                    if isinstance(offers, list) and offers:
                        offers = offers[0]
                    preco = limpar_preco(str(offers.get("price") or ""))
                    href = str(obj.get("url") or offers.get("url") or "").strip()
                    img = obj.get("image") or ""
                    if isinstance(img, list):
                        img = img[0] if img else ""
                    if preco > 0 and href:
                        itens.append(
                            {
                                "id": f"mec_ld_{hash(href) & 0xFFFF}",
                                "loja": "Loja do Mecânico",
                                "titulo": str(obj["name"])[:140],
                                "preco": preco,
                                "preco_antigo": 0.0,
                                "desconto_pct": 0,
                                "link": _link_afiliado_mecanico(href),
                                "imagem": _extrair_imagem_valida(str(img)),
                                "beneficios": [],
                                "via": via,
                            }
                        )
                else:
                    for k in ("itemListElement", "item", "@graph", "mainEntity"):
                        if k in obj:
                            pilha.append(obj[k])

    # 3) Fallback links /produto/
    if not itens:
        vistos = set()
        for idx, a in enumerate(soup.select('a[href*="/produto/"]')):
            href = (a.get("href") or "").strip()
            if not href or href in vistos:
                continue
            if href.startswith("/"):
                href = "https://www.lojadomecanico.com.br" + href
            pai = a.parent
            txt_bloco = pai.get_text(" ", strip=True) if pai else a.get_text(" ", strip=True)
            preco_m = re.search(r"R\$\s*[\d.,]+", txt_bloco)
            preco = limpar_preco(preco_m.group(0)) if preco_m else 0.0
            titulo = (a.get("title") or a.get_text(" ", strip=True)).strip()
            if len(titulo) < 8 or preco <= 0:
                continue
            vistos.add(href)
            img_el = pai.select_one("img") if pai else None
            img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
            itens.append(
                {
                    "id": f"mec_fb_{idx}_{hash(href) & 0xFFFF}",
                    "loja": "Loja do Mecânico",
                    "titulo": titulo[:140],
                    "preco": preco,
                    "preco_antigo": 0.0,
                    "desconto_pct": 0,
                    "link": _link_afiliado_mecanico(href),
                    "imagem": _extrair_imagem_valida(img),
                    "beneficios": extrair_beneficios_texto(txt_bloco),
                    "via": via,
                }
            )
            if len(itens) >= 10:
                break
    return itens


def buscar_loja_mecanico(termo):
    q = urllib.parse.quote_plus(termo)
    url = f"https://www.lojadomecanico.com.br/busca?q={q}"
    html_txt, via = baixar_html_inteligente(url, loja="mecanico", permitir_browser_js=True)
    if not html_txt:
        return [], via
    itens = _parse_mecanico_html(html_txt, via)
    if not itens and via != "scrapingant_js" and SCRAPINGANT_API_KEY and not _proxy_em_cooldown("scrapingant"):
        html_js, via_js = _chamar_scrapingant(url, loja="mecanico", use_browser=True)
        if html_js:
            itens = _parse_mecanico_html(html_js, "scrapingant_js")
            if itens:
                return itens, "scrapingant_js"
        return [], f"{via} -> 0_itens ({via_js})"
    return itens, via


# ==============================================================================
# COBERTURA IA (GEMINI TEXTO + TRANSCRICAO AUDIO MULTIMODAL)
# ==============================================================================
def chamar_gemini(prompt_txt, max_tokens=260, temperature=0.5):
    if not GEMINI_API_KEY:
        return None
    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return None
    modelos = ["gemini-4-hydrogen", "gemini-3.5-flash-lite"]
    for mod in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"
        body = {
            "contents": [{"parts": [{"text": prompt_txt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        try:
            r = requests.post(url, json=body, timeout=22)
            if r.status_code == 200:
                data = r.json()
                cands = data.get("candidates") or []
                if cands:
                    partes = cands[0].get("content", {}).get("parts", [])
                    txt = "".join(p.get("text", "") for p in partes).strip()
                    if txt:
                        return txt
            elif r.status_code == 429:
                with STATE_LOCK:
                    ESTADO["gemini_cooldown_until"] = time.time() + 900
                registrar_ultimo_erro(f"Gemini ({mod}) HTTP 429 - cooldown 15m")
                continue
            else:
                registrar_ultimo_erro(f"Gemini ({mod}) HTTP {r.status_code}")
        except Exception as exc:
            registrar_ultimo_erro(f"Gemini ({mod}) {_mascarar_segredos(exc)[:100]}")
    return None


def transcrever_audio_gemini(mp3_path, duracao_s):
    """Envia MP3 leve (32 kbps mono) ao Gemini para legendas sincronizadas (0 MB Whisper)."""
    if not GEMINI_API_KEY or not os.path.exists(mp3_path):
        return []
    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return []
    try:
        with open(mp3_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
    except Exception:
        return []
    prompt = (
        f"Transcreva este audio em Portugues-BR (duracao total {duracao_s:.1f}s) "
        "em blocos curtos de legenda (max 6 palavras por bloco). "
        "Responda SOMENTE JSON valido no formato: "
        '[{"start":0.0,"end":2.1,"text":"frase curta"}]. '
        "Sem markdown, sem explicacoes."
    )
    modelos = ["gemini-4-hydrogen", "gemini-3.5-flash-lite"]
    for mod in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "audio/mpeg", "data": b64}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1200},
        }
        try:
            r = requests.post(url, json=body, timeout=45)
            if r.status_code == 200:
                cands = r.json().get("candidates") or []
                if not cands:
                    continue
                txt = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", [])).strip()
                txt = re.sub(r"^```(?:json)?|```$", "", txt, flags=re.IGNORECASE | re.MULTILINE).strip()
                m = re.search(r"\[.*\]", txt, flags=re.DOTALL)
                if not m:
                    continue
                arr = json.loads(m.group(0))
                limpos = []
                for it in arr:
                    if not isinstance(it, dict):
                        continue
                    s = max(0.0, float(it.get("start", 0.0)))
                    e = min(duracao_s, float(it.get("end", s + 1.5)))
                    tx = re.sub(r"\s+", " ", str(it.get("text", ""))).strip()
                    if tx and e > s:
                        limpos.append({"start": round(s, 2), "end": round(e, 2), "text": tx[:64]})
                if limpos:
                    return limpos
            elif r.status_code == 429:
                with STATE_LOCK:
                    ESTADO["gemini_cooldown_until"] = time.time() + 900
                continue
        except Exception as exc:
            registrar_ultimo_erro(f"Gemini audio ({mod}): {_mascarar_segredos(exc)[:90]}")
    return []


def gerar_copy_oferta(oferta, selo_preco=None):
    beneficios_str = " | ".join(oferta.get("beneficios") or []) or "nenhum sinal extra capturado"
    desc = oferta.get("desconto_pct", 0)
    prompt = (
        "Escreva uma legenda curta em Portugues-BR sem formatacao markdown para canal de ofertas (max 4 linhas).\n"
        "REGRAS DURAS: NUNCA invente frete gratis, cupom, garantia ou menor preco.\n"
        "Inclua 1 linha 'Para quem serve:' e 1 linha 'Por que compensa:'.\n"
        f"Produto: {oferta['titulo']}\n"
        f"Loja: {oferta['loja']}\n"
        f"Preco: {formatar_brl(oferta['preco'])}\n"
        f"Desconto real visivel: {desc}%\n"
        f"Beneficios reais detectados: {beneficios_str}\n"
    )
    ia_txt = chamar_gemini(prompt)

    cabecalho = f"🔥 <b>{_esc(oferta['titulo'])}</b>\n"
    linha_preco = f"💰 <b>{_esc(formatar_brl(oferta['preco']))}</b>"
    if oferta.get("preco_antigo", 0) > oferta["preco"] and desc > 0:
        linha_preco += f"  <s>de {_esc(formatar_brl(oferta['preco_antigo']))}</s> · <b>-{desc}% OFF</b>"
    linha_preco += f"\n🏪 Loja: <b>{_esc(oferta['loja'])}</b>\n"

    bloco_selo = f"{_esc(selo_preco)}\n" if selo_preco else ""
    bloco_benef = ""
    if oferta.get("beneficios"):
        bloco_benef = "✅ " + _esc(" · ".join(oferta["beneficios"])) + "\n"

    if ia_txt and len(ia_txt) >= 25:
        corpo = _esc(ia_txt.strip()) + "\n"
    else:
        corpo = (
            "🎯 <b>Para quem serve:</b> quem busca item prático e bem avaliado sem pagar caro.\n"
            "📌 <b>Por que compensa:</b> preço conferido agora na loja oficial com rastreio direto.\n"
        )

    rodape = (
        f"\n{bloco_selo}{bloco_benef}"
        f"🔗 {_esc(oferta['link'])}\n\n"
        f"ℹ️ <i>{_esc(AVISO_CONAR)}</i>"
    )
    return f"{cabecalho}{linha_preco}\n{corpo}{rodape}".strip()


# ==============================================================================
# ROTEIRO PERSUASIVO ACHADOS MAGNUM (ZERO INVENCAO + CONAR)
# ==============================================================================
def _contem_alegacao_inventada(texto, oferta):
    low = texto.lower()
    benefs = " ".join(oferta.get("beneficios") or []).lower()
    regras = [
        ("frete grátis", "frete grátis" in benefs or "frete gratis" in benefs),
        ("frete gratis", "frete grátis" in benefs or "frete gratis" in benefs),
        ("cupom", False),
        ("últimas unidades", False),
        ("ultimas unidades", False),
        ("só hoje", False),
        ("so hoje", False),
        ("estoque acabando", False),
        ("menor preço histórico", False),
        ("menor preco historico", False),
    ]
    for termo, permitido in regras:
        if termo in low and not permitido:
            return True
    return False


def gerar_roteiro_achados(oferta):
    titulo_curto = re.sub(r"\s+", " ", str(oferta.get("titulo", "Produto em oferta"))).strip()[:62]
    preco_fmt = formatar_brl(float(oferta.get("preco", 0)))
    loja = str(oferta.get("loja", "Loja Oficial")).strip()
    desc = int(oferta.get("desconto_pct", 0) or 0)
    beneficios = list(oferta.get("beneficios") or [])
    benef_txt = ", ".join(beneficios[:2]) if beneficios else ""

    angulo = random.choice(["economia", "praticidade", "direto"])
    if angulo == "economia":
        gancho = f"Para tudo antes de pagar mais caro em {titulo_curto}!"
    elif angulo == "praticidade":
        gancho = f"Se você precisa de {titulo_curto}, olha esse achado real."
    else:
        gancho = f"Conferido agora na {loja}: olha o preço desse item!"

    bloco_desc = f"Com {desc} por cento de desconto visível no anúncio, " if desc >= 5 else ""
    bloco_ben = f"Destaque real: {benef_txt}. " if benef_txt else ""
    base_narra = (
        f"{gancho} "
        f"Hoje está saindo por {preco_fmt} na {loja}. "
        f"{bloco_desc}{bloco_ben}"
        "O link oficial está no perfil do canal e no Telegram Achados Magnum. "
        "Publicidade: link de afiliado."
    )

    if GEMINI_API_KEY:
        prompt = (
            "Reescreva em Portugues-BR falado natural (35 a 50 palavras, sem emojis, sem asteriscos) "
            "um roteiro de video curto de oferta (YouTube Shorts).\n"
            "REGRAS OBRIGATORIAS: NUNCA invente frete gratis, cupom, estoque acabando, 'so hoje' ou menor preco historico.\n"
            "Comece com um gancho forte nos 2 primeiros segundos, cite o preco exato e a loja, "
            "termine mandando clicar no link do perfil do canal ou Telegram Achados Magnum, incluindo 'publicidade'.\n"
            f"Produto: {titulo_curto}\nPreco: {preco_fmt}\nLoja: {loja}\n"
            f"Desconto visivel real: {desc}%\nBeneficios reais: {benef_txt or 'nenhum'}"
        )
        cand = chamar_gemini(prompt, max_tokens=160, temperature=0.6)
        if cand:
            limpo = re.sub(r"[*_#`]+", "", cand).strip()
            if 18 <= len(limpo.split()) <= 75 and not _contem_alegacao_inventada(limpo, oferta):
                if "publicidade" not in limpo.lower():
                    limpo += " Publicidade."
                base_narra = limpo

    titulo_yt = f"{titulo_curto[:65]} por {preco_fmt} #shorts #publicidade"[:98]
    desc_yt = (
        f"{titulo_curto}\n"
        f"Preço conferido na publicação: {preco_fmt} ({loja}).\n"
        "Os preços podem variar após a postagem.\n\n"
        f"🔗 Link do produto no perfil do canal e em: {CANAL_TELEGRAM_URL}\n"
        f"📲 WhatsApp: {CANAL_WHATSAPP_URL}\n\n"
        f"{AVISO_CONAR}\n#achadosmagnum #ofertas #shorts #publicidade"
    )
    return {
        "angulo": angulo,
        "narracao": base_narra,
        "titulo_curto": titulo_curto,
        "preco_fmt": preco_fmt,
        "loja": loja,
        "desc_pct": desc,
        "benef_txt": benef_txt,
        "titulo_yt": titulo_yt,
        "desc_yt": desc_yt,
    }


# ==============================================================================
# YOUTUBE DATA API v3 — OAUTH 2.0 RESUMABLE UPLOAD (2 CANAIS SEPARADOS)
# ==============================================================================
def _yt_obter_access_token(refresh_token):
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and refresh_token):
        return None, "OAuth incompleto (falta CLIENT_ID, CLIENT_SECRET ou REFRESH_TOKEN)"
    try:
        r = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": YT_CLIENT_ID,
                "client_secret": YT_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            timeout=20,
        )
        if r.status_code == 200:
            tok = r.json().get("access_token")
            if tok:
                return tok, "ok"
        return None, f"OAuth HTTP {r.status_code}: {_resumir_erro_api(r.text, 90)}"
    except Exception as exc:
        return None, _mascarar_segredos(exc)


def youtube_upload_resumable(video_path, titulo, descricao, tags, privacy, refresh_token):
    if not os.path.exists(video_path):
        return False, "arquivo MP4 ausente"
    token, mot = _yt_obter_access_token(refresh_token)
    if not token:
        return False, mot

    file_size = os.path.getsize(video_path)
    meta = {
        "snippet": {
            "title": str(titulo)[:99],
            "description": str(descricao)[:4900],
            "tags": list(tags or [])[:15],
            "categoryId": "22",
            "defaultLanguage": "pt-BR",
        },
        "status": {
            "privacyStatus": privacy if privacy in ("public", "unlisted", "private") else "unlisted",
            "selfDeclaredMadeForKids": False,
        },
    }
    try:
        init_r = requests.post(
            "https://www.googleapis.com/upload/youtube/v3/videos",
            params={"uploadType": "resumable", "part": "snippet,status"},
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(file_size),
                "X-Upload-Content-Type": "video/mp4",
            },
            data=json.dumps(meta, ensure_ascii=False).encode("utf-8"),
            timeout=30,
        )
        if init_r.status_code not in (200, 201):
            return False, f"init HTTP {init_r.status_code}: {_resumir_erro_api(init_r.text, 100)}"
        upload_url = init_r.headers.get("Location")
        if not upload_url:
            return False, "Location ausente no init resumable"

        with open(video_path, "rb") as f:
            put_r = requests.put(
                upload_url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "video/mp4",
                    "Content-Length": str(file_size),
                },
                data=f,
                timeout=180,
            )
        if put_r.status_code in (200, 201):
            vid = put_r.json().get("id", "")
            return True, f"https://youtube.com/shorts/{vid}" if vid else "enviado"
        return False, f"upload HTTP {put_r.status_code}: {_resumir_erro_api(put_r.text, 100)}"
    except Exception as exc:
        return False, _mascarar_segredos(exc)


# ==============================================================================
# PUBLICACAO FACEBOOK PAGE + TIKTOK INBOX (FASE 2 — JA INTEGRADOS)
# ==============================================================================
def publicar_facebook_estoico(video_path, titulo, descricao):
    if not (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN):
        return False, "nao_configurado"
    url = f"https://graph.facebook.com/v21.0/{FB_ESTOICO_PAGE_ID}/videos"
    try:
        with open(video_path, "rb") as f:
            r = requests.post(
                url,
                data={
                    "access_token": FB_ESTOICO_PAGE_TOKEN,
                    "title": str(titulo)[:90],
                    "description": str(descricao)[:2000],
                },
                files={"source": ("estoico.mp4", f, "video/mp4")},
                timeout=120,
            )
        if r.status_code in (200, 201):
            vid = r.json().get("id", "")
            return True, f"FB video id={vid}"
        return False, f"FB HTTP {r.status_code}: {_resumir_erro_api(r.text, 90)}"
    except Exception as exc:
        return False, _mascarar_segredos(exc)


def _tiktok_obter_access_token():
    if not (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN):
        return None, "nao_configurado"
    try:
        r = requests.post(
            "https://open.tiktokapis.com/v2/oauth/token/",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": TIKTOK_CLIENT_KEY,
                "client_secret": TIKTOK_CLIENT_SECRET,
                "grant_type": "refresh_token",
                "refresh_token": TIKTOK_REFRESH_TOKEN,
            },
            timeout=20,
        )
        if r.status_code == 200:
            tok = r.json().get("access_token")
            if tok:
                return tok, "ok"
        return None, f"TT OAuth HTTP {r.status_code}: {_resumir_erro_api(r.text, 80)}"
    except Exception as exc:
        return None, _mascarar_segredos(exc)


def publicar_tiktok_inbox(video_path):
    tok, mot = _tiktok_obter_access_token()
    if not tok:
        return False, mot
    try:
        size = os.path.getsize(video_path)
        init_r = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json={
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": size,
                    "chunk_size": size,
                    "total_chunk_count": 1,
                }
            },
            timeout=25,
        )
        if init_r.status_code not in (200, 201):
            return False, f"TT init HTTP {init_r.status_code}: {_resumir_erro_api(init_r.text, 80)}"
        data = init_r.json().get("data") or {}
        up_url = data.get("upload_url")
        if not up_url:
            return False, "TT upload_url ausente"
        with open(video_path, "rb") as f:
            put_r = requests.put(
                up_url,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Range": f"bytes 0-{size - 1}/{size}",
                    "Content-Length": str(size),
                },
                data=f,
                timeout=120,
            )
        if put_r.status_code in (200, 201):
            return True, "enviado aos Rascunhos (Inbox) do TikTok"
        return False, f"TT PUT HTTP {put_r.status_code}"
    except Exception as exc:
        return False, _mascarar_segredos(exc)


# ==============================================================================
# UTILITARIOS PILLOW (FONTES SEGURAS + QUEBRA DE LINHA)
# ==============================================================================
def _carregar_fonte(tamanho, negrito=True):
    if ImageFont is None:
        return None
    candidatos = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if negrito
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidatos:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, tamanho)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=tamanho)
    except Exception:
        return ImageFont.load_default()


def _quebrar_linhas(texto, max_chars=22, max_linhas=2):
    palavras = str(texto or "").split()
    linhas = []
    atual = ""
    for p in palavras:
        cand = (atual + " " + p).strip()
        if len(cand) <= max_chars:
            atual = cand
        else:
            if atual:
                linhas.append(atual)
            atual = p
            if len(linhas) >= max_linhas:
                break
    if atual and len(linhas) < max_linhas:
        linhas.append(atual)
    return linhas


# ==============================================================================
# CANAL 1: GERADOR DE SHORT AUTOMATICO — ACHADOS MAGNUM
# ==============================================================================
async def _edge_tts_gerar_async(texto, mp3_path, voice):
    comm = edge_tts.Communicate(texto, voice=voice, rate=TTS_RATE)
    palavras = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                t_ini = float(chunk.get("offset", 0)) / 10_000_000.0
                dur = float(chunk.get("duration", 0)) / 10_000_000.0
                txt = str(chunk.get("text", "")).strip()
                if txt:
                    palavras.append({"text": txt, "start": t_ini, "end": t_ini + max(0.08, dur)})
    return palavras


def _gerar_narracao_edge_tts(texto, mp3_path):
    if edge_tts is None:
        return [], 0.0, "edge-tts ausente"
    erros = []
    for voice in (TTS_VOICE_PRINCIPAL, TTS_VOICE_FALLBACK):
        try:
            palavras = asyncio.run(_edge_tts_gerar_async(texto, mp3_path, voice))
            if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 500:
                dur = _obter_duracao_midia(mp3_path)
                if dur <= 0.5:
                    dur = max(6.0, len(texto.split()) / 2.6)
                if not palavras:
                    tokens = texto.split()
                    passo = dur / max(1, len(tokens))
                    palavras = [
                        {"text": w, "start": i * passo, "end": (i + 1) * passo}
                        for i, w in enumerate(tokens)
                    ]
                return palavras, dur, "ok"
        except Exception as exc:
            erros.append(f"{voice}:{_mascarar_segredos(exc)[:50]}")
    return [], 0.0, " | ".join(erros)


def _obter_duracao_midia(caminho):
    ffmpeg = _obter_ffmpeg_exe()
    if not ffmpeg or not os.path.exists(caminho):
        return 0.0
    try:
        r = subprocess.run(
            [ffmpeg, "-i", caminho],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            timeout=20,
        )
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr or "")
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def _agrupar_legendas_curtas(palavras, max_palavras=4):
    blocos = []
    for i in range(0, len(palavras), max_palavras):
        fatia = palavras[i : i + max_palavras]
        if not fatia:
            continue
        blocos.append(
            {
                "start": float(fatia[0]["start"]),
                "end": float(fatia[-1]["end"]) + 0.12,
                "words": fatia,
            }
        )
    return blocos


def _baixar_foto_produto(imagem_url, destino):
    img_u = _extrair_imagem_valida(imagem_url)
    if not img_u:
        return None
    try:
        r = requests.get(img_u, headers=_headers_desktop(), timeout=15)
        if r.status_code == 200 and len(r.content) > 1000:
            with open(destino, "wb") as f:
                f.write(r.content)
            return Image.open(destino).convert("RGB")
    except Exception:
        pass
    return None


def _criar_imagem_base_produto(foto_pil, titulo_curto):
    w, h = 760, 760
    tela = Image.new("RGB", (w, h), (22, 24, 30))
    if foto_pil is not None:
        copia = ImageOps.contain(foto_pil, (w - 60, h - 60))
        tela = Image.new("RGB", (w, h), (255, 255, 255))
        px = (w - copia.width) // 2
        py = (h - copia.height) // 2
        tela.paste(copia, (px, py))
    else:
        draw = ImageDraw.Draw(tela)
        draw.rectangle([28, 28, w - 28, h - 28], outline=(245, 197, 66), width=8)
        fnt = _carregar_fonte(42, negrito=True)
        linhas = _quebrar_linhas(titulo_curto, max_chars=18, max_linhas=3)
        y = 260
        for ln in linhas:
            bbox = draw.textbbox((0, 0), ln, font=fnt)
            tw = bbox[2] - bbox[0]
            draw.text(((w - tw) // 2, y), ln, font=fnt, fill=(245, 197, 66))
            y += 62
    return tela


def gerar_short_achados(oferta):
    """Gera MP4 vertical 540x960 15fps com voz, zoom/pan, flash cuts e legendas."""
    deps = _status_deps_achados()
    if deps != "ok":
        return None, None, f"{deps} ({_resumo_erros_deps()})"

    with _MEDIA_LOCK:
        job_id = uuid.uuid4().hex[:8]
        pasta = os.path.join(DIR_MEDIA_TMP, f"ach_{job_id}")
        os.makedirs(pasta, exist_ok=True)
        mp3_path = os.path.join(pasta, "voz.mp3")
        img_path = os.path.join(pasta, "prod.jpg")
        mp4_path = os.path.join(pasta, "short.mp4")

        try:
            roteiro = gerar_roteiro_achados(oferta)
            palavras, dur, mot_tts = _gerar_narracao_edge_tts(roteiro["narracao"], mp3_path)
            if mot_tts != "ok":
                return None, roteiro, f"tts:{mot_tts}"

            foto = _baixar_foto_produto(oferta.get("imagem", ""), img_path)
            base_prod = _criar_imagem_base_produto(foto, roteiro["titulo_curto"])
            blocos = _agrupar_legendas_curtas(palavras, max_palavras=4)
            ffmpeg = _obter_ffmpeg_exe()
            total_frames = max(int(dur * VIDEO_FPS), VIDEO_FPS * 4)
            cenas = 5
            frames_por_cena = max(1, total_frames // cenas)

            fnt_pill = _carregar_fonte(18, negrito=True)
            fnt_loja = _carregar_fonte(20, negrito=True)
            fnt_preco = _carregar_fonte(46, negrito=True)
            fnt_tit = _carregar_fonte(22, negrito=True)
            fnt_leg = _carregar_fonte(28, negrito=True)

            cmd = [
                ffmpeg,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-vcodec",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{VIDEO_W}x{VIDEO_H}",
                "-r",
                str(VIDEO_FPS),
                "-i",
                "-",
                "-i",
                mp3_path,
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "28",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "1",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-shortest",
                "-movflags",
                "+faststart",
                mp4_path,
            ]
            proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
            )
            bw, bh = base_prod.size
            try:
                for idx in range(total_frames):
                    t = idx / float(VIDEO_FPS)
                    cena = min(cenas - 1, idx // frames_por_cena)
                    local_p = (idx % frames_por_cena) / float(max(1, frames_por_cena - 1))

                    if cena % 2 == 0:
                        zoom = 1.0 + 0.14 * local_p
                        cx, cy = 0.5, 0.48 + 0.04 * local_p
                    else:
                        zoom = 1.16 - 0.12 * local_p
                        cx, cy = 0.46 + 0.08 * local_p, 0.5

                    cw = max(120, int(bw / zoom))
                    ch = max(120, int(bh / zoom))
                    x0 = max(0, min(bw - cw, int(bw * cx - cw / 2)))
                    y0 = max(0, min(bh - ch, int(bh * cy - ch / 2)))
                    recorte = base_prod.crop((x0, y0, x0 + cw, y0 + ch)).resize(
                        (476, 476), Image.Resampling.BILINEAR
                    )

                    frame = Image.new("RGB", (VIDEO_W, VIDEO_H), (15, 17, 22))
                    draw = ImageDraw.Draw(frame)

                    draw.rectangle([0, 0, VIDEO_W, 92], fill=(20, 22, 28))
                    draw.rounded_rectangle([18, 18, 180, 52], radius=14, fill=(245, 197, 66))
                    draw.text((34, 24), "#publicidade", font=fnt_pill, fill=(18, 18, 22))
                    loja_up = roteiro["loja"].upper()[:18]
                    draw.text((VIDEO_W - 210, 24), loja_up, font=fnt_loja, fill=(235, 238, 245))

                    draw.rounded_rectangle([24, 114, VIDEO_W - 24, 606], radius=22, fill=(255, 255, 255))
                    frame.paste(recorte, (32, 122))

                    if (idx % frames_por_cena) in (0, 1) and cena > 0:
                        draw.rectangle([24, 114, VIDEO_W - 24, 606], outline=(245, 197, 66), width=8)

                    draw.rounded_rectangle([24, 620, VIDEO_W - 24, 718], radius=18, fill=(28, 32, 42))
                    draw.text((40, 628), roteiro["preco_fmt"], font=fnt_preco, fill=(245, 197, 66))
                    if roteiro["desc_pct"] >= 5:
                        draw.rounded_rectangle([VIDEO_W - 150, 636, VIDEO_W - 38, 678], radius=12, fill=(214, 52, 52))
                        draw.text((VIDEO_W - 134, 646), f"-{roteiro['desc_pct']}% OFF", font=fnt_pill, fill=(255, 255, 255))
                    tit_ln = _quebrar_linhas(roteiro["titulo_curto"], max_chars=34, max_linhas=1)
                    if tit_ln:
                        draw.text((40, 686), tit_ln[0], font=fnt_tit, fill=(225, 230, 240))

                    bloco_ativo = None
                    for b in blocos:
                        if b["start"] <= t <= b["end"]:
                            bloco_ativo = b
                            break
                    if bloco_ativo:
                        ws = bloco_ativo["words"]
                        largura_total = 0
                        medidas = []
                        for w_obj in ws:
                            wt = w_obj["text"].upper()
                            bb = draw.textbbox((0, 0), wt, font=fnt_leg)
                            wl = bb[2] - bb[0]
                            medidas.append((w_obj, wt, wl))
                            largura_total += wl + 10
                        largura_total = max(0, largura_total - 10)
                        lx = max(20, (VIDEO_W - largura_total) // 2)
                        ly = 770
                        draw.rounded_rectangle(
                            [max(12, lx - 14), ly - 10, min(VIDEO_W - 12, lx + largura_total + 14), ly + 44],
                            radius=14,
                            fill=(10, 12, 16),
                        )
                        cur_x = lx
                        for w_obj, wt, wl in medidas:
                            ativo = w_obj["start"] <= t <= w_obj["end"] + 0.08
                            cor = (245, 197, 66) if ativo else (255, 255, 255)
                            draw.text((cur_x, ly), wt, font=fnt_leg, fill=cor)
                            cur_x += wl + 10

                    cta_txt = "Link no perfil · @achadosmagnum"
                    cb = draw.textbbox((0, 0), cta_txt, font=fnt_loja)
                    draw.text(((VIDEO_W - (cb[2] - cb[0])) // 2, 875), cta_txt, font=fnt_loja, fill=(210, 215, 225))
                    prog_w = int((VIDEO_W - 48) * min(1.0, (idx + 1) / float(total_frames)))
                    draw.rectangle([24, 922, VIDEO_W - 24, 932], fill=(45, 50, 62))
                    draw.rectangle([24, 922, 24 + prog_w, 932], fill=(245, 197, 66))

                    proc.stdin.write(frame.tobytes())
            finally:
                try:
                    proc.stdin.close()
                except Exception:
                    pass

            stderr_bytes = proc.stderr.read() if proc.stderr else b""
            if proc.stderr:
                proc.stderr.close()
            rc = proc.wait(timeout=180)
            if rc != 0 or not os.path.exists(mp4_path) or os.path.getsize(mp4_path) < 1000:
                err_txt = stderr_bytes.decode("utf-8", errors="ignore")[-180:]
                return None, roteiro, f"ffmpeg_rc={rc}:{err_txt}"

            final_mp4 = os.path.join(DIR_MEDIA_TMP, f"achados_final_{job_id}.mp4")
            shutil.move(mp4_path, final_mp4)
            return final_mp4, roteiro, "ok"
        finally:
            _limpar_arquivos_tmp(pasta)
            gc.collect()


def disparar_short_achados(oferta, forcar_envio_privado=False):
    mp4_path, roteiro, mot = gerar_short_achados(oferta)
    if not mp4_path:
        with STATE_LOCK:
            ESTADO["ultimo_short_achados"] = f"{agora_brt().strftime('%d/%m %H:%M')} erro({mot[:60]})"
        if forcar_envio_privado:
            enviar_mensagem_privada(f"⚠️ Falha ao gerar Short Achados: <code>{_esc(mot)}</code>")
        return False

    try:
        yt_msg = "YouTube OAuth não configurado (só Telegram privado)"
        if YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ACHADOS_REFRESH_TOKEN:
            ok_yt, res_yt = youtube_upload_resumable(
                mp4_path,
                roteiro["titulo_yt"],
                roteiro["desc_yt"],
                ["achados magnum", "ofertas", "desconto", "shorts", "publicidade"],
                YT_PRIVACY_STATUS,
                YT_ACHADOS_REFRESH_TOKEN,
            )
            yt_msg = f"YT ({YT_PRIVACY_STATUS}): {res_yt}" if ok_yt else f"YT erro: {res_yt}"
            with STATE_LOCK:
                ESTADO["ultimo_short_achados"] = (
                    f"{agora_brt().strftime('%d/%m %H:%M')} ({'yt_ok' if ok_yt else 'yt_erro'})"
                )
        else:
            with STATE_LOCK:
                ESTADO["ultimo_short_achados"] = f"{agora_brt().strftime('%d/%m %H:%M')} (local_ok)"

        if forcar_envio_privado or not (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ACHADOS_REFRESH_TOKEN):
            leg = (
                f"🎬 <b>Short Achados Magnum</b> ({_esc(roteiro['angulo'])})\n"
                f"📦 {_esc(roteiro['titulo_curto'])} — {_esc(roteiro['preco_fmt'])}\n"
                f"📡 {_esc(yt_msg)}\n\n"
                f"ℹ️ {_esc(AVISO_CONAR)}"
            )
            telegram_send_video(ADMIN_CHAT_ID, mp4_path, caption=leg)
        return True
    finally:
        _limpar_arquivos_tmp(mp4_path)
        gc.collect()


# ==============================================================================
# CANAL 2: EDICAO CUIDADOSA DE ROSTO — DOM OLIVER | ESTOICISMO
# ==============================================================================
def _detectar_silencios(video_path, duracao):
    ffmpeg = _obter_ffmpeg_exe()
    if not ffmpeg or duracao <= 0:
        return []
    cmd = [
        ffmpeg,
        "-i",
        video_path,
        "-af",
        f"silencedetect=noise={ESTOICO_SILENCE_DB}dB:d={ESTOICO_SILENCE_MIN_S}",
        "-f",
        "null",
        "-",
    ]
    try:
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=90)
        silencios = []
        ini = None
        for ln in (r.stderr or "").splitlines():
            m1 = re.search(r"silence_start:\s*([\d.]+)", ln)
            m2 = re.search(r"silence_end:\s*([\d.]+)", ln)
            if m1:
                ini = float(m1.group(1))
            elif m2 and ini is not None:
                fim = float(m2.group(1))
                if fim > ini:
                    silencios.append((ini, fim))
                ini = None
        if ini is not None and duracao > ini:
            silencios.append((ini, duracao))
        return silencios
    except Exception:
        return []


def _calcular_segmentos_uteis(duracao, silencios, pad=0.16, corte_min_real=0.80):
    if duracao <= 1.0 or not silencios:
        return [(0.0, max(0.5, round(duracao, 3)))]
    cortes = []
    for s, e in silencios:
        cs = max(0.0, s + pad)
        ce = min(duracao, e - pad)
        if ce - cs >= corte_min_real:
            cortes.append((cs, ce))
    if not cortes:
        return [(0.0, round(duracao, 3))]

    segs = []
    cursor = 0.0
    for cs, ce in cortes:
        if cs - cursor >= 0.35:
            segs.append((round(cursor, 3), round(cs, 3)))
        cursor = max(cursor, ce)
    if duracao - cursor >= 0.35:
        segs.append((round(cursor, 3), round(duracao, 3)))
    return segs or [(0.0, round(duracao, 3))]


def _render_png_assinatura_estoica(png_path):
    img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fnt = _carregar_fonte(18, negrito=True)
    txt = "DOM OLIVER  |  ESTOICISMO"
    bb = draw.textbbox((0, 0), txt, font=fnt)
    tw = bb[2] - bb[0]
    x = (VIDEO_W - tw) // 2
    y = 32
    draw.rounded_rectangle([x - 16, y - 6, x + tw + 16, y + 28], radius=12, fill=(18, 16, 12, 165))
    draw.text((x, y), txt, font=fnt, fill=(242, 206, 120, 235))
    img.save(png_path, "PNG")


def _render_png_legenda_estoica(texto, png_path):
    img = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fnt = _carregar_fonte(28, negrito=True)
    linhas = _quebrar_linhas(texto, max_chars=24, max_linhas=2)
    if not linhas:
        img.save(png_path, "PNG")
        return
    y = 755 if len(linhas) == 1 else 730
    for ln in linhas:
        bb = draw.textbbox((0, 0), ln, font=fnt)
        tw = bb[2] - bb[0]
        x = (VIDEO_W - tw) // 2
        draw.rounded_rectangle([x - 14, y - 6, x + tw + 14, y + 38], radius=10, fill=(16, 14, 10, 190))
        draw.text((x, y), ln, font=fnt, fill=(250, 224, 152, 255))
        y += 46
    img.save(png_path, "PNG")


def editar_video_estoico(entrada_path):
    """Corta pausas, aplica zoom sutil protegendo a testa, tom quente, loudnorm e legendas Gemini."""
    deps = _status_deps_estoico()
    if deps != "ok":
        return None, [], f"{deps} ({_resumo_erros_deps()})"

    with _MEDIA_LOCK:
        job_id = uuid.uuid4().hex[:8]
        pasta = os.path.join(DIR_MEDIA_TMP, f"est_{job_id}")
        os.makedirs(pasta, exist_ok=True)
        ffmpeg = _obter_ffmpeg_exe()
        cut_mp4 = os.path.join(pasta, "cut.mp4")
        mp3_audio = os.path.join(pasta, "audio_32k.mp3")
        final_mp4 = os.path.join(DIR_MEDIA_TMP, f"estoico_ready_{job_id}.mp4")

        try:
            dur_in = _obter_duracao_midia(entrada_path)
            if dur_in <= 0.5:
                return None, [], "nao foi possivel ler duracao do video"

            silencios = _detectar_silencios(entrada_path, dur_in)
            segs = _calcular_segmentos_uteis(dur_in, silencios)

            vw, vh = VIDEO_W, VIDEO_H
            z_w = int(round(vw * ESTOICO_ZOOM_FACTOR))
            z_h = int(round(vh * ESTOICO_ZOOM_FACTOR))
            z_w += z_w % 2
            z_h += z_h % 2
            cx_zoom = (z_w - vw) // 2
            cy_zoom = int((z_h - vh) * 0.34)

            cor_quente = (
                "colorbalance=rs=0.06:gs=0.02:bs=-0.06:rm=0.05:gm=0.02:bm=-0.05,"
                "eq=contrast=1.06:saturation=0.92:brightness=0.01,"
                "vignette=angle=0.38"
            )

            fc_parts = []
            concat_inputs = []
            for idx, (s, e) in enumerate(segs):
                base_scale = (
                    f"scale={vw}:{vh}:force_original_aspect_ratio=increase,"
                    f"crop={vw}:{vh}:(in_w-{vw})/2:max(0\\,(in_h-{vh})*0.28)"
                )
                if idx % 2 == 1 and ESTOICO_ZOOM_FACTOR > 1.01:
                    zoom_f = f",scale={z_w}:{z_h},crop={vw}:{vh}:{cx_zoom}:{cy_zoom}"
                else:
                    zoom_f = ""
                fc_parts.append(
                    f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,{base_scale}{zoom_f},{cor_quente},setsar=1[v{idx}]"
                )
                fc_parts.append(
                    f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.03[a{idx}]"
                )
                concat_inputs.append(f"[v{idx}][a{idx}]")

            fc = ";".join(fc_parts) + f";{''.join(concat_inputs)}concat=n={len(segs)}:v=1:a=1[vout][aout_raw];[aout_raw]loudnorm=I=-15:TP=-1.5:LRA=11[aout]"

            r1 = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    entrada_path,
                    "-filter_complex",
                    fc,
                    "-map",
                    "[vout]",
                    "-map",
                    "[aout]",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "24",
                    "-pix_fmt",
                    "yuv420p",
                    "-threads",
                    "1",
                    "-r",
                    "24",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "112k",
                    "-movflags",
                    "+faststart",
                    cut_mp4,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=240,
            )
            if r1.returncode != 0 or not os.path.exists(cut_mp4):
                err1 = (r1.stderr or b"").decode("utf-8", errors="ignore")[-200:]
                return None, [], f"ffmpeg_cut_rc={r1.returncode}:{err1}"

            dur_out = _obter_duracao_midia(cut_mp4) or dur_in

            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    cut_mp4,
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-b:a",
                    "32k",
                    mp3_audio,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
            )
            legendas = transcrever_audio_gemini(mp3_audio, dur_out) if os.path.exists(mp3_audio) else []

            ass_png = os.path.join(pasta, "assinatura.png")
            _render_png_assinatura_estoica(ass_png)

            inputs_cmd = ["-i", cut_mp4, "-i", ass_png]
            chain = "[0:v][1:v]overlay=0:0[ov0]"
            prev = "ov0"
            for i, leg in enumerate(legendas[:28]):
                l_png = os.path.join(pasta, f"leg_{i}.png")
                _render_png_legenda_estoica(leg["text"], l_png)
                inputs_cmd.extend(["-i", l_png])
                idx_in = i + 2
                nxt = f"ov{i + 1}"
                chain += (
                    f";[{prev}][{idx_in}:v]overlay=0:0:"
                    f"enable='between(t,{leg['start']:.2f},{leg['end']:.2f})'[{nxt}]"
                )
                prev = nxt

            r2 = subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    *inputs_cmd,
                    "-filter_complex",
                    chain,
                    "-map",
                    f"[{prev}]",
                    "-map",
                    "0:a",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "25",
                    "-pix_fmt",
                    "yuv420p",
                    "-threads",
                    "1",
                    "-c:a",
                    "copy",
                    "-movflags",
                    "+faststart",
                    final_mp4,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=240,
            )
            if r2.returncode != 0 or not os.path.exists(final_mp4):
                shutil.move(cut_mp4, final_mp4)

            info = {
                "dur_in": round(dur_in, 1),
                "dur_out": round(dur_out, 1),
                "cortes": max(0, len(segs) - 1),
                "legendas": len(legendas),
            }
            return final_mp4, legendas, info
        finally:
            _limpar_arquivos_tmp(pasta)
            gc.collect()


def processar_video_estoico_recebido(file_id, legenda_usuario=""):
    os.makedirs(DIR_ESTOICO_DRAFTS, exist_ok=True)
    draft_id = uuid.uuid4().hex[:8]
    raw_path = os.path.join(DIR_MEDIA_TMP, f"raw_est_{draft_id}.mp4")

    enviar_mensagem_privada(
        "🎬 <b>Vídeo recebido — Dom Oliver | Estoicismo</b>\n"
        "Editando com cuidado (cortes de silêncio, zoom leve protegendo a testa, tom quente/amarelado, áudio nivelado e legendas)..."
    )
    ok_dl, mot_dl = telegram_baixar_arquivo(file_id, raw_path)
    if not ok_dl:
        enviar_mensagem_privada(
            f"⚠️ Não consegui baixar o vídeo: <code>{_esc(mot_dl)}</code>\n"
            "Dica: no Telegram, envie como <b>vídeo normal</b> (comprimido até 20 MB), não como arquivo gigante."
        )
        _limpar_arquivos_tmp(raw_path)
        return

    try:
        out_mp4, legendas, info = editar_video_estoico(raw_path)
    finally:
        _limpar_arquivos_tmp(raw_path)

    if not out_mp4:
        with STATE_LOCK:
            ESTADO["ultimo_video_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} erro({str(info)[:50]})"
        enviar_mensagem_privada(f"⚠️ Erro na edição do vídeo: <code>{_esc(info)}</code>")
        return

    tema = re.sub(r"\s+", " ", (legenda_usuario or "")).strip()[:80]
    if not tema:
        tema = "Reflexão Estoica | Dom Oliver"
    titulo_yt = f"{tema} #shorts #estoicismo"[:98]
    desc_yt = (
        f"{tema}\n\n"
        "Dom Oliver | Estoicismo — disciplina, clareza e ação no dia a dia.\n"
        "#estoicismo #disciplina #mentalidade #domoliver #shorts"
    )
    legenda_grupos = (
        f"🏛️ {tema}\n\n"
        "Dom Oliver | Estoicismo\n"
        "#estoicismo #disciplina #mentalidade #desenvolvimentopessoal"
    )

    draft_path = os.path.join(DIR_ESTOICO_DRAFTS, f"{draft_id}.json")
    _salvar_json(
        draft_path,
        {
            "id": draft_id,
            "video_path": out_mp4,
            "titulo_yt": titulo_yt,
            "desc_yt": desc_yt,
            "legenda_grupos": legenda_grupos,
            "info": info,
            "ts": time.time(),
        },
    )

    kb = {
        "inline_keyboard": [
            [{"text": "✅ Aprovar e Publicar (YT · FB · TikTok)", "callback_data": f"est_pub:{draft_id}"}],
            [{"text": "🗑️ Descartar", "callback_data": f"est_del:{draft_id}"}],
        ]
    }
    cap = (
        f"✨ <b>Prévia pronta — {CANAL_ESTOICO_NOME}</b>\n"
        f"⏱️ {info['dur_in']}s → {info['dur_out']}s | "
        f"✂️ {info['cortes']} corte(s) | 💬 {info['legendas']} legenda(s)\n"
        f"📝 Título YT: <b>{_esc(titulo_yt)}</b>\n\n"
        "Revise seu rosto, cor, zoom e legendas antes de aprovar:"
    )
    res = telegram_send_video(ADMIN_CHAT_ID, out_mp4, caption=cap, reply_markup=kb)
    with STATE_LOCK:
        ESTADO["ultimo_video_estoico"] = (
            f"{agora_brt().strftime('%d/%m %H:%M')} (previa_{'ok' if res.get('ok') else 'erro'})"
        )


def processar_callback_estoico(cb_id, data):
    telegram_api("answerCallbackQuery", {"callback_query_id": cb_id})
    if ":" not in data:
        return
    acao, draft_id = data.split(":", 1)
    draft_id = re.sub(r"[^a-zA-Z0-9]", "", draft_id)
    draft_path = os.path.join(DIR_ESTOICO_DRAFTS, f"{draft_id}.json")
    draft = _ler_json(draft_path, None)
    if not draft:
        enviar_mensagem_privada("⚠️ Rascunho expirado ou já processado (reinício do Render limpa /tmp/).")
        return

    video_path = draft.get("video_path", "")
    if acao == "est_del":
        _limpar_arquivos_tmp(video_path, draft_path)
        enviar_mensagem_privada("🗑️ Rascunho descartado e arquivo temporário removido.")
        return

    if acao != "est_pub":
        return

    if not os.path.exists(video_path):
        _limpar_arquivos_tmp(draft_path)
        enviar_mensagem_privada("⚠️ Arquivo do vídeo não encontrado em /tmp/. Envie novamente.")
        return

    enviar_mensagem_privada("🚀 Publicando vídeo aprovado nos canais configurados...")
    resultados = []

    if YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ESTOICO_REFRESH_TOKEN:
        ok_yt, res_yt = youtube_upload_resumable(
            video_path,
            draft["titulo_yt"],
            draft["desc_yt"],
            ["estoicismo", "dom oliver", "disciplina", "filosofia", "shorts"],
            YT_ESTOICO_PRIVACY,
            YT_ESTOICO_REFRESH_TOKEN,
        )
        resultados.append(f"• YouTube ({YT_ESTOICO_PRIVACY}): {'✅ ' if ok_yt else '❌ '}{res_yt}")
    else:
        resultados.append("• YouTube Estoicismo: ⏸️ não configurado (falta OAuth)")

    ok_fb, res_fb = publicar_facebook_estoico(video_path, draft["titulo_yt"], draft["legenda_grupos"])
    if res_fb == "nao_configurado":
        resultados.append("• Facebook Page: ⏸️ não configurado (Fase 2)")
    else:
        resultados.append(f"• Facebook Page: {'✅ ' if ok_fb else '❌ '}{res_fb}")

    ok_tt, res_tt = publicar_tiktok_inbox(video_path)
    if res_tt == "nao_configurado":
        resultados.append("• TikTok Rascunhos: ⏸️ não configurado (Fase 2)")
    else:
        resultados.append(f"• TikTok ({TIKTOK_PRINCIPAL}): {'✅ ' if ok_tt else '❌ '}{res_tt}")

    _limpar_arquivos_tmp(video_path, draft_path)
    gc.collect()

    enviar_mensagem_privada(
        "📊 <b>Resultado da publicação — Dom Oliver | Estoicismo</b>\n"
        + "\n".join(_esc(x) for x in resultados)
        + "\n\n📋 <b>Legenda pronta para compartilhar em grupos:</b>\n"
        + f"<code>{_esc(draft['legenda_grupos'])}</code>"
    )


# ==============================================================================
# SELECAO DE OFERTAS E GARIMPO 1-A-1
# ==============================================================================
def _relevancia_termo(titulo, termo):
    palavras = [p for p in re.findall(r"[a-z0-9]+", termo.lower()) if len(p) >= 2]
    if not palavras:
        return 1
    tit_low = titulo.lower()
    return sum(1 for p in palavras if p in tit_low)


def garimpar_todas_lojas(termo, modo_garimpo=False):
    buscadores = [
        ("Amazon", buscar_amazon),
        ("Mercado Livre", buscar_mercadolivre),
        ("Magalu", buscar_magalu),
        ("Loja do Mecânico", buscar_loja_mecanico),
    ]
    brutos = []
    diagnostico = {}
    for nome_loja, fn in buscadores:
        lista, via = fn(termo)
        diagnostico[nome_loja] = {"qtd": len(lista), "via": via}
        brutos.extend(lista)

    elegiveis = []
    menor_visto = None
    for item in brutos:
        p = item["preco"]
        if menor_visto is None or p < menor_visto:
            menor_visto = p
        if p < TICKET_MINIMO:
            continue
        rel = _relevancia_termo(item["titulo"], termo)
        if not modo_garimpo:
            tem_desconto = item.get("desconto_pct", 0) >= 10
            tem_sinal = bool(item.get("beneficios"))
            if not (tem_desconto or tem_sinal or rel >= 1):
                continue
        score = (rel * 40) + item.get("desconto_pct", 0) + (10 if item.get("beneficios") else 0)
        if item.get("imagem"):
            score += 5
        item["score"] = score
        elegiveis.append(item)

    elegiveis.sort(key=lambda x: x["score"], reverse=True)
    return elegiveis, diagnostico, len(brutos), menor_visto


def escolher_melhor_oferta_ciclo():
    hist = obter_historico()
    ids_usados = {x.get("id") for x in hist.get("itens", [])}
    ultimas = hist.get("ultimas_lojas", [])
    loja_bloqueada = None
    if len(ultimas) >= MAX_LOJA_SEGUIDA and len(set(ultimas[-MAX_LOJA_SEGUIDA:])) == 1:
        loja_bloqueada = ultimas[-1]

    termos = list(TERMOS_OFERTA)
    random.shuffle(termos)
    candidatos = []
    for termo in termos[:2]:
        eleg, _, _, _ = garimpar_todas_lojas(termo, modo_garimpo=False)
        for item in eleg:
            if item["id"] in ids_usados:
                continue
            candidatos.append(item)
        if len(candidatos) >= 6:
            break

    if not candidatos:
        return None

    if loja_bloqueada:
        alternativos = [c for c in candidatos if c["loja"] != loja_bloqueada]
        if alternativos:
            return alternativos[0]
    return candidatos[0]


# ==============================================================================
# ROTINAS AGENDADAS (CICLO PRINCIPAL + COMUNIDADE + RESUMO DOMINGO)
# ==============================================================================
def publicar_enquete_dia(forcar=False):
    slots = obter_slots_hoje()
    if slots.get("enquete") and not forcar:
        return False
    pergunta, opcoes = random.choice(ENQUETES_COMUNIDADE)
    res = telegram_api(
        "sendPoll",
        {
            "chat_id": CANAL_ID,
            "question": pergunta,
            "options": opcoes,
            "is_anonymous": True,
        },
    )
    if res.get("ok"):
        slots["enquete"] = True
        salvar_slots_hoje(slots)
        return True
    registrar_ultimo_erro(f"Enquete: {res.get('description', 'erro')}")
    return False


def enviar_resumo_domingo(forcar=False):
    semana_id = agora_brt().strftime("%Y-W%W")
    dados = _ler_json(
        ARQ_SEMANAL,
        {"semana": semana_id, "ofertas_total": 0, "lojas": {}, "erros": 0, "enviado_domingo": False},
    )
    if dados.get("enviado_domingo") and not forcar:
        return False
    lojas_txt = (
        ", ".join(f"{k}: {v}" for k, v in (dados.get("lojas") or {}).items())
        or "nenhuma registrada desde o último boot"
    )
    msg = (
        "📊 <b>RESUMO SEMANAL — ACHADOS MAGNUM</b>\n"
        f"🗓️ Semana: {_esc(semana_id)} (dados em /tmp/ desde {_esc(ESTADO['boot_str'])})\n"
        f"• Ofertas postadas: {dados.get('ofertas_total', 0)}\n"
        f"• Lojas usadas: {_esc(lojas_txt)}\n"
        f"• Erros registrados: {dados.get('erros', 0)}\n\n"
        "❓ <b>Check-in rápido de crescimento (responda quando puder):</b>\n"
        "1) Quantos inscritos novos entraram no @achadosmagnum e no WhatsApp esta semana?\n"
        f"2) Qual vídeo no {_esc(INSTAGRAM_VITRINE)} trouxe mais visitas ao perfil?"
    )
    res = enviar_mensagem_privada(msg)
    if res.get("ok") and not forcar:
        dados["enviado_domingo"] = True
        _salvar_json(ARQ_SEMANAL, dados)
    return bool(res.get("ok"))


def executar_ciclo():
    dt = agora_brt()
    if em_silencio_noturno(dt):
        with STATE_LOCK:
            ESTADO["ultimo_ciclo"] = f"{dt.strftime('%H:%M:%S BRT')} (silencio_noturno)"
        return

    hora = dt.hour
    minuto = dt.minute
    slots = obter_slots_hoje()
    executou_algo = False

    if hora == HORA_ENQUETE and not slots.get("enquete"):
        publicar_enquete_dia()
        executou_algo = True

    if hora in HORARIOS_OFERTA and hora not in slots["ofertas"]:
        oferta = escolher_melhor_oferta_ciclo()
        if oferta:
            selo = registrar_e_comparar_preco(oferta["id"], oferta["preco"])
            txt = gerar_copy_oferta(oferta, selo_preco=selo)
            botoes = montar_botoes_oferta(oferta["link"], txt, oferta=oferta)
            res = enviar_telegram_oferta(CANAL_ID, txt, oferta.get("imagem", ""), botoes)
            if res.get("ok"):
                slots["ofertas"].append(hora)
                salvar_slots_hoje(slots)
                registrar_oferta_historico(oferta["id"], oferta["loja"], oferta["titulo"], oferta["preco"])
                registrar_semanal(oferta["loja"])
                executou_algo = True
                if YT_ACHADOS_AUTO_SHORT and YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ACHADOS_REFRESH_TOKEN:
                    threading.Thread(
                        target=disparar_short_achados, args=(oferta, False), daemon=True
                    ).start()
        else:
            registrar_semanal(None, erro="ciclo_sem_oferta")

    if hora in HORARIOS_COMUNIDADE and hora not in slots["comunidade"]:
        dica = random.choice(DICAS_COMUNIDADE)
        res = telegram_api(
            "sendMessage",
            {
                "chat_id": CANAL_ID,
                "text": dica,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
        )
        if res.get("ok"):
            slots["comunidade"].append(hora)
            salvar_slots_hoje(slots)
            executou_algo = True

    if (hora > HORA_ALMOCO or (hora == HORA_ALMOCO and minuto >= MINUTO_ALMOCO)) and not slots.get("almoco"):
        termo_v = random.choice(TERMOS_OFERTA)
        enviar_mensagem_privada(
            f"🎬 <b>Pauta Pós-Almoço ({_esc(INSTAGRAM_VITRINE)})</b>\n"
            f"Tema sugerido: <b>{_esc(termo_v)}</b>\n"
            "• Gancho (0–2s): \"Pare de pagar caro nisso antes de ver esse achado\"\n"
            "• Tela: preço real na cara + para quem serve\n"
            "• CTA: \"Link na bio e no Telegram @achadosmagnum\"\n"
            "• CONAR: marcar parceria paga / #publicidade"
        )
        slots["almoco"] = True
        salvar_slots_hoje(slots)
        executou_algo = True

    if dt.weekday() == 6 and (
        hora > HORA_RESUMO_DOMINGO or (hora == HORA_RESUMO_DOMINGO and minuto >= MINUTO_RESUMO_DOMINGO)
    ):
        if enviar_resumo_domingo():
            executou_algo = True

    with STATE_LOCK:
        status_c = "executado" if executou_algo else "aguardando_horario"
        ESTADO["ultimo_ciclo"] = f"{dt.strftime('%H:%M:%S BRT')} ({status_c})"


# ==============================================================================
# COMANDOS ADMIN NO TELEGRAM (+ RECEBIMENTO DE VIDEO + CALLBACK APROVAR)
# ==============================================================================
def gerar_pauta_video(tema):
    tema = tema.strip() or random.choice(TERMOS_OFERTA)
    return (
        f"🎥 <b>PAUTA DE VÍDEO CURTO — {_esc(INSTAGRAM_VITRINE)}</b>\n"
        f"📦 Produto/Tema: <b>{_esc(tema)}</b>\n\n"
        "1️⃣ <b>Gancho (0–2s):</b> \"Se você tá procurando isso aqui, segura 10 segundos antes de comprar.\"\n"
        "2️⃣ <b>Preço na tela:</b> mostre o valor real em destaque + para quem serve.\n"
        "3️⃣ <b>Benefício real:</b> diga sem exagero o que entrega na prática.\n"
        f"4️⃣ <b>CTA final:</b> \"O link seguro tá nos Stories / bio do {_esc(INSTAGRAM_VITRINE)} e no canal @achadosmagnum.\"\n"
        "5️⃣ <b>CONAR:</b> ative o rótulo de parceria paga ou coloque <b>#publicidade</b> visível."
    )


def processar_comando_admin(texto):
    t = (texto or "").strip()
    low = t.lower()

    if low.startswith("/start") or low.startswith("/ajuda") or low.startswith("/comandos"):
        enviar_mensagem_privada(
            f"🤖 <b>Magnum {_esc(VERSAO)}</b> — Comandos Admin:\n"
            "• <code>/garimpo [termo]</code> — busca 1-a-1 >= R$ 59 nas 4 lojas\n"
            "• <code>/testeshort</code> — gera 1 Short teste do Achados Magnum\n"
            "• <code>/video [tema]</code> — roteiro curto para @dom_oliver_7\n"
            "• <code>/enquete</code> — dispara enquete anônima no canal\n"
            "• <code>/resumo</code> — prévia do resumo semanal\n"
            "• <code>/playbook</code> — regras operacionais e janela segura\n"
            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e vídeos\n\n"
            "🏛️ <b>Dom Oliver | Estoicismo:</b> basta enviar um vídeo do seu rosto aqui (comprimido normal até 20 MB) com o título na legenda!"
        )
        return

    if low.startswith("/status") or low.startswith("/health"):
        enviar_mensagem_privada(montar_texto_health(), parse_mode=None)
        return

    if low.startswith("/enquete"):
        ok = publicar_enquete_dia(forcar=True)
        enviar_mensagem_privada("✅ Enquete publicada no @achadosmagnum." if ok else "❌ Falha ao publicar enquete.")
        return

    if low.startswith("/resumo"):
        enviar_resumo_domingo(forcar=True)
        return

    if low.startswith("/video"):
        tema = t[6:].strip()
        enviar_mensagem_privada(gerar_pauta_video(tema))
        return

    if low.startswith("/testeshort"):
        enviar_mensagem_privada("🎬 Gerando Short de teste do Achados Magnum (aguarde 30–60s)...")
        oferta_teste = escolher_melhor_oferta_ciclo()
        if not oferta_teste:
            oferta_teste = {
                "id": "teste_v14",
                "loja": "Amazon",
                "titulo": "Parafusadeira e Furadeira de Impacto (TESTE v14)",
                "preco": 199.90,
                "preco_antigo": 249.90,
                "desconto_pct": 20,
                "link": f"https://www.amazon.com.br/?tag={AMAZON_TAG}",
                "imagem": "",
                "beneficios": [],
            }
        disparar_short_achados(oferta_teste, forcar_envio_privado=True)
        return

    if low.startswith("/playbook"):
        enviar_mensagem_privada(
            f"📘 <b>PLAYBOOK ACHADOS MAGNUM ({_esc(VERSAO)})</b>\n"
            "• Custo: R$ 0,00 | Silêncio: 22h às 06h59 BRT\n"
            f"• Slots de oferta: {HORARIOS_OFERTA} | Máx. {MAX_LOJA_SEGUIDA}x seguidas da mesma loja\n"
            f"• Ticket mínimo: {_esc(formatar_brl(TICKET_MINIMO))} | Vitrine: {_esc(INSTAGRAM_VITRINE)}\n"
            "• CONAR: #publicidade visível em todo post e vídeo\n"
            "• Achados Magnum: automação completa (Oferta + Short)\n"
            "• Dom Oliver | Estoicismo: envie vídeo -> edição cuidadosa -> aprovar 1 toque\n"
            "• Janela segura de deploy: longe de 07h, 12h, 13h41, 16h e 20h BRT"
        )
        return

    if low.startswith("/garimpo"):
        termo = t[8:].strip()
        if not termo:
            enviar_mensagem_privada(
                "🔎 Use: <code>/garimpo [o que a pessoa pediu]</code>\n"
                "Ex.: <code>/garimpo parafusadeira bosch</code> ou <code>/garimpo fone bluetooth</code>"
            )
            return

        enviar_mensagem_privada(
            f"🔎 <b>GARIMPO SOB DEMANDA (1-A-1)</b>\n"
            f"Buscando <b>{_esc(termo)}</b> na Amazon, Mercado Livre, Magalu e Loja do Mecânico..."
        )
        elegiveis, diag, total_brutos, menor_visto = garimpar_todas_lojas(termo, modo_garimpo=True)

        if not elegiveis:
            detalhes = " | ".join(
                f"{loja}: {info['qtd']} ({info['via']})" for loja, info in diag.items()
            )
            if total_brutos == 0:
                enviar_mensagem_privada(
                    f"⚠️ Nenhuma loja retornou produtos para <b>{_esc(termo)}</b> (bloqueio anti-bot ou proxy sem resposta).\n"
                    f"Diagnóstico: <code>{_esc(detalhes)}</code>"
                )
            else:
                menor_txt = formatar_brl(menor_visto) if menor_visto else "N/D"
                enviar_mensagem_privada(
                    f"⚠️ Encontrei {total_brutos} itens brutos, mas nenhum elegível >= {_esc(formatar_brl(TICKET_MINIMO))} "
                    f"para <b>{_esc(termo)}</b> (menor preço visto: {_esc(menor_txt)}).\n"
                    f"Diagnóstico: <code>{_esc(detalhes)}</code>"
                )
            return

        for item in elegiveis[:3]:
            selo = registrar_e_comparar_preco(item["id"], item["preco"])
            card = gerar_copy_oferta(item, selo_preco=selo)
            botoes = montar_botoes_oferta(item["link"], card, oferta=item)
            enviar_telegram_oferta(ADMIN_CHAT_ID, card, item.get("imagem", ""), botoes)
        return


def escutar_comandos_admin():
    offset = 0
    while True:
        try:
            if not TELEGRAM_TOKEN:
                time.sleep(15)
                continue
            r = requests.get(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates",
                params={"timeout": 25, "offset": offset},
                timeout=35,
            )
            if r.status_code == 200:
                data = r.json()
                for upd in data.get("result", []):
                    offset = upd["update_id"] + 1

                    cb = upd.get("callback_query")
                    if cb:
                        from_id = str((cb.get("from") or {}).get("id", ""))
                        if from_id == str(ADMIN_CHAT_ID):
                            threading.Thread(
                                target=processar_callback_estoico,
                                args=(cb.get("id", ""), cb.get("data", "")),
                                daemon=True,
                            ).start()
                        continue

                    msg = upd.get("message") or {}
                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    if chat_id != str(ADMIN_CHAT_ID):
                        continue

                    vid = msg.get("video")
                    doc = msg.get("document") or {}
                    if vid and vid.get("file_id"):
                        threading.Thread(
                            target=processar_video_estoico_recebido,
                            args=(vid["file_id"], msg.get("caption", "")),
                            daemon=True,
                        ).start()
                        continue
                    if doc.get("file_id") and str(doc.get("mime_type", "")).startswith("video/"):
                        threading.Thread(
                            target=processar_video_estoico_recebido,
                            args=(doc["file_id"], msg.get("caption", "")),
                            daemon=True,
                        ).start()
                        continue

                    txt = msg.get("text", "")
                    if txt:
                        threading.Thread(
                            target=processar_comando_admin, args=(txt,), daemon=True
                        ).start()
            else:
                time.sleep(5)
        except Exception as exc:
            if "timed out" not in str(exc).lower():
                registrar_ultimo_erro(f"getUpdates: {_mascarar_segredos(exc)[:100]}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP (/ping, /Health, /compartilhar) + AUTO-PING 24H
# ==============================================================================
def montar_texto_health():
    dt = agora_brt()
    slots = obter_slots_hoje()
    fb_st = "ok" if (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN) else "nao_configurado"
    tt_st = "ok" if (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN) else "nao_configurado"
    with STATE_LOCK:
        proxies_txt = " | ".join(
            f"{k}({v['status']})" for k, v in ESTADO["proxies"].items()
        )
        boot_s = ESTADO["boot_str"]
        ult_c = ESTADO["ultimo_ciclo"]
        ping_s = ESTADO["auto_ping_str"]
        err_s = ESTADO["erro_scraper"]
        ult_e = ESTADO["ultimo_erro"]
        ult_short = ESTADO["ultimo_short_achados"]
        ult_est = ESTADO["ultimo_video_estoico"]

    sem = _ler_json(ARQ_SEMANAL, {"enviado_domingo": False})
    linhas = [
        f"Bot Magnum Online ({VERSAO})",
        f"BRT: {dt.strftime('%d/%m/%Y %H:%M:%S BRT')}",
        f"Boot: {boot_s}",
        f"Ultimo ciclo: {ult_c}",
        f"Auto-ping 24h: {ping_s}",
        f"Python: {sys.version.split()[0]}",
        f"Proxies: {proxies_txt}",
        f"Video Achados: deps={_status_deps_achados()} | yt={youtube_status_canal('achados')} | auto_short={YT_ACHADOS_AUTO_SHORT} | ultimo={ult_short}",
        f"Video Estoico: deps={_status_deps_estoico()} | yt={youtube_status_canal('estoico')} | fb={fb_st} | tiktok={tt_st} | ultimo={ult_est}",
        f"Deps Erros: {_resumo_erros_deps()}",
        f"Ofertas hoje: {slots.get('ofertas', [])}",
        f"Comunidade hoje: {slots.get('comunidade', [])}",
        f"Enquete do dia (12h): {slots.get('enquete', False)}",
        f"Gatilho pos-almoco: 13:41 BRT (enviado={slots.get('almoco', False)})",
        f"Resumo domingo: enviado={sem.get('enviado_domingo', False)}",
        f"Erro Scraper: {err_s}",
        f"Ultimo erro: {ult_e}",
    ]
    return "\n".join(linhas)


class MagnumHTTPHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _enviar(self, code, content_type, body_bytes, only_head=False):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.end_headers()
        if not only_head and body_bytes:
            self.wfile.write(body_bytes)

    def do_HEAD(self):
        caminho = urllib.parse.urlparse(self.path).path.lower()
        if caminho in ("/ping", "/ping/"):
            self._enviar(200, "text/plain; charset=utf-8", b"OK", only_head=True)
        elif caminho in ("/health", "/", "/compartilhar"):
            self._enviar(200, "text/plain; charset=utf-8", b"", only_head=True)
        else:
            self._enviar(404, "text/plain; charset=utf-8", b"", only_head=True)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        caminho = parsed.path.lower()

        if caminho in ("/ping", "/ping/"):
            self._enviar(200, "text/plain; charset=utf-8", b"OK")
            return

        if caminho == "/health":
            txt = montar_texto_health().encode("utf-8")
            self._enviar(200, "text/plain; charset=utf-8", txt)
            return

        if caminho == "/compartilhar":
            qs = urllib.parse.parse_qs(parsed.query)
            texto = html.escape((qs.get("t") or [""])[0][:1500])
            pagina = (
                "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>Compartilhar - Achados Magnum</title></head>"
                "<body style='font-family:sans-serif;padding:16px;max-width:520px;margin:auto'>"
                "<h3>📲 Pronto para o WhatsApp</h3>"
                f"<textarea id='m' rows='10' style='width:100%;padding:8px'>{texto}</textarea>"
                "<button onclick=\"navigator.clipboard.writeText(document.getElementById('m').value)\" "
                "style='margin-top:10px;padding:12px 16px;width:100%;font-size:16px'>📋 Copiar Oferta</button>"
                f"<p><a href='{CANAL_WHATSAPP_URL}'>Abrir Canal WhatsApp</a></p>"
                "</body></html>"
            ).encode("utf-8")
            self._enviar(200, "text/html; charset=utf-8", pagina)
            return

        if caminho == "/":
            msg = f"Bot Magnum Online ({VERSAO})".encode("utf-8")
            self._enviar(200, "text/plain; charset=utf-8", msg)
            return

        self._enviar(404, "text/plain; charset=utf-8", b"Not Found")


def iniciar_servidor_http():
    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), MagnumHTTPHandler)
    srv.daemon_threads = True
    srv.serve_forever()


def auto_ping_render():
    while True:
        time.sleep(480)
        try:
            r = requests.get(f"{RENDER_EXTERNAL_URL}/ping", timeout=10)
            with STATE_LOCK:
                ESTADO["auto_ping_str"] = (
                    f"{agora_brt().strftime('%H:%M BRT')} ({r.status_code} · ativo)"
                )
        except Exception as exc:
            with STATE_LOCK:
                ESTADO["auto_ping_str"] = (
                    f"{agora_brt().strftime('%H:%M BRT')} (erro: {_mascarar_segredos(exc)[:40]})"
                )


def loop_agendador():
    while True:
        try:
            executar_ciclo()
        except Exception as exc:
            registrar_ultimo_erro(f"Ciclo: {_mascarar_segredos(exc)[:120]}")
        time.sleep(60)


def main():
    inicializar_status_proxies()
    print(f"Bot Magnum ({VERSAO}) iniciado na porta {PORT} | deps_achados={_status_deps_achados()} | deps_estoico={_status_deps_estoico()}", flush=True)
    if _DEP_ERROS:
        print(f"Deps Erros: {_resumo_erros_deps()}", flush=True)
    threading.Thread(target=iniciar_servidor_http, daemon=True).start()
    threading.Thread(target=auto_ping_render, daemon=True).start()
    threading.Thread(target=escutar_comandos_admin, daemon=True).start()
    loop_agendador()


if __name__ == "__main__":
    main()
