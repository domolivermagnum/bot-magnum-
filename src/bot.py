#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Magnum - Achados Magnum + Dom Oliver | Estoicismo (2026-12-22-v14.9)
Operacao 100% gratuita (R$ 0,00) | Render Free (512 MB RAM, 0.1 vCPU, Python 3.11+ / 3.14)
- Achados Magnum: ofertas 24/7 (silencio 22h-06h59 BRT) + Shorts automaticos (YT OAuth)
- Dom Oliver | Estoicismo: Upload Web privado streaming (ate 200 MB, sem compressao manual) +
  TURBO ESTUDIO YUV-NATIVO (sem colorbalance/curves/unsharp lentos; lutyuv roll-off janela +
  pele natural + vinheta assada no PNG + cortes/chunks <= 14s + close progressivo no rosto +
  audio -14 LUFS + legendas em lotes + titulo/descricao/hashtags automaticos via Gemini JSON) +
  botoes individuais para YouTube, Instagram Reels (@dom_oliver_7), Facebook Page e TikTok (@dom.oliver7).
Arquivo unico completo para Render: src/bot.py
"""

import base64
import hashlib
import hmac
import html
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
from bs4 import BeautifulSoup

# ==============================================================================
# UTILITARIOS DE AMBIENTE (LIMPA ASPAS E URLS ACIDENTAIS)
# ==============================================================================
def _limpar_aspas(valor):
    s = str(valor or "").strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        s = s[1:-1].strip()
    return s


def _extrair_id_mecanico(valor):
    s = _limpar_aspas(valor)
    if not s:
        return ""
    m = re.search(r"/parceiro/([^/?#&]+)", s)
    if m:
        return m.group(1).strip()
    return s


# ==============================================================================
# CONFIGURACAO E VARIAVEIS DE AMBIENTE (ZERO SEGREDOS NO CODIGO)
# ==============================================================================
VERSAO = "2026-12-22-v14.9"
BRT = timezone(timedelta(hours=-3))

PORT = int(os.environ.get("PORT", "10000"))
RENDER_EXTERNAL_URL = _limpar_aspas(
    os.environ.get("RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com")
).rstrip("/")

TELEGRAM_TOKEN = _limpar_aspas(os.environ.get("TELEGRAM_TOKEN", ""))
ADMIN_CHAT_ID = _limpar_aspas(os.environ.get("ADMIN_CHAT_ID", "1602279196"))
CANAL_ID = _limpar_aspas(os.environ.get("CANAL_ID", "-1005729333678"))

CANAL_TELEGRAM_URL = "https://t.me/achadosmagnum"
CANAL_WHATSAPP_URL = "https://whatsapp.com/channel/0029VbEAO3k6xCSXJKyy7i29"
INSTAGRAM_VITRINE = "@dom_oliver_7"
TIKTOK_PRINCIPAL = "@dom.oliver7"

# Tags e IDs de afiliado (Render Environment)
AMAZON_TAG = _limpar_aspas(os.environ.get("AMAZON_TAG", "domoliver7-20"))
MELI_AFFILIATE = _limpar_aspas(
    os.environ.get("MELI_AFFILIATE", "matt_word=adrianomotosdeoliveira&matt_tool=50876663")
)
MAGALU_LOJA = _limpar_aspas(os.environ.get("MAGALU_LOJA", "magazinein_33035"))
SHOPEE_AFFILIATE_ID = _limpar_aspas(os.environ.get("SHOPEE_AFFILIATE_ID", ""))
LOJA_MECANICO_ID = _extrair_id_mecanico(os.environ.get("LOJA_MECANICO_ID", ""))

# Proxies gratuitos e IA (Render Environment)
SCRAPINGANT_API_KEY = _limpar_aspas(os.environ.get("SCRAPINGANT_API_KEY", ""))
ZENROWS_API_KEY = _limpar_aspas(os.environ.get("ZENROWS_API_KEY", ""))
SCRAPEDO_TOKEN = _limpar_aspas(os.environ.get("SCRAPEDO_TOKEN", ""))
SCRAPER_API_KEY = _limpar_aspas(os.environ.get("SCRAPER_API_KEY", ""))
GEMINI_API_KEY = _limpar_aspas(os.environ.get("GEMINI_API_KEY", ""))

# YouTube Data API v3 (OAuth 2.0 obrigatorio para upload; API key NAO sobe video)
YOUTUBE_API_KEY = _limpar_aspas(os.environ.get("YOUTUBE_API_KEY", ""))
YT_CLIENT_ID = _limpar_aspas(os.environ.get("YT_CLIENT_ID", ""))
YT_CLIENT_SECRET = _limpar_aspas(os.environ.get("YT_CLIENT_SECRET", ""))
YT_ACHADOS_REFRESH_TOKEN = _limpar_aspas(os.environ.get("YT_ACHADOS_REFRESH_TOKEN", ""))
YT_ESTOICO_REFRESH_TOKEN = _limpar_aspas(os.environ.get("YT_ESTOICO_REFRESH_TOKEN", ""))
YT_PRIVACY_STATUS = _limpar_aspas(os.environ.get("YT_PRIVACY_STATUS", "unlisted")).lower() or "unlisted"
YT_ESTOICO_PRIVACY = _limpar_aspas(os.environ.get("YT_ESTOICO_PRIVACY", "unlisted")).lower() or "unlisted"
if YT_PRIVACY_STATUS not in ("public", "unlisted", "private"):
    YT_PRIVACY_STATUS = "unlisted"
if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):
    YT_ESTOICO_PRIVACY = "unlisted"

AUTO_SHORT_ACHADOS = _limpar_aspas(os.environ.get("AUTO_SHORT_ACHADOS", "true")).lower() not in (
    "0",
    "false",
    "no",
    "off",
)
TTS_VOZ_ACHADOS = _limpar_aspas(os.environ.get("TTS_VOZ_ACHADOS", "pt-BR-AntonioNeural"))

# Facebook Page (Estoicismo - opcional)
FB_ESTOICO_PAGE_ID = _limpar_aspas(os.environ.get("FB_ESTOICO_PAGE_ID", ""))
FB_ESTOICO_PAGE_TOKEN = _limpar_aspas(os.environ.get("FB_ESTOICO_PAGE_TOKEN", ""))

# Instagram Reels (@dom_oliver_7 - opcional, Meta Graph API)
IG_USER_ID = _limpar_aspas(os.environ.get("IG_USER_ID", ""))
IG_ACCESS_TOKEN = _limpar_aspas(os.environ.get("IG_ACCESS_TOKEN", ""))

# TikTok Upload to Inbox (@dom.oliver7 - rascunho sem auditoria - opcional)
TIKTOK_CLIENT_KEY = _limpar_aspas(os.environ.get("TIKTOK_CLIENT_KEY", ""))
TIKTOK_CLIENT_SECRET = _limpar_aspas(os.environ.get("TIKTOK_CLIENT_SECRET", ""))
TIKTOK_REFRESH_TOKEN = _limpar_aspas(os.environ.get("TIKTOK_REFRESH_TOKEN", ""))

# Regras inegociaveis
SILENCIO_INICIO = 22
SILENCIO_FIM = 7  # 22:00 ate 06:59 BRT
TICKET_MINIMO = 59.0
MAX_LOJA_SEGUIDA = 2
MAX_SHORTS_DIA = 4
VIDEO_MAX_BYTES = 20 * 1024 * 1024  # Limite Telegram getFile (20 MB)
UPLOAD_WEB_MAX_BYTES = 200 * 1024 * 1024  # Upload Web privado streaming (200 MB)
UPLOAD_TOKEN_ENV = _limpar_aspas(os.environ.get("UPLOAD_TOKEN", ""))

def _clamped_float_env(nome, padrao, minimo, maximo):
    try:
        val = float(_limpar_aspas(os.environ.get(nome, str(padrao))) or padrao)
    except Exception:
        val = padrao
    return max(minimo, min(maximo, val))

ESTOICO_Y_ANCHOR = _clamped_float_env("ESTOICO_Y_ANCHOR", 0.56, 0.20, 0.75)
ESTOICO_SHARP = _clamped_float_env("ESTOICO_SHARP", 0.35, 0.0, 0.80)
ESTOICO_STYLE = _limpar_aspas(os.environ.get("ESTOICO_STYLE", "ouro_solar")).lower() or "ouro_solar"
if ESTOICO_STYLE not in ("ouro_solar", "marfim_limpo", "bronze_noite"):
    ESTOICO_STYLE = "ouro_solar"
ESTOICO_PROGBAR = _limpar_aspas(os.environ.get("ESTOICO_PROGBAR", "true")).lower() not in (
    "0", "false", "no", "off",
)
ESTOICO_LEG_Y = 910  # Zona segura Reels/TikTok/Shorts (evita descricao e icones)
ESTOICO_MAX_SEG_DUR = 14.0  # Quebra trechos longos em chunks leves + ritmo de camera
ESTOICO_LEG_BATCH = 16  # Queima legendas em lotes de 16 PNGs (RAM constante)

ESTOICO_PRESETS = {
    "ouro_solar": {
        "eq": "eq=contrast=1.10:saturation=1.10:brightness=0.012:gamma=1.06",
        "lut": (
            r"lutyuv="
            r"y='clip(if(gt(val\,200)\,200+(val-200)*0.52\,if(lt(val\,48)\,val*0.94\,val))\,16\,235)':"
            r"u='clip(if(lt(val\,128)\,val-2\,val-1)\,16\,240)':"
            r"v='clip(if(gt(val\,148)\,148+(val-148)*0.86\,val+2)\,16\,240)'"
        ),
        "accent": (240, 188, 74, 255),
        "accent_hex": "#F0BC4A",
        "hl": (255, 214, 102, 255),
        "brand_txt": (248, 232, 192, 240),
        "vig_max": 88,
        "vig_start": 0.68,
    },
    "marfim_limpo": {
        "eq": "eq=contrast=1.08:saturation=1.04:brightness=0.010:gamma=1.04",
        "lut": (
            r"lutyuv="
            r"y='clip(if(gt(val\,202)\,202+(val-202)*0.55\,if(lt(val\,46)\,val*0.95\,val))\,16\,235)':"
            r"u='clip(val\,16\,240)':"
            r"v='clip(if(gt(val\,145)\,145+(val-145)*0.88\,val)\,16\,240)'"
        ),
        "accent": (228, 232, 240, 255),
        "accent_hex": "#E4E8F0",
        "hl": (255, 255, 255, 255),
        "brand_txt": (244, 246, 250, 240),
        "vig_max": 76,
        "vig_start": 0.72,
    },
    "bronze_noite": {
        "eq": "eq=contrast=1.12:saturation=1.06:brightness=-0.004:gamma=0.98",
        "lut": (
            r"lutyuv="
            r"y='clip(if(gt(val\,192)\,192+(val-192)*0.48\,if(lt(val\,56)\,val*0.90\,val))\,16\,235)':"
            r"u='clip(val-1\,16\,240)':"
            r"v='clip(if(gt(val\,146)\,146+(val-146)*0.85\,val+2)\,16\,240)'"
        ),
        "accent": (217, 164, 90, 255),
        "accent_hex": "#D9A45A",
        "hl": (246, 198, 120, 255),
        "brand_txt": (240, 218, 178, 240),
        "vig_max": 112,
        "vig_start": 0.58,
    },
}


def _preset_estoico():
    return ESTOICO_PRESETS.get(ESTOICO_STYLE, ESTOICO_PRESETS["ouro_solar"])

# Agenda (4 ofertas/dia + 12h enquete + 13h41 + domingo 20h15)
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
ARQ_ESTOICO_JOBS = "/tmp/magnum_estoico_jobs.json"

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
# DETECCAO DE DEPENDENCIAS DE VIDEO (DIAGNOSTICO EXATO)
# ==============================================================================
_DEP_ERROS = {}
_FFMPEG_EXE = None
_HAS_EDGE_TTS = False
_HAS_PILLOW = False

try:
    import edge_tts  # noqa: F401

    _HAS_EDGE_TTS = True
except Exception as exc:
    _DEP_ERROS["edge-tts"] = f"{type(exc).__name__}: {str(exc)[:100]}"

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps  # noqa: F401

    _HAS_PILLOW = True
except Exception as exc:
    _DEP_ERROS["Pillow"] = f"{type(exc).__name__}: {str(exc)[:100]}"

try:
    import imageio_ffmpeg

    _FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
except Exception as exc:
    _DEP_ERROS["imageio-ffmpeg"] = f"{type(exc).__name__}: {str(exc)[:100]}"
    _sys_ff = shutil.which("ffmpeg")
    if _sys_ff:
        _FFMPEG_EXE = _sys_ff
    else:
        _DEP_ERROS["ffmpeg_exe"] = "nao encontrado no PATH"

# ==============================================================================
# ESTADO GLOBAL EM MEMORIA (THREAD-SAFE)
# ==============================================================================
STATE_LOCK = threading.Lock()
SCRAPINGANT_LOCK = threading.Lock()
VIDEO_LOCK = threading.Lock()
MEDIA_LOCK = threading.Lock()
_PUBLIC_MEDIA = {}  # token -> {"path": str, "expires_at": float}
_AMAZON_SESSION = None
_AMAZON_COOKIE_TS = 0.0

BOOT_DT = datetime.now(BRT)
ESTADO = {
    "boot_str": BOOT_DT.strftime("%d/%m %H:%M:%S BRT"),
    "boot_date": BOOT_DT.strftime("%d/%m/%Y"),
    "ultimo_ciclo": "aguardando",
    "auto_ping_str": "iniciando",
    "erro_scraper": "nenhum",
    "ultimo_erro": "nenhum",
    "ultimo_short": "nenhum",
    "ultimo_estoico": "nenhum",
    "etapa_estoico": "livre",
    "etapa_estoico_ts": "",
    "aguardando_sugestao_job": "",
    "aguardando_sugestao_ts": 0.0,
    "gemini_cooldown_until": 0.0,
    "proxies": {
        "scrapingant": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "zenrows": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "scrapedo": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
        "scraperapi": {"cooldown_until": 0.0, "status": "nao_configurado", "usos": 0},
    },
    "alertas_proxy_hoje": {},
}


def _obter_upload_token():
    if UPLOAD_TOKEN_ENV:
        return UPLOAD_TOKEN_ENV, "env"
    if TELEGRAM_TOKEN:
        base = f"{TELEGRAM_TOKEN}:{ADMIN_CHAT_ID}:magnum_upload_v1".encode("utf-8")
        tok = hmac.new(TELEGRAM_TOKEN.encode("utf-8"), base, hashlib.sha256).hexdigest()[:32]
        return tok, "derivado"
    return "", "nao_configurado"


def _url_upload_web():
    tok, _ = _obter_upload_token()
    if not tok:
        return ""
    return f"{RENDER_EXTERNAL_URL}/upload?k={urllib.parse.quote(tok)}"


def _url_download_estoico(job_id):
    tok, _ = _obter_upload_token()
    if not tok or not job_id:
        return ""
    return (
        f"{RENDER_EXTERNAL_URL}/download/{urllib.parse.quote(str(job_id))}"
        f"?k={urllib.parse.quote(tok)}"
    )


def _token_upload_valido(candidato):
    tok_ok, _ = _obter_upload_token()
    if not tok_ok or not candidato:
        return False
    return hmac.compare_digest(str(tok_ok), str(candidato))


def _definir_etapa_estoico(etapa, avisar_msg=None):
    ts_s = agora_brt().strftime("%H:%M:%S")
    with STATE_LOCK:
        ESTADO["etapa_estoico"] = str(etapa)
        ESTADO["etapa_estoico_ts"] = ts_s
    if avisar_msg:
        try:
            enviar_mensagem_privada(avisar_msg)
        except Exception:
            pass


def _mascarar_segredo(texto):
    s = str(texto or "")
    _up_tok, _ = _obter_upload_token()
    for seg in (
        _up_tok,
        UPLOAD_TOKEN_ENV,
        TELEGRAM_TOKEN,
        GEMINI_API_KEY,
        YOUTUBE_API_KEY,
        YT_CLIENT_SECRET,
        YT_ACHADOS_REFRESH_TOKEN,
        YT_ESTOICO_REFRESH_TOKEN,
        SCRAPINGANT_API_KEY,
        ZENROWS_API_KEY,
        SCRAPEDO_TOKEN,
        SCRAPER_API_KEY,
        FB_ESTOICO_PAGE_TOKEN,
        IG_ACCESS_TOKEN,
        TIKTOK_CLIENT_SECRET,
        TIKTOK_REFRESH_TOKEN,
    ):
        if seg and len(seg) >= 8 and seg in s:
            s = s.replace(seg, "***")
    return s


def _registrar_midia_temporaria(caminho_mp4, ttl_seg=900):
    tok = secrets.token_urlsafe(24)
    with MEDIA_LOCK:
        agora = time.time()
        for k in list(_PUBLIC_MEDIA.keys()):
            if _PUBLIC_MEDIA[k]["expires_at"] < agora:
                _PUBLIC_MEDIA.pop(k, None)
        _PUBLIC_MEDIA[tok] = {"path": caminho_mp4, "expires_at": agora + ttl_seg}
    return tok, f"{RENDER_EXTERNAL_URL}/media/{tok}.mp4"


def _remover_midia_temporaria(tok):
    with MEDIA_LOCK:
        _PUBLIC_MEDIA.pop(tok, None)


def _obter_midia_temporaria(tok):
    with MEDIA_LOCK:
        info = _PUBLIC_MEDIA.get(tok)
        if not info:
            return None
        if time.time() > info["expires_at"]:
            _PUBLIC_MEDIA.pop(tok, None)
            return None
        p = info["path"]
        return p if p and os.path.exists(p) else None


def _status_deps_achados():
    faltam = []
    if not _HAS_EDGE_TTS:
        faltam.append("edge-tts")
    if not _HAS_PILLOW:
        faltam.append("Pillow")
    if not _FFMPEG_EXE:
        faltam.append("ffmpeg")
    return "ok" if not faltam else f"faltando({','.join(faltam)})"


def _status_deps_estoico():
    faltam = []
    if not _HAS_PILLOW:
        faltam.append("Pillow")
    if not _FFMPEG_EXE:
        faltam.append("ffmpeg")
    return "ok" if not faltam else f"faltando({','.join(faltam)})"


def _status_yt(canal):
    token = YT_ACHADOS_REFRESH_TOKEN if canal == "achados" else YT_ESTOICO_REFRESH_TOKEN
    priv = YT_PRIVACY_STATUS if canal == "achados" else YT_ESTOICO_PRIVACY
    if YT_CLIENT_ID and YT_CLIENT_SECRET and token:
        return f"oauth_ok({priv})"
    if YOUTUBE_API_KEY:
        return "so_api_key_falta_oauth"
    return "nao_configurado"


def _status_ig():
    if IG_USER_ID and IG_ACCESS_TOKEN:
        return "ok"
    return "nao_configurado"


def _status_fb_estoico():
    if FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN:
        return "ok"
    return "nao_configurado"


def _status_tiktok():
    if TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN:
        return "ok(inbox)"
    return "nao_configurado"


def inicializar_status_proxies():
    with STATE_LOCK:
        mapa = {
            "scrapingant": bool(SCRAPINGANT_API_KEY),
            "zenrows": bool(ZENROWS_API_KEY),
            "scrapedo": bool(SCRAPEDO_TOKEN),
            "scraperapi": bool(SCRAPER_API_KEY),
        }
        for nome, ativo in mapa.items():
            ESTADO["proxies"][nome]["status"] = "pronto" if ativo else "nao_configurado"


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
            "shorts": 0,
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
    limpo = _mascarar_segredo(msg)[:180]
    with STATE_LOCK:
        ESTADO["ultimo_erro"] = f"{agora_brt().strftime('%d/%m %H:%M')} - {limpo}"


def _resumir_erro_api(texto, limite=70):
    if not texto:
        return ""
    t = _mascarar_segredo(re.sub(r"\s+", " ", str(texto)).strip())
    try:
        j = json.loads(t)
        if isinstance(j, dict):
            det = j.get("detail") or j.get("message") or j.get("code") or j.get("error")
            if det:
                return str(det)[:limite]
    except Exception:
        pass
    return t[:limite]


# ==============================================================================
# TELEGRAM API (TEXTO, VIDEO E BOTOES COMPACTOS)
# ==============================================================================
def telegram_api(metodo, payload=None, timeout=20):
    if not TELEGRAM_TOKEN:
        return {"ok": False, "description": "TELEGRAM_TOKEN ausente"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        r = requests.post(url, json=payload or {}, timeout=timeout)
        return r.json()
    except Exception as exc:
        return {"ok": False, "description": _mascarar_segredo(exc)}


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


def enviar_video_telegram(chat_id, caminho_mp4, caption="", reply_markup=None):
    if not TELEGRAM_TOKEN or not os.path.exists(caminho_mp4):
        return {"ok": False, "description": "arquivo_ou_token_ausente"}
    tam = os.path.getsize(caminho_mp4)
    if tam > 49 * 1024 * 1024:
        return {"ok": False, "description": "video_maior_que_50mb"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendVideo"
    data = {
        "chat_id": str(chat_id),
        "caption": caption[:1024],
        "parse_mode": "HTML",
        "supports_streaming": "true",
    }
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    try:
        with open(caminho_mp4, "rb") as f:
            r = requests.post(
                url,
                data=data,
                files={"video": (os.path.basename(caminho_mp4), f, "video/mp4")},
                timeout=120,
            )
        res = r.json()
        if not res.get("ok"):
            data.pop("parse_mode", None)
            data["caption"] = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", data["caption"])
            with open(caminho_mp4, "rb") as f:
                r2 = requests.post(
                    url,
                    data=data,
                    files={"video": (os.path.basename(caminho_mp4), f, "video/mp4")},
                    timeout=120,
                )
            res = r2.json()
        return res
    except Exception as exc:
        return {"ok": False, "description": _mascarar_segredo(exc)}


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
        f"⚠️ <b>Alerta Proxy ({_esc(provedor)}):</b> {_esc(motivo)}\n"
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


def montar_botoes_oferta(link_afiliado, texto_zap, oferta=None):
    if oferta:
        resumo_curto = (
            f"{oferta['titulo'][:75]} - {formatar_brl(oferta['preco'])} ({oferta['loja']})\n"
            f"{oferta['link']}\n#publicidade"
        )
    else:
        resumo_curto = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", texto_zap)
    copy_str = resumo_curto[:250].strip()
    if len(copy_str) < 1:
        copy_str = link_afiliado[:250]

    wa_base = resumo_curto[:420].strip()
    wa_enc = urllib.parse.quote(wa_base)
    while len(wa_enc) > 880 and len(wa_base) > 40:
        wa_base = wa_base[:-20].rstrip()
        wa_enc = urllib.parse.quote(wa_base)
    link_share = f"https://wa.me/?text={wa_enc}"

    return {
        "inline_keyboard": [
            [{"text": "🛒 Abrir Oferta na Loja", "url": link_afiliado}],
            [
                {"text": "📋 Copiar (1 toque)", "copy_text": {"text": copy_str}},
                {"text": "📲 Enviar no Whats", "url": link_share},
            ],
            [{"text": "📣 Canal WhatsApp", "url": CANAL_WHATSAPP_URL}],
        ]
    }


def montar_botao_upload_web(texto="📤 Subir Vídeo Original (até 200 MB)"):
    url = _url_upload_web()
    if not url:
        return None
    return {"inline_keyboard": [[{"text": texto, "url": url}]]}


def montar_botoes_estoico_revisao(job_id):
    linhas = []
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])
    linhas.append([
        {"text": "✅ Aprovar Vídeo", "callback_data": f"est_apr:{job_id}"},
        {"text": "✏️ Sugerir Mudança", "callback_data": f"est_sug:{job_id}"},
    ])
    linhas.append([{"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"}])
    return {"inline_keyboard": linhas}


def montar_botoes_estoico_publicar(job_id, legenda_copia):
    copy_str = (legenda_copia or "Dom Oliver | Estoicismo #shorts #estoicismo")[:250].strip()
    linhas = [
        [{"text": "🚀 Publicar em TODAS (YT · IG · FB · TT)", "callback_data": f"est_all:{job_id}"}],
        [
            {"text": "▶️ YouTube", "callback_data": f"est_yt:{job_id}"},
            {"text": "📸 Instagram", "callback_data": f"est_ig:{job_id}"},
        ],
        [
            {"text": "📘 Facebook", "callback_data": f"est_fb:{job_id}"},
            {"text": "🎵 TikTok (Inbox)", "callback_data": f"est_tt:{job_id}"},
        ],
    ]
    linha_util = [{"text": "📋 Copiar", "copy_text": {"text": copy_str}}]
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linha_util.append({"text": "⬇️ Baixar", "url": dl_url})
    linhas.append(linha_util)
    linhas.append([
        {"text": "↩️ Revisão", "callback_data": f"est_rev:{job_id}"},
        {"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"},
    ])
    return {"inline_keyboard": linhas}


def montar_botoes_estoico(job_id, legenda_copia, aprovado=False):
    if aprovado:
        return montar_botoes_estoico_publicar(job_id, legenda_copia)
    return montar_botoes_estoico_revisao(job_id)


# ==============================================================================
# CAMADA MULTI-PROXY GRATUITA R$ 0 (ScrapingAnt -> ZenRows -> Scrape.do -> ScraperAPI)
# ==============================================================================
def _proxy_em_cooldown(nome):
    with STATE_LOCK:
        p = ESTADO["proxies"].get(nome, {})
        return time.time() < p.get("cooldown_until", 0.0)


def _marcar_proxy_erro(nome, status_code, detalhe=""):
    agora = time.time()
    cd = 1800 if status_code in (401, 402, 403) else 900
    with STATE_LOCK:
        p = ESTADO["proxies"][nome]
        p["cooldown_until"] = agora + cd
        p["status"] = f"cooldown_{status_code}"
        ESTADO["erro_scraper"] = f"{nome} HTTP {status_code} ({detalhe[:60]})"
    if status_code in (401, 402, 403):
        alerta_proxy_privado(nome, f"HTTP {status_code} ({detalhe[:80]})")


def _marcar_proxy_ok(nome):
    with STATE_LOCK:
        p = ESTADO["proxies"][nome]
        p["status"] = "ok"
        p["usos"] = p.get("usos", 0) + 1
        p["cooldown_until"] = 0.0


def _chamar_scrapingant(url, loja="", use_browser=False):
    if not SCRAPINGANT_API_KEY or _proxy_em_cooldown("scrapingant"):
        return None, "indisponivel"
    if loja == "amazon":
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
            return None, f"scrapingant_exc:{_mascarar_segredo(exc)[:45]}"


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
        return None, f"zenrows_exc:{_mascarar_segredo(exc)[:45]}"


def _chamar_scrapedo(url, loja=""):
    if not SCRAPEDO_TOKEN or _proxy_em_cooldown("scrapedo"):
        return None, "indisponivel"
    params = {"token": SCRAPEDO_TOKEN, "url": url}
    try:
        r = requests.get("https://api.scrape.do/", params=params, timeout=25)
        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                return None, f"scrapedo_{bloq}"
            _marcar_proxy_ok("scrapedo")
            return r.text, "ok"
        if r.status_code in (401, 402, 403, 429):
            _marcar_proxy_erro("scrapedo", r.status_code, _resumir_erro_api(r.text, 55))
        return None, f"scrapedo_http_{r.status_code}"
    except Exception as exc:
        return None, f"scrapedo_exc:{_mascarar_segredo(exc)[:45]}"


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
        return None, f"scraperapi_exc:{_mascarar_segredo(exc)[:45]}"


def _obter_amazon_session():
    global _AMAZON_SESSION, _AMAZON_COOKIE_TS
    if _AMAZON_SESSION is None:
        _AMAZON_SESSION = requests.Session()
    if time.time() - _AMAZON_COOKIE_TS > 1800:
        try:
            _AMAZON_SESSION.get(
                "https://www.amazon.com.br/", headers=_headers_desktop(), timeout=12
            )
            _AMAZON_COOKIE_TS = time.time()
        except Exception:
            pass
    return _AMAZON_SESSION


def _chamar_direto(url, loja=""):
    try:
        if loja == "amazon":
            sess = _obter_amazon_session()
            r = sess.get(url, headers=_headers_desktop(), timeout=15, allow_redirects=True)
            if r.status_code == 503:
                time.sleep(2.5)
                r = sess.get(url, headers=_headers_desktop(), timeout=15, allow_redirects=True)
        else:
            r = requests.get(url, headers=_headers_desktop(), timeout=15, allow_redirects=True)

        if r.status_code == 200:
            bloq = eh_pagina_bloqueio(r.text, loja)
            if bloq:
                return None, f"direto_{bloq}"
            return r.text, "ok"
        return None, f"direto_http_{r.status_code}"
    except Exception as exc:
        return None, f"direto_exc:{_mascarar_segredo(exc)[:45]}"


def baixar_html_inteligente(url, loja="", permitir_browser_js=False):
    trilha = []
    if loja == "amazon":
        html_ok, mot = _chamar_direto(url, loja)
        if html_ok:
            return html_ok, "direto"
        trilha.append(mot)

    for nome, fn in (
        ("scrapingant", lambda: _chamar_scrapingant(url, loja, use_browser=False)),
        ("zenrows", lambda: _chamar_zenrows(url, loja)),
        ("scrapedo", lambda: _chamar_scrapedo(url, loja)),
        ("scraperapi", lambda: _chamar_scraperapi(url, loja)),
    ):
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
# SCRAPERS DAS LOJAS (PARSERS ROBUSTOS + FALLBACK JSON-LD)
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
    return (
        f"{url_bruta}{sep}utm_source=afiliado"
        f"&utm_campaign={urllib.parse.quote(LOJA_MECANICO_ID)}"
    )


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
        chave_id = (
            f"ml_{mlb.group(1).replace('-', '')}" if mlb else f"ml_{idx}_{hash(href) & 0xFFFF}"
        )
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
            break

    if not itens:
        for sc in soup.select('script[type="application/ld+json"]'):
            if not sc.string:
                continue
            try:
                data = json.loads(sc.string)
            except Exception:
                continue
            pilha = [data]
            while pilha and len(itens) < 10:
                atual = pilha.pop()
                if isinstance(atual, list):
                    pilha.extend(atual)
                elif isinstance(atual, dict):
                    tipo = str(atual.get("@type", "")).lower()
                    if tipo == "product" and atual.get("name"):
                        offers = atual.get("offers") or {}
                        if isinstance(offers, list) and offers:
                            offers = offers[0]
                        preco = limpar_preco(str(offers.get("price") or ""))
                        href = str(offers.get("url") or atual.get("url") or "")
                        if href.startswith("/"):
                            href = "https://www.lojadomecanico.com.br" + href
                        img = atual.get("image") or ""
                        if isinstance(img, list):
                            img = img[0] if img else ""
                        if preco > 0 and href:
                            itens.append(
                                {
                                    "id": f"mec_ld_{len(itens)}_{hash(href) & 0xFFFF}",
                                    "loja": "Loja do Mecânico",
                                    "titulo": str(atual["name"])[:140],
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
                        pilha.extend(v for v in atual.values() if isinstance(v, (dict, list)))

    if not itens:
        vistos = set()
        for a in soup.select('a[href*="/produto/"]'):
            href = (a.get("href") or "").strip()
            if href.startswith("/"):
                href = "https://www.lojadomecanico.com.br" + href
            if not href or href in vistos:
                continue
            pai = a.parent.parent if a.parent and a.parent.parent else a.parent
            txt_bloco = pai.get_text(" ", strip=True) if pai else a.get_text(" ", strip=True)
            m_p = re.search(r"R\$\s*[\d.,]+", txt_bloco)
            preco = limpar_preco(m_p.group(0) if m_p else "")
            titulo = (a.get("title") or a.get_text(" ", strip=True)).strip()
            if len(titulo) < 8 or preco <= 0:
                continue
            vistos.add(href)
            img_el = pai.select_one("img") if pai else None
            img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""
            itens.append(
                {
                    "id": f"mec_a_{len(itens)}_{hash(href) & 0xFFFF}",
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
# COBERTURA IA (GEMINI COM FALLBACK DETERMINISTICO)
# ==============================================================================
def _chamar_gemini_com_diag(
    prompt_txt,
    max_tokens=260,
    temperature=0.5,
    inline_audio_path=None,
    timeout=30,
    response_json=False,
    modelos_override=None,
    retries_transiente=0,
):
    if not GEMINI_API_KEY:
        return None, "GEMINI_API_KEY_ausente"
    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return None, "gemini_cooldown_429"
    parts = [{"text": prompt_txt}]
    if inline_audio_path and os.path.exists(inline_audio_path):
        try:
            with open(inline_audio_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            parts.append({"inline_data": {"mime_type": "audio/mp3", "data": b64}})
        except Exception as exc:
            msg = f"audio_read:{str(exc)[:60]}"
            registrar_ultimo_erro(f"Gemini {msg}")
            return None, msg

    modelos = list(modelos_override) if modelos_override else [
        "gemini-4-hydrogen",
        "gemini-3.5-flash-lite",
    ]
    gen_cfg = {"temperature": temperature, "maxOutputTokens": max_tokens}
    if response_json:
        gen_cfg["responseMimeType"] = "application/json"

    ultimo_mot = "sem_resposta"
    esperas = (4, 9, 15)
    for mod in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"
        body = {"contents": [{"parts": parts}], "generationConfig": gen_cfg}
        tentativas = max(1, int(retries_transiente) + 1)
        for tent in range(tentativas):
            try:
                r = requests.post(url, json=body, timeout=timeout)
                if r.status_code == 200:
                    data = r.json()
                    cands = data.get("candidates") or []
                    if cands:
                        partes = cands[0].get("content", {}).get("parts", [])
                        txt = "".join(p.get("text", "") for p in partes).strip()
                        if txt:
                            return txt, "ok"
                    ultimo_mot = f"{mod}:resposta_vazia"
                    break
                if r.status_code == 429:
                    with STATE_LOCK:
                        ESTADO["gemini_cooldown_until"] = time.time() + 900
                    ultimo_mot = f"{mod}_HTTP_429"
                    registrar_ultimo_erro(f"Gemini ({mod}) HTTP 429 - cooldown 15m")
                    break
                ultimo_mot = f"{mod}_HTTP_{r.status_code}"
                registrar_ultimo_erro(f"Gemini ({mod}) HTTP {r.status_code}")
                if r.status_code in (500, 502, 503, 504) and tent + 1 < tentativas:
                    time.sleep(esperas[min(tent, len(esperas) - 1)])
                    continue
                break
            except Exception as exc:
                ultimo_mot = f"{mod}:{_mascarar_segredo(exc)[:55]}"
                registrar_ultimo_erro(f"Gemini ({mod}) {_mascarar_segredo(exc)[:100]}")
                eh_trans = any(
                    s in str(exc).lower() for s in ("timed out", "timeout", "connection", "reset", "temporar")
                )
                if eh_trans and tent + 1 < tentativas:
                    time.sleep(esperas[min(tent, len(esperas) - 1)])
                    continue
                break
    return None, ultimo_mot


def chamar_gemini(
    prompt_txt,
    max_tokens=260,
    temperature=0.5,
    inline_audio_path=None,
    timeout=30,
    response_json=False,
    modelos_override=None,
    retries_transiente=0,
):
    txt, _ = _chamar_gemini_com_diag(
        prompt_txt,
        max_tokens=max_tokens,
        temperature=temperature,
        inline_audio_path=inline_audio_path,
        timeout=timeout,
        response_json=response_json,
        modelos_override=modelos_override,
        retries_transiente=retries_transiente,
    )
    return txt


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
