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


BOT_VERSAO = "2026-12-14-v12"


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

# Grade Pública (BRT): 07h, 10h, 12h, 15h, 18h (Loja do Mecânico), 20h
HORARIOS_POSTAGEM = [7, 10, 12, 15, 18, 20]
HORA_LOJA_MECANICO = 18
HORA_RADAR_PRIVADO = 9
HORA_ENQUETE_DIA = 12
HORARIOS_COMUNIDADE = {
    7: "manha",
    12: "tarde",
    20: "noite",
}
HORA_GATILHO_ALMOCO = 13
MINUTO_GATILHO_ALMOCO = 41
HORA_INICIO_BRT = 7
HORA_SILENCIO_BRT = 22  # Silêncio total das 22:00 às 06:59 BRT

SLOTS_DIA_PATH = "/tmp/magnum_slots_dia.json"
HISTORICO_PATH = "/tmp/magnum_historico.json"
MAX_HISTORICO = 100
INTERVALO_RETENTATIVA_SEG = 600  # 10 minutos entre retentativas de um mesmo slot
MAX_TENTATIVAS_SLOT = 2
INTERVALO_PULSO_LOG_SEG = 300  # Log de pulso a cada 5 min na janela ativa
INTERVALO_AUTO_PING_SEG = 300  # Keep-alive 24h no /ping (2 bytes) para nunca dormir antes das 07h
COOLDOWN_SCRAPER_403_SEG = 1800  # 30 min sem insistir na ScraperAPI se retornar 401/403
COOLDOWN_GEMINI_429_SEG = 900  # 15 min pulando modelo primario se retornar 429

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

PESO_DIVISAO_80_20 = {
    "Ferramentas & Garagem": 8,
    "Casa & Cozinha": 5,
    "Tech & Casa Inteligente": 3,
    "Utilidades & Campeões": 2,
    "Saúde, Beleza & Fitness": 2,
}

ESTRATEGIAS_PERSUASAO_OFERTA = [
    "Foco em Decisão (The Everything Store): diga em linguagem simples PARA QUEM esse item serve de verdade e POR QUE compensa frente a opções caras demais ou frágeis.",
    "Curadoria Honesta (Satisfação Garantida): deixe claro que aqui só passa oferta que vale cada centavo em loja oficial, com nota fiscal e zero risco de dor de cabeça.",
    "Moeda Social + Alívio Prático: mostre o problema chato da rotina de casa/oficina que esse item resolve já nesta semana sem pagar preço cheio.",
    "Cauda Longa + Compartilhamento: fale direto com quem entende a utilidade real disso e sugira mandar o achado para aquele amigo ou parente que está pesquisando.",
]

ENQUETES_CANAL = [
    {
        "pergunta": "🔍 Garimpo de amanhã no Achados Magnum: o que você quer que eu cace com desconto real?",
        "opcoes": [
            "🛠️ Ferramentas e Garagem",
            "🍳 Casa, Cozinha e Eletro",
            "📱 Tech e Casa Inteligente",
            "💪 Saúde, Beleza e Dia a Dia",
        ],
    },
    {
        "pergunta": "🏪 Qual loja oficial você mais confia para aproveitar quedas de preço hoje?",
        "opcoes": [
            "📦 Amazon Brasil",
            "🤝 Mercado Livre",
            "💙 Magalu Parceiro",
            "🛠️ Loja do Mecânico / Shopee",
        ],
    },
    {
        "pergunta": "💸 Qual faixa de preço mais te ajuda a economizar de verdade no mês?",
        "opcoes": [
            "🔥 Achados até R$ 100",
            "⚖️ Custo-benefício R$ 100 a R$ 280",
            "🏆 Curva A acima de R$ 280",
            "🎟️ Só quero cupom e frete rápido",
        ],
    },
    {
        "pergunta": "🧠 Quando você abre o Achados Magnum, o que mais pesa pra clicar?",
        "opcoes": [
            "📉 Queda real de preço",
            "🛡️ Loja oficial com nota fiscal",
            "⭐ Boa avaliação de quem comprou",
            "🚚 Envio rápido / Frete grátis",
        ],
    },
    {
        "pergunta": "🔧 Se eu filtrar UMA lista especial de fim de semana, qual você prefere?",
        "opcoes": [
            "🔩 Kit de ferramentas e manutenção",
            "☕ Eletros práticos pra cozinha",
            "🔌 Acessórios úteis pro celular/PC",
            "🏠 Organização e limpeza de casa",
        ],
    },
]

CLIMA_DIA_SEMANA = {
    0: "segunda-feira de foco e planejamento para não desperdiçar dinheiro na semana",
    1: "terça-feira produtiva de compras certas sem pagar preço cheio",
    2: "quarta-feira de meio de semana com garimpo real em lojas oficiais",
    3: "quinta-feira preparando casa, carro e rotina antes do fim de semana",
    4: "sexta-feira leve para fechar boas compras com economia antes do fim de semana",
    5: "sábado em casa resolvendo cozinha, oficina, família e compras acumuladas",
    6: "domingo à tarde quando muita gente compra no susto sem pesquisar preço antes",
}

TEMAS_COMUNIDADE = {
    "manha": [
        "Bom dia no café com transparência radical: explique que aqui se o produto não presta ou o preço é maquiado, ele fica de fora — peça para mandar o canal pra aquela 1 pessoa da família que compra por impulso.",
        "Bom dia prático (Poder de Um): reforce que aqui você economiza sem risco (só lojas oficiais com nota fiscal) e peça para indicar o canal para 2 colegas de trabalho hoje.",
        "Bom dia de curadoria real: lembrar que dinheiro economizado fica no bolso de quem compara — peça pra salvar quem odeia pagar caro indicando o canal.",
    ],
    "tarde": [
        "Pausa do almoço: horário em que todo mundo olha o celular — mostre para quem o garimpo ajuda (casa, ferramentas, dia a dia) e peça para encaminhar o canal no grupo da família.",
        "Boa tarde transparente (Vai Fundo!): lembre que você não paga um centavo a mais pelos links oficiais aqui e que cada indicação ajuda a manter a curadoria gratuita viva sem spam.",
        "Meio do dia com critério: agradeça a confiança na seleção (se não compensa de verdade, nem postamos) e convide cada membro a trazer 1 ou 2 pessoas que valorizam compra segura.",
    ],
    "noite": [
        "Boa noite antes das 22h (silêncio noturno): agradeça pelo dia juntos, reforce o filtro honesto do canal e peça para mandar para aquele amigo que sempre paga caro por preguiça de pesquisar.",
        "Fechando o expediente (Satisfação Garantida): lembre que confiança vale mais que qualquer post apressado — só entram ofertas conferidas de lojas oficiais — e peça aquela indicação limpa.",
        "Boa noite com propósito: obrigado a quem fortalece o Achados Magnum desde cedo — indique o canal para 2 amigos e amanhã às 07h voltamos.",
    ],
}

FALLBACKS_COMUNIDADE = {
    "manha": [
        "☀️ Bom dia no café!\n\nAqui no Achados Magnum a regra é clara: se o produto não presta ou o desconto é maquiado, fica de fora. Só entram links conferidos de lojas oficiais, com nota fiscal e zero spam.\n\nManda esse canal pra aquela 1 pessoa da família que vive pagando caro sem pesquisar!",
        "☀️ Bom dia e ótima jornada!\n\nObrigado por construir esse canal com a gente desde o começo. Se uma oferta já te ajudou a decidir melhor e economizar, indica o Achados Magnum para 2 amigos que odeiam rasgar dinheiro!",
    ],
    "tarde": [
        "🌤️ Pausa do almoço!\n\nÉ nessa hora que muita gente fecha compra no impulso e paga o dobro. Aqui você recebe só achado real de loja oficial — testado no critério para valer cada centavo.\n\nEncaminha esse canal para um colega ou amigo que está pesquisando ferramenta, eletro ou utilidades esta semana!",
        "🌤️ Boa tarde, turma!\n\nVocê não paga nada a mais pelos links oficiais aqui e ajuda nosso trabalho gratuito a crescer sem spam. Manda o Achados Magnum para 2 pessoas que precisam economizar de verdade!",
    ],
    "noite": [
        "🌙 Boa noite, turma!\n\nÀs 22h entramos em silêncio total até as 07h para respeitar seu descanso. Aqui só entra oferta de loja oficial que realmente compensa. Antes de fechar o celular, encaminha esse canal para aquele amigo que sempre paga preço cheio!",
        "🌙 Encerrando o dia com gratidão!\n\nConfiança é tudo: preferimos deixar uma oferta de fora do que indicar coisa ruim. Indique o Achados Magnum para 2 pessoas hoje e amanhã às 07h estamos de volta!",
    ],
}

_boot_seed = int(time.time() // 1800)
_ciclo_contador = _boot_seed
_fonte_cursor = _boot_seed * 3
_lock_execucao = threading.Lock()
_scraper_cooldown_ate = 0.0
_gemini_cooldown_ate: Dict[str, float] = {}
_status_runtime = {
    "versao": BOT_VERSAO,
    "boot_brt": "",
    "ultimo_ciclo_brt": "",
    "ultimo_status": "iniciando",
    "ultimo_erro": "nenhum",
    "ultimo_erro_scraper": "nenhum",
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
            "gatilho_pos_almoco_enviado": False,
            "enquete_dia_enviada": False,
        }
        salvar_json(SLOTS_DIA_PATH, estado)
    estado.setdefault("tentativas_oferta", {})
    estado.setdefault("radar_privado_tentativas", {"count": 0, "ultimo_ts": 0})
    estado.setdefault("gatilho_pos_almoco_enviado", False)
    estado.setdefault("enquete_dia_enviada", False)
    return estado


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


def descrever_regra_100(produto: dict) -> Dict[str, str]:
    """Regra dos 100 (Contágio): < R$ 100 destaca % OFF; >= R$ 100 destaca economia em R$."""
    preco = float(produto.get("preco") or 0)
    preco_antigo = produto.get("preco_antigo")
    desconto = int(produto.get("desconto") or 0)
    preco_fmt = formatar_brl(preco)

    if preco_antigo and preco_antigo > preco and desconto > 0:
        economia = preco_antigo - preco
        antigo_fmt = formatar_brl(preco_antigo)
        econ_fmt = formatar_brl(economia)
        if preco < 100.0:
            destaque = f"-{desconto}% OFF (Economia de {econ_fmt})"
            bloco_tg = (
                f"<s>De: {antigo_fmt}</s>\n"
                f"💰 <b>Por: {preco_fmt}</b>  🔥 <b>-{desconto}% OFF</b>\n"
                f"📉 <i>Economia de {econ_fmt}</i>"
            )
            bloco_zap = (
                f"~De: {antigo_fmt}~\n"
                f"💰 *Por: {preco_fmt}* (-{desconto}% OFF · Economia de {econ_fmt})"
            )
        else:
            destaque = f"Economize {econ_fmt} (-{desconto}% OFF)"
            bloco_tg = (
                f"<s>De: {antigo_fmt}</s>\n"
                f"💰 <b>Por: {preco_fmt}</b>\n"
                f"💸 <b>Economize {econ_fmt}</b> <i>(-{desconto}% OFF)</i>"
            )
            bloco_zap = (
                f"~De: {antigo_fmt}~\n"
                f"💰 *Por: {preco_fmt}*\n"
                f"💸 *Economize {econ_fmt}* _(-{desconto}% OFF)_"
            )
        return {
            "destaque": destaque,
            "tg": bloco_tg,
            "zap": bloco_zap,
            "economia_fmt": econ_fmt,
        }

    return {
        "destaque": f"Por {preco_fmt} na loja oficial",
        "tg": f"💰 <b>Por: {preco_fmt}</b>",
        "zap": f"💰 *Por: {preco_fmt}*",
        "economia_fmt": "",
    }


def extrair_beneficios_texto(card_text: str, divisao_nome: str = "") -> dict:
    """Extrai sinais REAIS de logistica/confianca do card sem inventar frete gratis."""
    txt = " ".join((card_text or "").split())
    low = txt.lower()
    badges = []
    boost = 0

    if re.search(r"cupom|aplicar\s+cupom", low):
        badges.append("🎟️ Cupom na página")
        boost += 10
    elif re.search(r"(?:no|via|desconto\s+no)\s+pix|\bpix\b", low):
        badges.append("⚡ Desconto no Pix")
        boost += 10

    if re.search(r"\bprime\b", low):
        badges.append("⚡ Prime / Envio Rápido")
        boost += 8
    elif re.search(r"\b(?:full|chega\s+amanh[aã]|envio\s+r[aá]pido|entrega\s+r[aá]pida)\b", low):
        badges.append("⚡ Envio Full / Rápido")
        boost += 8
    elif re.search(r"(?:frete|entrega)\s+gr[aá]tis", low):
        badges.append("🚚 Frete Grátis")
        boost += 8

    nota_detectada = None
    for padrao in (
        r"(\d[.,]\d)\s*(?:de\s*5|/\s*5|estrelas?|★)",
        r"(?:nota|avalia[cç][aã]o)\s*[:\-]?\s*(\d[.,]\d)",
    ):
        m_nota = re.search(padrao, low)
        if m_nota:
            try:
                val = float(m_nota.group(1).replace(",", "."))
                if 4.5 <= val <= 5.0:
                    nota_detectada = val
                    break
            except ValueError:
                pass

    if nota_detectada is not None:
        nota_fmt = f"{nota_detectada:.1f}".replace(".", ",")
        badges.append(f"⭐ Nota {nota_fmt}/5")
        boost += 6

    if re.search(r"sem\s+juros|s/\s*juros", low):
        badges.append("💳 Parcela s/ juros")
        boost += 3

    peso_80_20 = PESO_DIVISAO_80_20.get(divisao_nome, 0)
    resumo = " · ".join(badges) if badges else "🛡️ Garantia: Loja oficial com nota fiscal"

    return {
        "badges": badges,
        "resumo": resumo,
        "score_bonus": boost + peso_80_20,
        "peso_80_20": peso_80_20,
        "tem_sinal_real": bool(badges),
    }


def formatar_beneficios_card(produto: dict) -> str:
    resumo = (produto.get("beneficios_resumo") or "").strip()
    if resumo:
        return resumo
    badges = produto.get("beneficios") or []
    if badges:
        return " · ".join(badges)
    return "🛡️ Garantia: Loja oficial com nota fiscal"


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
        if val.startswith("http") and not any(x in val.lower() for x in ("base64", "transparent-pixel", "sprite", ".svg")):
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


def montar_url_compartilhar(titulo: str, texto: str) -> str:
    return (
        f"{RENDER_URL}/compartilhar?"
        f"titulo={quote(titulo[:80], safe='')}&texto={quote(texto[:600], safe='')}"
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
    global _scraper_cooldown_ate
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8",
    }

    agora_ts = time.time()
    if SCRAPER_API_KEY and agora_ts >= _scraper_cooldown_ate:
        try:
            params = {
                "api_key": SCRAPER_API_KEY,
                "url": url,
                "country_code": "br",
            }
            if render_js:
                params["render"] = "true"
            resp = requests.get("https://api.scraperapi.com", params=params, timeout=50 if render_js else 35)
            if resp.status_code == 200 and len(resp.text) > 1500:
                _status_runtime["ultimo_erro_scraper"] = "nenhum"
                return resp.text
            msg = f"ScraperAPI HTTP {resp.status_code} (len={len(resp.text)})"
            _status_runtime["ultimo_erro_scraper"] = msg
            if resp.status_code in (401, 403):
                _scraper_cooldown_ate = time.time() + COOLDOWN_SCRAPER_403_SEG
                log(f"[SCRAPERAPI] {msg} -> pausa automatica de 30 min, usando HTTP direto.")
            else:
                _status_runtime["ultimo_erro"] = msg
                log(f"[SCRAPERAPI] {msg} (render={render_js}) para {url[:60]}")
        except Exception as e:
            msg = f"ScraperAPI erro: {e}"
            _status_runtime["ultimo_erro_scraper"] = msg
            _status_runtime["ultimo_erro"] = msg
            log(f"[SCRAPERAPI] Erro: {e}")

    if not render_js:
        try:
            resp = requests.get(url, headers=headers, timeout=25)
            if resp.status_code == 200 and len(resp.text) > 1500:
                return resp.text
            log(f"[HTTP] Status {resp.status_code} (len={len(resp.text)}) para {url[:60]}")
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
        benef = extrair_beneficios_texto(card.get_text(" ", strip=True), divisao["nome"])

        score = 10 + min(desconto, 50) + benef["score_bonus"]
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
                "beneficios": benef["badges"],
                "beneficios_resumo": benef["resumo"],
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
        benef = extrair_beneficios_texto(card.get_text(" ", strip=True), divisao["nome"])
        score = 20 + (15 if preco_atual <= TICKET_CURVA_A else 5) + benef["score_bonus"]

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
                "beneficios": benef["badges"],
                "beneficios_resumo": benef["resumo"],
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
# RADAR PRIVADO (MERCADO LIVRE + MAGALU + SHOPEE)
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
        benef = extrair_beneficios_texto(card.get_text(" ", strip=True), "Radar Privado")
        score = 12 + min(desconto, 50) + benef["score_bonus"]
        if TICKET_MINIMO <= preco_atual <= TICKET_CURVA_A:
            score += 15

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
                "beneficios": benef["badges"],
                "beneficios_resumo": benef["resumo"],
                "score": score,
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
        benef = extrair_beneficios_texto(card.get_text(" ", strip=True), "Radar Privado")
        score = 12 + min(desconto, 50) + benef["score_bonus"]
        if TICKET_MINIMO <= preco_atual <= TICKET_CURVA_A:
            score += 15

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
                "beneficios": benef["badges"],
                "beneficios_resumo": benef["resumo"],
                "score": score,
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
        benef = extrair_beneficios_texto(texto, "Radar Privado")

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
                "beneficios": benef["badges"],
                "beneficios_resumo": benef["resumo"],
                "score": 10 + benef["score_bonus"],
            }
        )

    log(f"[SHOPEE] validas={len(resultados)}")
    return resultados


# ==============================================================================
# COPYWRITING PERSUASIVO (12 LIVROS + SEBRAE · GEMINI 4 HYDROGEN)
# ==============================================================================
def chamar_gemini(prompt: str, max_tokens: int = 900) -> str:
    if not GEMINI_API_KEY:
        return ""

    modelos = [
        ("gemini-4-hydrogen", {"thinkingLevel": "LOW"}),
        ("gemini-3.5-flash-lite", {"thinkingLevel": "MINIMAL"}),
    ]

    agora_ts = time.time()
    for modelo, thinking_cfg in modelos:
        if agora_ts < _gemini_cooldown_ate.get(modelo, 0.0):
            continue
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "thinkingConfig": thinking_cfg,
            },
        }
        try:
            resp = requests.post(url, json=payload, timeout=20)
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
                msg = f"Gemini ({modelo}) HTTP {resp.status_code}: {resp.text[:140]}"
                if resp.status_code == 429:
                    _gemini_cooldown_ate[modelo] = time.time() + COOLDOWN_GEMINI_429_SEG
                    log(f"[GEMINI] {modelo} bateu 429 -> pulando por 15 min para fallback rapido.")
                else:
                    _status_runtime["ultimo_erro"] = msg
                    log(f"[GEMINI] {msg}")
        except Exception as e:
            msg = f"Gemini ({modelo}) erro: {e}"
            _status_runtime["ultimo_erro"] = msg
            log(f"[GEMINI] {msg}")

    return ""


def gerar_gancho_oferta(produto: dict) -> str:
    estrategia = random.choice(ESTRATEGIAS_PERSUASAO_OFERTA)
    sinais = formatar_beneficios_card(produto)
    prompt = (
        "Você é o estrategista e curador do canal 'Achados Magnum'.\n"
        "Escreva 1 a 2 frases curtas e diretas (máximo 24 palavras) deixando claro PARA QUEM esse item serve e POR QUE compensa na prática.\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- Seja honesto e prático: foque em utilidade real, loja oficial com nota fiscal e economia sem pagar caro à toa.\n"
        "- NÃO cite preços, porcentagens, números nem valores em 'R$' (o bloco da Regra dos 100 já vai abaixo).\n"
        "- NÃO invente frete grátis se não estiver nos sinais detectados abaixo.\n"
        "- NÃO cite 'Telegram' nem 'WhatsApp'. Sem mentiras, sem 'últimas unidades' falso, sem hashtags.\n"
        "- Linguagem popular do Brasil, humana, direta e sem cara de panfleto.\n"
        f"- Ângulo obrigatório: {estrategia}\n"
        f"Produto: {produto['titulo']}\n"
        f"Loja oficial: {produto['loja']}\n"
        f"Sinais reais detectados: {sinais}"
    )
    txt = chamar_gemini(prompt, max_tokens=500)
    if txt:
        return txt.replace('"', "").replace("*", "").strip()[:200]

    fallbacks = [
        "Resolve a rotina sem dor de cabeça: para quem quer durabilidade com garantia real de loja oficial.",
        "Curadoria limpa para parar de pagar preço cheio — manda pra quem também está pesquisando isso.",
        "Se não prestasse ficava de fora: ótimo custo-benefício em loja oficial com nota fiscal.",
        "Daquelas compras certas que compensam rápido no uso diário e evitam desperdício de dinheiro.",
    ]
    return random.choice(fallbacks)


def gerar_mensagem_comunidade(periodo: str) -> str:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "dia produtivo")
    tema = random.choice(TEMAS_COMUNIDADE[periodo])

    prompt = (
        "Você escreve para o CANAL 'Achados Magnum' aplicando Contágio, Tribos, Vai Fundo! e Satisfação Garantida.\n"
        "Escreva uma mensagem INÉDITA e curta em português do Brasil (máximo 4 linhas curtas, tom humano, direto, transparente e sem cara de propaganda).\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. Comece ancorando na saudação e na rotina real do horário (café, almoço, fim de tarde, fim do expediente).\n"
        "2. Dê prova real de confiança e transparência: aqui só entram ofertas conferidas de lojas oficiais (Amazon, Mercado Livre, Shopee, Magalu, Loja do Mecânico) — se não presta ou o preço é maquiado, fica de fora.\n"
        "3. Aponte PARA QUEM específico encaminhar (ex.: 'para aquele amigo da família que sempre paga caro por preguiça de pesquisar').\n"
        "4. Refira-se ao Achados Magnum SEMPRE como 'canal' (NUNCA use a palavra 'grupo').\n"
        "5. NÃO cite os nomes 'Telegram' nem 'WhatsApp' nem use asteriscos.\n"
        f"Rotina de hoje ({hoje.strftime('%d/%m')}): {clima}\n"
        f"Ângulo deste disparo: {tema}"
    )
    txt = chamar_gemini(prompt, max_tokens=700)
    if txt and len(txt) > 40:
        return txt.replace("**", "").strip()

    idx_dia = (hoje.timetuple().tm_yday + (0 if periodo == "manha" else 1 if periodo == "tarde" else 2)) % len(FALLBACKS_COMUNIDADE[periodo])
    return FALLBACKS_COMUNIDADE[periodo][idx_dia]


def gerar_gatilho_pos_almoco() -> str:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "pausa pós-almoço")
    prompt = (
        "Escreva uma mensagem curta de pós-almoço (máximo 4 linhas) para o CANAL 'Achados Magnum'.\n"
        "APLIQUE CONTÁGIO + TRIBOS + SATISFAÇÃO GARANTIDA + EVERYTHING STORE:\n"
        "1. Conecte com a rotina pós-almoço do brasileiro (hora em que o pessoal abre loja no celular e paga caro por impulso).\n"
        "2. Reforce curadoria honesta (Momento Aha): se o item não presta ou o desconto é falso, nem postamos — só entram lojas oficiais com nota fiscal e garantia.\n"
        "3. Moeda Social + alvo específico: peça para mandar o canal pra aquela 1 pessoa da família ou amigo que sempre compra no susto sem pesquisar antes.\n"
        "4. Chame SEMPRE de 'canal' (NUNCA de 'grupo'). NÃO cite WhatsApp nem Telegram no texto. Sem asteriscos.\n"
        f"Contexto do dia ({hoje.strftime('%d/%m')}): {clima}"
    )
    txt = chamar_gemini(prompt, max_tokens=600)
    if txt and len(txt) > 40:
        return txt.replace("**", "").strip()

    return (
        "Depois do almoço é a hora em que mais gente compra no impulso e paga o dobro do preço. "
        "Aqui no Achados Magnum só entra oferta conferida de loja oficial (Amazon, Mercado Livre, Shopee, Magalu e Loja do Mecânico), sem golpe e sem spam.\n\n"
        "Manda esse canal para aquela 1 pessoa da sua família ou amigo que sempre fecha compra sem pesquisar antes — você ajuda ela a economizar hoje."
    )


def gerar_pauta_video_15s_estruturada(produto: dict) -> Dict[str, str]:
    preco_int = int(round(produto["preco"]))
    titulo_curto = " ".join(produto["titulo"].split()[:6])
    regra100 = descrever_regra_100(produto)
    chamada_economia = regra100["destaque"]

    prompt = (
        "Crie os 4 textos curtos para um vídeo vertical de 15 segundos (Reels/TikTok/Shorts) aplicando One Million Followers (80/20 + shareability), Contágio (Regra dos 100) e Foco em Decisão (para quem serve + por que compensa).\n"
        f"Produto: {produto['titulo']}\n"
        f"Preço atual: {formatar_brl(produto['preco'])} ({produto['loja']})\n"
        f"Destaque pela Regra dos 100: {chamada_economia}\n"
        f"Sinais reais: {formatar_beneficios_card(produto)}\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "- NÃO use asteriscos (*), nem colchetes, nem marcas de tempo tipo '0-3s'.\n"
        "- TELA (0–2s): gancho de interrupção de rolagem (choque de preço ou erro que faz pagar o dobro), máximo 7 palavras em MAIÚSCULAS.\n"
        "- FALA: parágrafo corrido natural (até 48 palavras) explicando PARA QUEM serve e POR QUE compensa (80% utilidade/economia real pela Regra dos 100 + loja oficial com garantia, 20% chamada para o 1º comentário e link na bio).\n"
        "- LEG: legenda que incentiva encaminhar pra alguém específico + cita @achadosmagnum + 2 hashtags.\n"
        "- COMENT: 1º comentário fixado conduzindo com clareza para clicar na foto e pegar o link oficial no canal @achadosmagnum.\n"
        "- Responda EXATAMENTE nestas 4 linhas:\n"
        "TELA: ...\n"
        "FALA: ...\n"
        "LEG: ...\n"
        "COMENT: ..."
    )
    bruto = chamar_gemini(prompt, max_tokens=950)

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
        tela = f"SEGURA O CARTÃO: {titulo_curto.upper()}!"
    if len(fala) < 35:
        fala = (
            f"Ia pagar o dobro nisso aqui? Achei {titulo_curto} direto na loja oficial por {preco_int} reais "
            f"({chamada_economia}), com nota fiscal e garantia. Manda pra quem tá precisando e pega o link no "
            f"primeiro comentário ou no topo da bio!"
        )
    if len(legenda) < 25:
        legenda = (
            f"Envia esse vídeo pra quem sempre paga mais caro por preguiça de pesquisar! "
            f"Link oficial fixado no canal @achadosmagnum (topo da bio e 1° comentário). #achados #economiareal"
        )
    if len(comentario) < 20:
        comentario = (
            f"Quer conferir {titulo_curto} direto na loja oficial com garantia? Toca na minha foto e entra no link "
            f"fixado do canal @achadosmagnum!"
        )

    return {
        "tela": tela,
        "fala": fala,
        "legenda": legenda,
        "comentario": comentario,
    }


def gerar_kit_atracao(tema: str) -> Dict[str, str]:
    alvo = tema.strip() or "ofertas de casa, ferramentas e eletrônicos"
    prompt = (
        "Você é o estrategista do Achados Magnum (Contágio + One Million Followers + Vai Fundo! + Cauda Longa + Tribos).\n"
        f"Tema/Nicho foco de hoje: {alvo}\n"
        "Crie 4 textos curtos em português do Brasil sem asteriscos (*), sem aspas e sem cara de spam:\n"
        "1. FB_POST: Post curto de ajuda genuína para grupo do Facebook SEM NENHUM LINK no texto (evitar bloqueio), explicando um critério prático de compra ou erro comum + Regra dos 100, pedindo pra comentarem 'EU QUERO' ou verem o 1º comentário.\n"
        "2. FB_COMENT: Texto do 1º comentário do Facebook entregando acesso seguro ao Canal WhatsApp e Canal Telegram.\n"
        "3. REELS_COMENT: Comentário útil que entrega valor primeiro em vídeos do Reels/TikTok desse nicho específico (Cauda Longa) atraindo curiosos sem cara de propaganda.\n"
        "4. PARCERIA_DM: Mensagem curta e humana (Vai Fundo! — 1-a-1) propondo troca de indicação limpa (share-for-share) para uma micro-página do nicho.\n"
        "Responda EXATAMENTE com os rótulos FB_POST:, FB_COMENT:, REELS_COMENT:, PARCERIA_DM:"
    )
    bruto = chamar_gemini(prompt, max_tokens=950)

    def _limpar(s: str) -> str:
        return " ".join(s.replace("*", "").replace("`", "").strip().split())

    fb_post = ""
    fb_coment = ""
    reels_coment = ""
    parceria_dm = ""

    if bruto:
        m1 = re.search(r"FB_POST:\s*(.+?)(?=\n\s*FB_COMENT:|\Z)", bruto, re.S)
        m2 = re.search(r"FB_COMENT:\s*(.+?)(?=\n\s*REELS_COMENT:|\Z)", bruto, re.S)
        m3 = re.search(r"REELS_COMENT:\s*(.+?)(?=\n\s*PARCERIA_DM:|\Z)", bruto, re.S)
        m4 = re.search(r"PARCERIA_DM:\s*(.+)", bruto, re.S)
        if m1:
            fb_post = _limpar(m1.group(1))
        if m2:
            fb_coment = _limpar(m2.group(1))
        if m3:
            reels_coment = _limpar(m3.group(1))
        if m4:
            parceria_dm = _limpar(m4.group(1))

    if len(fb_post) < 25:
        fb_post = (
            f"Quase paguei o dobro pesquisando {alvo} ontem até conferir a queda de preço direto em loja oficial "
            f"(com nota fiscal e garantia). Se você também odeia pagar preço cheio, comenta EU QUERO ou olha o 1º comentário."
        )
    if len(fb_coment) < 25:
        fb_coment = (
            f"Pra não lotar aqui de link, deixei o acesso direto no nosso Canal gratuito de lojas oficiais:\n"
            f"WhatsApp: {CANAL_WHATSAPP_URL}\nTelegram: {CANAL_TELEGRAM_URL}"
        )
    else:
        if "http" not in fb_coment:
            fb_coment += f" | WhatsApp: {CANAL_WHATSAPP_URL} | Telegram: {CANAL_TELEGRAM_URL}"

    if len(reels_coment) < 20:
        reels_coment = (
            f"Dica boa: antes de comprar {alvo}, confere sempre em loja oficial — essa semana mesmo apareceu com "
            f"economia de mais de cem reais lá no @achadosmagnum."
        )
    if len(parceria_dm) < 25:
        parceria_dm = (
            f"Oi! Curti muito seu conteúdo sobre {alvo}. Toco um canal gratuito de achados só de lojas oficiais "
            f"(Amazon, ML, Shopee, Magalu) sem spam. Bora fazer uma indicação mútua limpa essa semana? Eu recomendo sua página lá e você indica a nossa."
        )

    return {
        "fb_post": fb_post,
        "fb_coment": fb_coment,
        "reels_coment": reels_coment,
        "parceria_dm": parceria_dm,
    }


def gerar_scripts_atendimento_sebrae(assunto: str) -> Dict[str, str]:
    alvo = assunto.strip() or "produto da oferta"
    prompt = (
        "Você adapta a 'Biblioteca de Scripts do Sebrae' + 'Satisfação Garantida' (Efeito Pizza / Poder de Um) para o atendente do 'Achados Magnum' vender no WhatsApp/Direct/comentários.\n"
        f"Produto ou dúvida do cliente: {alvo}\n"
        "REGRAS: Português natural do Brasil, sem asteriscos (*), transparência radical (nunca empurrar item ruim ou caro demais), conduzindo até a melhor compra em loja oficial.\n"
        "Responda EXATAMENTE com estes 5 rótulos (máximo 2-3 frases por bloco):\n"
        "1_ABERTURA: Acolher pelo 'Poder de Um' sem jogar link seco, perguntando uso real/faixa de preço ou necessidade.\n"
        "2_VALOR: Sustentar valor e honestidade (para quem serve, nota fiscal, garantia e economia real).\n"
        "3_OBJECOES: Resposta leve para 'vou pensar' ou 'tá caro' identificando se o freio é orçamento, prazo ou dúvida (oferecendo alternativa mais honesta se existir).\n"
        "4_FECHAMENTO: Resumir combinado e pedir confirmação pro próximo passo (mandar o link oficial).\n"
        "5_RETOMADA: Retomada leve 1-2 dias depois sem pressão ('você viu?') já convidando pro Canal se quiser acompanhar quedas de preço."
    )
    bruto = chamar_gemini(prompt, max_tokens=1000)

    def _limpar(s: str) -> str:
        return " ".join(s.replace("*", "").replace("`", "").strip().split())

    blocos = {
        "abertura": "",
        "valor": "",
        "objecoes": "",
        "fechamento": "",
        "retomada": "",
    }

    if bruto:
        m1 = re.search(r"1_ABERTURA:\s*(.+?)(?=\n\s*2_VALOR:|\Z)", bruto, re.S)
        m2 = re.search(r"2_VALOR:\s*(.+?)(?=\n\s*3_OBJECOES:|\Z)", bruto, re.S)
        m3 = re.search(r"3_OBJECOES:\s*(.+?)(?=\n\s*4_FECHAMENTO:|\Z)", bruto, re.S)
        m4 = re.search(r"4_FECHAMENTO:\s*(.+?)(?=\n\s*5_RETOMADA:|\Z)", bruto, re.S)
        m5 = re.search(r"5_RETOMADA:\s*(.+)", bruto, re.S)
        if m1:
            blocos["abertura"] = _limpar(m1.group(1))
        if m2:
            blocos["valor"] = _limpar(m2.group(1))
        if m3:
            blocos["objecoes"] = _limpar(m3.group(1))
        if m4:
            blocos["fechamento"] = _limpar(m4.group(1))
        if m5:
            blocos["retomada"] = _limpar(m5.group(1))

    if len(blocos["abertura"]) < 20:
        blocos["abertura"] = (
            f"Oi! Vi seu interesse em {alvo}. Me conta: você já tem um modelo certo em mente ou quer o melhor custo-benefício de loja oficial hoje?"
        )
    if len(blocos["valor"]) < 20:
        blocos["valor"] = (
            f"Nesse caso de {alvo}, a vantagem é pegar direto em loja oficial (Amazon, Mercado Livre, Shopee ou Magalu), "
            f"com nota fiscal, garantia e economia real em relação ao preço comum. Faz sentido pra o que você precisa?"
        )
    if len(blocos["objecoes"]) < 20:
        blocos["objecoes"] = (
            f"Sem problema! Só pra eu te ajudar certinho com {alvo}: o que pesa mais hoje pra decidir é o valor total, o parcelamento/prazo ou alguma dúvida técnica?"
        )
    if len(blocos["fechamento"]) < 20:
        blocos["fechamento"] = (
            f"Fechado! Então ficou {alvo} com entrega direto pela loja oficial e garantia. Se estiver ok pra você, o próximo passo é só abrir o link oficial e ver o frete no seu CEP. Posso te mandar agora?"
        )
    if len(blocos["retomada"]) < 20:
        blocos["retomada"] = (
            f"Oi! Lembrei da sua procura por {alvo} e passei sem compromisso: ainda faz sentido pra você ou já resolveu? Se quiser continuar recebendo achados reais assim sem spam, entra no nosso Canal: {CANAL_WHATSAPP_URL}"
        )

    return blocos


# ==============================================================================
# ENVIO TELEGRAM UNIFICADO (CANAL & PRIVADO + REGRA DOS 100 + /COMPARTILHAR)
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


def _enviar_comunidade_texto(texto_puro: str, chat_id: str, titulo_share: str = "Convite Achados Magnum") -> bool:
    texto_html = (
        html.escape(texto_puro)
        + "\n\n<i>🔥 Achados Magnum — Ofertas de Lojas Oficiais</i>\n"
        + f"📲 <a href=\"{html.escape(CANAL_WHATSAPP_URL, quote=True)}\">Canal WhatsApp</a> · "
        + f"✈️ <a href=\"{html.escape(CANAL_TELEGRAM_URL, quote=True)}\">Canal Telegram</a>"
    )

    url_compartilhar = montar_url_compartilhar(titulo_share, texto_puro)
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "🚀 INDICAR CANAL (WHATS / INSTA / REDES)", "url": url_compartilhar},
            ]
        ]
    }

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": texto_html,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


def enviar_mensagem_comunidade_canal(periodo: str) -> bool:
    texto_puro = gerar_mensagem_comunidade(periodo)
    return _enviar_comunidade_texto(texto_puro, CANAL_ID, f"Achados Magnum ({periodo})")


def _montar_texto_whatsapp_oferta(produto: dict, gancho: str) -> str:
    regra = descrever_regra_100(produto)
    benef_txt = formatar_beneficios_card(produto)
    return (
        f"{produto['emoji']} *{produto['titulo'][:110]}*\n\n"
        f"{gancho[:180]}\n\n"
        f"{benef_txt}\n"
        f"{regra['zap']}\n"
        f"🏪 Loja Oficial: {produto['loja']} _(nota e garantia)_\n\n"
        f"👉 {produto['link']}\n\n"
        f"📲 Canal WhatsApp: {CANAL_WHATSAPP_URL}\n"
        f"🔥 _Achados Magnum — Curadoria Honesta_"
    )


def enviar_card_oferta(chat_id: str, produto: dict) -> bool:
    gancho = gerar_gancho_oferta(produto)
    titulo_esc = html.escape(produto["titulo"])
    gancho_esc = html.escape(gancho)
    loja_esc = html.escape(produto["loja"])
    link_esc = html.escape(produto["link"], quote=True)
    regra = descrever_regra_100(produto)
    benef_esc = html.escape(formatar_beneficios_card(produto))

    legenda = (
        f"{produto['emoji']} <b>{titulo_esc}</b>\n\n"
        f"{gancho_esc}\n\n"
        f"<i>{benef_esc}</i>\n"
        f"{regra['tg']}\n"
        f"🏪 Loja Oficial: {loja_esc} <i>(nota fiscal e garantia)</i>\n\n"
        f"👉 <a href=\"{link_esc}\">GARANTIR OFERTA NA LOJA</a>\n\n"
        f"🔥 <i>Achados Magnum — Curadoria Honesta</i>"
    )
    if len(legenda) > 1020:
        legenda = legenda[:1015] + "..."

    texto_share_zap = _montar_texto_whatsapp_oferta(produto, gancho)
    url_compartilhar = montar_url_compartilhar(
        produto["titulo"][:60],
        f"{produto['titulo'][:100]} — {regra['destaque']} na {produto['loja']}. Link oficial: {produto['link']}",
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share_zap, safe='')}"},
                {"text": "✈️ TELEGRAM", "url": f"https://t.me/share/url?url={quote(produto['link'], safe='')}&text={quote(produto['titulo'][:120], safe='')}"},
            ],
            [
                {"text": "🚀 COMPARTILHAR EM OUTRAS REDES", "url": url_compartilhar},
            ],
        ]
    }

    if produto.get("imagem", "").startswith("http"):
        erro_anterior = _status_runtime.get("ultimo_erro", "nenhum")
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
        _status_runtime["ultimo_erro"] = erro_anterior
        log("[TELEGRAM] sendPhoto falhou -> enviando card via sendMessage.")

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
    regra = descrever_regra_100(produto)
    link_esc = html.escape(produto["link"], quote=True)

    if produto["preco"] >= TICKET_CURVA_A:
        motivo = f"Curva A de alto apelo — {regra['destaque']}"
    else:
        motivo = f"{regra['destaque']}"

    msg = (
        f"🎬 <b>PAUTA COMPLETA PARA VÍDEO (15s · REGRA 80/20)</b>\n"
        f"📌 Motivo: <b>{html.escape(motivo)}</b>\n"
        f"📦 {html.escape(produto['titulo'])}\n"
        f"🔗 <a href=\"{link_esc}\">Abrir oferta para gravar a tela</a>\n"
        f"<i>(Toque em qualquer bloco abaixo para copiar com 1 toque)</i>\n\n"
        f"📱 <b>TEXTO NA TELA (0–2s):</b>\n"
        f"<code>{html.escape(pauta['tela'])}</code>\n\n"
        f"🎙️ <b>FALA DE 15s (HISTÓRIA + ECONOMIA):</b>\n"
        f"<code>{html.escape(pauta['fala'])}</code>\n\n"
        f"📝 <b>LEGENDA (FOCO EM ENCAMINHAMENTO):</b>\n"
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


def enviar_boasvindas_admin() -> bool:
    texto_momento_aha = (
        "🔥 Bem-vindo ao Canal Achados Magnum!\n\n"
        "Aqui NÃO tem spam nem conversa solta. Nossa regra é simples: se não presta ou o preço é maquiado, fica de fora. "
        "Só entram ofertas reais de lojas oficiais (Amazon, Mercado Livre, Shopee, Magalu e Loja do Mecânico), com nota fiscal e garantia.\n\n"
        "💡 Deixe as notificações ativas no silencioso se preferir e confira antes de pagar o preço cheio em qualquer compra.\n"
        "📲 Mande esse Canal para 1 amigo que vive pagando caro sem pesquisar!"
    )
    msg = (
        "📌 <b>MENSAGEM 'MOMENTO AHA' PARA FIXAR NO TOPO DOS CANAIS</b>\n"
        "<i>(Toque abaixo para copiar e fixe no topo do Canal do WhatsApp e do Telegram — Hacking Growth)</i>\n\n"
        f"<code>{html.escape(texto_momento_aha)}</code>\n\n"
        f"📲 WhatsApp: <code>{html.escape(CANAL_WHATSAPP_URL)}</code>\n"
        f"✈️ Telegram: <code>{html.escape(CANAL_TELEGRAM_URL)}</code>"
    )
    return telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True}) is not None


def escolher_enquete_do_dia(dia_ref: Optional[datetime] = None) -> dict:
    dt = dia_ref or agora_brt()
    idx = dt.timetuple().tm_yday % len(ENQUETES_CANAL)
    return ENQUETES_CANAL[idx]


def enviar_enquete_canal(chat_id: str, enquete: Optional[dict] = None) -> bool:
    eq = enquete or escolher_enquete_do_dia()
    res = telegram_api(
        "sendPoll",
        {
            "chat_id": chat_id,
            "question": eq["pergunta"][:290],
            "options": [opt[:95] for opt in eq["opcoes"][:10]],
            "is_anonymous": True,
            "allows_multiple_answers": False,
            "type": "regular",
        },
    )
    return res is not None


def _gerar_resposta_garimpo_1a1(pedido: str, selecionados: List[dict]) -> str:
    resumo_itens = "\n".join(
        [
            f"- {p['loja']}: {p['titulo'][:90]} por {formatar_brl(p['preco'])} ({formatar_beneficios_card(p)}) | link: {p['link']}"
            for p in selecionados
        ]
    )
    prompt = (
        "Você atende um seguidor no WhatsApp/Direct aplicando 'Satisfação Garantida' (Poder de Um + Efeito Pizza) e 'The Everything Store' (foco em decisão honesta).\n"
        f"Pedido exato da pessoa: {pedido}\n"
        f"Melhores opções reais garimpadas agora:\n{resumo_itens}\n\n"
        "Escreva UMA resposta curta (máximo 5 linhas), calorosa e humana em pt-BR, SEM asteriscos (*), que:\n"
        "1. Agradeça pelo pedido e indique a melhor opção explicando PARA QUEM serve e POR QUE compensa (ou alerte com honestidade se houver detalhe de voltagem/uso).\n"
        "2. Entregue o link oficial direto da melhor opção.\n"
        "3. Convide de forma leve para acompanhar mais quedas reais no canal Achados Magnum (sem spam)."
    )
    txt = chamar_gemini(prompt, max_tokens=550)
    if txt and "http" in txt:
        return txt.replace("*", "").strip()

    melhor = selecionados[0]
    regra = descrever_regra_100(melhor)
    return (
        f"Oi! Garimpei seu pedido ({pedido}) direto nas lojas oficiais com nota fiscal e garantia. "
        f"Pelo custo-benefício real de hoje, a opção mais segura é {melhor['titulo'][:80]} na {melhor['loja']} "
        f"({regra['destaque']} — {formatar_beneficios_card(melhor)}).\n\n"
        f"Link oficial para conferir no seu CEP: {melhor['link']}\n\n"
        f"Se quiser continuar pegando achados honestos assim sem spam, acompanha nosso canal: {CANAL_WHATSAPP_URL}"
    )


def enviar_garimpo_sob_demanda(pedido: str) -> bool:
    if not ADMIN_CHAT_ID:
        return False
    alvo = pedido.strip()
    if len(alvo) < 3:
        telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": "🔎 Use: <code>/garimpo [o que a pessoa pediu]</code>\nEx.: <code>/garimpo parafusadeira bosch</code> ou <code>/garimpo air fryer 4 litros</code>",
                "parse_mode": "HTML",
            },
        )
        return False

    telegram_api(
        "sendMessage",
        {
            "chat_id": ADMIN_CHAT_ID,
            "text": f"🔎 <b>GARIMPO SOB DEMANDA (1-A-1)</b>\nBuscando <i>{html.escape(alvo)}</i> na Amazon, Mercado Livre e Magalu...",
            "parse_mode": "HTML",
        },
    )

    candidatos = []
    amz = raspar_url_amazon(f"https://www.amazon.com.br/s?k={quote(alvo)}&s=exact-aware-popularity-rank", DIVISOES[4])
    if amz:
        amz.sort(key=lambda x: x["score"], reverse=True)
        candidatos.append(amz[0])
    ml = raspar_mercado_livre_ofertas(alvo)
    if ml:
        ml.sort(key=lambda x: x.get("score", 0), reverse=True)
        candidatos.append(ml[0])
    mg = raspar_magalu_ofertas(alvo, permitir_render=True)
    if mg:
        mg.sort(key=lambda x: x.get("score", 0), reverse=True)
        candidatos.append(mg[0])

    if not candidatos:
        telegram_api(
            "sendMessage",
            {
                "chat_id": ADMIN_CHAT_ID,
                "text": f"⚠️ Não encontrei oferta elegível (>= R$ {TICKET_MINIMO:.0f}) para <i>{html.escape(alvo)}</i> agora. Tente um termo mais direto (ex.: <code>/garimpo furadeira wap</code>).",
                "parse_mode": "HTML",
            },
        )
        return False

    candidatos.sort(key=lambda x: x.get("score", 0), reverse=True)
    enviados = 0
    for item in candidatos[:3]:
        if enviar_card_oferta(ADMIN_CHAT_ID, item):
            enviados += 1
            time.sleep(1.5)

    resposta_1a1 = _gerar_resposta_garimpo_1a1(alvo, candidatos[:3])
    url_comp = montar_url_compartilhar(f"Garimpo: {alvo[:40]}", resposta_1a1)
    telegram_api(
        "sendMessage",
        {
            "chat_id": ADMIN_CHAT_ID,
            "text": (
                f"🤝 <b>RESPOSTA PRONTA 1-A-1 (PODER DE UM · 1 TOQUE PARA COPIAR):</b>\n\n"
                f"<code>{html.escape(resposta_1a1)}</code>"
            ),
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
            "reply_markup": {"inline_keyboard": [[{"text": "📲 ENVIAR PELO WHATSAPP / REDES", "url": url_comp}]]},
        },
    )
    return enviados > 0


def enviar_playbook_s24_admin() -> bool:
    if not ADMIN_CHAT_ID:
        return False
    msg = (
        f"📱 <b>PLAYBOOK DIÁRIO GALAXY S24 · 20 MINUTOS (R$ 0)</b>\n"
        f"<i>Rotina enxuta baseada nos 12 livros para crescer sem gastar 1 real:</i>\n\n"
        "☀️ <b>09h05 — Curadoria Rápida (3 min):</b>\n"
        "• Abra o /radar automático que já chegou no privado.\n"
        "• Toque em <b>📲 ENVIAR WHATSAPP</b> só no que você mesmo compraria (regra: se não presta, fica de fora).\n\n"
        "🌤️ <b>12h30 — Pausa do Almoço & Vídeo 15s (7 min):</b>\n"
        "• O bot dispara sozinho a <b>Enquete do Canal (12h)</b> e o <b>Gatilho (13:41)</b>.\n"
        "• Pegue a pauta do /video, grave a tela do S24 em 15s mostrando o preço oficial e cole Legenda + 1º Comentário no Reels/TikTok/Shorts.\n\n"
        "🎯 <b>16h00 — Atração Gratuita & Parceria (5 min):</b>\n"
        "• Rode <code>/atrair ferramentas</code> (ou o nicho do dia).\n"
        "• Poste o texto SEM link em 2 grupos do Facebook e cole o Canal só no 1º comentário.\n"
        "• Mande 1 DM de parceria limpa (share-for-share) pra uma micro-página.\n\n"
        "🤝 <b>19h30 — Poder de Um / Atendimento (5 min):</b>\n"
        "• Quem pediu produto no Direct/WhatsApp: rode <code>/garimpo [pedido]</code> e responda com 1 toque.\n"
        "• Se travar na dúvida, use <code>/atender [produto]</code> (Scripts Sebrae).\n\n"
        "😴 <b>22h00 — Silêncio Total:</b> O bot descansa em vigília para disparar às 07h00 em ponto."
    )
    return telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True}) is not None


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

                if texto.startswith("/start") or texto.startswith("/ajuda") or texto.startswith("/help"):
                    telegram_api(
                        "sendMessage",
                        {
                            "chat_id": ADMIN_CHAT_ID,
                            "text": (
                                f"🤖 <b>CENTRAL MAGNUM ({BOT_VERSAO})</b>\n"
                                "Comandos prontos no privado (toque para rodar):\n\n"
                                "🎯 <b>Crescimento, Comunidade & S24 (12 Livros):</b>\n"
                                "• /playbook — Rotina diária de 20 min no Galaxy S24 (R$ 0)\n"
                                "• /garimpo [pedido] — Garimpo sob demanda + resposta pronta 1-a-1\n"
                                "• /enquete — Prévia da enquete do dia (ou /enquete publicar)\n"
                                "• /atrair [tema] — Post FB sem link + 1º coment + Reels + DM 1-a-1\n"
                                "• /atender [produto] — 5 Scripts Sebrae + Poder de Um\n"
                                "• /boasvindas — Texto 'Momento Aha' pra fixar nos Canais\n"
                                "• /gatilho — Prévia do Gatilho pós-almoço + botão Redes\n\n"
                                "📦 <b>Ofertas & Vídeos:</b>\n"
                                "• /video [produto] — Roteiro 15s (Regra 80/20 + Regra dos 100)\n"
                                "• /radar [produto] — Garimpo Amazon + Magalu + ML\n"
                                "• /mecanico | /shopee | /ia | /status"
                            ),
                            "parse_mode": "HTML",
                        },
                    )
                elif texto.startswith("/boasvindas"):
                    enviar_boasvindas_admin()
                elif texto.startswith("/playbook"):
                    enviar_playbook_s24_admin()
                elif texto.startswith("/garimpo"):
                    pedido = texto_orig[8:].strip()
                    threading.Thread(target=enviar_garimpo_sob_demanda, args=(pedido,), daemon=True).start()
                elif texto.startswith("/enquete"):
                    arg = texto_orig[8:].strip().lower()
                    def _rodar_enquete(publicar=(arg in ("publicar", "canal", "enviar"))):
                        eq = escolher_enquete_do_dia()
                        if publicar:
                            if enviar_enquete_canal(CANAL_ID, eq):
                                est_eq = carregar_estado_dia()
                                est_eq["enquete_dia_enviada"] = True
                                salvar_json(SLOTS_DIA_PATH, est_eq)
                                telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "✅ Enquete do dia publicada no Canal Telegram!"})
                            else:
                                telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "❌ Falha ao publicar enquete no Canal."})
                        else:
                            enviar_enquete_canal(ADMIN_CHAT_ID, eq)
                            telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "👆 Prévia da enquete de hoje! Para mandar pro Canal agora, toque em /enquete publicar"})
                    threading.Thread(target=_rodar_enquete, daemon=True).start()
                elif texto.startswith("/atrair"):
                    tema = texto_orig[7:].strip()
                    def _rodar_atrair(t=tema):
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "🎯 Gerando kit de atração R$ 0 (Contágio + Tribos + One Million)..."})
                        kit = gerar_kit_atracao(t)
                        msg_kit = (
                            f"🎯 <b>KIT ATRAÇÃO R$ 0</b>{f' ({html.escape(t)})' if t else ''}\n"
                            "<i>(Toque em qualquer bloco para copiar com 1 toque)</i>\n\n"
                            "📘 <b>1. POST FACEBOOK (SEM LINK NO TEXTO):</b>\n"
                            f"<code>{html.escape(kit['fb_post'])}</code>\n\n"
                            "💬 <b>2. 1° COMENTÁRIO FACEBOOK (COM OS CANAIS):</b>\n"
                            f"<code>{html.escape(kit['fb_coment'])}</code>\n\n"
                            "🎬 <b>3. COMENTÁRIO ÚTIL EM REELS / TIKTOK VIRAIS:</b>\n"
                            f"<code>{html.escape(kit['reels_coment'])}</code>\n\n"
                            "🤝 <b>4. CONVITE 1-A-1 (SHARE-FOR-SHARE):</b>\n"
                            f"<code>{html.escape(kit['parceria_dm'])}</code>"
                        )
                        url_comp = montar_url_compartilhar("Atração Achados Magnum", kit["fb_post"] + "\n\n" + kit["fb_coment"])
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": msg_kit,
                                "parse_mode": "HTML",
                                "disable_web_page_preview": True,
                                "reply_markup": {"inline_keyboard": [[{"text": "🚀 ABRIR CENTRAL DE REDES", "url": url_comp}]]},
                            },
                        )
                    threading.Thread(target=_rodar_atrair, daemon=True).start()
                elif texto.startswith("/atender"):
                    assunto = texto_orig[8:].strip()
                    def _rodar_atender(a=assunto):
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "💼 Montando os 5 Scripts Sebrae para atendimento 1-a-1..."})
                        s = gerar_scripts_atendimento_sebrae(a)
                        msg_sebrae = (
                            f"💼 <b>SCRIPTS DE VENDA 1-A-1 (SEBRAE)</b>{f' — {html.escape(a)}' if a else ''}\n"
                            "<i>(Toque no passo que precisar para copiar na hora)</i>\n\n"
                            "1️⃣ <b>ABERTURA COM DIREÇÃO (sem jogar link seco):</b>\n"
                            f"<code>{html.escape(s['abertura'])}</code>\n\n"
                            "2️⃣ <b>SUSTENTAÇÃO DE VALOR (loja oficial e garantia):</b>\n"
                            f"<code>{html.escape(s['valor'])}</code>\n\n"
                            "3️⃣ <b>DESTRAVAR 'TÁ CARO / VOU PENSAR':</b>\n"
                            f"<code>{html.escape(s['objecoes'])}</code>\n\n"
                            "4️⃣ <b>FECHAMENTO COM PRÓXIMO PASSO:</b>\n"
                            f"<code>{html.escape(s['fechamento'])}</code>\n\n"
                            "5️⃣ <b>RETOMADA LEVE (1–2 dias depois + Canal):</b>\n"
                            f"<code>{html.escape(s['retomada'])}</code>"
                        )
                        telegram_api(
                            "sendMessage",
                            {
                                "chat_id": ADMIN_CHAT_ID,
                                "text": msg_sebrae,
                                "parse_mode": "HTML",
                                "disable_web_page_preview": True,
                            },
                        )
                    threading.Thread(target=_rodar_atender, daemon=True).start()
                elif texto.startswith("/gatilho"):
                    def _rodar_gatilho():
                        telegram_api("sendMessage", {"chat_id": ADMIN_CHAT_ID, "text": "🧠 Gerando prévia do gatilho pós-almoço..."})
                        txt = gerar_gatilho_pos_almoco()
                        _enviar_comunidade_texto(txt, ADMIN_CHAT_ID, "Gatilho Pós-Almoço (Canal)")
                    threading.Thread(target=_rodar_gatilho, daemon=True).start()
                elif texto.startswith("/radar"):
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
                    telegram_api(
                        "sendMessage",
                        {
                            "chat_id": ADMIN_CHAT_ID,
                            "text": (
                                f"📊 <b>STATUS MAGNUM ({agora})</b>\n"
                                f"Versão: <code>{BOT_VERSAO}</code>\n"
                                f"Ofertas postadas hoje: {est.get('slots_oferta')}\n"
                                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                                f"Enquete do dia (12h): {est.get('enquete_dia_enviada')}\n"
                                f"Gatilho pós-almoço: 13:41 BRT (enviado={est.get('gatilho_pos_almoco_enviado')})\n"
                                f"Pauta vídeo enviada: {est.get('pauta_video_enviada')}\n"
                                f"Radar privado enviado: {est.get('radar_privado_enviado')}\n"
                                f"Auto-ping 24h: {html.escape(_status_runtime.get('ultimo_ping', ''))}\n"
                                f"Último ciclo: {html.escape(_status_runtime.get('ultimo_status', ''))}\n"
                                f"Erro Scraper: {html.escape(_status_runtime.get('ultimo_erro_scraper', 'nenhum'))}\n"
                                f"Último erro: {html.escape(_status_runtime.get('ultimo_erro', 'nenhum'))}\n"
                                "Comandos: /start | /playbook | /garimpo | /enquete | /atrair | /atender | /boasvindas | /video | /radar | /gatilho | /ia | /mecanico | /shopee | /status"
                            ),
                            "parse_mode": "HTML",
                        },
                    )
        except Exception as e:
            _status_runtime["ultimo_erro"] = f"CMD erro: {e}"
            log(f"[ADMIN-CMD] Erro: {e}")
            time.sleep(5)


# ==============================================================================
# SERVIDOR HTTP HEALTH CHECK + CENTRAL MOBILE /COMPARTILHAR + AUTO-PING
# ==============================================================================
def _render_pagina_compartilhar(titulo: str, texto: str) -> str:
    texto_completo = (
        f"{texto.strip()}\n\n"
        "🔥 Achados Magnum — Ofertas de Lojas Oficiais\n"
        f"📲 Canal WhatsApp:\n{CANAL_WHATSAPP_URL}\n"
        f"✈️ Canal Telegram:\n{CANAL_TELEGRAM_URL}"
    )
    js_texto_completo = json.dumps(texto_completo, ensure_ascii=False)
    js_link_zap = json.dumps(CANAL_WHATSAPP_URL, ensure_ascii=False)
    js_link_tg = json.dumps(CANAL_TELEGRAM_URL, ensure_ascii=False)
    js_titulo = json.dumps(titulo, ensure_ascii=False)

    wa_href = f"https://wa.me/?text={quote(texto_completo, safe='')}"
    tg_href = f"https://t.me/share/url?url={quote(CANAL_TELEGRAM_URL, safe='')}&text={quote(texto[:450], safe='')}"
    fb_href = f"https://www.facebook.com/sharer/sharer.php?u={quote(CANAL_WHATSAPP_URL, safe='')}"
    th_href = f"https://www.threads.net/intent/post?text={quote(texto_completo[:480], safe='')}"
    x_href = f"https://twitter.com/intent/tweet?text={quote(texto[:220], safe='')}&url={quote(CANAL_WHATSAPP_URL, safe='')}"
    pin_href = f"https://pinterest.com/pin/create/button/?url={quote(CANAL_WHATSAPP_URL, safe='')}&description={quote(texto[:300], safe='')}"

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
  <title>Achados Magnum · Compartilhar</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; padding: 16px;
      background: #0b0d11; color: #f1f5f9;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    .wrap {{ max-width: 520px; margin: 0 auto; }}
    .eyebrow {{ color: #f59e0b; font-size: 12px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }}
    h1 {{ font-size: 22px; margin: 6px 0 14px; color: #ffffff; }}
    .preview {{
      background: #141821; border: 1px solid #262c3a; border-radius: 14px;
      padding: 14px; font-size: 14px; line-height: 1.5; color: #cbd5e1;
      white-space: pre-wrap; word-break: break-word; margin-bottom: 14px;
    }}
    .btn-primary {{
      width: 100%; padding: 15px 16px; border: 0; border-radius: 12px;
      background: #f59e0b; color: #090b0f; font-weight: 800; font-size: 15px;
      cursor: pointer; margin-bottom: 10px;
    }}
    .btn-secondary {{
      width: 100%; padding: 13px 16px; border: 1px solid #334155; border-radius: 12px;
      background: #141821; color: #f8fafc; font-weight: 700; font-size: 14px;
      cursor: pointer; margin-bottom: 10px;
    }}
    .btn-stories {{
      width: 100%; padding: 12px 16px; border: 1px solid #7c2d12; border-radius: 12px;
      background: #1c1310; color: #fdba74; font-weight: 700; font-size: 13px;
      cursor: pointer; margin-bottom: 16px;
    }}
    .toast {{
      display: none; text-align: center; padding: 10px; border-radius: 10px;
      background: #064e3b; color: #6ee7b7; font-size: 13px; font-weight: 600;
      margin-bottom: 14px;
    }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 16px; }}
    .card {{
      display: block; text-decoration: none; padding: 13px 12px; border-radius: 12px;
      background: #141821; border: 1px solid #262c3a; color: #f8fafc;
    }}
    .card.wa {{ border-color: #15803d; }}
    .card strong {{ display: block; font-size: 14px; margin-bottom: 3px; }}
    .card span {{ display: block; font-size: 12px; color: #94a3b8; }}
    .footer-links {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    .join {{
      display: block; text-align: center; text-decoration: none; padding: 12px;
      border-radius: 10px; background: #1e293b; color: #e2e8f0; font-size: 13px; font-weight: 700;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="eyebrow">ACHADOS MAGNUM · COMPARTILHAR</div>
    <h1>{html.escape(titulo)}</h1>
    <div class="preview">{html.escape(texto_completo)}</div>
    <div id="toast" class="toast">Copiado!</div>

    <button class="btn-primary" onclick="compartilharNativo()">📤 COMPARTILHAR NO CELULAR (TODAS AS REDES)</button>
    <button class="btn-secondary" onclick="copiar(TEXTO_COMPLETO, 'Texto completo e links copiados!')">📋 Copiar Texto e Links do Canal</button>
    <button class="btn-stories" onclick="copiar(LINK_ZAP, 'Só o link do WhatsApp copiado! Cole na figurinha LINK do Instagram Stories.')">🔗 Copiar Só Link do Canal (Stories Instagram)</button>

    <div class="grid">
      <a class="card wa" href="{html.escape(wa_href, quote=True)}"><strong>📲 WhatsApp</strong><span>Canal, Status ou amigos</span></a>
      <a class="card" href="{html.escape(tg_href, quote=True)}"><strong>✈️ Telegram</strong><span>Canais, grupos ou contatos</span></a>
      <a class="card" href="{html.escape(fb_href, quote=True)}" onclick="copiar(TEXTO_COMPLETO, 'Texto copiado! Cole no post ou 1° comentário.')"><strong>📘 Facebook</strong><span>Feed ou grupos</span></a>
      <a class="card" href="https://www.instagram.com/" onclick="copiar(LINK_ZAP, 'Link do Canal copiado! Use na figurinha de Link do Stories.')"><strong>📸 Instagram</strong><span>Stories (Link), Feed ou Reels</span></a>
      <a class="card" href="https://www.tiktok.com/" onclick="copiar(TEXTO_COMPLETO, 'Texto copiado! Cole na legenda ou comentário.')"><strong>🎵 TikTok</strong><span>Legenda ou comentário</span></a>
      <a class="card" href="{html.escape(th_href, quote=True)}"><strong>🧵 Threads</strong><span>Postagem direta</span></a>
      <a class="card" href="{html.escape(x_href, quote=True)}"><strong>🐦 X (Twitter)</strong><span>Postagem rápida</span></a>
      <a class="card" href="{html.escape(pin_href, quote=True)}"><strong>📌 Pinterest</strong><span>Pin com link</span></a>
    </div>

    <div class="footer-links">
      <a class="join" href="{html.escape(CANAL_WHATSAPP_URL, quote=True)}">📲 Entrar no WhatsApp</a>
      <a class="join" href="{html.escape(CANAL_TELEGRAM_URL, quote=True)}">✈️ Entrar no Telegram</a>
    </div>
  </div>
  <script>
    const TEXTO_COMPLETO = {js_texto_completo};
    const LINK_ZAP = {js_link_zap};
    const LINK_TG = {js_link_tg};
    const TITULO = {js_titulo};

    function mostrarToast(msg) {{
      var el = document.getElementById('toast');
      el.textContent = msg;
      el.style.display = 'block';
      setTimeout(function() {{ el.style.display = 'none'; }}, 3200);
    }}

    function copiar(txt, aviso) {{
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(txt).then(function() {{
          mostrarToast(aviso);
        }}).catch(function() {{
          fallbackCopiar(txt, aviso);
        }});
      }} else {{
        fallbackCopiar(txt, aviso);
      }}
    }}

    function fallbackCopiar(txt, aviso) {{
      try {{
        var ta = document.createElement('textarea');
        ta.value = txt;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.focus();
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        mostrarToast(aviso);
      }} catch (e) {{
        mostrarToast('Toque e segure no texto acima para copiar.');
      }}
    }}

    function compartilharNativo() {{
      if (navigator.share) {{
        navigator.share({{ title: TITULO, text: TEXTO_COMPLETO, url: LINK_ZAP }}).catch(function() {{}});
      }} else {{
        copiar(TEXTO_COMPLETO, 'Texto copiado! Escolha a rede abaixo.');
      }}
    }}
  </script>
</body>
</html>"""


class HealthHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/Health", "/health", "/ping"):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        rota = parsed.path

        if rota == "/ping":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(b"OK")
        elif rota in ("/", "/Health", "/health"):
            est = carregar_estado_dia()
            agora = agora_brt().strftime("%d/%m/%Y %H:%M:%S BRT")
            corpo = (
                f"Bot Magnum Online ({BOT_VERSAO})\n"
                f"BRT: {agora}\n"
                f"Boot: {_status_runtime.get('boot_brt')}\n"
                f"Ultimo ciclo: {_status_runtime.get('ultimo_ciclo_brt')} ({_status_runtime.get('ultimo_status')})\n"
                f"Auto-ping 24h: {_status_runtime.get('ultimo_ping')}\n"
                f"Python: {sys.version.split()[0]}\n"
                f"Ofertas hoje: {est.get('slots_oferta')}\n"
                f"Comunidade hoje: {est.get('slots_comunidade')}\n"
                f"Enquete do dia (12h): {est.get('enquete_dia_enviada')}\n"
                f"Gatilho pos-almoco: 13:41 BRT (enviado={est.get('gatilho_pos_almoco_enviado')})\n"
                f"Radar privado hoje: {est.get('radar_privado_enviado')}\n"
                f"Erro Scraper: {str(_status_runtime.get('ultimo_erro_scraper'))[:180]}\n"
                f"Ultimo erro: {str(_status_runtime.get('ultimo_erro'))[:180]}\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(corpo.encode("utf-8"))
        elif rota == "/compartilhar":
            qs = parse_qs(parsed.query)
            titulo = (qs.get("titulo") or ["Achados Magnum · Canal Oficial"])[0]
            texto = (qs.get("texto") or [
                "Ofertas reais e conferidas de lojas oficiais (Amazon, Mercado Livre, Shopee, Magalu e Loja do Mecânico), sem spam e sem golpe."
            ])[0]
            html_out = _render_pagina_compartilhar(titulo, texto)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.end_headers()
            self.wfile.write(html_out.encode("utf-8"))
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
    url_ping = f"{RENDER_URL}/ping"
    time.sleep(45)
    while True:
        agora = agora_brt()
        modo = "silencio" if (agora.hour >= HORA_SILENCIO_BRT or agora.hour < HORA_INICIO_BRT) else "ativo"
        try:
            resp = requests.get(url_ping, timeout=15)
            _status_runtime["ultimo_ping"] = f"{agora.strftime('%H:%M BRT')} ({resp.status_code} · {modo})"
        except Exception as e:
            _status_runtime["ultimo_ping"] = f"{agora.strftime('%H:%M BRT')} (erro: {str(e)[:35]})"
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

        na_janela_almoco = (hora == HORA_GATILHO_ALMOCO and agora.minute >= MINUTO_GATILHO_ALMOCO) or (hora == HORA_GATILHO_ALMOCO + 1)
        if na_janela_almoco and not estado.get("gatilho_pos_almoco_enviado"):
            log("[GATILHO] Disparando Gatilho pós-almoço no Canal...")
            txt_almoco = gerar_gatilho_pos_almoco()
            if _enviar_comunidade_texto(txt_almoco, CANAL_ID, "Gatilho Pós-Almoço (Canal)"):
                estado["gatilho_pos_almoco_enviado"] = True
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

        if hora == HORA_ENQUETE_DIA and not estado.get("enquete_dia_enviada"):
            log("[ENQUETE] Publicando enquete interativa do dia no Canal...")
            if enviar_enquete_canal(CANAL_ID):
                estado["enquete_dia_enviada"] = True
                salvar_json(SLOTS_DIA_PATH, estado)
                time.sleep(2)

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
    log(f"Gatilho Pos-Almoco: {HORA_GATILHO_ALMOCO:02d}:{MINUTO_GATILHO_ALMOCO:02d} BRT | Silencio: 22h-07h BRT | Ticket Min: R$ {TICKET_MINIMO:.2f}")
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
