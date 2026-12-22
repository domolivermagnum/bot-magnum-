#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Magnum - Achados Magnum + Dom Oliver | Estoicismo (2026-12-22-v14.5)
Operacao 100% gratuita (R$ 0,00) | Render Free (512 MB RAM, Python 3.11+ / 3.14)
Novidades v14.5:
- Upload web privado (/upload) em streaming para videos > 20 MB (ate 200 MB, zero compressao manual)
- Enquadramento Estúdio Foco Total no Rosto (push-in progressivo 1.08->1.44x, close 1.34<->1.50x)
- Color grade cinema aprimorado (highlight roll-off p/ janelas estouradas, pele natural, vinheta PI/3.9)
- Legendas sincronizadas com o audio POS-CORTE (JSON estruturado + titulo/descricao/hashtags automaticos)
- Timeout/extracao leve 16kHz mono 24kbps para eliminar Read timed out no Gemini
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


def _float_env(nome, padrao, minimo, maximo):
    try:
        v = float(_limpar_aspas(os.environ.get(nome, "")))
        if math.isfinite(v):
            return max(minimo, min(maximo, v))
    except Exception:
        pass
    return padrao


# ==============================================================================
# CONFIGURACAO E VARIAVEIS DE AMBIENTE (ZERO SEGREDOS NO CODIGO)
# ==============================================================================
VERSAO = "2026-12-22-v14.5"
BRT = timezone(timedelta(hours=-3))

PORT = int(os.environ.get("PORT", "10000"))
RENDER_EXTERNAL_URL = _limpar_aspas(
    os.environ.get("RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com")
).rstrip("/")

TELEGRAM_TOKEN = _limpar_aspas(os.environ.get("TELEGRAM_TOKEN", ""))
ADMIN_CHAT_ID = _limpar_aspas(os.environ.get("ADMIN_CHAT_ID", "1602279196"))
CANAL_ID = _limpar_aspas(os.environ.get("CANAL_ID", "-1005729333678"))
UPLOAD_TOKEN_ENV = _limpar_aspas(os.environ.get("UPLOAD_TOKEN", ""))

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

# Ajuste opcional de enquadramento facial do Estoicismo (0.20=topo, 0.56=rosto central/carro, 0.75=baixo)
ESTOICO_Y_ANCHOR = _float_env("ESTOICO_Y_ANCHOR", 0.56, 0.20, 0.75)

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
UPLOAD_MAX_BYTES = 200 * 1024 * 1024  # Limite pagina web /upload (200 MB em streaming)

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
    """Usa UPLOAD_TOKEN do Render; se ausente, deriva chave estavel do TELEGRAM_TOKEN (invalidada ao rotacionar)."""
    if UPLOAD_TOKEN_ENV and len(UPLOAD_TOKEN_ENV) >= 8:
        return UPLOAD_TOKEN_ENV
    if TELEGRAM_TOKEN:
        msg = f"magnum-upload-v1:{ADMIN_CHAT_ID}".encode("utf-8")
        return hmac.new(TELEGRAM_TOKEN.encode("utf-8"), msg, hashlib.sha256).hexdigest()[:32]
    return ""


def _validar_upload_token(cand):
    esperado = _obter_upload_token()
    if not esperado or not cand:
        return False
    return hmac.compare_digest(str(cand).strip(), esperado)


def _url_upload_privada():
    tok = _obter_upload_token()
    if not tok:
        return ""
    return f"{RENDER_EXTERNAL_URL}/upload?k={urllib.parse.quote(tok)}"


def _mascarar_segredo(texto):
    s = str(texto or "")
    upload_tok = _obter_upload_token()
    for seg in (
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
        UPLOAD_TOKEN_ENV,
        upload_tok,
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


def _status_upload_web():
    if not _obter_upload_token():
        return "indisponivel"
    return "ok(env)" if UPLOAD_TOKEN_ENV else "ok(derivado)"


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


def montar_botoes_estoico(job_id, legenda_copia):
    copy_str = (legenda_copia or "Dom Oliver | Estoicismo #shorts #estoicismo")[:250].strip()
    return {
        "inline_keyboard": [
            [{"text": "🚀 Publicar em TODAS (YT · IG · FB · TT)", "callback_data": f"est_all:{job_id}"}],
            [
                {"text": "▶️ YouTube", "callback_data": f"est_yt:{job_id}"},
                {"text": "📸 Instagram", "callback_data": f"est_ig:{job_id}"},
            ],
            [
                {"text": "📘 Facebook", "callback_data": f"est_fb:{job_id}"},
                {"text": "🎵 TikTok (Inbox)", "callback_data": f"est_tt:{job_id}"},
            ],
            [
                {"text": "📋 Copiar Legenda", "copy_text": {"text": copy_str}},
                {"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"},
            ],
        ]
    }


def montar_botoes_upload():
    url = _url_upload_privada()
    if not url:
        return None
    return {
        "inline_keyboard": [
            [{"text": "📤 Enviar Vídeo Pesado (> 20 MB)", "url": url}],
        ]
    }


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
# COBERTURA IA (GEMINI COM FALLBACK DETERMINISTICO E JSON ESTRUTURADO)
# ==============================================================================
def chamar_gemini(
    prompt_txt,
    max_tokens=260,
    temperature=0.5,
    inline_audio_path=None,
    timeout=30,
    response_mime_type=None,
    modelos_override=None,
):
    if not GEMINI_API_KEY:
        return None
    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return None
    parts = [{"text": prompt_txt}]
    if inline_audio_path and os.path.exists(inline_audio_path):
        try:
            with open(inline_audio_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
            parts.append({"inline_data": {"mime_type": "audio/mp3", "data": b64}})
        except Exception as exc:
            registrar_ultimo_erro(f"Gemini audio read: {str(exc)[:80]}")
            return None

    modelos = modelos_override or ["gemini-4-hydrogen", "gemini-3.5-flash-lite"]
    gen_cfg = {"temperature": temperature, "maxOutputTokens": max_tokens}
    if response_mime_type:
        gen_cfg["responseMimeType"] = response_mime_type

    for mod in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"
        body = {
            "contents": [{"parts": parts}],
            "generationConfig": gen_cfg,
        }
        try:
            r = requests.post(url, json=body, timeout=timeout)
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
            registrar_ultimo_erro(f"Gemini ({mod}) {_mascarar_segredo(exc)[:100]}")
    return None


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


def _detectar_segmentos_fala(caminho_video, duracao_total, noise_db="-34dB", min_sil=0.45, pad=0.10):
    if duracao_total <= 0.5 or not _FFMPEG_EXE:
        return [(0.0, max(duracao_total, 0.5))]
    try:
        proc = subprocess.run(
            [
                _FFMPEG_EXE,
                "-hide_banner",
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
            timeout=120,
        )
        txt = proc.stderr.decode("utf-8", errors="ignore")
    except Exception:
        return [(0.0, duracao_total)]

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
        return [(0.0, duracao_total)]

    segs = []
    cursor = 0.0
    for s_ini, s_fim in silencios:
        corte_fim = min(duracao_total, s_ini + pad)
        if corte_fim - cursor >= 0.35:
            segs.append((round(cursor, 2), round(corte_fim, 2)))
        cursor = max(cursor, s_fim - pad)
    if duracao_total - cursor >= 0.35:
        segs.append((round(cursor, 2), round(duracao_total, 2)))

    if not segs:
        return [(0.0, duracao_total)]
    mesclados = [segs[0]]
    for a, b in segs[1:]:
        pa, pb = mesclados[-1]
        if a - pb < 0.18:
            mesclados[-1] = (pa, b)
        else:
            mesclados.append((a, b))
    return mesclados[:28]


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
# ENGINE #2: DOM OLIVER | ESTOICISMO (ESTUDIO / CINEMA REAL v14.5)
# ==============================================================================
def _normalizar_legendas_gemini(itens_brutos, dur_total):
    """Sanitiza timestamps (incl. conversao ms/estouro), evita sobreposicao e mantem ordem cronologica."""
    if not isinstance(itens_brutos, list) or dur_total <= 0.1:
        return []
    parsed = []
    for it in itens_brutos:
        if not isinstance(it, dict):
            continue
        txt = re.sub(r"\s+", " ", str(it.get("t") or it.get("text") or "")).strip()
        if not txt:
            continue
        try:
            s = float(it.get("s", it.get("start", 0.0)))
            e = float(it.get("e", it.get("end", 0.0)))
        except Exception:
            continue
        if not (math.isfinite(s) and math.isfinite(e)) or e <= s or s < 0:
            continue
        parsed.append([s, e, txt[:64]])

    if not parsed:
        return []

    max_e = max(x[1] for x in parsed)
    if max_e > dur_total * 20.0:
        for x in parsed:
            x[0] /= 1000.0
            x[1] /= 1000.0
        max_e = max(x[1] for x in parsed)
    if max_e > dur_total * 1.08:
        escala = dur_total / max_e
        for x in parsed:
            x[0] *= escala
            x[1] *= escala

    parsed.sort(key=lambda x: x[0])
    saida = []
    prev_end = 0.0
    for s, e, txt in parsed:
        s = max(prev_end, min(s, dur_total - 0.12))
        e = max(s + 0.18, min(e, dur_total))
        if s >= dur_total - 0.08:
            break
        saida.append((round(s, 2), round(e, 2), txt))
        prev_end = e
        if len(saida) >= 60:
            break
    return saida


def _gerar_legendas_e_meta_gemini(caminho_video_cortado, dur_corte, prefixo_tmp):
    """Transcreve o AUDIO FINAL JA CORTADO (16kHz mono 24kbps) e gera titulo/descricao/hashtags em 1 chamada."""
    meta_vazia = {"titulo": "", "descricao": "", "hashtags": []}
    if not GEMINI_API_KEY:
        return [], meta_vazia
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
        if not os.path.exists(mp3_leve) or os.path.getsize(mp3_leve) > 4 * 1024 * 1024:
            return [], meta_vazia

        prompt = (
            f"Este audio em Portugues-BR tem EXATAMENTE {dur_corte:.2f} segundos.\n"
            "Transcreva fielmente cada frase falada e devolva timestamps REAIS (em segundos, de 0.00 ate "
            f"{dur_corte:.2f}) sincronizados com o exato momento em que cada bloco e falado.\n"
            "REGRAS:\n"
            "- Blocos curtos de 2 a 4 palavras (max 34 caracteres), sem inventar palavras.\n"
            "- Marque 's' quando a primeira palavra do bloco comeca e 'e' quando a ultima termina.\n"
            "- Tambem crie 'titulo' (gancho forte max 70 chars), 'descricao' (2 linhas diretas para Reels/Shorts) "
            "e 'hashtags' (5 tags sem #).\n"
            "Responda APENAS JSON valido no formato:\n"
            '{"titulo":"...","descricao":"...","hashtags":["estoicismo","disciplina","domoliver","shorts","foco"],'
            '"legendas":[{"s":0.00,"e":1.45,"t":"texto falado"}]}'
        )
        resp = chamar_gemini(
            prompt,
            max_tokens=2200,
            temperature=0.1,
            inline_audio_path=mp3_leve,
            timeout=70,
            response_mime_type="application/json",
            modelos_override=["gemini-3.5-flash-lite", "gemini-4-hydrogen"],
        )
        if not resp:
            return [], meta_vazia

        raw_txt = resp.strip()
        raw_txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_txt).strip()
        try:
            obj = json.loads(raw_txt)
        except Exception:
            m = re.search(r"\{.*\}|\[.*\]", raw_txt, re.DOTALL)
            if not m:
                return [], meta_vazia
            obj = json.loads(m.group(0))

        if isinstance(obj, list):
            return _normalizar_legendas_gemini(obj, dur_corte), meta_vazia

        if isinstance(obj, dict):
            legs = _normalizar_legendas_gemini(obj.get("legendas") or [], dur_corte)
            tags_raw = obj.get("hashtags") or []
            tags = [
                re.sub(r"[^a-zA-Z0-9À-ÿ]", "", str(t)).lower()
                for t in tags_raw
                if str(t).strip()
            ][:6]
            meta = {
                "titulo": str(obj.get("titulo") or "").strip()[:80],
                "descricao": str(obj.get("descricao") or "").strip()[:450],
                "hashtags": [t for t in tags if t],
            }
            return legs, meta
        return [], meta_vazia
    except Exception as exc:
        registrar_ultimo_erro(f"Legenda Gemini: {str(exc)[:90]}")
        return [], meta_vazia
    finally:
        if os.path.exists(mp3_leve):
            try:
                os.remove(mp3_leve)
            except Exception:
                pass


def _criar_png_topo_estudio(caminho_png, largura=720, altura=1280):
    """Moldura editorial minimalista de estudio (degrade suave topo/base + marca discreta)."""
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for y in range(130):
        alpha = int(120 * (1.0 - (y / 130.0)) ** 1.6)
        d.line([(0, y), (largura, y)], fill=(6, 7, 10, alpha))
    for i in range(190):
        y = altura - 190 + i
        alpha = int(155 * (i / 190.0) ** 1.45)
        d.line([(0, y), (largura, y)], fill=(6, 7, 10, alpha))
    d.rectangle([largura // 2 - 48, 42, largura // 2 + 48, 45], fill=(228, 178, 72, 220))
    f_marca = _carregar_fonte(20)
    d.text((largura // 2, 66), "DOM OLIVER  |  ESTOICISMO", fill=(244, 226, 184, 215), font=f_marca, anchor="mm")
    im.save(caminho_png)


def _criar_png_legenda_estudio(texto, caminho_png, largura=720, altura_faixa=170):
    """Legenda padrao estudio: barra lateral dourada + palavra-chave em destaque ambar."""
    im = Image.new("RGBA", (largura, altura_faixa), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fonte = _carregar_fonte(40)
    linhas = _quebrar_linhas(d, texto.upper(), fonte, largura - 128)[:2]
    if not linhas:
        im.save(caminho_png)
        return

    todas = [re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w) for ln in linhas for w in ln.split()]
    palavra_dest = max((w for w in todas if len(w) >= 4), key=len, default="")

    altura_caixa = len(linhas) * 52 + 30
    y0 = (altura_faixa - altura_caixa) // 2
    x0, x1 = 46, largura - 46

    d.rounded_rectangle([x0, y0, x1, y0 + altura_caixa], radius=14, fill=(10, 10, 12, 210))
    d.rounded_rectangle([x0, y0 + 8, x0 + 6, y0 + altura_caixa - 8], radius=3, fill=(240, 188, 74, 255))

    y = y0 + 40
    for ln in linhas:
        palavras = ln.split()
        espaco_w = d.textbbox((0, 0), " ", font=fonte)[2]
        larguras = [d.textbbox((0, 0), w, font=fonte)[2] for w in palavras]
        total_w = sum(larguras) + espaco_w * max(len(palavras) - 1, 0)
        cx = (largura - total_w) // 2
        for w, lw in zip(palavras, larguras):
            w_limpa = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w)
            eh_dest = bool(palavra_dest and w_limpa == palavra_dest)
            cor = (255, 210, 96, 255) if eh_dest else (248, 248, 246, 255)
            d.text((cx + 2, y + 2), w, fill=(0, 0, 0, 215), font=fonte, anchor="lm")
            d.text((cx, y), w, fill=cor, font=fonte, anchor="lm")
            cx += lw + espaco_w
        y += 52
    im.save(caminho_png)


def editar_video_estoico(caminho_in, prefixo_tmp):
    if _status_deps_estoico() != "ok":
        return None, [], {}, _status_deps_estoico()

    dur_in = _duracao_midia(caminho_in)
    if dur_in < 0.8:
        return None, [], {}, "video_muito_curto"

    segs = _detectar_segmentos_fala(caminho_in, dur_in)
    video_corte = f"{prefixo_tmp}_corte.mp4"
    video_final = f"{prefixo_tmp}_final.mp4"
    png_topo = f"{prefixo_tmp}_topo.png"
    pngs_temp = []

    try:
        FPS_EST = 24
        y_base = ESTOICO_Y_ANCHOR
        y_hook_ini = max(0.20, y_base - 0.08)
        y_close_min = max(0.20, y_base - 0.02)
        y_close_max = min(0.76, y_base + 0.02)

        # Color grade cinema: highlight roll-off (segura janela estourada), pele natural, vinheta fechada
        grade = (
            "hqdn3d=1.2:1.2:3.5:3.5,"
            "curves=m='0/0 0.22/0.18 0.50/0.50 0.78/0.79 0.90/0.87 1/0.92',"
            "colorbalance=rs=-0.028:gs=-0.004:bs=0.032:"
            "rm=0.028:gm=0.012:bm=-0.030:"
            "rh=0.032:gh=0.022:bh=-0.032,"
            "eq=contrast=1.10:saturation=1.06:brightness=0.004,"
            "unsharp=5:5:0.70:5:5:0.0,"
            "vignette=PI/3.9"
        )
        filtros = []
        refs = []
        for idx, (s, e) in enumerate(segs):
            dur_seg = max(e - s, 0.4)
            n_frames = max(int(round(dur_seg * FPS_EST)), 10)
            ease_expr = f"(0.5-0.5*cos(PI*min(on/{n_frames},1)))"
            if idx == 0:
                # Gancho: aproximacao progressiva forte ate close total no rosto (tira teto e ombros)
                z_expr = f"1.08+0.36*{ease_expr}"
                y_frac = f"({y_hook_ini:.3f}+({y_base - y_hook_ini:.3f})*{ease_expr})"
                sway_expr = "sin(on/38)*(iw*0.004)"
            elif idx % 2 == 0:
                # Aproxima mais no close fechado (1.34 -> 1.50x)
                z_expr = f"1.34+0.16*{ease_expr}"
                y_frac = f"({y_close_min:.3f}+({y_close_max - y_close_min:.3f})*{ease_expr})"
                sway_expr = "sin(on/42)*(iw*0.0035)"
            else:
                # Respira sutil mantendo foco total no rosto (1.50 -> 1.36x)
                z_expr = f"1.50-0.14*{ease_expr}"
                y_frac = f"({y_close_max:.3f}-({y_close_max - y_close_min:.3f})*{ease_expr})"
                sway_expr = "cos(on/46)*(iw*0.0035)"

            x_expr = f"clip(iw/2-(iw/zoom/2)+{sway_expr},0,iw-iw/zoom)"
            y_expr = f"clip((ih-ih/zoom)*{y_frac},0,ih-ih/zoom)"
            vf_mov = (
                f"fps={FPS_EST},"
                "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                "crop=1080:1920:(iw-ow)/2:(ih-oh)*0.35,"
                f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d=1:s=720x1280:fps={FPS_EST}"
            )
            filtros.append(
                f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,{vf_mov},{grade},format=yuv420p[v{idx}]"
            )
            af_fade_out_st = max(dur_seg - 0.03, 0.01)
            filtros.append(
                f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d=0.025,afade=t=out:st={af_fade_out_st:.3f}:d=0.03[a{idx}]"
            )
            refs.append(f"[v{idx}][a{idx}]")

        filtros.append(f"{''.join(refs)}concat=n={len(segs)}:v=1:a=1[vc][ac]")
        filtros.append(
            "[ac]highpass=f=85,"
            "equalizer=f=180:t=q:w=1.2:g=2.5,"
            "equalizer=f=3200:t=q:w=1.5:g=3.0,"
            "acompressor=threshold=-20dB:ratio=3:attack=10:release=120:makeup=2,"
            "loudnorm=I=-14:TP=-1.0:LRA=9,asetpts=N/SR/TB[aout]"
        )

        _criar_png_topo_estudio(png_topo)
        pngs_temp.append(png_topo)
        filtros.append("[vc][1:v]overlay=0:0[vfinal]")

        cmd_corte = [
            _FFMPEG_EXE,
            "-y",
            "-loglevel",
            "error",
            "-i",
            caminho_in,
            "-i",
            png_topo,
            "-filter_complex",
            ";".join(filtros),
            "-map",
            "[vfinal]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-r",
            str(FPS_EST),
            "-threads",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            video_corte,
        ]
        res1 = subprocess.run(cmd_corte, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=360)
        if res1.returncode != 0 or not os.path.exists(video_corte):
            err1 = res1.stderr.decode("utf-8", errors="ignore")[:180]
            return None, [], {}, f"ffmpeg_corte_erro: {err1}"

        dur_corte = _duracao_midia(video_corte)
        legendas, meta_ia = _gerar_legendas_e_meta_gemini(video_corte, dur_corte, prefixo_tmp)
        if not legendas:
            os.replace(video_corte, video_final)
            return video_final, [], meta_ia, "ok_estudio_close_sem_legenda"

        inputs = [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", video_corte]
        ov_filtros = []
        last = "[0:v]"
        for i, (s, e, txt) in enumerate(legendas):
            p_png = f"{prefixo_tmp}_leg_{i}.png"
            _criar_png_legenda_estudio(txt, p_png)
            pngs_temp.append(p_png)
            inputs.extend(["-i", p_png])
            nxt = f"[ov{i}]"
            ov_filtros.append(f"{last}[{i+1}:v]overlay=0:985:enable='between(t,{s:.2f},{e:.2f})'{nxt}")
            last = nxt
        inputs.extend(
            [
                "-filter_complex",
                ";".join(ov_filtros),
                "-map",
                last,
                "-map",
                "0:a",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                video_final,
            ]
        )
        res2 = subprocess.run(inputs, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        if res2.returncode != 0 or not os.path.exists(video_final):
            os.replace(video_corte, video_final)
            return video_final, legendas, meta_ia, "ok_estudio_close_sem_overlay"
        return video_final, legendas, meta_ia, "ok_estudio_close"
    except Exception as exc:
        return None, [], {}, f"estoico_exc:{str(exc)[:120]}"
    finally:
        for p in pngs_temp + [video_corte]:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass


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
# PIPELINES COMPLETOS: SHORT ACHADOS & VIDEO ESTOICO (TELEGRAM + /upload)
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
    cap = (job.get("caption") or "").strip()
    tags_raw = job.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]
    tags = []
    for tg in tags_raw:
        limpa = re.sub(r"[^a-zA-Z0-9À-ÿ]", "", str(tg)).lower()
        if limpa and limpa not in tags:
            tags.append(limpa)
    if "shorts" not in tags:
        tags.insert(0, "shorts")
    linha_tags = " ".join(f"#{t}" for t in tags[:6])
    bloco = f"{cap}\n\n" if cap else ""
    return (
        f"{titulo}\n\n"
        f"{bloco}"
        "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole.\n"
        f"{linha_tags}"
    ).strip()


def _processar_video_estoico_arquivo(caminho_in, job_id, titulo_orig="", legenda_orig="", origem="telegram", lock_ja_adquirido=False):
    prefixo = f"/tmp/estoico_{job_id}"
    try:
        caminho_out, legendas, meta_ia, status_e = editar_video_estoico(caminho_in, prefixo)
        if not caminho_out:
            with STATE_LOCK:
                ESTADO["ultimo_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} (erro)"
            enviar_mensagem_privada(f"⚠️ Falha na edição do vídeo ({origem}): <code>{_esc(status_e)}</code>")
            return

        titulo_sug = (
            titulo_orig.strip()[:80]
            or (meta_ia.get("titulo") or "").strip()[:80]
            or "Reflexão Estoica — Dom Oliver"
        )
        cap_sug = (legenda_orig.strip() or (meta_ia.get("descricao") or "").strip())
        hashtags_sug = meta_ia.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]

        job_data = {
            "path": caminho_out,
            "titulo": titulo_sug,
            "caption": cap_sug,
            "hashtags": hashtags_sug,
            "ts": time.time(),
            "publicados": {},
        }
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        jobs[job_id] = job_data
        agora = time.time()
        for k in list(jobs.keys()):
            if agora - float(jobs[k].get("ts", 0)) > 21600:
                p_old = jobs[k].get("path", "")
                if p_old and os.path.exists(p_old):
                    try:
                        os.remove(p_old)
                    except Exception:
                        pass
                jobs.pop(k, None)
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)

        with STATE_LOCK:
            ESTADO["ultimo_estoico"] = f"{agora_brt().strftime('%d/%m %H:%M')} (aguardando_aprovacao)"

        desc_pronta = _montar_desc_estoico(job_data)
        botoes = montar_botoes_estoico(job_id, desc_pronta)
        cap_prev = (
            f"🏛️ <b>Prévia de Estúdio — Dom Oliver | Estoicismo</b>\n"
            f"📌 Título: <b>{_esc(titulo_sug)}</b>\n"
            f"📥 Origem: <code>{_esc(origem)}</code> | Edição: <code>{_esc(status_e)}</code> | Legendas: {len(legendas)}\n\n"
            f"<b>Status das redes:</b>\n"
            f"• YT: <code>{_esc(_status_yt('estoico'))}</code>\n"
            f"• IG ({_esc(INSTAGRAM_VITRINE)}): <code>{_esc(_status_ig())}</code>\n"
            f"• FB Page: <code>{_esc(_status_fb_estoico())}</code>\n"
            f"• TikTok ({_esc(TIKTOK_PRINCIPAL)}): <code>{_esc(_status_tiktok())}</code>\n\n"
            "<i>Escolha 1 rede por botão ou toque em Publicar em TODAS.</i>"
        )
        enviar_video_telegram(ADMIN_CHAT_ID, caminho_out, caption=cap_prev, reply_markup=botoes)
    except Exception as exc:
        registrar_ultimo_erro(f"Estoico edit: {_mascarar_segredo(exc)[:100]}")
        enviar_mensagem_privada(f"⚠️ Erro inesperado na edição: <code>{_esc(str(exc)[:100])}</code>")
    finally:
        if os.path.exists(caminho_in):
            try:
                os.remove(caminho_in)
            except Exception:
                pass
        if lock_ja_adquirido:
            VIDEO_LOCK.release()


def processar_video_estoico_recebido(msg):
    video = msg.get("video") or msg.get("document") or {}
    file_id = video.get("file_id")
    file_size = int(video.get("file_size") or 0)
    legenda_orig = (msg.get("caption") or "").strip()

    if not file_id:
        return
    if file_size > VIDEO_MAX_BYTES:
        enviar_mensagem_privada(
            "⚠️ Esse vídeo passou de <b>20 MB</b> (limite do bot no Telegram).\n"
            "<b>Nada de trabalho manual:</b> toque no botão abaixo para subir direto em qualidade original "
            "(até 200 MB) que eu edito e te devolvo a prévia pronta aqui!",
            reply_markup=montar_botoes_upload(),
        )
        return
    if not VIDEO_LOCK.acquire(blocking=False):
        enviar_mensagem_privada("⏳ Já tem um vídeo sendo processado agora. Aguarde ~1 min e reenvie.")
        return

    job_id = str(int(time.time()))
    caminho_in = f"/tmp/estoico_{job_id}_in.mp4"
    enviar_mensagem_privada(
        "🏛️ <b>Dom Oliver | Estoicismo — Edição Estúdio v14.5</b>\n"
        "Recebi seu vídeo! Aplicando cortes de pausa, close progressivo no rosto (1.08→1.50x), "
        "cor cinema (janela controlada + pele natural + vinheta), áudio -14 LUFS e legendas sincronizadas "
        "(aguarde ~1–3 min)..."
    )
    ok_dl, info_dl = _baixar_arquivo_telegram(file_id, caminho_in)
    if not ok_dl:
        if os.path.exists(caminho_in):
            try:
                os.remove(caminho_in)
            except Exception:
                pass
        VIDEO_LOCK.release()
        enviar_mensagem_privada(
            f"⚠️ Não consegui baixar o vídeo pelo Telegram: <code>{_esc(info_dl)}</code>\n"
            "Use o upload direto abaixo (aceita até 200 MB):",
            reply_markup=montar_botoes_upload(),
        )
        return

    _processar_video_estoico_arquivo(
        caminho_in,
        job_id,
        titulo_orig=legenda_orig[:80] if legenda_orig else "",
        legenda_orig=legenda_orig,
        origem="telegram",
        lock_ja_adquirido=True,
    )


def processar_callback_admin(cb):
    cb_id = cb.get("id")
    data = str(cb.get("data") or "")
    if cb_id:
        telegram_api("answerCallbackQuery", {"callback_query_id": cb_id})

    if ":" not in data:
        return
    acao, job_id = data.split(":", 1)

    if acao == "est_del":
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        job = jobs.pop(job_id, None)
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        if job and job.get("path") and os.path.exists(job["path"]):
            try:
                os.remove(job["path"])
            except Exception:
                pass
        enviar_mensagem_privada("🗑️ Vídeo descartado e removido da memória.")
        return

    if acao not in ("est_all", "est_yt", "est_ig", "est_fb", "est_tt", "est_pub"):
        return

    jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
    job = jobs.get(job_id)
    if not job or not os.path.exists(job.get("path", "")):
        enviar_mensagem_privada("⚠️ Prévia expirada (servidor reiniciou ou foi descartada). Reenvie o vídeo.")
        return

    caminho = job["path"]
    titulo = job.get("titulo") or "Reflexão Estoica — Dom Oliver"
    desc = _montar_desc_estoico(job)
    tags_yt = [str(t) for t in (job.get("hashtags") or ["estoicismo", "domoliver", "disciplina", "shorts"])][:10]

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
                tags_yt,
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
    enviar_mensagem_privada(msg_res, reply_markup=montar_botoes_estoico(job_id, desc))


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
# COMANDOS ADMIN NO TELEGRAM (/upload, /garimpo, /testeshort, /short, /video...)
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
            "• <code>/upload</code> — link privado para subir vídeos pesados (&gt; 20 MB até 200 MB)\n"
            "• <code>/garimpo [termo]</code> — busca 1-a-1 >= R$ 59 nas 4 lojas\n"
            "• <code>/testeshort</code> — gera 1 Short de teste do Achados Magnum agora\n"
            "• <code>/short [termo]</code> — gera Short para um produto específico\n"
            "• <code>/video [tema]</code> — roteiro curto para @dom_oliver_7\n"
            "• <b>Enviar vídeo (&lt;= 20 MB)</b> — edição Estúdio Foco no Rosto + botões YT · IG · FB · TikTok\n"
            "• <code>/enquete</code> — dispara enquete anônima no canal\n"
            "• <code>/resumo</code> — prévia do resumo semanal\n"
            "• <code>/playbook</code> — regras operacionais e janela segura\n"
            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e redes",
            reply_markup=montar_botoes_upload(),
        )
        return

    if low.startswith("/upload"):
        url_up = _url_upload_privada()
        if not url_up:
            enviar_mensagem_privada("⚠️ Upload web indisponível: defina <code>TELEGRAM_TOKEN</code> ou <code>UPLOAD_TOKEN</code> no Render.")
            return
        enviar_mensagem_privada(
            "📤 <b>Magnum Upload Privado (até 200 MB · zero compressão manual)</b>\n"
            "1. Toque no botão abaixo (no Chrome, toque <b>⋮ → Adicionar à tela inicial</b> para virar app).\n"
            "2. Escolha o vídeo direto da Galeria em qualidade original.\n"
            "3. Eu converto, corto pausas, dou close no rosto, sincronizo legendas e te mando a prévia pronta aqui!\n\n"
            "<i>Link privado — não compartilhe com terceiros.</i>",
            reply_markup=montar_botoes_upload(),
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
            f"• Dom Oliver | Estoicismo: edição Estúdio Foco no Rosto + /upload (&gt;20 MB) + botões YT · IG · FB · TikTok {_esc(TIKTOK_PRINCIPAL)}\n"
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
                        threading.Thread(
                            target=processar_comando_admin, args=(msg["text"],), daemon=True
                        ).start()
            else:
                time.sleep(5)
        except Exception as exc:
            if "timed out" not in str(exc).lower():
                registrar_ultimo_erro(f"getUpdates: {_mascarar_segredo(exc)[:100]}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP (/ping, /Health, /upload, /media/<tok>.mp4) + AUTO-PING
# ==============================================================================
def _html_pagina_upload(token):
    tok_js = json.dumps(token)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#0b0d12">
<title>Magnum Upload — Estoicismo</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px; background: #0b0d12; color: #f4f2ee;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    min-height: 100vh; display: flex; align-items: center; justify-content: center;
  }}
  .card {{
    width: 100%; max-width: 440px; background: #141821;
    border: 1px solid #2b2f3c; border-radius: 18px; padding: 22px;
    box-shadow: 0 18px 40px rgba(0,0,0,.45);
  }}
  .bar {{ width: 52px; height: 3px; background: #e8b648; border-radius: 2px; margin-bottom: 10px; }}
  h1 {{ font-size: 19px; margin: 0 0 6px; letter-spacing: .5px; color: #f8e5b6; }}
  p.sub {{ font-size: 13px; color: #9aa3b5; margin: 0 0 18px; line-height: 1.45; }}
  label {{ display: block; font-size: 12px; color: #cbd2df; margin: 12px 0 5px; font-weight: 600; }}
  input[type="text"], textarea {{
    width: 100%; background: #0d1017; color: #f4f2ee; border: 1px solid #303647;
    border-radius: 10px; padding: 11px 12px; font-size: 15px; outline: none;
  }}
  input[type="text"]:focus, textarea:focus {{ border-color: #e8b648; }}
  .drop {{
    display: block; width: 100%; border: 2px dashed #3d4459; border-radius: 14px;
    padding: 20px 14px; text-align: center; background: #0f131b; cursor: pointer;
    margin-bottom: 6px;
  }}
  .drop strong {{ color: #ffd46c; display: block; font-size: 15px; }}
  .drop span {{ font-size: 12px; color: #9aa3b5; }}
  input[type="file"] {{ display: none; }}
  button {{
    width: 100%; margin-top: 16px; padding: 14px; border: 0; border-radius: 12px;
    background: linear-gradient(135deg, #e8b648, #c89124); color: #111318;
    font-size: 16px; font-weight: 800; cursor: pointer;
  }}
  button:disabled {{ opacity: .45; cursor: not-allowed; }}
  .prog-wrap {{ display: none; margin-top: 14px; background: #0d1017; border-radius: 99px; overflow: hidden; height: 10px; border: 1px solid #2b2f3c; }}
  .prog-bar {{ height: 100%; width: 0%; background: #e8b648; transition: width .15s; }}
  .status {{ margin-top: 12px; font-size: 13px; color: #d9deea; line-height: 1.45; min-height: 20px; }}
  .ok {{ color: #67e8a4; font-weight: 600; }}
  .err {{ color: #ff7e7e; font-weight: 600; }}
</style>
</head>
<body>
<div class="card">
  <div class="bar"></div>
  <h1>DOM OLIVER | ESTOICISMO</h1>
  <p class="sub">Envie o vídeo bruto direto da Galeria (até <b>200 MB</b>, sem comprimir). O bot corta pausas, foca no rosto, sincroniza a legenda e manda a prévia pronta no seu Telegram.</p>
  <label class="drop" for="fileInput">
    <strong id="fileTitle">📁 Escolher vídeo da Galeria</strong>
    <span id="fileInfo">MP4 / MOV / MKV · qualidade original</span>
  </label>
  <input id="fileInput" type="file" accept="video/*">

  <label for="titulo">Título (opcional — se vazio, gero pela sua fala)</label>
  <input id="titulo" type="text" maxlength="80" placeholder="Ex.: Quem controla a mente vence o dia">

  <label for="caption">Legenda extra (opcional)</label>
  <textarea id="caption" rows="2" maxlength="400" placeholder="Opcional — deixo pronto com hashtags"></textarea>

  <button id="sendBtn" disabled>🚀 Enviar e Editar no Estúdio</button>
  <div class="prog-wrap" id="progWrap"><div class="prog-bar" id="progBar"></div></div>
  <div class="status" id="status"></div>
</div>
<script>
const TOKEN = {tok_js};
const fi = document.getElementById('fileInput');
const ft = document.getElementById('fileTitle');
const fin = document.getElementById('fileInfo');
const btn = document.getElementById('sendBtn');
const pw = document.getElementById('progWrap');
const pb = document.getElementById('progBar');
const st = document.getElementById('status');

fi.addEventListener('change', () => {{
  const f = fi.files && fi.files[0];
  if (!f) {{ btn.disabled = true; return; }}
  const mb = (f.size / (1024*1024)).toFixed(1);
  if (f.size > 200 * 1024 * 1024) {{
    ft.textContent = '⚠️ Arquivo acima de 200 MB';
    fin.textContent = f.name + ' (' + mb + ' MB)';
    btn.disabled = true;
    return;
  }}
  ft.textContent = '✅ ' + f.name;
  fin.textContent = mb + ' MB · pronto para enviar';
  st.textContent = '';
  btn.disabled = false;
}});

btn.addEventListener('click', () => {{
  const f = fi.files && fi.files[0];
  if (!f) return;
  btn.disabled = true;
  pw.style.display = 'block';
  pb.style.width = '0%';
  st.className = 'status';
  st.textContent = 'Enviando vídeo para o Render... não feche esta aba até chegar em 100%.';

  const q = new URLSearchParams({{
    k: TOKEN,
    titulo: document.getElementById('titulo').value.trim(),
    caption: document.getElementById('caption').value.trim()
  }});
  const xhr = new XMLHttpRequest();
  xhr.open('POST', '/upload?' + q.toString(), true);
  xhr.setRequestHeader('Content-Type', f.type || 'video/mp4');
  xhr.upload.onprogress = (e) => {{
    if (e.lengthComputable) {{
      const pct = Math.round((e.loaded / e.total) * 100);
      pb.style.width = pct + '%';
      st.textContent = 'Enviando... ' + pct + '% (' + (e.loaded/1048576).toFixed(1) + ' / ' + (e.total/1048576).toFixed(1) + ' MB)';
    }}
  }};
  xhr.onload = () => {{
    try {{
      const data = JSON.parse(xhr.responseText || '{{}}');
      if (xhr.status >= 200 && xhr.status < 300 && data.ok) {{
        pb.style.width = '100%';
        st.className = 'status ok';
        st.textContent = '✅ Vídeo recebido! Já pode voltar ao Telegram — estou editando no estúdio e te mando a prévia em ~1–3 min.';
        fi.value = '';
        ft.textContent = '📁 Enviar outro vídeo';
        fin.textContent = 'MP4 / MOV / MKV · até 200 MB';
      }} else {{
        st.className = 'status err';
        st.textContent = '⚠️ ' + (data.erro || ('HTTP ' + xhr.status));
        btn.disabled = false;
      }}
    }} catch (err) {{
      st.className = 'status err';
      st.textContent = '⚠️ Resposta inesperada (HTTP ' + xhr.status + ')';
      btn.disabled = false;
    }}
  }};
  xhr.onerror = () => {{
    st.className = 'status err';
    st.textContent = '⚠️ Falha de conexão durante o envio. Tente novamente.';
    btn.disabled = false;
  }};
  xhr.send(f);
}});
</script>
</body>
</html>"""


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
        f"Upload Web: {_status_upload_web()} (max 200MB)",
        f"Video Achados: deps={_status_deps_achados()} | yt={_status_yt('achados')} | auto_short={AUTO_SHORT_ACHADOS} | ultimo={ult_short}",
        f"Video Estoico: deps={_status_deps_estoico()} | y_anchor={ESTOICO_Y_ANCHOR:.2f} | yt={_status_yt('estoico')} | ig={_status_ig()} | fb={_status_fb_estoico()} | tiktok={_status_tiktok()} | ultimo={ult_est}",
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

    def _enviar(self, code, content_type, body_bytes, only_head=False, noindex=False):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body_bytes)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        if noindex:
            self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        if not only_head and body_bytes:
            self.wfile.write(body_bytes)

    def _enviar_json(self, code, obj):
        self._enviar(code, "application/json; charset=utf-8", json.dumps(obj, ensure_ascii=False).encode("utf-8"), noindex=True)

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

    def do_HEAD(self):
        caminho = urllib.parse.urlparse(self.path).path
        low = caminho.lower()
        if low in ("/ping", "/ping/"):
            self._enviar(200, "text/plain; charset=utf-8", b"OK", only_head=True)
        elif low.startswith("/media/"):
            self._servir_media_mp4(caminho, only_head=True)
        elif low in ("/health", "/", "/compartilhar", "/upload"):
            self._enviar(200, "text/plain; charset=utf-8", b"", only_head=True, noindex=(low == "/upload"))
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

        if low == "/upload":
            qs = urllib.parse.parse_qs(parsed.query)
            tok = (qs.get("k") or [""])[0]
            if not _validar_upload_token(tok):
                self._enviar(
                    403,
                    "text/plain; charset=utf-8",
                    b"Acesso negado. Abra o link privado pelo comando /upload no seu bot do Telegram.",
                    noindex=True,
                )
                return
            pag = _html_pagina_upload(tok).encode("utf-8")
            self._enviar(200, "text/html; charset=utf-8", pag, noindex=True)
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

        if low == "/":
            msg = f"Bot Magnum Online ({VERSAO})".encode("utf-8")
            self._enviar(200, "text/plain; charset=utf-8", msg)
            return

        self._enviar(404, "text/plain; charset=utf-8", b"Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.lower() != "/upload":
            self._enviar_json(404, {"ok": False, "erro": "rota_invalida"})
            return

        qs = urllib.parse.parse_qs(parsed.query)
        tok = (qs.get("k") or [""])[0] or self.headers.get("X-Upload-Token", "")
        if not _validar_upload_token(tok):
            self._enviar_json(403, {"ok": False, "erro": "token_invalido"})
            return

        try:
            content_len = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            content_len = 0
        if content_len <= 0:
            self._enviar_json(400, {"ok": False, "erro": "arquivo_vazio"})
            return
        if content_len > UPLOAD_MAX_BYTES:
            self._enviar_json(413, {"ok": False, "erro": "video_maior_que_200mb"})
            return

        if not VIDEO_LOCK.acquire(blocking=False):
            self._enviar_json(429, {"ok": False, "erro": "ja_existe_um_video_sendo_editado_aguarde"})
            return

        job_id = str(int(time.time()))
        caminho_in = f"/tmp/estoico_{job_id}_in.mp4"
        restante = content_len
        lidos = 0
        try:
            with open(caminho_in, "wb") as f:
                while restante > 0:
                    bloco = self.rfile.read(min(262144, restante))
                    if not bloco:
                        break
                    f.write(bloco)
                    lidos += len(bloco)
                    restante -= len(bloco)
            if lidos < 10000:
                raise ValueError("upload_incompleto_ou_muito_curto")
        except Exception as exc:
            if os.path.exists(caminho_in):
                try:
                    os.remove(caminho_in)
                except Exception:
                    pass
            VIDEO_LOCK.release()
            self._enviar_json(400, {"ok": False, "erro": str(exc)[:80]})
            return

        titulo_orig = (qs.get("titulo") or [""])[0].strip()[:80]
        caption_orig = (qs.get("caption") or [""])[0].strip()[:400]
        mb = lidos / (1024 * 1024)
        enviar_mensagem_privada(
            f"🏛️ <b>Dom Oliver | Estoicismo — Upload Web ({mb:.1f} MB)</b>\n"
            "Recebi seu vídeo original! Cortando pausas, aplicando close progressivo no rosto, "
            "cor cinema (janela controlada + pele natural + vinheta), áudio -14 LUFS e legendas sincronizadas "
            "(aguarde ~1–4 min)..."
        )
        threading.Thread(
            target=_processar_video_estoico_arquivo,
            args=(caminho_in, job_id, titulo_orig, caption_orig, f"upload_web({mb:.1f}MB)", True),
            daemon=True,
        ).start()
        self._enviar_json(202, {"ok": True, "job_id": job_id, "bytes": lidos})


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
        f"deps_achados={_status_deps_achados()} | deps_estoico={_status_deps_estoico()} | "
        f"upload_web={_status_upload_web()}",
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
