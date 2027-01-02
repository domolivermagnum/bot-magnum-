import asyncio
import html
import os
import re
import subprocess
import textwrap
import urllib.request
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES GERAIS (MAGNUM PROMO - PADRÃO ESMERILHADEIRA)
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
VOZ_NARRACAO = "pt-BR-AntonioNeural"

PASTA_ASSETS = os.path.join(os.path.dirname(__file__), "assets")
SAIDA_VIDEO = "promo_magnum_final.mp4"
SAIDA_AUDIO = "narracao_magnum.mp3"
SAIDA_IMG_PROD = "produto_original_magnum.jpg"
SAIDA_CLIP_HOOK = "hook_3s.mp4"
SAIDA_VIDEO_CORPO = "corpo_magnum.mp4"
SAIDA_LISTA_FINAL = "concat_final.txt"
SAIDA_LISTA_CENAS = "cenas_magnum.txt"
CENA_1 = "cena_1_oferta.png"
CENA_2 = "cena_2_final.png"

LARGURA = 720
ALTURA = 1280


def _carregar_fonte(tamanho: int):
    for c in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, tamanho)
            except OSError:
                pass
    return ImageFont.load_default()


def _medir_texto(draw: ImageDraw.ImageDraw, texto: str, fonte):
    bbox = draw.textbbox((0, 0), texto, font=fonte)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def gerar_roteiro_gemini(nome_produto: str, preco: str, beneficio: str, desconto: str = "", loja: str = "Amazon") -> str:
    """Gera roteiro direto de ~10 a 12s no estilo da propaganda da esmerilhadeira."""
    desc_txt = f" com {desconto} de desconto" if desconto else ""
    fallback = (
        f"Oferta imperdível na {loja}. {nome_produto}{desc_txt}. "
        f"{beneficio}. Por apenas {preco}. Link na bio."
    )
    if not GEMINI_API_KEY:
        return fallback

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Escreva um roteiro de locução para vídeo curto de propaganda comercial (10 a 12 segundos, 25 a 30 palavras) em português do Brasil.
        Produto: {nome_produto}
        Preço: {preco}
        Desconto: {desconto or "oferta"}
        Loja: {loja}
        Destaque: {beneficio}

        Regras:
        - Tom firme, rápido e comercial.
        - Sem emojis, sem asteriscos, sem marcações de cena. Apenas o texto exato que será narrado.
        - Finalize exatamente com: Link na bio.
        """
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        txt = (response.text or "").strip().replace("*", "").replace("#", "")
        return txt if txt else fallback
    except Exception as e:
        print(f"[AVISO] Fallback de roteiro acionado: {e}")
        return fallback


async def _salvar_audio(texto: str, caminho_saida: str):
    communicate = edge_tts.Communicate(texto, VOZ_NARRACAO, rate="+12%", pitch="-4Hz")
    await communicate.save(caminho_saida)


def gerar_audio(texto: str, caminho_saida: str = SAIDA_AUDIO):
    asyncio.run(_salvar_audio(texto, caminho_saida))


def _baixar_arquivo(url: str, destino: str, timeout: int = 20) -> bool:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 14; SM-S921B) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
            )
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            dados = resp.read()
        if len(dados) > 5_000:
            with open(destino, "wb") as f:
                f.write(dados)
            return True
    except Exception as e:
        print(f"[AVISO] Falha ao baixar imagem ({url}): {e}")
    return False


def baixar_foto_original_da_url(url_pagina: str, destino: str = SAIDA_IMG_PROD) -> bool:
    """Extrai a foto original do anúncio (og:image / twitter:image / hiRes) e baixa."""
    if not url_pagina:
        return False

    if re.search(r"\.(jpg|jpeg|png|webp)(\?|$)", url_pagina, re.IGNORECASE):
        if _baixar_arquivo(url_pagina, destino):
            print(f"[OK] Imagem direta baixada: {destino}")
            return True

    req = urllib.request.Request(
        url_pagina,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 14; SM-S921B) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
            ),
            "Accept-Language": "pt-BR,pt;q=0.9",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            pagina = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"[AVISO] Não foi possível abrir a página do produto: {e}")
        return False

    padroes = [
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        r'"hiRes"\s*:\s*"(https://[^"]+)"',
        r'"large"\s*:\s*"(https://[^"]+\.(?:jpg|jpeg|png|webp)[^"]*)"',
    ]

    for padrao in padroes:
        m = re.search(padrao, pagina, re.IGNORECASE)
        if m:
            img_url = html.unescape(m.group(1)).replace("\\u002F", "/")
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            if _baixar_arquivo(img_url, destino):
                print(f"[OK] Foto original extraída: {img_url}")
                return True
    return False


def _desenhar_selo_central(draw, texto: str, y: int, fonte, cor_fundo, cor_texto, pad_x=28, pad_y=12, raio=14):
    w, h = _medir_texto(draw, texto, fonte)
    x = (LARGURA - (w + pad_x * 2)) // 2
    draw.rounded_rectangle([x, y, x + w + pad_x * 2, y + h + pad_y * 2], radius=raio, fill=cor_fundo)
    draw.text((x + pad_x, y + pad_y), texto, fill=cor_texto, font=fonte)
    return y + h + pad_y * 2


def _desenhar_bloco_central(draw, linhas, y_inicio: int, fonte, cor_texto=(255, 255, 255), espaco=12):
    y = y_inicio
    for linha in linhas:
        w, h = _medir_texto(draw, linha, fonte)
        x = (LARGURA - w) // 2
        draw.text((x + 2, y + 2), linha, fill=(0, 0, 0), font=fonte)
        draw.text((x, y), linha, fill=cor_texto, font=fonte)
        y += h + espaco
    return y


def _criar_fundo_gradiente(cor_topo=(12, 16, 26), cor_base=(24, 30, 44)):
    img = Image.new("RGB", (LARGURA, ALTURA), cor_topo)
    draw = ImageDraw.Draw(img)
    for y in range(ALTURA):
        t = y / ALTURA
        r = int(cor_topo[0] + (cor_base[0] - cor_topo[0]) * t)
        g = int(cor_topo[1] + (cor_base[1] - cor_topo[1]) * t)
        b = int(cor_topo[2] + (cor_base[2] - cor_topo[2]) * t)
        draw.line([(0, y), (LARGURA, y)], fill=(r, g, b))
    return img, draw


def criar_cenas_esmerilhadeira(
    nome_produto: str,
    preco: str,
    desconto: str = "",
    loja: str = "Amazon",
    caminho_img: str = None,
):
    """
    CENA 1 (Oferta): Selo 'OFERTA IMPERDÍVEL!' + Foto Original em card branco + Selo % OFF + Preço.
    CENA 2 (Final): Tela limpa 'LINK NA BIO' + 'ACHADOS MAGNUM' + Disponível na loja.
    """
    f_badge = _carregar_fonte(30)
    f_off = _carregar_fonte(36)
    f_titulo = _carregar_fonte(34)
    f_preco = _carregar_fonte(58)
    f_loja = _carregar_fonte(28)
    f_cta = _carregar_fonte(54)
    f_marca = _carregar_fonte(38)

    # --- CENA 1: OFERTA COM FOTO ORIGINAL ---
    img1, d1 = _criar_fundo_gradiente((14, 18, 28), (30, 20, 12))
    _desenhar_selo_central(d1, "OFERTA IMPERDÍVEL!", 58, f_badge, (255, 165, 0), (12, 12, 16))

    # Card branco com a foto real do produto
    card_top = 155
    card_h = 540
    if caminho_img and os.path.exists(caminho_img):
        try:
            prod = Image.open(caminho_img).convert("RGBA")
            prod.thumbnail((LARGURA - 110, card_h - 40), Image.Resampling.LANCZOS)
            cw = max(prod.width + 48, 360)
            ch = max(prod.height + 48, 360)
            cx = (LARGURA - cw) // 2
            cy = card_top + (card_h - ch) // 2
            d1.rounded_rectangle(
                [cx, cy, cx + cw, cy + ch],
                radius=26,
                fill=(255, 255, 255),
                outline=(255, 165, 0),
                width=5,
            )
            px = (LARGURA - prod.width) // 2
            py = cy + (ch - prod.height) // 2
            img1.paste(prod, (px, py), prod)
        except Exception as e:
            print(f"[AVISO] Erro ao colar foto real na cena 1: {e}")

    # Nome do produto
    linhas_nome = textwrap.wrap(nome_produto.upper(), width=26)[:2]
    y_after = _desenhar_bloco_central(d1, linhas_nome, 735, f_titulo, (245, 245, 245))

    # Selo de desconto (ex: 43% OFF)
    y_preco = y_after + 18
    if desconto:
        y_preco = _desenhar_selo_central(
            d1, desconto.upper(), y_after + 14, f_off, (220, 38, 38), (255, 255, 255), pad_x=30, pad_y=10
        ) + 22

    # Caixa de preço auto-ajustável
    w_p, h_p = _medir_texto(d1, preco, f_preco)
    bx = (LARGURA - (w_p + 58)) // 2
    d1.rounded_rectangle(
        [bx, y_preco, bx + w_p + 58, y_preco + h_p + 32],
        radius=18,
        fill=(12, 18, 30),
        outline=(255, 195, 45),
        width=4,
    )
    d1.text((bx + 29, y_preco + 14), preco, fill=(255, 195, 45), font=f_preco)

    # Loja
    _desenhar_bloco_central(d1, [f"na {loja}"], y_preco + h_p + 54, f_loja, (205, 215, 225))
    img1.save(CENA_1)

    # --- CENA 2: TELA FINAL DE CONVERSÃO ---
    img2, d2 = _criar_fundo_gradiente((10, 14, 24), (16, 26, 40))
    _desenhar_selo_central(d2, "ACHADOS MAGNUM", 260, f_marca, (255, 165, 0), (10, 12, 20), pad_x=36, pad_y=18)

    # Botão principal LINK NA BIO
    w_c, h_c = _medir_texto(d2, "LINK NA BIO", f_cta)
    cx = (LARGURA - (w_c + 80)) // 2
    cy = 520
    d2.rounded_rectangle([cx, cy, cx + w_c + 80, cy + h_c + 44], radius=24, fill=(0, 212, 255))
    d2.text((cx + 40, cy + 20), "LINK NA BIO", fill=(8, 12, 22), font=f_cta)

    _desenhar_bloco_central(d2, [f"Disponível na {loja}"], 720, f_badge, (235, 245, 255))
    _desenhar_bloco_central(d2, ["TOQUE E APROVEITE"], 800, f_loja, (255, 195, 45))
    img2.save(CENA_2)


def _encontrar_clipe_abertura() -> str:
    """Procura o primeiro .mp4 curto na pasta src/assets/ para usar como gancho de 3s."""
    if not os.path.isdir(PASTA_ASSETS):
        return ""
    for arq in sorted(os.listdir(PASTA_ASSETS)):
        if arq.lower().endswith(".mp4"):
            return os.path.join(PASTA_ASSETS, arq)
    return ""


def obter_duracao_audio(caminho_audio: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", caminho_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 10.0


def renderizar_video_esmerilhadeira(caminho_audio: str, caminho_saida: str = SAIDA_VIDEO):
    dur_total = obter_duracao_audio(caminho_audio) + 0.4
    clipe_hook = _encontrar_clipe_abertura()
    dur_hook = 3.0 if clipe_hook else 0.0

    dur_corpo = max(4.0, dur_total - dur_hook)
    d_oferta = round(dur_corpo * 0.68, 2)
    d_final = round(dur_corpo - d_oferta, 2)

    with open(SAIDA_LISTA_CENAS, "w", encoding="utf-8") as f:
        f.write(f"file '{os.path.abspath(CENA_1)}'\n")
        f.write(f"duration {d_oferta}\n")
        f.write(f"file '{os.path.abspath(CENA_2)}'\n")
        f.write(f"duration {d_final}\n")
        f.write(f"file '{os.path.abspath(CENA_2)}'\n")

    # 1) Renderiza corpo (Oferta + Tela Final)
    cmd_corpo = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", SAIDA_LISTA_CENAS,
        "-vf", f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,crop={LARGURA}:{ALTURA},format=yuv420p",
        "-r", "24", "-an",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "1",
        SAIDA_VIDEO_CORPO
    ]
    subprocess.run(cmd_corpo, check=True)

    if clipe_hook:
        # 2) Normaliza os primeiros 3s do clipe de ação da pasta assets/
        cmd_hook = [
            "ffmpeg", "-y",
            "-i", clipe_hook,
            "-t", "3",
            "-vf", f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,crop={LARGURA}:{ALTURA},format=yuv420p",
            "-r", "24", "-an",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "1",
            SAIDA_CLIP_HOOK
        ]
        subprocess.run(cmd_hook, check=True)

        with open(SAIDA_LISTA_FINAL, "w", encoding="utf-8") as f:
            f.write(f"file '{os.path.abspath(SAIDA_CLIP_HOOK)}'\n")
            f.write(f"file '{os.path.abspath(SAIDA_VIDEO_CORPO)}'\n")

        cmd_final = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0", "-i", SAIDA_LISTA_FINAL,
            "-i", caminho_audio,
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "96k",
            "-shortest",
            "-movflags", "+faststart",
            caminho_saida
        ]
    else:
        cmd_final = [
            "ffmpeg", "-y",
            "-i", SAIDA_VIDEO_CORPO,
            "-i", caminho_audio,
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "96k",
            "-shortest",
            "-movflags", "+faststart",
            caminho_saida
        ]

    subprocess.run(cmd_final, check=True)
    return caminho_saida


def gerar_video_propaganda_magnum(
    nome_produto: str,
    preco: str,
    beneficio: str,
    imagem_produto_opcional: str = None,
    url_produto: str = None,
    desconto: str = "",
    loja: str = "Amazon",
) -> str:
    print("[1/5] Gerando roteiro no Gemini...")
    roteiro = gerar_roteiro_gemini(nome_produto, preco, beneficio, desconto, loja)
    print(f"Roteiro: {roteiro}")

    print("[2/5] Gerando narração neural...")
    gerar_audio(roteiro, SAIDA_AUDIO)

    print("[3/5] Obtendo foto ORIGINAL do produto...")
    bg_final = None
    if imagem_produto_opcional and os.path.exists(imagem_produto_opcional):
        bg_final = imagem_produto_opcional
    elif url_produto and baixar_foto_original_da_url(url_produto, SAIDA_IMG_PROD):
        bg_final = SAIDA_IMG_PROD
    else:
        print("[AVISO] Nenhuma foto real ou URL de oferta informada.")

    print("[4/5] Gerando cenas no padrão esmerilhadeira...")
    criar_cenas_esmerilhadeira(nome_produto, preco, desconto, loja, bg_final)

    print("[5/5] Renderizando vídeo final leve com FFmpeg...")
    video_final = renderizar_video_esmerilhadeira(SAIDA_AUDIO, SAIDA_VIDEO)
    print(f"Concluído: {video_final}")
    return video_final


if __name__ == "__main__":
    gerar_video_propaganda_magnum(
        nome_produto="Esmerilhadeira Angular 115mm 500W",
        preco="R$ 84,55",
        beneficio="Corte rápido e compacto para oficina",
        desconto="43% OFF",
        loja="Amazon",
    )
