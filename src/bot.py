import hashlib
import html
import json
import os
import random
import re
import sys
import threading
import time
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, quote, urljoin, urlparse

try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None

import requests
from bs4 import BeautifulSoup

# Força descarga imediata dos logs no Render (evita aba Logs em branco)
try:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass


def log(msg: str):
    print(msg, flush=True)


BOT_VERSAO = "2026-12-13-v9"


# ==============================================================================
# CONFIGURAÇÕES E VARIÁVEIS DE AMBIENTE (RENDER)
# ==============================================================================
def _env(nome: str, padrao: str = "") -> str:
    return os.getenv(nome, padrao).strip().strip('"').strip("'")


TELEGRAM_TOKEN = _env("TELEGRAM_TOKEN")
SCRAPER_API_KEY = _env("SCRAPER_API_KEY")
GEMINI_API_KEY = _env("GEMINI_API_KEY")

CANAL_ID = _env("CANAL_ID", "-1005729333678")
ADMIN_CHAT_ID = _env("ADMIN_CHAT_ID", "1602279196")
RENDER_URL = _env("RENDER_EXTERNAL_URL", "https://bot-magnum.onrender.com").rstrip("/")
CANAL_TELEGRAM_URL = _env("CANAL_TELEGRAM_URL", "https://t.me/achadosmagnum")
CANAL_WHATSAPP_URL = _env("CANAL_WHATSAPP_URL", "https://whatsapp.com/channel/0029VbEAO3k6xCSXJKyy7i29")

AMAZON_TAG = _env("AMAZON_TAG", "domoliver7-20")
LOJA_MECANICO_RAW = _env("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==")
MAGALU_LOJA = _env("MAGALU_LOJA", "magazinein_33035")
MELI_AFFILIATE = _env("MELI_AFFILIATE", "matt_word=adrianomotosdeoliveira&matt_tool=50876663")
SHOPEE_AFFILIATE_ID = _env("SHOPEE_AFFILIATE_ID", "18325650199")

PORT = int(_env("PORT", "10000") or "10000")
TICKET_MINIMO = float(_env("TICKET_MINIMO", "59.0") or "59.0")
TICKET_CURVA_A = float(_env("TICKET_CURVA_A", "280.0") or "280.0")
PISO_PRECO_INTERNO = 40.0

# Grade Pública (BRT): 07h, 10h, 12h, 15h, 18h (Loja do Mecânico), 20h + 13h15-14h35 (Gatilho Pós-Almoço)
HORARIOS_POSTAGEM = [7, 10, 12, 15, 18, 20]
HORA_LOJA_MECANICO = 18
HORA_RADAR_PRIVADO = 9
HORARIOS_COMUNIDADE = {
    7: "manha",
    12: "tarde",
    20: "noite",
}
HORA_INICIO_BRT = 7
HORA_SILENCIO_BRT = 22  # Silêncio total das 22:00 às 06:59 BRT
POS_ALMOCO_MIN_INICIO = 13 * 60 + 15  # 13:15 BRT
POS_ALMOCO_MIN_FIM = 14 * 60 + 35     # 14:35 BRT

SLOTS_DIA_PATH = "/tmp/magnum_slots_dia.json"
HISTORICO_PATH = "/tmp/magnum_historico.json"
SHARES_PATH = "/tmp/magnum_shares.json"
MAX_HISTORICO = 100
MAX_SHARES = 120
INTERVALO_RETENTATIVA_SEG = 600  # 10 minutos entre retentativas de um mesmo slot
MAX_TENTATIVAS_SLOT = 2
INTERVALO_PULSO_LOG_SEG = 300  # Log de pulso a cada 5 min na janela ativa
INTERVALO_AUTO_PING_SEG = 300  # Auto-ping no /Health a cada 5 min (07h–21h59 BRT)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

# ==============================================================================
# CURADORIA DE 5 DIVISÕES
# ==============================================================================
DIVISOES = [
    {
        "nome": "Casa & Cozinha",
        "emoji": "🍳",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=jogo+panelas+tramontina&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=air+fryer+mondial+arno&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=cafeteira+eletrica+liquidificador&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=potes+hermeticos+organizadores+cozinha&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=ventilador+mondial+arno+silencioso&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=jogo+cama+toalha+banho+algodao&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/kitchen",
            "https://www.amazon.com.br/gp/bestsellers/appliances",
            "https://www.amazon.com.br/gp/bestsellers/home",
        ],
    },
    {
        "nome": "Tech & Casa Inteligente",
        "emoji": "📱",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=camera+seguranca+wifi+intelbras+tp+link&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=fone+bluetooth+jbl+qcy+xiaomi&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=smartwatch+xiaomi+amazfit+relogio&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=carregador+portatil+power+bank+anker+baseus&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=lampada+smart+tomada+inteligente+alexa&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=mouse+teclado+sem+fio+logitech&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/electronics",
            "https://www.amazon.com.br/gp/bestsellers/computers",
        ],
    },
    {
        "nome": "Ferramentas & Garagem",
        "emoji": "🛠️",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=parafusadeira+furadeira+bateria+bosch+wap&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=jogo+ferramentas+maleta+chaves+tramontina&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=nivel+laser+trena+digital+bosch&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=calibrador+pneu+portatil+compressor+carro&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=suporte+celular+carro+magnetico+baseus&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/hi",
            "https://www.amazon.com.br/gp/bestsellers/automotive",
        ],
        "termos_mecanico": [
            "parafusadeira",
            "jogo de soquetes",
            "chave catraca",
            "nivel laser",
            "multimetro",
            "esmerilhadeira",
            "macaco hidraulico",
            "lavadora de alta pressao",
        ],
    },
    {
        "nome": "Saúde, Beleza & Fitness",
        "emoji": "💪",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=creatina+max+titanium+integralmedica&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=whey+protein+concentrado+900g&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=aparador+pelos+philips+oneblade+barbeador&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=protetor+solar+la+roche+neutrogena+hidratante&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=escova+secadora+chapinha+taiff+mondial&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/hpc",
            "https://www.amazon.com.br/gp/bestsellers/beauty",
            "https://www.amazon.com.br/gp/bestsellers/sports",
        ],
    },
    {
        "nome": "Utilidades & Campeões",
        "emoji": "🔥",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=garrafa+termica+stanley+kouda&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=mochila+notebook+impermeavel+reforcada&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=ferro+passar+vapor+black+decker+arno&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=aspirador+vertical+wap+electrolux&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=comedouro+bebedouro+pet+tapete+higienico&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/furniture",
            "https://www.amazon.com.br/gp/bestsellers/pet-supplies",
        ],
    },
]

ESTRATEGIAS_PERSUASAO_OFERTA = [
    "Dor e Alívio Prático: foque em um incômodo real do dia a dia que este produto resolve na hora, com leve humor humano.",
    "Ancoragem de Valor: destaque como a qualidade e durabilidade compensam muito na rotina.",
    "Ganho Imediato de Tempo/Conforto: faça a pessoa visualizar usando o item em casa ou no trabalho já nesta semana.",
    "Quebra de Objeção e Segurança: destaque compra segura em loja oficial sem prometer milagre.",
]

CLIMA_DIA_SEMANA = {
    0: "segunda-feira de recomeço e disciplina para economizar bem a semana toda",
    1: "terça-feira produtiva de foco no que realmente vale o dinheiro",
    2: "quarta-feira de meio de semana com garimpo certeiro",
    3: "quinta-feira acelerando para o fim de semana com boas compras",
    4: "sexta-feira leve para aproveitar oportunidades reais antes do fim de semana",
    5: "sábado em casa cuidando da família, cozinha, ferramentas e descanso",
    6: "domingo tranquilo para planejar a semana e pagar menos no que precisa",
}

TEMAS_COMUNIDADE = {
    "manha": [
        "Bom dia com gratidão a quem está na base inicial do canal; mostre que indicar uma oferta boa ajuda o amigo a economizar dinheiro real também.",
        "Bom dia prático e estoico: agradecer quem confia na curadoria de lojas oficiais e pedir na cara de pau para encaminhar o canal pra 2 pessoas no café.",
        "Bom dia para quem acorda cedo: valorizar quem acompanha desde o começo e pedir uma força enviando nossas ofertas pra quem odeia pagar caro.",
        "Bom dia leve: lembrar que economia de verdade se faz comprando certo na hora certa, agradecer e convocar a turma a indicar o canal.",
    ],
    "tarde": [
        "Boa tarde no almoço: agradecimento forte pela confiança no canal e pedido direto para mandar o canal para a família e amigos pagarem menos.",
        "Meio-dia abençoado: reforçar que todos os links são oficiais sem custo extra no preço e pedir uma força compartilhando hoje.",
        "Boa tarde com transparência: quem compartilha ajuda alguém próximo a fugir de preço cheio e ainda fortalece nosso canal gratuito.",
        "Pausa do almoço: obrigado por estar aqui; se alguma oferta já chamou sua atenção, indica o canal para 2 colegas de trabalho hoje.",
    ],
    "noite": [
        "Boa noite antes do descanso: gratidão por mais um dia juntos, lembrando o silêncio às 22h e pedindo aquela força indicando o canal antes de dormir.",
        "Boa noite para quem fechou o expediente: agradecer pela presença e pedir na cara de pau para encaminhar o canal para quem gosta de achado bom.",
        "Boa noite tranquila: lembrar que economizar dinheiro sobra para o que importa na família, agradecer e pedir uma indicação hoje à noite.",
        "Encerrando com respeito ao seu sono (silêncio das 22h às 07h): obrigado por acompanhar os achados de hoje e ajuda o canal a crescer compartilhando!",
    ],
}

FALLBACKS_COMUNIDADE = {
    "manha": [
        "☀️ Bom dia, turma!\n\nObrigado de verdade a cada pessoa que constrói o Achados Magnum com a gente desde o começo. Pedido cara de pau de hoje: encaminha o canal para 2 amigos — você ajuda a gente a crescer e ainda salva o bolso deles!",
        "☀️ Bom dia e ótima jornada hoje!\n\nGratidão a quem confia no nosso garimpo diário de lojas oficiais. Quer dar aquela força para o canal decolar? Manda uma oferta de hoje para quem não gosta de rasgar dinheiro!",
        "☀️ Bom dia para quem acorda cedo!\n\nMuito obrigado pela confiança no canal. Aqui você não paga nada a mais pelos links oficiais — compartilha o Achados Magnum com a família e vamos economizar juntos!",
    ],
    "tarde": [
        "🌤️ Boa tarde na pausa do almoço!\n\nPassando para agradecer quem acompanha o canal todos os dias. Dá uma força cara de pau: joga uma oferta boa de hoje para a família ou colegas de trabalho — alguém lá com certeza precisa pagar mais barato!",
        "🌤️ Boa tarde, pessoal!\n\nObrigado pela confiança de sempre aqui no Achados Magnum. Se você curte receber só oferta filtrada e de loja segura, indica nosso canal para 2 pessoas hoje!",
        "🌤️ Ótimo almoço e boa tarde!\n\nGratidão a cada membro que fortalece este canal. Encaminhar um achado para um amigo ajuda demais nosso trabalho gratuito a continuar no ar!",
    ],
    "noite": [
        "🌙 Boa noite, pessoal!\n\nObrigado por fechar mais um dia com o Achados Magnum. Lembrando que às 22h entramos em silêncio total até as 07h. Antes de descansar, dá aquela força indicando o canal para quem merece economizar!",
        "🌙 Boa noite e bom descanso!\n\nGratidão por acompanhar os achados de hoje. Quando você compartilha o canal, ajuda mais gente a comprar em loja oficial pagando bem menos!",
        "🌙 Encerrando a noite com gratidão!\n\nObrigado a todo mundo que acompanha o Achados Magnum (às 22h desligamos os envios para respeitar seu sono). Indica o canal pra 2 amigos e amanhã às 07h estamos de volta!",
    ],
}

ESTRATEGIAS_PSICOLOGIA_COMPARTILHAMENTO = [
    (
        "Moeda Social (Jonah Berger STEPPS)",
        "Faça quem compartilha parecer inteligente e bem informado diante dos amigos, como quem descobriu um atalho exclusivo contra preço cheio.",
    ),
    (
        "Identidade de Pioneiro (Early Adopter)",
        "Valorize quem chegou cedo ao canal como membro fundador e peça para trazer mais 1 pessoa de confiança antes do canal ficar lotado.",
    ),
    (
        "Inimigo Comum + Reciprocidade",
        "Una o leitor contra o inimigo comum (pagar caro à toa / promoção falsa) e peça para indicar apenas 1 amigo que merece economizar.",
    ),
    (
        "Micro-Favor de 5 Segundos (Efeito Ben Franklin)",
        "Peça um favor minúsculo e sem atrito ('leva 5 segundos e não custa nada'), mostrando que 1 toque no botão ajuda o trabalho gratuito a continuar.",
    ),
    (
        "Valor Prático Familiar",
        "Conecte a economia real com proteção ao bolso de quem a pessoa ama (mãe, irmão, colega de trabalho) sem soar como propaganda.",
    ),
    (
        "Transparência Amiga",
        "Diga com sinceridade humana que o crescimento do canal depende de indicação real boca a boca e agradeça sem bajulação.",
    ),
]

FALLBACKS_PSICOLOGIA_POS_ALMOCO = [
    {
        "canal": "Sabe aquele amigo que vive pagando caro em tudo e acha que economia é sorte? Mande este canal para apenas 1 pessoa que precisa parar de rasgar dinheiro hoje.",
        "amigo": "Olha esse canal de achados reais de lojas oficiais que acompanho — evita pagar preço cheio à toa. Entra lá para conferir:",
    },
    {
        "canal": "Você chegou cedo ao Achados Magnum e ajuda a construir este canal desde o começo. Se o nosso garimpo já te fez economizar tempo ou dinheiro, indica para 1 pessoa de confiança agora (leva 5 segundos).",
        "amigo": "Estou acompanhando esse canal de ofertas filtradas em loja oficial e vale muito a pena. Dá uma olhada:",
    },
    {
        "canal": "O nosso trabalho aqui é gratuito e sem spam: garimpamos só o que presta em loja oficial. Se faz sentido para você, devolve essa força compartilhando o canal com 1 familiar hoje.",
        "amigo": "Separei esse canal de ofertas verificadas para você não cair em preço inflado. Vale entrar:",
    },
    {
        "canal": "Todo mundo tem um colega que compra no primeiro link sem pesquisar. Salve o bolso dele hoje: toque abaixo e indique o Achados Magnum.",
        "amigo": "Antes de comprar qualquer coisa online, dá uma olhada nesse canal de achados reais em loja oficial:",
    },
    {
        "canal": "Sem robô de spam e sem promoção falsa: o Achados Magnum cresce no boca a boca de quem confia. Mande para 2 contatos que gostam de comprar certo.",
        "amigo": "Canal direto de ofertas filtradas da Amazon, Mercado Livre e lojas oficiais — zero spam:",
    },
    {
        "canal": "Pausa do café pós-almoço: 1 único clique seu aqui traz mais gente que odeia pagar caro para o nosso lado. Dá essa força para o canal hoje!",
        "amigo": "Achei esse canal com curadoria diária de ofertas reais em lojas oficiais. Entra aqui:",
    },
]

_boot_seed = int(time.time() // 1800)
_ciclo_contador = _boot_seed
_fonte_cursor = _boot_seed * 3
_lock_execucao = threading.Lock()
_lock_shares = threading.Lock()
_shares_cache: Dict[str, dict] = {}
_status_runtime = {
    "versao": BOT_VERSAO,
    "boot_brt": "",
    "ultimo_ciclo_brt": "",
    "ultimo_status": "iniciando",
    "ultimo_erro": "nenhum",
    "ultimo_ping": "aguardando",
}


# ==============================================================================
# UTILITÁRIOS GERAIS
# ==============================================================================
def agora_brt() -> datetime:
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("America/Sao_Paulo"))
        except Exception:
            pass
    return datetime.now(timezone(timedelta(hours=-3)))


def data_hoje_str() -> str:
    return agora_brt().strftime("%Y-%m-%d")


def formatar_minuto_dia(min_dia: int) -> str:
    h = int(min_dia) // 60
    m = int(min_dia) % 60
    return f"{h:02d}:{m:02d}"


def rodape_canais_texto() -> str:
    linhas = []
    if CANAL_WHATSAPP_URL:
        linhas.append(f"📲 Canal WhatsApp: {CANAL_WHATSAPP_URL}")
    if CANAL_TELEGRAM_URL:
        linhas.append(f"✈️ Canal Telegram: {CANAL_TELEGRAM_URL}")
    return "\n".join(linhas)


def rodape_canais_html() -> str:
    partes = []
    if CANAL_WHATSAPP_URL:
        wa_esc = html.escape(CANAL_WHATSAPP_URL, quote=True)
        partes.append(f'📲 <a href="{wa_esc}">Canal WhatsApp</a>')
    if CANAL_TELEGRAM_URL:
        tg_esc = html.escape(CANAL_TELEGRAM_URL, quote=True)
        partes.append(f'✈️ <a href="{tg_esc}">Canal Telegram</a>')
    return " · ".join(partes)


def carregar_json(caminho: str, padrao):
    try:
        if os.path.exists(caminho):
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        log(f"[ARQUIVO] Aviso ao ler {caminho}: {e}")
    return padrao


def salvar_json(caminho: str, dados):
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"[ARQUIVO] Aviso ao salvar {caminho}: {e}")


def carregar_estado_dia() -> dict:
    hoje = data_hoje_str()
    estado = carregar_json(SLOTS_DIA_PATH, {})
    alterado = False
    if estado.get("data") != hoje:
        estado = {
            "data": hoje,
            "slots_oferta": [],
            "slots_comunidade": [],
            "tentativas_oferta": {},
            "radar_privado_tentativas": {"count": 0, "ultimo_ts": 0},
            "pauta_video_enviada": False,
            "radar_privado_enviado": False,
            "pos_almoco_minuto": random.randint(POS_ALMOCO_MIN_INICIO, POS_ALMOCO_MIN_FIM),
            "pos_almoco_enviado": False,
            "pos_almoco_tentativas": {"count": 0, "ultimo_ts": 0},
        }
        alterado = True
    if "tentativas_oferta" not in estado:
        estado["tentativas_oferta"] = {}
        alterado = True
    if "radar_privado_tentativas" not in estado:
        estado["radar_privado_tentativas"] = {"count": 0, "ultimo_ts": 0}
        alterado = True
    if "pos_almoco_minuto" not in estado:
        estado["pos_almoco_minuto"] = random.randint(POS_ALMOCO_MIN_INICIO, POS_ALMOCO_MIN_FIM)
        alterado = True
    if "pos_almoco_enviado" not in estado:
        estado["pos_almoco_enviado"] = False
        alterado = True
    if "pos_almoco_tentativas" not in estado:
        estado["pos_almoco_tentativas"] = {"count": 0, "ultimo_ts": 0}
        alterado = True
    if alterado:
        salvar_json(SLOTS_DIA_PATH, estado)
    return estado


# ==============================================================================
# HUB UNIVERSAL DE COMPARTILHAMENTO (1 BOTÃO -> TODAS AS REDES NO CELULAR)
# ==============================================================================
def _carregar_shares_disco() -> Dict[str, dict]:
    dados = carregar_json(SHARES_PATH, {})
    return dados if isinstance(dados, dict) else {}


def registrar_compartilhamento(titulo: str, texto: str, url: str = "", imagem: str = "") -> str:
    url_final = (url or CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL).strip()
    payload = {
        "titulo": (titulo or "Achados Magnum").strip()[:120],
        "texto": (texto or "").strip()[:1400],
        "url": url_final[:500],
        "imagem": (imagem or "").strip()[:500],
        "ts": int(time.time()),
    }
    base_hash = f"{payload['titulo']}|{payload['texto'][:160]}|{payload['url']}"
    share_id = hashlib.md5(base_hash.encode("utf-8")).hexdigest()[:10]

    with _lock_shares:
        _shares_cache[share_id] = payload
        if len(_shares_cache) > MAX_SHARES:
            mais_antigo = sorted(_shares_cache.items(), key=lambda kv: kv[1].get("ts", 0))[0][0]
            _shares_cache.pop(mais_antigo, None)

        disco = _carregar_shares_disco()
        disco[share_id] = payload
        if len(disco) > MAX_SHARES:
            ordenados = sorted(disco.items(), key=lambda kv: kv[1].get("ts", 0))
            disco = dict(ordenados[-MAX_SHARES:])
        salvar_json(SHARES_PATH, disco)

    return f"{RENDER_URL}/compartilhar?id={share_id}"


def obter_compartilhamento(share_id: str) -> dict:
    if share_id:
        with _lock_shares:
            if share_id in _shares_cache:
                return _shares_cache[share_id]
            disco = _carregar_shares_disco()
            if share_id in disco:
                _shares_cache[share_id] = disco[share_id]
                return disco[share_id]

    return {
        "titulo": "Achados Magnum — Ofertas Oficiais",
        "texto": (
            f"Ofertas filtradas todo dia só em lojas oficiais (Amazon, Mercado Livre e parceiros).\n\n"
            f"{rodape_canais_texto()}"
        ),
        "url": CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL,
        "imagem": "",
    }


def renderizar_pagina_compartilhar(payload: dict) -> str:
    dados_seguros = {
        "titulo": str(payload.get("titulo", "Achados Magnum"))[:120],
        "texto": str(payload.get("texto", ""))[:1400],
        "url": str(payload.get("url", CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL))[:500],
        "imagem": str(payload.get("imagem", ""))[:500],
        "canalTg": CANAL_TELEGRAM_URL,
        "canalWa": CANAL_WHATSAPP_URL,
    }
    payload_json = json.dumps(dados_seguros, ensure_ascii=False).replace("</", "<\\/")
    titulo_html = html.escape(dados_seguros["titulo"])
    texto_html = html.escape(dados_seguros["texto"]).replace("\n", "<br>")
    wa_href = html.escape(CANAL_WHATSAPP_URL, quote=True)
    tg_href = html.escape(CANAL_TELEGRAM_URL, quote=True)
    img_html = ""
    if dados_seguros["imagem"].startswith("http"):
        img_esc = html.escape(dados_seguros["imagem"], quote=True)
        img_html = f'<img src="{img_esc}" alt="{titulo_html}" referrerpolicy="no-referrer" class="thumb">'

    template = """<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Compartilhar · Achados Magnum</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: #0b0d11;
      color: #f1f5f9;
      padding: 14px;
      display: flex;
      justify-content: center;
    }
    .wrap {
      width: 100%;
      max-width: 520px;
      background: #12151c;
      border: 1px solid #262c3a;
      border-radius: 16px;
      padding: 18px;
    }
    .kicker { font-size: 12px; color: #f59e0b; font-weight: 700; margin-bottom: 6px; }
    h1 { font-size: 18px; margin: 0 0 12px 0; line-height: 1.3; }
    .thumb {
      width: 100%;
      max-height: 220px;
      object-fit: contain;
      background: #0b0d11;
      border-radius: 10px;
      margin-bottom: 12px;
      border: 1px solid #1e2430;
    }
    .preview {
      background: #0b0d11;
      border: 1px solid #1e2430;
      border-radius: 10px;
      padding: 12px;
      font-size: 13px;
      line-height: 1.5;
      color: #cbd5e1;
      word-break: break-word;
      max-height: 200px;
      overflow-y: auto;
      margin-bottom: 14px;
    }
    .btn-main {
      width: 100%;
      min-height: 52px;
      border: 0;
      border-radius: 12px;
      background: #f59e0b;
      color: #0b0d11;
      font-size: 15px;
      font-weight: 800;
      cursor: pointer;
      margin-bottom: 10px;
    }
    .btn-copy {
      width: 100%;
      min-height: 44px;
      border: 1px solid #334155;
      border-radius: 10px;
      background: #0b0d11;
      color: #e2e8f0;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      margin-bottom: 14px;
    }
    .status {
      display: none;
      font-size: 12px;
      background: rgba(245, 158, 11, 0.12);
      border: 1px solid rgba(245, 158, 11, 0.35);
      color: #fde68a;
      padding: 10px 12px;
      border-radius: 10px;
      margin-bottom: 14px;
      line-height: 1.4;
    }
    .grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-bottom: 16px;
    }
    .net {
      min-height: 48px;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid #262c3a;
      background: #0b0d11;
      color: #f1f5f9;
      font-size: 13px;
      font-weight: 600;
      text-align: left;
      cursor: pointer;
      display: flex;
      flex-direction: column;
      justify-content: center;
    }
    .net.wa { border-color: #16a34a; background: rgba(22, 163, 74, 0.14); }
    .net small { color: #94a3b8; font-weight: 400; font-size: 11px; margin-top: 2px; }
    .join-box {
      border-top: 1px solid #262c3a;
      padding-top: 14px;
    }
    .join-title {
      font-size: 12px;
      color: #94a3b8;
      margin-bottom: 8px;
      font-weight: 600;
    }
    .join-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }
    .join-btn {
      min-height: 46px;
      border-radius: 10px;
      color: #ffffff;
      font-size: 13px;
      font-weight: 700;
      text-decoration: none;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 8px 10px;
    }
    .join-wa { background: #16a34a; }
    .join-tg { background: #0284c7; }
  </style>
</head>
<body>
  <main class="wrap">
    <div class="kicker">ACHADOS MAGNUM · COMPARTILHAR</div>
    <h1>__TITULO_HTML__</h1>
    __IMG_HTML__
    <div class="preview" id="previewText">__TEXTO_HTML__</div>

    <button type="button" class="btn-main" id="btnNative">
      📤 COMPARTILHAR NO CELULAR (TODAS AS REDES)
    </button>
    <button type="button" class="btn-copy" id="btnCopy">
      📋 Copiar Texto e Links do Canal
    </button>

    <div class="status" id="statusBox"></div>

    <div class="grid">
      <button type="button" class="net wa" data-net="whatsapp">📲 WhatsApp<small>Canal, Status ou amigos</small></button>
      <button type="button" class="net" data-net="telegram">✈️ Telegram<small>Canais, grupos ou contatos</small></button>
      <button type="button" class="net" data-net="facebook">📘 Facebook<small>Feed ou grupos</small></button>
      <button type="button" class="net" data-net="instagram">📸 Instagram<small>Stories, Feed ou Reels</small></button>
      <button type="button" class="net" data-net="tiktok">🎵 TikTok<small>Legenda ou comentário</small></button>
      <button type="button" class="net" data-net="threads">🧵 Threads<small>Postagem direta</small></button>
      <button type="button" class="net" data-net="x">🐦 X (Twitter)<small>Postagem rápida</small></button>
      <button type="button" class="net" data-net="pinterest">📌 Pinterest<small>Pin com link</small></button>
    </div>

    <section class="join-box">
      <div class="join-title">Ainda não está no Canal Achados Magnum? Entre de graça:</div>
      <div class="join-row">
        <a href="__WA_HREF__" target="_blank" rel="noopener noreferrer" class="join-btn join-wa">📲 Entrar no WhatsApp</a>
        <a href="__TG_HREF__" target="_blank" rel="noopener noreferrer" class="join-btn join-tg">✈️ Entrar no Telegram</a>
      </div>
    </section>
  </main>

  <script>
    const D = __PAYLOAD_JSON__;
    const statusBox = document.getElementById("statusBox");
    function avisar(msg) {
      statusBox.textContent = msg;
      statusBox.style.display = "block";
    }
    async function copiarTudo() {
      try {
        await navigator.clipboard.writeText(D.texto);
        return true;
      } catch (e) {
        return false;
      }
    }
    document.getElementById("btnNative").addEventListener("click", async () => {
      await copiarTudo();
      if (navigator.share) {
        try {
          const obj = { title: D.titulo, text: D.texto };
          if (D.url && !D.texto.includes(D.url)) obj.url = D.url;
          await navigator.share(obj);
          return;
        } catch (err) {
          if (err && err.name === "AbortError") return;
        }
      }
      avisar("Texto copiado! Escolha qualquer rede social nos botões abaixo.");
    });
    document.getElementById("btnCopy").addEventListener("click", async () => {
      const ok = await copiarTudo();
      avisar(ok ? "Texto completo copiado! Basta colar onde quiser." : "Selecione o texto acima e copie manualmente.");
    });
    document.querySelectorAll("[data-net]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        await copiarTudo();
        const net = btn.getAttribute("data-net");
        const encText = encodeURIComponent(D.texto);
        const encUrl = encodeURIComponent(D.url || D.canalWa || D.canalTg);
        let destino = "";
        if (net === "whatsapp") {
          destino = "https://wa.me/?text=" + encText;
          avisar("Abrindo WhatsApp com o texto e os links do Canal prontos...");
        } else if (net === "telegram") {
          destino = "https://t.me/share/url?url=" + encUrl + "&text=" + encodeURIComponent(D.texto.slice(0, 450));
          avisar("Abrindo Telegram...");
        } else if (net === "facebook") {
          destino = "https://www.facebook.com/sharer/sharer.php?u=" + encUrl + "&quote=" + encodeURIComponent(D.texto.slice(0, 400));
          avisar("Texto copiado! No Facebook você pode escolher Feed ou Grupo e colar a legenda.");
        } else if (net === "instagram") {
          destino = "https://www.instagram.com/";
          avisar("Texto copiado! No Stories use a figurinha de LINK apontando para o Canal do WhatsApp.");
        } else if (net === "tiktok") {
          destino = "https://www.tiktok.com/";
          avisar("Texto copiado! Abra o TikTok e cole na legenda ou no 1° comentário.");
        } else if (net === "threads") {
          destino = "https://www.threads.net/intent/post?text=" + encodeURIComponent(D.texto.slice(0, 480));
          avisar("Abrindo Threads com o post pronto...");
        } else if (net === "x") {
          destino = "https://twitter.com/intent/tweet?text=" + encodeURIComponent(D.texto.slice(0, 260));
          avisar("Abrindo X com o rascunho pronto...");
        } else if (net === "pinterest") {
          destino = "https://pinterest.com/pin/create/button/?url=" + encUrl + "&description=" + encodeURIComponent(D.texto.slice(0, 400));
          avisar("Abrindo Pinterest...");
        }
        if (destino) window.open(destino, "_blank", "noopener,noreferrer");
      });
    });
  </script>
</body>
</html>"""

    return (
        template.replace("__TITULO_HTML__", titulo_html)
        .replace("__IMG_HTML__", img_html)
        .replace("__TEXTO_HTML__", texto_html)
        .replace("__WA_HREF__", wa_href)
        .replace("__TG_HREF__", tg_href)
        .replace("__PAYLOAD_JSON__", payload_json)
    )


def normalizar_titulo_chave(titulo: str) -> str:
    txt = titulo.lower()
    txt = re.sub(r"\b(110v|127v|220v|bivolt|bi-volt)\b", " ", txt)
    txt = re.sub(
        r"\b(preto|preta|branco|branca|azul|vermelho|vermelha|cinza|prata|inox|amarelo|amarela|verde|rosa|dourado|grafite)\b",
        " ",
        txt,
    )
    txt = re.sub(r"[^a-z0-9\s]", " ", txt)
    return " ".join([p for p in txt.split() if len(p) > 2][:7])


def prefixo_produto(titulo: str) -> str:
    txt = re.sub(r"[^a-zA-Z0-9\s]", " ", titulo.lower()).split()
    ignorar = {"kit", "jogo", "conjunto", "combo", "novo", "nova", "super"}
    return " ".join([p for p in txt if len(p) > 2 and p not in ignorar][:2])


def formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def extrair_primeiro_preco_brl(texto: str) -> Optional[float]:
    if not texto:
        return None
    match = re.search(r"R\$\s*(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})", texto)
    if not match:
        return None
    bruto = match.group(1).replace(".", "").replace(",", ".")
    try:
        val = float(bruto)
        return val if val >= PISO_PRECO_INTERNO else None
    except ValueError:
        return None


def _extrair_imagem_valida(el) -> str:
    if not el:
        return ""
    for attr in ("data-old-hires", "data-src", "src", "data-lazy-src"):
        val = (el.get(attr) or "").strip()
        if val.startswith("//"):
            val = "https:" + val
        if val.startswith("http") and "base64" not in val:
            return val
    for s_attr in ("srcset", "data-srcset"):
        srcset = (el.get(s_attr) or "").strip()
        if srcset:
            primeiro = srcset.split(",")[0].strip().split(" ")[0]
            if primeiro.startswith("//"):
                primeiro = "https:" + primeiro
            if primeiro.startswith("http") and "base64" not in primeiro:
                return primeiro
    return ""


def extrair_id_mecanico() -> str:
    m = re.search(r"/parceiro/([^/?]+)", LOJA_MECANICO_RAW)
    if m:
        return m.group(1)
    return LOJA_MECANICO_RAW


def montar_link_mecanico(url_produto: str) -> str:
    url_limpa = url_produto.split("?")[0]
    if "?" in LOJA_MECANICO_RAW:
        query_parceiro = LOJA_MECANICO_RAW.split("?", 1)[1]
        return f"{url_limpa}?{query_parceiro}"
    parceiro_id = extrair_id_mecanico()
    return f"{url_limpa}?utm_campaign=afiliado-{parceiro_id}&utm_source=afiliado&utm_medium=site"


def montar_link_meli(url_produto: str) -> str:
    url_limpa = url_produto.split("#")[0].split("?")[0]
    if not MELI_AFFILIATE:
        return url_limpa
    return f"{url_limpa}?{MELI_AFFILIATE}"


def montar_link_magalu(url_produto: str) -> str:
    url_limpa = url_produto.split("?")[0]
    if MAGALU_LOJA:
        dup = f"/{MAGALU_LOJA}/{MAGALU_LOJA}/"
        while dup in url_limpa:
            url_limpa = url_limpa.replace(dup, f"/{MAGALU_LOJA}/")
    if "magazinevoce.com.br" in url_limpa:
        return url_limpa
    m = re.search(r"magazineluiza\.com\.br(/.+)", url_limpa)
    if m and MAGALU_LOJA:
        caminho = m.group(1)
        if caminho.startswith(f"/{MAGALU_LOJA}/"):
            return f"https://www.magazinevoce.com.br{caminho}"
        return f"https://www.magazinevoce.com.br/{MAGALU_LOJA}{caminho}"
    return url_limpa


def montar_link_shopee(url_produto: str) -> str:
    url_limpa = url_produto.split("?")[0]
    if not SHOPEE_AFFILIATE_ID:
        return url_limpa
    return (
        f"https://s.shopee.com.br/an_redir?origin_link={quote(url_limpa, safe='')}"
        f"&affiliate_id={SHOPEE_AFFILIATE_ID}&sub_id=magnum"
    )


# ==============================================================================
# HISTÓRICO ANTI-REPETIÇÃO
# ==============================================================================
def carregar_historico() -> dict:
    dados = carregar_json(HISTORICO_PATH, {"chaves": [], "asins": [], "prefixos": []})
    if not isinstance(dados, dict):
        return {"chaves": [], "asins": [], "prefixos": []}
    return {
        "chaves": dados.get("chaves", [])[-MAX_HISTORICO:],
        "asins": dados.get("asins", [])[-MAX_HISTORICO:],
        "prefixos": dados.get("prefixos", [])[-15:],
    }


def produto_ja_postado(produto: dict, hist: dict) -> bool:
    asin = produto.get("asin", "")
    chave = normalizar_titulo_chave(produto.get("titulo", ""))
    pref = prefixo_produto(produto.get("titulo", ""))

    if asin and asin in hist.get("asins", []):
        return True
    if chave and chave in hist.get("chaves", []):
        return True
    if pref and pref in hist.get("prefixos", [])[-3:]:
        return True
    return False


def registrar_no_historico(produto: dict):
    hist = carregar_historico()
    asin = produto.get("asin", "")
    chave = normalizar_titulo_chave(produto.get("titulo", ""))
    pref = prefixo_produto(produto.get("titulo", ""))

    if asin:
        hist["asins"].append(asin)
    if chave:
        hist["chaves"].append(chave)
    if pref:
        hist["prefixos"].append(pref)

    hist["asins"] = hist["asins"][-MAX_HISTORICO:]
    hist["chaves"] = hist["chaves"][-MAX_HISTORICO:]
    hist["prefixos"] = hist["prefixos"][-15:]
    salvar_json(HISTORICO_PATH, hist)


# ==============================================================================
# RASPAGEM DAS LOJAS
# ==============================================================================
def buscar_html(url: str, render_js: bool = False) -> str:
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
    }

    if SCRAPER_API_KEY:
        try:
            params = {
                "api_key": SCRAPER_API_KEY,
                "url": url,
                "country_code": "br",
            }
            if render_js:
                params["render"] = "true"
            resp = requests.get("https://api.scraperapi.com", params=params, timeout=60 if render_js else 45)
            if resp.status_code == 200 and len(resp.text) > 1500:
                return resp.text
            msg = f"ScraperAPI HTTP {resp.status_code} (len={len(resp.text)})"
            _status_runtime["ultimo_erro"] = msg
            log(f"[SCRAPERAPI] {msg} (render={render_js}) para {url[:60]}")
        except Exception as e:
            _status_runtime["ultimo_erro"] = f"ScraperAPI erro: {e}"
            log(f"[SCRAPERAPI] Erro: {e}")

    if not render_js:
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code == 200:
                return resp.text
            log(f"[HTTP] Status {resp.status_code} para {url[:60]}")
        except Exception as e:
            log(f"[HTTP] Erro: {e}")

    return ""


def _extrair_titulo_card_amazon(card) -> str:
    seletores = [
        "a[href*='/dp/'] h2 span",
        "a[href*='/dp/'] h2",
        "h2 a span",
        "h2 a",
        "span.a-size-base-plus",
        "span.a-size-medium",
        "div._cDEzb_p13n-sc-css-line-clamp-3_g3dy1",
        "div._cDEzb_p13n-sc-css-line-clamp-2_EWgCb",
        "a.a-link-normal span",
    ]
    for sel in seletores:
        el = card.select_one(sel)
        if el:
            txt = " ".join(el.get_text(" ", strip=True).split())
            if len(txt) >= 12:
                return txt
    return ""


def _extrair_link_e_asin_amazon(card) -> Tuple[str, str]:
    for a in card.select("a[href*='/dp/']"):
        m = re.search(r"/dp/([A-Z0-9]{10})", a.get("href", ""))
        if m:
            asin = m.group(1)
            return asin, f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_TAG}&psc=1"
    asin_attr = card.get("data-asin", "").strip()
    if re.fullmatch(r"[A-Z0-9]{10}", asin_attr):
        return asin_attr, f"https://www.amazon.com.br/dp/{asin_attr}?tag={AMAZON_TAG}&psc=1"
    return "", ""


def raspar_url_amazon(url: str, divisao: dict) -> List[dict]:
    if "/s?" in url and random.random() < 0.35:
        url = f"{url}&page=2"

    html_txt = buscar_html(url)
    if not html_txt:
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    cards = soup.select("div[data-component-type='s-search-result']")
    if not cards:
        cards = soup.select("div.zg-grid-general-faceout, div.p13n-sc-uncoverable-faceout")

    resultados = []
    validas = 0
    com_desconto = 0

    for card in cards[:35]:
        classes = " ".join(card.get("class", []))
        if "AdHolder" in classes or card.select_one(".puis-sponsored-label-text"):
            continue

        titulo = _extrair_titulo_card_amazon(card)
        if len(titulo) < 12:
            continue

        asin, link_afiliado = _extrair_link_e_asin_amazon(card)
        if not link_afiliado:
            continue

        preco_atual = None
        el_preco = card.select_one("span.a-price:not([data-a-strike='true']) span.a-offscreen")
        if el_preco:
            preco_atual = extrair_primeiro_preco_brl(el_preco.get_text(strip=True))
        if preco_atual is None:
            el_alt = card.select_one("span._cDEzb_p13n-sc-price_3mJ9Z, span.p13n-sc-price")
            if el_alt:
                preco_atual = extrair_primeiro_preco_brl(el_alt.get_text(strip=True))
        if preco_atual is None:
            preco_atual = extrair_primeiro_preco_brl(card.get_text(" ", strip=True))

        if preco_atual is None or preco_atual < TICKET_MINIMO:
            continue

        validas += 1

        preco_antigo = None
        el_antigo = card.select_one("span.a-price[data-a-strike='true'] span.a-offscreen, span.a-text-price span.a-offscreen")
        if el_antigo:
            preco_antigo = extrair_primeiro_preco_brl(el_antigo.get_text(strip=True))

        desconto = 0
        if preco_antigo and preco_antigo > preco_atual:
            desconto = round((1 - (preco_atual / preco_antigo)) * 100)
            if 5 <= desconto <= 85:
                com_desconto += 1
            else:
                desconto = 0
                preco_antigo = None

        img_url = _extrair_imagem_valida(card.select_one("img.s-image, img"))

        score = 10 + min(desconto, 50)
        if TICKET_MINIMO <= preco_atual <= TICKET_CURVA_A:
            score += 18
        if desconto >= 15:
            score += 15
        if img_url.startswith("http"):
            score += 5

        resultados.append(
            {
                "loja": "Amazon Brasil",
                "divisao": divisao["nome"],
                "emoji": divisao["emoji"],
                "titulo": titulo[:140],
                "asin": asin,
                "preco": preco_atual,
                "preco_antigo": preco_antigo,
                "desconto": desconto,
                "link": link_afiliado,
                "imagem": img_url,
                "score": score,
            }
        )

    log(
        f"[AMAZON] {divisao['nome']} | cards={len(cards)} | validas={validas} | com_desconto={com_desconto} | selecionaveis={len(resultados)}"
    )
    return resultados


def raspar_loja_mecanico(termo: str, divisao: dict, usar_render: bool = True) -> List[dict]:
    url = f"https://www.lojadomecanico.com.br/busca/{quote(termo)}"
    html_txt = buscar_html(url, render_js=usar_render)
    if not html_txt or "validate.perfdrive.com" in html_txt.lower():
        log(f"[MECANICO] Radware/vazio para '{termo}' (render={usar_render})")
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    cards = soup.select("div.product-card, li.product-item, div.card-product, div[data-product-id]")
    if not cards:
        vistos = set()
        cards = []
        for a in soup.select("a[href*='/produto/']"):
            pai = a.find_parent(["div", "li", "article"])
            if pai and id(pai) not in vistos:
                vistos.add(id(pai))
                cards.append(pai)

    resultados = []
    for card in cards[:25]:
        a_tag = card.select_one("a[href*='/produto/'], a[href]")
        if not a_tag:
            continue
        href = a_tag.get("href", "").strip()
        if not href or "javascript:" in href:
            continue

        link_limpo = urljoin("https://www.lojadomecanico.com.br", href.split("?")[0])
        if "/produto/" not in link_limpo:
            continue

        titulo_el = card.select_one("h2, h3, .product-name, .card-title")
        titulo = " ".join((titulo_el.get_text(" ", strip=True) if titulo_el else a_tag.get("title", "") or a_tag.get_text(" ", strip=True)).split())
        if len(titulo) < 12:
            continue

        preco_atual = extrair_primeiro_preco_brl(card.get_text(" ", strip=True))
        if preco_atual is None or preco_atual < TICKET_MINIMO:
            continue

        img_url = _extrair_imagem_valida(card.select_one("img"))
        chave_id = hashlib.md5(link_limpo.encode("utf-8")).hexdigest()[:10]
        score = 20 + (15 if preco_atual <= TICKET_CURVA_A else 5)

        resultados.append(
            {
                "loja": "Loja do Mecânico",
                "divisao": divisao["nome"],
                "emoji": divisao["emoji"],
                "titulo": titulo[:140],
                "asin": f"LM_{chave_id}",
                "preco": preco_atual,
                "preco_antigo": None,
                "desconto": 0,
                "link": montar_link_mecanico(link_limpo),
                "imagem": img_url,
                "score": score,
            }
        )

    log(f"[MECANICO] termo='{termo}' | cards={len(cards)} | validas={len(resultados)}")
    return resultados


def garimpar_oferta_campea(priorizar_mecanico: bool = False) -> Optional[dict]:
    global _ciclo_contador, _fonte_cursor
    hist = carregar_historico()
    candidatos = []

    if priorizar_mecanico:
        div_ferr = DIVISOES[2]
        termos = div_ferr.get("termos_mecanico", ["parafusadeira"])
        termo_1 = termos[_fonte_cursor % len(termos)]
        itens_mec = raspar_loja_mecanico(termo_1, div_ferr, usar_render=True)
        filtrados_mec = [p for p in itens_mec if not produto_ja_postado(p, hist)]
        if filtrados_mec:
            filtrados_mec.sort(key=lambda x: x["score"], reverse=True)
            _fonte_cursor += 1
            return random.choice(filtrados_mec[:3])
        log("[OFERTA] Loja do Mecânico indisponível/bloqueada nesta tentativa; caindo para Amazon.")

    max_tentativas = min(3, len(DIVISOES))
    for tentativa in range(max_tentativas):
        idx_div = (_ciclo_contador + tentativa) % len(DIVISOES)
        divisao = DIVISOES[idx_div]
        urls_amz = divisao["amazon_urls"]
        idx_url = (_fonte_cursor + tentativa) % len(urls_amz)

        itens = raspar_url_amazon(urls_amz[idx_url], divisao)
        if not itens:
            idx_alt = (idx_url + 1) % len(urls_amz)
            itens = raspar_url_amazon(urls_amz[idx_alt], divisao)

        filtrados = [p for p in itens if not produto_ja_postado(p, hist)]
        if filtrados:
            candidatos.extend(filtrados)
            break

    _ciclo_contador += 1
    _fonte_cursor += 1

    if not candidatos:
        return None

    candidatos.sort(key=lambda x: x["score"], reverse=True)
    return random.choice(candidatos[:3])


# ==============================================================================
# RADAR PRIVADO (MERCADO LIVRE + MAGALU + AMAZON -> CARDS NO PRIVADO)
# ==============================================================================
def raspar_mercado_livre_ofertas(termo: str = "") -> List[dict]:
    url = "https://www.mercadolivre.com.br/ofertas"
    if termo:
        url = f"https://lista.mercadolivre.com.br/{quote(termo.replace(' ', '-'))}"

    html_txt = buscar_html(url, render_js=False)
    if not html_txt:
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    cards = soup.select("div.promotion-item, li.ui-search-layout__item, div.poly-card, div.andes-card")
    resultados = []

    for card in cards[:25]:
        a_tag = card.select_one(
            "a.promotion-item__link-container, a.poly-component__title, a.ui-search-link, a[href*='mercadolivre.com.br']"
        )
        if not a_tag:
            continue
        href = a_tag.get("href", "").strip()
        if "mercadolivre.com.br" not in href:
            continue

        tit_el = card.select_one(
            "p.promotion-item__title, a.poly-component__title, h2.ui-search-item__title, h3.poly-component__title"
        )
        titulo = " ".join((tit_el.get_text(" ", strip=True) if tit_el else a_tag.get_text(" ", strip=True)).split())
        if len(titulo) < 12:
            continue

        preco_atual = None
        frac = card.select_one("span.andes-money-amount__fraction")
        cents = card.select_one("span.andes-money-amount__cents")
        if frac:
            num_txt = frac.get_text(strip=True).replace(".", "")
            cen_txt = cents.get_text(strip=True) if cents else "00"
            try:
                val = float(f"{num_txt}.{cen_txt}")
                if val >= TICKET_MINIMO:
                    preco_atual = val
            except ValueError:
                pass
        if preco_atual is None:
            preco_atual = extrair_primeiro_preco_brl(card.get_text(" ", strip=True))
        if preco_atual is None or preco_atual < TICKET_MINIMO:
            continue

        preco_antigo = None
        antigo_el = card.select_one("s.andes-money-amount, span.promotion-item__oldprice")
        if antigo_el:
            preco_antigo = extrair_primeiro_preco_brl(antigo_el.get_text(" ", strip=True))
        desconto = 0
        if preco_antigo and preco_antigo > preco_atual:
            desconto = round((1 - (preco_atual / preco_antigo)) * 100)
            if not (5 <= desconto <= 85):
                desconto = 0
                preco_antigo = None

        img_url = _extrair_imagem_valida(card.select_one("img.promotion-item__img, img.poly-component__picture, img"))

        resultados.append(
            {
                "loja": "Mercado Livre",
                "divisao": "Radar Privado",
                "emoji": "🤝",
                "titulo": titulo[:140],
                "asin": f"ML_{hashlib.md5(href.encode('utf-8')).hexdigest()[:10]}",
                "preco": preco_atual,
                "preco_antigo": preco_antigo,
                "desconto": desconto,
                "link": montar_link_meli(href),
                "imagem": img_url,
            }
        )

    log(f"[MELI] cards={len(cards)} | validas={len(resultados)}")
    return resultados


def raspar_magalu_ofertas(termo: str = "ofertas", permitir_render: bool = False) -> List[dict]:
    base_loja = f"https://www.magazinevoce.com.br/{MAGALU_LOJA}/busca/{quote(termo)}/"
    html_txt = buscar_html(base_loja, render_js=False)
    if not html_txt or len(html_txt) < 3000:
        html_txt = buscar_html(f"https://www.magazineluiza.com.br/busca/{quote(termo)}/", render_js=False)
    if (not html_txt or len(html_txt) < 3000) and permitir_render:
        html_txt = buscar_html(f"https://www.magazineluiza.com.br/busca/{quote(termo)}/", render_js=True)
    if not html_txt:
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    cards = soup.select("a[data-testid='product-card-container'], li[data-testid='product-card'], div[data-testid='product-card']")
    resultados = []

    for card in cards[:20]:
        a_tag = card if card.name == "a" else card.select_one("a[href]")
        if not a_tag:
            continue
        href = a_tag.get("href", "").strip()
        if "/p/" not in href:
            continue

        url_abs = urljoin("https://www.magazineluiza.com.br", href)
        tit_el = card.select_one("[data-testid='product-title'], h2, h3")
        titulo = " ".join((tit_el.get_text(" ", strip=True) if tit_el else "").split())
        if len(titulo) < 12:
            continue

        preco_el = card.select_one("[data-testid='price-value']")
        preco_atual = extrair_primeiro_preco_brl(
            preco_el.get_text(" ", strip=True) if preco_el else card.get_text(" ", strip=True)
        )
        if preco_atual is None or preco_atual < TICKET_MINIMO:
            continue

        preco_antigo = None
        el_orig = card.select_one("[data-testid='price-original']")
        if el_orig:
            preco_antigo = extrair_primeiro_preco_brl(el_orig.get_text(" ", strip=True))
        desconto = 0
        if preco_antigo and preco_antigo > preco_atual:
            desconto = round((1 - (preco_atual / preco_antigo)) * 100)
            if not (5 <= desconto <= 85):
                desconto = 0
                preco_antigo = None

        img_url = _extrair_imagem_valida(card.select_one("img[data-testid='image'], img"))

        resultados.append(
            {
                "loja": "Magalu (Parceiro)",
                "divisao": "Radar Privado",
                "emoji": "💙",
                "titulo": titulo[:140],
                "asin": f"MG_{hashlib.md5(url_abs.encode('utf-8')).hexdigest()[:10]}",
                "preco": preco_atual,
                "preco_antigo": preco_antigo,
                "desconto": desconto,
                "link": montar_link_magalu(url_abs),
                "imagem": img_url,
            }
        )

    log(f"[MAGALU] cards={len(cards)} | validas={len(resultados)}")
    return resultados


def raspar_shopee_privado(termo: str = "parafusadeira") -> List[dict]:
    if not SHOPEE_AFFILIATE_ID:
        return []
    url = f"https://shopee.com.br/search?keyword={quote(termo)}"
    html_txt = buscar_html(url, render_js=True)
    if not html_txt or "login" in html_txt[:2000].lower():
        log("[SHOPEE] Bloqueio/Login no scraping sem API oficial.")
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    resultados = []
    for a in soup.select("a[href*='-i.']")[:20]:
        href = a.get("href", "").strip()
        if not re.search(r"-i\.\d+\.\d+", href):
            continue
        url_abs = urljoin("https://shopee.com.br", href.split("?")[0])
        texto = " ".join(a.get_text(" ", strip=True).split())
        preco = extrair_primeiro_preco_brl(texto)
        if not preco or preco < TICKET_MINIMO:
            continue
        titulo = re.sub(r"R\$.*", "", texto).strip()[:140]
        if len(titulo) < 10:
            continue
        img_url = _extrair_imagem_valida(a.select_one("img"))

        resultados.append(
            {
                "loja": "Shopee",
                "divisao": "Radar Privado",
                "emoji": "🧡",
                "titulo": titulo,
                "asin": f"SH_{hashlib.md5(url_abs.encode('utf-8')).hexdigest()[:10]}",
                "preco": preco,
                "preco_antigo": None,
                "desconto": 0,
                "link": montar_link_shopee(url_abs),
                "imagem": img_url,
            }
        )

    log(f"[SHOPEE] validas={len(resultados)}")
    return resultados


# ==============================================================================
# COPYWRITING PERSUASIVO (GEMINI 4 HYDROGEN + FALLBACK 3.5 FLASH LITE)
# ==============================================================================
def chamar_gemini(prompt: str, max_tokens: int = 900) -> str:
    if not GEMINI_API_KEY:
        return ""

    modelos = [
        ("gemini-4-hydrogen", {"thinkingLevel": "LOW"}),
        ("gemini-3.5-flash-lite", {"thinkingLevel": "MINIMAL"}),
    ]

    for modelo, thinking_cfg in modelos:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "thinkingConfig": thinking_cfg,
            },
        }
        try:
            resp = requests.post(url, json=payload, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                partes = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                textos = [
                    p.get("text", "")
                    for p in partes
                    if p.get("text") and not p.get("thought")
                ]
                resultado = "\n".join(textos).strip()
                if resultado:
                    _status_runtime["ultimo_erro"] = "nenhum"
                    return resultado
            else:
                msg = f"Gemini ({modelo}) HTTP {resp.status_code}: {resp.text[:160]}"
                _status_runtime["ultimo_erro"] = msg
                log(f"[GEMINI] {msg}")
        except Exception as e:
            msg = f"Gemini ({modelo}) erro: {e}"
            _status_runtime["ultimo_erro"] = msg
            log(f"[GEMINI] {msg}")

    return ""


def gerar_gancho_oferta(produto: dict) -> str:
    estrategia = random.choice(ESTRATEGIAS_PERSUASAO_OFERTA)
    prompt = (
        "Você é um copywriter de conversão brasileiro direto ao ponto. "
        "Escreva 1 a 2 frases curtas e completas (máximo 22 palavras) para fazer o leitor desejar clicar e comprar este produto.\n"
        "REGRAS:\n"
        "- Sem mentiras, sem 'últimas unidades' falso, sem hashtags, sem citar Telegram ou WhatsApp.\n"
        "- NÃO cite preços, números de desconto nem valores em 'R$' no texto (o preço já vai formatado abaixo).\n"
        "- Linguagem popular, natural, persuasiva e com leve humor humano.\n"
        f"- Técnica obrigatória desta oferta: {estrategia}\n"
        f"Produto: {produto['titulo']}\n"
        f"Loja oficial: {produto['loja']}"
    )
    txt = chamar_gemini(prompt, max_tokens=500)
    if txt:
        return txt.replace('"', "").replace("*", "").strip()[:190]

    fallbacks = [
        "Resolve um problema chato do dia a dia de vez — em loja oficial fica difícil deixar passar.",
        "Qualidade que se paga rápido no uso diário, sem dor de cabeça e direto na loja oficial.",
        "Daquelas compras práticas que você usa toda semana e agradece por ter aproveitado na hora certa.",
        "Custo-benefício difícil de bater hoje: item muito bem avaliado com compra segura na loja oficial.",
    ]
    return random.choice(fallbacks)


def gerar_mensagem_comunidade(periodo: str) -> str:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "dia produtivo")
    tema = random.choice(TEMAS_COMUNIDADE[periodo])

    prompt = (
        "Você escreve para o CANAL de ofertas 'Achados Magnum'. Escreva uma mensagem INÉDITA, persuasiva, completa e curta em português do Brasil "
        "(máximo 4 linhas curtas, tom humano, humilde, estoico e cara de pau do bem).\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. Comece com a saudação exata do horário (Bom dia / Boa tarde / Boa noite) adaptada ao clima do dia.\n"
        "2. Use pertencimento (quem está aqui ajuda a construir o canal) + agradecimento sincero.\n"
        "3. Peça na cara de pau para encaminharem as ofertas de hoje para amigos ou família — lembrando que isso também ajuda o amigo a economizar dinheiro real.\n"
        "4. Refira-se ao Achados Magnum SEMPRE como 'canal' (NUNCA chame o Achados Magnum de 'grupo').\n"
        "5. NÃO cite os nomes 'Telegram' nem 'WhatsApp' no texto.\n"
        f"Clima de hoje ({hoje.strftime('%d/%m')}): {clima}\n"
        f"Ângulo deste disparo: {tema}"
    )
    txt = chamar_gemini(prompt, max_tokens=700)
    if txt and len(txt) > 40:
        return txt.replace("**", "").strip()

    idx_dia = (hoje.timetuple().tm_yday + (0 if periodo == "manha" else 1 if periodo == "tarde" else 2)) % len(FALLBACKS_COMUNIDADE[periodo])
    return FALLBACKS_COMUNIDADE[periodo][idx_dia]


def gerar_gatilho_psicologia_pos_almoco() -> Dict[str, str]:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "dia produtivo")
    nome_tec, desc_tec = random.choice(ESTRATEGIAS_PSICOLOGIA_COMPARTILHAMENTO)

    prompt = (
        "Você é especialista brasileiro em psicologia de compartilhamento viral (STEPPS / Reciprocidade / Micro-favor). "
        "Crie 2 textos curtos para o canal 'Achados Magnum' no horário pós-almoço (13h–14h30).\n"
        f"Técnica psicológica obrigatória de hoje: {nome_tec} — {desc_tec}\n"
        f"Clima de hoje ({hoje.strftime('%d/%m')}): {clima}\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- Referir-se sempre ao Achados Magnum como 'canal' (NUNCA 'grupo').\n"
        "- NÃO citar nomes de redes sociais no texto (nem Telegram, WhatsApp, Instagram, etc.).\n"
        "- NÃO usar asteriscos (**), hashtags nem falsas promessas.\n"
        "- Responda EXATAMENTE nestas 2 linhas:\n"
        "CANAL: (1 a 2 frases curtas e diretas, até 35 palavras, para quem já está no canal sentir vontade imediata de clicar em Compartilhar)\n"
        "AMIGO: (1 frase natural de até 25 palavras pronta para o seguidor enviar para um amigo indicando o canal, sem incluir links)"
    )
    bruto = chamar_gemini(prompt, max_tokens=600)
    canal_txt = ""
    amigo_txt = ""
    if bruto:
        m_c = re.search(r"CANAL:\s*(.+?)(?=\n\s*AMIGO:|\Z)", bruto, re.S)
        m_a = re.search(r"AMIGO:\s*(.+)", bruto, re.S)
        if m_c:
            canal_txt = " ".join(m_c.group(1).replace("*", "").replace('"', "").strip().split())
        if m_a:
            amigo_txt = " ".join(m_a.group(1).replace("*", "").replace('"', "").strip().split())

    if len(canal_txt) < 25 or len(amigo_txt) < 15:
        fb = random.choice(FALLBACKS_PSICOLOGIA_POS_ALMOCO)
        return {"canal": fb["canal"], "amigo": fb["amigo"]}

    return {"canal": canal_txt[:320], "amigo": amigo_txt[:240]}


def gerar_pauta_video_15s_estruturada(produto: dict) -> Dict[str, str]:
    preco_int = int(round(produto["preco"]))
    titulo_curto = " ".join(produto["titulo"].split()[:6])
    prompt = (
        "Crie os 4 textos curtos para um vídeo vertical de 15 segundos (Reels/TikTok/Shorts) vendendo este produto.\n"
        f"Produto: {produto['titulo']}\n"
        f"Preço aproximado: R$ {preco_int} ({produto['loja']})\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- NÃO use asteriscos (*), nem colchetes, nem marcas de tempo tipo '0-3s'.\n"
        "- FALA deve ser um parágrafo corrido natural (até 45 palavras), com leve humor humano, falando o preço por extenso e mandando clicar no primeiro comentário e no link fixado no topo da bio.\n"
        "- Responda EXATAMENTE nestas 4 linhas:\n"
        "TELA: (máximo 7 palavras em MAIÚSCULAS para pôr na tela nos primeiros 2 segundos)\n"
        "FALA: (fala corrida de 15s pronta para gravar lendo)\n"
        "LEG: (legenda curta e divertida citando @achadosmagnum no topo da bio e 1° comentário + 2 hashtags)\n"
        "COMENT: (texto curto para o 1° comentário fixado chamando para clicar na foto e entrar no canal @achadosmagnum)"
    )
    bruto = chamar_gemini(prompt, max_tokens=900)

    def _limpar(s: str) -> str:
        return " ".join(s.replace("*", "").replace("`", "").strip().split())

    tela = ""
    fala = ""
    legenda = ""
    comentario = ""

    if bruto:
        m_tela = re.search(r"TELA:\s*(.+)", bruto)
        m_fala = re.search(r"FALA:\s*(.+?)(?=\n\s*(?:LEG|COMENT):|\Z)", bruto, re.S)
        m_leg = re.search(r"LEG:\s*(.+?)(?=\n\s*COMENT:|\Z)", bruto, re.S)
        m_com = re.search(r"COMENT:\s*(.+)", bruto, re.S)

        if m_tela:
            tela = _limpar(m_tela.group(1)).upper()[:70]
        if m_fala:
            fala = _limpar(m_fala.group(1))
        if m_leg:
            legenda = _limpar(m_leg.group(1))
        if m_com:
            comentario = _limpar(m_com.group(1))

    if len(tela) < 6:
        tela = f"{titulo_curto.upper()} POR {preco_int} REAIS!"
    if len(fala) < 35:
        fala = (
            f"Ainda sofrendo pagando caro nisso aqui? Com {titulo_curto} você resolve de vez por "
            f"menos de {preco_int + 1} reais direto na loja oficial. Corre no primeiro comentário e "
            f"entra no link fixado no topo da bio!"
        )
    if len(legenda) < 25:
        legenda = (
            f"Achado real que vale cada centavo! Link direto no canal @achadosmagnum "
            f"(topo da bio e 1° comentário)! #achados #ofertas"
        )
    if len(comentario) < 20:
        comentario = (
            f"Quer garantir {titulo_curto} por esse preço? Clica na minha foto e entra no link azul "
            f"fixado no canal @achadosmagnum!"
        )

    return {
        "tela": tela,
        "fala": fala,
        "legenda": legenda,
        "comentario": comentario,
    }


# ==============================================================================
# ENVIO TELEGRAM UNIFICADO (LINKS DO CANAL EM TODAS AS POSTAGENS + 1 BOTÃO)
# ==============================================================================
def telegram_api(metodo: str, payload: dict) -> Optional[dict]:
    if not TELEGRAM_TOKEN:
        _status_runtime["ultimo_erro"] = "TELEGRAM_TOKEN vazio"
        log("[TELEGRAM] ERRO: TELEGRAM_TOKEN não configurado.")
        return None
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        resp = requests.post(url, json=payload, timeout=30)
        data = resp.json()
        if not data.get("ok"):
            _status_runtime["ultimo_erro"] = f"Telegram {metodo}: {data.get('description', data)}"
            log(f"[TELEGRAM] Erro {metodo}: {data}")
            return None
        return data
    except Exception as e:
        _status_runtime["ultimo_erro"] = f"Telegram exceção {metodo}: {e}"
        log(f"[TELEGRAM] Exceção em {metodo}: {e}")
        return None


def enviar_mensagem_comunidade_canal(periodo: str) -> bool:
    texto_puro = gerar_mensagem_comunidade(periodo)
    texto_html = (
        f"{html.escape(texto_puro)}\n\n"
        f"🔥 <i>Achados Magnum — Ofertas Verificadas</i>\n"
        f"{rodape_canais_html()}"
    )

    texto_share = (
        f"{texto_puro[:550]}\n\n"
        f"🔥 _Achados Magnum — Ofertas Verificadas_\n"
        f"{rodape_canais_texto()}"
    )
    url_hub = registrar_compartilhamento(
        "Indique o Achados Magnum",
        texto_share,
        CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL,
    )

    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "🚀 INDICAR CANAL (WHATS / INSTA / REDES)", "url": url_hub},
            ]
        ]
    }

    res_pub = telegram_api(
        "sendMessage",
        {
            "chat_id": CANAL_ID,
            "text": texto_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": reply_markup,
        },
    )
    if res_pub is not None and ADMIN_CHAT_ID:
        telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": f"📣 <b>COMUNIDADE ({periodo.upper()}) PUBLICADA</b>\n\n{texto_html}",
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
                "reply_markup": reply_markup,
            },
        )
    return res_pub is not None


def enviar_gatilho_pos_almoco(apenas_previa_admin: bool = False) -> bool:
    pack = gerar_gatilho_psicologia_pos_almoco()
    canal_txt = pack["canal"]
    amigo_txt = pack["amigo"]

    texto_canal_html = (
        f"{html.escape(canal_txt)}\n\n"
        f"🔥 <i>Achados Magnum — Ofertas de Lojas Oficiais</i>\n"
        f"{rodape_canais_html()}"
    )
    texto_para_amigo = f"{amigo_txt}\n\n{rodape_canais_texto()}\n🔥 _Achados Magnum_"
    url_hub_publico = registrar_compartilhamento(
        "Indique o Achados Magnum",
        texto_para_amigo,
        CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL,
    )

    texto_para_canal_zap = (
        f"{canal_txt}\n\n"
        f"🔥 _Achados Magnum — Ofertas de Lojas Oficiais_\n"
        f"{rodape_canais_texto()}"
    )
    url_hub_admin = registrar_compartilhamento(
        "Gatilho Pós-Almoço (Canal)",
        texto_para_canal_zap,
        CANAL_WHATSAPP_URL or CANAL_TELEGRAM_URL,
    )

    if apenas_previa_admin:
        if not ADMIN_CHAT_ID:
            return False
        res = telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": texto_canal_html,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
                "reply_markup": {
                    "inline_keyboard": [[{"text": "🚀 INDICAR CANAL (WHATS / INSTA / REDES)", "url": url_hub_admin}]]
                },
            },
        )
        return res is not None

    res_pub = telegram_api(
        "sendMessage",
        {
            "chat_id": CANAL_ID,
            "text": texto_canal_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": {
                "inline_keyboard": [[{"text": "🚀 INDICAR CANAL (WHATS / INSTA / REDES)", "url": url_hub_publico}]]
            },
        },
    )

    if ADMIN_CHAT_ID:
        telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": f"🧠 <b>GATILHO PÓS-ALMOÇO PUBLICADO NO CANAL</b>\n\n{texto_canal_html}",
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
                "reply_markup": {
                    "inline_keyboard": [[{"text": "🚀 INDICAR CANAL (WHATS / INSTA / REDES)", "url": url_hub_admin}]]
                },
            },
        )
    return res_pub is not None


def _montar_texto_whatsapp_oferta(produto: dict, gancho: str) -> str:
    preco_fmt = formatar_brl(produto["preco"])
    bloco_preco_zap = f"💰 *Por: {preco_fmt}*"
    if produto.get("preco_antigo") and produto.get("desconto"):
        antigo_fmt = formatar_brl(produto["preco_antigo"])
        bloco_preco_zap = (
            f"~De: {antigo_fmt}~\n"
            f"💰 *Por: {preco_fmt}* _(-{produto['desconto']}% OFF)_"
        )
    return (
        f"{produto['emoji']} *{produto['titulo'][:110]}*\n\n"
        f"{gancho[:180]}\n\n"
        f"{bloco_preco_zap}\n"
        f"🏪 Loja Oficial: {produto['loja']}\n\n"
        f"👉 {produto['link']}\n\n"
        f"🔥 _Achados Magnum — Oferta Verificada_\n"
        f"{rodape_canais_texto()}"
    )


def enviar_card_oferta(chat_id: str, produto: dict) -> bool:
    gancho = gerar_gancho_oferta(produto)
    titulo_esc = html.escape(produto["titulo"])
    gancho_esc = html.escape(gancho)
    loja_esc = html.escape(produto["loja"])
    link_esc = html.escape(produto["link"], quote=True)
    preco_fmt = formatar_brl(produto["preco"])

    bloco_preco_tg = f"💰 <b>Por: {preco_fmt}</b>"
    if produto.get("preco_antigo") and produto.get("desconto"):
        antigo_fmt = formatar_brl(produto["preco_antigo"])
        bloco_preco_tg = (
            f"<s>De: {antigo_fmt}</s>\n"
            f"💰 <b>Por: {preco_fmt}</b>  <i>(-{produto['desconto']}% OFF)</i>"
        )

    legenda = (
        f"{produto['emoji']} <b>{titulo_esc}</b>\n\n"
        f"{gancho_esc}\n\n"
        f"{bloco_preco_tg}\n"
        f"🏪 Loja Oficial: {loja_esc}\n\n"
        f"👉 <a href=\"{link_esc}\">GARANTIR OFERTA NA LOJA</a>\n\n"
        f"🔥 <i>Achados Magnum — Oferta Verificada</i>\n"
        f"{rodape_canais_html()}"
    )
    if len(legenda) > 1020:
        legenda = legenda[:1015] + "..."

    texto_share = _montar_texto_whatsapp_oferta(produto, gancho)
    url_hub = registrar_compartilhamento(
        produto["titulo"],
        texto_share,
        produto["link"],
        produto.get("imagem", ""),
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "🎁 COMPARTILHAR OFERTA (TODAS AS REDES)", "url": url_hub},
            ]
        ]
    }

    if produto.get("imagem", "").startswith("http"):
        res = telegram_api(
            "sendPhoto",
            {
                "chat_id": chat_id,
                "photo": produto["imagem"],
                "caption": legenda,
                "parse_mode": "HTML",
                "reply_markup": reply_markup,
            },
        )
        if res is not None:
            return True
        log("[TELEGRAM] sendPhoto falhou, tentando sendMessage com link.")

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": legenda,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


def enviar_radar_privado(termo_custom: str = "", manual: bool = False) -> bool:
    if not ADMIN_CHAT_ID:
        return False

    termo = termo_custom.strip() or random.choice(["parafusadeira", "air fryer", "fone bluetooth", "ferramentas", "smartwatch"])
    telegram_api(
        "sendMessage",
        {
            "chat_id": ADMIN_CHAT_ID,
            "text": f"📡 <b>RADAR PRIVADO MAGNUM</b> (termo: <i>{html.escape(termo)}</i>)\nToque em 🎁 COMPARTILHAR OFERTA no card que quiser jogar nas suas redes:",
            "parse_mode": "HTML",
        },
    )

    selecionados = []
    amz = raspar_url_amazon(f"https://www.amazon.com.br/s?k={quote(termo)}&s=exact-aware-popularity-rank", DIVISOES[4])
    if amz:
        selecionados.append(random.choice(amz[:4]))
    mg = raspar_magalu_ofertas(termo, permitir_render=manual)
    if mg:
        selecionados.append(random.choice(mg[:4]))
    ml = raspar_mercado_livre_ofertas(termo_custom)
    if ml:
        selecionados.append(random.choice(ml[:4]))

    enviados = 0
    for item in selecionados:
        if enviar_card_oferta(ADMIN_CHAT_ID, item):
            enviados += 1
            time.sleep(2)

    if enviados == 0:
        telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": "⚠️ Nenhum item passou nos filtros desta busca. Tente outro termo: ex. <code>/radar furadeira</code>",
                "parse_mode": "HTML",
            },
        )
    return enviados > 0


def enviar_pauta_video_admin(produto: dict) -> bool:
    if not ADMIN_CHAT_ID:
        return False

    pauta = gerar_pauta_video_15s_estruturada(produto)
    preco_fmt = formatar_brl(produto["preco"])
    link_esc = html.escape(produto["link"], quote=True)

    if produto["preco"] >= TICKET_CURVA_A:
        motivo = f"Curva A de alto apelo ({preco_fmt})"
    elif produto.get("desconto", 0) >= 15:
        motivo = f"Oferta com -{produto['desconto']}% OFF ({preco_fmt})"
    else:
        motivo = f"Achado em destaque ({preco_fmt})"

    msg = (
        f"🎬 <b>PAUTA COMPLETA PARA VÍDEO (15s)</b>\n"
        f"📌 Motivo: <b>{html.escape(motivo)}</b>\n"
        f"📦 {html.escape(produto['titulo'])}\n"
        f"🔗 <a href=\"{link_esc}\">Abrir oferta para gravar a tela</a>\n"
        f"<i>(Toque em qualquer bloco abaixo para copiar com 1 toque)</i>\n\n"
        f"📱 <b>TEXTO NA TELA (0–2s):</b>\n"
        f"<code>{html.escape(pauta['tela'])}</code>\n\n"
        f"🎙️ <b>FALA DE 15s (COM LEVE HUMOR):</b>\n"
        f"<code>{html.escape(pauta['fala'])}</code>\n\n"
        f"📝 <b>LEGENDA:</b>\n"
        f"<code>{html.escape(pauta['legenda'])}</code>\n\n"
        f"👇 <b>1° COMENTÁRIO FIXADO:</b>\n"
        f"<code>{html.escape(pauta['comentario'])}</code>\n\n"
        f"🔗 <b>LINK OFICIAL (1 TOQUE):</b>\n"
        f"<code>{html.escape(produto['link'])}</code>"
    )

    gancho_share = gerar_gancho_oferta(produto)
    texto_share = _montar_texto_whatsapp_oferta(produto, gancho_share)
    url_hub = registrar_compartilhamento(
        produto["titulo"],
        texto_share,
        produto["link"],
        produto.get("imagem", ""),
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "🎁 COMPARTILHAR OFERTA (TODAS AS REDES)", "url": url_hub},
            ]
        ]
    }

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": ADMIN_CHAT_ID,
            "text": msg,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


def escutar_comandos_admin():
    if not TELEGRAM_TOKEN or not ADMIN_CHAT_ID:
        log("[ADMIN-CMD] Polling não iniciado (falta TELEGRAM_TOKEN ou ADMIN_CHAT_ID).")
        return

    try:
        dw = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/deleteWebhook",
            params={"drop_pending_updates": "false"},
            timeout=10,
        ).json()
        log(f"[ADMIN-CMD] deleteWebhook: ok={dw.get('ok')}")
    except Exception as e:
        log(f"[ADMIN-CMD] Aviso deleteWebhook: {e}")

    offset = 0
    try:
        r0 = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates",
            params={"offset": -1, "timeout": 1},
            timeout=10,
        ).json()
        if r0.get("ok") and r0.get("result"):
            offset = r0["result"][-1]["update_id"] + 1
    except Exception as e:
        log(f"[ADMIN-CMD] Aviso offset inicial: {e}")

    while True:
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates"
            resp = requests.get(url, params={"offset": offset, "timeout": 25}, timeout=35)
            data = resp.json()
            if not data.get("ok"):
                _status_runtime["ultimo_erro"] = f"getUpdates: {data.get('description', data)}"
                log(f"[ADMIN-CMD] Erro getUpdates: {data}")
                time.sleep(10)
                continue

            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                chat_id = str(msg.get("chat", {}).get("id", ""))
                if chat_id != str(ADMIN_CHAT_ID):
                    continue
                texto_orig = (msg.get("text") or "").strip()
                texto = texto_orig.lower()

                if texto.startswith("/radar"):
                    termo = texto_orig[6:].strip()
                    threading.Thread(target=enviar_radar_privado, args=(termo, True), daemon=True).start()
                elif texto.startswith("/video"):
                    termo = texto_orig[6:].strip()
                    def _rodar_video(t=termo):
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": f"🎬 Montando pauta de vídeo 15s{f' ({html.escape(t)})' if t else ''}...",
                                "parse_mode": "HTML",
                            },
                        )
                        escolhido = None
                        if t:
                            amz = raspar_url_amazon(f"https://www.amazon.com.br/s?k={quote(t)}&s=exact-aware-popularity-rank", DIVISOES[4])
                            if amz:
                                escolhido = random.choice(amz[:3])
                            if not escolhido:
                                mg = raspar_magalu_ofertas(t, permitir_render=True)
                                if mg:
                                    escolhido = random.choice(mg[:3])
                            if not escolhido:
                                ml = raspar_mercado_livre_ofertas(t)
                                if ml:
                                    escolhido = random.choice(ml[:3])
                        else:
                            escolhido = garimpar_oferta_campea(priorizar_mecanico=False)

                        if escolhido:
                            enviar_pauta_video_admin(escolhido)
                        else:
                            telegram_api(
                                "sendMessage",
                                {
                                    "chat_id": ADMIN_CHAT_ID,
                                    "text": "⚠️ Não encontrei oferta elegível para gerar o vídeo agora. Tente ex.: <code>/video parafusadeira</code>",
                                    "parse_mode": "HTML",
                                },
                            )
                    threading.Thread(target=_rodar_video, daemon=True).start()
                elif texto.startswith("/gatilho"):
                    def _rodar_gatilho():
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": "🧠 Gerando prévia do gatilho pós-almoço...",
                                "parse_mode": "HTML",
                            },
                        )
                        enviar_gatilho_pos_almoco(apenas_previa_admin=True)
                    threading.Thread(target=_rodar_gatilho, daemon=True).start()
                elif texto.startswith("/ia"):
                    teste = chamar_gemini(
                        "Escreva 1 frase curta e persuasiva em pt-BR para testar o Achados Magnum.",
                        max_tokens=300,
                    )
                    if teste:
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": f"✅ <b>IA ONLINE ({BOT_VERSAO}):</b>\n{html.escape(teste)}",
                                "parse_mode": "HTML",
                            },
                        )
                    else:
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": f"❌ Falha no Gemini: {html.escape(_status_runtime.get('ultimo_erro', ''))}",
                                "parse_mode": "HTML",
                            },
                        )
                elif texto.startswith("/shopee"):
                    termo = texto_orig[7:].strip() or "parafusadeira"
                    def _rodar_shopee(t=termo):
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": f"🧡 Testando Shopee ({html.escape(t)})...", "parse_mode": "HTML"})
                        itens = raspar_shopee_privado(t)
                        if itens:
                            enviar_card_oferta(ADMIN_CHAT_ID, random.choice(itens[:3]))
                        else:
                            telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "⚠️ Shopee exigiu login no proxy. Só via Shopee Affiliate Open API."})
                    threading.Thread(target=_rodar_shopee, daemon=True).start()
                elif texto.startswith("/mecanico"):
                    def _rodar_mecanico():
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "🛠️ Garimpando Loja do Mecânico..."})
                        itens = raspar_loja_mecanico("parafusadeira", DIVISOES[2], usar_render=True)
                        if itens:
                            enviar_card_oferta(ADMIN_CHAT_ID, random.choice(itens[:3]))
                        else:
                            telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "⚠️ Loja do Mecânico bloqueada pelo Radware neste momento."})
                    threading.Thread(target=_rodar_mecanico, daemon=True).start()
                elif texto.startswith("/status") or texto.startswith("/ping"):
                    est = carregar_estado_dia()
                    agora = agora_brt().strftime("%d/%m %H:%M BRT")
                    alvo_almoco = formatar_minuto_dia(est.get("pos_almoco_minuto", POS_ALMOCO_MIN_INICIO))
                    telegram_api(
                        "sendMessage",
                        {
                            "chat_id": ADMIN_CHAT_ID,
                            "text": (
                                f"📊 <b>STATUS MAGNUM ({agora})</b>\n"
                                f"Versão: <code>{BOT_VERSAO}</code>\n"
                                f"Ofertas postadas hoje: {est.get('slots_oferta')}\n"
                                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                                f"Gatilho pós-almoço: {alvo_almoco} BRT (enviado={est.get('pos_almoco_enviado')})\n"
                                f"Pauta vídeo enviada: {est.get('pauta_video_enviada')}\n"
                                f"Radar privado enviado: {est.get('radar_privado_enviado')}\n"
                                f"Auto-ping: {html.escape(_status_runtime.get('ultimo_ping', ''))}\n"
                                f"Último ciclo: {html.escape(_status_runtime.get('ultimo_status', ''))}\n"
                                f"Último erro: {html.escape(_status_runtime.get('ultimo_erro', 'nenhum'))}\n"
                                f"Comandos: /video | /radar | /gatilho | /ia | /mecanico | /shopee | /status"
                            ),
                            "parse_mode": "HTML",
                        },
                    )
        except Exception as e:
            _status_runtime["ultimo_erro"] = f"CMD erro: {e}"
            log(f"[ADMIN-CMD] Erro: {e}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP HEALTH CHECK + HUB /compartilhar + AUTO-PING RENDER
# ==============================================================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/Health", "/health", "/compartilhar", "/share"):
            self.send_response(200)
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        rota = parsed.path
        if rota in ("/", "/Health", "/health"):
            est = carregar_estado_dia()
            agora = agora_brt().strftime("%d/%m/%Y %H:%M:%S BRT")
            alvo_almoco = formatar_minuto_dia(est.get("pos_almoco_minuto", POS_ALMOCO_MIN_INICIO))
            corpo = (
                f"Bot Magnum Online ({BOT_VERSAO})\n"
                f"BRT: {agora}\n"
                f"Boot: {_status_runtime.get('boot_brt')}\n"
                f"Ultimo ciclo: {_status_runtime.get('ultimo_ciclo_brt')} ({_status_runtime.get('ultimo_status')})\n"
                f"Auto-ping: {_status_runtime.get('ultimo_ping')}\n"
                f"Python: {sys.version.split()[0]}\n"
                f"Ofertas hoje: {est.get('slots_oferta')}\n"
                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                f"Gatilho pos-almoco: {alvo_almoco} BRT (enviado={est.get('pos_almoco_enviado')})\n"
                f"Radar privado hoje: {est.get('radar_privado_enviado')}\n"
                f"Ultimo erro: {_status_runtime.get('ultimo_erro')}\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(corpo.encode("utf-8"))
        elif rota in ("/compartilhar", "/share"):
            qs = parse_qs(parsed.query)
            share_id = (qs.get("id") or [""])[0].strip()
            payload = obter_compartilhamento(share_id)
            html_pagina = renderizar_pagina_compartilhar(payload)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(html_pagina.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def iniciar_servidor_http():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    log(f"[HTTP] Health e Hub /compartilhar ativos na porta {PORT}")
    server.serve_forever()


def auto_ping_render():
    url_health = f"{RENDER_URL}/Health"
    time.sleep(45)
    while True:
        agora = agora_brt()
        if HORA_INICIO_BRT <= agora.hour < HORA_SILENCIO_BRT:
            try:
                resp = requests.get(url_health, timeout=15)
                _status_runtime["ultimo_ping"] = f"{agora.strftime('%H:%M BRT')} ({resp.status_code})"
            except Exception as e:
                _status_runtime["ultimo_ping"] = f"{agora.strftime('%H:%M BRT')} (erro: {str(e)[:40]})"
        else:
            _status_runtime["ultimo_ping"] = f"{agora.strftime('%H:%M BRT')} (repouso noturno)"
        time.sleep(INTERVALO_AUTO_PING_SEG)


# ==============================================================================
# LOOP PRINCIPAL COM GRADE FIXA E SILÊNCIO NOTURNO (22h–06h59 BRT)
# ==============================================================================
def _pode_tentar(registro_tentativa: dict) -> bool:
    count = int(registro_tentativa.get("count", 0))
    ultimo_ts = float(registro_tentativa.get("ultimo_ts", 0))
    if count >= MAX_TENTATIVAS_SLOT:
        return False
    if ultimo_ts and (time.time() - ultimo_ts) < INTERVALO_RETENTATIVA_SEG:
        return False
    return True


def executar_ciclo() -> str:
    agora = agora_brt()
    hora = agora.hour
    minuto_atual = hora * 60 + agora.minute
    _status_runtime["ultimo_ciclo_brt"] = agora.strftime("%H:%M:%S BRT")

    if hora >= HORA_SILENCIO_BRT or hora < HORA_INICIO_BRT:
        return "silencio"

    with _lock_execucao:
        estado = carregar_estado_dia()

        if hora == HORA_RADAR_PRIVADO and not estado.get("radar_privado_enviado"):
            tent_radar = estado.get("radar_privado_tentativas", {"count": 0, "ultimo_ts": 0})
            if _pode_tentar(tent_radar):
                tent_radar["count"] = int(tent_radar.get("count", 0)) + 1
                tent_radar["ultimo_ts"] = time.time()
                estado["radar_privado_tentativas"] = tent_radar
                salvar_json(SLOTS_DIA_PATH, estado)
                log(f"[RADAR] Disparando Radar Privado (tentativa {tent_radar['count']}/{MAX_TENTATIVAS_SLOT})...")
                if enviar_radar_privado():
                    estado["radar_privado_enviado"] = True
                    salvar_json(SLOTS_DIA_PATH, estado)

        alvo_almoco = int(estado.get("pos_almoco_minuto", POS_ALMOCO_MIN_INICIO))
        if (
            not estado.get("pos_almoco_enviado")
            and hora in (13, 14)
            and minuto_atual >= alvo_almoco
        ):
            tent_almoco = estado.get("pos_almoco_tentativas", {"count": 0, "ultimo_ts": 0})
            if _pode_tentar(tent_almoco):
                tent_almoco["count"] = int(tent_almoco.get("count", 0)) + 1
                tent_almoco["ultimo_ts"] = time.time()
                estado["pos_almoco_tentativas"] = tent_almoco
                salvar_json(SLOTS_DIA_PATH, estado)
                log(f"[PSICOLOGIA] Disparando gatilho pós-almoço ({formatar_minuto_dia(alvo_almoco)} BRT)...")
                if enviar_gatilho_pos_almoco(apenas_previa_admin=False):
                    estado["pos_almoco_enviado"] = True
                    salvar_json(SLOTS_DIA_PATH, estado)

        if hora not in HORARIOS_POSTAGEM:
            return "aguardando_horario"

        if hora in HORARIOS_COMUNIDADE and hora not in estado["slots_comunidade"]:
            periodo = HORARIOS_COMUNIDADE[hora]
            log(f"[COMUNIDADE] Enviando mensagem '{periodo}' das {hora:02d}:00 BRT...")
            if enviar_mensagem_comunidade_canal(periodo):
                estado["slots_comunidade"].append(hora)
                salvar_json(SLOTS_DIA_PATH, estado)
                time.sleep(3)

        if hora not in estado["slots_oferta"]:
            chave_hora = str(hora)
            tent = estado["tentativas_oferta"].get(chave_hora, {"count": 0, "ultimo_ts": 0})
            if _pode_tentar(tent):
                tent["count"] = int(tent.get("count", 0)) + 1
                tent["ultimo_ts"] = time.time()
                estado["tentativas_oferta"][chave_hora] = tent
                salvar_json(SLOTS_DIA_PATH, estado)

                priorizar_mec = (hora == HORA_LOJA_MECANICO)
                log(f"[OFERTA] Garimpo {hora:02d}:00 BRT (tentativa {tent['count']}/{MAX_TENTATIVAS_SLOT}, mec={priorizar_mec})...")
                produto = garimpar_oferta_campea(priorizar_mecanico=priorizar_mec)
                if produto:
                    if enviar_card_oferta(CANAL_ID, produto):
                        registrar_no_historico(produto)
                        estado["slots_oferta"].append(hora)

                        if not estado.get("pauta_video_enviada"):
                            if enviar_pauta_video_admin(produto):
                                estado["pauta_video_enviada"] = True
                                log("[ADMIN] Pauta completa do vídeo de 15s enviada.")

                        salvar_json(SLOTS_DIA_PATH, estado)
                        log(f"[OFERTA] Publicada na grade {hora:02d}h ({produto['loja']}): {produto['titulo'][:55]}")
                    else:
                        log("[OFERTA] Falha no envio ao canal.")
                else:
                    _status_runtime["ultimo_erro"] = f"Sem produto elegivel as {hora:02d}h"
                    log(f"[OFERTA] Nenhum produto elegível encontrado para {hora:02d}h.")

        return "executado"


def main():
    _status_runtime["boot_brt"] = agora_brt().strftime("%d/%m %H:%M:%S BRT")
    est_inicial = carregar_estado_dia()
    alvo_inicial = formatar_minuto_dia(est_inicial.get("pos_almoco_minuto", POS_ALMOCO_MIN_INICIO))
    log("=========================================================")
    log(f"MAGNUM BOT ONLINE ({BOT_VERSAO}) | Python {sys.version.split()[0]} | Grade: 07h, 10h, 12h, 15h, 18h(Mec), 20h")
    log(f"Silencio Noturno: 22h-07h BRT | Radar: 09h | Gatilho Pos-Almoco hoje: {alvo_inicial} BRT")
    log(f"Chaves carregadas -> TG:{bool(TELEGRAM_TOKEN)} | SCRAPER:{bool(SCRAPER_API_KEY)} | GEMINI:{bool(GEMINI_API_KEY)}")
    log("=========================================================")

    threading.Thread(target=iniciar_servidor_http, daemon=True).start()
    threading.Thread(target=escutar_comandos_admin, daemon=True).start()
    threading.Thread(target=auto_ping_render, daemon=True).start()

    ultimo_log_silencio = None
    ultimo_pulso_ts = time.time()
    while True:
        try:
            status = executar_ciclo()
            _status_runtime["ultimo_status"] = status
            agora = agora_brt()
            hora_atual = agora.strftime("%Y-%m-%d %H")
            if status == "silencio" and ultimo_log_silencio != hora_atual:
                log(f"[SILENCIO] {agora.strftime('%H:%M BRT')} - Repouso noturno (22h-07h). Zero posts, zero creditos.")
                ultimo_log_silencio = hora_atual
            elif status != "silencio" and (time.time() - ultimo_pulso_ts) >= INTERVALO_PULSO_LOG_SEG:
                log(f"[PULSO] {agora.strftime('%H:%M BRT')} | {BOT_VERSAO} | status={status} | ping={_status_runtime.get('ultimo_ping')} | erro={_status_runtime.get('ultimo_erro')}")
                ultimo_pulso_ts = time.time()
        except Exception as e:
            _status_runtime["ultimo_erro"] = f"Loop erro: {e}"
            log(f"[LOOP] Erro inesperado: {e}")

        time.sleep(60)


if __name__ == "__main__":
    main()
