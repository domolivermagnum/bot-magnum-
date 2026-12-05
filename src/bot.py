import os
import asyncio
import random
import logging
from datetime import datetime
import aiohttp
from aiohttp import web
from bs4 import BeautifulSoup
from google import genai
from telegram import Bot
from telegram.constants import ParseMode

# Configuração de Logs
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger("BotMagnum")

# Variáveis de Ambiente (Configuradas no Render)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CANAL_ID = os.getenv("CANAL_ID")  # Ex: @seucanal ou -100123456789
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SHOPEE_AFFILIATE_ID = os.getenv("SHOPEE_AFFILIATE_ID", "")
LOJA_MECANICO_TAG = os.getenv("LOJA_MECANICO_TAG", "")

# Configurações de Filtro e Ritmo
VALOR_MINIMO = 300.00
INTERVALO_POST_MIN = 300        # 5 minutos (em segundos)
INTERVALO_POST_MAX = 900        # 15 minutos (em segundos)
INTERVALO_VARREDURA_MIN = 1800  # 30 minutos
INTERVALO_VARREDURA_MAX = 3600  # 60 minutos

# Inicializa cliente Gemini (SDK google-genai) e Bot
client = genai.Client(api_key=GEMINI_API_KEY)
bot = Bot(token=TELEGRAM_TOKEN)

# Fila de ofertas e histórico para não repetir produtos no mesmo dia
fila_ofertas = asyncio.Queue()
produtos_postados = set()


async def gerar_copy_persuasiva(produto: dict) -> str:
    """Usa o Gemini para criar um texto vendedor único e natural."""
    prompt = f"""
    Você é o MAGNUM, um especialista em encontrar oportunidades imperdíveis de compras online.
    Escreva uma postagem curta, altamente persuasiva e natural para um canal de ofertas no Telegram.

    Dados do produto:
    - Nome: {produto['titulo']}
    - Loja: {produto['loja']}
    - Preço: R$ {produto['preco']:.2f}
    - Link: {produto['link']}

    Regras obrigatórias:
    1. Use gatilhos mentais sutis (oportunidade, custo-benefício, estoque limitado) sem parecer robótico ou exagerado.
    2. Use emojis estratégicos (máximo 4 no texto todo).
    3. Destaque o preço em negrito.
    4. Inclua uma chamada para ação (CTA) convidando a clicar no link antes que o valor mude.
    5. Formate usando HTML simples do Telegram (<b>negrito</b>, <i>itálico</i>, <a href="URL">texto</a>). Não use Markdown (** ou #).
    6. Retorne APENAS o texto final pronto para postar, sem comentários adicionais.
    """
    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"Erro ao gerar texto no Gemini: {e}")
        return (
            f"🔥 <b>Oportunidade na {produto['loja']}!</b>\n\n"
            f"📦 {produto['titulo']}\n"
            f"💰 Por apenas <b>R$ {produto['preco']:.2f}</b>\n\n"
            f"👉 <a href='{produto['link']}'>Clique aqui para garantir antes que acabe!</a>"
        )


def limpar_preco(texto_preco: str) -> float:
    """Converte string de preço (ex: 'R$ 1.299,90') para float."""
    try:
        limpo = texto_preco.replace("R$", "").replace(".", "").replace(",", ".").strip()
        return float("".join(c for c in limpo if c.isdigit() or c == "."))
    except Exception:
        return 0.0


async def buscar_loja_mecanico(session: aiohttp.ClientSession):
    """Varre ofertas de ferramentas na Loja do Mecânico acima do valor mínimo."""
    urls = [
        "https://www.lojadomecanico.com.br/categorias/ferramentas-eletricas",
        "https://www.lojadomecanico.com.br/categorias/ferramentas-manuais"
    ]
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    for url in urls:
        try:
            async with session.get(url, headers=headers, timeout=20) as resp:
                if resp.status != 200:
                    continue
                html = await resp.text()
                soup = BeautifulSoup(html, "html.parser")

                cards = soup.select(".product-item, .product-card, [data-product-id]")
                for card in cards[:15]:
                    titulo_el = card.select_one(".product-name, .product-title, h2, h3")
                    preco_el = card.select_one(".price, .product-price, .best-price")
                    link_el = card.select_one("a[href]")

                    if not (titulo_el and preco_el and link_el):
                        continue

                    titulo = titulo_el.get_text(strip=True)
                    preco = limpar_preco(preco_el.get_text(strip=True))
                    link = link_el["href"]
                    if not link.startswith("http"):
                        link = f"https://www.lojadomecanico.com.br{link}"

                    if LOJA_MECANICO_TAG:
                        separador = "&" if "?" in link else "?"
                        link = f"{link}{separador}{LOJA_MECANICO_TAG}"

                    if preco >= VALOR_MINIMO and titulo not in produtos_postados:
                        produtos_postados.add(titulo)
                        await fila_ofertas.put({
                            "titulo": titulo,
                            "preco": preco,
                            "loja": "Loja do Mecânico",
                            "link": link
                        })
                        logger.info(f"[Fila +1] Loja do Mecânico: {titulo} - R$ {preco:.2f}")
        except Exception as e:
            logger.error(f"Erro na varredura Loja do Mecânico ({url}): {e}")


async def buscar_shopee(session: aiohttp.ClientSession):
    """Varre ofertas de eletrônicos e ferramentas na Shopee acima do valor mínimo."""
    termos = ["furadeira impacto", "parafusadeira bateria", "smartphone", "smartwatch", "ferramentas"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36",
        "Accept": "application/json"
    }

    for termo in termos:
        url = f"https://shopee.com.br/api/v4/search/search_items?by=relevancy&keyword={termo}&limit=10&newest=0&order=desc&page_type=search"
        try:
            async with session.get(url, headers=headers, timeout=20) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json()
                items = data.get("items", [])

                for entry in items:
                    item = entry.get("item_basic", {})
                    titulo = item.get("name", "").strip()
                    preco_raw = item.get("price", 0)
                    preco = preco_raw / 100000.0 if preco_raw > 10000 else float(preco_raw)
                    shopid = item.get("shopid")
                    itemid = item.get("itemid")

                    if not (titulo and shopid and itemid):
                        continue

                    link = f"https://shopee.com.br/product/{shopid}/{itemid}"
                    if SHOPEE_AFFILIATE_ID:
                        link += f"?af_id={SHOPEE_AFFILIATE_ID}"

                    if preco >= VALOR_MINIMO and titulo not in produtos_postados:
                        produtos_postados.add(titulo)
                        await fila_ofertas.put({
                            "titulo": titulo,
                            "preco": preco,
                            "loja": "Shopee",
                            "link": link
                        })
                        logger.info(f"[Fila +1] Shopee: {titulo} - R$ {preco:.2f}")
        except Exception as e:
            logger.error(f"Erro na varredura Shopee ({termo}): {e}")


async def tarefa_varredura():
    """Loop contínuo que abastece a fila de ofertas com ritmo variável."""
    await asyncio.sleep(5)
    async with aiohttp.ClientSession() as session:
        while True:
            logger.info("Iniciando nova varredura nas plataformas...")
            await buscar_loja_mecanico(session)
            await buscar_shopee(session)

            if len(produtos_postados) > 500:
                produtos_postados.clear()

            espera = random.randint(INTERVALO_VARREDURA_MIN, INTERVALO_VARREDURA_MAX)
            logger.info(f"Varredura concluída. Próxima em {espera // 60} minutos. Itens na fila: {fila_ofertas.qsize()}")
            await asyncio.sleep(espera)


async def tarefa_postagem():
    """Consome a fila e publica no Telegram com jitter humano (5 a 15 min)."""
    await asyncio.sleep(10)
    while True:
        produto = await fila_ofertas.get()
        try:
            texto_post = await gerar_copy_persuasiva(produto)
            await bot.send_message(
                chat_id=CANAL_ID,
                text=texto_post,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=False
            )
            logger.info(f"✅ Postado no canal: {produto['titulo']} ({produto['loja']})")
        except Exception as e:
            logger.error(f"Erro ao enviar mensagem ao Telegram: {e}")
        finally:
            fila_ofertas.task_done()

        pausa_humana = random.randint(INTERVALO_POST_MIN, INTERVALO_POST_MAX)
        logger.info(f"Aguardando {pausa_humana // 60}m {pausa_humana % 60}s até a próxima postagem...")
        await asyncio.sleep(pausa_humana)


async def health_check(request):
    """Endpoint para manter o serviço ativo no Render."""
    return web.Response(
        text=f"Bot Magnum Online | Fila: {fila_ofertas.qsize()} ofertas | {datetime.now().isoformat()}"
    )


async def main():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Servidor web ativo na porta {port}")

    await asyncio.gather(
        tarefa_varredura(),
        tarefa_postagem()
    )


if __name__ == "__main__":
    asyncio.run(main())
