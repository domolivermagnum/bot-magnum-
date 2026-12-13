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
from urllib.parse import quote, urljoin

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


BOT_VERSAO = "2026-12-13-v7"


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
CANAL_WHATSAPP_URL = _env("CANAL_WHATSAPP_URL", "")

AMAZON_TAG = _env("AMAZON_TAG", "domoliver7-20")
LOJA_MECANICO_RAW = _env("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==")
MAGALU_LOJA = _env("MAGALU_LOJA", "magazinein_33035")
MELI_AFFILIATE = _env("MELI_AFFILIATE", "matt_word=adrianomotosdeoliveira&matt_tool=50876663")
SHOPEE_AFFILIATE_ID = _env("SHOPEE_AFFILIATE_ID", "18325650199")

PORT = int(_env("PORT", "10000") or "10000")
TICKET_MINIMO = float(_env("TICKET_MINIMO", "59.0") or "59.0")
TICKET_CURVA_A = float(_env("TICKET_CURVA_A", "280.0") or "280.0")
PISO_PRECO_INTERNO = 40.0

# Grade Pública (BRT): 07h, 10h, 12h, 15h, 18h (Loja do Mecânico), 20h
HORARIOS_POSTAGEM = [7, 10, 12, 15, 18, 20]
HORA_LOJA_MECANICO = 18
HORA_RADAR_PRIVADO = 9
HORARIOS_COMUNIDADE = {
    7: "manha",
    12: "tarde",
    20: "noite",
}
POS_ALMOCO_INICIO_MIN = 13 * 60 + 15  # 13:15 BRT
POS_ALMOCO_FIM_MIN = 14 * 60 + 35     # 14:35 BRT
HORA_INICIO_BRT = 7
HORA_SILENCIO_BRT = 22  # Silêncio total das 22:00 às 06:59 BRT

SLOTS_DIA_PATH = "/tmp/magnum_slots_dia.json"
HISTORICO_PATH = "/tmp/magnum_historico.json"
MAX_HISTORICO = 100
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
        "Boa tarde no almoço: agradecimento forte pela confiança no canal e pedido direto para mandar o canal no grupo da família para todo mundo pagar menos.",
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
        "🌤️ Boa tarde na pausa do almoço!\n\nPassando para agradecer quem acompanha o canal todos os dias. Dá uma força cara de pau: joga uma oferta boa de hoje no grupo da família ou do trabalho — alguém lá com certeza precisa pagar mais barato!",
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
        "Moeda Social + Altruísmo Prático (Jonah Berger STEPPS): faça o leitor se sentir o amigo esperto que salva alguém de pagar preço cheio. "
        "Peça para encaminhar o canal para APENAS 1 pessoa específica que vive comprando coisa cara."
    ),
    (
        "Identidade de Fundador / Clube Fechado (Early Adopters): valorize que quem está aqui agora faz parte dos primeiros fundadores que descobriram "
        "o garimpo antes da multidão — e pergunte quem é aquela 1 pessoa da família ou do trabalho que merece entrar nessa base também."
    ),
    (
        "Reciprocidade + Inimigo Comum (Cialdini): lembre com humildade que o canal trabalha de graça filtrando só loja oficial para ninguém cair "
        "em golpe ou anúncio falso, e peça um micro-favor de 5 segundos: mandar para 1 amigo."
    ),
    (
        "Micro-Compromisso Pós-Almoço (Efeito Ben Franklin / Sistema 1): mensagem levíssima de pausa pós-almoço, sem pressão. "
        "Diga que basta 1 clique no botão abaixo para salvar o bolso de 1 conhecido hoje."
    ),
    (
        "Curiosidade + Prova de Utilidade: lembre daquela sensação boa de pagar metade do preço em algo que a gente já ia comprar de qualquer jeito, "
        "e provoque o leitor a ser quem leva essa economia para alguém próximo."
    ),
    (
        "Transparência Cara de Pau do Bem: seja direto e simpático — aqui não existe robô cobrando assinatura; o combustível do canal é cada pessoa "
        "que entra e indica 1 amigo de confiança."
    ),
]

FALLBACKS_PSICOLOGIA_POS_ALMOCO = [
    "☕ Pausa rápida pós-almoço: sabe aquela pessoa da sua família ou do trabalho que sempre paga mais caro porque não teve tempo de pesquisar? Manda o Achados Magnum pra ela agora — você gasta 5 segundos e vira o amigo que salvou o bolso dela.",
    "🧠 Papo reto de quem tá na base desde o começo: quem descobre um canal de loja oficial antes de todo mundo sai na frente. Pensa em 1 pessoa de confiança e manda o link abaixo — ela vai te agradecer na próxima compra.",
    "🛡️ Todo dia a gente filtra de graça só loja oficial pra ninguém aqui cair em anúncio falso nem pagar preço cheio à toa. Quer devolver essa força em 5 segundos? Encaminha esse canal para 1 único amigo hoje.",
    "💡 Sabe aquela sensação boa de pagar muito menos no que você já ia comprar de qualquer jeito? Não guarda só pra você: toca no botão abaixo e manda pra 1 pessoa que odeia rasgar dinheiro.",
    "🤝 Aqui não tem mensalidade nem pegadinha: nosso combustível é boca a boca de verdade. Se o Achados Magnum já te mostrou alguma coisa útil essa semana, indica pra 1 colega no intervalo do almoço.",
    "⚡ Micro-missão de 5 segundos pós-almoço: você faz parte dos primeiros do canal! Manda esse achado pra 1 pessoa da sua lista que sempre pede dica de onde comprar seguro e barato.",
]

_boot_seed = int(time.time() // 1800)
_ciclo_contador = _boot_seed
_fonte_cursor = _boot_seed * 3
_lock_execucao = threading.Lock()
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
    if estado.get("data") != hoje:
        estado = {
            "data": hoje,
            "slots_oferta": [],
            "slots_comunidade": [],
            "tentativas_oferta": {},
            "radar_privado_tentativas": {"count": 0, "ultimo_ts": 0},
            "pauta_video_enviada": False,
            "radar_privado_enviado": False,
            "pos_almoco_minuto": random.randint(POS_ALMOCO_INICIO_MIN, POS_ALMOCO_FIM_MIN),
            "pos_almoco_enviado": False,
            "pos_almoco_tentativas": {"count": 0, "ultimo_ts": 0},
        }
        salvar_json(SLOTS_DIA_PATH, estado)
    estado.setdefault("tentativas_oferta", {})
    estado.setdefault("radar_privado_tentativas", {"count": 0, "ultimo_ts": 0})
    if "pos_almoco_minuto" not in estado:
        estado["pos_almoco_minuto"] = random.randint(POS_ALMOCO_INICIO_MIN, POS_ALMOCO_FIM_MIN)
        salvar_json(SLOTS_DIA_PATH, estado)
    estado.setdefault("pos_almoco_enviado", False)
    estado.setdefault("pos_almoco_tentativas", {"count": 0, "ultimo_ts": 0})
    return estado


def _formatar_minuto_dia(minuto_dia: int) -> str:
    return f"{minuto_dia // 60:02d}:{minuto_dia % 60:02d} BRT"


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
# COPYWRITING PERSUASIVO & PSICOLOGIA DE COMPARTILHAMENTO (GEMINI + FALLBACKS)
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


def gerar_mensagem_compartilhamento_psicologica() -> Tuple[str, str]:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "dia produtivo")
    idx_est = (hoje.timetuple().tm_yday + random.randint(0, 5)) % len(ESTRATEGIAS_PSICOLOGIA_COMPARTILHAMENTO)
    estrategia = ESTRATEGIAS_PSICOLOGIA_COMPARTILHAMENTO[idx_est]

    prompt = (
        "Você é especialista brasileiro em psicologia do compartilhamento e formação de pequenas comunidades fiéis (6 a 15 membros fundadores) "
        "no pós-almoço (13h15–14h35), quando a pessoa está no celular relaxando.\n"
        "Escreva uma mensagem CURTA, INÉDITA e altamente persuasiva (máximo 3 frases curtas) para o Canal 'Achados Magnum' que faça o membro "
        "sentir vontade REAL de compartilhar o canal com 1 pessoa próxima.\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. Use exatamente esta técnica psicológica: " + estrategia + "\n"
        "2. NÃO pareça carente nem pedinte desesperado, e NÃO peça 'meta de seguidores'.\n"
        "3. Foque em fazer quem compartilha parecer inteligente/prestativo (salvar o bolso de 1 amigo ou familiar).\n"
        "4. Refira-se ao Achados Magnum SEMPRE como 'canal' (NUNCA escreva 'grupo').\n"
        "5. NÃO cite 'Telegram' nem 'WhatsApp' nem hashtags.\n"
        "6. Responda em 2 linhas exatas:\n"
        "CANAL: (texto para postar no canal convidando a clicar nos botões abaixo)\n"
        "AMIGO: (texto curto e natural pronto para o membro enviar a 1 amigo apresentando o canal)\n"
        f"Contexto de hoje ({hoje.strftime('%d/%m')}): {clima}"
    )
    bruto = chamar_gemini(prompt, max_tokens=700)
    msg_canal = ""
    msg_amigo = ""

    if bruto:
        m_c = re.search(r"CANAL:\s*(.+?)(?=\n\s*AMIGO:|\Z)", bruto, re.S)
        m_a = re.search(r"AMIGO:\s*(.+)", bruto, re.S)
        if m_c:
            msg_canal = " ".join(m_c.group(1).replace("**", "").replace("*", "").strip().split())
        if m_a:
            msg_amigo = " ".join(m_a.group(1).replace("**", "").replace("*", "").strip().split())

    if len(msg_canal) < 40:
        msg_canal = FALLBACKS_PSICOLOGIA_POS_ALMOCO[idx_est % len(FALLBACKS_PSICOLOGIA_POS_ALMOCO)]

    if len(msg_amigo) < 30:
        msg_amigo = (
            "Olha esse canal que eu acompanho todo dia: só oferta filtrada de loja oficial "
            "(Amazon, Magalu, Mercado Livre) pra não pagar preço cheio à toa."
        )

    return msg_canal[:360], msg_amigo[:260]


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
# ENVIO TELEGRAM UNIFICADO (CANAL & PRIVADO + BOTÃO WHATSAPP COMPLETO)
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
    texto_html = html.escape(texto_puro) + "\n\n<i>🔥 Achados Magnum — Ofertas Verificadas</i>"

    texto_share_zap = f"{texto_puro[:550]}\n\n🔥 _Achados Magnum — Ofertas Verificadas_"
    texto_share_tg = texto_puro[:450]

    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share_zap, safe='')}"},
                {"text": "✈️ INDICAR NO TELEGRAM", "url": f"https://t.me/share/url?url={quote(CANAL_TELEGRAM_URL, safe='')}&text={quote(texto_share_tg, safe='')}"},
            ]
        ]
    }

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": CANAL_ID,
            "text": texto_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


def enviar_gatilho_compartilhamento(chat_id: str = "") -> bool:
    destino = chat_id or CANAL_ID
    msg_canal, msg_amigo = gerar_mensagem_compartilhamento_psicologica()

    texto_html = (
        f"{html.escape(msg_canal)}\n\n"
        f"<i>🔥 Achados Magnum — Ofertas de Lojas Oficiais</i>"
    )

    links_convite = f"👉 Telegram: {CANAL_TELEGRAM_URL}"
    if CANAL_WHATSAPP_URL:
        links_convite += f"\n👉 WhatsApp: {CANAL_WHATSAPP_URL}"

    texto_share_zap = (
        f"{msg_amigo}\n\n"
        f"{links_convite}\n\n"
        f"🔥 _Achados Magnum — Ofertas Verificadas_"
    )
    texto_share_tg = msg_amigo[:300]

    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share_zap, safe='')}"},
                {"text": "✈️ INDICAR NO TELEGRAM", "url": f"https://t.me/share/url?url={quote(CANAL_TELEGRAM_URL, safe='')}&text={quote(texto_share_tg, safe='')}"},
            ]
        ]
    }

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": destino,
            "text": texto_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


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
        f"🔥 _Achados Magnum — Oferta Verificada_"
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
        f"🔥 <i>Achados Magnum — Oferta Verificada</i>"
    )
    if len(legenda) > 1020:
        legenda = legenda[:1015] + "..."

    texto_share_zap = _montar_texto_whatsapp_oferta(produto, gancho)
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share_zap, safe='')}"},
                {"text": "✈️ ENVIAR TELEGRAM", "url": f"https://t.me/share/url?url={quote(produto['link'], safe='')}&text={quote(produto['titulo'][:120], safe='')}"},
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
            "text": f"📡 <b>RADAR PRIVADO MAGNUM</b> (termo: <i>{html.escape(termo)}</i>)\nToque em 📲 ENVIAR WHATSAPP no card que quiser publicar no Canal:",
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

    gancho_zap = gerar_gancho_oferta(produto)
    texto_share_zap = _montar_texto_whatsapp_oferta(produto, gancho_zap)
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share_zap, safe='')}"},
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
                elif texto.startswith("/gatilho"):
                    def _rodar_gatilho():
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "🧠 Gerando prévia do gatilho pós-almoço..."})
                        enviar_gatilho_compartilhamento(ADMIN_CHAT_ID)
                    threading.Thread(target=_rodar_gatilho, daemon=True).start()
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
                    alvo_pa = _formatar_minuto_dia(int(est.get("pos_almoco_minuto", POS_ALMOCO_INICIO_MIN)))
                    status_pa = "enviado" if est.get("pos_almoco_enviado") else "pendente"
                    telegram_api(
                        "sendMessage",
                        {
                            "chat_id": ADMIN_CHAT_ID,
                            "text": (
                                f"📊 <b>STATUS MAGNUM ({agora})</b>\n"
                                f"Versão: <code>{BOT_VERSAO}</code>\n"
                                f"Ofertas postadas hoje: {est.get('slots_oferta')}\n"
                                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                                f"Gatilho pós-almoço: {alvo_pa} ({status_pa})\n"
                                f"Pauta vídeo enviada: {est.get('pauta_video_enviada')}\n"
                                f"Radar privado enviado: {est.get('radar_privado_enviado')}\n"
                                f"Auto-ping: {html.escape(_status_runtime.get('ultimo_ping', ''))}\n"
                                f"Último ciclo: {html.escape(_status_runtime.get('ultimo_status', ''))}\n"
                                f"Último erro: {html.escape(_status_runtime.get('ultimo_erro', 'nenhum'))}\n"
                                f"Comandos: /video [produto] | /radar [produto] | /gatilho | /ia | /mecanico | /shopee | /status"
                            ),
                            "parse_mode": "HTML",
                        },
                    )
        except Exception as e:
            _status_runtime["ultimo_erro"] = f"CMD erro: {e}"
            log(f"[ADMIN-CMD] Erro: {e}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP HEALTH CHECK + AUTO-PING PARA MANTER RENDER ACORDADO (07h–22h)
# ==============================================================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if self.path in ("/", "/Health", "/health"):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path in ("/", "/Health", "/health"):
            est = carregar_estado_dia()
            agora = agora_brt().strftime("%d/%m/%Y %H:%M:%S BRT")
            alvo_pa = _formatar_minuto_dia(int(est.get("pos_almoco_minuto", POS_ALMOCO_INICIO_MIN)))
            corpo = (
                f"Bot Magnum Online ({BOT_VERSAO})\n"
                f"BRT: {agora}\n"
                f"Boot: {_status_runtime.get('boot_brt')}\n"
                f"Ultimo ciclo: {_status_runtime.get('ultimo_ciclo_brt')} ({_status_runtime.get('ultimo_status')})\n"
                f"Auto-ping: {_status_runtime.get('ultimo_ping')}\n"
                f"Python: {sys.version.split()[0]}\n"
                f"Ofertas hoje: {est.get('slots_oferta')}\n"
                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                f"Pos-almoco hoje: {alvo_pa} (enviado={est.get('pos_almoco_enviado')})\n"
                f"Radar privado hoje: {est.get('radar_privado_enviado')}\n"
                f"Ultimo erro: {_status_runtime.get('ultimo_erro')}\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(corpo.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def iniciar_servidor_http():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    log(f"[HTTP] Health server ativo na porta {PORT}")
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

        minuto_atual = agora.hour * 60 + agora.minute
        minuto_alvo = int(estado.get("pos_almoco_minuto", POS_ALMOCO_INICIO_MIN))
        if hora in (13, 14) and not estado.get("pos_almoco_enviado") and minuto_atual >= minuto_alvo:
            tent_pa = estado.get("pos_almoco_tentativas", {"count": 0, "ultimo_ts": 0})
            if _pode_tentar(tent_pa):
                tent_pa["count"] = int(tent_pa.get("count", 0)) + 1
                tent_pa["ultimo_ts"] = time.time()
                estado["pos_almoco_tentativas"] = tent_pa
                salvar_json(SLOTS_DIA_PATH, estado)
                log(f"[PSICOLOGIA] Disparando gatilho pós-almoço (alvo={_formatar_minuto_dia(minuto_alvo)})...")
                if enviar_gatilho_compartilhamento(CANAL_ID):
                    estado["pos_almoco_enviado"] = True
                    salvar_json(SLOTS_DIA_PATH, estado)
                    log("[PSICOLOGIA] Gatilho pós-almoço publicado no Canal.")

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
    log("=========================================================")
    log(f"MAGNUM BOT ONLINE ({BOT_VERSAO}) | Python {sys.version.split()[0]} | Grade: 07h, 10h, 12h, 15h, 18h(Mec), 20h")
    log(f"Silencio Noturno: 22h-07h BRT | Radar Privado: 09h BRT | Ticket Min: R$ {TICKET_MINIMO:.2f}")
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
