# ==============================================================================
# src/video_promo_magnum.py — Padrão Oficial Estilo Luke Muse (ACHADOS MAGNUM)
# Estrutura Dinâmica em 3 Cenas:
#   - Cena 1: Header Brand + Produto em Destaque + Gancho ("PARA DE PAGAR CARO")
#   - Cena 2: Explosão de Oferta (DE / POR gigante em amarelo + Loja e % OFF)
#   - Cena 3: Conversão Oficial "LINK NA BIO" + "Achados Magnum"
# Blindagens:
#   - Render Free seguro: ffmpeg ultrafast, 1 thread, stillimage, crf=30
#   - Fallbacks: Edge-TTS automático com retry, limpeza estrita em try/finally
#   - Layout escuro premium: fundo grafite escuro com aura de iluminação
# ==============================================================================
import asyncio
import ipaddress
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import uuid
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = 50_000_000

W, H = 720, 1280
TMP_DIR = "/tmp/magnum_promos"
os.makedirs(TMP_DIR, exist_ok=True)

ULTIMO_INFO = {"audio_ok": None, "foto_ok": None, "segundos": None}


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
    try:
        return ImageFont.load_default(tamanho)
    except TypeError:
        return ImageFont.load_default()


def _fonte_ajustada(draw, texto: str, tamanho_ini: int, largura_max: int, minimo: int = 24, negrito: bool = True):
    tam = tamanho_ini
    while tam > minimo:
        f = _carregar_fonte(tam, negrito=negrito)
        if draw.textlength(texto, font=f) <= largura_max:
            return f
        tam -= 4
    return _carregar_fonte(minimo, negrito=negrito)


def _url_segura(url: str) -> bool:
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False
        host = p.hostname.lower()
        if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            pass
        return True
    except Exception:
        return False


def _baixar_bytes(url: str, timeout: int = 15, limite: int = 6_000_000, estrito: bool = True) -> bytes:
    if not _url_segura(url):
        raise ValueError("url nao permitida")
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
        dados = resp.read(limite + 1)
    if estrito and len(dados) > limite:
        raise ValueError("arquivo grande demais")
    return dados[:limite]


def _abrir_imagem(dados: bytes):
    im = Image.open(BytesIO(dados))
    im.thumbnail((1000, 1000))
    return im.convert("RGB")


def _obter_imagem_produto(url_produto: str):
    if not url_produto or not str(url_produto).startswith("http"):
        return None
    u_low = url_produto.lower()
    if any(u_low.split("?")[0].endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp")):
        try:
            return _abrir_imagem(_baixar_bytes(url_produto))
        except Exception:
            return None

    try:
        html = _baixar_bytes(url_produto, timeout=15, limite=400_000, estrito=False).decode("utf-8", errors="ignore")
        padroes = [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
        ]
        for padrao in padroes:
            m = re.search(padrao, html, flags=re.IGNORECASE)
            if m:
                img_url = urllib.parse.urljoin(url_produto, m.group(1).strip())
                return _abrir_imagem(_baixar_bytes(img_url))
    except Exception:
        pass
    return None


def _desenhar_header(draw):
    f_header = _carregar_fonte(36, negrito=True)
    f_pub = _carregar_fonte(22, negrito=False)

    h_txt = "Achados MAGNUM"
    hw = draw.textlength(h_txt, font=f_header)
    draw.text(((W - hw) / 2, 45), h_txt, font=f_header, fill=(255, 255, 255))

    p_txt = "#publicidade"
    pw = draw.textlength(p_txt, font=f_pub)
    draw.text(((W - pw) / 2, 90), p_txt, font=f_pub, fill=(161, 161, 170))


def _desenhar_produto_estudio(img, draw, img_prod):
    # Fundo estilizado: Aura de iluminação circular atrás do produto
    draw.ellipse([80, 180, W - 80, 720], fill=(22, 24, 30))
    draw.ellipse([140, 240, W - 140, 660], fill=(30, 32, 42))

    if img_prod is not None:
        foto = img_prod.copy()
        foto.thumbnail((500, 480), Image.Resampling.LANCZOS)
        px = (W - foto.width) // 2
        py = 190 + (500 - foto.height) // 2
        img.paste(foto, (px, py))
    else:
        f_box = _carregar_fonte(48, negrito=True)
        txt = "ACHADO EXCLUSIVO"
        tw = draw.textlength(txt, font=f_box)
        draw.text(((W - tw) / 2, 410), txt, font=f_box, fill=(161, 161, 170))


def _render_cena_1_gancho(caminho_png: str, nome: str, img_prod, beneficio: str = ""):
    img = Image.new("RGB", (W, H), (10, 10, 14))
    draw = ImageDraw.Draw(img)
    _desenhar_header(draw)
    _desenhar_produto_estudio(img, draw, img_prod)

    # Gancho estilo Luke Muse: "PARA DE PAGAR CARO"
    gancho = "PARA DE PAGAR CARO"
    f_gancho = _carregar_fonte(44, negrito=True)
    gw = draw.textlength(gancho, font=f_gancho)
    bx = (W - gw) / 2
    by = 770
    draw.rounded_rectangle([bx - 20, by - 8, bx + gw + 20, by + 56], radius=14, fill=(0, 0, 0))
    draw.text((bx, by), gancho, font=f_gancho, fill=(250, 204, 21))

    # Título do produto centralizado
    f_nome = _fonte_ajustada(draw, nome.upper(), 38, W - 100, minimo=26, negrito=True)
    nw = draw.textlength(nome.upper(), font=f_nome)
    draw.text(((W - nw) / 2, 870), nome.upper(), font=f_nome, fill=(255, 255, 255))

    # Benefício ou chamada de suporte
    sub = (beneficio or "OFERTA SELECIONADA E VERIFICADA").upper()
    f_sub = _fonte_ajustada(draw, sub, 28, W - 120, minimo=20, negrito=False)
    sw = draw.textlength(sub, font=f_sub)
    draw.text(((W - sw) / 2, 930), sub, font=f_sub, fill=(212, 212, 216))

    img.save(caminho_png)


def _render_cena_2_preco(caminho_png: str, nome: str, preco: str, loja: str, desconto: str, img_prod):
    img = Image.new("RGB", (W, H), (10, 10, 14))
    draw = ImageDraw.Draw(img)
    _desenhar_header(draw)
    _desenhar_produto_estudio(img, draw, img_prod)

    y_bloco = 770

    # Tag de desconto em destaque
    if desconto:
        f_desc = _carregar_fonte(32, negrito=True)
        d_txt = f"🔥 {desconto} DE DESCONTO"
        dw = draw.textlength(d_txt, font=f_desc)
        draw.rounded_rectangle([(W - dw) / 2 - 16, y_bloco, (W + dw) / 2 + 16, y_bloco + 48], radius=12, fill=(220, 38, 38))
        draw.text(((W - dw) / 2, y_bloco + 8), d_txt, font=f_desc, fill=(255, 255, 255))
        y_bloco += 75

    # Preço Gigante Amarelo (Foco central do Luke Muse)
    f_preco = _fonte_ajustada(draw, preco, 82, W - 140, minimo=48, negrito=True)
    pw = draw.textlength(preco, font=f_preco)
    draw.text(((W - pw) / 2, y_bloco), preco, font=f_preco, fill=(250, 204, 21))

    # Loja e Selo de Confiança
    loja_txt = f"DISPONÍVEL NA {loja.upper()}"
    f_loja = _carregar_fonte(30, negrito=True)
    lw = draw.textlength(loja_txt, font=f_loja)
    draw.text(((W - lw) / 2, y_bloco + 105), loja_txt, font=f_loja, fill=(244, 244, 245))

    img.save(caminho_png)


def _render_cena_3_cta(caminho_png: str, loja: str):
    img = Image.new("RGB", (W, H), (10, 10, 14))
    draw = ImageDraw.Draw(img)
    _desenhar_header(draw)

    # Logo central da marca
    f_marca = _carregar_fonte(64, negrito=True)
    m_txt = "Achados MAGNUM"
    mw = draw.textlength(m_txt, font=f_marca)
    draw.text(((W - mw) / 2, 380), m_txt, font=f_marca, fill=(250, 204, 21))

    f_submarca = _carregar_fonte(32, negrito=False)
    sm_txt = "AS MELHORES OFERTAS VERIFICADAS"
    smw = draw.textlength(sm_txt, font=f_submarca)
    draw.text(((W - smw) / 2, 460), sm_txt, font=f_submarca, fill=(212, 212, 216))

    # Botão Vermelho de Conversão "LINK NA BIO"
    draw.rounded_rectangle([80, 560, W - 80, 700], radius=32, fill=(220, 38, 38))
    f_btn = _carregar_fonte(56, negrito=True)
    b_txt = "LINK NA BIO 👆"
    bw = draw.textlength(b_txt, font=f_btn)
    draw.text(((W - bw) / 2, 600), b_txt, font=f_btn, fill=(255, 255, 255))

    # Chamada de encerramento
    f_disp = _carregar_fonte(34, negrito=False)
    d_txt = f"Oferta ativa na {loja}"
    dw = draw.textlength(d_txt, font=f_disp)
    draw.text(((W - dw) / 2, 750), d_txt, font=f_disp, fill=(228, 228, 231))

    f_final = _carregar_fonte(38, negrito=True)
    fn_txt = "CORRE ANTES QUE ACABE!"
    fnw = draw.textlength(fn_txt, font=f_final)
    draw.text(((W - fnw) / 2, 820), fn_txt, font=f_final, fill=(250, 204, 21))

    img.save(caminho_png)


async def _sintetizar_edge_tts(texto: str, voz: str, saida_mp3: str):
    import edge_tts

    com = edge_tts.Communicate(texto, voz, rate="+8%")
    await asyncio.wait_for(com.save(saida_mp3), timeout=45)


def _rodar_async(coro_fn, *args):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro_fn(*args))
    erro = []

    def _alvo():
        try:
            asyncio.run(coro_fn(*args))
        except Exception as exc:
            erro.append(exc)

    t = threading.Thread(target=_alvo, daemon=True)
    t.start()
    t.join(60)
    if erro:
        raise erro[0]


def _gerar_audio(roteiro: str, saida_mp3: str, duracao_fallback: float = 12.0):
    vozes = ["pt-BR-AntonioNeural", "pt-BR-FranciscaNeural"]
    for tentativa in range(3):
        voz = vozes[tentativa % len(vozes)]
        try:
            _rodar_async(_sintetizar_edge_tts, roteiro, voz, saida_mp3)
            if os.path.exists(saida_mp3) and os.path.getsize(saida_mp3) > 1024:
                return True
        except Exception:
            time.sleep(1.5)
        try:
            if os.path.exists(saida_mp3):
                os.remove(saida_mp3)
        except Exception:
            pass

    subprocess.run(
        [
            "ffmpeg", "-y", "-nostdin", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
            "-t", str(duracao_fallback), "-q:a", "9", "-acodec", "libmp3lame", saida_mp3,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=60,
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
            timeout=30,
        ).strip()
        return max(8.0, float(out))
    except Exception:
        return 12.0


def gerar_video_propaganda_magnum(
    nome_produto: str,
    preco: str,
    beneficio: str = "",
    url_produto: str = None,
    desconto: str = "",
    loja: str = "Loja Parceira",
    exigir_foto: bool = False,
) -> str:
    t0 = time.time()
    uid = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}"
    png_1 = os.path.join(TMP_DIR, f"cena1_{uid}.png")
    png_2 = os.path.join(TMP_DIR, f"cena2_{uid}.png")
    png_3 = os.path.join(TMP_DIR, f"cena3_{uid}.png")
    mp3_out = os.path.join(TMP_DIR, f"narracao_{uid}.mp3")
    mp4_out = os.path.join(TMP_DIR, f"promo_magnum_{uid}.mp4")
    sucesso = False

    try:
        img_prod = _obter_imagem_produto(url_produto) if url_produto else None
        ULTIMO_INFO["foto_ok"] = img_prod is not None
        if exigir_foto and img_prod is None:
            raise ValueError("sem_foto")

        _render_cena_1_gancho(png_1, nome_produto, img_prod, beneficio)
        _render_cena_2_preco(png_2, nome_produto, preco, loja, desconto, img_prod)
        _render_cena_3_cta(png_3, loja)

        # Roteiro rápido e direto ao ponto no padrão do Luke Muse
        desc_txt = f"com {desconto} de desconto" if desconto else "em super oferta"
        roteiro = (
            f"Para de pagar caro! {nome_produto} {desc_txt}. "
            f"Está saindo por apenas {preco} na {loja}. "
            f"Corre, oferta assim não espera! O link está na bio no canal Achados Magnum."
        )

        ULTIMO_INFO["audio_ok"] = bool(_gerar_audio(roteiro, mp3_out))
        dur_total = _duracao_audio(mp3_out) + 0.6

        # Distribuição de tempo: Gancho (40%), Preço/Oferta (35%), CTA Final (25%)
        dur_c1 = round(dur_total * 0.40, 2)
        dur_c2 = round(dur_total * 0.35, 2)
        dur_c3 = round(max(3.0, dur_total - dur_c1 - dur_c2), 2)

        cmd = [
            "ffmpeg", "-y", "-nostdin",
            "-loop", "1", "-framerate", "24", "-t", str(dur_c1), "-i", png_1,
            "-loop", "1", "-framerate", "24", "-t", str(dur_c2), "-i", png_2,
            "-loop", "1", "-framerate", "24", "-t", str(dur_c3), "-i", png_3,
            "-i", mp3_out,
            "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0,format=yuv420p[v]",
            "-map", "[v]", "-map", "3:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-tune", "stillimage",
            "-crf", "30", "-threads", "1", "-r", "24",
            "-c:a", "aac", "-b:a", "96k", "-af", "apad", "-shortest",
            "-movflags", "+faststart",
            mp4_out,
        ]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=240)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg falhou: " + r.stderr[-400:].decode("utf-8", "ignore"))

        ULTIMO_INFO["segundos"] = round(time.time() - t0, 1)
        sucesso = True
        return mp4_out
    finally:
        for arq in (png_1, png_2, png_3, mp3_out) + (() if sucesso else (mp4_out,)):
            try:
                if os.path.exists(arq):
                    os.remove(arq)
            except Exception:
                pass
