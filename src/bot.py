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


# ==============================================================================
# ROTEIRO PERSUASIVO DE PROPAGANDA (ANTI-FABRICACAO + CONAR)
# ==============================================================================
def gerar_roteiro_short_achados(oferta):
    preco_txt = formatar_brl(oferta["preco"])
    nome_curto = re.sub(r"\s+", " ", str(oferta["titulo"])).strip()[:58]
    desc = int(oferta.get("desconto_pct", 0) or 0)
    preco_ant = float(oferta.get("preco_antigo", 0) or 0)
    benef = [str(b) for b in (oferta.get("beneficios") or []) if b]

    ganchos = [
        f"Espera! Olha o preço desse {nome_curto.split()[0]} agora.",
        "Antes de comprar mais caro, segura 15 segundos.",
        "Achado direto na loja oficial pra você economizar tempo.",
    ]
    gancho = random.choice(ganchos)

    if preco_ant > oferta["preco"] and desc >= 5:
        trecho_desc = f" Caiu de {formatar_brl(preco_ant)} para {preco_txt}, {desc} por cento de diferença."
    else:
        trecho_desc = f" Encontrado por {preco_txt} na {oferta['loja']}."

    trecho_benef = f" Destaque real do anúncio: {benef[0]}." if benef else ""
    base_narra = (
        f"{gancho} {nome_curto}.{trecho_desc}{trecho_benef} "
        "Quer o link seguro? Confere no perfil do canal Achados Magnum e entra no Telegram ou WhatsApp. "
        "Publicidade: link de afiliado."
    )

    narracao = base_narra
    if GEMINI_API_KEY:
        prompt = (
            "Escreva um roteiro FALADO em Portugues-BR para Short de 18 a 25 segundos (max 55 palavras).\n"
            "Sem emojis, sem hashtags, sem markdown, apenas o texto corrido para narracao.\n"
            "REGRAS DURAS: comece com um gancho forte nos primeiros 2 segundos; "
            "NUNCA invente frete gratis, cupom, estoque acabando, garantia ou desconto falso.\n"
            "Termine com chamada para o perfil/Telegram Achados Magnum e a frase exata: "
            "'Publicidade: link de afiliado.'\n"
            f"Produto: {nome_curto}\n"
            f"Loja: {oferta['loja']}\n"
            f"Preco real: {preco_txt}\n"
            f"Preco anterior visivel: {formatar_brl(preco_ant) if preco_ant > oferta['preco'] else 'nao informado'}\n"
            f"Desconto real visivel: {desc if preco_ant > oferta['preco'] else 0}%\n"
            f"Beneficios reais no anuncio: {' | '.join(benef) if benef else 'nenhum'}\n"
        )
        ia = chamar_gemini(prompt, max_tokens=180, temperature=0.55)
        if ia and 12 <= len(ia.split()) <= 75:
            ia_limpo = re.sub(r"[#*`]+", "", ia).strip()
            if "publicidade" not in ia_limpo.lower():
                ia_limpo = ia_limpo.rstrip(".") + ". Publicidade: link de afiliado."
            narracao = ia_limpo

    titulo_yt = f"{nome_curto[:68]} por {preco_txt} #shorts"[:100]
    desc_yt = (
        f"{oferta['titulo']}\n"
        f"Preço conferido na coleta: {preco_txt} ({oferta['loja']})\n"
        + (f"Preço anterior exibido: {formatar_brl(preco_ant)} (-{desc}%)\n" if preco_ant > oferta["preco"] and desc > 0 else "")
        + ("\n".join(f"• {b}" for b in benef) + "\n" if benef else "")
        + "\n📲 Links clicáveis ficam no PERFIL do canal Achados Magnum:\n"
        f"• Telegram 24h: {CANAL_TELEGRAM_URL}\n"
        f"• WhatsApp: {CANAL_WHATSAPP_URL}\n\n"
        f"{AVISO_CONAR}\n"
        "#shorts #achadosmagnum #ofertas #publicidade"
    )
    return {"narracao": narracao, "titulo_yt": titulo_yt, "desc_yt": desc_yt}


# ==============================================================================
# UTILITARIOS DE MIDIA (FFMPEG + PILLOW) - BAIXA RAM (512 MB RENDER FREE)
# ==============================================================================
def _carregar_fonte(tamanho):
    candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]
    for path in candidatos:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, tamanho)
            except Exception:
                pass
    return ImageFont.load_default()


def _quebrar_linhas(draw, texto, fonte, max_largura):
    palavras = (texto or "").split()
    if not palavras:
        return []
    linhas = []
    atual = palavras[0]
    for p in palavras[1:]:
        teste = atual + " " + p
        box = draw.textbbox((0, 0), teste, font=fonte)
        if (box[2] - box[0]) <= max_largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    return linhas


def _duracao_midia(caminho):
    if not _FFMPEG_EXE or not os.path.exists(caminho):
        return 0.0
    try:
        proc = subprocess.run(
            [_FFMPEG_EXE, "-hide_banner", "-i", caminho],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        txt = proc.stderr.decode("utf-8", errors="ignore")
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def _inspecionar_midia(caminho):
    info = {"dur": 0.0, "has_audio": False, "codec": "", "w": 0, "h": 0, "fps": 0.0}
    if not _FFMPEG_EXE or not os.path.exists(caminho):
        return info
    try:
        proc = subprocess.run(
            [_FFMPEG_EXE, "-hide_banner", "-i", caminho],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=25,
        )
        txt = proc.stderr.decode("utf-8", errors="ignore")
        m_d = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", txt)
        if m_d:
            info["dur"] = int(m_d.group(1)) * 3600 + int(m_d.group(2)) * 60 + float(m_d.group(3))
        info["has_audio"] = bool(re.search(r"Stream #\d+:\d+.*?:\s*Audio:", txt))
        for ln in txt.splitlines():
            if "Video:" in ln:
                mc = re.search(r"Video:\s*([a-zA-Z0-9_]+)", ln)
                if mc:
                    info["codec"] = mc.group(1).lower()
                mr = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:\s|,|\[)", ln)
                if mr:
                    info["w"] = int(mr.group(1))
                    info["h"] = int(mr.group(2))
                mf = re.search(r"(\d+(?:\.\d+)?)\s*fps", ln)
                if mf:
                    info["fps"] = float(mf.group(1))
                break
    except Exception:
        pass
    return info


def _tem_stream_audio(caminho):
    return bool(_inspecionar_midia(caminho).get("has_audio"))


def _dividir_segmentos_longos(segs, max_dur=ESTOICO_MAX_SEG_DUR):
    """Divide trechos continuos longos em chunks <= max_dur para alternar close e evitar timeout."""
    saida = []
    for a, b in segs:
        dur = b - a
        if dur <= max_dur:
            saida.append((round(a, 2), round(b, 2)))
            continue
        n = max(2, int(math.ceil(dur / max_dur)))
        passo = dur / n
        for i in range(n):
            sa = a + i * passo
            sb = b if i == n - 1 else (a + (i + 1) * passo)
            if sb - sa >= 0.4:
                saida.append((round(sa, 2), round(sb, 2)))
    return saida


def _rodar_silencedetect(caminho_video, duracao_total, noise_db, min_sil, pad):
    proc = subprocess.run(
        [
            _FFMPEG_EXE,
            "-hide_banner",
            "-vn",
            "-i",
            caminho_video,
            "-af",
            f"silencedetect=noise={noise_db}:d={min_sil}",
            "-f",
            "null",
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=90,
    )
    txt = proc.stderr.decode("utf-8", errors="ignore")
    silencios = []
    ini = None
    for linha in txt.splitlines():
        ms = re.search(r"silence_start:\s*([\d.]+)", linha)
        if ms:
            ini = float(ms.group(1))
        me = re.search(r"silence_end:\s*([\d.]+)", linha)
        if me and ini is not None:
            silencios.append((ini, float(me.group(1))))
            ini = None
    if ini is not None:
        silencios.append((ini, duracao_total))
    if not silencios:
        return []
    segs = []
    cursor = 0.0
    for s_ini, s_fim in silencios:
        corte_fim = min(duracao_total, s_ini + pad)
        if corte_fim - cursor >= 0.35:
            segs.append((round(cursor, 2), round(corte_fim, 2)))
        cursor = max(cursor, s_fim - pad)
    if duracao_total - cursor >= 0.35:
        segs.append((round(cursor, 2), round(duracao_total, 2)))
    return segs


def _detectar_segmentos_fala(caminho_video, duracao_total, noise_db="-34dB", min_sil=0.45, pad=0.10, max_segs=20):
    if duracao_total <= 0.5 or not _FFMPEG_EXE:
        return [(0.0, max(duracao_total, 0.5))]
    if not _tem_stream_audio(caminho_video):
        return _dividir_segmentos_longos([(0.0, round(duracao_total, 2))])
    segs = []
    try:
        segs = _rodar_silencedetect(caminho_video, duracao_total, noise_db, min_sil, pad)
        if len(segs) <= 1 and duracao_total > 14.0:
            # Ambiente de carro/AC pode ficar acima de -34dB: tenta corte suave em -28dB
            segs_alt = _rodar_silencedetect(caminho_video, duracao_total, "-28dB", 0.35, 0.12)
            # So aceita se preservar ao menos 55% da fala (evita cortar voz baixa!)
            soma_alt = sum(b - a for a, b in segs_alt)
            if len(segs_alt) > 1 and soma_alt >= duracao_total * 0.55:
                segs = segs_alt
    except Exception:
        segs = []

    if not segs:
        segs = [(0.0, round(duracao_total, 2))]

    mesclados = [segs[0]]
    for a, b in segs[1:]:
        pa, pb = mesclados[-1]
        if a - pb < 0.18:
            mesclados[-1] = (pa, b)
        else:
            mesclados.append((a, b))

    # Se houver muitos micro-cortes, junta os menores gaps em vez de truncar o final da fala!
    while len(mesclados) > max_segs:
        menor_i = min(range(len(mesclados) - 1), key=lambda i: mesclados[i + 1][0] - mesclados[i][1])
        mesclados[menor_i] = (mesclados[menor_i][0], mesclados[menor_i + 1][1])
        mesclados.pop(menor_i + 1)

    return _dividir_segmentos_longos(mesclados, max_dur=ESTOICO_MAX_SEG_DUR)


def _gerar_tts_edge(texto, caminho_mp3, voz=None):
    import asyncio
    import edge_tts

    vozes = [voz or TTS_VOZ_ACHADOS, "pt-BR-FranciscaNeural"]
    ultimo_exc = None
    for v in vozes:
        try:
            async def _run():
                comm = edge_tts.Communicate(texto, voice=v, rate="+8%")
                await comm.save(caminho_mp3)

            asyncio.run(_run())
            if os.path.exists(caminho_mp3) and os.path.getsize(caminho_mp3) > 800:
                return True, v
        except Exception as exc:
            ultimo_exc = exc
    return False, str(ultimo_exc)[:80]


def _dividir_legendas_tempo(texto, duracao):
    palavras = re.sub(r"\s+", " ", str(texto or "")).strip().split()
    if not palavras or duracao <= 0:
        return []
    blocos = []
    for i in range(0, len(palavras), 4):
        blocos.append(" ".join(palavras[i : i + 4]))
    peso_total = sum(max(len(b), 1) for b in blocos)
    t = 0.0
    saida = []
    for b in blocos:
        dt = duracao * (max(len(b), 1) / peso_total)
        saida.append((round(t, 2), round(min(duracao, t + dt), 2), b))
        t += dt
    return saida


def _baixar_imagem_pillow(url, max_side=680):
    if not url:
        return None
    try:
        r = requests.get(url, headers=_headers_desktop(), timeout=15)
        if r.status_code == 200 and len(r.content) > 1000:
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            im = ImageOps.contain(im, (max_side, max_side))
            return im
    except Exception:
        pass
    return None


def renderizar_short_achados(oferta, roteiro, prefixo_tmp):
    if _status_deps_achados() != "ok":
        return None, _status_deps_achados()

    caminho_mp3 = f"{prefixo_tmp}.mp3"
    caminho_mp4 = f"{prefixo_tmp}.mp4"
    ok_tts, info_tts = _gerar_tts_edge(roteiro["narracao"], caminho_mp3)
    if not ok_tts:
        return None, f"tts_erro:{info_tts}"

    dur = _duracao_midia(caminho_mp3)
    if dur < 2.0:
        dur = max(6.0, len(roteiro["narracao"].split()) * 0.42)
    dur = min(dur, 42.0)

    W, H, FPS = 720, 1280, 20
    total_frames = max(int(math.ceil(dur * FPS)), FPS * 4)
    legendas = _dividir_legendas_tempo(roteiro["narracao"], dur)

    img_prod = _baixar_imagem_pillow(oferta.get("imagem", ""), max_side=600)
    f_topo = _carregar_fonte(34)
    f_tit = _carregar_fonte(36)
    f_preco = _carregar_fonte(64)
    f_loja = _carregar_fonte(28)
    f_leg = _carregar_fonte(38)
    f_conar = _carregar_fonte(22)

    fundo = Image.new("RGB", (W, H), (14, 18, 28))
    draw_f = ImageDraw.Draw(fundo)
    draw_f.rectangle([0, 0, W, 118], fill=(214, 148, 24))
    draw_f.text((W // 2, 59), "ACHADOS MAGNUM", fill=(12, 14, 20), font=f_topo, anchor="mm")
    draw_f.text(
        (W // 2, H - 48),
        "#publicidade · Link de afiliado",
        fill=(185, 195, 210),
        font=f_conar,
        anchor="mm",
    )

    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, W - 80)[:2]
    y_t = 165
    for ln in tit_linhas:
        draw_f.text((W // 2, y_t), ln, fill=(248, 250, 252), font=f_tit, anchor="mm")
        y_t += 46

    draw_f.rounded_rectangle([54, 780, W - 54, 935], radius=22, fill=(24, 31, 48), outline=(214, 148, 24), width=4)
    draw_f.text((W // 2, 838), formatar_brl(oferta["preco"]), fill=(255, 204, 77), font=f_preco, anchor="mm")
    info_extra = oferta["loja"]
    if oferta.get("preco_antigo", 0) > oferta["preco"] and oferta.get("desconto_pct", 0) >= 5:
        info_extra += f" · -{oferta['desconto_pct']}% OFF"
    draw_f.text((W // 2, 900), info_extra, fill=(210, 220, 232), font=f_loja, anchor="mm")

    caixa_x, caixa_y, caixa_w, caixa_h = 90, 255, W - 180, 495
    if img_prod is None:
        draw_f.rounded_rectangle(
            [caixa_x, caixa_y, caixa_x + caixa_w, caixa_y + caixa_h],
            radius=28,
            fill=(30, 38, 56),
            outline=(214, 148, 24),
            width=3,
        )
        draw_f.text((W // 2, caixa_y + caixa_h // 2), "OFERTA\nCONFERIDA", fill=(255, 204, 77), font=f_preco, anchor="mm", align="center")

    cmd = [
        _FFMPEG_EXE,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        caminho_mp3,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "24",
        "-threads",
        "1",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-shortest",
        "-movflags",
        "+faststart",
        caminho_mp4,
    ]

    stderr_txt = ""
    try:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        for i in range(total_frames):
            t = i / FPS
            prog = i / max(total_frames - 1, 1)
            frame = fundo.copy()

            if img_prod is not None:
                ease = 0.5 - 0.5 * math.cos(math.pi * prog)
                zoom = 1.0 + (0.16 * ease)
                nw = int(caixa_w * zoom)
                nh = int(caixa_h * zoom)
                base_p = Image.new("RGB", (caixa_w, caixa_h), (255, 255, 255))
                im_fit = ImageOps.contain(img_prod, (caixa_w - 24, caixa_h - 24))
                base_p.paste(im_fit, ((caixa_w - im_fit.width) // 2, (caixa_h - im_fit.height) // 2))
                z_im = base_p.resize((nw, nh), Image.BICUBIC)
                pan_x = int((nw - caixa_w) * (0.18 + 0.64 * ease))
                pan_y = int((nh - caixa_h) * (0.42 + 0.16 * ease))
                crop_p = z_im.crop((pan_x, pan_y, pan_x + caixa_w, pan_y + caixa_h))
                frame.paste(crop_p, (caixa_x, caixa_y))

            leg_txt = ""
            for s, e, txt_l in legendas:
                if s <= t <= e:
                    leg_txt = txt_l
                    break
            if leg_txt:
                d = ImageDraw.Draw(frame)
                linhas_l = _quebrar_linhas(d, leg_txt.upper(), f_leg, W - 96)[:2]
                lh = len(linhas_l) * 48 + 26
                y0 = 1045 - (lh // 2)
                d.rounded_rectangle([38, y0, W - 38, y0 + lh], radius=18, fill=(8, 10, 16))
                yl = y0 + 36
                for ln in linhas_l:
                    d.text((W // 2, yl), ln, fill=(255, 232, 130), font=f_leg, anchor="mm")
                    yl += 48

            try:
                proc.stdin.write(frame.tobytes())
            except BrokenPipeError:
                break

        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        stderr_txt = (proc.stderr.read() if proc.stderr else b"").decode("utf-8", errors="ignore")
        rc = proc.wait(timeout=120)
        if rc != 0 or not os.path.exists(caminho_mp4) or os.path.getsize(caminho_mp4) < 5000:
            return None, f"ffmpeg_rc={rc} {stderr_txt[:140]}"
    except Exception as exc:
        return None, f"render_exc:{str(exc)[:120]}"
    finally:
        if os.path.exists(caminho_mp3):
            try:
                os.remove(caminho_mp3)
            except Exception:
                pass

    return caminho_mp4, "ok"


# ==============================================================================
# ENGINE #2: DOM OLIVER | ESTOICISMO (TURBO ESTUDIO YUV-NATIVO v14.7)
# ==============================================================================
def _formatar_exc_ffmpeg(exc, etapa=""):
    pref = f"{etapa}: " if etapa else ""
    if isinstance(exc, subprocess.TimeoutExpired):
        return f"timeout_{etapa}({int(exc.timeout or 0)}s)" if etapa else f"timeout({int(exc.timeout or 0)}s)"
    if isinstance(exc, subprocess.CalledProcessError):
        err = (exc.stderr or b"").decode("utf-8", errors="ignore") if isinstance(exc.stderr, (bytes, bytearray)) else str(exc.stderr or "")
        err = re.sub(r"\s+", " ", err).strip()[:120]
        return f"rc{exc.returncode}_{etapa}({err})" if err else f"rc{exc.returncode}_{etapa}"
    msg = _mascarar_segredo(str(exc))
    if "ffmpeg" in msg.lower() and "command" in msg.lower():
        return f"{pref}ffmpeg_falha"
    return f"{pref}{msg[:120]}"


def _normalizar_legendas_sync(itens_raw, duracao_video):
    """Converte/normaliza timestamps do Gemini (segundos ou ms), remove sobreposicoes e limita a 60."""
    brutos = []
    max_t = 0.0
    for it in (itens_raw or []):
        if not isinstance(it, dict):
            continue
        try:
            s = float(it.get("s", 0))
            e = float(it.get("e", 0))
        except Exception:
            continue
        t = re.sub(r"\s+", " ", str(it.get("t", "") or "")).strip()
        if not t or s < 0 or e <= s:
            continue
        if len(t) > 90:
            t_c = t[:90]
            esp = t_c.rfind(" ")
            t = t_c[:esp].strip() if esp > 20 else t_c.strip()
        max_t = max(max_t, e)
        brutos.append((s, e, t))

    if not brutos:
        return []

    # Se Gemini devolveu milissegundos acidentalmente (ex.: 42500 para video de 45s)
    fator = 1.0
    if duracao_video > 1.0 and max_t > duracao_video * 3.0:
        fator = 1.0 / 1000.0
        brutos = [(s * fator, e * fator, t) for s, e, t in brutos]
        max_t = max(e for _, e, _ in brutos)

    # Correcao leve de deriva se o ultimo bloco passar mais de 8% da duracao real
    if duracao_video > 2.0 and max_t > duracao_video * 1.08:
        escala = (duracao_video - 0.05) / max_t
        brutos = [(s * escala, e * escala, t) for s, e, t in brutos]

    brutos.sort(key=lambda x: x[0])
    saida = []
    for s, e, t in brutos[:60]:
        s = max(0.0, s)
        if duracao_video > 0.5:
            if s >= duracao_video - 0.08:
                continue
            e = min(e, duracao_video - 0.02)
        if saida and s < saida[-1][1]:
            # Ajusta fim do bloco anterior para zero piscar/sobreposicao
            ps, pe, pt = saida[-1]
            novo_pe = round(max(ps + 0.15, s - 0.02), 2)
            saida[-1] = (ps, novo_pe, pt)
            s = max(s, novo_pe + 0.02)
        if e - s < 0.15:
            e = min(duracao_video - 0.02, s + 0.25) if duracao_video > 0.5 else s + 0.25
        if e > s + 0.08:
            saida.append((round(s, 2), round(e, 2), t))
    return saida


def _limpar_hashtags(tags_raw):
    tags = []
    for t in (tags_raw or []):
        limpa = re.sub(r"[^A-Za-z0-9À-ÿ]", "", str(t or "")).lower()
        if limpa and len(limpa) >= 2 and limpa not in tags:
            tags.append(limpa)
    for fix in ("shorts", "estoicismo", "domoliver"):
        if fix not in tags:
            tags.append(fix)
    return tags[:8]


def _gerar_legendas_e_meta_gemini(caminho_video_cortado, prefixo_tmp, dur_corte=0.0):
    """Transcreve audio POS-CORTE (16kHz mono 24kbps) e gera legendas + titulo + descricao + hashtags em 1 chamada."""
    meta_padrao = {"titulo": "", "descricao": "", "hashtags": [], "diag_legenda": ""}
    if not GEMINI_API_KEY:
        meta_padrao["diag_legenda"] = "GEMINI_API_KEY_ausente"
        return [], meta_padrao
    if not _tem_stream_audio(caminho_video_cortado):
        meta_padrao["diag_legenda"] = "video_sem_audio"
        return [], meta_padrao

    if dur_corte <= 0:
        dur_corte = _inspecionar_midia(caminho_video_cortado).get("dur", 0.0)

    mp3_leve = f"{prefixo_tmp}_aud.mp3"
    try:
        subprocess.run(
            [
                _FFMPEG_EXE,
                "-y",
                "-loglevel",
                "error",
                "-i",
                caminho_video_cortado,
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-b:a",
                "24k",
                mp3_leve,
            ],
            check=True,
            timeout=60,
        )
        if not os.path.exists(mp3_leve) or os.path.getsize(mp3_leve) < 500:
            meta_padrao["diag_legenda"] = "audio_vazio"
            return [], meta_padrao
        if os.path.getsize(mp3_leve) > 4 * 1024 * 1024:
            meta_padrao["diag_legenda"] = "audio_maior_4mb"
            return [], meta_padrao

        dur_txt = f"{dur_corte:.2f}" if dur_corte > 0 else "exata"
        prompt = (
            f"Este audio em Portugues-BR ja esta cortado e tem duracao EXATA de {dur_txt} segundos.\n"
            "Transcreva fielmente (sem inventar frases) em legendas MUITO CURTAS (3 a 4 palavras por bloco, max 30 caracteres), "
            "alinhadas com o momento REAL em que cada fala comeca e termina neste audio (em SEGUNDOS decimais, de 0.0 ate "
            f"{dur_txt}). NUNCA corte palavras.\n"
            "Tambem crie titulo de gancho curto (max 42 caracteres), descricao curta de 2 linhas para Reels/Shorts/TikTok "
            "e ate 6 hashtags sem # (tudo coerente com a fala).\n"
            "Responda APENAS um objeto JSON valido neste formato exato:\n"
            '{"titulo": "...", "descricao": "...", "hashtags": ["estoicismo", "disciplina"], '
            '"legendas": [{"s": 0.0, "e": 1.5, "t": "texto curto falado"}]}\n'
        )
        resp, diag_g = _chamar_gemini_com_diag(
            prompt,
            max_tokens=2600,
            temperature=0.1,
            inline_audio_path=mp3_leve,
            timeout=70,
            response_json=True,
            modelos_override=["gemini-3.5-flash-lite", "gemini-4-hydrogen"],
            retries_transiente=2,
        )
        if not resp:
            meta_padrao["diag_legenda"] = diag_g
            return [], meta_padrao

        parsed = None
        try:
            parsed = json.loads(resp.strip())
        except Exception:
            m_obj = re.search(r"\{.*\}", resp, re.DOTALL)
            if m_obj:
                try:
                    parsed = json.loads(m_obj.group(0))
                except Exception:
                    parsed = None
            if parsed is None:
                m_arr = re.search(r"\[.*\]", resp, re.DOTALL)
                if m_arr:
                    parsed = {"legendas": json.loads(m_arr.group(0))}

        if isinstance(parsed, list):
            parsed = {"legendas": parsed}
        if not isinstance(parsed, dict):
            return [], meta_padrao

        legendas = _normalizar_legendas_sync(parsed.get("legendas") or [], dur_corte)
        meta = {
            "titulo": re.sub(r"\s+", " ", str(parsed.get("titulo") or "")).strip()[:85],
            "descricao": re.sub(r"\s+", " ", str(parsed.get("descricao") or "")).strip()[:400],
            "hashtags": _limpar_hashtags(parsed.get("hashtags") or []),
            "diag_legenda": "ok" if legendas else "json_sem_legendas",
        }
        return legendas, meta
    except Exception as exc:
        registrar_ultimo_erro(f"Legenda Gemini: {str(exc)[:90]}")
        meta_padrao["diag_legenda"] = f"parse_exc:{str(exc)[:50]}"
        return [], meta_padrao
    finally:
        if os.path.exists(mp3_leve):
            try:
                os.remove(mp3_leve)
            except Exception:
                pass


def _criar_png_topo_estudio(caminho_png, largura=720, altura=1280):
    """Vinheta radial ABERTA (sem texto fixo!) assada no PNG para deixar luz solar entrar no rosto."""
    pr = _preset_estoico()
    vig_max = int(pr["vig_max"])
    vig_start = float(pr["vig_start"])
    mw, mh = 90, 160
    alpha_mask = Image.new("L", (mw, mh), 0)
    px = alpha_mask.load()
    cx_m, cy_m = mw / 2.0, mh * 0.44
    for y in range(mh):
        dy = (y - cy_m) / (mh * 0.64)
        for x in range(mw):
            dx = (x - cx_m) / (mw * 0.64)
            dist2 = dx * dx + dy * dy
            vig = max(0.0, min(1.0, (dist2 - vig_start) / 1.05))
            a_vig = int(vig_max * (vig ** 1.45))
            a_topo = int(78 * max(0.0, 1.0 - (y / (mh * 0.11))) ** 1.6)
            a_base = int(105 * max(0.0, (y - mh * 0.82) / (mh * 0.18)) ** 1.5)
            px[x, y] = min(145, max(a_vig, a_topo, a_base))

    mask_full = alpha_mask.resize((largura, altura), Image.BILINEAR)
    im = Image.new("RGBA", (largura, altura), (8, 9, 12, 255))
    im.putalpha(mask_full)
    im.save(caminho_png)


def _criar_png_marca_inicio(caminho_png, titulo_gancho="", largura=720, altura=210):
    """Assinatura 'DOM OLIVER | ESTOICISMO' + manchete de gancho (aparece 0->3.5s e some)."""
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([largura // 2 - 48, 38, largura // 2 + 48, 42], fill=pr["accent"])
    f_marca = _carregar_fonte(21)
    d.text(
        (largura // 2, 64),
        "DOM OLIVER  |  ESTOICISMO",
        fill=pr["brand_txt"],
        font=f_marca,
        anchor="mm",
        stroke_width=2,
        stroke_fill=(0, 0, 0, 190),
    )
    tit = re.sub(r"\s+", " ", str(titulo_gancho or "")).strip()
    ignorar = ("reflexão estoica", "reflexao estoica", "dom oliver")
    if tit and len(tit) >= 4 and not any(tit.lower().startswith(g) for g in ignorar):
        tit_up = tit[:46].upper()
        f_gancho = _carregar_fonte(30)
        linhas_g = _quebrar_linhas(d, tit_up, f_gancho, largura - 110)
        if len(linhas_g) > 2:
            f_gancho = _carregar_fonte(24)
            linhas_g = _quebrar_linhas(d, tit_up, f_gancho, largura - 110)[:2]
        lh = len(linhas_g) * 38 + 22
        y0 = 96
        d.rounded_rectangle([54, y0, largura - 54, y0 + lh], radius=12, fill=(10, 10, 12, 175))
        d.rounded_rectangle([54, y0 + 6, 59, y0 + lh - 6], radius=2, fill=pr["accent"])
        yg = y0 + 30
        for ln in linhas_g:
            d.text((largura // 2, yg), ln, fill=pr["hl"], font=f_gancho, anchor="mm")
            yg += 38
    im.save(caminho_png)


def _criar_png_marca_fim(caminho_png, largura=720, altura=120):
    """Encerramento discreto nos ultimos 3s: marca + CTA 'SIGA @dom_oliver_7'."""
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([120, 14, largura - 120, 106], radius=14, fill=(10, 10, 12, 195))
    d.rounded_rectangle([120, 22, 126, 98], radius=3, fill=pr["accent"])
    f1 = _carregar_fonte(22)
    f2 = _carregar_fonte(24)
    d.text((largura // 2, 42), "DOM OLIVER  |  ESTOICISMO", fill=pr["brand_txt"], font=f1, anchor="mm")
    d.text((largura // 2, 76), f"SIGA  {INSTAGRAM_VITRINE}", fill=pr["hl"], font=f2, anchor="mm")
    im.save(caminho_png)


def _auto_ajustar_fonte_legenda(draw, texto_up, max_largura):
    """Encolhe a fonte ate TODAS as palavras caberem sem NUNCA cortar uma linha ou palavra."""
    for tam in (38, 34, 30, 26, 22):
        f = _carregar_fonte(tam)
        lns = _quebrar_linhas(draw, texto_up, f, max_largura)
        if len(lns) <= 2:
            return f, lns, tam
    f = _carregar_fonte(22)
    return f, _quebrar_linhas(draw, texto_up, f, max_largura), 22


def _criar_png_legenda_estudio(texto, caminho_png, largura=720, altura_faixa=210):
    """Legenda ZERO-corte: auto-ajuste de fonte + stroke nitido + cor assinatura do preset."""
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura_faixa), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    txt_up = re.sub(r"\s+", " ", str(texto or "")).strip().upper()
    if not txt_up:
        im.save(caminho_png)
        return

    fonte, linhas, tam_f = _auto_ajustar_fonte_legenda(d, txt_up, largura - 136)
    if not linhas:
        im.save(caminho_png)
        return

    passo_y = int(tam_f * 1.32)
    todas = [re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w) for ln in linhas for w in ln.split()]
    palavra_dest = max((w for w in todas if len(w) >= 4), key=len, default="")

    altura_caixa = min(altura_faixa - 8, len(linhas) * passo_y + 32)
    y0 = max(4, (altura_faixa - altura_caixa) // 2)
    x0, x1 = 42, largura - 42

    d.rounded_rectangle([x0, y0, x1, y0 + altura_caixa], radius=14, fill=(10, 10, 12, 208))
    d.rounded_rectangle([x0, y0 + 8, x0 + 6, y0 + altura_caixa - 8], radius=3, fill=pr["accent"])

    y = y0 + 16 + passo_y // 2
    for ln in linhas:
        palavras = ln.split()
        espaco_w = max(6, d.textbbox((0, 0), " ", font=fonte)[2])
        larguras = [d.textbbox((0, 0), w, font=fonte)[2] for w in palavras]
        total_w = sum(larguras) + espaco_w * max(len(palavras) - 1, 0)
        cx = max(x0 + 18, (largura - total_w) // 2)
        for w, lw in zip(palavras, larguras):
            w_limpa = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w)
            eh_dest = bool(palavra_dest and w_limpa == palavra_dest)
            cor = pr["hl"] if eh_dest else (250, 250, 248, 255)
            d.text(
                (cx, y),
                w,
                fill=cor,
                font=fonte,
                anchor="lm",
                stroke_width=2,
                stroke_fill=(0, 0, 0, 220),
            )
            cx += lw + espaco_w
        y += passo_y
    im.save(caminho_png)


def _queimar_legendas_em_lotes(
    video_in,
    legendas,
    video_out,
    prefixo_tmp,
    batch_size=ESTOICO_LEG_BATCH,
    titulo_gancho="",
    dur_total=0.0,
):
    """Aplica legendas ZERO-corte em y=910 + assinatura inicio/fim + barra dourada (RAM constante)."""
    pr = _preset_estoico()
    if dur_total <= 0:
        dur_total = _inspecionar_midia(video_in).get("dur", 0.0)
    atual = video_in
    lotes = [legendas[i : i + batch_size] for i in range(0, len(legendas), batch_size)]
    if not lotes:
        lotes = [[]]
    temps_criados = []
    try:
        for b_idx, lote in enumerate(lotes):
            eh_primeiro = b_idx == 0
            eh_ultimo = b_idx == len(lotes) - 1
            destino = video_out if eh_ultimo else f"{prefixo_tmp}_leg_batch_{b_idx}.mp4"
            if not eh_ultimo:
                temps_criados.append(destino)

            inputs = [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", atual]
            ov_filtros = []
            last = "[0:v]"
            in_idx = 1
            lote_pngs = []

            # Legendas na zona segura (y=910)
            for j, (s, e, txt) in enumerate(lote):
                p_png = f"{prefixo_tmp}_leg_{b_idx}_{j}.png"
                _criar_png_legenda_estudio(txt, p_png)
                lote_pngs.append(p_png)
                inputs.extend(["-i", p_png])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=0:{ESTOICO_LEG_Y}:format=yuv420:enable='between(t,{s},{e})'{nxt}"
                )
                last = nxt
                in_idx += 1

            # Assinatura 'DOM OLIVER | ESTOICISMO' + gancho curto no inicio (0 -> 3.5s) e CTA no fim (ultimos 3s)
            if eh_primeiro:
                p_ini = f"{prefixo_tmp}_marca_ini.png"
                _criar_png_marca_inicio(p_ini, titulo_gancho=titulo_gancho)
                lote_pngs.append(p_ini)
                inputs.extend(["-i", p_ini])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=0:0:format=yuv420:enable='between(t,0,3.5)'{nxt}"
                )
                last = nxt
                in_idx += 1

            if eh_ultimo and dur_total >= 4.0:
                p_fim = f"{prefixo_tmp}_marca_fim.png"
                _criar_png_marca_fim(p_fim)
                lote_pngs.append(p_fim)
                inputs.extend(["-i", p_fim])
                fim_st = max(0.0, dur_total - 3.0)
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=0:48:format=yuv420:enable='gte(t,{fim_st:.2f})'{nxt}"
                )
                last = nxt
                in_idx += 1

            # Barra fina de progresso no rodape (5px na cor assinatura)
            if eh_ultimo and ESTOICO_PROGBAR and dur_total >= 1.0:
                bar_dur = max(1.0, dur_total)
                inputs.extend(["-f", "lavfi", "-i", f"color=c={pr['accent_hex']}:s=720x5:r=24:d={bar_dur:.2f}"])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=x='-w+w*(t/{bar_dur:.2f})':y=H-6:format=yuv420{nxt}"
                )
                last = nxt
                in_idx += 1

            inputs.extend(
                [
                    "-filter_complex",
                    ";".join(ov_filtros),
                    "-map",
                    last,
                    "-map",
                    "0:a?",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "superfast",
                    "-crf",
                    "24",
                    "-threads",
                    "1",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "copy",
                ]
            )
            if eh_ultimo:
                inputs.extend(["-movflags", "+faststart"])
            inputs.append(destino)

            try:
                res = subprocess.run(inputs, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
            finally:
                for p in lote_pngs:
                    if os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass

            if res.returncode != 0 or not os.path.exists(destino) or os.path.getsize(destino) < 1000:
                err_txt = res.stderr.decode("utf-8", errors="ignore")[:140]
                return False, f"lote_{b_idx + 1}/{len(lotes)}: {err_txt}"

            if atual != video_in and os.path.exists(atual):
                try:
                    os.remove(atual)
                except Exception:
                    pass
            atual = destino
        return True, "ok"
    finally:
        for t in temps_criados:
            if t != video_out and os.path.exists(t):
                try:
                    os.remove(t)
                except Exception:
                    pass


def _finalizar_sem_legenda_faststart(video_corte, video_final):
    res_fs = subprocess.run(
        [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", video_corte, "-c", "copy", "-movflags", "+faststart", video_final],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=90,
    )
    if res_fs.returncode != 0 or not os.path.exists(video_final) or os.path.getsize(video_final) < 1000:
        shutil.copyfile(video_corte, video_final)
    return video_final


def _remover_arquivo_silencioso(caminho):
    if caminho and os.path.exists(caminho):
        try:
            os.remove(caminho)
        except Exception:
            pass


def _limpar_arquivos_job_estoico(job, manter_final=False):
    if not isinstance(job, dict):
        return
    if not manter_final:
        _remover_arquivo_silencioso(job.get("path", ""))
    _remover_arquivo_silencioso(job.get("corte_path", ""))
    _remover_arquivo_silencioso(job.get("preview_path", ""))


def _garantir_preview_telegram_mb(caminho_mp4, prefixo_tmp, limite_mb=47.0):
    if not caminho_mp4 or not os.path.exists(caminho_mp4):
        return caminho_mp4
    tam_mb = os.path.getsize(caminho_mp4) / (1024 * 1024)
    if tam_mb <= limite_mb:
        return caminho_mp4
    prev_out = f"{prefixo_tmp}_tgprev.mp4"
    try:
        res = subprocess.run(
            [
                _FFMPEG_EXE, "-y", "-loglevel", "error", "-i", caminho_mp4,
                "-c:v", "libx264", "-preset", "superfast", "-crf", "28", "-threads", "1",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                "-movflags", "+faststart", prev_out,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
        )
        if res.returncode == 0 and os.path.exists(prev_out) and os.path.getsize(prev_out) < 49 * 1024 * 1024:
            return prev_out
    except Exception:
        pass
    _remover_arquivo_silencioso(prev_out)
    return caminho_mp4


def _aplicar_legendas_em_corte(video_corte, prefixo_tmp, avisar_progresso=False, titulo_override=""):
    video_final = f"{prefixo_tmp}_final_{int(time.time())}.mp4"
    try:
        _definir_etapa_estoico(
            "3/4_gemini",
            "📝 <b>[3/4]</b> Sincronizando legendas curtas (zero corte) e criando título/descrição/hashtags..."
            if avisar_progresso
            else None,
        )
        dur_corte = _inspecionar_midia(video_corte).get("dur", 0.0)
        legendas, meta_ia = _gerar_legendas_e_meta_gemini(video_corte, prefixo_tmp, dur_corte=dur_corte)
        if not legendas:
            _finalizar_sem_legenda_faststart(video_corte, video_final)
            return video_final, [], meta_ia, "ok_solar_sem_legenda"

        _definir_etapa_estoico(
            f"4/4_legendas({len(legendas)})",
            f"✨ <b>[4/4]</b> Gravando {len(legendas)} legendas (auto-ajuste) + marca + barra de progresso..."
            if avisar_progresso
            else None,
        )
        tit_gancho = (titulo_override or meta_ia.get("titulo") or "").strip()
        ok_leg, info_leg = _queimar_legendas_em_lotes(
            video_corte,
            legendas,
            video_final,
            prefixo_tmp,
            titulo_gancho=tit_gancho,
            dur_total=dur_corte,
        )
        if not ok_leg:
            registrar_ultimo_erro(f"Legenda overlay fallback: {info_leg[:100]}")
            _finalizar_sem_legenda_faststart(video_corte, video_final)
            meta_ia["diag_legenda"] = f"overlay_erro:{info_leg[:50]}"
            return video_final, legendas, meta_ia, "ok_solar_fallback_sem_overlay"
        return video_final, legendas, meta_ia, f"ok_{ESTOICO_STYLE}"
    except Exception as exc:
        return None, [], {"diag_legenda": str(exc)[:60]}, _formatar_exc_ffmpeg(exc, "3/4_4/4")
    finally:
        _definir_etapa_estoico("livre")


def editar_video_estoico(caminho_in, prefixo_tmp, avisar_progresso=False, manter_corte=True, titulo_override=""):
    if _status_deps_estoico() != "ok":
        return None, "", [], {}, _status_deps_estoico()

    info_in = _inspecionar_midia(caminho_in)
    dur_in = float(info_in.get("dur") or 0.0)
    if dur_in < 0.8:
        return None, "", [], {}, "video_muito_curto"

    video_base = f"{prefixo_tmp}_base.mp4"
    video_corte = f"{prefixo_tmp}_corte.mp4"
    video_final = f"{prefixo_tmp}_final.mp4"
    png_topo = f"{prefixo_tmp}_topo.png"
    lista_concat = f"{prefixo_tmp}_concat.txt"
    seg_files = []
    etapa_atual = "init"

    try:
        FPS_EST = 24
        tam_in_mb = os.path.getsize(caminho_in) / (1024 * 1024) if os.path.exists(caminho_in) else 0.0
        ja_leve = (
            info_in.get("codec") == "h264"
            and 0 < info_in.get("w", 0) <= 720
            and 0 < info_in.get("h", 0) <= 1280
            and info_in.get("fps", 99) <= 26.5
            and tam_in_mb <= 24.0
        )

        # [1/4] Pre-normalizacao unica (720x1280 24fps fastdecode -g 24 mono); pula se ja for leve
        if ja_leve:
            etapa_atual = "1/4_skip_ja_leve"
            _definir_etapa_estoico(
                "1/4_skip_ja_leve",
                "⚡ <b>[1/4]</b> Vídeo já está leve (720p H.264)! Indo direto para os cortes e cor cinema..."
                if avisar_progresso
                else None,
            )
            video_base = caminho_in
            tem_audio = bool(info_in.get("has_audio"))
        else:
            etapa_atual = "1/4_base"
            _definir_etapa_estoico(
                "1/4_base",
                "⚙️ <b>[1/4]</b> Convertendo seu vídeo original para base leve de estúdio (pode levar ~2–5 min)..."
                if avisar_progresso
                else None,
            )
            tem_audio = bool(info_in.get("has_audio"))
            cmd_base = [
                _FFMPEG_EXE,
                "-y",
                "-loglevel",
                "error",
                "-i",
                caminho_in,
                "-vf",
                f"fps={FPS_EST},scale=720:1280:force_original_aspect_ratio=increase:flags=fast_bilinear,"
                f"crop=720:1280:(iw-ow)/2:(ih-oh)*{ESTOICO_Y_ANCHOR:.2f},format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-tune",
                "fastdecode",
                "-crf",
                "23",
                "-g",
                str(FPS_EST),
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
            ]
            if tem_audio:
                cmd_base.extend(["-c:a", "aac", "-ac", "1", "-ar", "44100", "-b:a", "96k"])
            else:
                cmd_base.append("-an")
            cmd_base.append(video_base)
            # 600s cobre folgado videos de ~127.5 MB em 0.1 vCPU (medido ~281s no Render Free)
            res_b = subprocess.run(cmd_base, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
            if res_b.returncode != 0 or not os.path.exists(video_base) or os.path.getsize(video_base) < 2000:
                err_b = res_b.stderr.decode("utf-8", errors="ignore")[:140]
                return None, "", [], {}, f"ffmpeg_1/4_base: {err_b}"

            # Libera os 100+ MB originais do /tmp/ imediatamente!
            if os.path.exists(caminho_in):
                try:
                    os.remove(caminho_in)
                except Exception:
                    pass

        dur_base = _inspecionar_midia(video_base).get("dur") or dur_in
        segs = _detectar_segmentos_fala(video_base, dur_base)

        # [2/4] Processa 1 chunk curto (<= 14s) por vez usando grade YUV-NATIVO (5.6x+ mais rapido!)
        etapa_atual = "2/4_cortes"
        _definir_etapa_estoico(
            f"2/4_cortes(0/{len(segs)})",
            f"🎬 <b>[2/4]</b> Aplicando {len(segs)} cortes dinâmicos, close no rosto, "
            f"estilo <code>{_esc(ESTOICO_STYLE)}</code> (nitidez frontal + janela controlada) e áudio -14 LUFS..."
            if avisar_progresso
            else None,
        )

        # Moldura + vinheta radial ja assadas no PNG (custo zero de filtro vignette por frame!)
        _criar_png_topo_estudio(png_topo)

        # Preset YUV-nativo + nitidez SO-LUMA opcional antes do lutyuv (compensa lente frontal sem ruido colorido!)
        pr = _preset_estoico()
        filtro_sharp = (
            f"unsharp=lx=3:ly=3:la={ESTOICO_SHARP:.2f}:cx=3:cy=3:ca=0.0,"
            if ESTOICO_SHARP >= 0.05
            else ""
        )
        grade_yuv = f"{filtro_sharp}{pr['eq']},{pr['lut']}"

        for idx, (s, e) in enumerate(segs):
            dur_seg = max(e - s, 0.4)
            etapa_atual = f"2/4_seg{idx + 1}/{len(segs)}"
            _definir_etapa_estoico(etapa_atual)
            n_frames = max(int(round(dur_seg * FPS_EST)), 10)
            ease_expr = f"(0.5-0.5*cos(PI*min(on/{n_frames},1)))"
            if idx == 0:
                z_expr = f"1.08+0.36*{ease_expr}"
                sway_expr = "sin(on/36)*(iw*0.005)"
            elif idx % 2 == 0:
                z_expr = f"1.34+0.16*{ease_expr}"
                sway_expr = "sin(on/42)*(iw*0.004)"
            else:
                z_expr = f"1.50-0.16*{ease_expr}"
                sway_expr = "cos(on/46)*(iw*0.004)"

            x_expr = f"clip(iw/2-(iw/zoom/2)+{sway_expr},0,iw-iw/zoom)"
            y_expr = f"clip((ih-ih/zoom)*{ESTOICO_Y_ANCHOR:.2f},0,ih-ih/zoom)"

            vf_seg = (
                f"[0:v]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=1:s=720x1280:fps={FPS_EST},"
                f"{grade_yuv},format=yuv420p[vb];"
                f"[vb][1:v]overlay=0:0:format=yuv420[vout]"
            )
            seg_out = f"{prefixo_tmp}_seg_{idx:02d}.mp4"
            cmd_seg = [
                _FFMPEG_EXE,
                "-y",
                "-loglevel",
                "error",
                "-ss",
                f"{s:.3f}",
                "-t",
                f"{dur_seg:.3f}",
                "-i",
                video_base,
                "-i",
                png_topo,
            ]
            if tem_audio:
                af_fade_out_st = max(dur_seg - 0.03, 0.01)
                fc_seg = (
                    f"{vf_seg};"
                    f"[0:a]afade=t=in:st=0:d=0.02,afade=t=out:st={af_fade_out_st:.3f}:d=0.03,"
                    f"aresample=async=1:first_pts=0[aout]"
                )
                cmd_seg.extend(["-filter_complex", fc_seg, "-map", "[vout]", "-map", "[aout]"])
            else:
                cmd_seg.extend(["-filter_complex", vf_seg, "-map", "[vout]"])

            cmd_seg.extend(
                [
                    "-c:v",
                    "libx264",
                    "-preset",
                    "superfast",
                    "-crf",
                    "24",
                    "-r",
                    str(FPS_EST),
                    "-threads",
                    "1",
                    "-pix_fmt",
                    "yuv420p",
                ]
            )
            if tem_audio:
                cmd_seg.extend(["-c:a", "aac", "-ac", "1", "-ar", "44100", "-b:a", "96k"])
            else:
                cmd_seg.append("-an")
            cmd_seg.append(seg_out)

            # Timeout dinamico generoso para chunks curtos em 0.1 vCPU
            seg_timeout = max(240, int(dur_seg * 25))
            res_s = subprocess.run(cmd_seg, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=seg_timeout)
            if res_s.returncode != 0 or not os.path.exists(seg_out) or os.path.getsize(seg_out) < 1000:
                err_s = res_s.stderr.decode("utf-8", errors="ignore")[:140]
                return None, "", [], {}, f"ffmpeg_{etapa_atual}: {err_s}"
            seg_files.append(seg_out)

        # Libera video_base (exceto se for o proprio caminho_in)
        if video_base != caminho_in and os.path.exists(video_base):
            try:
                os.remove(video_base)
            except Exception:
                pass
        if os.path.exists(png_topo):
            try:
                os.remove(png_topo)
            except Exception:
                pass

        # Concatena sem re-encodar o video (-c:v copy!) e masteriza audio global (-14 LUFS)
        etapa_atual = "2/4_concat_lufs"
        _definir_etapa_estoico(etapa_atual)
        with open(lista_concat, "w", encoding="utf-8") as f:
            for sf in seg_files:
                f.write(f"file '{sf}'\n")

        cmd_concat = [
            _FFMPEG_EXE,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            lista_concat,
            "-c:v",
            "copy",
        ]
        if tem_audio:
            cmd_concat.extend(
                [
                    "-af",
                    "highpass=f=85,"
                    "equalizer=f=180:t=q:w=1.2:g=2.2,"
                    "equalizer=f=3200:t=q:w=1.5:g=2.8,"
                    "acompressor=threshold=-20dB:ratio=3:attack=10:release=120:makeup=2,"
                    "loudnorm=I=-14:TP=-1.0:LRA=9",
                    "-c:a",
                    "aac",
                    "-ac",
                    "1",
                    "-ar",
                    "44100",
                    "-b:a",
                    "128k",
                ]
            )
        else:
            cmd_concat.append("-an")
        cmd_concat.append(video_corte)

        res_c = subprocess.run(cmd_concat, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240)
        if res_c.returncode != 0 or not os.path.exists(video_corte) or os.path.getsize(video_corte) < 2000:
            err_c = res_c.stderr.decode("utf-8", errors="ignore")[:140]
            return None, "", [], {}, f"ffmpeg_2/4_concat: {err_c}"

        for sf in seg_files:
            if os.path.exists(sf):
                try:
                    os.remove(sf)
                except Exception:
                    pass
        seg_files = []

        etapa_atual = "3/4_gemini"
        video_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
            video_corte,
            prefixo_tmp,
            avisar_progresso=avisar_progresso,
            titulo_override=titulo_override,
        )
        if not video_final:
            return None, "", [], meta_ia, status_e
        if manter_corte:
            return video_final, video_corte, legendas, meta_ia, status_e
        _remover_arquivo_silencioso(video_corte)
        return video_final, "", legendas, meta_ia, status_e
    except Exception as exc:
        return None, "", [], {}, _formatar_exc_ffmpeg(exc, etapa_atual)
    finally:
        _definir_etapa_estoico("livre")
        limpar_corte = "" if (manter_corte and os.path.exists(video_final)) else video_corte
        for p in seg_files + [video_base if video_base != caminho_in else "", limpar_corte, png_topo, lista_concat]:
            _remover_arquivo_silencioso(p)


# ==============================================================================
# UPLOADS: YOUTUBE (2 CANAIS) + INSTAGRAM REELS + FACEBOOK PAGE + TIKTOK INBOX
# ==============================================================================
def _yt_obter_access_token(refresh_token):
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and refresh_token):
        return None, "falta_oauth_render(YT_CLIENT_ID/SECRET/REFRESH_TOKEN)"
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
        return None, f"oauth_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
    except Exception as exc:
        return None, f"oauth_exc:{_mascarar_segredo(exc)[:60]}"


def upload_youtube_short(caminho_mp4, titulo, descricao, tags, canal="achados"):
    refresh = YT_ACHADOS_REFRESH_TOKEN if canal == "achados" else YT_ESTOICO_REFRESH_TOKEN
    priv = YT_PRIVACY_STATUS if canal == "achados" else YT_ESTOICO_PRIVACY
    tok, mot = _yt_obter_access_token(refresh)
    if not tok:
        return None, mot

    if not os.path.exists(caminho_mp4):
        return None, "arquivo_ausente"
    tamanho = os.path.getsize(caminho_mp4)
    meta = {
        "snippet": {
            "title": str(titulo)[:100],
            "description": str(descricao)[:4800],
            "tags": list(tags)[:10],
            "categoryId": "22",
        },
        "status": {"privacyStatus": priv, "selfDeclaredMadeForKids": False},
    }
    try:
        init = requests.post(
            "https://www.googleapis.com/upload/youtube/v3/videos"
            "?uploadType=resumable&part=snippet,status",
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(tamanho),
                "X-Upload-Content-Type": "video/mp4",
            },
            json=meta,
            timeout=30,
        )
        if init.status_code not in (200, 201):
            return None, f"yt_init_http_{init.status_code}:{_resumir_erro_api(init.text, 60)}"
        upload_url = init.headers.get("Location")
        if not upload_url:
            return None, "yt_sem_location"
        with open(caminho_mp4, "rb") as f:
            up = requests.put(
                upload_url,
                data=f,
                headers={"Content-Type": "video/mp4", "Content-Length": str(tamanho)},
                timeout=180,
            )
        if up.status_code in (200, 201):
            vid_id = up.json().get("id", "")
            return f"https://youtube.com/shorts/{vid_id}" if vid_id else "ok", priv
        return None, f"yt_up_http_{up.status_code}:{_resumir_erro_api(up.text, 60)}"
    except Exception as exc:
        return None, f"yt_exc:{_mascarar_segredo(exc)[:70]}"


def upload_instagram_reel(caminho_mp4, legenda):
    if not (IG_USER_ID and IG_ACCESS_TOKEN):
        return None, "nao_configurado(IG_USER_ID/IG_ACCESS_TOKEN)"
    tok_midia, media_url = _registrar_midia_temporaria(caminho_mp4, ttl_seg=900)
    try:
        cr = requests.post(
            f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media",
            data={
                "media_type": "REELS",
                "video_url": media_url,
                "caption": legenda[:2100],
                "share_to_feed": "true",
                "access_token": IG_ACCESS_TOKEN,
            },
            timeout=35,
        )
        if cr.status_code not in (200, 201):
            return None, f"ig_init_http_{cr.status_code}:{_resumir_erro_api(cr.text, 60)}"
        cid = cr.json().get("id")
        if not cid:
            return None, "ig_sem_creation_id"

        pronto = False
        for _ in range(16):
            time.sleep(8)
            st = requests.get(
                f"https://graph.facebook.com/v21.0/{cid}",
                params={"fields": "status_code,status", "access_token": IG_ACCESS_TOKEN},
                timeout=20,
            )
            if st.status_code == 200:
                code = str(st.json().get("status_code", "")).upper()
                if code == "FINISHED":
                    pronto = True
                    break
                if code in ("ERROR", "EXPIRED"):
                    return None, f"ig_status_{code}"
        if not pronto:
            return None, "ig_timeout_processamento"

        pub = requests.post(
            f"https://graph.facebook.com/v21.0/{IG_USER_ID}/media_publish",
            data={"creation_id": cid, "access_token": IG_ACCESS_TOKEN},
            timeout=30,
        )
        if pub.status_code in (200, 201):
            mid = pub.json().get("id", "")
            return f"ig_reel_ok({mid})" if mid else "ig_reel_ok", "ok"
        return None, f"ig_pub_http_{pub.status_code}:{_resumir_erro_api(pub.text, 60)}"
    except Exception as exc:
        return None, f"ig_exc:{_mascarar_segredo(exc)[:70]}"
    finally:
        _remover_midia_temporaria(tok_midia)


def upload_facebook_page_video(caminho_mp4, descricao):
    if not (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN):
        return None, "nao_configurado(FB_ESTOICO_PAGE_ID/TOKEN)"
    try:
        url = f"https://graph-video.facebook.com/v21.0/{FB_ESTOICO_PAGE_ID}/videos"
        with open(caminho_mp4, "rb") as f:
            r = requests.post(
                url,
                data={"description": descricao[:2000], "access_token": FB_ESTOICO_PAGE_TOKEN},
                files={"source": (os.path.basename(caminho_mp4), f, "video/mp4")},
                timeout=180,
            )
        if r.status_code in (200, 201):
            vid = r.json().get("id", "")
            return f"fb_ok({vid})" if vid else "fb_ok", "ok"
        return None, f"fb_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
    except Exception as exc:
        return None, f"fb_exc:{_mascarar_segredo(exc)[:70]}"


def _tiktok_obter_access_token():
    if not (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN):
        return None, "nao_configurado(TIKTOK_CLIENT_KEY/SECRET/REFRESH_TOKEN)"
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
            timeout=25,
        )
        if r.status_code == 200:
            tok = r.json().get("access_token")
            if tok:
                return tok, "ok"
        return None, f"tt_tok_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
    except Exception as exc:
        return None, f"tt_tok_exc:{_mascarar_segredo(exc)[:60]}"


def upload_tiktok_inbox(caminho_mp4):
    tok, mot = _tiktok_obter_access_token()
    if not tok:
        return None, mot
    tam = os.path.getsize(caminho_mp4)
    try:
        init = requests.post(
            "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"},
            json={
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": tam,
                    "chunk_size": tam,
                    "total_chunk_count": 1,
                }
            },
            timeout=30,
        )
        if init.status_code not in (200, 201):
            return None, f"tt_init_http_{init.status_code}:{_resumir_erro_api(init.text, 60)}"
        data = init.json().get("data") or {}
        up_url = data.get("upload_url")
        if not up_url:
            return None, "tt_sem_upload_url"
        with open(caminho_mp4, "rb") as f:
            up = requests.put(
                up_url,
                data=f,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Range": f"bytes 0-{tam - 1}/{tam}",
                },
                timeout=180,
            )
        if up.status_code in (200, 201, 204):
            return "rascunho_no_inbox", "ok"
        return None, f"tt_up_http_{up.status_code}:{_resumir_erro_api(up.text, 60)}"
    except Exception as exc:
        return None, f"tt_exc:{_mascarar_segredo(exc)[:70]}"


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
# PIPELINES COMPLETOS: SHORT ACHADOS & VIDEO ESTOICO
# ==============================================================================
def executar_short_achados(oferta, manual=False):
    if not VIDEO_LOCK.acquire(blocking=False):
        if manual:
            enviar_mensagem_privada("⏳ Já tem um vídeo sendo renderizado agora. Aguarde ~45s e tente novamente.")
        return False

    prefixo = f"/tmp/magnum_short_{int(time.time())}"
    caminho_mp4 = None
    try:
        roteiro = gerar_roteiro_short_achados(oferta)
        caminho_mp4, status_r = renderizar_short_achados(oferta, roteiro, prefixo)
        if not caminho_mp4:
            with STATE_LOCK:
                ESTADO["ultimo_short"] = f"{agora_brt().strftime('%d/%m %H:%M')} (erro: {status_r[:40]})"
            enviar_mensagem_privada(f"⚠️ Falha ao gerar Short do Achados Magnum: <code>{_esc(status_r)}</code>")
            return False

        yt_link, yt_info = upload_youtube_short(
            caminho_mp4,
            roteiro["titulo_yt"],
            roteiro["desc_yt"],
            ["achadosmagnum", "ofertas", "publicidade", "shorts"],
            canal="achados",
        )
        res_str = f"yt={yt_link}" if yt_link else f"local_ok (yt:{yt_info})"
        with STATE_LOCK:
            ESTADO["ultimo_short"] = f"{agora_brt().strftime('%d/%m %H:%M')} ({'yt_ok' if yt_link else 'local_ok'})"

        cap = (
            f"🎬 <b>Short Achados Magnum</b>\n"
            f"📦 {_esc(oferta['titulo'][:80])}\n"
            f"💰 <b>{_esc(formatar_brl(oferta['preco']))}</b> ({_esc(oferta['loja'])})\n"
            f"📤 Status: <code>{_esc(res_str)}</code>\n"
            f"ℹ️ <i>{_esc(AVISO_CONAR)}</i>"
        )
        botoes = montar_botoes_oferta(oferta["link"], cap, oferta=oferta)
        enviar_video_telegram(ADMIN_CHAT_ID, caminho_mp4, caption=cap, reply_markup=botoes)
        return True
    except Exception as exc:
        registrar_ultimo_erro(f"Short Achados: {_mascarar_segredo(exc)[:100]}")
        return False
    finally:
        if caminho_mp4 and os.path.exists(caminho_mp4):
            try:
                os.remove(caminho_mp4)
            except Exception:
                pass
        VIDEO_LOCK.release()


def _baixar_arquivo_telegram(file_id, destino):
    info = telegram_api("getFile", {"file_id": file_id}, timeout=20)
    if not info.get("ok"):
        return False, info.get("description", "getFile_erro")
    f_path = (info.get("result") or {}).get("file_path")
    if not f_path:
        return False, "file_path_ausente"
    url = f"https://api.telegram.org/file/bot{TELEGRAM_TOKEN}/{f_path}"
    try:
        r = requests.get(url, timeout=90, stream=True)
        if r.status_code != 200:
            return False, f"download_http_{r.status_code}"
        total = 0
        with open(destino, "wb") as f:
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    total += len(chunk)
                    if total > VIDEO_MAX_BYTES:
                        return False, "video_acima_20mb"
                    f.write(chunk)
        return True, f"{total}B"
    except Exception as exc:
        return False, _mascarar_segredo(exc)[:80]


def _montar_desc_estoico(job):
    titulo = job.get("titulo") or "Reflexão Estoica — Dom Oliver"
    desc_ia = (job.get("descricao_ia") or "").strip()
    cap = (job.get("caption") or "").strip()
    hashtags = job.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]
    tags_txt = " ".join(f"#{re.sub(r'[^A-Za-z0-9À-ÿ]', '', str(t)).lower()}" for t in hashtags if t)[:180]
    if not tags_txt:
        tags_txt = "#shorts #estoicismo #disciplina #domoliver"
    corpo = desc_ia or cap or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."
    return f"{titulo}\n\n{corpo}\n\n{tags_txt}".strip()


def _enviar_previa_revisao_estoico(job_id, job_data, status_e, num_legendas, elapsed_s, diag_leg=""):
    caminho_out = job_data.get("path", "")
    tam_mb = (os.path.getsize(caminho_out) / (1024 * 1024)) if caminho_out and os.path.exists(caminho_out) else 0.0
    titulo_sug = job_data.get("titulo") or "Reflexão Estoica — Dom Oliver"
    hashtags = job_data.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]
    botoes = montar_botoes_estoico_revisao(job_id)

    aviso_leg = ""
    if num_legendas == 0:
        mot_l = f" ({diag_leg})" if diag_leg else ""
        aviso_leg = (
            f"\n⚠️ <b>Sem legenda agora{_esc(mot_l)}</b> — toque em <b>✏️ Sugerir Mudança</b> e mande "
            "<code>refazer legenda</code> (não perde os cortes!).\n"
        )

    cap_prev = (
        f"🏛️ <b>Revisão — Dom Oliver | Estoicismo</b>\n"
        f"📌 Título: <b>{_esc(titulo_sug)}</b>\n"
        f"🎛️ Estilo: <code>{_esc(status_e)}</code> (sharp={ESTOICO_SHARP:.2f}) | {num_legendas} legendas | {tam_mb:.1f} MB | {elapsed_s}s\n"
        f"🏷️ Tags: <code>{_esc(' '.join('#' + h for h in hashtags[:6]))}</code>"
        f"{aviso_leg}\n"
        "<i>1) Baixe/assista · 2) Se quiser ajustar, toque em <b>Sugerir Mudança</b> · "
        "3) Só depois toque em <b>Aprovar Vídeo</b> para publicar.</i>"
    )

    prev_path = _garantir_preview_telegram_mb(caminho_out, f"/tmp/estoico_{job_id}")
    if prev_path != caminho_out:
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        if job_id in jobs:
            jobs[job_id]["preview_path"] = prev_path
            _salvar_json(ARQ_ESTOICO_JOBS, jobs)

    res_vid = enviar_video_telegram(ADMIN_CHAT_ID, prev_path, caption=cap_prev, reply_markup=botoes)
    if not res_vid.get("ok"):
        desc_err = _mascarar_segredo(res_vid.get("description", "erro"))[:120]
        registrar_ultimo_erro(f"sendVideo Estoico: {desc_err}")
        enviar_mensagem_privada(
            f"✅ Vídeo editado ({tam_mb:.1f} MB, {elapsed_s}s), mas o Telegram não exibiu a prévia: "
            f"<code>{_esc(desc_err)}</code>\nUse o botão <b>⬇️ Baixar MP4</b> abaixo.",
            reply_markup=botoes,
        )


def _limpar_jobs_expirados(jobs):
    agora = time.time()
    for k in list(jobs.keys()):
        if agora - float(jobs[k].get("ts", 0)) > 21600:
            _limpar_arquivos_job_estoico(jobs[k], manter_final=False)
            jobs.pop(k, None)
    return jobs


def _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig="", origem="telegram"):
    t0 = time.time()
    try:
        caminho_out, caminho_corte, legendas, meta_ia, status_e = editar_video_estoico(
            caminho_in, prefixo, avisar_progresso=True, manter_corte=True, titulo_override=legenda_orig
        )
        elapsed = int(round(time.time() - t0))
        if not caminho_out:
            with STATE_LOCK:
                ESTADO["ultimo_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} (erro:{elapsed}s)"
            registrar_ultimo_erro(f"Estoico({origem}, {elapsed}s): {status_e}")
            enviar_mensagem_privada(
                f"⚠️ Falha na edição do vídeo (<code>{_esc(origem)}</code>, {elapsed}s): "
                f"<code>{_esc(status_e)}</code>"
            )
            return False

        meta_ia = meta_ia or {}
        titulo_sug = (
            legenda_orig[:80].strip()
            or meta_ia.get("titulo")
            or "Reflexão Estoica — Dom Oliver"
        ).strip()
        hashtags = meta_ia.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]
        job_data = {
            "path": caminho_out,
            "corte_path": caminho_corte,
            "preview_path": "",
            "titulo": titulo_sug,
            "titulo_manual": bool(legenda_orig.strip()),
            "descricao_ia": meta_ia.get("descricao", ""),
            "hashtags": hashtags,
            "caption": legenda_orig,
            "status_e": status_e,
            "num_legendas": len(legendas),
            "diag_legenda": meta_ia.get("diag_legenda", ""),
            "aprovado": False,
            "notas": [],
            "ts": time.time(),
            "publicados": {},
        }
        jobs = _limpar_jobs_expirados(_ler_json(ARQ_ESTOICO_JOBS, {}))
        jobs[job_id] = job_data
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)

        with STATE_LOCK:
            ESTADO["ultimo_estoico"] = (
                f"{agora_brt().strftime('%d/%m %H:%M')} (revisao:{elapsed}s,leg={len(legendas)})"
            )

        _enviar_previa_revisao_estoico(
            job_id,
            job_data,
            status_e,
            len(legendas),
            elapsed,
            diag_leg=meta_ia.get("diag_legenda", ""),
        )
        return True
    except Exception as exc:
        elapsed = int(round(time.time() - t0))
        registrar_ultimo_erro(f"Estoico({origem}, {elapsed}s): {_mascarar_segredo(exc)[:100]}")
        enviar_mensagem_privada(f"⚠️ Erro inesperado na edição: <code>{_esc(str(exc)[:120])}</code>")
        return False
    finally:
        if os.path.exists(caminho_in):
            try:
                os.remove(caminho_in)
            except Exception:
                pass
        VIDEO_LOCK.release()


def processar_video_estoico_web(caminho_in, prefixo, job_id, legenda_orig="", tam_bytes=0):
    tam_mb = tam_bytes / (1024 * 1024) if tam_bytes else 0.0
    enviar_mensagem_privada(
        f"🏛️ <b>Dom Oliver | Estoicismo — Upload Web ({tam_mb:.1f} MB)</b>\n"
        "Recebi seu vídeo original! Vou te avisando cada etapa (<b>[1/4] → [4/4]</b>)."
    )
    _executar_pipeline_estoico(
        caminho_in,
        prefixo,
        job_id,
        legenda_orig=legenda_orig,
        origem=f"upload_web({tam_mb:.1f}MB)",
    )


def processar_video_estoico_recebido(msg):
    video = msg.get("video") or msg.get("document") or {}
    file_id = video.get("file_id")
    file_size = int(video.get("file_size") or 0)
    legenda_orig = (msg.get("caption") or "").strip()

    if not file_id:
        return
    if file_size > VIDEO_MAX_BYTES:
        bt = montar_botao_upload_web("📤 Subir Original (até 200 MB)")
        enviar_mensagem_privada(
            "⚠️ Esse vídeo passou de <b>20 MB</b> (limite do bot no Telegram).\n"
            "Nada de trabalho manual: toque no botão abaixo para subir direto em qualidade original "
            "(até <b>200 MB</b>) que eu edito e te devolvo a prévia pronta aqui!",
            reply_markup=bt,
        )
        return
    if not VIDEO_LOCK.acquire(blocking=False):
        enviar_mensagem_privada("⏳ Já tem um vídeo sendo processado agora. Aguarde ~1 min e reenvie.")
        return

    job_id = str(int(time.time()))
    prefixo = f"/tmp/estoico_{job_id}"
    caminho_in = f"{prefixo}_in.mp4"
    enviar_mensagem_privada(
        "🏛️ <b>Dom Oliver | Estoicismo — Turbo Estúdio</b>\n"
        "Recebi seu vídeo! Vou te avisando cada etapa (<b>[1/4] → [4/4]</b>)."
    )
    ok_dl, info_dl = _baixar_arquivo_telegram(file_id, caminho_in)
    if not ok_dl:
        VIDEO_LOCK.release()
        enviar_mensagem_privada(f"⚠️ Não consegui baixar o vídeo: <code>{_esc(info_dl)}</code>")
        return

    _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig=legenda_orig, origem="telegram")


def _limpar_modo_sugestao(job_id=None):
    with STATE_LOCK:
        if job_id is None or ESTADO.get("aguardando_sugestao_job") == job_id:
            ESTADO["aguardando_sugestao_job"] = ""
            ESTADO["aguardando_sugestao_ts"] = 0.0


def _mostrar_painel_publicacao(job_id, job):
    desc = _montar_desc_estoico(job)
    titulo = job.get("titulo") or "Reflexão Estoica — Dom Oliver"
    msg = (
        f"✅ <b>Aprovado para publicação — Dom Oliver | Estoicismo</b>\n"
        f"📌 Título: <b>{_esc(titulo)}</b>\n"
        f"📝 Prévia da legenda:\n<code>{_esc(desc[:320])}</code>\n\n"
        f"<b>Status das redes:</b>\n"
        f"• YT: <code>{_esc(_status_yt('estoico'))}</code>\n"
        f"• IG ({_esc(INSTAGRAM_VITRINE)}): <code>{_esc(_status_ig())}</code>\n"
        f"• FB Page: <code>{_esc(_status_fb_estoico())}</code>\n"
        f"• TikTok ({_esc(TIKTOK_PRINCIPAL)}): <code>{_esc(_status_tiktok())}</code>\n\n"
        "<i>Agora escolha 1 rede ou toque em Publicar em TODAS.</i>"
    )
    enviar_mensagem_privada(msg, reply_markup=montar_botoes_estoico_publicar(job_id, desc))


def _reprocessar_sugestao_legenda(job_id, modo="refazer"):
    if not VIDEO_LOCK.acquire(blocking=False):
        enviar_mensagem_privada("⏳ Já existe outro vídeo em processamento. Aguarde ~1 min e tente novamente.")
        return
    t0 = time.time()
    try:
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        job = jobs.get(job_id)
        if not job:
            enviar_mensagem_privada("⚠️ Prévia expirada. Reenvie o vídeo.")
            return
        corte_path = job.get("corte_path", "")
        if not corte_path or not os.path.exists(corte_path):
            enviar_mensagem_privada(
                "⚠️ A base cortada deste vídeo não está mais no servidor. "
                "Reenvie o vídeo original pelo /upload para refazer a legenda."
            )
            return

        prefixo = f"/tmp/estoico_{job_id}_sug"
        if modo == "sem_legenda":
            novo_final = f"{prefixo}_semleg_{int(time.time())}.mp4"
            _finalizar_sem_legenda_faststart(corte_path, novo_final)
            legendas, meta_ia, status_e = [], {"diag_legenda": "removida_manual"}, "ok_sem_legenda"
        else:
            enviar_mensagem_privada(
                "🔄 <b>Refazendo somente a legenda</b> (auto-ajuste zero corte + retry 503) "
                "sobre o vídeo já cortado!"
            )
            tit_ov = job.get("titulo", "") if job.get("titulo_manual") else ""
            novo_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
                corte_path, prefixo, avisar_progresso=True, titulo_override=tit_ov
            )
            if not novo_final:
                enviar_mensagem_privada(
                    f"⚠️ Não consegui refazer a legenda agora: <code>{_esc(status_e)}</code>",
                    reply_markup=montar_botoes_estoico_revisao(job_id),
                )
                return

        antigo_final = job.get("path", "")
        antigo_prev = job.get("preview_path", "")
        job["path"] = novo_final
        job["preview_path"] = ""
        job["status_e"] = status_e
        job["num_legendas"] = len(legendas)
        job["diag_legenda"] = (meta_ia or {}).get("diag_legenda", "")
        if modo != "sem_legenda":
            if (meta_ia or {}).get("titulo") and not job.get("titulo_manual"):
                job["titulo"] = meta_ia["titulo"]
            if (meta_ia or {}).get("descricao") and not job.get("desc_manual"):
                job["descricao_ia"] = meta_ia["descricao"]
            if (meta_ia or {}).get("hashtags") and not job.get("tags_manual"):
                job["hashtags"] = meta_ia["hashtags"]
        job["aprovado"] = False
        job["ts"] = time.time()
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)

        if antigo_final and antigo_final != novo_final:
            _remover_arquivo_silencioso(antigo_final)
        if antigo_prev and antigo_prev != novo_final:
            _remover_arquivo_silencioso(antigo_prev)

        elapsed = int(round(time.time() - t0))
        with STATE_LOCK:
            ESTADO["ultimo_estoico"] = (
                f"{agora_brt().strftime('%d/%m %H:%M')} (revisao_sug:{elapsed}s,leg={len(legendas)})"
            )
        _enviar_previa_revisao_estoico(
            job_id,
            job,
            status_e,
            len(legendas),
            elapsed,
            diag_leg=job.get("diag_legenda", ""),
        )
    except Exception as exc:
        registrar_ultimo_erro(f"Sugestao legenda: {_mascarar_segredo(exc)[:100]}")
        enviar_mensagem_privada(f"⚠️ Erro ao refazer legenda: <code>{_esc(str(exc)[:100])}</code>")
    finally:
        VIDEO_LOCK.release()


def processar_sugestao_estoico_texto(texto):
    with STATE_LOCK:
        job_id = ESTADO.get("aguardando_sugestao_job", "")
        ts_sug = float(ESTADO.get("aguardando_sugestao_ts") or 0.0)
    if not job_id or (time.time() - ts_sug > 1800):
        _limpar_modo_sugestao()
        return False

    t = (texto or "").strip()
    if not t:
        return False
    low = t.lower()

    if low in ("cancelar", "voltar", "sair"):
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada("↩️ Modo de ajuste cancelado.", reply_markup=montar_botoes_estoico_revisao(job_id))
        return True

    jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
    job = jobs.get(job_id)
    if not job or not os.path.exists(job.get("path", "")):
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada("⚠️ Prévia expirada. Reenvie o vídeo.")
        return True

    m_tit = re.match(r"^(?:t[ií]tulo|title)\s*[:\-]\s*(.+)$", t, re.IGNORECASE | re.DOTALL)
    if m_tit:
        novo_tit = re.sub(r"\s+", " ", m_tit.group(1)).strip()[:85]
        job["titulo"] = novo_tit
        job["titulo_manual"] = True
        job.setdefault("notas", []).append(f"titulo:{novo_tit[:40]}")
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada(
            f"✅ Título atualizado para: <b>{_esc(novo_tit)}</b>\n"
            "Quando estiver tudo certo, toque em <b>✅ Aprovar Vídeo</b>.",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
        return True

    m_desc = re.match(r"^(?:descri[cç][aã]o|desc|legenda\s+post)\s*[:\-]\s*(.+)$", t, re.IGNORECASE | re.DOTALL)
    if m_desc:
        nova_desc = re.sub(r"\s+", " ", m_desc.group(1)).strip()[:400]
        job["descricao_ia"] = nova_desc
        job["desc_manual"] = True
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada(
            f"✅ Descrição atualizada!\n<code>{_esc(nova_desc[:240])}</code>",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
        return True

    m_tags = re.match(r"^(?:hashtags?|tags?)\s*[:\-]\s*(.+)$", t, re.IGNORECASE | re.DOTALL)
    if m_tags:
        raw_tags = re.findall(r"#?([A-Za-z0-9À-ÿ]+)", m_tags.group(1))
        novas_tags = _limpar_hashtags(raw_tags)
        job["hashtags"] = novas_tags
        job["tags_manual"] = True
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada(
            f"✅ Hashtags atualizadas: <code>{_esc(' '.join('#' + h for h in novas_tags))}</code>",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
        return True

    if any(p in low for p in ("sem legenda", "tirar legenda", "remover legenda", "apagar legenda")):
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada("🧹 Removendo legendas do vídeo (leva só alguns segundos)...")
        threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "sem_legenda"), daemon=True).start()
        return True

    if any(p in low for p in ("refazer legenda", "legenda", "legendas", "legendar", "tentar de novo", "tenta de novo")):
        _limpar_modo_sugestao(job_id)
        threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "refazer"), daemon=True).start()
        return True

    if GEMINI_API_KEY:
        prompt_int = (
            "Classifique o pedido do usuario sobre um video curto em JSON valido:\n"
            '{"acao":"refazer_legenda|sem_legenda|titulo|descricao|hashtags|enquadramento|outro","valor":""}\n'
            "Use 'refazer_legenda' se pedir para colocar/corrigir/sincronizar legenda na fala.\n"
            "Use 'titulo', 'descricao' ou 'hashtags' se mandar texto novo para esses campos.\n"
            "Use 'enquadramento' se pedir zoom, rosto, ombros, subir, descer, cor, luz, estilo ou vinheta.\n"
            f"Pedido: {t[:240]}"
        )
        resp_int = chamar_gemini(prompt_int, max_tokens=120, temperature=0.0, timeout=15, response_json=True)
        if resp_int:
            try:
                obj = json.loads(resp_int.strip())
                ac_i = str(obj.get("acao") or "").lower()
                val_i = str(obj.get("valor") or "").strip()
                if ac_i == "refazer_legenda":
                    _limpar_modo_sugestao(job_id)
                    threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "refazer"), daemon=True).start()
                    return True
                if ac_i == "sem_legenda":
                    _limpar_modo_sugestao(job_id)
                    threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "sem_legenda"), daemon=True).start()
                    return True
                if ac_i == "titulo" and val_i:
                    job["titulo"] = val_i[:85]
                    job["titulo_manual"] = True
                    jobs[job_id] = job
                    _salvar_json(ARQ_ESTOICO_JOBS, jobs)
                    _limpar_modo_sugestao(job_id)
                    enviar_mensagem_privada(
                        f"✅ Título atualizado para: <b>{_esc(job['titulo'])}</b>",
                        reply_markup=montar_botoes_estoico_revisao(job_id),
                    )
                    return True
                if ac_i == "descricao" and val_i:
                    job["descricao_ia"] = val_i[:400]
                    job["desc_manual"] = True
                    jobs[job_id] = job
                    _salvar_json(ARQ_ESTOICO_JOBS, jobs)
                    _limpar_modo_sugestao(job_id)
                    enviar_mensagem_privada(
                        f"✅ Descrição atualizada!\n<code>{_esc(job['descricao_ia'][:240])}</code>",
                        reply_markup=montar_botoes_estoico_revisao(job_id),
                    )
                    return True
            except Exception:
                pass

    job.setdefault("notas", []).append(t[:180])
    jobs[job_id] = job
    _salvar_json(ARQ_ESTOICO_JOBS, jobs)
    _limpar_modo_sugestao(job_id)

    if any(p in low for p in ("zoom", "rosto", "ombro", "subir", "descer", "cor", "luz", "estilo", "vinheta", "claro", "escuro", "nitidez", "enquadr")):
        enviar_mensagem_privada(
            f"📝 Anotei sua observação: <i>{_esc(t[:180])}</i>\n\n"
            f"Ajuste de <b>estilo/luz/nitidez/zoom</b> é aplicado na base original:\n"
            f"• <code>ESTOICO_STYLE</code> = <code>ouro_solar</code> | <code>marfim_limpo</code> | <code>bronze_noite</code> (atual: <code>{_esc(ESTOICO_STYLE)}</code>)\n"
            f"• <code>ESTOICO_SHARP</code> = <code>0.0</code> a <code>0.80</code> (atual: <code>{ESTOICO_SHARP:.2f}</code>)\n"
            f"• <code>ESTOICO_Y_ANCHOR</code> = <code>0.45</code> sobe · <code>0.62</code> desce (atual: <code>{ESTOICO_Y_ANCHOR:.2f}</code>)",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
    else:
        enviar_mensagem_privada(
            f"📝 Anotei: <i>{_esc(t[:180])}</i>\n\n"
            "O que consigo aplicar automaticamente agora neste vídeo:\n"
            "• <code>refazer legenda</code> (ou <code>sem legenda</code>)\n"
            "• <code>título: novo título</code>\n"
            "• <code>descrição: novo texto</code>\n"
            "• <code>hashtags: tag1 tag2 tag3</code>",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
    return True


def processar_callback_admin(cb):
    cb_id = cb.get("id")
    data = str(cb.get("data") or "")
    if cb_id:
        telegram_api("answerCallbackQuery", {"callback_query_id": cb_id})

    if ":" not in data:
        return
    acao, job_id = data.split(":", 1)

    if acao == "est_cancel_sug":
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada("↩️ Ajuste cancelado.", reply_markup=montar_botoes_estoico_revisao(job_id))
        return

    if acao == "est_del":
        _limpar_modo_sugestao(job_id)
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        job = jobs.pop(job_id, None)
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        _limpar_arquivos_job_estoico(job, manter_final=False)
        enviar_mensagem_privada("🗑️ Vídeo descartado e removido da memória.")
        return

    if acao not in ("est_apr", "est_rev", "est_sug", "est_all", "est_yt", "est_ig", "est_fb", "est_tt", "est_pub"):
        return

    jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
    job = jobs.get(job_id)
    if not job or not os.path.exists(job.get("path", "")):
        _limpar_modo_sugestao(job_id)
        enviar_mensagem_privada("⚠️ Prévia expirada (servidor reiniciou ou foi descartada). Reenvie o vídeo.")
        return

    if acao == "est_sug":
        with STATE_LOCK:
            ESTADO["aguardando_sugestao_job"] = job_id
            ESTADO["aguardando_sugestao_ts"] = time.time()
        bt_cancel = {"inline_keyboard": [[{"text": "✖️ Cancelar", "callback_data": f"est_cancel_sug:{job_id}"}]]}
        enviar_mensagem_privada(
            "✏️ <b>Envie agora uma mensagem normal dizendo o que mudar:</b>\n"
            "• <code>refazer legenda</code> — refaz só a legenda (zero corte + retry 503)\n"
            "• <code>sem legenda</code> — remove legendas rápido\n"
            "• <code>título: Seu novo título</code>\n"
            "• <code>descrição: Sua nova descrição</code>\n"
            "• <code>hashtags: estoicismo disciplina foco</code>",
            reply_markup=bt_cancel,
        )
        return

    if acao == "est_rev":
        _limpar_modo_sugestao(job_id)
        job["aprovado"] = False
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        enviar_mensagem_privada(
            "↩️ Voltamos para a <b>Revisão</b>. Baixe/assista ou sugira mudanças antes de aprovar.",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
        return

    if acao == "est_apr":
        _limpar_modo_sugestao(job_id)
        job["aprovado"] = True
        jobs[job_id] = job
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        with STATE_LOCK:
            ESTADO["ultimo_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} (aprovado)"
        _mostrar_painel_publicacao(job_id, job)
        return

    if not job.get("aprovado"):
        enviar_mensagem_privada(
            "⏸️ Primeiro assista e toque em <b>✅ Aprovar Vídeo</b> para liberar a publicação.",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )
        return

    caminho = job["path"]
    titulo = job.get("titulo") or "Reflexão Estoica — Dom Oliver"
    desc = _montar_desc_estoico(job)

    alvos = {
        "est_all": ["yt", "ig", "fb", "tt"],
        "est_pub": ["yt", "ig", "fb", "tt"],
        "est_yt": ["yt"],
        "est_ig": ["ig"],
        "est_fb": ["fb"],
        "est_tt": ["tt"],
    }[acao]

    nomes = {
        "yt": "YouTube (Estoicismo)",
        "ig": f"Instagram ({INSTAGRAM_VITRINE})",
        "fb": "Facebook Page",
        "tt": f"TikTok ({TIKTOK_PRINCIPAL})",
    }
    enviar_mensagem_privada("🚀 Publicando em: <b>" + ", ".join(nomes[a] for a in alvos) + "</b>...")

    resultados = []
    publicados = job.get("publicados") or {}
    for rede in alvos:
        if rede == "yt":
            res, info = upload_youtube_short(
                caminho,
                f"{titulo[:88]} #shorts",
                desc,
                ["estoicismo", "domoliver", "disciplina", "shorts"],
                canal="estoico",
            )
        elif rede == "ig":
            res, info = upload_instagram_reel(caminho, desc)
        elif rede == "fb":
            res, info = upload_facebook_page_video(caminho, desc)
        else:
            res, info = upload_tiktok_inbox(caminho)

        if res:
            publicados[rede] = res
            resultados.append(f"• {nomes[rede]}: ✅ <code>{_esc(res)}</code>")
        else:
            resultados.append(f"• {nomes[rede]}: ⚠️ <code>{_esc(info)}</code>")

    job["publicados"] = publicados
    jobs[job_id] = job
    _salvar_json(ARQ_ESTOICO_JOBS, jobs)

    with STATE_LOCK:
        ESTADO["ultimo_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} (pub:{','.join(publicados.keys()) or 'pendente'})"

    msg_res = (
        "📣 <b>Resultado — Dom Oliver | Estoicismo</b>\n"
        + "\n".join(resultados)
        + "\n\n<i>O vídeo continua salvo por até 6h para você postar nas outras redes ou tocar em Descartar.</i>"
    )
    enviar_mensagem_privada(msg_res, reply_markup=montar_botoes_estoico_publicar(job_id, desc))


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
    lojas_txt = ", ".join(f"{k}: {v}" for k, v in (dados.get("lojas") or {}).items()) or "nenhuma registrada desde o último boot"
    msg = (
        "📊 <b>RESUMO SEMANAL — ACHADOS MAGNUM</b>\n"
        f"🗓️ Semana: {_esc(semana_id)} (dados em /tmp/ desde {_esc(ESTADO['boot_str'])})\n"
        f"• Ofertas postadas: {dados.get('ofertas_total', 0)}\n"
        f"• Lojas usadas: {_esc(lojas_txt)}\n"
        f"• Erros registrados: {dados.get('erros', 0)}\n\n"
        "❓ <b>Check-in rápido de crescimento (responda quando puder):</b>\n"
        "1) Quantos inscritos novos entraram no @achadosmagnum e no WhatsApp esta semana?\n"
        f"2) Qual vídeo no {_esc(INSTAGRAM_VITRINE)} / YouTube trouxe mais visitas ao perfil?"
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

                if (
                    AUTO_SHORT_ACHADOS
                    and _status_deps_achados() == "ok"
                    and int(slots.get("shorts", 0)) < MAX_SHORTS_DIA
                ):
                    slots["shorts"] = int(slots.get("shorts", 0)) + 1
                    salvar_slots_hoje(slots)
                    threading.Thread(
                        target=executar_short_achados, args=(oferta, False), daemon=True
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
# COMANDOS ADMIN NO TELEGRAM (/garimpo, /testeshort, /short, /video, /status...)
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
            "• <code>/testeshort</code> — gera 1 Short de teste do Achados Magnum agora\n"
            "• <code>/short [termo]</code> — gera Short para um produto específico\n"
            "• <code>/video [tema]</code> — roteiro curto para @dom_oliver_7\n"
            "• <code>/upload</code> — link privado para vídeo original (até 200 MB)\n"
            "• <b>Enviar vídeo (&lt;= 20 MB)</b> — Ouro Solar + Revisão (Baixar · Aprovar · Mudança) → Publicar\n"
            "• <code>/enquete</code> — dispara enquete anônima no canal\n"
            "• <code>/resumo</code> — prévia do resumo semanal\n"
            "• <code>/playbook</code> — regras operacionais e janela segura\n"
            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e redes",
            reply_markup=montar_botao_upload_web("📤 Subir Vídeo Original (até 200 MB)"),
        )
        return

    if low.startswith("/upload"):
        bt = montar_botao_upload_web("📤 Abrir Página de Upload (até 200 MB)")
        if bt:
            enviar_mensagem_privada(
                "📤 <b>Upload Privado — Dom Oliver | Estoicismo</b>\n"
                "Toque no botão abaixo para subir seu vídeo em qualidade original (até <b>200 MB</b>). "
                "Eu edito automaticamente e te mando a prévia pronta aqui no chat!",
                reply_markup=bt,
            )
        else:
            enviar_mensagem_privada("⚠️ Upload Web indisponível (verifique TELEGRAM_TOKEN ou UPLOAD_TOKEN).")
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

    if low.startswith("/testeshort") or low.startswith("/short"):
        if _status_deps_achados() != "ok":
            enviar_mensagem_privada(
                f"⚠️ Dependências pendentes: <code>{_esc(_status_deps_achados())}</code>\n"
                f"Erros: <code>{_esc(json.dumps(_DEP_ERROS, ensure_ascii=False))}</code>"
            )
            return
        termo = t[6:].strip() if low.startswith("/short") else ""
        enviar_mensagem_privada("🎬 Gerando Short de teste do Achados Magnum (aguarde 30–60s)...")
        if termo:
            eleg, _, _, _ = garimpar_todas_lojas(termo, modo_garimpo=True)
            oferta = eleg[0] if eleg else None
        else:
            oferta = escolher_melhor_oferta_ciclo()
        if not oferta:
            oferta = {
                "id": "teste_demo",
                "loja": "Amazon",
                "titulo": "Parafusadeira e Furadeira de Impacto Bivolt (Exemplo de Teste)",
                "preco": 199.90,
                "preco_antigo": 0.0,
                "desconto_pct": 0,
                "link": CANAL_TELEGRAM_URL,
                "imagem": "",
                "beneficios": [],
            }
        executar_short_achados(oferta, manual=True)
        return

    if low.startswith("/playbook"):
        enviar_mensagem_privada(
            f"📘 <b>PLAYBOOK ACHADOS MAGNUM ({_esc(VERSAO)})</b>\n"
            "• Custo: R$ 0,00 | Silêncio: 22h às 06h59 BRT\n"
            f"• Slots de oferta: {HORARIOS_OFERTA} | Máx. {MAX_LOJA_SEGUIDA}x seguidas da mesma loja\n"
            f"• Ticket mínimo: {_esc(formatar_brl(TICKET_MINIMO))} | Vitrine IG: {_esc(INSTAGRAM_VITRINE)}\n"
            "• Achados Magnum: automação total (Telegram + Shorts YT + botão WhatsApp)\n"
            f"• Dom Oliver | Estoicismo: /upload até 200 MB + Turbo Estúdio + botões individuais (YT · IG · FB · TikTok {_esc(TIKTOK_PRINCIPAL)})\n"
            "• Contas ISOLADAS: IG @dom.oliver_7 · TikTok @adrianomotosdeoli8 · YT @dom.oliver_7 · YT @adrianomotosdeoliveira"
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
                        cb_chat = str((cb.get("message") or {}).get("chat", {}).get("id", ""))
                        if cb_chat == str(ADMIN_CHAT_ID):
                            threading.Thread(
                                target=processar_callback_admin, args=(cb,), daemon=True
                            ).start()
                        continue

                    msg = upd.get("message") or {}
                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    if chat_id != str(ADMIN_CHAT_ID):
                        continue
                    if msg.get("video") or (
                        msg.get("document")
                        and str((msg.get("document") or {}).get("mime_type", "")).startswith("video/")
                    ):
                        threading.Thread(
                            target=processar_video_estoico_recebido, args=(msg,), daemon=True
                        ).start()
                    elif msg.get("text"):
                        txt_in = str(msg["text"])
                        if not txt_in.strip().startswith("/"):
                            with STATE_LOCK:
                                _tem_sug = bool(ESTADO.get("aguardando_sugestao_job"))
                            if _tem_sug:
                                threading.Thread(
                                    target=processar_sugestao_estoico_texto, args=(txt_in,), daemon=True
                                ).start()
                                continue
                        threading.Thread(
                            target=processar_comando_admin, args=(txt_in,), daemon=True
                        ).start()
            else:
                time.sleep(5)
        except Exception as exc:
            if "timed out" not in str(exc).lower():
                registrar_ultimo_erro(f"getUpdates: {_mascarar_segredo(exc)[:100]}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP (/ping, /Health, /upload, /compartilhar, /media/<tok>.mp4) + AUTO-PING
# ==============================================================================
def montar_texto_health():
    dt = agora_brt()
    slots = obter_slots_hoje()
    with STATE_LOCK:
        proxies_txt = " | ".join(
            f"{k}({v['status']})" for k, v in ESTADO["proxies"].items()
        )
        boot_s = ESTADO["boot_str"]
        ult_c = ESTADO["ultimo_ciclo"]
        ping_s = ESTADO["auto_ping_str"]
        err_s = ESTADO["erro_scraper"]
        ult_e = ESTADO["ultimo_erro"]
        ult_short = ESTADO["ultimo_short"]
        ult_est = ESTADO["ultimo_estoico"]

    deps_err_txt = (
        " | ".join(f"{k}: {v}" for k, v in _DEP_ERROS.items()) if _DEP_ERROS else "nenhum"
    )
    sem = _ler_json(ARQ_SEMANAL, {"enviado_domingo": False})
    linhas = [
        f"Bot Magnum Online ({VERSAO})",
        f"BRT: {dt.strftime('%d/%m/%Y %H:%M:%S BRT')}",
        f"Boot: {boot_s}",
        f"Ultimo ciclo: {ult_c}",
        f"Auto-ping 24h: {ping_s}",
        f"Python: {sys.version.split()[0]}",
        f"Proxies: {proxies_txt}",
        f"Video Achados: deps={_status_deps_achados()} | yt={_status_yt('achados')} | auto_short={AUTO_SHORT_ACHADOS} | ultimo={ult_short}",
        f"Upload/Download Web: {'ok(' + _obter_upload_token()[1] + ')' if _obter_upload_token()[0] else 'off'} (max 200MB)",
        f"Video Estoico: deps={_status_deps_estoico()} | style={ESTOICO_STYLE} | sharp={ESTOICO_SHARP:.2f} | progbar={ESTOICO_PROGBAR} | leg_y={ESTOICO_LEG_Y} | y_anchor={ESTOICO_Y_ANCHOR:.2f} | etapa={ESTADO.get('etapa_estoico', 'livre')} ({ESTADO.get('etapa_estoico_ts', '-')}) | yt={_status_yt('estoico')} | ig={_status_ig()} | fb={_status_fb_estoico()} | tiktok={_status_tiktok()} | ultimo={ult_est}",
        f"Deps Erros: {deps_err_txt}",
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

    def _servir_media_mp4(self, caminho, only_head=False):
        m = re.fullmatch(r"/media/([A-Za-z0-9_-]{16,80})\.mp4", caminho)
        if not m:
            self._enviar(404, "text/plain; charset=utf-8", b"Not Found", only_head=only_head)
            return
        arq = _obter_midia_temporaria(m.group(1))
        if not arq:
            self._enviar(404, "text/plain; charset=utf-8", b"Expired", only_head=only_head)
            return
        tam = os.path.getsize(arq)
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(tam))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not only_head:
            with open(arq, "rb") as f:
                shutil.copyfileobj(f, self.wfile)

    def _servir_download_estoico(self, caminho, query, only_head=False):
        qs = urllib.parse.parse_qs(query)
        k = (qs.get("k") or [""])[0]
        if not _token_upload_valido(k):
            self._enviar(403, "text/plain; charset=utf-8", b"Acesso negado", only_head=only_head)
            return
        m = re.fullmatch(r"/download/([A-Za-z0-9_-]{4,40})", caminho)
        if not m:
            self._enviar(404, "text/plain; charset=utf-8", b"Not Found", only_head=only_head)
            return
        job_id = m.group(1)
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        job = jobs.get(job_id) or {}
        arq = job.get("path", "")
        if not arq or not os.path.exists(arq):
            self._enviar(404, "text/plain; charset=utf-8", b"Video expirado ou descartado", only_head=only_head)
            return
        tam = os.path.getsize(arq)
        self.send_response(200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(tam))
        self.send_header("Content-Disposition", f'attachment; filename="dom_oliver_{job_id}.mp4"')
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        if not only_head:
            with open(arq, "rb") as f:
                shutil.copyfileobj(f, self.wfile)

    def do_HEAD(self):
        parsed = urllib.parse.urlparse(self.path)
        caminho = parsed.path
        low = caminho.lower()
        if low in ("/ping", "/ping/"):
            self._enviar(200, "text/plain; charset=utf-8", b"OK", only_head=True)
        elif low.startswith("/media/"):
            self._servir_media_mp4(caminho, only_head=True)
        elif low.startswith("/download/"):
            self._servir_download_estoico(caminho, parsed.query, only_head=True)
        elif low in ("/health", "/", "/compartilhar"):
            self._enviar(200, "text/plain; charset=utf-8", b"", only_head=True)
        else:
            self._enviar(404, "text/plain; charset=utf-8", b"", only_head=True)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        caminho = parsed.path
        low = caminho.lower()

        if low in ("/ping", "/ping/"):
            self._enviar(200, "text/plain; charset=utf-8", b"OK")
            return

        if low == "/health":
            txt = montar_texto_health().encode("utf-8")
            self._enviar(200, "text/plain; charset=utf-8", txt)
            return

        if low.startswith("/media/"):
            self._servir_media_mp4(caminho, only_head=False)
            return

        if low.startswith("/download/"):
            self._servir_download_estoico(caminho, parsed.query, only_head=False)
            return

        if low == "/compartilhar":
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

        if low == "/upload":
            qs = urllib.parse.parse_qs(parsed.query)
            k = (qs.get("k") or [""])[0]
            if not _token_upload_valido(k):
                self._enviar(403, "text/plain; charset=utf-8", b"Acesso negado")
                return
            k_esc = html.escape(k)
            pagina = (
                "<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<meta name='robots' content='noindex,nofollow'>"
                "<title>Upload — Dom Oliver | Estoicismo</title>"
                "<style>"
                "body{margin:0;padding:20px;background:#0d0f14;color:#f5f1e6;font-family:system-ui,-apple-system,sans-serif}"
                ".card{max-width:460px;margin:20px auto;background:#161922;border:1px solid #302b20;border-radius:16px;padding:22px}"
                "h2{margin:0 0 6px;font-size:20px;color:#f0bc4a}"
                "p{margin:0 0 16px;font-size:14px;color:#cfc9ba;line-height:1.45}"
                "label{display:block;font-size:13px;color:#cfc9ba;margin-bottom:6px}"
                "input[type=file],input[type=text]{width:100%;box-sizing:border-box;padding:12px;border-radius:10px;"
                "border:1px solid #3b3f4c;background:#0d0f14;color:#f5f1e6;margin-bottom:14px;font-size:15px}"
                "button{width:100%;padding:14px;border:0;border-radius:10px;background:#f0bc4a;color:#0d0f14;"
                "font-weight:700;font-size:16px;cursor:pointer}"
                "button:disabled{opacity:.55}"
                ".bar{width:100%;height:10px;background:#242936;border-radius:99px;overflow:hidden;margin-top:14px;display:none}"
                ".fill{height:100%;width:0%;background:#f0bc4a;transition:width .15s}"
                "#st{margin-top:12px;font-size:14px;line-height:1.45;color:#e6dfce}"
                "</style></head><body><div class='card'>"
                "<h2>🏛️ Dom Oliver | Estoicismo</h2>"
                "<p>Envie seu vídeo original (até <b>200 MB</b>). Sem compressão manual: "
                "eu edito no servidor (cortes, close no rosto, cor cinema, -14 LUFS e legendas) e te mando a prévia no Telegram.</p>"
                f"<input type='hidden' id='k' value='{k_esc}'>"
                "<label>1) Escolha o vídeo na galeria</label>"
                "<input type='file' id='f' accept='video/*'>"
                "<label>2) Título curto (opcional — se deixar vazio, eu crio pela sua fala)</label>"
                "<input type='text' id='t' maxlength='90' placeholder='Ex.: Disciplina vence motivação'>"
                "<button id='btn' onclick='subir()'>Enviar para Edição Turbo Estúdio</button>"
                "<div class='bar' id='bar'><div class='fill' id='fill'></div></div>"
                "<div id='st'></div>"
                "</div><script>"
                "function subir(){"
                "var fi=document.getElementById('f'),t=document.getElementById('t').value.trim(),"
                "k=document.getElementById('k').value,btn=document.getElementById('btn'),"
                "st=document.getElementById('st'),bar=document.getElementById('bar'),fill=document.getElementById('fill');"
                "if(!fi.files||!fi.files.length){st.textContent='Escolha um vídeo primeiro.';return;}"
                "var file=fi.files[0];"
                "if(file.size>209715200){st.textContent='Vídeo maior que 200 MB.';return;}"
                "btn.disabled=true;bar.style.display='block';fill.style.width='0%';"
                "st.textContent='Enviando '+ (file.size/1048576).toFixed(1) +' MB... mantenha esta tela aberta.';"
                "var x=new XMLHttpRequest();"
                "x.open('POST','/upload?k='+encodeURIComponent(k)+'&t='+encodeURIComponent(t),true);"
                "x.setRequestHeader('Content-Type',file.type||'video/mp4');"
                "x.upload.onprogress=function(e){if(e.lengthComputable){var p=Math.round(e.loaded*100/e.total);"
                "fill.style.width=p+'%';st.textContent='Enviando... '+p+'% ('+(e.loaded/1048576).toFixed(1)+' / '+(e.total/1048576).toFixed(1)+' MB)';}};"
                "x.onload=function(){btn.disabled=false;if(x.status===202||x.status===200){"
                "fill.style.width='100%';st.innerHTML='✅ Recebido! Pode voltar ao Telegram — vou te avisar cada etapa ([1/4] → [4/4]).';"
                "}else{st.textContent='⚠️ Erro ('+x.status+'): '+x.responseText;}};"
                "x.onerror=function(){btn.disabled=false;st.textContent='⚠️ Falha de conexão durante o envio. Tente novamente.';};"
                "x.send(file);"
                "}"
                "</script></body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(pagina)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            self.end_headers()
            self.wfile.write(pagina)
            return

        if low == "/":
            msg = f"Bot Magnum Online ({VERSAO})".encode("utf-8")
            self._enviar(200, "text/plain; charset=utf-8", msg)
            return

        self._enviar(404, "text/plain; charset=utf-8", b"Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.lower() != "/upload":
            self._enviar(404, "text/plain; charset=utf-8", b"Not Found")
            return
        qs = urllib.parse.parse_qs(parsed.query)
        k = (qs.get("k") or [""])[0]
        if not _token_upload_valido(k):
            self._enviar(403, "text/plain; charset=utf-8", b"Acesso negado")
            return
        legenda_orig = (qs.get("t") or [""])[0].strip()[:120]
        try:
            content_len = int(self.headers.get("Content-Length") or "0")
        except Exception:
            content_len = 0
        if content_len <= 0:
            self._enviar(400, "text/plain; charset=utf-8", b"Content-Length ausente")
            return
        if content_len > UPLOAD_WEB_MAX_BYTES:
            self._enviar(413, "text/plain; charset=utf-8", b"Video maior que 200 MB")
            return
        if not VIDEO_LOCK.acquire(blocking=False):
            self._enviar(429, "text/plain; charset=utf-8", b"Ja existe um video em edicao. Aguarde.")
            return

        job_id = str(int(time.time()))
        prefixo = f"/tmp/estoico_{job_id}"
        caminho_in = f"{prefixo}_in.mp4"
        restante = content_len
        recebido = 0
        try:
            with open(caminho_in, "wb") as f:
                while restante > 0:
                    bloco = self.rfile.read(min(262144, restante))
                    if not bloco:
                        break
                    f.write(bloco)
                    recebido += len(bloco)
                    restante -= len(bloco)
            if recebido < 1000:
                if os.path.exists(caminho_in):
                    os.remove(caminho_in)
                VIDEO_LOCK.release()
                self._enviar(400, "text/plain; charset=utf-8", b"Arquivo vazio ou invalido")
                return
        except Exception as exc:
            if os.path.exists(caminho_in):
                try:
                    os.remove(caminho_in)
                except Exception:
                    pass
            VIDEO_LOCK.release()
            registrar_ultimo_erro(f"Upload Web read: {_mascarar_segredo(exc)[:90]}")
            self._enviar(500, "text/plain; charset=utf-8", b"Erro ao receber video")
            return

        threading.Thread(
            target=processar_video_estoico_web,
            args=(caminho_in, prefixo, job_id, legenda_orig, recebido),
            daemon=True,
        ).start()
        resp = json.dumps({"ok": True, "job_id": job_id, "bytes": recebido}).encode("utf-8")
        self._enviar(202, "application/json; charset=utf-8", resp)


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
                    f"{agora_brt().strftime('%H:%M BRT')} (erro: {str(exc)[:40]})"
                )


def loop_agendador():
    while True:
        try:
            executar_ciclo()
        except Exception as exc:
            registrar_ultimo_erro(f"Ciclo: {_mascarar_segredo(exc)[:120]}")
        time.sleep(60)


def main():
    inicializar_status_proxies()
    print(
        f"Bot Magnum ({VERSAO}) iniciado na porta {PORT} | "
        f"deps_achados={_status_deps_achados()} | deps_estoico={_status_deps_estoico()}",
        flush=True,
    )
    if _DEP_ERROS:
        print(f"Deps Erros: {_DEP_ERROS}", flush=True)
    threading.Thread(target=iniciar_servidor_http, daemon=True).start()
    threading.Thread(target=auto_ping_render, daemon=True).start()
    threading.Thread(target=escutar_comandos_admin, daemon=True).start()
    loop_agendador()


if __name__ == "__main__":
    main()
