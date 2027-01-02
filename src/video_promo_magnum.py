# ==============================================================================
# src/video_promo_magnum.py — Padrao Oficial "Esmerilhadeira" (ACHADOS MAGNUM)
# Cena 1: Selo "OFERTA IMPERDÍVEL!", Foto real no card branco, Titulo, Preco e Loja
# Cena 2: "ACHADOS MAGNUM", botao "LINK NA BIO", "Disponível na <Loja>", "TOQUE E APROVEITE"
# Blindagens:
#   - Nome unico por timestamp (sem colisao / sem tela verde)
#   - Retry automatico no Edge-TTS (pt-BR-AntonioNeural -> pt-BR-FranciscaNeural)
#   - Extracao automatica da foto real (og:image) do link da oferta
# ==============================================================================
import asyncio
import os
import re
import subprocess
import time
import urllib.parse
import urllib.request
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
TMP_DIR = "/tmp/magnum_promos"
os.makedirs(TMP_DIR, exist_ok=True)


def _carregar_fonte(tamanho: int, negrito: bool = True):
    candidatos = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        ]
        if negrito
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
    )
    for caminho in candidatos:
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def _baixar_bytes(url: str, timeout: int = 15) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _obter_imagem_produto(url_produto: str):
    if not url_produto or not url_produto.startswith("http"):
        return None
    u_low = url_produto.lower()
    # Se ja for link direto de imagem
    if any(u_low.split("?")[0].endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
        try:
            return Image.open(BytesIO(_baixar_bytes(url_produto))).convert("RGB")
        except Exception:
            return None

    # Caso contrario, tenta puxar og:image da pagina da oferta
    try:
        html = _baixar_bytes(url_produto, timeout=15).decode("utf-8", errors="ignore")
        padroes = [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        ]
        for padrao in padroes:
            m = re.search(padrao, html, flags=re.IGNORECASE)
            if m:
                img_url = urllib.parse.urljoin(url_produto, m.group(1).strip())
                return Image.open(BytesIO(_baixar_bytes(img_url))).convert("RGB")
    except Exception:
        pass
    return None


def _quebrar_linhas(draw, texto: str, fonte, largura_max: int, max_linhas: int = 3):
    palavras = str(texto or "").upper().split()
    linhas, atual = [], ""
    for p in palavras:
        teste = f"{atual} {p}".strip()
        if draw.textlength(teste, font=fonte) <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas[:max_linhas]


def _render_cena_1(caminho_png: str, nome: str, preco: str, loja: str, desconto: str, img_prod):
    img = Image.new("RGB", (W, H), (14, 14, 16))
    draw = ImageDraw.Draw(img)

    # Selo superior "OFERTA IMPERDÍVEL!"
    selo_txt = f"OFERTA IMPERDÍVEL! {desconto}".strip() if desconto else "OFERTA IMPERDÍVEL!"
    f_selo = _carregar_fonte(34, negrito=True)
    draw.rounded_rectangle([60, 48, W - 60, 118], radius=32, fill=(220, 38, 38))
    sw = draw.textlength(selo_txt, font=f_selo)
    draw.text(((W - sw) / 2, 63), selo_txt, font=f_selo, fill=(255, 255, 255))

    # Card branco com foto real do produto
    card_box = [60, 150, W - 60, 670]
    draw.rounded_rectangle(card_box, radius=28, fill=(255, 255, 255))
    if img_prod is not None:
        max_w = (card_box[2] - card_box[0]) - 40
        max_h = (card_box[3] - card_box[1]) - 40
        foto = img_prod.copy()
        foto.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
        px = card_box[0] + (card_box[2] - card_box[0] - foto.width) // 2
        py = card_box[1] + (card_box[3] - card_box[1] - foto.height) // 2
        img.paste(foto, (px, py))

    # Titulo em destaque
    f_titulo = _carregar_fonte(42, negrito=True)
    linhas = _quebrar_linhas(draw, nome, f_titulo, W - 96, max_linhas=3)
    y_txt = 710
    for linha in linhas:
        lw = draw.textlength(linha, font=f_titulo)
        draw.text(((W - lw) / 2, y_txt), linha, font=f_titulo, fill=(255, 255, 255))
        y_txt += 54

    # Caixa de preco em destaque
    f_preco = _carregar_fonte(76, negrito=True)
    y_preco = max(y_txt + 30, 915)
    draw.rounded_rectangle([80, y_preco, W - 80, y_preco + 130], radius=24, fill=(250, 204, 21))
    pw = draw.textlength(preco, font=f_preco)
    draw.text(((W - pw) / 2, y_preco + 22), preco, font=f_preco, fill=(14, 14, 16))

    # Loja
    f_loja = _carregar_fonte(34, negrito=False)
    loja_txt = f"na {loja}"
    lw = draw.textlength(loja_txt, font=f_loja)
    draw.text(((W - lw) / 2, y_preco + 160), loja_txt, font=f_loja, fill=(212, 212, 216))

    img.save(caminho_png)


def _render_cena_2(caminho_png: str, loja: str):
    img = Image.new("RGB", (W, H), (14, 14, 16))
    draw = ImageDraw.Draw(img)

    # Titulo da marca
    f_marca = _carregar_fonte(58, negrito=True)
    m_txt = "ACHADOS MAGNUM"
    mw = draw.textlength(m_txt, font=f_marca)
    draw.text(((W - mw) / 2, 330), m_txt, font=f_marca, fill=(250, 204, 21))

    # Botao "LINK NA BIO"
    draw.rounded_rectangle([90, 500, W - 90, 640], radius=36, fill=(220, 38, 38))
    f_btn = _carregar_fonte(54, negrito=True)
    b_txt = "LINK NA BIO"
    bw = draw.textlength(b_txt, font=f_btn)
    draw.text(((W - bw) / 2, 538), b_txt, font=f_btn, fill=(255, 255, 255))

    # Disponivel na <Loja>
    f_sub = _carregar_fonte(36, negrito=False)
    s_txt = f"Disponível na {loja}"
    sw = draw.textlength(s_txt, font=f_sub)
    draw.text(((W - sw) / 2, 700), s_txt, font=f_sub, fill=(228, 228, 231))

    # Rodape "TOQUE E APROVEITE"
    f_cta = _carregar_fonte(42, negrito=True)
    c_txt = "TOQUE E APROVEITE"
    cw = draw.textlength(c_txt, font=f_cta)
    draw.text(((W - cw) / 2, 820), c_txt, font=f_cta, fill=(250, 204, 21))

    img.save(caminho_png)


async def _sintetizar_edge_tts(texto: str, voz: str, saida_mp3: str):
    import edge_tts

    com = edge_tts.Communicate(texto, voz, rate="+5%")
    await com.save(saida_mp3)


def _gerar_audio(roteiro: str, saida_mp3: str, duracao_fallback: float = 14.0):
    vozes = ["pt-BR-AntonioNeural", "pt-BR-FranciscaNeural"]
    for tentativa in range(3):
        voz = vozes[tentativa % len(vozes)]
        try:
            asyncio.run(_sintetizar_edge_tts(roteiro, voz, saida_mp3))
            if os.path.exists(saida_mp3) and os.path.getsize(saida_mp3) > 1024:
                return True
        except Exception:
            time.sleep(1.5)

    # Fallback silencioso se o servidor da Microsoft bloquear o IP (nunca aborta o video)
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
            "-t", str(duracao_fallback), "-q:a", "9", "-acodec", "libmp3lame", saida_mp3,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return False


def _duracao_audio(caminho_mp3: str) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", caminho_mp3,
            ],
            text=True,
        ).strip()
        return max(8.0, float(out))
    except Exception:
        return 14.0


def gerar_video_propaganda_magnum(
    nome_produto: str,
    preco: str,
    beneficio: str = "",
    url_produto: str = None,
    desconto: str = "",
    loja: str = "Loja Parceira",
) -> str:
    ts = int(time.time() * 1000)
    png_1 = os.path.join(TMP_DIR, f"cena1_{ts}.png")
    png_2 = os.path.join(TMP_DIR, f"cena2_{ts}.png")
    mp3_out = os.path.join(TMP_DIR, f"narracao_{ts}.mp3")
    mp4_out = os.path.join(TMP_DIR, f"promo_magnum_{ts}.mp4")

    img_prod = _obter_imagem_produto(url_produto) if url_produto else None
    _render_cena_1(png_1, nome_produto, preco, loja, desconto, img_prod)
    _render_cena_2(png_2, loja)

    desc_fala = f"com {desconto}" if desconto else ""
    roteiro = (
        f"Oferta imperdível no Achados Magnum! {nome_produto} "
        f"por apenas {preco} {desc_fala} na {loja}. "
        f"Corre que o link está na bio. Toque e aproveite!"
    )
    _gerar_audio(roteiro, mp3_out)
    dur_total = _duracao_audio(mp3_out)
    dur_cena1 = round(dur_total * 0.68, 2)
    dur_cena2 = round(max(3.5, dur_total - dur_cena1), 2)

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", str(dur_cena1), "-i", png_1,
        "-loop", "1", "-t", str(dur_cena2), "-i", png_2,
        "-i", mp3_out,
        "-filter_complex",
        "[0:v][1:v]concat=n=2:v=1:a=0,format=yuv420p[v]",
        "-map", "[v]", "-map", "2:a",
        "-c:v", "libx264", "-preset", "veryfast", "-r", "24",
        "-c:a", "aac", "-b:a", "96k", "-shortest",
        mp4_out,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for arq in (png_1, png_2, mp3_out):
        try:
            if os.path.exists(arq):
                os.remove(arq)
        except Exception:
            pass

    return mp4_out
