import asyncio
import os
import subprocess
import textwrap
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES GERAIS (MAGNUM PROMO - LEVE RENDER)
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
VOZ_NARRACAO = "pt-BR-AntonioNeural"  # Voz masculina grave e firme
SAIDA_VIDEO = "promo_magnum_final.mp4"
SAIDA_AUDIO = "narracao_magnum.mp3"
SAIDA_BG = "bg_magnum.png"

# Dimensões verticais HD (ideal para celular e plano gratuito do Render)
LARGURA = 720
ALTURA = 1280


def gerar_roteiro_gemini(nome_produto: str, preco: str, beneficio: str) -> str:
    """Gera um roteiro curto, direto e persuasivo (15s) via Gemini."""
    if not GEMINI_API_KEY:
        return (
            f"Atenção. Oportunidade real no Achados Magnum. "
            f"{nome_produto} por apenas {preco}. "
            f"{beneficio}. Link direto na bio ou no canal."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""
    Escreva um roteiro de locução para vídeo curto de propaganda (máximo 15 segundos, cerca de 35 palavras) em português do Brasil.
    Produto: {nome_produto}
    Preço: {preco}
    Destaque: {beneficio}
    Canal: Achados Magnum

    Regras:
    - Tom direto, sério, sem exageros infantis ou gírias forçadas.
    - Sem emojis, sem asteriscos, sem marcações de cena. Apenas o texto exato que será narrado.
    - Finalize chamando para o canal Achados Magnum.
    """
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        texto = response.text.strip().replace("*", "").replace("#", "")
        return texto
    except Exception as e:
        print(f"[AVISO] Fallback de roteiro acionado: {e}")
        return (
            f"Achado confirmado no Magnum. {nome_produto} por {preco}. "
            f"{beneficio}. Corre no canal Achados Magnum e garante o seu."
        )


async def _salvar_audio(texto: str, caminho_saida: str):
    """Gera áudio neural gratuito usando edge-tts."""
    communicate = edge_tts.Communicate(texto, VOZ_NARRACAO, rate="+8%", pitch="-4Hz")
    await communicate.save(caminho_saida)


def gerar_audio(texto: str, caminho_saida: str = SAIDA_AUDIO):
    asyncio.run(_salvar_audio(texto, caminho_saida))


def criar_imagem_base(nome_produto: str, preco: str, caminho_bg: str = SAIDA_BG):
    """
    Gera um fundo visual limpo em estética escura / Blade Runner
    (caso nenhuma foto do produto seja passada) usando Pillow.
    """
    img = Image.new("RGB", (LARGURA, ALTURA), color=(10, 14, 22))
    draw = ImageDraw.Draw(img)

    # Gradiente sutil ciano/âmbar escuro estilo cyberpunk sóbrio
    for y in range(ALTURA):
        r = int(8 + (y / ALTURA) * 18)
        g = int(12 + (y / ALTURA) * 28)
        b = int(20 + (y / ALTURA) * 40)
        draw.line([(0, y), (LARGURA, y)], fill=(r, g, b))

    # Moldura tecnológica minimalista
    draw.rectangle([40, 120, LARGURA - 40, ALTURA - 120], outline=(0, 212, 255), width=3)
    draw.line([(70, 215), (LARGURA - 70, 215)], fill=(255, 165, 0), width=3)

    try:
        font_titulo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        font_preco = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 62)
        font_tag = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except OSError:
        font_titulo = ImageFont.load_default()
        font_preco = ImageFont.load_default()
        font_tag = ImageFont.load_default()

    # Cabeçalho
    draw.text((70, 155), "ACHADOS MAGNUM", fill=(0, 212, 255), font=font_tag)

    # Nome do produto quebrado em linhas
    linhas = textwrap.wrap(nome_produto.upper(), width=20)
    y_texto = 450
    for linha in linhas[:4]:
        draw.text((70, y_texto), linha, fill=(245, 245, 245), font=font_titulo)
        y_texto += 58

    # Preço em destaque âmbar
    draw.rectangle([60, y_texto + 45, LARGURA - 60, y_texto + 150], fill=(20, 28, 42), outline=(255, 165, 0), width=3)
    draw.text((90, y_texto + 62), preco, fill=(255, 185, 40), font=font_preco)

    # Rodapé
    draw.text((70, ALTURA - 180), "LINK NO CANAL OFICIAL", fill=(180, 200, 220), font=font_tag)

    img.save(caminho_bg)


def obter_duracao_audio(caminho_audio: str) -> float:
    """Mede a duração exata do áudio via ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", caminho_audio
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(res.stdout.strip())
    except ValueError:
        return 12.0


def renderizar_video_ffmpeg(
    caminho_imagem: str,
    caminho_audio: str,
    caminho_saida: str = SAIDA_VIDEO
):
    """
    Versao ultra-leve para Render Free (sem estourar RAM):
    720x1280, 24 fps, preset ultrafast, 1 thread, estilo Blade Runner.
    """
    duracao = obter_duracao_audio(caminho_audio) + 0.5

    filtro_video = (
        f"scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
        f"crop={LARGURA}:{ALTURA},"
        f"eq=contrast=1.12:saturation=1.18:brightness=-0.02,"
        f"colorbalance=rs=-0.03:gs=0.02:bs=0.06:rm=0.03:bm=0.02,"
        f"fade=t=in:st=0:d=0.6,"
        f"format=yuv420p"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "24", "-i", caminho_imagem,
        "-i", caminho_audio,
        "-vf", filtro_video,
        "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
        "-crf", "26", "-threads", "1",
        "-c:a", "aac", "-b:a", "96k",
        "-t", f"{duracao:.2f}",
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
    """Função principal: gera roteiro, áudio e vídeo final automaticamente."""
    print("[1/4] Gerando roteiro no Gemini...")
    roteiro = gerar_roteiro_gemini(nome_produto, preco, beneficio)
    print(f"Roteiro: {roteiro}")

    print("[2/4] Gerando narração neural...")
    gerar_audio(roteiro, SAIDA_AUDIO)

    print("[3/4] Preparando base visual...")
    if imagem_produto_opcional and os.path.exists(imagem_produto_opcional):
        bg_final = imagem_produto_opcional
    else:
        criar_imagem_base(nome_produto, preco, SAIDA_BG)
        bg_final = SAIDA_BG

    print("[4/4] Renderizando vídeo leve com FFmpeg (Blade Runner)...")
    video_final = renderizar_video_ffmpeg(bg_final, SAIDA_AUDIO, SAIDA_VIDEO)
    print(f"Concluído: {video_final}")
    return video_final


if __name__ == "__main__":
    gerar_video_propaganda_magnum(
        nome_produto="Chave de Impacto Bosch 18V",
        preco="R$ 899,00",
        beneficio="Torque alto, ideal para oficina e manutenção pesada"
    )
