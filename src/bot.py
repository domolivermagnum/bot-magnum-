# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-25-v15.6 (encadeado na base imutavel 19b6443)
# ==============================================================================
# Mudanca cirurgica sobre v15.5 (video/audio -14 LUFS / -27 dB 100% INTACTOS!):
#   1) Kits 1-Toque (Copiar + Abrir App) para TODAS as 5 redes:
#      YouTube · Instagram (@dom_oliver_7) · Facebook Page · TikTok (@dom.oliver7) · Canal WhatsApp
#      em Estoicismo (est_kit_*) e Achados Magnum (ach_kit_*)
#   2) Limite exato por rede preservando #publicidade, credito CC-BY 4.0 e @/tags
#   3) Bloco <code> puro (1 toque copia inteiro no Android) + botao copy_text (<= 250 chars)
#   4) Filtro duplo anti-contas-isoladas (dom.oliver_7, adrianomotosdeoli8, adrianomotosdeoliveira)
#   5) Botoes de API mantidos abaixo como opcionais (sem quebrar nada existente)
# ==============================================================================
import hashlib
import os
import urllib.request

BASE_COMMIT = "19b6443"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "196ddd9702fdf29b312019e5dc2a5300897dd8818d3f24b01cb4331a24b53abd"
CACHE_BASE = "/tmp/_magnum_v15_5_base.py"
OUT_V15_5 = "/tmp/bot_magnum_v15_5.py"
OUT_V15_6 = "/tmp/bot_magnum_v15_6.py"


def _baixar_e_executar_base_build():
    raw = b""
    if os.path.exists(CACHE_BASE):
        with open(CACHE_BASE, "rb") as f:
            cand = f.read()
        if hashlib.sha256(cand).hexdigest() == BASE_SHA256:
            raw = cand
    if not raw:
        with urllib.request.urlopen(BASE_URL, timeout=30) as resp:
            raw = resp.read()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != BASE_SHA256:
            raise RuntimeError(f"SHA256 invalido para base {BASE_COMMIT}: {digest}")
        with open(CACHE_BASE, "wb") as f:
            f.write(raw)
    prev = os.environ.get("MAGNUM_ONLY_BUILD")
    os.environ["MAGNUM_ONLY_BUILD"] = "1"
    try:
        ns = {"__name__": "__main__", "__file__": CACHE_BASE}
        exec(compile(raw.decode("utf-8"), CACHE_BASE, "exec"), ns)
    finally:
        if prev is None:
            os.environ.pop("MAGNUM_ONLY_BUILD", None)
        else:
            os.environ["MAGNUM_ONLY_BUILD"] = prev
    with open(OUT_V15_5, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, nome, antigo, novo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"Patch {nome}: esperado 1 ocorrencia, achei {qtd}")
    return src.replace(antigo, novo, 1)


KIT_HELPERS = r'''
FACEBOOK_ESTOICO_URL = "https://www.facebook.com/share/1E8MDm4Rz7/"
YOUTUBE_STUDIO_URL = "https://studio.youtube.com/"
INSTAGRAM_PERFIL_URL = "https://www.instagram.com/dom_oliver_7/"
TIKTOK_PERFIL_URL = "https://www.tiktok.com/@dom.oliver7"
TELEGRAM_ACHADOS_URL = "https://t.me/achadosmagnum"


def _limpar_contas_isoladas_texto(txt):
    out = str(txt or "")
    for blocked in CONTAS_ISOLADAS:
        out = re.sub(r"@?" + re.escape(blocked) + r"\b", "", out, flags=re.IGNORECASE)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def _copy_seguro(txt, fallback="Dom Oliver"):
    s = _limpar_contas_isoladas_texto(txt).replace("\r", "").strip()
    if not s:
        s = fallback
    if len(s) > 250:
        corte = s[:247].rsplit(" ", 1)[0].strip()
        s = (corte if corte else s[:247]).rstrip(".,;:-") + "..."
    return s[:250]


def _montar_limite_preservando_rodape(cabecalho, corpo, rodape, limite):
    cab = (cabecalho or "").strip()
    cor = (corpo or "").strip()
    rod = (rodape or "").strip()
    fixos = [p for p in (cab, rod) if p]
    tam_fixo = sum(len(p) for p in fixos) + (2 * len(fixos) if cor else max(0, 2 * (len(fixos) - 1)))
    disp = max(0, limite - tam_fixo)
    if cor and len(cor) > disp:
        if disp >= 10:
            corte = cor[:disp - 3].rsplit(" ", 1)[0].strip()
            cor = (corte if corte else cor[:disp - 3]).rstrip(".,;:-") + "..."
        else:
            cor = ""
    return "\n\n".join(p for p in (cab, cor, rod) if p).strip()[:limite]


def _tags_estoico_txt(job, limite=180):
    hashtags = job.get("hashtags") or ["shorts", "estoicismo", "disciplina", "domoliver"]
    itens = []
    for t in hashtags:
        limpo = re.sub(r"[^A-Za-z0-9À-ÿ]", "", str(t or "")).lower()
        if limpo and f"#{limpo}" not in itens:
            itens.append(f"#{limpo}")
    return (" ".join(itens)[:limite].strip()) or "#shorts #estoicismo #disciplina #domoliver"


def _tags_achados_txt(job):
    hashtags = job.get("hashtags") or ["publicidade", "achadosmagnum", "ofertas", "shorts"]
    itens = ["#publicidade"]
    for t in hashtags:
        limpo = re.sub(r"[^A-Za-z0-9À-ÿ]", "", str(t or "")).lower()
        if limpo and f"#{limpo}" not in itens:
            itens.append(f"#{limpo}")
    return " ".join(itens)[:180].strip()


def _montar_kit_rede(job, rede, canal="estoico"):
    titulo_raw = _limpar_contas_isoladas_texto(
        job.get("titulo") or ("Oferta Achados Magnum" if canal == "achados" else "Reflexão Estoica — Dom Oliver")
    )
    if canal == "achados":
        oferta = job.get("oferta") or {}
        corpo_ach = _limpar_contas_isoladas_texto((job.get("descricao_ia") or "").strip())
        tags = _tags_achados_txt(job)
        mencoes = _limpar_contas_isoladas_texto(ACHADOS_MENTIONS)
        rodape_ach = f"{tags} {mencoes}".strip()
        link_of = str(oferta.get("link") or "").strip()
        preco_of = str(oferta.get("preco_fmt") or "").strip()
        if link_of and link_of not in rodape_ach and rede in ("yt", "wa"):
            rodape_ach = f"Link: {link_of}\n\n{rodape_ach}"
        titulo_yt = titulo_raw[:88].strip()
        if "#shorts" not in titulo_yt.lower():
            titulo_yt = f"{titulo_yt} #shorts"
        titulo_yt = titulo_yt[:98].strip()
        if rede == "yt":
            return ("▶️ YouTube Shorts (Achados Magnum)", YOUTUBE_STUDIO_URL, {
                "titulo": titulo_yt,
                "texto": _montar_limite_preservando_rodape(titulo_yt, corpo_ach, rodape_ach, 3400),
                "copy_label": "📋 Copiar Título",
                "copy_val": _copy_seguro(titulo_yt, "Achados Magnum #shorts"),
                "dica": "No YouTube Studio: toque em +, escolha o vídeo, cole o Título em cima e a Descrição embaixo.",
            })
        if rede == "ig":
            return ("📸 Instagram Reels (@dom_oliver_7)", INSTAGRAM_PERFIL_URL, {
                "titulo": "",
                "texto": _montar_limite_preservando_rodape(titulo_raw, corpo_ach, rodape_ach, 2150),
                "copy_label": "📋 Copiar @ e Tags",
                "copy_val": _copy_seguro(f"{tags} {mencoes}".strip(), "#publicidade #achadosmagnum"),
                "dica": "No IG: ative Compartilhar no Facebook para postar nos dois juntos. Nunca marque contas isoladas.",
            })
        if rede == "fb":
            return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {
                "titulo": "",
                "texto": _montar_limite_preservando_rodape(titulo_raw, corpo_ach, rodape_ach, 1950),
                "copy_label": "📋 Copiar @ e Tags",
                "copy_val": _copy_seguro(f"{tags} {mencoes}".strip(), "#publicidade #achadosmagnum"),
                "dica": "Na Página: escolha o vídeo, cole o texto acima e publique.",
            })
        if rede == "tt":
            curto = f"{titulo_raw[:95]} {tags} {mencoes}".strip()
            return ("🎵 TikTok (@dom.oliver7)", TIKTOK_PERFIL_URL, {
                "titulo": "",
                "texto": curto[:1950].strip(),
                "copy_label": "📋 Copiar TikTok",
                "copy_val": _copy_seguro(curto, "Achados Magnum #publicidade"),
                "dica": "No TikTok: toque em +, escolha o vídeo da galeria, cole e publique (sem site, sem auditoria!).",
            })
        partes_wa = [f"🔥 {titulo_raw}"]
        if preco_of:
            partes_wa.append(f"💰 {preco_of}")
        if link_of:
            partes_wa.append(f"👉 {link_of}")
        partes_wa.append(f"#publicidade · Mais ofertas: {TELEGRAM_ACHADOS_URL}")
        txt_wa = _limpar_contas_isoladas_texto("\n".join(partes_wa))[:1200]
        return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {
            "titulo": "",
            "texto": txt_wa,
            "copy_label": "📋 Copiar WhatsApp",
            "copy_val": _copy_seguro(txt_wa, "Achados Magnum #publicidade"),
            "dica": "Compartilhe o vídeo no Canal WhatsApp e cole o texto acima na legenda.",
        })

    # Canal: Estoicismo
    tags = _tags_estoico_txt(job)
    mencoes = _limpar_contas_isoladas_texto(ESTOICO_MENTIONS)
    rodape_base = f"{tags} {mencoes}".strip() if mencoes else tags
    corpo = _limpar_contas_isoladas_texto(
        (job.get("descricao_ia") or "").strip()
        or (job.get("caption") or "").strip()
        or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."
    )
    cred = _limpar_contas_isoladas_texto(job.get("trilha_credito") or "")
    com_fix = _limpar_contas_isoladas_texto(job.get("comentario_fixado") or "")
    rodape_full = f"{cred}\n\n{rodape_base}".strip() if cred else rodape_base

    titulo_yt = titulo_raw[:88].strip()
    if "#shorts" not in titulo_yt.lower():
        titulo_yt = f"{titulo_yt} #shorts"
    titulo_yt = titulo_yt[:98].strip()

    if rede == "yt":
        return ("▶️ YouTube Shorts (Dom Oliver | Estoicismo)", YOUTUBE_STUDIO_URL, {
            "titulo": titulo_yt,
            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 3400),
            "copy_label": "📋 Copiar Título",
            "copy_val": _copy_seguro(titulo_yt, "Dom Oliver | Estoicismo #shorts"),
            "comentario": com_fix,
            "dica": "No YouTube Studio: toque em +, escolha o vídeo, cole o Título em cima e a Descrição embaixo.",
        })
    if rede == "ig":
        return ("📸 Instagram Reels (@dom_oliver_7)", INSTAGRAM_PERFIL_URL, {
            "titulo": "",
            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 2150),
            "copy_label": "📋 Copiar @ e Tags",
            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),
            "comentario": com_fix,
            "dica": "No IG: ative Compartilhar no Facebook para postar nos dois juntos. Nunca marque contas isoladas.",
        })
    if rede == "fb":
        return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {
            "titulo": "",
            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 1950),
            "copy_label": "📋 Copiar @ e Tags",
            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),
            "comentario": com_fix,
            "dica": "Na Página: escolha o vídeo, cole o texto acima e publique.",
        })
    if rede == "tt":
        curto_tt = f"{titulo_raw[:95]} {rodape_base}".strip()
        txt_tt = f"{curto_tt}\n\n{cred}".strip() if cred else curto_tt
        return ("🎵 TikTok (@dom.oliver7)", TIKTOK_PERFIL_URL, {
            "titulo": "",
            "texto": txt_tt[:1950].strip(),
            "copy_label": "📋 Copiar TikTok",
            "copy_val": _copy_seguro(curto_tt, "Dom Oliver | Estoicismo #estoicismo"),
            "dica": "No TikTok: toque em +, escolha o vídeo, cole e publique (sem site, sem auditoria!).",
        })
    resumo_wa = corpo[:240].strip()
    txt_wa = _limpar_contas_isoladas_texto(
        f"🏛️ {titulo_raw}\n\n{resumo_wa}\n\nInstagram: {INSTAGRAM_VITRINE}"
    )[:1200]
    return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {
        "titulo": "",
        "texto": txt_wa,
        "copy_label": "📋 Copiar WhatsApp",
        "copy_val": _copy_seguro(txt_wa, "Dom Oliver | Estoicismo"),
        "dica": "Compartilhe o vídeo no Canal WhatsApp e cole o texto acima na legenda.",
    })


def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):
    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)
    if kit.get("titulo"):
        enviar_mensagem_privada(f"<b>Título ({_esc(nome_rede)}):</b>\n<code>{_esc(kit['titulo'])}</code>")
    enviar_mensagem_privada(f"<code>{_esc(kit['texto'][:3800])}</code>")

    linhas = []
    linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]
    if len(kit["texto"]) <= 250 and kit["copy_val"] != kit["texto"]:
        linha_cop.append({"text": "📋 Copiar Texto", "copy_text": {"text": kit["texto"]}})
    linhas.append(linha_cop)
    com_txt = _limpar_contas_isoladas_texto(kit.get("comentario") or "")
    if com_txt:
        linhas.append([{"text": "📋 Copiar Comentário Fixado", "copy_text": {"text": _copy_seguro(com_txt)}}])
    linha_nav = [{"text": f"↗️ Abrir {nome_rede.split(' ', 1)[1].split(' (')[0]}", "url": url_app}]
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linha_nav.append({"text": "⬇️ Baixar MP4", "url": dl_url})
    linhas.append(linha_nav)
    voltar_cb = f"ach_apr:{job_id}" if canal == "achados" else f"est_apr:{job_id}"
    linhas.append([{"text": "↩️ Voltar aos Kits", "callback_data": voltar_cb}])

    extra_com = f"\n💬 <b>Comentário fixado:</b>\n<code>{_esc(com_txt[:300])}</code>\n" if com_txt else ""
    enviar_mensagem_privada(
        f"✅ <b>Kit pronto — {_esc(nome_rede)}</b>\n"
        f"<i>Toque no bloco acima para copiar tudo inteiro no Android.</i>\n"
        f"{extra_com}\n💡 {_esc(kit['dica'])}",
        reply_markup={"inline_keyboard": linhas},
    )
'''


def _aplicar_patches_v15_6(src):
    src = _trocar(src, "versao", 'VERSAO = "2026-12-24-v15.5"', 'VERSAO = "2026-12-25-v15.6"')
    src = _trocar(
        src,
        "kit_helpers",
        'def montar_botoes_estoico_revisao(job_id, comentario_fixado=""):',
        KIT_HELPERS + '\ndef montar_botoes_estoico_revisao(job_id, comentario_fixado=""):',
    )
    old_est_btn = '''def montar_botoes_estoico_publicar(job_id, legenda_copia, comentario_fixado=""):
    copy_str = (legenda_copia or "Dom Oliver | Estoicismo #shorts #estoicismo")[:250].strip()
    linhas = [
        [{"text": "🚀 Publicar em TODAS (YT · IG · FB · TT)", "callback_data": f"est_all:{job_id}"}],
        [{"text": "▶️ YouTube", "callback_data": f"est_yt:{job_id}"}, {"text": "📸 Instagram", "callback_data": f"est_ig:{job_id}"}],
        [{"text": "📘 Facebook", "callback_data": f"est_fb:{job_id}"}, {"text": "🎵 TikTok (Inbox)", "callback_data": f"est_tt:{job_id}"}],
    ]
    linha_util = [{"text": "📋 Copiar Legenda", "copy_text": {"text": copy_str}}]
    dl_url = _url_download_estoico(job_id)
    if dl_url:
        linha_util.append({"text": "⬇️ Baixar", "url": dl_url})
    linhas.append(linha_util)
    com_txt = (comentario_fixado or "").strip()[:250]
    if com_txt:
        linhas.append([{"text": "📋 Copiar Comentário", "copy_text": {"text": com_txt}}])
    linhas.append([
        {"text": "↩️ Revisão", "callback_data": f"est_rev:{job_id}"},
        {"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"},
    ])
    return {"inline_keyboard": linhas}'''
    new_est_btn = '''def montar_botoes_estoico_publicar(job_id, legenda_copia, comentario_fixado=""):
    copy_str = _copy_seguro(legenda_copia, "Dom Oliver | Estoicismo #shorts #estoicismo")
    dl_url = _url_download_estoico(job_id)
    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"est_kit_tt:{job_id}"}],
    ]
    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}]
    if dl_url:
        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})
    linhas.append(linha_wa)
    linhas.append([{"text": "📋 Copiar Resumo", "copy_text": {"text": copy_str}}])
    com_txt = _limpar_contas_isoladas_texto(comentario_fixado or "")
    if com_txt:
        linhas.append([{"text": "📋 Copiar Comentário", "copy_text": {"text": _copy_seguro(com_txt)}}])
    linhas.append([
        {"text": "⚙️ API YT", "callback_data": f"est_yt:{job_id}"},
        {"text": "IG", "callback_data": f"est_ig:{job_id}"},
        {"text": "FB", "callback_data": f"est_fb:{job_id}"},
        {"text": "TT", "callback_data": f"est_tt:{job_id}"},
    ])
    linhas.append([
        {"text": "↩️ Revisão", "callback_data": f"est_rev:{job_id}"},
        {"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"},
    ])
    return {"inline_keyboard": linhas}'''
    src = _trocar(src, "btn_estoico_pub", old_est_btn, new_est_btn)

    old_ach_btn = '''def montar_botoes_achados_publicar(job_id, legenda_copia):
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
    return {"inline_keyboard": linhas}'''
    new_ach_btn = '''def montar_botoes_achados_publicar(job_id, legenda_copia):
    copy_str = _copy_seguro(legenda_copia, "Achados Magnum #publicidade #ofertas #shorts")
    dl_url = _url_download_estoico(job_id)
    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],
    ]
    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}]
    if dl_url:
        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})
    linhas.append(linha_wa)
    linhas.append([{"text": "📋 Copiar Resumo", "copy_text": {"text": copy_str}}])
    linhas.append([
        {"text": "⚙️ API YT", "callback_data": f"ach_yt:{job_id}"},
        {"text": "IG", "callback_data": f"ach_ig:{job_id}"},
        {"text": "FB", "callback_data": f"ach_fb:{job_id}"},
        {"text": "TT", "callback_data": f"ach_tt:{job_id}"},
    ])
    linhas.append([
        {"text": "↩️ Revisão", "callback_data": f"ach_rev:{job_id}"},
        {"text": "🗑️ Descartar", "callback_data": f"ach_del:{job_id}"},
    ])
    return {"inline_keyboard": linhas}'''
    src = _trocar(src, "btn_achados_pub", old_ach_btn, new_ach_btn)

    src = _trocar(
        src,
        "painel_achados_txt",
        '"<i>Escolha 1 rede ou toque em Publicar em TODAS.</i>"',
        '"<i>Toque no Kit da rede para copiar o texto no limite certo e abrir o app.</i>"',
    )
    src = _trocar(
        src,
        "painel_estoico_txt",
        '"<i>Agora escolha 1 rede ou toque em Publicar em TODAS.</i>"',
        '"<i>Toque no Kit da rede para copiar o texto no limite certo e abrir o app.</i>"',
    )
    old_cb_ach = '    if acao in ("ach_apr", "ach_rev", "ach_all", "ach_yt", "ach_ig", "ach_fb", "ach_tt"):'
    new_cb_ach = '''    if acao in ("ach_kit_yt", "ach_kit_ig", "ach_kit_fb", "ach_kit_tt", "ach_kit_wa"):
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {}); job = jobs.get(job_id)
        if not job or not os.path.exists(job.get("path", "")):
            enviar_mensagem_privada("⚠️ Short expirado. Gere outro com <code>/testeshort</code>."); return
        if not job.get("aprovado"):
            enviar_mensagem_privada("⏸️ Primeiro toque em <b>✅ Aprovar Vídeo</b>.", reply_markup=montar_botoes_achados_revisao(job_id)); return
        _enviar_kit_1toque(job_id, job, acao.rsplit("_", 1)[1], canal="achados")
        return
    if acao in ("est_kit_yt", "est_kit_ig", "est_kit_fb", "est_kit_tt", "est_kit_wa"):
        jobs = _ler_json(ARQ_ESTOICO_JOBS, {}); job = jobs.get(job_id)
        if not job or not os.path.exists(job.get("path", "")):
            _limpar_modo_sugestao(job_id)
            enviar_mensagem_privada("⚠️ Prévia expirada (servidor reiniciou ou foi descartada). Reenvie o vídeo."); return
        if not job.get("aprovado"):
            enviar_mensagem_privada("⏸️ Primeiro assista e toque em <b>✅ Aprovar Vídeo</b>.", reply_markup=montar_botoes_estoico_revisao(job_id)); return
        _enviar_kit_1toque(job_id, job, acao.rsplit("_", 1)[1], canal="estoico")
        return
    if acao in ("ach_apr", "ach_rev", "ach_all", "ach_yt", "ach_ig", "ach_fb", "ach_tt"):'''
    src = _trocar(src, "cb_kits", old_cb_ach, new_cb_ach)
    src = _trocar(src, "health_kits", "preview_tg=480p", "preview_tg=480p | kits_1toque=on")
    return src


def _main():
    base_src = _baixar_e_executar_base_build()
    final_src = _aplicar_patches_v15_6(base_src)
    with open(OUT_V15_6, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.6 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.6 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_6}
    exec(compile(final_src, OUT_V15_6, "exec"), ns)


if __name__ == "__main__":
    _main()
