# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-24-v15.4 (encadeado na base imutavel ed346f5)
# ==============================================================================
# Piloto 100% automatico + zona segura universal 2025-2026 (Shorts/Reels/TikTok):
#   1) safezone_v15_4: legenda sobe de y=946-1084 -> y=726-864 (ESTOICO_LEG_Y=690),
#      largura segura x=84..604 (evita icones da direita e descricao inferior)
#   2) clean_loop: hook curto (2.6s) desce para y=160 (teto livre acima da cabeca);
#      remove selo fixo do topo (y=0-60), barra invisivel (y=H-6) e selo SIGA 3s
#      final que matava replay/loop em trafego frio
#   3) dm_share_save: comentario_fixado otimizado para reflexao + envio DM / save
#   4) hook_guard: bloqueia "/health" e comandos no gancho/titulo + fallback local
#   5) abertura_seca: corta silencio inicial de carro (-30dB, <= 0.12s, sem comer fonema)
#   6) meta_auto: gancho_topo, capa_texto, comentario_fixado, palavras_douradas e
#      punch_in_frase via Gemini + fallback local (sem preposicao solta no final)
#   7) ouro refinado + punch-in inteligente + dedup_pre_lote (~3x mais rapido)
#   8) Mantem intactos: 16 musicas CC-BY 4.0 (-27 dB), corte seco, bass hit (-14 dB),
#      credito automatico, preview 480p, Achados ach_* e contas isoladas bloqueadas.
# ==============================================================================
import hashlib
import os
import urllib.request

BASE_COMMIT = "ed346f556c05aa5915be1024c55b5e6d0e299ef7"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "3279b8720c3db4d47ccc1f31b5b5bbf7841f827bdda5414a225530f53050ee07"
CACHE_BASE = "/tmp/_magnum_v15_2_base.py"
OUT_V15_4 = "/tmp/bot_magnum_v15_4.py"


def _baixar_e_validar_base():
    raw = b""
    if os.path.exists(CACHE_BASE):
        with open(CACHE_BASE, "rb") as f:
            cand = f.read()
        if hashlib.sha256(cand).hexdigest() == BASE_SHA256:
            raw = cand
    if not raw:
        req = urllib.request.Request(BASE_URL, headers={"User-Agent": "bot-magnum-v15.4"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
        got = hashlib.sha256(raw).hexdigest()
        if got != BASE_SHA256:
            raise RuntimeError(f"SHA256 inesperado da base v15.2: {got}")
        with open(CACHE_BASE, "wb") as f:
            f.write(raw)
    # ATENCAO: __name__ == "__main__" obrigatorio para gerar /tmp/bot_magnum_v15_2.py em container limpo!
    env_old = os.environ.get("MAGNUM_ONLY_BUILD")
    os.environ["MAGNUM_ONLY_BUILD"] = "1"
    try:
        ns = {"__name__": "__main__", "__file__": CACHE_BASE}
        exec(compile(raw.decode("utf-8"), CACHE_BASE, "exec"), ns)
    finally:
        if env_old is None:
            os.environ.pop("MAGNUM_ONLY_BUILD", None)
        else:
            os.environ["MAGNUM_ONLY_BUILD"] = env_old
    v15_2_path = "/tmp/bot_magnum_v15_2.py"
    if not os.path.exists(v15_2_path):
        raise RuntimeError("Base v15.2 nao gerou /tmp/bot_magnum_v15_2.py")
    with open(v15_2_path, "r", encoding="utf-8") as f:
        return f.read()


def _sub(code, tag, old, new):
    cnt = code.count(old)
    if cnt != 1:
        raise RuntimeError(f"Patch [{tag}] esperava 1 ocorrencia, achou {cnt}")
    return code.replace(old, new, 1)


def _sub_span(code, tag, start_m, end_m, new):
    if code.count(start_m) != 1:
        raise RuntimeError(f"Patch [{tag}] start_m={code.count(start_m)}")
    i = code.index(start_m)
    j = code.find(end_m, i + len(start_m))
    if j == -1:
        raise RuntimeError(f"Patch [{tag}] end_m ausente")
    return code[:i] + new + code[j + len(end_m):]


HELPERS_V15_4 = '''
_STOPWORDS_OURO_EXTRA = {
    "qual", "quais", "quando", "apenas", "tambem", "bom", "boa", "bons", "boas", "bem",
    "sobre", "ainda", "onde", "quem", "como", "muito", "muita", "muitos", "muitas", "agora",
    "entao", "depois", "antes", "tudo", "nada", "isso", "isto", "aquilo", "este", "esta",
    "esse", "essa", "esses", "essas", "outro", "outra", "outros", "outras", "mesmo", "mesma",
    "sempre", "nunca", "talvez", "tanto", "tanta", "pelos", "pelas", "numa", "fazer", "faz",
    "pode", "podem", "sendo", "tenho", "tinha", "nosso", "nossa", "dia", "tarde", "noite",
    "seja", "pelo", "pela", "porque", "porquê", "ate", "mas", "voce", "voces", "seu", "sua",
}
_STOPWORDS_OURO.update(_STOPWORDS_OURO_EXTRA)


def _limpar_hook_valido(txt, max_len=46):
    t = re.sub(r"\\s+", " ", str(txt or "")).strip()
    if not t:
        return ""
    if t.startswith("/") or t.startswith("@") or t.startswith("#"):
        return ""
    low = _norm_txt_simples(t)
    if len(low) < 4 or not re.search(r"[a-z0-9]", low):
        return ""
    if low in ("health", "status", "ping", "start", "help", "revisar", "upload"):
        return ""
    if any(low.startswith(p) for p in ("reflexao estoica", "dom oliver", "codigo vermelho")):
        return ""
    if len(t) <= max_len:
        return t
    corte = t[:max_len].rsplit(" ", 1)[0].strip(" ,;:-")
    _caudas = {"de", "do", "da", "dos", "das", "o", "a", "os", "as", "se", "em", "no", "na", "e", "ou", "que", "com", "por", "para", "pra", "ate", "mas"}
    partes = corte.split()
    while len(partes) > 3 and _norm_txt_simples(partes[-1]) in _caudas:
        partes.pop()
    corte_limpo = " ".join(partes).strip(" ,;:-")
    return corte_limpo if len(corte_limpo) >= 8 else (corte if len(corte) >= 8 else t[:max_len].strip())


def _gancho_da_fala(legendas, max_len=46):
    partes, vistos = [], set()
    for _, _, item in (legendas or []):
        ch = (item.get("chunk") if isinstance(item, dict) else str(item)).strip()
        if ch and ch not in vistos:
            vistos.add(ch)
            partes.append(ch)
            if len(" ".join(partes)) >= 90:
                break
    texto = re.sub(r"\\s+", " ", " ".join(partes)).strip()
    if not texto:
        return ""
    m_q = re.search(r"([^.!?]{8,90}[?])", texto)
    cand = m_q.group(1).strip() if m_q else re.split(r"[.!?]", texto)[0].strip()
    return _limpar_hook_valido(cand, max_len=max_len)


def _meta_fallback_local(transcricao_txt):
    txt = re.sub(r"\\s+", " ", str(transcricao_txt or "")).strip()
    if not txt:
        return {
            "titulo": "", "descricao": "", "hashtags": ["shorts", "estoicismo", "disciplina", "domoliver"],
            "gancho_topo": "", "capa_texto": "", "comentario_fixado": "", "palavras_douradas": [], "punch_in_frase": "",
        }
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\\s+", txt) if f.strip()]
    f1 = frases[0] if frases else txt
    f2 = frases[1] if len(frases) > 1 else ""
    gancho = _limpar_hook_valido(f1, 44) or _limpar_hook_valido(txt, 44)
    pals_f1 = [w for w in gancho.split() if len(re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w)) >= 2]
    capa_p = pals_f1[:5]
    _caudas_c = {"de", "do", "da", "dos", "das", "o", "a", "os", "as", "se", "em", "no", "na", "e", "ou", "que", "com", "por", "para", "pra", "ate", "mas", "vai"}
    while len(capa_p) > 3 and _norm_txt_simples(capa_p[-1]) in _caudas_c:
        capa_p.pop()
    capa = _limpar_hook_valido(" ".join(capa_p), 30).upper()
    perguntas = [f for f in frases if f.endswith("?") and 14 <= len(f) <= 130]
    if perguntas:
        com = f"{perguntas[-1]} Salva pra reler ou manda pra quem precisa."
    else:
        com = "Salva pra reler depois e manda pra quem precisa ouvir isso hoje."
    ouro, seen_o = [], set()
    for w in re.findall(r"[A-Za-zÀ-ÿ]{5,}", txt):
        nw = _norm_txt_simples(w)
        if nw and nw not in _STOPWORDS_OURO and nw not in seen_o:
            seen_o.add(nw)
            ouro.append(w.lower())
            if len(ouro) >= 10:
                break
    return {
        "titulo": (gancho or "Reflexão Estoica — Dom Oliver")[:85],
        "descricao": (" ".join(x for x in (f1, f2) if x))[:360],
        "hashtags": ["shorts", "estoicismo", "disciplina", "domoliver"],
        "gancho_topo": gancho,
        "capa_texto": capa,
        "comentario_fixado": com[:220],
        "palavras_douradas": ouro,
        "punch_in_frase": "",
    }
'''


def _aplicar_patches_v15_4(src):
    # 1. Versao + Safe Zone universal (720x1280)
    src = _sub(src, "versao", 'VERSAO = "2026-12-23-v15.2"', 'VERSAO = "2026-12-24-v15.4"')
    src = _sub(
        src,
        "leg_y_safe",
        "ESTOICO_LEG_Y = 910  # Zona segura Reels/TikTok/Shorts (evita descricao e icones)",
        "ESTOICO_LEG_Y = 690  # Zona segura universal 2025-26 (box ~y=726-864, acima UI e abaixo da boca)",
    )

    # 2. Helpers v15.4 + stopwords ampliadas
    src = _sub(
        src,
        "inject_helpers",
        "def _mixar_trilha_e_hit_estoico(",
        HELPERS_V15_4 + "\n\ndef _mixar_trilha_e_hit_estoico(",
    )

    # 3. Legenda na largura segura x=84..604 (evita coluna direita de icones nos 3 apps)
    src = _sub(
        src,
        "leg_wrap_safe",
        "fonte, linhas, tam_f = _auto_ajustar_fonte_legenda(d, txt_up, largura - 136)",
        "fonte, linhas, tam_f = _auto_ajustar_fonte_legenda(d, txt_up, 476)",
    )
    src = _sub(
        src,
        "leg_box_safe",
        "y0, x0, x1 = max(4, (altura_faixa - altura_caixa) // 2), 42, largura - 42",
        "y0, x0, x1 = max(4, (altura_faixa - altura_caixa) // 2), 84, 604",
    )
    src = _sub(
        src,
        "leg_center_safe",
        "cx = max(x0 + 18, (largura - (sum(lws) + esp * max(len(pals) - 1, 0))) // 2)",
        "cx = max(x0 + 18, x0 + ((x1 - x0) - (sum(lws) + esp * max(len(pals) - 1, 0))) // 2)",
    )

    # 4. Hook curto (2.6s) na zona segura (y=168..255, x=84..604) + bloqueio de /comandos
    src = _sub_span(
        src,
        "hook_guard_png",
        "def _criar_png_marca_inicio(",
        "    im.save(caminho_png)",
        '''def _criar_png_marca_inicio(caminho_png, titulo_gancho="", largura=720, altura=126):
    pr = _preset_estoico()
    im = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tit = _limpar_hook_valido(titulo_gancho, max_len=46)
    if tit:
        x0, x1 = 84, 604
        cx_box = (x0 + x1) // 2
        f_g = _carregar_fonte(26)
        lns = _quebrar_linhas(d, tit.upper(), f_g, (x1 - x0) - 40)
        if len(lns) > 2:
            f_g = _carregar_fonte(22)
            lns = _quebrar_linhas(d, tit.upper(), f_g, (x1 - x0) - 36)[:2]
        lh, y0 = len(lns) * 32 + 18, 8
        d.rounded_rectangle([x0, y0, x1, y0 + lh], radius=12, fill=(10, 10, 12, 188))
        d.rounded_rectangle([x0, y0 + 6, x0 + 5, y0 + lh - 6], radius=2, fill=pr["accent"])
        for k, ln in enumerate(lns):
            d.text((cx_box, y0 + 25 + k * 32), ln, fill=pr["hl"], font=f_g, anchor="mm")
    im.save(caminho_png)''',
    )

    # 5. Abertura seca em _detectar_segmentos_fala (-30dB, <= 0.12s sem comer fonema)
    src = _sub(
        src,
        "abertura_seca",
        '''    # Corte seco de abertura/fechamento (sem respiro morto > 0.08s nas pontas)
    if mesclados:
        try:
            a0, b0 = mesclados[0]
            if b0 - a0 > 0.45:
                mesclados[0] = (round(a0 + min(0.05, max(0.0, pad - 0.05)), 2), b0)
            a1, b1 = mesclados[-1]
            if b1 - a1 > 0.45:
                mesclados[-1] = (a1, round(b1 - min(0.02, max(0.0, pad - 0.08)), 2))
        except Exception:
            pass''',
        '''    # Corte seco de abertura/fechamento (trata ruido de carro em -30dB so na ponta inicial)
    if mesclados:
        try:
            a0, b0 = mesclados[0]
            ajustou_ini = False
            if a0 < 0.12 and duracao_total > 4.0:
                segs_ini = _rodar_silencedetect(caminho_video, min(duracao_total, 4.0), "-30dB", 0.20, 0.06)
                if segs_ini and 0.18 <= segs_ini[0][0] <= 1.20 and (b0 - segs_ini[0][0]) > 1.2:
                    a0 = round(max(0.0, segs_ini[0][0] - 0.04), 2)
                    ajustou_ini = True
            if b0 - a0 > 0.45:
                extra_ini = 0.0 if ajustou_ini else min(0.05, max(0.0, pad - 0.05))
                mesclados[0] = (round(a0 + extra_ini, 2), b0)
            a1, b1 = mesclados[-1]
            if b1 - a1 > 0.45:
                mesclados[-1] = (a1, round(b1 - min(0.02, max(0.0, pad - 0.08)), 2))
        except Exception:
            pass''',
    )

    # 6. Punch-in inteligente (janela 2 blocos -> sobreposicao >= 2 tokens -> pausa 38-68% -> 56%)
    src = _sub_span(
        src,
        "punch_in_smart",
        "def _calcular_punch_in_t(",
        "return round(max(2.0, min(float(dur_total) - 2.0, float(dur_total) * 0.56)), 2)",
        '''def _calcular_punch_in_t(legendas, dur_total, punch_frase=""):
    if dur_total < 6.0:
        return 0.0
    blocos = []
    for s, e, txt in (legendas or []):
        ch = (txt.get("chunk") if isinstance(txt, dict) else str(txt)).strip()
        if blocos and blocos[-1][2] == ch:
            blocos[-1][1] = float(e)
        else:
            blocos.append([float(s), float(e), ch])
    alvo = _norm_txt_simples(punch_frase)
    if alvo and blocos:
        toks_alvo = [t for t in alvo.split() if len(t) >= 4]
        for i, (s, _, ch) in enumerate(blocos):
            janela = _norm_txt_simples(ch + (" " + blocos[i + 1][2] if i + 1 < len(blocos) else ""))
            if alvo in janela:
                return round(max(1.8, min(float(dur_total) - 1.5, float(s))), 2)
        melhor_sc, melhor_s = 0, None
        for i, (s, _, ch) in enumerate(blocos):
            cn = _norm_txt_simples(ch)
            sc = sum(1 for t in toks_alvo if t in cn)
            if sc > melhor_sc:
                melhor_sc, melhor_s = sc, s
        if melhor_s is not None and (melhor_sc >= 2 or (len(toks_alvo) == 1 and melhor_sc == 1)):
            return round(max(1.8, min(float(dur_total) - 1.5, float(melhor_s))), 2)
    lo, hi = float(dur_total) * 0.38, float(dur_total) * 0.68
    melhor_t, melhor_gap = 0.0, 0.08
    for i in range(1, len(blocos)):
        st_b = blocos[i][0]
        gap = st_b - blocos[i - 1][1]
        if lo <= st_b <= hi and gap >= melhor_gap:
            melhor_gap, melhor_t = gap, st_b
    if melhor_t > 0:
        return round(melhor_t, 2)
    return round(max(2.0, min(float(dur_total) - 2.0, float(dur_total) * 0.56)), 2)''',
    )

    # 7. meta_auto + DM Share / Save no comentario_fixado + fallback local garantido
    src = _sub_span(
        src,
        "meta_auto_v15_4",
        "def _gerar_meta_por_transcricao(",
        "    return meta",
        '''def _gerar_meta_por_transcricao(transcricao_txt):
    meta = _meta_fallback_local(transcricao_txt)
    if not GEMINI_API_KEY or not transcricao_txt:
        return meta
    prompt = (
        "Com base nesta fala exata em Portugues-BR (canal estoico masculino sobrio), responda APENAS JSON valido:\\n"
        '{"titulo":"max 42 chars","gancho_topo":"frase curta de tensao max 40 chars","capa_texto":"3 a 5 palavras fortes",'
        '"descricao":"2 linhas fortes sem pedir like","hashtags":["estoicismo","disciplina"],'
        '"comentario_fixado":"1 pergunta direta + convite sutil para salvar ou mandar para alguem que precisa ouvir (max 150 chars)",'
        '"palavras_douradas":["6 a 10 palavras fortes da fala"],'
        '"punch_in_frase":"trecho curto exato da virada de consciencia"}\\n\\n'
        f"FALA: {transcricao_txt[:2200]}"
    )
    resp, _ = _chamar_gemini_com_diag(
        prompt, max_tokens=900, temperature=0.25, timeout=38, response_json=True,
        modelos_override=["gemini-2.5-flash", "gemini-4-hydrogen", "gemini-3.5-flash-lite"], retries_transiente=1,
    )
    if resp:
        try:
            m = re.search(r"\\{.*\\}", resp, re.DOTALL)
            p = json.loads(m.group(0) if m else resp.strip())
            tit_ia = _limpar_hook_valido(p.get("titulo"), 85)
            gan_ia = _limpar_hook_valido(p.get("gancho_topo"), 44)
            cap_ia = _limpar_hook_valido(p.get("capa_texto"), 32)
            if tit_ia:
                meta["titulo"] = tit_ia
            if gan_ia:
                meta["gancho_topo"] = gan_ia
            elif tit_ia:
                meta["gancho_topo"] = _limpar_hook_valido(tit_ia, 44)
            if cap_ia:
                meta["capa_texto"] = cap_ia.upper()
            desc_ia = re.sub(r"\\s+", " ", str(p.get("descricao") or "")).strip()[:400]
            if desc_ia:
                meta["descricao"] = desc_ia
            tags_ia = _limpar_hashtags(p.get("hashtags") or [])
            if tags_ia:
                meta["hashtags"] = tags_ia
            com_ia = re.sub(r"\\s+", " ", str(p.get("comentario_fixado") or "")).strip()[:220]
            if len(com_ia) >= 10:
                meta["comentario_fixado"] = com_ia
            pds = p.get("palavras_douradas")
            if isinstance(pds, list):
                pds_limp = [str(x).strip()[:32] for x in pds if str(x).strip() and _norm_txt_simples(x) not in _STOPWORDS_OURO]
                if pds_limp:
                    meta["palavras_douradas"] = pds_limp[:14]
            pi_f = re.sub(r"\\s+", " ", str(p.get("punch_in_frase") or "")).strip()[:90]
            if pi_f:
                meta["punch_in_frase"] = pi_f
        except Exception:
            pass
    return meta''',
    )

    # 8. dedup_pre_lote em _queimar_legendas_em_lotes (~3x mais rapido no Render Free)
    src = _sub_span(
        src,
        "dedup_pre_lote",
        "    lotes = [legendas[i : i + batch_size] for i in range(0, len(legendas), batch_size)]",
        "                last = nxt\n                in_idx += 1",
        '''    blocos_todos = []
    for s, e, txt in (legendas or []):
        raw_ch = (txt.get("chunk") if isinstance(txt, dict) else str(txt)).strip()
        if not raw_ch:
            continue
        if blocos_todos and blocos_todos[-1][2] == raw_ch and abs(float(s) - float(blocos_todos[-1][1])) <= 0.35:
            blocos_todos[-1][1] = float(e)
        else:
            blocos_todos.append([float(s), float(e), raw_ch])
    lotes = [blocos_todos[i : i + batch_size] for i in range(0, len(blocos_todos), batch_size)]
    if not lotes:
        lotes = [[]]
    temps_criados = []
    try:
        for b_idx, lote in enumerate(lotes):
            eh_primeiro = b_idx == 0
            eh_ultimo = b_idx == len(lotes) - 1
            destino = video_out if eh_ultimo else f"{prefixo_tmp}_leg_batch_{b_idx}.mp4"
            if not eh_ultimo:
                temps_criados.append(destino)

            inputs = [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", atual]
            ov_filtros = []
            last = "[0:v]"
            in_idx = 1
            lote_pngs = []

            if eh_primeiro and punch_in_t and 1.2 <= float(punch_in_t) <= max(1.3, dur_total - 1.0):
                pt = float(punch_in_t)
                ov_filtros.append(
                    f"[0:v]split=2[vb0][vb1];"
                    f"[vb1]scale=806:1434:flags=fast_bilinear,crop=720:1280:43:64[vbz];"
                    f"[vb0][vbz]overlay=0:0:format=yuv420:enable='gte(t,{pt:.2f})'[vpi]"
                )
                last = "[vpi]"

            for j, (s, e, raw_ch) in enumerate(lote):
                p_png = f"{prefixo_tmp}_leg_{b_idx}_{j}.png"
                _criar_png_legenda_estudio(raw_ch, p_png, palavras_ouro=palavras_ouro)
                lote_pngs.append(p_png)
                inputs.extend(["-i", p_png])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=0:{ESTOICO_LEG_Y}:format=yuv420:enable='between(t,{s:.2f},{e:.2f})'{nxt}"
                )
                last = nxt
                in_idx += 1''',
    )

    # 9. clean_loop_v15_4: hook curto em y=160 (teto livre); remove selo topo fixo, SIGA 3s e barra H-6
    src = _sub_span(
        src,
        "clean_loop_overlays",
        "            # Topo CONTINUO (0:00 -> fim) + gancho curto (0 -> ESTOICO_HOOK_S) + CTA final (ultimos 3s)",
        '                    f"{last}[{in_idx}:v]overlay=x=\'-w+w*(t/{bar_dur:.2f})\':y=H-6:format=yuv420{nxt}"\n                )\n                last = nxt\n                in_idx += 1',
        '''            # v15.4 clean_loop: so o gancho curto (0 -> ESTOICO_HOOK_S) em y=160 (fora da UI do topo)
            if eh_primeiro and _limpar_hook_valido(titulo_gancho):
                p_ini = f"{prefixo_tmp}_marca_ini.png"
                _criar_png_marca_inicio(p_ini, titulo_gancho=titulo_gancho)
                lote_pngs.append(p_ini)
                inputs.extend(["-i", p_ini])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:160:format=yuv420:enable='between(t,0,{ESTOICO_HOOK_S:.2f})'{nxt}")
                last = nxt
                in_idx += 1''',
    )

    # 10. _aplicar_legendas_em_corte + titulo_sug/titulo_manual com hook_guard + auto ouro/punch-in
    src = _sub(
        src,
        "aplicar_auto_pi",
        'punch_in_t = _calcular_punch_in_t(legendas, dur_corte, au.get("punch_in_frase", ""))',
        'punch_in_t = _calcular_punch_in_t(legendas, dur_corte, au.get("punch_in_frase") or meta_ia.get("punch_in_frase", ""))',
    )
    src = _sub(
        src,
        "aplicar_auto_hook",
        'tit_gancho = (au.get("gancho_topo") or titulo_override or meta_ia.get("titulo") or "").strip()',
        '''tit_gancho = (
            _limpar_hook_valido(au.get("gancho_topo"))
            or _limpar_hook_valido(titulo_override)
            or _limpar_hook_valido(meta_ia.get("gancho_topo"))
            or _limpar_hook_valido(meta_ia.get("titulo"))
            or _gancho_da_fala(legendas)
        )
        pals_ouro_uso = au.get("palavras_douradas") or meta_ia.get("palavras_douradas") or []''',
    )
    src = _sub(
        src,
        "aplicar_auto_ouro",
        'palavras_ouro=au.get("palavras_douradas") or [],',
        'palavras_ouro=pals_ouro_uso,',
    )
    src = _sub(
        src,
        "pipeline_tit_guard",
        '''        titulo_sug = (
            legenda_orig[:80].strip()
            or meta_ia.get("titulo")
            or "Reflexão Estoica — Dom Oliver"
        ).strip()''',
        '''        tit_orig_ok = _limpar_hook_valido(legenda_orig, 80)
        titulo_sug = (
            tit_orig_ok
            or meta_ia.get("titulo")
            or "Reflexão Estoica — Dom Oliver"
        ).strip()''',
    )
    src = _sub(
        src,
        "pipeline_tit_manual",
        '"titulo_manual": bool(legenda_orig.strip()),',
        '"titulo_manual": bool(tit_orig_ok),',
    )

    # 11. /health atualizado para v15.4
    src = _sub(
        src,
        "health_v15_4",
        'trilhas={len(CATALOGO_TRILHAS)}_ccby4+4_lavfi | clima_default={ESTOICO_CLIMA_DEFAULT} | preview_tg=480p | aurelio_json=ativo",',
        'trilhas={len(CATALOGO_TRILHAS)}_ccby4+4_lavfi | safezone=y690_x84_604 | hook_y=160 | loop_clean=on | dm_share=on | hook_guard=on | meta_auto=on | dedup_pre_lote=on | abertura_seca=on | preview_tg=480p",',
    )

    return src


def _main():
    base_src = _baixar_e_validar_base()
    final_src = _aplicar_patches_v15_4(base_src)
    with open(OUT_V15_4, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.4 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.4 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_4}
    exec(compile(final_src, OUT_V15_4, "exec"), ns)


if __name__ == "__main__":
    _main()
