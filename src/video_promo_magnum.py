import asyncio
import os
import subprocess
import textwrap
import urllib.parse
import urllib.request
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES GERAIS (MAGNUM PROMO - 100% AUTÔNOMO, SEM CHAVE DE B-ROLL)
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
VOZ_NARRACAO = "pt-BR-AntonioNeural"

SAIDA_VIDEO = "promo_magnum_final.mp4"
SAIDA_AUDIO = "narracao_magnum.mp3"
SAIDA_IMG_IA = "produto_ia_magnum.jpg"
SAIDA_LISTA = "cenas_magnum.txt"
CENA_1 = "cena_1.png"
CENA_2 = "cena_2.png"
CENA_3 = "cena_3.png"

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


def gerar_roteiro_gemini(nome_produto: str, preco: str, beneficio: str) -> str:
    """Gera roteiro curto (12-15s) via Gemini."""
    fallback = (
        f"Atenção. Oportunidade real no Achados Magnum. "
        f"{nome_produto}. {beneficio}. "
        f"Por apenas {preco}. Link na bio."
    )
    if not GEMINI_API_KEY:
        return fallback

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = f"""
        Escreva um roteiro de locução para vídeo curto de propaganda (máximo 14 segundos, 30 a 35 palavras) em português do Brasil.
        Produto: {nome_produto}
        Preço: {preco}
        Destaque: {beneficio}
        Canal: Achados Magnum

        Regras:
        - Tom direto, sério e firme, sem exageros infantis.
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
    communicate = edge_tts.Communicate(texto, VOZ_NARRACAO, rate="+10%", pitch="-4Hz")
    await communicate.save(caminho_saida)


def gerar_audio(texto: str, caminho_saida: str = SAIDA_AUDIO):
    asyncio.run(_salvar_audio(texto, caminho_saida))


def gerar_imagem_pollinations(nome_produto: str, destino: str = SAIDA_IMG_IA) -> bool:
    """Gera arte cinematográfica do produto sem precisar de chave de API."""
    prompt_en = (
        f"commercial product photography of {nome_produto}, "
        f"dramatic dark studio lighting, moody cyan and amber rim light, "
        f"blade runner aesthetic, ultra detailed, vertical portrait, no text, no watermark"
    )
    url = (
        f"https://image.pollinations.ai/prompt/{urllib.parse.quote(prompt_en)}"
        f"?width={LARGURA}&height={ALTURA}&nologo=true&model=flux"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Magnum-Bot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            dados = resp.read()
        if len(dados) > 10_000:
            with open(destino, "wb") as f:
                f.write(dados)
            print(f"[OK] Arte IA gerada: {destino} ({len(dados)} bytes)")
            return True
    except Exception as e:
        print(f"[AVISO] Pollinations falhou: {e}")
    return False


def _preparar_fundo(caminho_imagem: str = None) -> Image.Image:
    """Abre a arte real (ou URL/arquivo local) redimensionada para 720x1280 e aplica vinheta escura."""
    if caminho_imagem and os.path.exists(caminho_imagem):
        try:
            img = Image.open(caminho_imagem).convert("RGB")
            iw, ih = img.size
            escala = max(LARGURA / iw, ALTURA / ih)
            nw, nh = int(iw * escala), int(ih * escala)
            img = img.resize((nw, nh), Image.Resampling.LANCZOS)
            left = (nw - LARGURA) // 2
            top = (nh - ALTURA) // 2
            img = img.crop((left, top, left + LARGURA, top + ALTURA))
        except Exception:
            img = Image.new("RGB", (LARGURA, ALTURA), (10, 14, 22))
    else:
        img = Image.new("RGB", (LARGURA, ALTURA), (10, 14, 22))

    # Overlay escuro suave em cima e embaixo para leitura perfeita
    overlay = Image.new("RGBA", (LARGURA, ALTURA), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(ALTURA):
        if y < 220:
            a = int(175 * (1 - y / 220))
            od.line([(0, y), (LARGURA, y)], fill=(6, 10, 18, a))
        elif y > ALTURA - 520:
            a = int(225 * ((y - (ALTURA - 520)) / 520))
            od.line([(0, y), (LARGURA, y)], fill=(6, 10, 18, a))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _desenhar_selo(draw, texto: str, x: int, y: int, fonte, cor_fundo, cor_texto, pad_x=22, pad_y=12):
    w, h = _medir_texto(draw, texto, fonte)
    draw.rectangle([x, y, x + w + pad_x * 2, y + h + pad_y * 2], fill=cor_fundo)
    draw.text((x + pad_x, y + pad_y), texto, fill=cor_texto, font=fonte)


def _desenhar_bloco_central(draw, linhas, y_inicio: int, fonte, cor_texto=(255, 255, 255), espaco=14):
    y = y_inicio
    for linha in linhas:
        w, h = _medir_texto(draw, linha, fonte)
        x = (LARGURA - w) // 2
        draw.text((x + 2, y + 2), linha, fill=(0, 0, 0), font=fonte)
        draw.text((x, y), linha, fill=cor_texto, font=fonte)
        y += h + espaco
    return y


def criar_cenas(nome_produto: str, preco: str, beneficio: str, caminho_bg: str = None):
    """Cria 3 quadros sobre a imagem real do produto, com caixas auto-ajustáveis (nunca corta texto)."""
    f_tag = _carregar_fonte(26)
    f_titulo = _carregar_fonte(42)
    f_sub = _carregar_fonte(36)
    f_preco = _carregar_fonte(64)
    f_cta = _carregar_fonte(38)

    base = _preparar_fundo(caminho_bg)

    # --- CENA 1: PRODUTO + DESTAQUE ---
    img1 = base.copy()
    d1 = ImageDraw.Draw(img1)
    _desenhar_selo(d1, "ACHADOS MAGNUM", 40, 48, f_tag, (255, 165, 0), (10, 12, 20))
    linhas_prod = textwrap.wrap(nome_produto.upper(), width=20)[:3]
    _desenhar_bloco_central(d1, linhas_prod, ALTURA - 380, f_titulo, (255, 255, 255))
    img1.save(CENA_1)

    # --- CENA 2: BENEFÍCIO ---
    img2 = base.copy()
    d2 = ImageDraw.Draw(img2)
    _desenhar_selo(d2, "DESTAQUE", 40, 48, f_tag, (0, 212, 255), (10, 12, 20))
    linhas_ben = textwrap.wrap(beneficio.upper(), width=22)[:4]
    _desenhar_bloco_central(d2, linhas_ben, ALTURA - 400, f_sub, (240, 248, 255))
    img2.save(CENA_2)

    # --- CENA 3: PREÇO + CTA ---
    img3 = base.copy()
    d3 = ImageDraw.Draw(img3)
    _desenhar_selo(d3, "OFERTA CONFIRMADA", 40, 48, f_tag, (255, 165, 0), (10, 12, 20))

    w_p, h_p = _medir_texto(d3, preco, f_preco)
    bx = (LARGURA - (w_p + 56)) // 2
    by = ALTURA - 350
    d3.rectangle([bx, by, bx + w_p + 56, by + h_p + 34], fill=(10, 16, 28), outline=(255, 185, 40), width=4)
    d3.text((bx + 28, by + 16), preco, fill=(255, 195, 45), font=f_preco)

    w_c, h_c = _medir_texto(d3, "LINK NA BIO", f_cta)
    cx = (LARGURA - (w_c + 52)) // 2
    cy = ALTURA - 180
    d3.rectangle([cx, cy, cx + w_c + 52, cy + h_c + 26], fill=(0, 212, 255))
    d3.text((cx + 26, cy + 12), "LINK NA BIO", fill=(8, 12, 22), font=f_cta)
    img3.save(CENA_3)


def obter_duracao_audio(caminho_audio: str) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", caminho_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 12.0


def renderizar_video_leve(caminho_audio: str, caminho_saida: str = SAIDA_VIDEO):
    dur_total = obter_duracao_audio(caminho_audio) + 0.4
    d1 = round(dur_total * 0.34, 2)
    d2 = round(dur_total * 0.33, 2)
    d3 = round(dur_total - d1 - d2, 2)

    with open(SAIDA_LISTA, "w", encoding="utf-8") as f:
        f.write(f"file '{os.path.abspath(CENA_1)}'\n")
        f.write(f"duration {d1}\n")
        f.write(f"file '{os.path.abspath(CENA_2)}'\n")
        f.write(f"duration {d2}\n")
        f.write(f"file '{os.path.abspath(CENA_3)}'\n")
        f.write(f"duration {d3}\n")
        f.write(f"file '{os.path.abspath(CENA_3)}'\n")

    filtro = (
        f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
        f"crop={LARGURA}:{ALTURA},"
        f"eq=contrast=1.10:saturation=1.16,"
        f"format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", SAIDA_LISTA,
        "-i", caminho_audio,
        "-vf", filtro,
        "-r", "24",
        "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
        "-crf", "26", "-threads", "1",
        "-c:a", "aac", "-b:a", "96k",
        "-shortest",
        "-movflags", "+faststart",
        caminho_saida
    ]
    subprocess.run(cmd, check=True)
    return caminho_saida


def gerar_video_propaganda_magnum(
    nome_produto: str,
    preco: str,
    beneficio: str,
    imagem_produto_opcional: str = None,
) -> str:
    print("[1/5] Gerando roteiro no Gemini...")
    roteiro = gerar_roteiro_gemini(nome_produto, preco, beneficio)
    print(f"Roteiro: {roteiro}")

    print("[2/5] Gerando narração neural...")
    gerar_audio(roteiro, SAIDA_AUDIO)

    print("[3/5] Obtendo imagem real do produto...")
    bg_final = None
    if imagem_produto_opcional and os.path.exists(imagem_produto_opcional):
        bg_final = imagem_produto_opcional
    elif gerar_imagem_pollinations(nome_produto, SAIDA_IMG_IA):
        bg_final = SAIDA_IMG_IA

    print("[4/5] Criando 3 cenas com caixas auto-ajustáveis...")
    criar_cenas(nome_produto, preco, beneficio, bg_final)

    print("[5/5] Renderizando vídeo leve com FFmpeg...")
    video_final = renderizar_video_leve(SAIDA_AUDIO, SAIDA_VIDEO)
    print(f"Concluído: {video_final}")
    return video_final


if __name__ == "__main__":
    gerar_video_propaganda_magnum(
        nome_produto="Chave de Impacto Bosch 18V",
        preco="R$ 899,00",
        beneficio="Torque alto para oficina e manutenção pesada"
    )
