import asyncio
import os
import subprocess
import textwrap
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES GERAIS (MAGNUM PROMO - 3 CENAS LEVE RENDER)
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
VOZ_NARRACAO = "pt-BR-AntonioNeural"
SAIDA_VIDEO = "promo_magnum_final.mp4"
SAIDA_AUDIO = "narracao_magnum.mp3"
SAIDA_LISTA = "cenas_magnum.txt"
CENA_1 = "cena_1.png"
CENA_2 = "cena_2.png"
CENA_3 = "cena_3.png"

LARGURA = 720
ALTURA = 1280


def _carregar_fonte(tamanho: int):
    caminhos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for c in caminhos:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, tamanho)
            except OSError:
                pass
    return ImageFont.load_default()


def gerar_roteiro_gemini(nome_produto: str, preco: str, beneficio: str) -> str:
    """Gera um roteiro curto, direto e persuasivo (12-15s) via Gemini."""
    if not GEMINI_API_KEY:
        return (
            f"Atenção. Oportunidade real no Achados Magnum. "
            f"{nome_produto}. {beneficio}. "
            f"Por apenas {preco}. Comenta foco e garante o link."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""
    Escreva um roteiro de locução para vídeo curto de propaganda (máximo 14 segundos, cerca de 30 a 35 palavras) em português do Brasil.
    Produto: {nome_produto}
    Preço: {preco}
    Destaque: {beneficio}
    Canal: Achados Magnum

    Regras:
    - Tom direto, sério e firme, sem exageros infantis.
    - Sem emojis, sem asteriscos, sem marcações de cena. Apenas o texto exato que será narrado.
    - Finalize exatamente com: Comenta foco para receber o link.
    """
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return response.text.strip().replace("*", "").replace("#", "")
    except Exception as e:
        print(f"[AVISO] Fallback de roteiro acionado: {e}")
        return (
            f"Achado confirmado no Magnum. {nome_produto}. "
            f"{beneficio}. Por {preco}. Comenta foco para receber o link."
        )


async def _salvar_audio(texto: str, caminho_saida: str):
    communicate = edge_tts.Communicate(texto, VOZ_NARRACAO, rate="+10%", pitch="-4Hz")
    await communicate.save(caminho_saida)


def gerar_audio(texto: str, caminho_saida: str = SAIDA_AUDIO):
    asyncio.run(_salvar_audio(texto, caminho_saida))


def _base_blade_runner(cor_topo=(8, 12, 22), cor_base=(18, 36, 56)):
    """Cria fundo vertical estilo cyberpunk sóbrio (ciano + âmbar)."""
    img = Image.new("RGB", (LARGURA, ALTURA), color=cor_topo)
    draw = ImageDraw.Draw(img)
    for y in range(ALTURA):
        t = y / ALTURA
        r = int(cor_topo[0] + (cor_base[0] - cor_topo[0]) * t)
        g = int(cor_topo[1] + (cor_base[1] - cor_topo[1]) * t)
        b = int(cor_topo[2] + (cor_base[2] - cor_topo[2]) * t)
        draw.line([(0, y), (LARGURA, y)], fill=(r, g, b))

    # Moldura fina minimalista
    draw.rectangle([32, 80, LARGURA - 32, ALTURA - 80], outline=(0, 212, 255), width=3)
    draw.line([(60, 175), (LARGURA - 60, 175)], fill=(255, 165, 0), width=4)
    return img, draw


def _colar_foto_produto(img, caminho_foto: str, y_topo: int = 230, altura_max: int = 440):
    """Encaixa a foto real do produto no centro superior se existir."""
    if not caminho_foto or not os.path.exists(caminho_foto):
        return
    try:
        prod = Image.open(caminho_foto).convert("RGB")
        prod.thumbnail((LARGURA - 120, altura_max))
        x = (LARGURA - prod.width) // 2
        y = y_topo + (altura_max - prod.height) // 2
        img.paste(prod, (x, y))
    except Exception as e:
        print(f"[AVISO] Falha ao colar foto do produto: {e}")


def criar_cenas(nome_produto: str, preco: str, beneficio: str, imagem_produto: str = None):
    """Gera 3 quadros distintos para corte dinâmico."""
    f_tag = _carregar_fonte(30)
    f_titulo = _carregar_fonte(46)
    f_sub = _carregar_fonte(38)
    f_preco = _carregar_fonte(74)
    f_cta = _carregar_fonte(42)

    # --- CENA 1: CAPA DE IMPACTO ---
    img1, d1 = _base_blade_runner((10, 12, 20), (35, 22, 12))
    d1.text((60, 118), "ACHADOS MAGNUM", fill=(0, 212, 255), font=f_tag)
    d1.rectangle([55, 230, 390, 290], fill=(255, 165, 0))
    d1.text((75, 242), "OPORTUNIDADE", fill=(10, 12, 20), font=f_tag)
    _colar_foto_produto(img1, imagem_produto, y_topo=330, altura_max=390)

    linhas_prod = textwrap.wrap(nome_produto.upper(), width=18)
    y_t = 760 if imagem_produto else 490
    for linha in linhas_prod[:4]:
        d1.text((60, y_t), linha, fill=(248, 248, 248), font=f_titulo)
        y_t += 62
    d1.text((60, ALTURA - 150), "CONFIRA AGORA", fill=(255, 185, 40), font=f_tag)
    img1.save(CENA_1)

    # --- CENA 2: DESTAQUE / BENEFÍCIO ---
    img2, d2 = _base_blade_runner((8, 18, 28), (10, 40, 52))
    d2.text((60, 118), "POR QUE VALE A PENA", fill=(255, 185, 40), font=f_tag)
    _colar_foto_produto(img2, imagem_produto, y_topo=240, altura_max=380)

    linhas_ben = textwrap.wrap(beneficio.upper(), width=20)
    y_b = 690 if imagem_produto else 470
    for linha in linhas_ben[:5]:
        d2.text((60, y_b), linha, fill=(235, 248, 255), font=f_sub)
        y_b += 56
    d2.rectangle([55, ALTURA - 220, LARGURA - 55, ALTURA - 135], fill=(12, 32, 48), outline=(0, 212, 255), width=3)
    d2.text((85, ALTURA - 196), "SELEÇÃO DIRETA MAGNUM", fill=(0, 212, 255), font=f_tag)
    img2.save(CENA_2)

    # --- CENA 3: PREÇO + CTA ---
    img3, d3 = _base_blade_runner((16, 12, 22), (48, 26, 8))
    d3.text((60, 118), "OFERTA CONFIRMADA", fill=(0, 212, 255), font=f_tag)

    d3.text((60, 320), "POR APENAS:", fill=(210, 220, 230), font=f_sub)
    d3.rectangle([50, 395, LARGURA - 50, 545], fill=(22, 28, 42), outline=(255, 165, 0), width=5)
    d3.text((82, 428), preco, fill=(255, 195, 45), font=f_preco)

    d3.rectangle([50, 720, LARGURA - 50, 880], fill=(0, 212, 255))
    d3.text((130, 748), "COMENTA:", fill=(8, 12, 22), font=f_tag)
    d3.text((130, 795), "FOCO", fill=(8, 12, 22), font=f_cta)
    d3.text((60, ALTURA - 150), "LINK NO CANAL OFICIAL", fill=(240, 240, 240), font=f_tag)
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


def renderizar_video_3_cenas(caminho_audio: str, caminho_saida: str = SAIDA_VIDEO):
    """
    Concatena as 3 cenas em corte rápido com a duração exata do áudio.
    Ultra-leve para o plano gratuito do Render (sem OOM).
    """
    dur_total = obter_duracao_audio(caminho_audio) + 0.4
    d1 = round(dur_total * 0.34, 2)
    d2 = round(dur_total * 0.34, 2)
    d3 = round(dur_total - d1 - d2, 2)

    with open(SAIDA_LISTA, "w", encoding="utf-8") as f:
        f.write(f"file '{os.path.abspath(CENA_1)}'\n")
        f.write(f"duration {d1}\n")
        f.write(f"file '{os.path.abspath(CENA_2)}'\n")
        f.write(f"duration {d2}\n")
        f.write(f"file '{os.path.abspath(CENA_3)}'\n")
        f.write(f"duration {d3}\n")
        # Repetir o último frame evita corte precoce no demuxer concat
        f.write(f"file '{os.path.abspath(CENA_3)}'\n")

    filtro = (
        f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
        f"crop={LARGURA}:{ALTURA},"
        f"eq=contrast=1.10:saturation=1.15,"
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
    imagem_produto_opcional: str = None
) -> str:
    """Gera roteiro, áudio e vídeo dinâmico de 3 cenas."""
    print("[1/4] Gerando roteiro no Gemini...")
    roteiro = gerar_roteiro_gemini(nome_produto, preco, beneficio)
    print(f"Roteiro: {roteiro}")

    print("[2/4] Gerando narração neural...")
    gerar_audio(roteiro, SAIDA_AUDIO)

    print("[3/4] Gerando 3 cenas em corte rápido...")
    criar_cenas(nome_produto, preco, beneficio, imagem_produto_opcional)

    print("[4/4] Renderizando vídeo leve (3 cenas) com FFmpeg...")
    video_final = renderizar_video_3_cenas(SAIDA_AUDIO, SAIDA_VIDEO)
    print(f"Concluído: {video_final}")
    return video_final


if __name__ == "__main__":
    gerar_video_propaganda_magnum(
        nome_produto="Chave de Impacto Bosch 18V",
        preco="R$ 899,00",
        beneficio="Torque alto, ideal para oficina e manutenção pesada"
    )
