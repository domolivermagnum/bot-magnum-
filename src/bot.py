#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot Magnum Launcher — 2026-12-22-v15.0 (cole INTEIRO em src/bot.py no GitHub)
Puxa a base imutavel f8d6d0e (conferida por SHA-256), aplica a v15.0 e sobe o bot.
Zero Colab, zero arquivo extra no Render, zero segredo no codigo.
"""
import hashlib, os, py_compile, re, runpy, subprocess, sys, time, urllib.request

BASE_URL = "https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/f8d6d0e/src/bot.py"
BASE_SHA256 = "b94c0356c206a5723d5b1a8308dbfd9f72a5a7800287e98fcd6d3ee503095983"
OUT_PATH = "/tmp/bot_magnum_v15.py"


def _baixar_base():
    ultimo_erro = None
    for tentativa in range(1, 4):
        try:
            req = urllib.request.Request(BASE_URL, headers={"User-Agent": "MagnumBoot/15.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                raw = r.read()
            digest = hashlib.sha256(raw).hexdigest()
            if digest != BASE_SHA256:
                raise RuntimeError(f"SHA256 divergente: {digest}")
            return raw.decode("utf-8")
        except Exception as exc:
            ultimo_erro = exc
            print(f"[v15.0 boot] tentativa {tentativa}/3 falhou: {exc}", flush=True)
            time.sleep(2 * tentativa)
    raise RuntimeError(f"Falha ao baixar base f8d6d0e: {ultimo_erro}")


def _sub_once(txt, old, new, label):
    cnt = txt.count(old)
    if cnt != 1:
        raise RuntimeError(f"Ancora '{label}': {cnt}x (esperado 1)")
    return txt.replace(old, new, 1)


def _rep_slice(txt, start_marker, end_marker, new_block, label):
    cnt = txt.count(start_marker)
    if cnt != 1:
        raise RuntimeError(f"Inicio '{label}': {cnt}x (esperado 1)")
    a = txt.index(start_marker)
    b = txt.index(end_marker, a)
    return txt[:a] + new_block + txt[b:]


def _construir_v15(src):
    src = _sub_once(src, 'VERSAO = "2026-12-22-v14.9"', 'VERSAO = "2026-12-22-v15.0"', "VERSAO")

    NEW_CFG = '''# Motor de transcricao palavra-por-palavra (Groq Whisper gratis - opcional)
GROQ_API_KEY = _limpar_aspas(os.environ.get("GROQ_API_KEY", ""))
GROQ_WHISPER_MODEL = _limpar_aspas(os.environ.get("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")) or "whisper-large-v3-turbo"

# Facebook Page (Estoicismo - opcional)
FB_ESTOICO_PAGE_ID = _limpar_aspas(os.environ.get("FB_ESTOICO_PAGE_ID", ""))
FB_ESTOICO_PAGE_TOKEN = _limpar_aspas(os.environ.get("FB_ESTOICO_PAGE_TOKEN", ""))

# Instagram Reels (@dom_oliver_7 - opcional, Meta Graph API)
IG_USER_ID = _limpar_aspas(os.environ.get("IG_USER_ID", ""))
IG_ACCESS_TOKEN = _limpar_aspas(os.environ.get("IG_ACCESS_TOKEN", ""))

# TikTok Upload to Inbox (@dom.oliver7 - rascunho sem auditoria - opcional)
TIKTOK_CLIENT_KEY = _limpar_aspas(os.environ.get("TIKTOK_CLIENT_KEY", ""))
TIKTOK_CLIENT_SECRET = _limpar_aspas(os.environ.get("TIKTOK_CLIENT_SECRET", ""))
TIKTOK_REFRESH_TOKEN = _limpar_aspas(os.environ.get("TIKTOK_REFRESH_TOKEN", ""))

# Achados Magnum: vars proprias opcionais + fallback controlado para vitrine principal
ACHADOS_USAR_VITRINE_PRINCIPAL = _limpar_aspas(os.environ.get("ACHADOS_USAR_VITRINE_PRINCIPAL", "true")).lower() not in ("0", "false", "no", "off")
IG_ACHADOS_USER_ID = _limpar_aspas(os.environ.get("IG_ACHADOS_USER_ID", ""))
IG_ACHADOS_ACCESS_TOKEN = _limpar_aspas(os.environ.get("IG_ACHADOS_ACCESS_TOKEN", ""))
FB_ACHADOS_PAGE_ID = _limpar_aspas(os.environ.get("FB_ACHADOS_PAGE_ID", ""))
FB_ACHADOS_PAGE_TOKEN = _limpar_aspas(os.environ.get("FB_ACHADOS_PAGE_TOKEN", ""))
TIKTOK_ACHADOS_CLIENT_KEY = _limpar_aspas(os.environ.get("TIKTOK_ACHADOS_CLIENT_KEY", ""))
TIKTOK_ACHADOS_CLIENT_SECRET = _limpar_aspas(os.environ.get("TIKTOK_ACHADOS_CLIENT_SECRET", ""))
TIKTOK_ACHADOS_REFRESH_TOKEN = _limpar_aspas(os.environ.get("TIKTOK_ACHADOS_REFRESH_TOKEN", ""))

# Mencoes e colaboradores (nunca conectar/marcar contas isoladas!)
CONTAS_ISOLADAS = frozenset({"dom.oliver_7", "adrianomotosdeoli8", "adrianomotosdeoliveira"})
ESTOICO_MENTIONS_RAW = _limpar_aspas(os.environ.get("ESTOICO_MENTIONS", "@dom_oliver_7 @dom.oliver7 @achadosmagnum"))
ACHADOS_MENTIONS_RAW = _limpar_aspas(os.environ.get("ACHADOS_MENTIONS", "@achadosmagnum @dom_oliver_7 @dom.oliver7"))
IG_COLLABORATORS_RAW = _limpar_aspas(os.environ.get("IG_COLLABORATORS", ""))
IG_ACHADOS_COLLABORATORS_RAW = _limpar_aspas(os.environ.get("IG_ACHADOS_COLLABORATORS", ""))


def _normalizar_handle(h):
    return re.sub(r"[^a-zA-Z0-9._]", "", str(h or "").strip().lstrip("@")).lower()


def _eh_conta_isolada(h):
    return _normalizar_handle(h) in CONTAS_ISOLADAS


def _filtrar_mencoes_seguras(raw_txt):
    itens = []
    for tok in re.split(r"[\\s,;]+", str(raw_txt or "")):
        h = _normalizar_handle(tok)
        if not h or h in CONTAS_ISOLADAS:
            continue
        arroba = "@" + h
        if arroba not in itens:
            itens.append(arroba)
    return " ".join(itens[:6])


def _filtrar_collabs_seguros(raw_txt, conta_propria=""):
    propria = _normalizar_handle(conta_propria)
    saida = []
    for tok in re.split(r"[\\s,;]+", str(raw_txt or "")):
        h = _normalizar_handle(tok)
        if not h or h in CONTAS_ISOLADAS or (propria and h == propria):
            continue
        if h not in saida:
            saida.append(h)
    return saida[:3]


ESTOICO_MENTIONS = _filtrar_mencoes_seguras(ESTOICO_MENTIONS_RAW)
ACHADOS_MENTIONS = _filtrar_mencoes_seguras(ACHADOS_MENTIONS_RAW)

'''
    src = _rep_slice(src, "# Facebook Page (Estoicismo - opcional)", "# Regras inegociaveis", NEW_CFG, "CFG")
    src = _sub_once(
        src,
        "        TIKTOK_CLIENT_SECRET,\n        TIKTOK_REFRESH_TOKEN,\n    ):",
        "        GROQ_API_KEY,\n        TIKTOK_CLIENT_SECRET,\n        TIKTOK_REFRESH_TOKEN,\n        IG_ACHADOS_ACCESS_TOKEN,\n        FB_ACHADOS_PAGE_TOKEN,\n        TIKTOK_ACHADOS_CLIENT_SECRET,\n        TIKTOK_ACHADOS_REFRESH_TOKEN,\n    ):",
        "SEGREDOS",
    )

    NEW_STATUS = '''def _status_legenda_motor():
    if GROQ_API_KEY:
        return "groq_whisper_ok"
    if GEMINI_API_KEY:
        return "gemini_verbatim_2pass"
    return "nao_configurado"


def _creds_ig(canal="estoico"):
    if canal == "achados":
        if IG_ACHADOS_USER_ID and IG_ACHADOS_ACCESS_TOKEN:
            return IG_ACHADOS_USER_ID, IG_ACHADOS_ACCESS_TOKEN, "proprio"
        if ACHADOS_USAR_VITRINE_PRINCIPAL and IG_USER_ID and IG_ACCESS_TOKEN:
            return IG_USER_ID, IG_ACCESS_TOKEN, "vitrine"
        return "", "", "nao_configurado"
    return (IG_USER_ID, IG_ACCESS_TOKEN, "proprio") if (IG_USER_ID and IG_ACCESS_TOKEN) else ("", "", "nao_configurado")


def _creds_fb(canal="estoico"):
    if canal == "achados":
        if FB_ACHADOS_PAGE_ID and FB_ACHADOS_PAGE_TOKEN:
            return FB_ACHADOS_PAGE_ID, FB_ACHADOS_PAGE_TOKEN, "proprio"
        if ACHADOS_USAR_VITRINE_PRINCIPAL and FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN:
            return FB_ESTOICO_PAGE_ID, FB_ESTOICO_PAGE_TOKEN, "vitrine"
        return "", "", "nao_configurado"
    return (FB_ESTOICO_PAGE_ID, FB_ESTOICO_PAGE_TOKEN, "proprio") if (FB_ESTOICO_PAGE_ID and FB_ESTOICO_PAGE_TOKEN) else ("", "", "nao_configurado")


def _creds_tiktok(canal="estoico"):
    if canal == "achados":
        if TIKTOK_ACHADOS_CLIENT_KEY and TIKTOK_ACHADOS_CLIENT_SECRET and TIKTOK_ACHADOS_REFRESH_TOKEN:
            return TIKTOK_ACHADOS_CLIENT_KEY, TIKTOK_ACHADOS_CLIENT_SECRET, TIKTOK_ACHADOS_REFRESH_TOKEN, "proprio"
        if ACHADOS_USAR_VITRINE_PRINCIPAL and TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN:
            return TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN, "vitrine"
        return "", "", "", "nao_configurado"
    if TIKTOK_CLIENT_KEY and TIKTOK_CLIENT_SECRET and TIKTOK_REFRESH_TOKEN:
        return TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, TIKTOK_REFRESH_TOKEN, "proprio"
    return "", "", "", "nao_configurado"


def _status_ig(canal="estoico"):
    uid, tok, modo = _creds_ig(canal)
    return (f"ok({modo})" if canal == "achados" else "ok") if (uid and tok) else "nao_configurado"


def _status_fb(canal="estoico"):
    pid, tok, modo = _creds_fb(canal)
    return (f"ok({modo})" if canal == "achados" else "ok") if (pid and tok) else "nao_configurado"


def _status_fb_estoico():
    return _status_fb("estoico")


def _status_tiktok(canal="estoico"):
    ck, cs, rt, modo = _creds_tiktok(canal)
    return (f"ok(inbox:{modo})" if canal == "achados" else "ok(inbox)") if (ck and cs and rt) else "nao_configurado"


'''
    src = _rep_slice(src, "def _status_ig():", "def inicializar_status_proxies():", NEW_STATUS, "STATUS")

    NEW_BT = '''def montar_botoes_achados_revisao(job_id):
    linhas = []
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])
    linhas.append([
        {"text": "✅ Aprovar Vídeo", "callback_data": f"ach_apr:{job_id}"},
        {"text": "🔄 Gerar Outro", "callback_data": f"ach_regen:{job_id}"},
    ])
    linhas.append([{"text": "🗑️ Descartar", "callback_data": f"ach_del:{job_id}"}])
    return {"inline_keyboard": linhas}


def montar_botoes_achados_publicar(job_id, legenda_copia):
    copy_str = (legenda_copia or "Achados Magnum #publicidade #ofertas #shorts")[:250].strip()
    linhas = [
        [{"text": "🚀 Publicar em TODAS (YT · IG · FB · TT)", "callback_data": f"ach_all:{job_id}"}],
        [
            {"text": "▶️ YouTube", "callback_data": f"ach_yt:{job_id}"},
            {"text": "📸 Instagram", "callback_data": f"ach_ig:{job_id}"},
        ],
        [
            {"text": "📘 Facebook", "callback_data": f"ach_fb:{job_id}"},
            {"text": "🎵 TikTok (Inbox)", "callback_data": f"ach_tt:{job_id}"},
        ],
    ]
    linha_util = [{"text": "📋 Copiar", "copy_text": {"text": copy_str}}]
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linha_util.append({"text": "⬇️ Baixar", "url": dl_url})
    linhas.append(linha_util)
    linhas.append([
        {"text": "↩️ Revisão", "callback_data": f"ach_rev:{job_id}"},
        {"text": "🗑️ Descartar", "callback_data": f"ach_del:{job_id}"},
    ])
    return {"inline_keyboard": linhas}


def montar_botoes_estoico(job_id, legenda_copia, aprovado=False):'''
    src = _sub_once(src, "def montar_botoes_estoico(job_id, legenda_copia, aprovado=False):", NEW_BT, "BT_ACH")
    src = _sub_once(src, "    for s, e, t in brutos[:60]:", "    for s, e, t in brutos[:240]:", "CAP240")

    NEW_LEG = '''def _agrupar_palavras_karaoke(palavras, max_palavras=3, max_chars=26, max_dur_bloco=2.2):
    limpas = []
    for p in (palavras or []):
        try:
            s = float(p.get("s", p.get("start", 0.0)))
            e = float(p.get("e", p.get("end", 0.0)))
        except Exception:
            continue
        w = re.sub(r"\\s+", " ", str(p.get("w", p.get("word", "")) or "")).strip()
        if not w or e <= s:
            continue
        limpas.append((max(0.0, s), max(s + 0.06, e), w))
    if not limpas:
        return []
    grupos, atual = [], []
    for item in limpas:
        if atual:
            txt_novo = " ".join(x[2] for x in atual + [item])
            if (len(atual) >= max_palavras or len(txt_novo) > max_chars
                    or (item[0] - atual[-1][1]) > 0.45
                    or (item[1] - atual[0][0]) > max_dur_bloco
                    or atual[-1][2][-1:] in ".!?"):
                grupos.append(atual)
                atual = []
        atual.append(item)
    if atual:
        grupos.append(atual)
    evs = []
    for grp in grupos:
        chunk_txt = " ".join(x[2] for x in grp)
        for idx, (ws, we, _) in enumerate(grp):
            evs_t = round(ws, 2)
            eve_t = round(grp[idx + 1][0] - 0.01 if idx + 1 < len(grp) and grp[idx + 1][0] > ws + 0.08 else we, 2)
            if eve_t <= evs_t + 0.04:
                eve_t = round(evs_t + 0.14, 2)
            evs.append((evs_t, eve_t, {"chunk": chunk_txt, "active_idx": idx}))
    return evs[:240]


def _transcrever_groq_whisper_palavras(mp3_path):
    if not GROQ_API_KEY:
        return [], "GROQ_API_KEY_ausente"
    try:
        with open(mp3_path, "rb") as f:
            r = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                data={"model": GROQ_WHISPER_MODEL, "language": "pt", "response_format": "verbose_json", "timestamp_granularities[]": "word"},
                files={"file": ("audio.mp3", f, "audio/mpeg")},
                timeout=70,
            )
        if r.status_code != 200:
            return [], f"groq_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
        data = r.json()
        return data.get("words") or [], re.sub(r"\\s+", " ", str(data.get("text") or "")).strip()
    except Exception as exc:
        return [], f"groq_exc:{_mascarar_segredo(exc)[:60]}"


def _gerar_meta_por_transcricao(transcricao_txt):
    meta = {"titulo": "", "descricao": "", "hashtags": ["shorts", "estoicismo", "disciplina", "domoliver"]}
    if not GEMINI_API_KEY or not transcricao_txt:
        return meta
    prompt = (
        "Com base nesta fala exata em Portugues-BR, responda APENAS JSON valido:\\n"
        '{"titulo":"gancho max 42 chars","descricao":"2 linhas fortes","hashtags":["estoicismo","disciplina"]}\\n\\n'
        f"FALA: {transcricao_txt[:2000]}"
    )
    resp, _ = _chamar_gemini_com_diag(prompt, max_tokens=700, temperature=0.2, timeout=35, response_json=True,
                                      modelos_override=["gemini-2.5-flash", "gemini-4-hydrogen", "gemini-3.5-flash-lite"], retries_transiente=1)
    if resp:
        try:
            m = re.search(r"\\{.*\\}", resp, re.DOTALL)
            p = json.loads(m.group(0) if m else resp.strip())
            meta["titulo"] = re.sub(r"\\s+", " ", str(p.get("titulo") or "")).strip()[:85]
            meta["descricao"] = re.sub(r"\\s+", " ", str(p.get("descricao") or "")).strip()[:400]
            meta["hashtags"] = _limpar_hashtags(p.get("hashtags") or [])
        except Exception:
            pass
    return meta


def _gerar_legendas_e_meta_gemini(caminho_video_cortado, prefixo_tmp, dur_corte=0.0):
    meta_padrao = {"titulo": "", "descricao": "", "hashtags": [], "diag_legenda": ""}
    if not (GROQ_API_KEY or GEMINI_API_KEY):
        meta_padrao["diag_legenda"] = "sem_motor_legenda"
        return [], meta_padrao
    if not _tem_stream_audio(caminho_video_cortado):
        meta_padrao["diag_legenda"] = "video_sem_audio"
        return [], meta_padrao
    if dur_corte <= 0:
        dur_corte = _inspecionar_midia(caminho_video_cortado).get("dur", 0.0)
    mp3_leve = f"{prefixo_tmp}_aud.mp3"
    try:
        subprocess.run([_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", caminho_video_cortado,
                        "-vn", "-ac", "1", "-ar", "16000", "-b:a", "24k", mp3_leve], check=True, timeout=60)
        if not os.path.exists(mp3_leve) or os.path.getsize(mp3_leve) < 500:
            meta_padrao["diag_legenda"] = "audio_vazio"
            return [], meta_padrao
        if os.path.getsize(mp3_leve) > 4 * 1024 * 1024:
            meta_padrao["diag_legenda"] = "audio_maior_4mb"
            return [], meta_padrao
        if GROQ_API_KEY:
            words, txt_g = _transcrever_groq_whisper_palavras(mp3_leve)
            if words:
                evs = _agrupar_palavras_karaoke(words)
                if evs:
                    meta = _gerar_meta_por_transcricao(txt_g)
                    meta["diag_legenda"] = f"groq_whisper_ok({len(words)}w)"
                    return evs, meta
        if not GEMINI_API_KEY:
            meta_padrao["diag_legenda"] = "groq_falhou_sem_gemini"
            return [], meta_padrao
        dur_txt = f"{dur_corte:.2f}" if dur_corte > 0 else "exata"
        txt_v, diag_v1 = _chamar_gemini_com_diag(
            "Transcreva 100% LITERALMENTE (verbatim) TUDO o que e falado neste audio em Portugues-BR. "
            "PROIBIDO resumir, pular frases ou omitir QUALQUER palavra (mantenha 'tambem', 'realmente', 'boa tarde', repeticoes). "
            "Responda APENAS o texto corrido exato.",
            max_tokens=1800, temperature=0.0, inline_audio_path=mp3_leve, timeout=70,
            response_json=False, modelos_override=["gemini-4-hydrogen", "gemini-2.5-flash"], retries_transiente=2,
        )
        txt_v = re.sub(r"\\s+", " ", str(txt_v or "")).strip()
        if not txt_v:
            meta_padrao["diag_legenda"] = f"gemini_v1_vazio:{diag_v1}"
            return [], meta_padrao
        resp_v2, diag_v2 = _chamar_gemini_com_diag(
            f"Este audio tem duracao EXATA de {dur_txt}s. Alinhe CADA palavra da TRANSCRICAO LITERAL abaixo ao tempo REAL (0.0 ate {dur_txt}). "
            "PROIBIDO omitir ou alterar palavras. Responda APENAS JSON: "
            '{"palavras":[{"s":0.00,"e":0.35,"w":"Ate"}]}\\n\\nTRANSCRICAO:\\n' + txt_v,
            max_tokens=6500, temperature=0.0, inline_audio_path=mp3_leve, timeout=90,
            response_json=True, modelos_override=["gemini-4-hydrogen", "gemini-2.5-flash"], retries_transiente=2,
        )
        if resp_v2:
            try:
                m_o = re.search(r"\\{.*\\}", resp_v2, re.DOTALL)
                pal_r = (json.loads(m_o.group(0) if m_o else resp_v2.strip())).get("palavras") or []
                evs = _agrupar_palavras_karaoke(pal_r)
                if evs:
                    meta = _gerar_meta_por_transcricao(txt_v)
                    meta["diag_legenda"] = f"gemini_verbatim_ok({len(pal_r)}w)"
                    return evs, meta
            except Exception:
                pass
        toks = txt_v.split()
        if toks and dur_corte > 0.5:
            passo = (dur_corte - 0.1) / max(len(toks), 1)
            evs = _agrupar_palavras_karaoke([{"s": i * passo, "e": (i + 1) * passo, "w": tok} for i, tok in enumerate(toks)])
            meta = _gerar_meta_por_transcricao(txt_v)
            meta["diag_legenda"] = f"gemini_verbatim_dist({len(toks)}w:{diag_v2})"
            return evs, meta
        meta_padrao["diag_legenda"] = f"gemini_v2_falhou:{diag_v2}"
        return [], meta_padrao
    except Exception as exc:
        registrar_ultimo_erro(f"Legenda v15: {str(exc)[:90]}")
        meta_padrao["diag_legenda"] = f"exc:{str(exc)[:50]}"
        return [], meta_padrao
    finally:
        if os.path.exists(mp3_leve):
            try: os.remove(mp3_leve)
            except Exception: pass


'''
    src = _rep_slice(src, "def _gerar_legendas_e_meta_gemini(", "def _criar_png_topo_estudio(", NEW_LEG, "LEG")

    NEW_MARCAS = '''def _criar_png_marca_fixa_topo(caminho_png, largura=720, altura=92):
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([largura // 2 - 48, 34, largura // 2 + 48, 38], fill=pr["accent"])
    f_marca = _carregar_fonte(21)
    d.text((largura // 2, 60), "DOM OLIVER  |  ESTOICISMO", fill=pr["brand_txt"],
           font=f_marca, anchor="mm", stroke_width=2, stroke_fill=(0, 0, 0, 190))
    im.save(caminho_png)


def _criar_png_marca_inicio(caminho_png, titulo_gancho="", largura=720, altura=126):
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tit = re.sub(r"\\s+", " ", str(titulo_gancho or "")).strip()
    if tit and len(tit) >= 4 and not any(tit.lower().startswith(g) for g in ("reflexão estoica", "reflexao estoica", "dom oliver")):
        f_g = _carregar_fonte(28)
        lns = _quebrar_linhas(d, tit[:46].upper(), f_g, largura - 110)
        if len(lns) > 2:
            f_g = _carregar_fonte(23)
            lns = _quebrar_linhas(d, tit[:46].upper(), f_g, largura - 110)[:2]
        lh, y0 = len(lns) * 34 + 20, 10
        d.rounded_rectangle([54, y0, largura - 54, y0 + lh], radius=12, fill=(10, 10, 12, 182))
        d.rounded_rectangle([54, y0 + 6, 59, y0 + lh - 6], radius=2, fill=pr["accent"])
        for k, ln in enumerate(lns):
            d.text((largura // 2, y0 + 27 + k * 34), ln, fill=pr["hl"], font=f_g, anchor="mm")
    im.save(caminho_png)


def _criar_png_marca_fim(caminho_png, largura=720, altura=76):
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([140, 8, largura - 140, 68], radius=12, fill=(10, 10, 12, 198))
    d.rounded_rectangle([140, 14, 146, 62], radius=3, fill=pr["accent"])
    d.text((largura // 2, 38), f"SIGA  {INSTAGRAM_VITRINE}", fill=pr["hl"], font=_carregar_fonte(24), anchor="mm")
    im.save(caminho_png)


'''
    src = _rep_slice(src, "def _criar_png_marca_inicio(", "def _auto_ajustar_fonte_legenda(", NEW_MARCAS, "MARCAS")

    NEW_LEG_DRAW = '''def _criar_png_legenda_estudio(texto, caminho_png, largura=720, altura_faixa=210):
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura_faixa), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    active_idx = texto.get("active_idx") if isinstance(texto, dict) else None
    raw_t = texto.get("chunk") if isinstance(texto, dict) else texto
    txt_up = re.sub(r"\\s+", " ", str(raw_t or "")).strip().upper()
    if not txt_up:
        im.save(caminho_png); return
    fonte, linhas, tam_f = _auto_ajustar_fonte_legenda(d, txt_up, largura - 136)
    if not linhas:
        im.save(caminho_png); return
    passo_y = int(tam_f * 1.32)
    todas = [re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w) for ln in linhas for w in ln.split()]
    palavra_dest = max((w for w in todas if len(w) >= 4), key=len, default="")
    altura_caixa = min(altura_faixa - 8, len(linhas) * passo_y + 32)
    y0, x0, x1 = max(4, (altura_faixa - altura_caixa) // 2), 42, largura - 42
    d.rounded_rectangle([x0, y0, x1, y0 + altura_caixa], radius=14, fill=(10, 10, 12, 208))
    d.rounded_rectangle([x0, y0 + 8, x0 + 6, y0 + altura_caixa - 8], radius=3, fill=pr["accent"])
    y, wc = y0 + 16 + passo_y // 2, 0
    for ln in linhas:
        pals = ln.split()
        esp = max(6, d.textbbox((0, 0), " ", font=fonte)[2])
        lws = [d.textbbox((0, 0), w, font=fonte)[2] for w in pals]
        cx = max(x0 + 18, (largura - (sum(lws) + esp * max(len(pals) - 1, 0))) // 2)
        for w, lw in zip(pals, lws):
            eh_dest = (wc == active_idx) if active_idx is not None else bool(palavra_dest and re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w) == palavra_dest)
            d.text((cx, y), w, fill=pr["hl"] if eh_dest else (250, 250, 248, 255), font=fonte, anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0, 220))
            cx += lw + esp; wc += 1
        y += passo_y
    im.save(caminho_png)


'''
    src = _rep_slice(src, "def _criar_png_legenda_estudio(", "def _queimar_legendas_em_lotes(", NEW_LEG_DRAW, "LEG_DRAW")

    NEW_OV = '''            # Topo CONTINUO (0:00 -> fim) + gancho (0 -> 3.5s) + CTA final (ultimos 3s)
            if eh_primeiro:
                p_fixa = f"{prefixo_tmp}_marca_fixa.png"
                _criar_png_marca_fixa_topo(p_fixa); lote_pngs.append(p_fixa); inputs.extend(["-i", p_fixa])
                nxt = f"[ov{in_idx}]"; ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:0:format=yuv420{nxt}"); last = nxt; in_idx += 1
                p_ini = f"{prefixo_tmp}_marca_ini.png"
                _criar_png_marca_inicio(p_ini, titulo_gancho=titulo_gancho); lote_pngs.append(p_ini); inputs.extend(["-i", p_ini])
                nxt = f"[ov{in_idx}]"; ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:90:format=yuv420:enable='between(t,0,3.5)'{nxt}"); last = nxt; in_idx += 1
            if eh_ultimo and dur_total >= 4.0:
                p_fim = f"{prefixo_tmp}_marca_fim.png"
                _criar_png_marca_fim(p_fim); lote_pngs.append(p_fim); inputs.extend(["-i", p_fim])
                nxt = f"[ov{in_idx}]"; ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:92:format=yuv420:enable='gte(t,{max(0.0, dur_total - 3.0):.2f})'{nxt}"); last = nxt; in_idx += 1

            '''
    src = _rep_slice(src, "            # Assinatura 'DOM OLIVER | ESTOICISMO'", "            # Barra fina de progresso no rodape", NEW_OV, "OV")

    NEW_UP = '''def upload_instagram_reel(caminho_mp4, legenda, canal="estoico"):
    uid, tok, modo = _creds_ig(canal)
    if not (uid and tok):
        return None, "nao_configurado(IG_USER_ID/IG_ACCESS_TOKEN)"
    c_raw = IG_ACHADOS_COLLABORATORS_RAW if canal == "achados" else IG_COLLABORATORS_RAW
    collabs = _filtrar_collabs_seguros(c_raw, conta_propria=INSTAGRAM_VITRINE if (modo == "vitrine" or canal == "estoico") else "")
    tok_midia, media_url = _registrar_midia_temporaria(caminho_mp4, ttl_seg=900)
    try:
        payload = {"media_type": "REELS", "video_url": media_url, "caption": legenda[:2100], "share_to_feed": "true", "access_token": tok}
        if collabs:
            payload["collaborators"] = json.dumps(collabs)
        cr = requests.post(f"https://graph.facebook.com/v21.0/{uid}/media", data=payload, timeout=35)
        if cr.status_code not in (200, 201) and collabs and "collaborator" in cr.text.lower():
            payload.pop("collaborators", None); collabs = []
            cr = requests.post(f"https://graph.facebook.com/v21.0/{uid}/media", data=payload, timeout=35)
        if cr.status_code not in (200, 201):
            return None, f"ig_init_http_{cr.status_code}:{_resumir_erro_api(cr.text, 60)}"
        cid = cr.json().get("id")
        if not cid:
            return None, "ig_sem_creation_id"
        pronto = False
        for _ in range(16):
            time.sleep(8)
            st = requests.get(f"https://graph.facebook.com/v21.0/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=20)
            if st.status_code == 200:
                code = str(st.json().get("status_code", "")).upper()
                if code == "FINISHED": pronto = True; break
                if code in ("ERROR", "EXPIRED"): return None, f"ig_status_{code}"
        if not pronto:
            return None, "ig_timeout_processamento"
        pub = requests.post(f"https://graph.facebook.com/v21.0/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=30)
        if pub.status_code in (200, 201):
            mid = pub.json().get("id", "")
            suf = f",collab={len(collabs)}" if collabs else ""
            return f"ig_reel_ok({mid}{suf})" if mid else "ig_reel_ok", "ok"
        return None, f"ig_pub_http_{pub.status_code}:{_resumir_erro_api(pub.text, 60)}"
    except Exception as exc:
        return None, f"ig_exc:{_mascarar_segredo(exc)[:70]}"
    finally:
        _remover_midia_temporaria(tok_midia)


def upload_facebook_page_video(caminho_mp4, descricao, canal="estoico"):
    pid, tok, _ = _creds_fb(canal)
    if not (pid and tok):
        return None, "nao_configurado(FB_PAGE_ID/TOKEN)"
    try:
        with open(caminho_mp4, "rb") as f:
            r = requests.post(f"https://graph-video.facebook.com/v21.0/{pid}/videos",
                              data={"description": descricao[:2000], "access_token": tok},
                              files={"source": (os.path.basename(caminho_mp4), f, "video/mp4")}, timeout=180)
        if r.status_code in (200, 201):
            vid = r.json().get("id", "")
            return f"fb_ok({vid})" if vid else "fb_ok", "ok"
        return None, f"fb_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
    except Exception as exc:
        return None, f"fb_exc:{_mascarar_segredo(exc)[:70]}"


def _tiktok_obter_access_token(canal="estoico"):
    ck, cs, rt, _ = _creds_tiktok(canal)
    if not (ck and cs and rt):
        return None, "nao_configurado(TIKTOK_CLIENT_KEY/SECRET/REFRESH_TOKEN)"
    try:
        r = requests.post("https://open.tiktokapis.com/v2/oauth/token/",
                          headers={"Content-Type": "application/x-www-form-urlencoded"},
                          data={"client_key": ck, "client_secret": cs, "grant_type": "refresh_token", "refresh_token": rt}, timeout=25)
        if r.status_code == 200 and r.json().get("access_token"):
            return r.json()["access_token"], "ok"
        return None, f"tt_tok_http_{r.status_code}:{_resumir_erro_api(r.text, 60)}"
    except Exception as exc:
        return None, f"tt_tok_exc:{_mascarar_segredo(exc)[:60]}"


def upload_tiktok_inbox(caminho_mp4, canal="estoico"):
    tok, mot = _tiktok_obter_access_token(canal=canal)'''
    src = _rep_slice(src, "def upload_instagram_reel(", "    if not tok:\n        return None, mot\n    tam = os.path.getsize(caminho_mp4)", NEW_UP + "\n", "UPLOADS")

    NEW_ACH = '''def _checar_qualidade_mp4_achados(caminho_mp4):
    if not caminho_mp4 or not os.path.exists(caminho_mp4): return False, "arquivo_ausente"
    tam = os.path.getsize(caminho_mp4)
    if tam < 200 * 1024: return False, f"arquivo_pequeno({tam // 1024}KB)"
    dur = float(_inspecionar_midia(caminho_mp4).get("dur") or 0.0)
    if dur < 5.0 or dur > 90.0: return False, f"duracao_invalida({dur:.1f}s)"
    if not _tem_stream_audio(caminho_mp4): return False, "sem_audio"
    try:
        fr = subprocess.run([_FFMPEG_EXE, "-v", "error", "-ss", f"{max(1.0, dur * 0.5):.2f}", "-i", caminho_mp4,
                             "-vframes", "1", "-vf", "scale=32:56,format=gray", "-f", "rawvideo", "-"],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        if fr.returncode == 0 and fr.stdout and (sum(fr.stdout) / len(fr.stdout)) < 8:
            return False, f"tela_escura(luma={sum(fr.stdout) / len(fr.stdout):.0f})"
    except Exception:
        pass
    return True, f"ok({dur:.1f}s,{tam / (1024 * 1024):.1f}MB)"


def _montar_desc_achados(job):
    tit = job.get("titulo") or "Oferta Achados Magnum"
    base = (job.get("descricao_ia") or "").strip()
    extra = (["#publicidade"] if "#publicidade" not in base.lower() else []) + ([ACHADOS_MENTIONS] if ACHADOS_MENTIONS else [])
    return "\\n\\n".join(p for p in [tit, base, " ".join(extra)] if p).strip()


def _mostrar_painel_publicacao_achados(job_id, job):
    desc = _montar_desc_achados(job)
    msg = (
        f"✅ <b>Aprovado para publicação — Achados Magnum</b>\\n"
        f"📌 Título: <b>{_esc(job.get('titulo') or 'Short Achados Magnum')}</b>\\n"
        f"📝 Prévia:\\n<code>{_esc(desc[:340])}</code>\\n\\n"
        f"• YT (Achados): <code>{_esc(_status_yt('achados'))}</code> | IG: <code>{_esc(_status_ig('achados'))}</code>\\n"
        f"• FB: <code>{_esc(_status_fb('achados'))}</code> | TikTok: <code>{_esc(_status_tiktok('achados'))}</code>\\n\\n"
        "<i>Escolha 1 rede ou toque em Publicar em TODAS.</i>"
    )
    enviar_mensagem_privada(msg, reply_markup=montar_botoes_achados_publicar(job_id, desc))


def executar_short_achados(oferta, manual=False):
    if not VIDEO_LOCK.acquire(blocking=False):
        if manual: enviar_mensagem_privada("⏳ Vídeo sendo renderizado agora. Aguarde ~45s.")
        return False
    job_id, caminho_mp4 = f"ach{int(time.time())}", None
    try:
        roteiro = gerar_roteiro_short_achados(oferta)
        caminho_mp4, status_r = renderizar_short_achados(oferta, roteiro, f"/tmp/magnum_short_{job_id}")
        if not caminho_mp4:
            with STATE_LOCK: ESTADO["ultimo_short"] = f"{agora_brt().strftime('%d/%m %H:%M')} (erro: {status_r[:40]})"
            enviar_mensagem_privada(f"⚠️ Falha no Short Achados: <code>{_esc(status_r)}</code>"); return False
        qa_ok, qa_msg = _checar_qualidade_mp4_achados(caminho_mp4)
        jobs = _limpar_jobs_expirados(_ler_json(ARQ_ESTOICO_JOBS, {}))
        jobs[job_id] = {"canal": "achados", "path": caminho_mp4, "preview_path": "", "titulo": roteiro["titulo_yt"],
                        "descricao_ia": roteiro["desc_yt"], "hashtags": ["publicidade", "achadosmagnum", "ofertas", "shorts"],
                        "oferta": oferta, "qa_ok": qa_ok, "qa_msg": qa_msg, "aprovado": False, "ts": time.time(), "publicados": {}}
        _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        with STATE_LOCK: ESTADO["ultimo_short"] = f"{agora_brt().strftime('%d/%m %H:%M')} (revisao:{qa_msg})"
        selo = "✅ Checagem OK" if qa_ok else f"⚠️ Alerta: {qa_msg} — recomendo Gerar Outro"
        cap = (f"🎬 <b>Revisão — Short Achados Magnum</b>\\n📦 {_esc(oferta['titulo'][:80])}\\n"
               f"💰 <b>{_esc(formatar_brl(oferta['preco']))}</b> ({_esc(oferta['loja'])})\\n"
               f"🧪 <code>{_esc(selo)}</code>\\nℹ️ <i>{_esc(AVISO_CONAR)}</i>\\n"
               "<i>Assista/baixe · Se bugou, Gerar Outro · Se OK, Aprovar Vídeo. (Salvo 6h.)</i>")
        bts = montar_botoes_achados_revisao(job_id)
        if not enviar_video_telegram(ADMIN_CHAT_ID, caminho_mp4, caption=cap, reply_markup=bts).get("ok"):
            enviar_mensagem_privada(cap, reply_markup=bts)
        return True
    except Exception as exc:
        registrar_ultimo_erro(f"Short Achados: {_mascarar_segredo(exc)[:100]}")
        if caminho_mp4 and os.path.exists(caminho_mp4): _remover_arquivo_silencioso(caminho_mp4)
        return False
    finally:
        VIDEO_LOCK.release()


'''
    src = _rep_slice(src, "def executar_short_achados(", "def _baixar_arquivo_telegram(", NEW_ACH, "ACHADOS")

    src = _sub_once(
        src,
        '    corpo = desc_ia or cap or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."\n    return f"{titulo}\\n\\n{corpo}\\n\\n{tags_txt}".strip()',
        '    corpo = desc_ia or cap or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."\n    rodape = f"{tags_txt} {ESTOICO_MENTIONS}".strip() if ESTOICO_MENTIONS else tags_txt\n    return f"{titulo}\\n\\n{corpo}\\n\\n{rodape}".strip()',
        "MENTIONS_EST",
    )

    NEW_CB = '''    if acao == "ach_del":
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
        job = jobs.pop(job_id, None); _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        _limpar_arquivos_job_estoico(job, manter_final=False)
        enviar_mensagem_privada("🗑️ Short de propaganda descartado."); return
    if acao == "ach_regen":
        enviar_mensagem_privada("🔄 Gerando outro Short Achados Magnum (30–60s)...")
        def _bg_r():
            nova = escolher_melhor_oferta_ciclo()
            executar_short_achados(nova, manual=True) if nova else enviar_mensagem_privada("⚠️ Sem outra oferta agora. Use <code>/short [termo]</code>.")
        threading.Thread(target=_bg_r, daemon=True).start(); return
    if acao in ("ach_apr", "ach_rev", "ach_all", "ach_yt", "ach_ig", "ach_fb", "ach_tt"):
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {}); job = jobs.get(job_id)
        if not job or not os.path.exists(job.get("path", "")):
            enviar_mensagem_privada("⚠️ Short expirado. Gere outro com <code>/testeshort</code>."); return
        if acao == "ach_rev":
            job["aprovado"] = False; jobs[job_id] = job; _salvar_json(ARQ_ESTOICO_JOBS, jobs)
            enviar_mensagem_privada("↩️ Revisão — Achados Magnum.", reply_markup=montar_botoes_achados_revisao(job_id)); return
        if acao == "ach_apr":
            job["aprovado"] = True; jobs[job_id] = job; _salvar_json(ARQ_ESTOICO_JOBS, jobs)
            _mostrar_painel_publicacao_achados(job_id, job); return
        if not job.get("aprovado"):
            enviar_mensagem_privada("⏸️ Primeiro toque em <b>✅ Aprovar Vídeo</b>.", reply_markup=montar_botoes_achados_revisao(job_id)); return
        caminho_a, titulo_a, desc_a = job["path"], job.get("titulo") or "Oferta Achados Magnum", _montar_desc_achados(job)
        alvos_a = {"ach_all": ["yt", "ig", "fb", "tt"], "ach_yt": ["yt"], "ach_ig": ["ig"], "ach_fb": ["fb"], "ach_tt": ["tt"]}[acao]
        nomes_a = {"yt": "YouTube (Achados)", "ig": "Instagram (Achados)", "fb": "Facebook (Achados)", "tt": "TikTok Inbox (Achados)"}
        enviar_mensagem_privada("🚀 Publicando propaganda em: <b>" + ", ".join(nomes_a[a] for a in alvos_a) + "</b>...")
        res_a, pub_a = [], (job.get("publicados") or {})
        for r in alvos_a:
            if r == "yt": ok, inf = upload_youtube_short(caminho_a, titulo_a, desc_a, ["achadosmagnum", "ofertas", "publicidade", "shorts"], canal="achados")
            elif r == "ig": ok, inf = upload_instagram_reel(caminho_a, desc_a, canal="achados")
            elif r == "fb": ok, inf = upload_facebook_page_video(caminho_a, desc_a, canal="achados")
            else: ok, inf = upload_tiktok_inbox(caminho_a, canal="achados")
            if ok: pub_a[r] = ok; res_a.append(f"• {nomes_a[r]}: ✅ <code>{_esc(ok)}</code>")
            else: res_a.append(f"• {nomes_a[r]}: ⚠️ <code>{_esc(inf)}</code>")
        job["publicados"] = pub_a; jobs[job_id] = job; _salvar_json(ARQ_ESTOICO_JOBS, jobs)
        with STATE_LOCK: ESTADO["ultimo_short"] = f"{agora_brt().strftime('%d/%m %H:%M')} (pub:{','.join(pub_a.keys()) or 'pendente'})"
        enviar_mensagem_privada("📣 <b>Resultado — Achados Magnum</b>\\n" + "\\n".join(res_a) + "\\n\\n<i>Salvo 6h para outras redes ou Descartar.</i>", reply_markup=montar_botoes_achados_publicar(job_id, desc_a))
        return

    if acao not in ("est_apr", "est_rev", "est_sug", "est_all", "est_yt", "est_ig", "est_fb", "est_tt", "est_pub"):'''
    src = _sub_once(src, '    if acao not in ("est_apr", "est_rev", "est_sug", "est_all", "est_yt", "est_ig", "est_fb", "est_tt", "est_pub"):', NEW_CB, "CB")

    src = _sub_once(
        src,
        '''        f"Video Achados: deps={_status_deps_achados()} | yt={_status_yt('achados')} | auto_short={AUTO_SHORT_ACHADOS} | ultimo={ult_short}",''',
        '''        f"Legenda Motor: {_status_legenda_motor()} | topo=continuo | karaoke=ativo",\n        f"Video Achados: deps={_status_deps_achados()} | yt={_status_yt('achados')} | ig={_status_ig('achados')} | fb={_status_fb('achados')} | tiktok={_status_tiktok('achados')} | vitrine_shared={ACHADOS_USAR_VITRINE_PRINCIPAL} | auto_short={AUTO_SHORT_ACHADOS} | ultimo={ult_short}",''',
        "HEALTH_ACH",
    )
    src = _sub_once(
        src,
        "yt={_status_yt('estoico')} | ig={_status_ig()} | fb={_status_fb_estoico()} | tiktok={_status_tiktok()}",
        "yt={_status_yt('estoico')} | ig={_status_ig('estoico')} | fb={_status_fb('estoico')} | tiktok={_status_tiktok('estoico')} | collabs_est={len(_filtrar_collabs_seguros(IG_COLLABORATORS_RAW, INSTAGRAM_VITRINE))} | collabs_ach={len(_filtrar_collabs_seguros(IG_ACHADOS_COLLABORATORS_RAW, INSTAGRAM_VITRINE))}",
        "HEALTH_EST",
    )
    return src


def _preparar_e_executar():
    precisa_gerar = True
    if os.path.exists(OUT_PATH):
        try:
            with open(OUT_PATH, "r", encoding="utf-8") as f:
                if 'VERSAO = "2026-12-22-v15.0"' in f.read(8000):
                    precisa_gerar = False
        except Exception:
            precisa_gerar = True

    if precisa_gerar:
        print("[v15.0 boot] Baixando base f8d6d0e e aplicando v15.0...", flush=True)
        base_src = _baixar_base()
        v15_src = _construir_v15(base_src)
        with open(OUT_PATH, "w", encoding="utf-8") as f:
            f.write(v15_src)
        chk = subprocess.run(
            [sys.executable, "-W", "error::SyntaxWarning", "-m", "py_compile", OUT_PATH],
            capture_output=True,
            text=True,
        )
        if chk.returncode != 0:
            raise RuntimeError(f"Erro py_compile v15.0: {chk.stderr}")
        print(
            f"[v15.0 boot] OK! {len(v15_src.splitlines())} linhas, {len(v15_src.encode('utf-8'))} bytes — iniciando...",
            flush=True,
        )

    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.0 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.", flush=True)
        return

    runpy.run_path(OUT_PATH, run_name="__main__")


if __name__ == "__main__":
    _preparar_e_executar()
