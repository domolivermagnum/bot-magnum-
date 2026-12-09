import hashlib
import html
import json
import os
import random
import re
import threading
import time
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, urljoin
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

# ==============================================================================
# CONFIGURAÇÕES GERAIS E SEGURANÇA (TUDO VIA VARIÁVEIS DE AMBIENTE)
# ==============================================================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

CANAL_ID = os.getenv("CANAL_ID", "-1005729333678").strip()
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "1602279196").strip()
AMAZON_TAG = os.getenv("AMAZON_TAG", "domoliver7-20").strip()
LOJA_MECANICO_ID = os.getenv("LOJA_MECANICO_ID", "JGiUTfgEWyeGBD3x3GMujw==").strip()

PORT = int(os.getenv("PORT", "10000"))
TICKET_MINIMO = float(os.getenv("TICKET_MINIMO", "59.0"))
TICKET_CURVA_A = float(os.getenv("TICKET_CURVA_A", "280.0"))
PISO_PRECO_INTERNO = 40.0

# Grade oficial (Horário de Brasília): 07h, 10h, 12h, 15h, 18h, 20h
HORARIOS_POSTAGEM = [7, 10, 12, 15, 18, 20]
HORARIOS_COMUNIDADE = {
    7: "manha",
    12: "tarde",
    20: "noite",
}
HORA_INICIO_BRT = 7
HORA_SILENCIO_BRT = 22  # Silêncio total das 22:00 às 06:59 BRT

SLOTS_DIA_PATH = "/tmp/magnum_slots_dia.json"
HISTORICO_PATH = "/tmp/magnum_historico.json"
MAX_HISTORICO = 90

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]

# ==============================================================================
# CURADORIA DE 5 DIVISÕES + FONTES AMAZON & LOJA DO MECÂNICO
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
        "termos_mecanico": ["aspirador de po", "lavadora alta pressao", "extensao eletrica"],
    },
    {
        "nome": "Tech & Casa Inteligente",
        "emoji": "📱",
        "amazon_urls": [
            "https://www.amazon.com.br/s?k=camera+seguranca+wifi+intelbras+tp+link&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=fone+bluetooth+jbl+qcy+xiaomi&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=smartwatch+xiaomi+amazfit+relógio&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=carregador+portatil+power+bank+anker+baseus&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=lampada+smart+tomada+inteligente+alexa&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/s?k=mouse+teclado+sem+fio+logitech&s=exact-aware-popularity-rank",
            "https://www.amazon.com.br/gp/bestsellers/electronics",
            "https://www.amazon.com.br/gp/bestsellers/computers",
        ],
        "termos_mecanico": ["camera seguranca", "nobreak", "multimetro digital"],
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
            "nivel laser",
            "multimetro",
            "jogo de soquetes",
            "chave catraca",
            "esmerilhadeira",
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
        "termos_mecanico": ["lanterna tatica", "bota seguranca"],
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
        "termos_mecanico": ["maleta ferramentas", "caixa organizadora", "compressor ar"],
    },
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
        "Bom dia com gratidão sincera a quem já acompanha o canal e pedido direto para compartilhar nossas ofertas com 2 amigos no café da manhã.",
        "Bom dia prático e estoico: agradecer quem confia na nossa curadoria de lojas oficiais e pedir ajuda para o canal alcançar mais pessoas hoje.",
        "Bom dia para quem já está de pé na correria: obrigado por fazer parte do Achados Magnum desde cedo e pedido cara de pau para encaminhar o canal para quem odeia pagar caro.",
        "Bom dia leve: lembrar que economia de verdade se constrói nos detalhes, agradecer cada seguidor e pedir uma força indicando o canal.",
    ],
    "tarde": [
        "Boa tarde na pausa do almoço: agradecimento forte pela confiança no canal e pedido cara de pau para mandar uma oferta boa no grupo da família ou do trabalho.",
        "Meio-dia abençoado: agradecer quem já compra com segurança pelos nossos links oficiais (Amazon e grandes lojas) e convocar a turma para trazer mais gente pro canal.",
        "Boa tarde com transparência: lembrar que ninguém paga nada a mais pelos links e agradecer quem compartilha o Achados Magnum para ele crescer rápido.",
        "Intervalo do almoço: obrigado a quem acompanha todo dia; se algum achado já te ajudou ou chamou atenção, indica o canal para 2 conhecidos hoje.",
    ],
    "noite": [
        "Boa noite antes do descanso: gratidão por mais um dia juntos, lembrando que às 22h o canal entra em silêncio total e pedindo uma força para compartilhar antes de dormir.",
        "Boa noite para quem está encerrando o expediente: obrigado por estar aqui desde o começo e pedido direto para mandar o canal para quem gosta de pagar menos de verdade.",
        "Boa noite tranquila: agradecer a presença de cada pessoa no Achados Magnum e pedir com humildade aquela compartilhada no fim do dia para fortalecer o projeto.",
        "Fechando o dia com respeito ao seu sono (silêncio das 22h às 07h): obrigado por acompanhar os 6 achados de hoje e ajuda a gente a crescer indicando o canal!",
    ],
}

FALLBACKS_COMUNIDADE = {
    "manha": [
        "☀️ Bom dia, turma!\n\nObrigado de verdade a cada pessoa que já acompanha o Achados Magnum. Pedido cara de pau de hoje: se alguma oferta aqui te ajudar a economizar, manda nosso canal para 2 amigos ou pra família!",
        "☀️ Bom dia e ótima jornada hoje!\n\nGratidão a quem confia no nosso garimpo diário de lojas oficiais. Quer dar uma força pro canal crescer rápido? Encaminha um achado de hoje pra quem gosta de pagar barato!",
        "☀️ Bom dia para quem acorda cedo!\n\nMuito obrigado pela presença aqui no canal. Todos os links são 100% de lojas oficiais sem custo extra — compartilha o Achados Magnum e ajuda mais gente a economizar!",
    ],
    "tarde": [
        "🌤️ Boa tarde na pausa do almoço!\n\nPassando só para agradecer quem acompanha o canal todos os dias. Dá aquela força cara de pau: compartilha uma oferta boa de hoje no grupo da família ou do trabalho!",
        "🌤️ Boa tarde, pessoal!\n\nObrigado pela confiança de sempre aqui no Achados Magnum. Se você curte receber só oferta filtrada de verdade, indica nosso canal para 2 pessoas hoje!",
        "🌤️ Ótimo almoço e boa tarde!\n\nGratidão a cada membro que fortalece este canal desde o início. Encaminhar uma oferta para um amigo ajuda demais o nosso trabalho a continuar firme!",
    ],
    "noite": [
        "🌙 Boa noite, pessoal!\n\nObrigado por fechar mais um dia aqui no Achados Magnum. Lembrando que às 22h entramos em silêncio total até as 07h. Antes de descansar, dá aquela força indicando o canal pra quem merece economizar!",
        "🌙 Boa noite e bom descanso!\n\nGratidão por acompanhar os achados de hoje. Se o canal já te ajudou com alguma boa oportunidade, compartilha com mais alguém para crescermos juntos!",
        "🌙 Encerrando a noite com gratidão!\n\nObrigado a todo mundo que acompanha o Achados Magnum (às 22h desligamos as notificações para respeitar seu sono). Indica o canal pra 2 amigos e amanhã às 07h estamos de volta!",
    ],
}

# Seed baseada no relógio evita resetar no índice 0 quando o Render reinicia
_boot_seed = int(time.time() // 1800)
_ciclo_contador = _boot_seed
_fonte_cursor = _boot_seed * 3
_lock_execucao = threading.Lock()


# ==============================================================================
# UTILITÁRIOS DE TEMPO, ARQUIVOS E FORMATAÇÃO
# ==============================================================================
def agora_brt() -> datetime:
    try:
        return datetime.now(ZoneInfo("America/Sao_Paulo"))
    except Exception:
        return datetime.now(timezone(timedelta(hours=-3)))


def data_hoje_str() -> str:
    return agora_brt().strftime("%Y-%m-%d")


def carregar_json(caminho: str, padrao):
    try:
        if os.path.exists(caminho):
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as e:
        print(f"[ARQUIVO] Aviso ao ler {caminho}: {e}")
    return padrao


def salvar_json(caminho: str, dados):
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[ARQUIVO] Aviso ao salvar {caminho}: {e}")


def carregar_estado_dia() -> dict:
    hoje = data_hoje_str()
    estado = carregar_json(SLOTS_DIA_PATH, {})
    if estado.get("data") != hoje:
        estado = {
            "data": hoje,
            "slots_oferta": [],
            "slots_comunidade": [],
            "pauta_video_enviada": False,
        }
        salvar_json(SLOTS_DIA_PATH, estado)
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
    palavras = [p for p in txt.split() if len(p) > 2][:7]
    return " ".join(palavras)


def prefixo_produto(titulo: str) -> str:
    txt = re.sub(r"[^a-zA-Z0-9\s]", " ", titulo.lower()).split()
    ignorar = {"kit", "jogo", "conjunto", "combo", "novo", "nova", "super"}
    uteis = [p for p in txt if len(p) > 2 and p not in ignorar]
    return " ".join(uteis[:2])


def formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def extrair_primeiro_preco_brl(texto: str) -> float | None:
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
# RASPAGEM ROBUSTA (AMAZON + LOJA DO MECÂNICO)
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
            resp = requests.get("https://api.scraperapi.com", params=params, timeout=30)
            if resp.status_code == 200 and len(resp.text) > 1500:
                return resp.text
            print(f"[SCRAPERAPI] Status {resp.status_code} para {url[:60]}")
        except Exception as e:
            print(f"[SCRAPERAPI] Erro: {e}")

    try:
        resp = requests.get(url, headers=headers, timeout=20)
        if resp.status_code == 200:
            return resp.text
        print(f"[HTTP] Status {resp.status_code} para {url[:60]}")
    except Exception as e:
        print(f"[HTTP] Erro: {e}")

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


def _extrair_link_e_asin_amazon(card) -> tuple[str, str]:
    links = card.select("a[href*='/dp/']")
    for a in links:
        href = a.get("href", "")
        m = re.search(r"/dp/([A-Z0-9]{10})", href)
        if m:
            asin = m.group(1)
            return asin, f"https://www.amazon.com.br/dp/{asin}?tag={AMAZON_TAG}&psc=1"
    asin_attr = card.get("data-asin", "").strip()
    if re.fullmatch(r"[A-Z0-9]{10}", asin_attr):
        return asin_attr, f"https://www.amazon.com.br/dp/{asin_attr}?tag={AMAZON_TAG}&psc=1"
    return "", ""


def raspar_url_amazon(url: str, divisao: dict) -> list[dict]:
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

        img_el = card.select_one("img.s-image, img")
        img_url = ""
        if img_el:
            img_url = img_el.get("src") or img_el.get("data-src") or ""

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

    print(
        f"[AMAZON] {divisao['nome']} | cards={len(cards)} | validas={validas} | com_desconto={com_desconto} | selecionaveis={len(resultados)}"
    )
    return resultados


def raspar_loja_mecanico(termo: str, divisao: dict) -> list[dict]:
    url = f"https://www.lojadomecanico.com.br/busca?q={quote(termo)}"
    html_txt = buscar_html(url)
    if not html_txt:
        return []

    soup = BeautifulSoup(html_txt, "html.parser")
    cards = soup.select("div.product-card, li.product-item, div.card-product, div[data-product-id]")
    resultados = []

    for card in cards[:20]:
        a_tag = card.select_one("a[href*='/produto/'], a[href]")
        if not a_tag:
            continue
        href = a_tag.get("href", "").strip()
        if not href or "javascript:" in href:
            continue

        link_limpo = urljoin("https://www.lojadomecanico.com.br", href.split("?")[0])
        sep = "&" if "?" in link_limpo else "?"
        link_afiliado = f"{link_limpo}{sep}afiliado={quote(LOJA_MECANICO_ID, safe='=')}"

        titulo_el = card.select_one("h2, h3, .product-name, .card-title")
        titulo = " ".join((titulo_el.get_text(" ", strip=True) if titulo_el else a_tag.get("title", "")).split())
        if len(titulo) < 12:
            continue

        preco_atual = extrair_primeiro_preco_brl(card.get_text(" ", strip=True))
        if preco_atual is None or preco_atual < TICKET_MINIMO:
            continue

        img_el = card.select_one("img")
        img_url = ""
        if img_el:
            img_url = img_el.get("data-src") or img_el.get("src") or ""
            if img_url.startswith("//"):
                img_url = "https:" + img_url

        chave_id = hashlib.md5(link_limpo.encode("utf-8")).hexdigest()[:10]
        score = 15 + (15 if preco_atual <= TICKET_CURVA_A else 5)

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
                "link": link_afiliado,
                "imagem": img_url,
                "score": score,
            }
        )

    print(f"[MECANICO] termo='{termo}' | cards={len(cards)} | validas={len(resultados)}")
    return resultados


def garimpar_oferta_campea() -> dict | None:
    global _ciclo_contador, _fonte_cursor
    hist = carregar_historico()
    candidatos = []

    for tentativa in range(len(DIVISOES)):
        idx_div = (_ciclo_contador + tentativa) % len(DIVISOES)
        divisao = DIVISOES[idx_div]

        urls_amz = divisao["amazon_urls"]
        idx_url = (_fonte_cursor + tentativa) % len(urls_amz)
        itens = raspar_url_amazon(urls_amz[idx_url], divisao)

        if not itens:
            idx_alt = (idx_url + 1) % len(urls_amz)
            itens = raspar_url_amazon(urls_amz[idx_alt], divisao)

        if not itens and divisao.get("termos_mecanico"):
            termo = divisao["termos_mecanico"][_fonte_cursor % len(divisao["termos_mecanico"])]
            itens = raspar_loja_mecanico(termo, divisao)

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
# COPYWRITING COM GEMINI + FALLBACKS VARIADOS POR DIA
# ==============================================================================
def chamar_gemini(prompt: str, max_tokens: int = 260) -> str:
    if not GEMINI_API_KEY:
        return ""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.85, "maxOutputTokens": max_tokens},
    }
    try:
        resp = requests.post(url, json=payload, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            partes = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            if partes:
                return partes[0].get("text", "").strip()
        else:
            print(f"[GEMINI] HTTP {resp.status_code}: {resp.text[:160]}")
    except Exception as e:
        print(f"[GEMINI] Erro: {e}")
    return ""


def gerar_gancho_oferta(produto: dict) -> str:
    prompt = (
        "Escreva APENAS 1 frase curta em português do Brasil (máximo 18 palavras), com humor leve, humano e direto ao ponto, "
        "sem exageros, sem hashtags e sem citar Telegram ou WhatsApp, para apresentar este produto em promoção:\n"
        f"Produto: {produto['titulo']}\n"
        f"Preço: {formatar_brl(produto['preco'])}\n"
        f"Desconto: {produto['desconto']}%"
    )
    txt = chamar_gemini(prompt, max_tokens=90)
    if txt:
        txt = txt.replace('"', "").replace("*", "").strip()
        return txt[:180]
    return "Achado de respeito para facilitar a rotina sem esvaziar o bolso."


def gerar_mensagem_comunidade(periodo: str) -> str:
    hoje = agora_brt()
    clima = CLIMA_DIA_SEMANA.get(hoje.weekday(), "dia produtivo")
    tema = random.choice(TEMAS_COMUNIDADE[periodo])

    prompt = (
        "Você escreve para o CANAL de ofertas 'Achados Magnum'. Escreva uma mensagem INÉDITA e curta em português do Brasil "
        "(máximo 4 linhas curtas, tom humano, humilde, estoico e cara de pau do bem).\n"
        "REGRAS OBRIGATÓRIAS:\n"
        "1. Comece com a saudação exata do horário (Bom dia / Boa tarde / Boa noite) adaptada ao clima do dia.\n"
        "2. Agradeça sinceramente a quem já acompanha o canal.\n"
        "3. Peça na cara de pau para encaminharem as ofertas de hoje para amigos, família ou grupo do trabalho para o CANAL crescer.\n"
        "4. Refira-se ao Achados Magnum SEMPRE como 'canal' (NUNCA chame o Achados Magnum de 'grupo').\n"
        "5. NÃO cite os nomes 'Telegram' nem 'WhatsApp' no texto (para funcionar limpo nos dois lugares).\n"
        f"Clima de hoje ({hoje.strftime('%d/%m')}): {clima}\n"
        f"Ângulo deste disparo: {tema}"
    )
    txt = chamar_gemini(prompt, max_tokens=240)
    if txt and len(txt) > 40:
        return txt.replace("**", "").strip()

    idx_dia = (hoje.timetuple().tm_yday + (0 if periodo == "manha" else 1 if periodo == "tarde" else 2)) % len(FALLBACKS_COMUNIDADE[periodo])
    return FALLBACKS_COMUNIDADE[periodo][idx_dia]


def gerar_pauta_video_15s(produto: dict) -> str:
    prompt = (
        "Crie um roteiro cronometrado de EXATAMENTE 15 segundos para gravar um vídeo curto (Reels/TikTok/Shorts) "
        "apresentando o produto abaixo, com linguagem popular e forte:\n"
        f"Produto: {produto['titulo']}\n"
        f"Preço: {formatar_brl(produto['preco'])}\n"
        "Formato obrigatório:\n"
        "0-3s (Gancho): ...\n"
        "3-10s (Benefício real): ...\n"
        "10-15s (Chamada para o link na bio e canal): ..."
    )
    roteiro = chamar_gemini(prompt, max_tokens=220)
    if not roteiro or len(roteiro) < 30:
        roteiro = (
            f"0-3s (Gancho): Para de pagar caro nisso aqui — olha o preço que caiu hoje!\n"
            f"3-10s (Benefício real): {produto['titulo'][:70]} saindo por {formatar_brl(produto['preco'])}. Entrega rápida e loja oficial.\n"
            f"10-15s (CTA): O link seguro já está no meu canal oficial na bio e nos comentários — entra antes que o estoque acabe!"
        )
    return roteiro


# ==============================================================================
# ENVIO TELEGRAM (CANAL PÚBLICO + PRIVADO ADMIN)
# ==============================================================================
def telegram_api(metodo: str, payload: dict) -> dict | None:
    if not TELEGRAM_TOKEN:
        print("[TELEGRAM] ERRO: TELEGRAM_TOKEN não configurado.")
        return None
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/{metodo}"
    try:
        resp = requests.post(url, json=payload, timeout=25)
        data = resp.json()
        if not data.get("ok"):
            print(f"[TELEGRAM] Erro {metodo}: {data}")
            return None
        return data
    except Exception as e:
        print(f"[TELEGRAM] Exceção em {metodo}: {e}")
        return None


def enviar_mensagem_comunidade_canal(periodo: str) -> bool:
    texto_puro = gerar_mensagem_comunidade(periodo)
    texto_html = html.escape(texto_puro) + "\n\n<i>🔥 Achados Magnum — Ofertas Verificadas</i>"

    texto_share_zap = quote(f"{texto_puro}\n\nVeja os achados do dia e economize com a gente!")
    texto_share_tg = quote(texto_puro)

    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 INDICAR NO WHATSAPP", "url": f"https://wa.me/?text={texto_share_zap}"},
                {"text": "✈️ INDICAR NO TELEGRAM", "url": f"https://t.me/share/url?url=https://t.me/achadosmagnum&text={texto_share_tg}"},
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


def enviar_oferta_canal(produto: dict) -> bool:
    gancho = gerar_gancho_oferta(produto)
    titulo_esc = html.escape(produto["titulo"])
    gancho_esc = html.escape(gancho)
    loja_esc = html.escape(produto["loja"])
    preco_fmt = formatar_brl(produto["preco"])

    bloco_preco = f"💰 <b>Por: {preco_fmt}</b>"
    if produto.get("preco_antigo") and produto.get("desconto"):
        antigo_fmt = formatar_brl(produto["preco_antigo"])
        bloco_preco = (
            f"<s>De: {antigo_fmt}</s>\n"
            f"💰 <b>Por: {preco_fmt}</b>  <i>(-{produto['desconto']}% OFF)</i>"
        )

    legenda = (
        f"{produto['emoji']} <b>{titulo_esc}</b>\n\n"
        f"{gancho_esc}\n\n"
        f"{bloco_preco}\n"
        f"🏪 Loja: {loja_esc}\n\n"
        f"👉 <a href=\"{produto['link']}\">VER OFERTA NA LOJA</a>\n\n"
        f"🔥 <i>Achados Magnum — Oferta Verificada</i>"
    )
    if len(legenda) > 1020:
        legenda = legenda[:1015] + "..."

    texto_share = (
        f"{produto['emoji']} *{produto['titulo']}*\n"
        f"💰 *Por: {preco_fmt}*\n"
        f"👉 {produto['link']}"
    )
    reply_markup = {
        "inline_keyboard": [
            [
                {"text": "📲 ENVIAR WHATSAPP", "url": f"https://wa.me/?text={quote(texto_share)}"},
                {"text": "✈️ ENVIAR TELEGRAM", "url": f"https://t.me/share/url?url={quote(produto['link'])}&text={quote(produto['titulo'])}"},
            ]
        ]
    }

    if produto.get("imagem", "").startswith("http"):
        res = telegram_api(
            "sendPhoto",
            {
                "chat_id": CANAL_ID,
                "photo": produto["imagem"],
                "caption": legenda,
                "parse_mode": "HTML",
                "reply_markup": reply_markup,
            },
        )
        if res is not None:
            return True
        print("[TELEGRAM] sendPhoto falhou, tentando sendMessage com link.")

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": CANAL_ID,
            "text": legenda,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
            "reply_markup": reply_markup,
        },
    )
    return res is not None


def enviar_pauta_video_admin(produto: dict) -> bool:
    if not ADMIN_CHAT_ID:
        return False

    roteiro = gerar_pauta_video_15s(produto)
    preco_fmt = formatar_brl(produto["preco"])
    legenda_social = (
        f"Achado do dia por {preco_fmt}! O link seguro já está no canal oficial na bio e no comentário fixado. "
        f"Corre que oferta boa acaba rápido! #achadinhos #ofertas #economizar"
    )

    msg = (
        f"🎬 <b>PAUTA ÚNICA DO VÍDEO DE 15s (HOJE)</b>\n\n"
        f"📦 <b>Produto:</b> {html.escape(produto['titulo'])}\n"
        f"💰 <b>Preço:</b> {preco_fmt} ({html.escape(produto['loja'])})\n"
        f"🔗 <b>Link:</b> {produto['link']}\n\n"
        f"🗣️ <b>ROTEIRO (15 SEGUNDOS):</b>\n"
        f"<pre>{html.escape(roteiro)}</pre>\n\n"
        f"📝 <b>LEGENDA PRONTA (1 TOQUE P/ COPIAR):</b>\n"
        f"<code>{html.escape(legenda_social)}</code>"
    )

    res = telegram_api(
        "sendMessage",
        {
            "chat_id": ADMIN_CHAT_ID,
            "text": msg,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        },
    )
    return res is not None


# ==============================================================================
# SERVIDOR HTTP HEALTH CHECK (PORT=10000 RENDER)
# ==============================================================================
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/Health", "/health"):
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Bot Magnum Online")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def iniciar_servidor_http():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    print(f"[HTTP] Health server ativo na porta {PORT}")
    server.serve_forever()


# ==============================================================================
# LOOP PRINCIPAL COM GRADE FIXA E SILÊNCIO NOTURNO (22h–06h59 BRT)
# ==============================================================================
def executar_ciclo():
    agora = agora_brt()
    hora = agora.hour

    if hora >= HORA_SILENCIO_BRT or hora < HORA_INICIO_BRT:
        return "silencio"

    if hora not in HORARIOS_POSTAGEM:
        return "aguardando_horario"

    with _lock_execucao:
        estado = carregar_estado_dia()

        if hora in HORARIOS_COMUNIDADE and hora not in estado["slots_comunidade"]:
            periodo = HORARIOS_COMUNIDADE[hora]
            print(f"[COMUNIDADE] Enviando mensagem '{periodo}' das {hora:02d}:00 BRT...")
            if enviar_mensagem_comunidade_canal(periodo):
                estado["slots_comunidade"].append(hora)
                salvar_json(SLOTS_DIA_PATH, estado)
                time.sleep(3)

        if hora not in estado["slots_oferta"]:
            print(f"[OFERTA] Iniciando garimpo da grade das {hora:02d}:00 BRT...")
            produto = garimpar_oferta_campea()
            if produto:
                if enviar_oferta_canal(produto):
                    registrar_no_historico(produto)
                    estado["slots_oferta"].append(hora)

                    if not estado.get("pauta_video_enviada"):
                        if enviar_pauta_video_admin(produto):
                            estado["pauta_video_enviada"] = True
                            print("[ADMIN] Pauta única do vídeo de 15s enviada.")

                    salvar_json(SLOTS_DIA_PATH, estado)
                    print(f"[OFERTA] Publicada com sucesso na grade {hora:02d}h: {produto['titulo'][:60]}")
                else:
                    print("[OFERTA] Falha no envio ao canal.")
            else:
                print(f"[OFERTA] Nenhum produto elegível encontrado para o slot {hora:02d}h.")

        return "executado"


def main():
    print("=========================================================")
    print("MAGNUM BOT ONLINE | Grade: 07h, 10h, 12h, 15h, 18h, 20h")
    print(f"Silencio Noturno: 22h-07h BRT | Ticket Min: R$ {TICKET_MINIMO:.2f}")
    print("=========================================================")

    t_http = threading.Thread(target=iniciar_servidor_http, daemon=True)
    t_http.start()

    ultimo_log_silencio = None
    while True:
        try:
            status = executar_ciclo()
            hora_atual = agora_brt().strftime("%Y-%m-%d %H")
            if status == "silencio" and ultimo_log_silencio != hora_atual:
                print(f"[SILENCIO] {agora_brt().strftime('%H:%M BRT')} - Modo repouso noturno (22h-07h). Zero posts, zero creditos.")
                ultimo_log_silencio = hora_atual
        except Exception as e:
            print(f"[LOOP] Erro inesperado: {e}")

        time.sleep(60)


if __name__ == "__main__":
    main()
