"""
magnum_estoico.py — Editor cinematico gratuito (R$ 0) e distribuidor com APROVACAO
para os videos gravados com o rosto do Dom no canal: Dom Oliver | Estoicismo.
"""

import base64
import html
import json
import os
import re
import subprocess
import tempfile
import textwrap
import threading
import time
import uuid

import requests

try:
    import imageio_ffmpeg
except Exception:
    imageio_ffmpeg = None

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None


OUT_W = 540
OUT_H = 960
OUT_FPS = 24
MAX_TELEGRAM_DOWNLOAD_BYTES = 20 * 1024 * 1024
MAX_DURACAO_S = 180.0

SILENCE_NOISE_DB = os.environ.get("ESTOICO_SILENCE_DB", "-32dB").strip() or "-32dB"
SILENCE_MIN_DUR = 0.60
SPEECH_PAD_S = 0.16

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID", "1602279196").strip()

YT_CLIENT_ID = os.environ.get("YT_CLIENT_ID", "").strip()
YT_CLIENT_SECRET = os.environ.get("YT_CLIENT_SECRET", "").strip()
YT_ESTOICO_REFRESH_TOKEN = os.environ.get("YT_ESTOICO_REFRESH_TOKEN", "").strip()
YT_ESTOICO_PRIVACY = os.environ.get("YT_ESTOICO_PRIVACY", "unlisted").strip().lower()
if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):
    YT_ESTOICO_PRIVACY = "unlisted"

FB_ESTOICO_PAGE_ID = os.environ.get("FB_ESTOICO_PAGE_ID", "").strip()
FB_ESTOICO_PAGE_TOKEN = os.environ.get("FB_ESTOICO_PAGE_TOKEN", "").strip()

TIKTOK_CLIENT_KEY = os.environ.get("TIKTOK_CLIENT_KEY", "").strip()
TIKTOK_CLIENT_SECRET = os.environ.get("TIKTOK_CLIENT_SECRET", "").strip()
TIKTOK_REFRESH_TOKEN = os.environ.get("TIKTOK_REFRESH_TOKEN", "").strip()
TIKTOK_ACCESS_TOKEN = os.environ.get("TIKTOK_ACCESS_TOKEN", "").strip()

ESTOICO_MARCACOES = os.environ.get("ESTOICO_MARCACOES", "").strip()

_ESTOICO_LOCK = threading.Lock()
_PENDENTES_LOCK = threading.Lock()
_PENDENTES = {}
_TTL_PENDENTE_S = 3600 * 6

_FONT_CANDIDATES_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
]

COR_AMBER = (245, 198, 102)
COR_CREME = (252, 248, 236)
COR_PRETO_ALPHA = (12, 10, 8, 200)


def status_estoico_health():
    yt = "yt_ok" if (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ESTOICO_REFRESH_TOKEN) else "yt_off"
    fb = "fb_ok" if (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN) else "fb_off"
    tt = "tt_ok" if (TIKTOK_ACCESS_TOKEN or (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN)) else "tt_off"
    deps = "deps_ok" if (imageio_ffmpeg is not None and Image is not None) else "faltam_deps"
    with _PENDENTES_LOCK:
        pend = len(_PENDENTES)
    return f"Estoico: {deps} | {yt} | {fb} | {tt} | pendentes={pend}"


def _carregar_fonte(tamanho):
    for p in _FONT_CANDIDATES_BOLD:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, tamanho)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=tamanho)
    except TypeError:
        return ImageFont.load_default()


def _limpar_expirados():
    agora = time.time()
    remover = []
    with _PENDENTES_LOCK:
        for jid, info in list(_PENDENTES.items()):
            if agora - info.get("criado_em", agora) > _TTL_PENDENTE_S:
                remover.append(info.get("mp4_path"))
                _PENDENTES.pop(jid, None)
    for path in remover:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass


def _obter_ffmpeg():
    if imageio_ffmpeg is None:
        raise RuntimeError("imageio-ffmpeg nao instalado")
    return imageio_ffmpeg.get_ffmpeg_exe()


def _duracao_video(ffmpeg_exe, video_path):
    proc = subprocess.run(
        [ffmpeg_exe, "-i", video_path],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=20,
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def detectar_silencios(ffmpeg_exe, video_path):
    proc = subprocess.run(
        [
            ffmpeg_exe, "-hide_banner", "-i", video_path,
            "-af", f"silencedetect=noise={SILENCE_NOISE_DB}:d={SILENCE_MIN_DUR}",
            "-f", "null", "-",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=90,
    )
    stderr = proc.stderr or ""
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", stderr)]
    return [(st, ends[i] if i < len(ends) else None) for i, st in enumerate(starts)]


def calcular_segmentos_fala(duracao_total, silencios, pad=SPEECH_PAD_S, min_seg=0.45):
    if duracao_total <= 0:
        return []
    if not silencios:
        return [(0.0, duracao_total)]

    cursor = 0.0
    segs = []
    for st, en in silencios:
        if st - cursor >= min_seg:
            seg_a = max(0.0, cursor - pad) if cursor > 0 else 0.0
            seg_b = min(duracao_total, st + pad)
            if seg_b - seg_a >= min_seg:
                segs.append((round(seg_a, 3), round(seg_b, 3)))
        if en is None:
            cursor = duracao_total
            break
        cursor = max(cursor, en)

    if duracao_total - cursor >= min_seg:
        seg_a = max(0.0, cursor - pad) if cursor > 0 else 0.0
        segs.append((round(seg_a, 3), round(duracao_total, 3)))

    fundidos = []
    for a, b in segs:
        if fundidos and a - fundidos[-1][1] <= 0.28:
            fundidos[-1] = (fundidos[-1][0], max(fundidos[-1][1], b))
        else:
            fundidos.append((a, b))

    if not fundidos or len(fundidos) > 10:
        return [(0.0, duracao_total)]
    if duracao_total - sum(b - a for a, b in fundidos) < 0.8:
        return [(0.0, duracao_total)]
    return fundidos


def _extrair_audio_leve(ffmpeg_exe, video_path, audio_mp3):
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-loglevel", "error", "-i", video_path,
            "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", audio_mp3,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60,
    )


def _parse_tempo_str(val):
    if isinstance(val, (int, float)):
        return max(0.0, float(val))
    s = str(val or "").strip()
    if re.match(r"^\d+(?:\.\d+)?$", s):
        return float(s)
    partes = s.split(":")
    try:
        if len(partes) == 2:
            return int(partes[0]) * 60 + float(partes[1])
        if len(partes) == 3:
            return int(partes[0]) * 3600 + int(partes[1]) * 60 + float(partes[2])
    except ValueError:
        pass
    return 0.0


def transcrever_e_gerar_copy_gemini(audio_mp3, tema_hint=""):
    fallback = {
        "titulo": (tema_hint.strip()[:70] or "Reflexao Estoica do Dia") + " #Shorts",
        "legenda": (
            f"{tema_hint.strip() + chr(10) + chr(10) if tema_hint.strip() else ''}"
            "Controle o que depende de voce. O resto e ruido."
            + (f"\n\n{ESTOICO_MARCACOES}" if ESTOICO_MARCACOES else "")
        ),
        "hashtags": "#estoicismo #filosofia #disciplina #mentalidade #reflexao",
        "segmentos": [],
    }
    if not GEMINI_API_KEY or not os.path.exists(audio_mp3):
        return fallback

    with open(audio_mp3, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode("utf-8")
    if len(audio_b64) > 6_000_000:
        return fallback

    prompt = (
        "Voce e editor do canal Dom Oliver | Estoicismo.\n"
        "Transcreva fielmente a fala em portugues do Brasil em segmentos curtos (3 a 6 palavras por segmento) "
        "com timestamps exatos em segundos (start, end, text).\n"
        "Gere tambem:\n"
        "- titulo: gancho estoico forte (ate 65 caracteres)\n"
        "- legenda: texto reflexivo direto de 2-4 linhas para Reels/TikTok/Facebook/YouTube\n"
        "- hashtags: 5 a 7 hashtags relevantes de estoicismo e autodominio\n"
        f"Dica de tema do autor: {tema_hint or 'nao informado'}"
    )
    schema = {
        "type": "OBJECT",
        "properties": {
            "titulo": {"type": "STRING"},
            "legenda": {"type": "STRING"},
            "hashtags": {"type": "STRING"},
            "segmentos": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "start": {"type": "NUMBER"},
                        "end": {"type": "NUMBER"},
                        "text": {"type": "STRING"},
                    },
                    "required": ["start", "end", "text"],
                },
            },
        },
        "required": ["titulo", "legenda", "hashtags", "segmentos"],
    }

    for modelo in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={GEMINI_API_KEY}"
            payload = {
                "contents": [{"parts": [
                    {"inline_data": {"mime_type": "audio/mp3", "data": audio_b64}},
                    {"text": prompt},
                ]}],
                "generationConfig": {
                    "temperature": 0.2,
                    "response_mime_type": "application/json",
                    "response_schema": schema,
                },
            }
            r = requests.post(url, json=payload, timeout=45)
            if r.status_code != 200:
                continue
            txt = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            dados = json.loads(txt)
            segs = []
            for s in dados.get("segmentos", []):
                a, b = _parse_tempo_str(s.get("start")), _parse_tempo_str(s.get("end"))
                t = re.sub(r"\s+", " ", str(s.get("text") or "")).strip()
                if t and b > a:
                    segs.append({"start": round(a, 2), "end": round(b, 2), "text": t})
            leg = str(dados.get("legenda") or fallback["legenda"]).strip()
            if ESTOICO_MARCACOES and ESTOICO_MARCACOES not in leg:
                leg = f"{leg}\n\n{ESTOICO_MARCACOES}"
            titulo = str(dados.get("titulo") or fallback["titulo"]).strip()[:90]
            if "#Shorts" not in titulo:
                titulo = (titulo[:90].rstrip() + " #Shorts")[:100]
            return {
                "titulo": titulo,
                "legenda": leg,
                "hashtags": str(dados.get("hashtags") or fallback["hashtags"]).strip(),
                "segmentos": segs[:45],
            }
        except Exception:
            continue
    return fallback


def _gerar_png_legenda(texto, out_png, f_leg):
    img = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    linhas = textwrap.wrap(texto.upper(), width=24)[:2]
    if not linhas:
        img.save(out_png)
        return
    lws, lhs = [], []
    for ln in linhas:
        bb = draw.textbbox((0, 0), ln, font=f_leg)
        lws.append(bb[2] - bb[0])
        lhs.append(bb[3] - bb[1])
    pad_x, pad_y, esp = 22, 12, 8
    box_w = max(lws) + pad_x * 2
    box_h = sum(lhs) + esp * (len(linhas) - 1) + pad_y * 2
    x0 = (OUT_W - box_w) // 2
    y0 = 755 - box_h // 2
    draw.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=14, fill=COR_PRETO_ALPHA)
    y_cur = y0 + pad_y
    for ln, lw, lh in zip(linhas, lws, lhs):
        tx = (OUT_W - lw) // 2
        draw.text((tx + 2, y_cur + 2), ln, font=f_leg, fill=(0, 0, 0, 230))
        draw.text((tx, y_cur), ln, font=f_leg, fill=COR_CREME)
        y_cur += lh + esp
    img.save(out_png)


def _gerar_png_assinatura(out_png):
    img = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    f_sig = _carregar_fonte(16)
    txt = "DOM OLIVER  •  ESTOICISMO"
    tw = draw.textlength(txt, font=f_sig)
    x0 = (OUT_W - tw) / 2 - 16
    draw.rounded_rectangle([x0, 26, x0 + tw + 32, 56], radius=12, fill=(14, 11, 7, 165))
    draw.text(((OUT_W - tw) / 2, 32), txt, font=f_sig, fill=COR_AMBER)
    img.save(out_png)


def montar_filtro_cor_estoico():
    return (
        "colorbalance=rs=0.05:gs=0.02:bs=-0.06:rm=0.07:gm=0.03:bm=-0.08:rh=0.05:gh=0.02:bh=-0.05,"
        "eq=contrast=1.07:brightness=0.01:saturation=0.92,"
        "vignette=angle=PI/5"
    )


def _filtro_crop_rosto(zoom=1.0):
    sw = int(round(OUT_W * zoom))
    sh = int(round(OUT_H * zoom))
    sw += sw % 2
    sh += sh % 2
    cx = (sw - OUT_W) // 2
    cy = int((sh - OUT_H) * 0.34)
    return f"scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={OUT_W}:{OUT_H}:{cx}:{cy}"


def editar_video_estoico(input_path, output_path, tema_hint=""):
    if imageio_ffmpeg is None or Image is None:
        raise RuntimeError("imageio-ffmpeg e Pillow sao obrigatorios")
    ffmpeg_exe = _obter_ffmpeg()
    duracao_orig = _duracao_video(ffmpeg_exe, input_path)
    if duracao_orig <= 0.5:
        raise RuntimeError("Nao foi possivel ler a duracao do video")
    duracao_orig = min(duracao_orig, MAX_DURACAO_S)

    silencios = detectar_silencios(ffmpeg_exe, input_path)
    segs = calcular_segmentos_fala(duracao_orig, silencios)

    with tempfile.TemporaryDirectory(prefix="estoico_") as tmpdir:
        base_mp4 = os.path.join(tmpdir, "base_grade.mp4")
        cor_filter = montar_filtro_cor_estoico()

        fc_parts, concat_inputs = [], []
        for i, (a, b) in enumerate(segs):
            zoom = 1.07 if (len(segs) > 1 and i % 2 == 1) else 1.00
            vf_seg = f"{_filtro_crop_rosto(zoom)},fps={OUT_FPS},{cor_filter},setsar=1"
            fc_parts.append(f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,{vf_seg}[v{i}]")
            fc_parts.append(f"[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.04[a{i}]")
            concat_inputs.append(f"[v{i}][a{i}]")
        fc_parts.append(f"{''.join(concat_inputs)}concat=n={len(segs)}:v=1:a=1[vcat][acat]")
        fc_parts.append("[acat]loudnorm=I=-16:TP=-1.5:LRA=11[aout]")

        p1 = subprocess.run([
            ffmpeg_exe, "-y", "-loglevel", "error", "-i", input_path,
            "-filter_complex", ";".join(fc_parts),
            "-map", "[vcat]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-threads", "1",
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
            base_mp4,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
        if p1.returncode != 0:
            raise RuntimeError(f"FFmpeg edicao erro: {(p1.stderr or b'').decode('utf-8', 'ignore')[-350:]}")

        audio_mp3 = os.path.join(tmpdir, "fala.mp3")
        _extrair_audio_leve(ffmpeg_exe, base_mp4, audio_mp3)
        copy_dados = transcrever_e_gerar_copy_gemini(audio_mp3, tema_hint=tema_hint)
        duracao_final = _duracao_video(ffmpeg_exe, base_mp4) or duracao_orig

        sig_png = os.path.join(tmpdir, "sig.png")
        _gerar_png_assinatura(sig_png)
        f_leg = _carregar_fonte(25)

        inputs_ov = ["-i", base_mp4, "-i", sig_png]
        ov_parts = ["[0:v][1:v]overlay=0:0[vo0]"]
        last_tag, idx_inp = "vo0", 2
        for s_idx, seg in enumerate(copy_dados.get("segmentos", [])[:28]):
            st, en = max(0.0, float(seg["start"])), min(duracao_final, float(seg["end"]))
            if en - st < 0.25 or not seg.get("text"):
                continue
            png_path = os.path.join(tmpdir, f"leg_{s_idx}.png")
            _gerar_png_legenda(seg["text"], png_path, f_leg)
            inputs_ov.extend(["-i", png_path])
            next_tag = f"vo{idx_inp - 1}"
            ov_parts.append(f"[{last_tag}][{idx_inp}:v]overlay=0:0:enable='between(t,{st:.2f},{en:.2f})'[{next_tag}]")
            last_tag, idx_inp = next_tag, idx_inp + 1

        p2 = subprocess.run([
            ffmpeg_exe, "-y", "-loglevel", "error", *inputs_ov,
            "-filter_complex", ";".join(ov_parts),
            "-map", f"[{last_tag}]", "-map", "0:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
            "-pix_fmt", "yuv420p", "-threads", "1",
            "-c:a", "copy", "-movflags", "+faststart", output_path,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
        if p2.returncode != 0:
            raise RuntimeError(f"FFmpeg legendas erro: {(p2.stderr or b'').decode('utf-8', 'ignore')[-350:]}")

    return {
        "duracao_orig": duracao_orig,
        "duracao_final": duracao_final,
        "cortes": len(segs),
        "qtd_legendas": idx_inp - 2,
        **copy_dados,
    }


def _publicar_youtube_estoico(mp4_path, titulo, descricao):
    if not (YT_CLIENT_ID and YT_CLIENT_SECRET and YT_ESTOICO_REFRESH_TOKEN):
        return "nao_configurado"
    tok_r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": YT_CLIENT_ID, "client_secret": YT_CLIENT_SECRET,
            "refresh_token": YT_ESTOICO_REFRESH_TOKEN, "grant_type": "refresh_token",
        },
        timeout=20,
    )
    if tok_r.status_code != 200:
        raise RuntimeError(f"YT OAuth HTTP {tok_r.status_code}")
    token = tok_r.json().get("access_token", "")
    fsize = os.path.getsize(mp4_path)
    meta = {
        "snippet": {
            "title": titulo[:100], "description": descricao[:4900],
            "tags": ["Estoicismo", "DomOliver", "Disciplina", "Filosofia", "Shorts"],
            "categoryId": "22", "defaultLanguage": "pt-BR", "defaultAudioLanguage": "pt-BR",
        },
        "status": {"privacyStatus": YT_ESTOICO_PRIVACY, "selfDeclaredMadeForKids": False},
    }
    init_r = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Length": str(fsize),
            "X-Upload-Content-Type": "video/mp4",
        },
        data=json.dumps(meta).encode("utf-8"), timeout=30,
    )
    if init_r.status_code not in (200, 201):
        raise RuntimeError(f"YT init HTTP {init_r.status_code}")
    loc = init_r.headers.get("Location", "")
    with open(mp4_path, "rb") as fp:
        put_r = requests.put(
            loc,
            headers={"Authorization": f"Bearer {token}", "Content-Length": str(fsize), "Content-Type": "video/mp4"},
            data=fp, timeout=180,
        )
    if put_r.status_code not in (200, 201):
        raise RuntimeError(f"YT upload HTTP {put_r.status_code}")
    return f"ok: https://youtube.com/shorts/{put_r.json().get('id', '')}"


def _publicar_facebook_reel(mp4_path, descricao):
    if not (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN):
        return "nao_configurado"
    base = f"https://graph.facebook.com/v21.0/{FB_ESTOICO_PAGE_ID}/video_reels"
    r1 = requests.post(base, data={"upload_phase": "start", "access_token": FB_ESTOICO_PAGE_TOKEN}, timeout=20)
    if r1.status_code != 200:
        raise RuntimeError(f"FB start HTTP {r1.status_code}: {r1.text[:160]}")
    video_id = r1.json().get("video_id", "")
    upload_url = r1.json().get("upload_url", "")
    fsize = os.path.getsize(mp4_path)
    with open(mp4_path, "rb") as fp:
        r2 = requests.post(
            upload_url,
            headers={"Authorization": f"OAuth {FB_ESTOICO_PAGE_TOKEN}", "offset": "0", "file_size": str(fsize)},
            data=fp, timeout=180,
        )
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"FB upload HTTP {r2.status_code}")
    r3 = requests.post(
        base,
        data={
            "upload_phase": "finish", "video_id": video_id, "video_state": "PUBLISHED",
            "description": descricao[:2200], "access_token": FB_ESTOICO_PAGE_TOKEN,
        },
        timeout=30,
    )
    if r3.status_code != 200:
        raise RuntimeError(f"FB finish HTTP {r3.status_code}: {r3.text[:160]}")
    return f"ok (id={video_id})"


def _enviar_tiktok_rascunho(mp4_path):
    token = TIKTOK_ACCESS_TOKEN
    if not token and (TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN):
        rr = requests.post(
            "https://open.tiktokapis.com/v2/oauth/token/",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": TIKTOK_CLIENT_KEY, "client_secret": TIKTOK_CLIENT_SECRET,
                "grant_type": "refresh_token", "refresh_token": TIKTOK_REFRESH_TOKEN,
            },
            timeout=20,
        )
        if rr.status_code == 200:
            token = rr.json().get("access_token", "")
    if not token:
        return "nao_configurado"
    fsize = os.path.getsize(mp4_path)
    init_r = requests.post(
        "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"},
        json={"source_info": {"source": "FILE_UPLOAD", "video_size": fsize, "chunk_size": fsize, "total_chunk_count": 1}},
        timeout=25,
    )
    if init_r.status_code != 200:
        raise RuntimeError(f"TikTok init HTTP {init_r.status_code}: {init_r.text[:160]}")
    upload_url = init_r.json().get("data", {}).get("upload_url", "")
    if not upload_url:
        raise RuntimeError("TikTok init sem upload_url")
    with open(mp4_path, "rb") as fp:
        put_r = requests.put(
            upload_url,
            headers={"Content-Type": "video/mp4", "Content-Length": str(fsize), "Content-Range": f"bytes 0-{fsize - 1}/{fsize}"},
            data=fp, timeout=180,
        )
    if put_r.status_code not in (200, 201, 202):
        raise RuntimeError(f"TikTok upload HTTP {put_r.status_code}")
    return "enviado_para_rascunhos"


def _tg_msg(texto_html, reply_markup=None):
    if not TELEGRAM_TOKEN or not ADMIN_CHAT_ID:
        return
    payload = {"chat_id": ADMIN_CHAT_ID, "text": texto_html, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        requests.post(f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage", json=payload, timeout=15)
    except Exception:
        pass


def processar_video_recebido(file_id, file_size=0, tema_hint=""):
    _limpar_expirados()
    if file_size and file_size > MAX_TELEGRAM_DOWNLOAD_BYTES:
        _tg_msg(
            "⚠️ Esse arquivo passou de <b>20 MB</b> (limite do Telegram para bots baixarem).\n"
            "Reenvie como <b>vídeo comprimido normal no Telegram</b> ou grave em 720p/1080p 30fps."
        )
        return
    if not _ESTOICO_LOCK.acquire(blocking=False):
        _tg_msg("⏳ Já existe uma edição em andamento. Aguarde concluir para enviar o próximo.")
        return

    raw_path = out_path = None
    try:
        _tg_msg("🎬 Recebi seu vídeo! Editando com cuidado (cortes suaves, tom dourado, zoom leve e legendas)...")
        r_info = requests.get(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getFile",
            params={"file_id": file_id}, timeout=20,
        )
        if r_info.status_code != 200 or not r_info.json().get("ok"):
            raise RuntimeError("Falha ao localizar video no Telegram (confira se <= 20 MB)")
        fpath = r_info.json()["result"]["file_path"]

        fd1, raw_path = tempfile.mkstemp(prefix="est_raw_", suffix=".mp4")
        os.close(fd1)
        fd2, out_path = tempfile.mkstemp(prefix="est_edit_", suffix=".mp4")
        os.close(fd2)

        with requests.get(f"https://api.telegram.org/file/bot{TELEGRAM_TOKEN}/{fpath}", stream=True, timeout=90) as r_dl:
            r_dl.raise_for_status()
            with open(raw_path, "wb") as fp:
                for chunk in r_dl.iter_content(chunk_size=131072):
                    if chunk:
                        fp.write(chunk)

        res = editar_video_estoico(raw_path, out_path, tema_hint=tema_hint)
        job_id = uuid.uuid4().hex[:10]
        legenda_final = f"{res['legenda']}\n\n{res['hashtags']}".strip()
        with _PENDENTES_LOCK:
            _PENDENTES[job_id] = {
                "mp4_path": out_path, "titulo": res["titulo"],
                "legenda": legenda_final, "criado_em": time.time(),
            }

        kb = {
            "inline_keyboard": [
                [{"text": "✅ Aprovar e Publicar (YT · FB · TikTok)", "callback_data": f"est_ok:{job_id}"}],
                [{"text": "🗑️ Descartar", "callback_data": f"est_no:{job_id}"}],
            ]
        }
        caption = (
            f"🏛️ <b>Prévia — Dom Oliver | Estoicismo</b>\n"
            f"⏱️ {res['duracao_orig']:.1f}s → <b>{res['duracao_final']:.1f}s</b> ({res['cortes']} blocos · {res['qtd_legendas']} legendas)\n"
            f"🎨 Tom quente dourado + zoom suave seguro pro rosto\n\n"
            f"<b>Título:</b> {html.escape(res['titulo'])}\n"
            f"<b>Legenda:</b> {html.escape(legenda_final[:450])}"
        )
        with open(out_path, "rb") as vf:
            requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendVideo",
                data={"chat_id": ADMIN_CHAT_ID, "caption": caption[:1020], "parse_mode": "HTML", "reply_markup": json.dumps(kb)},
                files={"video": ("estoicismo_editado.mp4", vf, "video/mp4")},
                timeout=120,
            )
        out_path = None
    except Exception as e:
        _tg_msg(f"⚠️ Erro ao editar vídeo de estoicismo:\n<code>{html.escape(str(e)[:320])}</code>")
    finally:
        for p in (raw_path, out_path):
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass
        _ESTOICO_LOCK.release()


def tratar_callback_estoico(callback_id, data):
    if not data.startswith(("est_ok:", "est_no:")):
        return False
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/answerCallbackQuery",
            json={"callback_query_id": callback_id, "text": "Processando..."}, timeout=10,
        )
    except Exception:
        pass

    acao, job_id = data.split(":", 1)
    with _PENDENTES_LOCK:
        info = _PENDENTES.pop(job_id, None)
    if not info or not os.path.exists(info["mp4_path"]):
        _tg_msg("⚠️ Prévia expirada ou já processada. Reenvie o vídeo se precisar.")
        return True

    mp4_path = info["mp4_path"]
    if acao == "est_no":
        try:
            os.remove(mp4_path)
        except Exception:
            pass
        _tg_msg("🗑️ Vídeo descartado. Nada foi publicado.")
        return True

    def _publicar_bg():
        resultados = []
        try:
            for nome, fn in [
                ("YouTube", lambda: _publicar_youtube_estoico(mp4_path, info["titulo"], info["legenda"])),
                ("Facebook", lambda: _publicar_facebook_reel(mp4_path, info["legenda"])),
                ("TikTok", lambda: _enviar_tiktok_rascunho(mp4_path)),
            ]:
                try:
                    resultados.append(f"• <b>{nome}:</b> {html.escape(fn())}")
                except Exception as err:
                    resultados.append(f"• <b>{nome}:</b> erro ({html.escape(str(err)[:140])})")
            _tg_msg(
                "🏛️ <b>Resultado da publicação (Estoicismo):</b>\n"
                + "\n".join(resultados)
                + "\n\n📋 <i>Legenda pronta para repostar em grupos se quiser:</i>\n"
                f"<pre>{html.escape(info['legenda'][:900])}</pre>"
            )
        finally:
            if os.path.exists(mp4_path):
                try:
                    os.remove(mp4_path)
                except Exception:
                    pass

    threading.Thread(target=_publicar_bg, daemon=True).start()
    return True


def disparar_edicao_estoico_bg(file_id, file_size=0, tema_hint=""):
    t = threading.Thread(target=processar_video_recebido, args=(file_id, file_size, tema_hint), daemon=True)
    t.start()
    return t
