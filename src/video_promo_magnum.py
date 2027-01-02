import asyncio
import json
import os
import subprocess
import textwrap
import urllib.parse
import urllib.request
import edge_tts
from google import genai
from PIL import Image, ImageDraw, ImageFont

# ==========================================
# CONFIGURAÇÕES GERAIS (MAGNUM PROMO - COM VÍDEO DE FUNDO REAL)
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "").strip()
VOZ_NARRACAO = "pt-BR-AntonioNeural"

SAIDA_VIDEO = "promo_magnum_final.mp4"
SAIDA_AUDIO = "narracao_magnum.mp3"
SAIDA_BROLL = "broll_magnum.mp4"
SAIDA_OVERLAY = "overlay_magnum.png"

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


def gerar_roteiro_gemini(nome_produto: str, preco: str, beneficio: str) -> str:
    """Gera um roteiro curto, direto e persuasivo (12-15s) via Gemini."""
    if not GEMINI_API_KEY:
        return (
            f"Atenção. Oportunidade real no Achados Magnum. "
            f"{nome_produto}. {beneficio}. "
            f"Por apenas {preco}. Comenta foco para receber o link."
        )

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


def baixar_broll_pexels(termo_ingles: str, destino: str = SAIDA_BROLL) -> bool:
    """Baixa 1 vídeo vertical real (MP4) do Pexels para usar como fundo em movimento."""
    if not PEXELS_API_KEY:
        print("[AVISO] PEXELS_API_KEY não configurada no Render. Usando fundo estático.")
        return False

    q = urllib.parse.quote(termo_ingles)
    url = f"https://api.pexels.com/videos/search?query={q}&orientation=portrait&per_page=3"
    req = urllib.request.Request(
        url,
        headers={"Authorization": PEXELS_API_KEY, "User-Agent": "Magnum-Promo/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for vid in (data.get("videos") or []):
            arquivos = [
                f for f in (vid.get("video_files") or [])
                if str(f.get("file_type")) == "video/mp4" and f.get("link")
            ]
            # Prefere HD leve (~720p) para não estourar RAM no Render
            arquivos.sort(key=lambda x: abs(int(x.get("height") or 0) - 1280))
            if arquivos:
                link_mp4 = arquivos[0]["link"]
                urllib.request.urlretrieve(link_mp4, destino)
                if os.path.exists(destino) and os.path.getsize(destino) > 50_000:
                    print(f"[OK] B-roll baixado do Pexels: {destino}")
                    return True
    except Exception as e:
        print(f"[AVISO] Falha ao baixar B-roll Pexels: {e}")
    return False


def criar_overlay_transparente(nome_produto: str, preco: str, beneficio: str, destino: str = SAIDA_OVERLAY):
    """Cria uma camada PNG transparente com design limpo para sobrepor ao vídeo em movimento."""
    img = Image.new("RGBA", (LARGURA, ALTURA), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Gradiente escuro nas faixas superior e inferior para leitura perfeita sobre o vídeo
    for y in range(ALTURA):
        if y < 260:
            alpha = int(190 * (1 - y / 260))
            draw.line([(0, y), (LARGURA, y)], fill=(6, 10, 18, alpha))
        elif y > ALTURA - 480:
            alpha = int(215 * ((y - (ALTURA - 480)) / 480))
            draw.line([(0, y), (LARGURA, y)], fill=(6, 10, 18, alpha))

    f_tag = _carregar_fonte(28)
    f_titulo = _carregar_fonte(46)
    f_preco = _carregar_fonte(66)
    f_cta = _carregar_fonte(34)

    # Topo: Selo Achados Magnum
    draw.rectangle([40, 60, 360, 114], fill=(255, 165, 0, 240))
    draw.text((62, 72), "ACHADOS MAGNUM", fill=(10, 12, 20, 255), font=f_tag)

    # Base: Nome do produto
    linhas = textwrap.wrap(nome_produto.upper(), width=20)
    y_t = ALTURA - 420
    for linha in linhas[:3]:
        draw.text((42, y_t + 2), linha, fill=(0, 0, 0, 220), font=f_titulo)
        draw.text((40, y_t), linha, fill=(255, 255, 255, 255), font=f_titulo)
        y_t += 56

    # Preço em destaque
    draw.rectangle([40, ALTURA - 235, 420, ALTURA - 140], fill=(10, 16, 28, 225), outline=(255, 185, 40, 255), width=4)
    draw.text((64, ALTURA - 222), preco, fill=(255, 195, 45, 255), font=f_preco)

    # CTA
    draw.text((40, ALTURA - 108), "COMENTA: FOCO", fill=(0, 220, 255, 255), font=f_cta)

    img.save(destino, "PNG")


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


def renderizar_video_com_broll(caminho_audio: str, tem_broll: bool, caminho_saida: str = SAIDA_VIDEO):
    """Combina vídeo real em movimento (ou fundo escuro) + overlay transparente + áudio."""
    duracao = obter_duracao_audio(caminho_audio) + 0.4

    if tem_broll and os.path.exists(SAIDA_BROLL):
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", SAIDA_BROLL,
            "-i", SAIDA_OVERLAY,
            "-i", caminho_audio,
            "-filter_complex",
            (
                f"[0:v]scale={LARGURA}:{ALTURA}:force_original_aspect_ratio=increase,"
                f"crop={LARGURA}:{ALTURA},eq=contrast=1.12:saturation=1.18:brightness=-0.05[bg];"
                f"[bg][1:v]overlay=0:0:format=auto,format=yuv420p[v]"
            ),
            "-map", "[v]", "-map", "2:a",
            "-r", "24",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "1",
            "-c:a", "aac", "-b:a", "96k",
            "-t", f"{duracao:.2f}",
            "-movflags", "+faststart",
            caminho_saida
        ]
    else:
        # Plano B leve se ainda não houver PEXELS_API_KEY
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=#0b101b:s={LARGURA}x{ALTURA}:r=24",
            "-i", SAIDA_OVERLAY,
            "-i", caminho_audio,
            "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]",
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-threads", "1",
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
    imagem_produto_opcional: str = None,
    termo_broll_ingles: str = "power tool workshop drill sparks dark cinematic",
) -> str:
    """Pipeline completo: Roteiro + Voz + B-roll real Pexels + Overlay + Render FFmpeg."""
    print("[1/5] Gerando roteiro no Gemini...")
    roteiro = gerar_roteiro_gemini(nome_produto, preco, beneficio)
    print(f"Roteiro: {roteiro}")

    print("[2/5] Gerando narração neural...")
    gerar_audio(roteiro, SAIDA_AUDIO)

    print("[3/5] Buscando vídeo de fundo real no Pexels...")
    tem_broll = baixar_broll_pexels(termo_broll_ingles, SAIDA_BROLL)

    print("[4/5] Gerando camada gráfica transparente...")
    criar_overlay_transparente(nome_produto, preco, beneficio, SAIDA_OVERLAY)

    print("[5/5] Renderizando vídeo final...")
    video_final = renderizar_video_com_broll(SAIDA_AUDIO, tem_broll, SAIDA_VIDEO)
    print(f"Concluído: {video_final}")
    return video_final


if __name__ == "__main__":
    gerar_video_propaganda_magnum(
        nome_produto="Chave de Impacto Bosch 18V",
        preco="R$ 899,00",
        beneficio="Torque alto, ideal para oficina e manutenção pesada"
    )
