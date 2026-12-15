#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Magnum - Achados Magnum (2026-12-15-v13.1)
Operacao 100% automatizada | Custo R$ 0,00 | Silencio 22h-06h59 BRT
Arquivo unico para Render (Python 3.11+ / 3.14, stdlib + requests + bs4)
"""

import html
import json
import os
import random
import re
import sys
import threading
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests
from bs4 import BeautifulSoup

# ==============================================================================
# CONFIGURACAO E VARIAVEIS DE AMBIENTE (ZERO SEGREDOS NO CODIGO)
# ==============================================================================
VERSAO = "2026-12-15-v13.1"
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

# Regras inegociaveis
SILENCIO_INICIO = 22
SILENCIO_FIM = 7  # 22:00 ate 06:59 BRT
TICKET_MINIMO = 59.0
MAX_LOJA_SEGUIDA = 2
SHOPEE_ATIVA_AUTO = False

# Agenda v13: Qualidade > Volume (4 ofertas/dia + 12h enquete + 13h41 + domingo 20h15)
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
        ["Desconto real no histórico", "Frete grátis / entrega rápida", "Nota alta e marca confiável", "Parcelamento sem juros"],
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

BOOT_DT = datetime.now(BRT)
ESTADO = {
    "boot_str": BOOT_DT.strftime("%d/%m %H:%M:%S BRT"),
    "boot_date": BOOT_DT.strftime("%d/%m/%Y"),
    "ultimo_ciclo": "aguardando",
    "auto_ping_str": "iniciando",
    "erro_scraper": "nenhum",
    "ultimo_erro": "nenhum",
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
    with STATE_LOCK:
        ESTADO["ultimo_erro"] = f"{agora_brt().strftime('%d/%m %H:%M')} - {str(msg)[:180]}"


def _resumir_erro_api(texto, limite=70):
    if not texto:
        return ""
    t = re.sub(r"\s+", " ", str(texto)).strip()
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
# TELEGRAM API (HTML LIMPO COM FALLBACK SEM PARSE_MODE)
# ==============================================================================
def telegram_api(metodo, payload=None, timeout=20):
    if not TELEGRAM_TOKEN:
        return {"ok": False, "description": "TELEGRAM_TOKEN ausente"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        r = requests.post(url, json=payload or {}, timeout=timeout)
        return r.json()
    except Exception as exc:
        return {"ok": False, "description": str(exc)}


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
        payload["text"] = re.sub(r"</?(?:b|i|code|a)[^>]*>", "", payload["text"])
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
        payload_txt["text"] = re.sub(r"</?(?:b|i|code|a)[^>]*>", "", payload_txt["text"])
        res_txt = telegram_api("sendMessage", payload_txt, timeout=20)

    if res_txt.get("ok"):
        with STATE_LOCK:
            ESTADO["ultimo_erro"] = erro_anterior
    else:
        registrar_ultimo_erro(f"Telegram: {res_txt.get('description', 'falha envio')}")
    return res_txt


def montar_botoes_oferta(link_afiliado, texto_zap):
    texto_limpo = re.sub(r"</?(?:b|i|code|a)[^>]*>", "", texto_zap)
    msg_wa = urllib.parse.quote(texto_limpo[:700])
    link_share = f"{RENDER_EXTERNAL_URL}/compartilhar?t={msg_wa}"
    return {
        "inline_keyboard": [
            [{"text": "🛒 Abrir Oferta na Loja", "url": link_afiliado}],
            [
                {"text": "📲 Espelho WhatsApp", "url": CANAL_WHATSAPP_URL},
                {"text": "📋 Copiar p/ Whats", "url": link_share},
            ],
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
            return None, f"scrapingant_exc:{str(exc)[:45]}"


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
        return None, f"zenrows_exc:{str(exc)[:45]}"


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
        return None, f"scrapedo_exc:{str(exc)[:45]}"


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
        return None, f"scraperapi_exc:{str(exc)[:45]}"


def _chamar_direto(url, loja=""):
    try:
        sess = requests.Session() if hasattr(requests, "Session") else None
        if sess is not None:
            if loja == "amazon":
                try:
                    sess.get("https://www.amazon.com.br/", headers=_headers_desktop(), timeout=10)
                except Exception:
                    pass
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
        return None, f"direto_exc:{str(exc)[:45]}"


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

    if permitir_browser_js and SCRAPINGANT_API_KEY and not _proxy_em_cooldown("scrapingant"):
        html_ok, mot = _chamar_scrapingant(url, loja, use_browser=True)
        if html_ok:
            return html_ok, "scrapingant_js"
        trilha.append(mot)

    return None, " | ".join(trilha) if trilha else "sem_fonte"


# ==============================================================================
# SCRAPERS DAS LOJAS (PARSERS ROBUSTOS + ESCALONAMENTO SE 0 ITENS)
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
    html_txt, via = baixar_html_inteligente(url, loja="amazon", permitir_browser_js=True)
    if not html_txt:
        return [], via
    itens = _parse_amazon_html(html_txt, via)
    if not itens and via != "scrapingant_js" and SCRAPINGANT_API_KEY and not _proxy_em_cooldown("scrapingant"):
        html_js, via_js = _chamar_scrapingant(url, loja="amazon", use_browser=True)
        if html_js:
            itens = _parse_amazon_html(html_js, "scrapingant_js")
            if itens:
                return itens, "scrapingant_js"
        return [], f"{via} -> 0_itens ({via_js})"
    return itens, via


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
def chamar_gemini(prompt_txt):
    if not GEMINI_API_KEY:
        return None
    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return None
    modelos = ["gemini-4-hydrogen", "gemini-3.5-flash-lite"]
    for mod in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"
        body = {
            "contents": [{"parts": [{"text": prompt_txt}]}],
            "generationConfig": {"temperature": 0.5, "maxOutputTokens": 260},
        }
        try:
            r = requests.post(url, json=body, timeout=20)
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
            registrar_ultimo_erro(f"Gemini ({mod}) {str(exc)[:100]}")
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
    lojas_txt = ", ".join(f"{k}: {v}" for k, v in (dados.get("lojas") or {}).items()) or "nenhuma registrada desde o último boot"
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
            botoes = montar_botoes_oferta(oferta["link"], txt)
            res = enviar_telegram_oferta(CANAL_ID, txt, oferta.get("imagem", ""), botoes)
            if res.get("ok"):
                slots["ofertas"].append(hora)
                salvar_slots_hoje(slots)
                registrar_oferta_historico(oferta["id"], oferta["loja"], oferta["titulo"], oferta["preco"])
                registrar_semanal(oferta["loja"])
                executou_algo = True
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
# COMANDOS ADMIN NO TELEGRAM (/garimpo, /video, /enquete, /playbook, /resumo...)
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
            "• <code>/video [tema]</code> — roteiro curto para @dom_oliver_7\n"
            "• <code>/enquete</code> — dispara enquete anônima no canal\n"
            "• <code>/resumo</code> — prévia do resumo semanal\n"
            "• <code>/playbook</code> — regras operacionais e janela segura\n"
            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e ciclos"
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

    if low.startswith("/playbook"):
        enviar_mensagem_privada(
            "📘 <b>PLAYBOOK ACHADOS MAGNUM (v13.1)</b>\n"
            "• Custo: R$ 0,00 | Silêncio: 22h às 06h59 BRT\n"
            f"• Slots de oferta: {HORARIOS_OFERTA} | Máx. {MAX_LOJA_SEGUIDA}x seguidas da mesma loja\n"
            f"• Ticket mínimo: {_esc(formatar_brl(TICKET_MINIMO))} | Vitrine: {_esc(INSTAGRAM_VITRINE)}\n"
            "• CONAR: #publicidade visível em todo post e vídeo\n"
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
            botoes = montar_botoes_oferta(item["link"], card)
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
                    msg = upd.get("message") or {}
                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    txt = msg.get("text", "")
                    if chat_id == str(ADMIN_CHAT_ID) and txt:
                        threading.Thread(
                            target=processar_comando_admin, args=(txt,), daemon=True
                        ).start()
            else:
                time.sleep(5)
        except Exception as exc:
            if "timed out" not in str(exc).lower():
                registrar_ultimo_erro(f"getUpdates: {str(exc)[:100]}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP (/ping, /Health, /compartilhar) + AUTO-PING 24H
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

    sem = _ler_json(ARQ_SEMANAL, {"enviado_domingo": False})
    linhas = [
        f"Bot Magnum Online ({VERSAO})",
        f"BRT: {dt.strftime('%d/%m/%Y %H:%M:%S BRT')}",
        f"Boot: {boot_s}",
        f"Ultimo ciclo: {ult_c}",
        f"Auto-ping 24h: {ping_s}",
        f"Python: {sys.version.split()[0]}",
        f"Proxies: {proxies_txt}",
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
        time.sleep(540)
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
            registrar_ultimo_erro(f"Ciclo: {str(exc)[:120]}")
        time.sleep(60)


def main():
    inicializar_status_proxies()
    threading.Thread(target=iniciar_servidor_http, daemon=True).start()
    threading.Thread(target=auto_ping_render, daemon=True).start()
    threading.Thread(target=escutar_comandos_admin, daemon=True).start()
    loop_agendador()


if __name__ == "__main__":
    main()
