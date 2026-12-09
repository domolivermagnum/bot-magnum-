import asyncio
import html
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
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
CANAL_LINK = os.getenv("CANAL_LINK", "https://t.me/achadosmagnum").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "1602279196").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY", "").strip()
PROXY_URL = os.getenv("PROXY_URL", "").strip() or None

# R$ 59 libera campeões de giro rápido (creatina, fone, jogo de chaves, aparador) sem lixo barato
TICKET_MINIMO = float(os.getenv("TICKET_MINIMO", "59.0"))
TICKET_CURVA_A = float(os.getenv("TICKET_CURVA_A", "280.0"))

# Ritmo inteligente (Horário de Brasília UTC-3)
BRT_TZ = timezone(timedelta(hours=-3))
INTERVALO_DIA_MIN = int(os.getenv("INTERVALO_DIA_MIN", "30"))
INTERVALO_MADRUGADA_MIN = int(os.getenv("INTERVALO_MADRUGADA_MIN", "90"))
MAX_POSTS_DIA = int(os.getenv("MAX_POSTS_DIA", "2"))
MAX_POSTS_MADRUGADA = int(os.getenv("MAX_POSTS_MADRUGADA", "1"))
PAUSA_ENTRE_POSTS_SEG = int(os.getenv("PAUSA_ENTRE_POSTS_SEG", "65"))
ALERTA_ADMIN_COOLDOWN_SEG = int(os.getenv("ALERTA_ADMIN_COOLDOWN_SEG", "14400"))  # 4 horas
CACHE_TTL_SEGUNDOS = int(os.getenv("CACHE_TTL_SEGUNDOS", "10800"))             # 3 horas vitrine válida
CACHE_VAZIO_TTL_SEGUNDOS = int(os.getenv("CACHE_VAZIO_TTL_SEGUNDOS", "21600")) # 6 horas se sem itens válidos
MAX_CHAMADAS_SCRAPER_CICLO = int(os.getenv("MAX_CHAMADAS_SCRAPER_CICLO", "2"))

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

SHOPEE_AFFILIATE_ID = (
    os.getenv("SHOPEE_AFFILIATE_ID", "").strip()
    or os.getenv("SHOPEE_APPEE_APP_ID", "").strip()
    or "18325650199"
)

HISTORICO_PATH = Path("/tmp/magnum_enviados.json")
CONVITE_DIA_PATH = Path("/tmp/magnum_convite_dia.json")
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
    "nivel laser",
    "multimetro",
]

# Intercala Loja do Mecânico e buscas/bestsellers da Amazon na divisão de Ferramentas & Auto
_FONTES_FERRAMENTAS = []
_amz_ferr = [
    "https://www.amazon.com.br/s?k=parafusadeira+furadeira+bosch+makita+dewalt&s=exact-aware-popularity-rank",
    "https://www.amazon.com.br/s?k=jogo+ferramentas+chave+catraca+soquete&s=exact-aware-popularity-rank",
    "https://www.amazon.com.br/s?k=lavadora+alta+pressao+wap+karcher&s=exact-aware-popularity-rank",
    "https://www.amazon.com.br/s?k=aspirador+portatil+carro+calibrador+pneu&s=exact-aware-popularity-rank",
    "https://www.amazon.com.br/gp/bestsellers/hi",
    "https://www.amazon.com.br/gp/bestsellers/automotive",
    "https://www.amazon.com.br/gp/bestsellers/hi?pg=2",
]
for _i, _termo in enumerate(TERMOS_MECANICO):
    _FONTES_FERRAMENTAS.append(("mecanico", _termo))
    _FONTES_FERRAMENTAS.append(("amazon", _amz_ferr[_i % len(_amz_ferr)]))

DIVISOES = [
    {
        "id": "ferramentas",
        "nome": "DIVISÃO FERRAMENTAS & CARRO",
        "icone": "🔧",
        "hashtag": "#Ferramentas",
        "cta_compartilhar": "Conhece alguém que vive pedindo ferramenta emprestada? Encaminha pra ele",
        "foco_curadoria": "ferramentas elétricas, jogos de chaves, lavadora de alta pressão, solda, compressores e acessórios automotivos",
        "fontes": _FONTES_FERRAMENTAS,
    },
    {
        "id": "eletro",
        "nome": "DIVISÃO ELETRO & COZINHA",
        "icone": "🍳",
        "hashtag": "#Eletrodomesticos",
        "cta_compartilhar": "Lembrou de quem tá montando cozinha ou precisando trocar eletro? Encaminha",
        "foco_curadoria": "air fryer, jogo de panelas Tramontina, cafeteira, ventilador, liquidificador, aspirador e garrafa térmica",
        "fontes": [
            ("amazon", "https://www.amazon.com.br/s?k=air+fryer+mondial+arno+philips&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=jogo+panelas+tramontina+brinox&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/kitchen"),
            ("amazon", "https://www.amazon.com.br/s?k=cafeteira+eletrica+nespresso+dolce+gusto&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=ventilador+liquidificador+mondial+arno&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/appliances"),
            ("amazon", "https://www.amazon.com.br/s?k=aspirador+po+vertical+robo+wap&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=garrafa+termica+stanley+termolar+panela+pressao&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/kitchen?pg=2"),
        ],
    },
    {
        "id": "beleza",
        "nome": "DIVISÃO CUIDADOS & BELEZA",
        "icone": "✨",
        "hashtag": "#CuidadosPessoais",
        "cta_compartilhar": "Manda pra quem tava esperando esse item baixar pra comprar",
        "foco_curadoria": "aparadores de barba, máquinas de cabelo, secadores, perfumes, cuidados pessoais e recompra de alta saída",
        "fontes": [
            ("amazon", "https://www.amazon.com.br/s?k=barbeador+aparador+pelos+philips+oneblade&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/hpc"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/beauty/16754347011"),
            ("amazon", "https://www.amazon.com.br/s?k=secador+cabelo+escova+secadora+taiff+mondial&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=perfume+masculino+feminino+importado+original&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/beauty/16754346011"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/hpc?pg=2"),
        ],
    },
    {
        "id": "tech",
        "nome": "DIVISÃO TECH & CELULAR",
        "icone": "💻",
        "hashtag": "#Tech",
        "cta_compartilhar": "Manda pro amigo que tá pesquisando eletrônico ou celular hoje",
        "foco_curadoria": "fones bluetooth, caixa de som JBL, smartwatch, câmera Wi-Fi, power bank, Alexa, SSDs e periféricos",
        "fontes": [
            ("amazon", "https://www.amazon.com.br/s?k=fone+bluetooth+jbl+qcy+anker&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=caixa+som+bluetooth+jbl+smartwatch+xiaomi&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/electronics"),
            ("amazon", "https://www.amazon.com.br/s?k=camera+seguranca+wifi+intelbras+tplink&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=power+bank+carregador+turbo+anker+baseus&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/computers"),
            ("amazon", "https://www.amazon.com.br/s?k=lampada+tomada+inteligente+alexa+echo&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=ssd+mouse+teclado+sem+fio+logitech&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/electronics?pg=2"),
        ],
    },
    {
        "id": "casa",
        "nome": "DIVISÃO CASA, ESPORTE & PET",
        "icone": "🏠",
        "hashtag": "#Casa",
        "cta_compartilhar": "Encaminha pro grupo da família ou da academia antes que o preço volte",
        "foco_curadoria": "creatina e whey de marca, cama mesa e banho, organização, mop giratório, mochilas e itens pet",
        "fontes": [
            ("amazon", "https://www.amazon.com.br/s?k=creatina+whey+protein+max+titanium+integralmedica&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/s?k=jogo+lencol+casal+travesseiro+nasa+toalha+banho&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/sports"),
            ("amazon", "https://www.amazon.com.br/s?k=mop+giratorio+kit+potes+hermeticos+organizadores&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/home"),
            ("amazon", "https://www.amazon.com.br/s?k=mochila+impermeavel+notebook+garrafa+esportiva&s=exact-aware-popularity-rank"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/pet-supplies"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/furniture"),
            ("amazon", "https://www.amazon.com.br/gp/bestsellers/sports?pg=2"),
        ],
    },
]

ANGULOS_COPY = [
    "Ative desejo pela força e robustez: mostre como esse item resolve trabalho pesado ou uso intenso sem deixar na mão.",
    "Ative economia inteligente: compare o valor à vista com o gasto de depender de terceiros ou comprar item fraco duas vezes.",
    "Ative sensação de oportunidade rara: preço forte numa peça de alta saída antes que o estoque gire e volte ao valor cheio.",
    "Ative status e prazer no uso diário: item que entrega padrão superior para casa, rotina ou presente que impressiona na hora.",
    "Ative ganho de tempo imediato: mostra como resolve em minutos o que antes tomava esforço e paciência no dia a dia.",
]

TEMAS_COMUNIDADE_POR_PERIODO = {
    "manha": [
        (
            "☀️ BOM DIA, GRUPO SELETO",
            "Agradeça sinceramente a quem começa o dia acompanhando o Achados Magnum. Valorize a decisão prática de pesquisar preço real antes de sair comprando — e convide a avisar aquele amigo que vai fazer compra hoje.",
            "Bom dia pra você que não aceita rasgar dinheiro na primeira vitrine. Obrigado por fazer parte deste espaço logo cedo — o nosso garimpo só ganha força porque gente prática como você acompanha todo dia. Se souber de alguém prestes a comprar ferramenta, item de casa ou presente hoje, passa o canal antes que ele pague caro.",
        ),
        (
            "☕ ANTES DE PASSAR O CARTÃO",
            "Agradecimento breve de manhã mostrando como o canal protege o bolso de quem está aqui desde cedo. Provoque lembrar de 1 familiar ou colega de trabalho que sempre reclama que paga caro.",
            "Um agradecimento rápido a quem já está por aqui nesta manhã: estar num canal limpo, sem spam e com filtro real de loja oficial coloca você um passo à frente da maioria. Lembra daquele colega ou familiar que vive reclamando de preço alto? Manda o Achados Magnum pra ele hoje e ajuda quem você respeita a economizar junto.",
        ),
        (
            "🔎 RADAR DA MANHÃ LIGADO",
            "Destaque o valor da comunidade que cresce sem anúncios falsos. Faça o leitor sentir orgulho de estar dentro e vontade de trazer pessoas de confiança.",
            "Enquanto muita gente acorda sendo bombardeada por propaganda enganosa, você já recebe direto aqui o que realmente caiu de preço. Obrigado pela confiança no projeto! Se você sente que esse filtro te ajuda no dia a dia, traz mais alguém de confiança pro canal — quanto maior o grupo, mais forte fica o nosso radar.",
        ),
    ],
    "tarde": [
        (
            "🌤️ PAUSA DA TARDE · ENTRE NÓS",
            "Agradeça a parceria no meio do dia e contraste quem compra com cabeça contra quem cai em desconto maquiado. Convide a compartilhar no grupo da firma ou com um amigo próximo.",
            "No meio da correria da tarde, vale um obrigado sincero a quem confia no nosso filtro aqui dentro. Loja adora maquiar preço antes de anunciar promoção — aqui você vê só o valor real direto na fonte. Tem sempre alguém no grupo do trabalho precisando de um achado honesto hoje: encaminha o canal pra ele.",
        ),
        (
            "🎯 O PRAZER DE ACHAR PRIMEIRO",
            "Fale sobre como é bom ser a pessoa do grupo que sempre manda uma oferta real antes dos outros. Agradeça a presença e incentive encaminhar o canal para quem valoriza compra inteligente.",
            "Sabe aquela moral boa de mandar uma oferta real no grupo e todo mundo perguntar onde você achou? É isso que a gente constrói junto aqui todos os dias. Obrigado por estar com a gente! Não guarda esse atalho só pra você — divide o Achados Magnum com quem merece parar de pagar preço cheio.",
        ),
        (
            "🔧 QUEM TÁ DENTRO SABE",
            "Agradeça pela confiança no trabalho diário de garimpo (ferramentas, casa, tech, cuidados) e mostre que indicar o canal é entregar utilidade real, não propaganda chata.",
            "Obrigado por caminhar com o Achados Magnum no dia a dia. Aqui não tem enrolação, mensalidade nem tralha inútil — só entra oportunidade real de loja oficial. Quando você indica este canal pra um amigo ou irmão, você não manda propaganda: você entrega vantagem real pro bolso dele.",
        ),
    ],
    "noite": [
        (
            "🏛️ FECHAMENTO DA NOITE · OBRIGADO",
            "Agradecimento noturno direto e estoico por mais um dia de canal crescendo no boca a boca. Provoque a pessoa a enviar o canal pro grupo da família antes de dormir.",
            "Mais um dia fechado com garimpo limpo — e nosso obrigado a você que acompanha e fortalece o Achados Magnum. Dinheiro suado merece respeito. Antes de desligar o celular hoje, pensa no grupo da família ou em 1 amigo que vive pagando caro sem precisar e encaminha o canal pra ele.",
        ),
        (
            "🌙 ENTRE QUEM VALORIZA O PRÓPRIO BOLSO",
            "Valorize quem chegou até aqui como membro de um círculo consciente. Reforce que o canal cresce pela ajuda mútua de quem indica pessoas sérias.",
            "Obrigado por fazer parte dessa mesa de gente prática que prefere pensar antes de comprar. Aqui a gente não empurra nada — só mostra onde o preço realmente caiu. O canal só chega mais longe quando quem confia passa pra frente: indica pra 1 ou 2 pessoas da sua confiança hoje à noite.",
        ),
        (
            "⚡ FORÇA DE GRUPO",
            "Agradeça de coração pelo apoio e pelas indicações. Mostre com naturalidade que quanto mais gente entra no canal, mais longe o projeto vai com custo zero para todos.",
            "Valeu demais a você que lê, compara e indica o Achados Magnum pros amigos. É essa troca simples que mantém o canal vivo, gratuito e sem spam todo santo dia. Se hoje algum achado te chamou atenção, compartilha o canal com quem você gostaria de ver economizando amanhã.",
        ),
    ],
}

BeautifulSoup = None
genai = None
Bot = None
InlineKeyboardButton = None
InlineKeyboardMarkup = None

# Seed baseada no relógio impede o robô de recomeçar do índice 0 após cada deploy no Render
_boot_seed = int(time.time() // 1800)
_ciclo_contador = _boot_seed
_ciclo_lock = asyncio.Lock()
_fonte_cursor: dict[str, int] = {}
_cache_vitrine: dict[str, tuple[float, list[dict], int]] = {}
_ultimo_alerta_admin_ts: float = 0.0
_periodos_convite_enviados: set[str] = set()


# ==============================================================================
# UTILITÁRIOS DE TEXTO, PREÇO, DESCONTO REAL, URL E PERSISTÊNCIA
# ==============================================================================
def carregar_dependencias():
    global BeautifulSoup, genai, Bot, InlineKeyboardButton, InlineKeyboardMarkup
    if BeautifulSoup is None:
        from bs4 import BeautifulSoup as _BS4
        from google import genai as _genai
        from telegram import Bot as _Bot
        from telegram import InlineKeyboardButton as _InlineKeyboardButton
        from telegram import InlineKeyboardMarkup as _InlineKeyboardMarkup

        BeautifulSoup = _BS4
        genai = _genai
        Bot = _Bot
        InlineKeyboardButton = _InlineKeyboardButton
        InlineKeyboardMarkup = _InlineKeyboardMarkup
        logger.info("Dependências (Gemini, Telegram, BS4) carregadas com sucesso.")


def obter_config_turno() -> tuple[int, int, str]:
    hora_brt = datetime.now(BRT_TZ).hour
    if 7 <= hora_brt <= 23:
        return INTERVALO_DIA_MIN, MAX_POSTS_DIA, f"DIA ({hora_brt:02d}h BRT)"
    return INTERVALO_MADRUGADA_MIN, MAX_POSTS_MADRUGADA, f"MADRUGADA ({hora_brt:02d}h BRT)"


def obter_periodo_comunidade(agora_brt: datetime) -> str | None:
    h = agora_brt.hour
    if 8 <= h <= 11:
        return "manha"
    if 13 <= h <= 17:
        return "tarde"
    if 19 <= h <= 22:
        return "noite"
    return None


def carregar_historico() -> dict:
    if HISTORICO_PATH.exists():
        try:
            data = json.loads(HISTORICO_PATH.read_text(encoding="utf-8"))
            return {
                "urls": list(data.get("urls", []))[-2000:],
                "titulos": list(data.get("titulos", []))[-2000:],
            }
        except Exception:
            pass
    return {"urls": [], "titulos": []}


def salvar_historico(hist: dict):
    try:
        payload = {
            "urls": hist["urls"][-2000:],
            "titulos": hist["titulos"][-2000:],
        }
        HISTORICO_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except Exception as exc:
        logger.warning(f"Falha ao salvar histórico: {exc}")


def ja_enviou_periodo_hoje(chave_periodo: str) -> bool:
    if chave_periodo in _periodos_convite_enviados:
        return True
    if CONVITE_DIA_PATH.exists():
        try:
            data = json.loads(CONVITE_DIA_PATH.read_text(encoding="utf-8"))
            chaves = set(data.get("chaves", []))
            _periodos_convite_enviados.update(chaves)
            return chave_periodo in chaves
        except Exception:
            pass
    return False


def registrar_periodo_hoje(chave_periodo: str):
    _periodos_convite_enviados.add(chave_periodo)
    try:
        chaves = sorted(_periodos_convite_enviados)[-30:]
        CONVITE_DIA_PATH.write_text(json.dumps({"chaves": chaves}), encoding="utf-8")
    except Exception as exc:
        logger.warning(f"Falha ao salvar registro de período: {exc}")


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


def limpar_nome_falado(titulo: str, max_palavras: int = 3) -> str:
    """Remove especificações técnicas (watts, voltagem, polegadas, códigos) para soar natural na fala."""
    t = limpar_titulo_produto(titulo)
    t = re.sub(r"\b\d+(?:[.,/]\d+)*\s*(?:pol|w|v|ml|l|g|kg|rpm|bar|psi|mm|cm|m|mah|gb|tb|hz)\b", " ", t, flags=re.IGNORECASE)
    t = re.sub(r"\b(?:110v|127v|220v|bivolt|edp|edt|pro|max|plus)\b", " ", t, flags=re.IGNORECASE)
    palavras = [p for p in re.split(r"[\s\-–/|,]+", t) if len(p) >= 2 and not p.isdigit()]
    limpas = []
    for p in palavras:
        if re.match(r"^[A-Z]{2,}\d+$", p) or re.match(r"^\d+[A-Z]+$", p):
            continue
        limpas.append(p)
        if len(limpas) >= max_palavras:
            break
    return " ".join(limpas) if limpas else " ".join(limpar_titulo_produto(titulo).split()[:3])


def normalizar_titulo_chave(titulo: str) -> str:
    """Padroniza o nome removendo voltagem e cores para evitar irmãos gêmeos (110V x 220V)."""
    t = limpar_titulo_produto(titulo).lower()
    t = re.sub(r"\b(?:110v|127v|220v|bivolt|110/220v|127/220v)\b", " ", t)
    t = re.sub(
        r"\b(?:preto|preta|branco|branca|azul|vermelho|vermelha|cinza|prata|inox|amarelo|amarela|verde|rosa|dourado|laranja)\b",
        " ",
        t,
    )
    limpo = re.sub(r"[^a-z0-9]", "", t)
    return limpo[:50]


def normalizar_url_canonica(url: str) -> str:
    p = urlparse(url)
    return urlunparse((p.scheme or "https", p.netloc.lower(), p.path.rstrip("/"), "", "", ""))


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
            if v >= 40.0:
                valores.append(v)
        except ValueError:
            continue
    if not valores:
        return None
    return min(valores)


def extrair_precos_e_desconto(
    texto: str,
    preco_riscado_html: float | None = None,
    preco_forcado: float | None = None,
) -> tuple[float | None, float | None, int]:
    """Extrai preço atual à vista, preço antigo real (se houver) e % de desconto verificado."""
    limpo = re.sub(
        r"\b\d{1,2}\s*x\s*(?:de\s*)?R\$\s*[\d\.]+,\d{2}(?:\s*(?:s/|sem|com)?\s*juros)?",
        " ",
        texto or "",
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
            if v >= 40.0:
                valores.append(v)
        except ValueError:
            continue

    preco_atual = preco_forcado or (min(valores) if valores else None)
    if not preco_atual:
        return None, None, 0

    preco_antigo = None
    if preco_riscado_html and 1.10 <= (preco_riscado_html / preco_atual) <= 2.50:
        preco_antigo = preco_riscado_html
    else:
        m_de = re.search(r"\bDe:?\s*R\$\s*([\d]{1,3}(?:\.[\d]{3})*,[\d]{2}|[\d]+,[\d]{2})", limpo, flags=re.IGNORECASE)
        if m_de:
            try:
                v_de = float(m_de.group(1).replace(".", "").replace(",", "."))
                if 1.10 <= (v_de / preco_atual) <= 2.50:
                    preco_antigo = v_de
            except ValueError:
                pass
        if not preco_antigo and len(valores) >= 2:
            maior = max(valores)
            if 1.12 <= (maior / preco_atual) <= 2.20:
                preco_antigo = maior

    desconto_pct = 0
    if preco_antigo and preco_antigo > preco_atual:
        desconto_pct = round((1.0 - (preco_atual / preco_antigo)) * 100)
    else:
        m_pct = re.search(r"\b(\d{1,2})\s*%\s*(?:off|de\s*desconto|desc)\b", texto or "", flags=re.IGNORECASE)
        if m_pct:
            pct_val = int(m_pct.group(1))
            if 10 <= pct_val <= 65:
                desconto_pct = pct_val

    return preco_atual, preco_antigo, desconto_pct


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
# SCRAPERS POR FONTE UNITÁRIA + CACHE INTELIGENTE
# ==============================================================================
async def raspar_termo_mecanico(session: ClientSession, termo: str) -> tuple[list[dict], bool]:
    ofertas = []
    url = f"https://www.lojadomecanico.com.br/busca?q={quote_plus(termo)}"

    status, html_text = await fetch_html(session, url, usar_scraperapi=bool(SCRAPER_API_KEY))
    if status != 200 or not html_text:
        logger.info(f"[Loja do Mecânico] {url} -> HTTP {status}")
        return ofertas, False
    if "radware" in html_text.lower() or "shieldsquare" in html_text.lower():
        logger.warning(f"[Loja do Mecânico] Bloqueio Radware detectado em {url}")
        return ofertas, False

    soup = BeautifulSoup(html_text, "html.parser")
    links = soup.select('a[href*="/produto/"]')
    validas = 0
    com_desconto = 0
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

        preco_riscado = None
        for sel_old in ("del", "s", "[class*='old']", "[class*='before']", "[class*='de']"):
            el_old = container.select_one(sel_old)
            if el_old:
                preco_riscado = parse_preco_brl_estrito(el_old.get_text(" ", strip=True))
                if preco_riscado:
                    break

        texto_card = container.get_text(" ", strip=True)
        preco, preco_antigo, desconto_pct = extrair_precos_e_desconto(texto_card, preco_riscado_html=preco_riscado)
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
        if desconto_pct >= 10:
            com_desconto += 1
        ofertas.append(
            {
                "loja": "Loja do Mecânico",
                "titulo": titulo[:130],
                "preco": preco,
                "preco_antigo": preco_antigo,
                "desconto_pct": desconto_pct,
                "url": montar_link_afiliado(full_url, "Loja do Mecânico"),
                "url_canonica": full_url,
            }
        )

    logger.info(f"[Loja do Mecânico] '{termo}' -> HTTP {status} | links={len(links)} | validas={validas} | com_desconto={com_desconto}")
    return ofertas, len(links) > 0


async def raspar_url_amazon(session: ClientSession, url: str) -> tuple[list[dict], bool]:
    ofertas = []
    status, html_text = await fetch_html(session, url, usar_scraperapi=bool(SCRAPER_API_KEY))
    if status != 200 or not html_text:
        logger.info(f"[Amazon Brasil] {url} -> HTTP {status}")
        return ofertas, False

    soup = BeautifulSoup(html_text, "html.parser")
    cards = soup.select('div.zg-grid-general-faceout, div[data-component-type="s-search-result"]')
    if not cards:
        page_title = limpar_texto_puro(soup.title.string) if soup.title and soup.title.string else "sem_title"
        tem_captcha = any(k in html_text.lower() for k in ("opfcaptcha", "validatecaptcha", "digite os caracteres"))
        logger.info(f"[Amazon Brasil] {url} -> HTTP 200 | cards=0 | captcha={tem_captcha} | title='{page_title[:60]}'")
        return ofertas, False

    validas = 0
    com_desconto = 0
    vistos_pagina = set()
    for card in cards:
        if "AdHolder" in (card.get("class") or []):
            continue
        a_tag = card.select_one('a[href*="/dp/"]')
        if not a_tag:
            continue
        m_asin = re.search(r"/dp/([A-Z0-9]{10})", a_tag.get("href", ""))
        if not m_asin:
            continue
        url_prod = f"https://www.amazon.com.br/dp/{m_asin.group(1)}"
        if url_prod in vistos_pagina:
            continue

        preco_forcado = None
        for p_sel in ("span.a-price:not(.a-text-price) span.a-offscreen", "span.p13n-sc-price", "span[class*='p13n-sc-price']"):
            el_p = card.select_one(p_sel)
            if el_p:
                preco_forcado = parse_preco_brl_estrito(el_p.get_text(" ", strip=True))
                if preco_forcado:
                    break

        preco_riscado = None
        el_old = card.select_one("span.a-text-price span.a-offscreen")
        if el_old:
            preco_riscado = parse_preco_brl_estrito(el_old.get_text(" ", strip=True))

        texto_card = card.get_text(" ", strip=True)
        preco, preco_antigo, desconto_pct = extrair_precos_e_desconto(
            texto_card,
            preco_riscado_html=preco_riscado,
            preco_forcado=preco_forcado,
        )
        if not preco or preco < TICKET_MINIMO:
            continue

        titulo_el = (
            card.select_one("a[href*='/dp/'] h2")
            or card.select_one("h2 a")
            or card.select_one("._cDEzb_p13n-sc-css-line-clamp-3_g3dy1")
            or card.select_one("h2 span.a-text-normal")
            or card.select_one("h2")
            or card.select_one("span.a-size-base-plus")
        )
        titulo = limpar_titulo_produto(titulo_el.get_text(" ", strip=True) if titulo_el else a_tag.get_text(" ", strip=True))
        if len(titulo) < 10:
            titulo = limpar_titulo_produto(a_tag.get_text(" ", strip=True))
        if len(titulo) < 10:
            continue

        vistos_pagina.add(url_prod)
        validas += 1
        if desconto_pct >= 10:
            com_desconto += 1
        ofertas.append(
            {
                "loja": "Amazon Brasil",
                "titulo": titulo[:130],
                "preco": preco,
                "preco_antigo": preco_antigo,
                "desconto_pct": desconto_pct,
                "url": montar_link_afiliado(url_prod, "Amazon Brasil"),
                "url_canonica": url_prod,
            }
        )

    logger.info(f"[Amazon Brasil] {url} -> HTTP 200 | cards={len(cards)} | validas={validas} | com_desconto={com_desconto}")
    return ofertas, True


def filtrar_ineditas(itens: list[dict], urls_enviadas: set[str], titulos_enviados: set[str]) -> list[dict]:
    novas = []
    vistos = set()
    for item in itens:
        uc = item["url_canonica"]
        tk = normalizar_titulo_chave(item["titulo"])
        if uc in urls_enviadas or tk in titulos_enviados or uc in vistos or tk in vistos:
            continue
        vistos.add(uc)
        vistos.add(tk)
        novas.append(item)
    return novas


def ordenar_por_potencial(itens: list[dict]) -> list[dict]:
    return sorted(
        itens,
        key=lambda o: (
            o.get("desconto_pct", 0) >= 15,
            o.get("desconto_pct", 0) >= 10,
            o.get("desconto_pct", 0),
            o["preco"] >= TICKET_CURVA_A,
            o["preco"],
        ),
        reverse=True,
    )


async def coletar_divisao(
    session: ClientSession,
    divisao: dict,
    urls_enviadas: set[str],
    titulos_enviados: set[str],
    chamadas_restantes: int,
) -> tuple[list[dict], int]:
    fontes = divisao["fontes"]
    total_fontes = len(fontes)
    if divisao["id"] not in _fonte_cursor:
        _fonte_cursor[divisao["id"]] = _boot_seed % total_fontes
    start_pos = _fonte_cursor[divisao["id"]]
    coletadas: list[dict] = []
    chamadas_feitas = 0

    for step in range(total_fontes):
        idx_fonte = (start_pos + step) % total_fontes
        tipo, valor = fontes[idx_fonte]
        cache_key = f"{tipo}:{valor}"
        agora = time.monotonic()

        cached = _cache_vitrine.get(cache_key)
        if cached and (agora - cached[0]) < cached[2]:
            itens_cache = cached[1]
            if not itens_cache:
                logger.info(f"[Cache Vazio · 0 créditos] Pulando {cache_key} (sem itens >= R$ {TICKET_MINIMO:.0f})")
                _fonte_cursor[divisao["id"]] = (idx_fonte + 1) % total_fontes
                continue
            ineditas_cache = filtrar_ineditas(itens_cache, urls_enviadas, titulos_enviados)
            if ineditas_cache:
                logger.info(f"[Cache Hit · 0 créditos] {divisao['id']} -> {cache_key} ({len(ineditas_cache)} inéditas)")
                _fonte_cursor[divisao["id"]] = (idx_fonte + 1) % total_fontes
                coletadas.extend(ineditas_cache)
                break

        if chamadas_feitas >= chamadas_restantes:
            break

        if chamadas_feitas > 0:
            await asyncio.sleep(2)

        if tipo == "mecanico":
            brutas, pagina_ok = await raspar_termo_mecanico(session, valor)
        elif tipo == "amazon":
            brutas, pagina_ok = await raspar_url_amazon(session, valor)
        else:
            brutas, pagina_ok = [], False

        chamadas_feitas += 1
        _fonte_cursor[divisao["id"]] = (idx_fonte + 1) % total_fontes

        if brutas:
            _cache_vitrine[cache_key] = (time.monotonic(), brutas, CACHE_TTL_SEGUNDOS)
            ineditas = filtrar_ineditas(brutas, urls_enviadas, titulos_enviados)
            if ineditas:
                coletadas.extend(ineditas)
                break
        elif pagina_ok:
            _cache_vitrine[cache_key] = (time.monotonic(), [], CACHE_VAZIO_TTL_SEGUNDOS)

    return ordenar_por_potencial(filtrar_ineditas(coletadas, urls_enviadas, titulos_enviados)), chamadas_feitas


# ==============================================================================
# INTELIGÊNCIA GEMINI (Curadoria, Copy, Vídeo 15s e Mensagens de Comunidade 3x/Dia)
# ==============================================================================
def prefixo_produto(titulo: str) -> str:
    palavras = [p.lower() for p in re.findall(r"[a-zA-ZÀ-ÿ0-9]+", titulo) if len(p) >= 3]
    return " ".join(palavras[:2])


def distribuir_equilibrado(candidatas: list[dict], limite: int) -> list[dict]:
    ordenadas = ordenar_por_potencial(candidatas)
    curva_a = [o for o in ordenadas if o["preco"] >= TICKET_CURVA_A or o.get("desconto_pct", 0) >= 15]
    alto_giro = [o for o in ordenadas if o not in curva_a]
    selecionadas = []
    prefixos_usados = set()

    def tentar_pegar(fila: list[dict]) -> bool:
        for idx, item in enumerate(fila):
            pref = prefixo_produto(item["titulo"])
            if pref not in prefixos_usados:
                prefixos_usados.add(pref)
                selecionadas.append(fila.pop(idx))
                return True
        if fila:
            selecionadas.append(fila.pop(0))
            return True
        return False

    while len(selecionadas) < limite and (curva_a or alto_giro):
        if curva_a and len(selecionadas) < limite:
            tentar_pegar(curva_a)
        if alto_giro and len(selecionadas) < limite:
            tentar_pegar(alto_giro)
    return selecionadas


async def curar_ofertas_com_gemini(candidatas: list[dict], limite: int, divisao: dict) -> list[dict]:
    ordenadas = ordenar_por_potencial(candidatas)
    if len(ordenadas) <= limite or not GEMINI_API_KEY:
        return distribuir_equilibrado(ordenadas, limite)

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        amostra = ordenadas[:24]
        lista_txt = "\n".join(
            f"{i} | {o['loja']} | {o['titulo']} | {formatar_brl(o['preco'])}"
            + (f" | -{o['desconto_pct']}% OFF" if o.get("desconto_pct", 0) >= 10 else "")
            for i, o in enumerate(amostra)
        )
        prompt = (
            f"Você é o curador comercial do canal Achados Magnum.\n"
            f"Divisão ativa nesta rodada: {divisao['nome']}.\n"
            f"Prioridade desta divisão: {divisao['foco_curadoria']}.\n"
            f"Escolha exatamente {limite} índices da lista abaixo para publicar agora.\n"
            f"Regras:\n"
            f"- Dê preferência MÁXIMA aos itens com desconto real (% OFF) e campeões de desejo popular.\n"
            f"- NUNCA escolha 2 produtos parecidos ou da mesma marca na mesma rodada (varie tipos!).\n"
            f"- Misture 1 item de valor maior/desconto forte com 1 de giro rápido (R$ 59 a R$ 220) quando houver.\n"
            f"- Responda APENAS um JSON com os índices escolhidos, exemplo: [0, 5]\n\n"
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

    return distribuir_equilibrado(ordenadas, limite)


async def gerar_gancho_impacto(oferta: dict, divisao: dict, idx: int) -> str:
    titulo = oferta["titulo"]
    preco = oferta["preco"]
    desconto_pct = oferta.get("desconto_pct", 0)
    curto = limpar_nome_falado(titulo, 3)

    if desconto_pct >= 15:
        fallback = f"Baixou {desconto_pct}% de verdade — oportunidade rara de garantir {curto} antes que o estoque gire e volte ao preço cheio."
    elif preco >= TICKET_CURVA_A:
        fallback = f"Padrão superior para quem não quer comprar duas vezes — valor à vista competitivo em {curto} na loja oficial."
    else:
        fallback = f"Um dos mais procurados da categoria agora com valor enxuto à vista — quem precisa de {curto} fecha hoje."

    if not GEMINI_API_KEY:
        return fallback

    angulo = ANGULOS_COPY[idx % len(ANGULOS_COPY)]
    ctx_desconto = f"com queda verificada de {desconto_pct}% OFF" if desconto_pct >= 10 else f"com valor à vista de {formatar_brl(preco)}"

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Você é um copywriter especialista em conversão para o canal Achados Magnum ({divisao['nome']}).\n"
            f"Escreva 1 frase magnética e específica em português (14 a 24 palavras) que faça o leitor querer clicar imediatamente.\n"
            f"Produto: {titulo}\n"
            f"Contexto de preço: {ctx_desconto} na {oferta['loja']}.\n"
            f"Ângulo obrigatório: {angulo}\n"
            f"Regras rígidas:\n"
            f"- Fale do benefício real DESTE produto específico (nada genérico).\n"
            f"- PROIBIDO usar clichês tipo 'oferece praticidade', 'excelente custo-benefício', 'alta qualidade', 'ideal para o dia a dia'.\n"
            f"- NÃO repita o título completo, NÃO coloque links, emojis, aspas ou HTML, e NÃO invente porcentagem que não existe.\n"
            f"Responda apenas com a frase pronta."
        )
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
        )
        frase = limpar_texto_puro(resp.text or "").strip(' "\'')
        return frase if len(frase) >= 16 else fallback
    except Exception as exc:
        logger.warning(f"Gemini hook falhou: {exc}")
        return fallback


async def gerar_roteiro_video_15s(oferta: dict, divisao: dict) -> dict[str, str]:
    preco_txt = formatar_brl(oferta["preco"])
    preco_inteiro = f"R$ {int(oferta['preco']):,}".replace(",", ".")
    preco_antigo = oferta.get("preco_antigo")
    desconto_pct = oferta.get("desconto_pct", 0)
    curto_falado = limpar_nome_falado(oferta["titulo"], 3)
    tag_div_clean = divisao["hashtag"].lower()

    if preco_antigo and desconto_pct >= 10:
        economia = formatar_brl(preco_antigo - oferta["preco"])
        tela_fb = f"{curto_falado.upper()} CAIU {desconto_pct}% ({preco_inteiro}!)"
        fala_fb = (
            f"Chega de passar raiva ou improvisar na gambiarra — olha essa {curto_falado} que baixou {economia} hoje na {oferta['loja']} e saiu por {preco_txt} à vista! "
            f"Corre pro primeiro comentário e entra no link fixado no topo da bio!"
        )
        com_fb = (
            f"👇 Quer pegar essa {curto_falado} economizando {economia} antes que o preço acorde? "
            f"Clica na minha foto e entra no link azul fixado no topo da bio — a oferta já tá lá dentro! ⚡"
        )
    else:
        tela_fb = f"{curto_falado.upper()} POR {preco_inteiro}!"
        fala_fb = (
            f"Pra quem tava esperando cair do céu pra não pedir emprestado pro vizinho, olha essa {curto_falado} por {preco_txt} à vista na {oferta['loja']}! "
            f"Corre pro primeiro comentário e entra pelo link fixado no topo da bio!"
        )
        com_fb = (
            f"👇 Quer o link oficial dessa {curto_falado} por {preco_txt}? "
            f"Clica na minha foto e entra pelo link azul fixado no topo da bio — já tá postado lá dentro! ⚡"
        )

    legenda_fb = (
        f"Manda pra quem tá precisando disso! {curto_falado} por {preco_txt} à vista na {oferta['loja']} — "
        f"link no @achadosmagnum (topo da bio + 1º comentário) 👆 #achados #ofertas #promocao {tag_div_clean}"
    )

    fallback = {
        "tela": tela_fb,
        "fala": fala_fb,
        "legenda": legenda_fb,
        "comentario": com_fb,
    }

    if not GEMINI_API_KEY:
        return fallback

    desconto_info = (
        f"De {formatar_brl(preco_antigo)} por {preco_txt} (-{desconto_pct}% OFF, economia de {formatar_brl(preco_antigo - oferta['preco'])})"
        if (preco_antigo and desconto_pct >= 10)
        else f"{preco_txt} à vista" + (f" (-{desconto_pct}% OFF)" if desconto_pct >= 10 else "")
    )

    raw = ""
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Você é roteirista especialista em TikTok, Reels e Shorts para um apresentador carismático e bem-humorado (Dom Oliver, canal Achados Magnum).\n"
            f"Crie um kit 100% natural com LEVE HUMOR BRASILEIRO DO COTIDIANO para ESTE produto:\n"
            f"- Use humor leve, inteligente e rápido logo nos 3 primeiros segundos (ex.: brincadeira com gambiarra, vizinho que não devolve ferramenta, preguiça de lavar louça, cunhado teimoso, perrengue do dia a dia — sempre adequado ao produto, sem ofensa e sem exagero bobo).\n"
            f"- NUNCA copie códigos técnicos (como '4.1/2POL', '710W', 'GWS 700', '220V') na fala — use só o nome popular curto (ex: 'Esmerilhadeira Bosch', 'Prensa de 15 toneladas', 'Air Fryer Mondial').\n"
            f"- REGRA DE OURO DA BIO: O link clicável do CANAL @achadosmagnum já está fixado no topo da bio. Na fala, feche com energia orientando ir no 1º comentário e entrar pelo link fixado no topo da bio. No 1º comentário, instrua clicar na foto do perfil e entrar no link azul fixado no topo da bio.\n\n"
            f"Produto original: {oferta['titulo']}\n"
            f"Nome popular curto sugerido: {curto_falado}\n"
            f"Valor: {desconto_info}\n"
            f"Loja oficial: {oferta['loja']} | Categoria: {divisao['nome']}\n\n"
            f"Responda APENAS um JSON puro válido com exatamente estas 4 chaves (sem texto fora do JSON):\n"
            f"{{\n"
            f'  "tela": "Texto curto em CAIXA ALTA (máx 6 palavras) para colocar gigante no topo da tela no segundo 0, com nome popular e preço/queda.",\n'
            f'  "fala": "Roteiro natural de 15 segundos (28 a 38 palavras) com leve humor logo na abertura + preço à vista + fechamento rápido dizendo para conferir o primeiro comentário e entrar pelo link fixado no topo da bio.",\n'
            f'  "legenda": "1 frase espirituosa incentivando mandar/marcar alguém que precisa do produto + link no canal @achadosmagnum (topo da bio + 1º comentário) + 4 hashtags (#achados #ofertas #promocao {tag_div_clean})",\n'
            f'  "comentario": "1º comentário pronto para fixar com leve humor citando o produto popular e instruindo: Clica na minha foto e entra no link azul fixado no topo da bio — a oferta já tá lá dentro! (use emoji 👇 no início e ⚡ no fim)."\n'
            f"}}"
        )
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
        )
        raw = (resp.text or "").strip()
        raw_sem_fence = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE | re.DOTALL).strip()
        m = re.search(r"\{.*\}", raw_sem_fence, flags=re.DOTALL)
        if not m:
            logger.warning(f"Gemini kit vídeo sem JSON detectado; raw='{raw[:120]}'")
            return fallback
        parsed = json.loads(m.group(0), strict=False)
        resultado = {
            "tela": limpar_texto_puro(parsed.get("tela", "")) or tela_fb,
            "fala": limpar_texto_puro(parsed.get("fala", "")) or fala_fb,
            "legenda": limpar_texto_puro(parsed.get("legenda", "")) or legenda_fb,
            "comentario": limpar_texto_puro(parsed.get("comentario", "")) or com_fb,
        }
        return resultado
    except Exception as exc:
        logger.warning(f"Gemini kit vídeo falhou ({exc}); raw='{raw[:120]}'")
        return fallback


async def gerar_mensagem_comunidade(agora_brt: datetime, periodo: str) -> tuple[str, str]:
    lista_temas = TEMAS_COMUNIDADE_POR_PERIODO[periodo]
    dia_ano = agora_brt.timetuple().tm_yday
    titulo_topo, diretriz, fallback_corpo = lista_temas[dia_ano % len(lista_temas)]
    data_str = agora_brt.strftime("%d/%m/%Y")
    nome_periodo = {"manha": "manhã", "tarde": "tarde", "noite": "noite"}[periodo]

    if not GEMINI_API_KEY:
        return titulo_topo, fallback_corpo

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Você escreve uma mensagem especial da {nome_periodo} para os membros do canal Achados Magnum (data {data_str}).\n"
            f"Objetivo:\n"
            f"1) Agradecer de forma genuína a quem acompanha e confia no canal.\n"
            f"2) Fazer a pessoa se sentir ESPECIAL por fazer parte de um grupo seleto que foge de preço inflado.\n"
            f"3) Despertar vontade natural de ajudar outras pessoas próximas (família, amigos, trabalho) divulgando o canal — sem parecer mendicância.\n\n"
            f"Tema único desta {nome_periodo} ({titulo_topo}): {diretriz}\n\n"
            f"Regras rígidas:\n"
            f"- Escreva em português brasileiro natural, humano, direto e caloroso (45 a 75 palavras, 2 parágrafos curtos).\n"
            f"- PROIBIDO parecer robô, spam, sorteio ou pedido desesperado ('ajuda o canal', 'arrasta pra cima', 'imperdível').\n"
            f"- NÃO coloque links, HTML, hashtags ou emojis exagerados — escreva apenas o texto limpo da mensagem."
        )
        resp = await asyncio.to_thread(
            client.models.generate_content,
            model=GEMINI_MODEL,
            contents=prompt,
        )
        corpo = limpar_texto_puro(resp.text or "").strip(' "\'')
        if len(corpo) >= 70:
            return titulo_topo, corpo
    except Exception as exc:
        logger.warning(f"Gemini mensagem comunidade ({periodo}) falhou, usando fallback rotativo: {exc}")

    return titulo_topo, fallback_corpo


def montar_mensagem_telegram(oferta: dict, gancho: str, divisao: dict) -> str:
    desconto_pct = oferta.get("desconto_pct", 0)
    preco_antigo = oferta.get("preco_antigo")
    preco_txt = formatar_brl(oferta["preco"])

    if desconto_pct >= 15:
        tier = f"🚨 QUEDA REAL (-{desconto_pct}% OFF)"
    elif desconto_pct >= 10:
        tier = f"💥 OFERTA -{desconto_pct}% OFF"
    elif oferta["preco"] >= TICKET_CURVA_A:
        tier = "🔥 CURVA A · ALTO APELO"
    else:
        tier = "⚡ ACHADO DO DIA"

    if preco_antigo and desconto_pct >= 10:
        economia = formatar_brl(preco_antigo - oferta["preco"])
        bloco_preco = (
            f"❌ De: <s>{formatar_brl(preco_antigo)}</s>\n"
            f"💰 <b>Por: {preco_txt} à vista</b> (-{desconto_pct}%)\n"
            f"📉 Economia real de <b>{economia}</b>"
        )
    elif desconto_pct >= 10:
        bloco_preco = f"💰 <b>À vista: {preco_txt}</b> (-{desconto_pct}% OFF)"
    else:
        bloco_preco = f"💰 <b>À vista: {preco_txt}</b>"

    tag_div = html.escape(divisao["hashtag"])
    nome_div = html.escape(divisao["nome"])
    titulo_seguro = html.escape(oferta["titulo"])
    gancho_seguro = html.escape(gancho)
    loja_segura = html.escape(oferta["loja"])
    loja_upper = html.escape(oferta["loja"].upper())
    url_segura = html.escape(oferta["url"], quote=True)
    cta_share = html.escape(divisao.get("cta_compartilhar", "Lembrou de alguém que precisa disso? Encaminha"))

    return (
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{divisao['icone']} <b>{nome_div}</b>\n"
        f"<b>{tier}</b>  ·  {tag_div}\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"<b>{titulo_seguro}</b>\n\n"
        f"🎯 <i>{gancho_seguro}</i>\n\n"
        f"{bloco_preco}\n"
        f"🏪 Loja oficial: {loja_segura}\n\n"
        f"🛒 <a href=\"{url_segura}\"><b>PEGAR OFERTA NA {loja_upper} →</b></a>\n\n"
        f"⚠️ <i>Preço verificado agora — sujeito a alteração pela loja.</i>\n"
        f"📲 <i>{cta_share}:</i> <a href=\"{html.escape(CANAL_LINK, quote=True)}\">t.me/achadosmagnum</a>\n"
        f"━━━━━━━━━━━━━━━━━━"
    )


def montar_botoes_telegram(oferta: dict):
    curto = limpar_nome_falado(oferta["titulo"], 4)
    preco_txt = formatar_brl(oferta["preco"])
    texto_wa = (
        f"Olha esse achado na {oferta['loja']}: {curto} por {preco_txt} à vista!\n"
        f"Link oficial: {oferta['url']}\n\n"
        f"Canal de ofertas grátis: {CANAL_LINK}"
    )
    texto_tg = (
        f"Olha esse achado na {oferta['loja']}: {curto} por {preco_txt} à vista! "
        f"Mais ofertas reais em: {CANAL_LINK}"
    )
    url_wa = f"https://wa.me/?text={quote_plus(texto_wa)}"
    url_tg = f"https://t.me/share/url?url={quote_plus(oferta['url'])}&text={quote_plus(texto_tg)}"
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(f"🛒 PEGAR OFERTA NA {oferta['loja'].upper()} →", url=oferta["url"])],
            [
                InlineKeyboardButton("📲 ENVIAR WHATSAPP", url=url_wa),
                InlineKeyboardButton("✈️ ENVIAR TELEGRAM", url=url_tg),
            ],
        ]
    )


async def enviar_telegram_seguro(bot, **kwargs) -> bool:
    for tentativa in range(2):
        try:
            await bot.send_message(
                read_timeout=25,
                write_timeout=25,
                connect_timeout=15,
                **kwargs,
            )
            return True
        except Exception as exc:
            if tentativa == 0:
                logger.warning(f"Falha pontual no Telegram ({exc}); tentando novamente em 3s...")
                await asyncio.sleep(3)
                continue
            logger.error(f"Erro ao enviar no Telegram: {exc}")
            return False
    return False


async def enviar_mensagem_comunidade_periodo(bot, agora_brt: datetime, periodo: str):
    hoje_str = agora_brt.strftime("%Y-%m-%d")
    chave_periodo = f"{hoje_str}:{periodo}"
    if ja_enviou_periodo_hoje(chave_periodo):
        return

    titulo_topo, corpo = await gerar_mensagem_comunidade(agora_brt, periodo)
    msg = (
        f"━━━━━━━━━━━━━━━━━━\n"
        f"<b>{html.escape(titulo_topo)}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"{html.escape(corpo)}\n\n"
        f"🔗 <a href=\"{html.escape(CANAL_LINK, quote=True)}\"><b>t.me/achadosmagnum</b></a>\n"
        f"━━━━━━━━━━━━━━━━━━"
    )
    texto_wa_canal = (
        f"Cara, entra nesse canal de ofertas aqui — só sai queda real da Amazon e Loja do Mecânico, sem spam:\n"
        f"{CANAL_LINK}"
    )
    texto_tg_canal = "Canal direto com quedas reais da Amazon Brasil e Loja do Mecânico, sem spam:"
    url_wa_canal = f"https://wa.me/?text={quote_plus(texto_wa_canal)}"
    url_tg_canal = f"https://t.me/share/url?url={quote_plus(CANAL_LINK)}&text={quote_plus(texto_tg_canal)}"
    botoes = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("📲 INDICAR NO WHATSAPP", url=url_wa_canal),
                InlineKeyboardButton("✈️ INDICAR NO TELEGRAM", url=url_tg_canal),
            ]
        ]
    )

    ok = await enviar_telegram_seguro(
        bot,
        chat_id=CANAL_ID,
        text=msg,
        parse_mode="HTML",
        disable_web_page_preview=True,
        reply_markup=botoes,
    )
    if ok:
        registrar_periodo_hoje(chave_periodo)
        logger.info(f"[Comunidade {periodo.upper()}] Mensagem especial postada no canal ({chave_periodo} | {titulo_topo}).")


async def enviar_pauta_video_admin(bot, oferta: dict, divisao: dict):
    global _ultimo_alerta_admin_ts
    if not ADMIN_CHAT_ID:
        logger.warning("[Pauta Admin] ADMIN_CHAT_ID vazio — pauta não enviada.")
        return

    agora = time.monotonic()
    if _ultimo_alerta_admin_ts > 0 and (agora - _ultimo_alerta_admin_ts) < ALERTA_ADMIN_COOLDOWN_SEG:
        restante_min = max(1, int((ALERTA_ADMIN_COOLDOWN_SEG - (agora - _ultimo_alerta_admin_ts)) // 60))
        logger.info(f"[Pauta Admin] Em cooldown (próxima pauta disponível em ~{restante_min} min).")
        return

    kit = await gerar_roteiro_video_15s(oferta, divisao)
    if oferta.get("desconto_pct", 0) >= 15:
        motivo = f"Desconto real de -{oferta['desconto_pct']}% OFF"
    elif oferta["preco"] >= TICKET_CURVA_A:
        motivo = f"Curva A de alto apelo ({formatar_brl(oferta['preco'])})"
    else:
        motivo = f"Melhor achado da rodada ({formatar_brl(oferta['preco'])})"

    msg_admin = (
        f"🎬 <b>PAUTA COMPLETA PARA VÍDEO (15s)</b>\n"
        f"📌 Motivo: <b>{html.escape(motivo)}</b>\n"
        f"📦 {html.escape(oferta['titulo'])}\n"
        f"🔗 <a href=\"{html.escape(oferta['url'], quote=True)}\">Abrir oferta para gravar a tela</a>\n"
        f"<i>(Toque em qualquer bloco abaixo para copiar com 1 toque)</i>\n\n"
        f"📱 <b>TEXTO NA TELA (0–2s):</b>\n"
        f"<code>{html.escape(kit['tela'])}</code>\n\n"
        f"🎙️ <b>FALA DE 15s (COM LEVE HUMOR):</b>\n"
        f"<code>{html.escape(kit['fala'])}</code>\n\n"
        f"📝 <b>LEGENDA:</b>\n"
        f"<code>{html.escape(kit['legenda'])}</code>\n\n"
        f"💬 <b>1º COMENTÁRIO FIXADO:</b>\n"
        f"<code>{html.escape(kit['comentario'])}</code>"
    )
    ok = await enviar_telegram_seguro(
        bot,
        chat_id=ADMIN_CHAT_ID,
        text=msg_admin,
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
    if ok:
        _ultimo_alerta_admin_ts = agora
        logger.info(f"[Pauta Admin] Kit completo enviado para ADMIN_CHAT_ID ({motivo}).")


# ==============================================================================
# CICLO PRINCIPAL POR DIVISÃO E TURNO
# ==============================================================================
async def executar_ciclo(origem: str = "agendado", limite_posts: int = 2, turno: str = "DIA"):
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

        divisao_ativa = DIVISOES[ciclo_idx % len(DIVISOES)]
        novas: list[dict] = []
        chamadas_usadas = 0

        async with ClientSession() as session:
            for salto in range(len(DIVISOES)):
                div_teste = DIVISOES[(ciclo_idx + salto) % len(DIVISOES)]
                orcamento = 0 if (chamadas_usadas >= MAX_CHAMADAS_SCRAPER_CICLO and salto > 0) else (MAX_CHAMADAS_SCRAPER_CICLO - chamadas_usadas)
                cand, usadas = await coletar_divisao(
                    session,
                    div_teste,
                    urls_enviadas,
                    titulos_enviados,
                    orcamento,
                )
                chamadas_usadas += usadas
                if cand:
                    divisao_ativa = div_teste
                    novas = cand
                    break

        selecionadas = await curar_ofertas_com_gemini(novas, limite_posts, divisao_ativa)
        publicadas = 0
        melhor_publicada = None

        if TELEGRAM_TOKEN:
            bot = Bot(token=TELEGRAM_TOKEN)
            for pos, oferta in enumerate(selecionadas):
                idx_global = ciclo_idx * max(limite_posts, 1) + pos
                gancho = await gerar_gancho_impacto(
                    oferta,
                    divisao_ativa,
                    idx_global,
                )
                msg = montar_mensagem_telegram(oferta, gancho, divisao_ativa)
                botoes = montar_botoes_telegram(oferta)
                ok = await enviar_telegram_seguro(
                    bot,
                    chat_id=CANAL_ID,
                    text=msg,
                    parse_mode="HTML",
                    disable_web_page_preview=False,
                    reply_markup=botoes,
                )
                if ok:
                    hist["urls"].append(oferta["url_canonica"])
                    hist["titulos"].append(normalizar_titulo_chave(oferta["titulo"]))
                    publicadas += 1
                    salvar_historico(hist)

                    if melhor_publicada is None or (
                        (oferta.get("desconto_pct", 0), oferta["preco"])
                        > (melhor_publicada.get("desconto_pct", 0), melhor_publicada["preco"])
                    ):
                        melhor_publicada = oferta

                    if pos < len(selecionadas) - 1:
                        await asyncio.sleep(PAUSA_ENTRE_POSTS_SEG)

            if melhor_publicada and "DIA" in turno:
                await enviar_pauta_video_admin(bot, melhor_publicada, divisao_ativa)

            agora_brt = datetime.now(BRT_TZ)
            periodo = obter_periodo_comunidade(agora_brt)
            if periodo:
                chave_periodo = f"{agora_brt.strftime('%Y-%m-%d')}:{periodo}"
                if not ja_enviou_periodo_hoje(chave_periodo):
                    if publicadas > 0:
                        await asyncio.sleep(PAUSA_ENTRE_POSTS_SEG)
                    await enviar_mensagem_comunidade_periodo(bot, agora_brt, periodo)

        logger.info(
            f"Ciclo ({origem} | {turno}) | Divisão={divisao_ativa['id']} | "
            f"Créditos={chamadas_usadas} | Inéditas={len(novas)} | Publicadas={publicadas}"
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
        intervalo_min, limite_posts, turno = obter_config_turno()
        try:
            await executar_ciclo("agendado", limite_posts=limite_posts, turno=turno)
        except Exception as exc:
            logger.error(f"Erro no ciclo agendado: {exc}")
        intervalo_min, _, turno = obter_config_turno()
        logger.info(f"Próxima rodada agendada em {intervalo_min} min ({turno}).")
        await asyncio.sleep(intervalo_min * 60)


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
