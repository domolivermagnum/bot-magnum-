# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.10 (encadeado na base imutavel 85d87bd)
# ==============================================================================
# Inclui TUDO da v15.9 + Logo Tigre Branco do Dom embutido (zero upload extra!):
#   1) Logo brasao sem fundo preto (88x88 embutido, exibido 74x74 em
#      canto sup. esq. x=38 y=42, opacidade 78%, ZERO CPU extra por frame!)
#   2) Vinheta radial + contraste sutil no render Estoicismo (ouro_solar)
#   3) Dica discreta de duracao (> 45s -> 30-40s ideal) na revisao Estoicismo
#   4) Desativa Pauta Pos-Almoco (13:41 BRT)
#   5) Diario Magnum TXT automatico as 20:00 BRT (.txt + bloco <code> p/
#      Samsung Notes) + comando manual /diario
#   6) Kits Achados Magnum: link de afiliado COMPLETO em bloco <code> puro +
#      botao 1-toque (<= 250 chars) + link canal @achadosmagnum + #publicidade
#      + preco_fmt (com fallback formatar_brl(preco))
#   7) Grade limpa 2x2 (YT | IG / FB | WA + Baixar MP4) sem TikTok no topo;
#      botoes discretos "API YT | IG | FB | TT" mantidos abaixo
# Audio (-14 LUFS / -27 dB), safe-zones e CONTAS_ISOLADAS 100% INTACTOS!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "85d87bd"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "93ef1c22377d832bc0da1060c8e1512d24d4fde58f7f75d74f253b70557f20b3"
CACHE_BASE = "/tmp/_magnum_v15_6_launcher.py"
OUT_V15_6 = "/tmp/bot_magnum_v15_6.py"
OUT_V15_10 = "/tmp/bot_magnum_v15_10.py"


def _baixar_e_gerar_v15_6():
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
            raise RuntimeError(
                f"SHA-256 inesperado na base {BASE_COMMIT}: {digest} != {BASE_SHA256}"
            )
        with open(CACHE_BASE, "wb") as f:
            f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    subprocess.run([sys.executable, CACHE_BASE], env=env, check=True)
    with open(OUT_V15_6, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.10 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_10(src):
    # 1) Versao
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-25-v15.6"',
        'VERSAO = "2026-12-26-v15.10"',
    )

    # 2) Vinheta radial + contraste sutil no preset ouro_solar (ZERO CPU extra/frame)
    old_ouro = '''    "ouro_solar": {
        "eq": "eq=contrast=1.10:saturation=1.10:brightness=0.012:gamma=1.06",'''
    new_ouro = '''    "ouro_solar": {
        "eq": "eq=contrast=1.15:saturation=1.08:brightness=0.008:gamma=1.02",'''
    src = _trocar(src, "ouro_eq", old_ouro, new_ouro)

    old_vig = '''        "brand_txt": (248, 232, 192, 240),
        "vig_max": 88,
        "vig_start": 0.68,'''
    new_vig = '''        "brand_txt": (248, 232, 192, 240),
        "vig_max": 122,
        "vig_start": 0.48,'''
    src = _trocar(src, "ouro_vig", old_vig, new_vig)

    src = _trocar(
        src,
        "png_alpha_cap",
        "px[x, y] = min(145, max(a_vig, a_topo, a_base))",
        "px[x, y] = min(165, max(a_vig, a_topo, a_base))",
    )

    # 2b) Logo tigre branco do Dom embutido (assado no mesmo PNG -> ZERO CPU extra!)
    old_png_save = '''    mask_full = alpha_mask.resize((largura, altura), Image.BILINEAR)
    im = Image.new("RGBA", (largura, altura), (8, 9, 12, 255))
    im.putalpha(mask_full)
    im.save(caminho_png)'''
    new_png_save = '''    mask_full = alpha_mask.resize((largura, altura), Image.BILINEAR)
    im = Image.new("RGBA", (largura, altura), (8, 9, 12, 255))
    im.putalpha(mask_full)
    try:
        import base64 as _b64, io as _io
        _logo_bytes = _b64.b64decode(_LOGO_DOM_B64)
        _logo = Image.open(_io.BytesIO(_logo_bytes)).convert("RGBA")
        _tam = max(48, int(round(largura * (74.0 / 720.0))))
        _logo = _logo.resize((_tam, _tam), Image.LANCZOS)
        _a = _logo.getchannel("A").point(lambda v: 0 if v <= 12 else int(v * 0.78))
        _logo.putalpha(_a)
        _lx = int(round(largura * (38.0 / 720.0)))
        _ly = int(round(altura * (42.0 / 1280.0)))
        im.alpha_composite(_logo, (_lx, _ly))
    except Exception:
        pass
    im.save(caminho_png)'''
    src = _trocar(src, "logo_no_png", old_png_save, new_png_save)

    logo_const = """_LOGO_DOM_B64 = (
    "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"
    "gO0AAAAASUVORK5CYII="
)


def _criar_png_topo_estudio("""
    src = _trocar(src, "logo_const", "def _criar_png_topo_estudio(", logo_const)

    # 3) Agenda: desativa Pauta Pos-Almoco (13:41) e configura Diario TXT 20:00 BRT
    old_hor = '''# Agenda (4 ofertas/dia + 12h enquete + 13h41 + domingo 20h15)
HORARIOS_OFERTA = [7, 12, 16, 20]
HORARIOS_COMUNIDADE = [7, 16]
HORA_ENQUETE = 12
HORA_ALMOCO = 13
MINUTO_ALMOCO = 41
HORA_RESUMO_DOMINGO = 20
MINUTO_RESUMO_DOMINGO = 15'''
    new_hor = '''# Agenda (4 ofertas/dia + 12h enquete + 20h diario TXT + domingo 20h15)
HORARIOS_OFERTA = [7, 12, 16, 20]
HORARIOS_COMUNIDADE = [7, 16]
HORA_ENQUETE = 12
HORA_DIARIO = 20
MINUTO_DIARIO = 0
HORA_RESUMO_DOMINGO = 20
MINUTO_RESUMO_DOMINGO = 15'''
    src = _trocar(src, "horarios", old_hor, new_hor)

    src = _trocar(
        src,
        "slots_diario",
        '            "almoco": False,',
        '            "diario": False,',
    )

    # 4) Kits Achados (link afiliado inteiro + 1-toque + funil Telegram) e
    #    grade limpa 2x2 (YT | IG / FB | WA) mantendo API discreta abaixo
    old_ach_kit = '''        link_of = str(oferta.get("link") or "").strip()
        preco_of = str(oferta.get("preco_fmt") or "").strip()
        if link_of and link_of not in rodape_ach and rede in ("yt", "wa"):
            rodape_ach = f"Link: {link_of}\\n\\n{rodape_ach}"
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
        txt_wa = _limpar_contas_isoladas_texto("\\n".join(partes_wa))[:1200]
        return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {
            "titulo": "",
            "texto": txt_wa,
            "copy_label": "📋 Copiar WhatsApp",
            "copy_val": _copy_seguro(txt_wa, "Achados Magnum #publicidade"),
            "dica": "Compartilhe o vídeo no Canal WhatsApp e cole o texto acima na legenda.",
        })'''

    new_ach_kit = '''        link_of = str(oferta.get("link") or oferta.get("link_afiliado") or "").strip()
        preco_of = str(oferta.get("preco_fmt") or "").strip()
        if not preco_of and oferta.get("preco"):
            try:
                preco_of = formatar_brl(oferta["preco"])
            except Exception:
                preco_of = ""
        bloco_preco = f"💰 {preco_of}\\n" if preco_of else ""
        funil_tg = f"Mais ofertas: {TELEGRAM_ACHADOS_URL}"
        if rede == "yt":
            rodape_yt = f"{funil_tg}\\n{rodape_ach}".strip()
            if link_of:
                rodape_yt = f"Link: {link_of}\\n{rodape_yt}"
            titulo_yt = titulo_raw[:88].strip()
            if "#shorts" not in titulo_yt.lower():
                titulo_yt = f"{titulo_yt} #shorts"
            titulo_yt = titulo_yt[:98].strip()
            return ("▶️ YouTube Shorts (Achados Magnum)", YOUTUBE_STUDIO_URL, {
                "titulo": titulo_yt,
                "texto": _montar_limite_preservando_rodape(titulo_yt, f"{bloco_preco}{corpo_ach}".strip(), rodape_yt, 3400),
                "copy_label": "📋 Copiar Título",
                "copy_val": _copy_seguro(titulo_yt, "Achados Magnum #shorts"),
                "link_afiliado": link_of,
                "link_label": "📋 Copiar Link Afiliado",
                "canal_tg_url": TELEGRAM_ACHADOS_URL,
                "dica": "No YouTube Shorts o link da descrição/comentário não é clicável — use o link clicável do perfil/bio (t.me/achadosmagnum) e Vídeo Relacionado.",
            })
        if rede == "ig":
            rodape_ig = f"Link clicável na bio e no Story/Destaque Achados: {TELEGRAM_ACHADOS_URL}\\n{rodape_ach}".strip()
            return ("📸 Instagram Reels (@dom_oliver_7)", INSTAGRAM_PERFIL_URL, {
                "titulo": "",
                "texto": _montar_limite_preservando_rodape(titulo_raw, f"{bloco_preco}{corpo_ach}".strip(), rodape_ig, 2150),
                "copy_label": "📋 Copiar @ e Tags",
                "copy_val": _copy_seguro(f"{tags} {mencoes}".strip(), "#publicidade #achadosmagnum"),
                "link_afiliado": link_of,
                "link_label": "📋 Copiar Link Afiliado (Story!)",
                "canal_tg_url": TELEGRAM_ACHADOS_URL,
                "dica": "No Reels a legenda não é clicável: use o Sticker de Link nos Stories + Destaque 'Achados' e mantenha t.me/achadosmagnum na bio.",
            })
        if rede == "fb":
            rodape_fb = f"Link no 1º comentário fixado e na bio · {funil_tg}\\n{rodape_ach}".strip()
            return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {
                "titulo": "",
                "texto": _montar_limite_preservando_rodape(titulo_raw, f"{bloco_preco}{corpo_ach}".strip(), rodape_fb, 1950),
                "copy_label": "📋 Copiar @ e Tags",
                "copy_val": _copy_seguro(f"{tags} {mencoes}".strip(), "#publicidade #achadosmagnum"),
                "link_afiliado": link_of,
                "link_label": "📋 Copiar Link Afiliado (Comentário!)",
                "canal_tg_url": TELEGRAM_ACHADOS_URL,
                "dica": "No Facebook Reels: cole o link de afiliado no 1º comentário fixado e também no Sticker de Link dos Stories.",
            })
        if rede == "tt":
            curto = f"{titulo_raw[:95]} {tags} {mencoes}".strip()
            return ("🎵 TikTok (@dom.oliver7)", TIKTOK_PERFIL_URL, {
                "titulo": "",
                "texto": curto[:1950].strip(),
                "copy_label": "📋 Copiar TikTok",
                "copy_val": _copy_seguro(curto, "Achados Magnum #publicidade"),
                "link_afiliado": link_of,
                "link_label": "📋 Copiar Link Afiliado",
                "canal_tg_url": TELEGRAM_ACHADOS_URL,
                "dica": "No TikTok: toque em +, escolha o vídeo da galeria, cole e publique.",
            })
        partes_wa = [f"🔥 {titulo_raw}"]
        if preco_of:
            partes_wa.append(f"💰 {preco_of}")
        if link_of:
            partes_wa.append(f"👉 {link_of}")
        partes_wa.append(f"#publicidade · {funil_tg}")
        txt_wa = _limpar_contas_isoladas_texto("\\n".join(partes_wa))[:1200]
        return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {
            "titulo": "",
            "texto": txt_wa,
            "copy_label": "📋 Copiar WhatsApp",
            "copy_val": _copy_seguro(txt_wa, "Achados Magnum #publicidade"),
            "link_afiliado": link_of,
            "link_label": "📋 Copiar Link Afiliado",
            "canal_tg_url": TELEGRAM_ACHADOS_URL,
            "dica": "No Canal WhatsApp o link é 100% clicável. Compartilhe o vídeo e cole o texto acima na legenda.",
        })'''
    src = _trocar(src, "ach_kit_rede", old_ach_kit, new_ach_kit)

    old_env_kit = '''def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):
    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)
    if kit.get("titulo"):
        enviar_mensagem_privada(f"<b>Título ({_esc(nome_rede)}):</b>\\n<code>{_esc(kit['titulo'])}</code>")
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

    extra_com = f"\\n💬 <b>Comentário fixado:</b>\\n<code>{_esc(com_txt[:300])}</code>\\n" if com_txt else ""
    enviar_mensagem_privada(
        f"✅ <b>Kit pronto — {_esc(nome_rede)}</b>\\n"
        f"<i>Toque no bloco acima para copiar tudo inteiro no Android.</i>\\n"
        f"{extra_com}\\n💡 {_esc(kit['dica'])}",
        reply_markup={"inline_keyboard": linhas},
    )'''

    new_env_kit = '''def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):
    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)
    if kit.get("titulo"):
        enviar_mensagem_privada(f"<b>Título ({_esc(nome_rede)}):</b>\\n<code>{_esc(kit['titulo'])}</code>")
    enviar_mensagem_privada(f"<code>{_esc(kit['texto'][:3800])}</code>")

    link_af = str(kit.get("link_afiliado") or "").strip()
    if link_af:
        enviar_mensagem_privada(
            f"🔗 <b>Link de afiliado (inteiro, 1 toque copia):</b>\\n<code>{_esc(link_af)}</code>"
        )

    linhas = []
    if link_af and len(link_af) <= 250:
        linhas.append([{
            "text": kit.get("link_label") or "📋 Copiar Link Afiliado",
            "copy_text": {"text": link_af},
        }])
    canal_tg = str(kit.get("canal_tg_url") or "").strip()
    if canal_tg and len(canal_tg) <= 250:
        linhas.append([{
            "text": "📋 Copiar Link Canal Telegram",
            "copy_text": {"text": canal_tg},
        }])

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

    extra_com = f"\\n💬 <b>Comentário fixado:</b>\\n<code>{_esc(com_txt[:300])}</code>\\n" if com_txt else ""
    aviso_link = (
        "\\n⚠️ <i>Link acima tem mais de 250 caracteres: toque direto no bloco do link para copiar inteiro.</i>"
        if (link_af and len(link_af) > 250) else ""
    )
    enviar_mensagem_privada(
        f"✅ <b>Kit pronto — {_esc(nome_rede)}</b>\\n"
        f"<i>Toque no bloco acima para copiar tudo inteiro no Android.</i>"
        f"{aviso_link}{extra_com}\\n💡 {_esc(kit['dica'])}",
        reply_markup={"inline_keyboard": linhas},
    )'''
    src = _trocar(src, "enviar_kit_1toque", old_env_kit, new_env_kit)

    old_btns_est = '''    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"est_kit_tt:{job_id}"}],
    ]
    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}]
    if dl_url:
        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})
    linhas.append(linha_wa)'''
    new_btns_est = '''    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}],
    ]
    if dl_url:
        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])'''
    src = _trocar(src, "btns_estoico_2x2", old_btns_est, new_btns_est)

    old_btns_ach = '''    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],
    ]
    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}]
    if dl_url:
        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})
    linhas.append(linha_wa)'''
    new_btns_ach = '''    linhas = [
        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],
        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}],
    ]
    if dl_url:
        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])'''
    src = _trocar(src, "btns_achados_2x2", old_btns_ach, new_btns_ach)

    # 5) Dica discreta de duracao (> 45s -> 30-40s ideal) na revisao Estoicismo
    old_prev = '''    extra_lines = []
    if job_data.get("trilha_info"):'''
    new_prev = '''    extra_lines = []
    try:
        dur_prev = _duracao_midia(caminho_out) if caminho_out and os.path.exists(caminho_out) else 0.0
    except Exception:
        dur_prev = 0.0
    if dur_prev > 45.0:
        extra_lines.append(f"⏱️ <i>Dica: vídeo com {int(round(dur_prev))}s. Entre 30–40s costuma segurar mais retenção e processar mais rápido.</i>")
    if job_data.get("trilha_info"):'''
    src = _trocar(src, "previa_dur_hint", old_prev, new_prev)

    src = _trocar(
        src,
        "previa_cap_limit",
        'res_vid = enviar_video_telegram(ADMIN_CHAT_ID, prev_path, caption=cap_prev, reply_markup=botoes)',
        'res_vid = enviar_video_telegram(ADMIN_CHAT_ID, prev_path, caption=cap_prev[:1020], reply_markup=botoes)',
    )

    # 6) Helper sendDocument + Diario Magnum TXT (20:00 BRT e /diario)
    old_after_env_priv = '''def enviar_video_telegram(chat_id, caminho_mp4, caption="", reply_markup=None):'''
    new_after_env_priv = '''def enviar_documento_txt_privado(caminho_txt, caption="", reply_markup=None):
    if not TELEGRAM_TOKEN or not ADMIN_CHAT_ID or not os.path.exists(caminho_txt):
        return {"ok": False, "description": "arquivo_ou_token_ausente"}
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendDocument"
    data = {
        "chat_id": str(ADMIN_CHAT_ID),
        "caption": (caption or "")[:1020],
        "parse_mode": "HTML",
    }
    if reply_markup:
        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    try:
        with open(caminho_txt, "rb") as f:
            r = requests.post(
                url,
                data=data,
                files={"document": (os.path.basename(caminho_txt), f, "text/plain; charset=utf-8")},
                timeout=60,
            )
        res = r.json()
        if not res.get("ok"):
            data.pop("parse_mode", None)
            data["caption"] = re.sub(r"</?(?:b|i|code|a|s)[^>]*>", "", data["caption"])
            with open(caminho_txt, "rb") as f:
                r2 = requests.post(
                    url,
                    data=data,
                    files={"document": (os.path.basename(caminho_txt), f, "text/plain; charset=utf-8")},
                    timeout=60,
                )
            res = r2.json()
        return res
    except Exception as exc:
        return {"ok": False, "description": _mascarar_segredo(exc)[:120]}


_DICAS_DIARIO_ROTATIVAS = [
    "Segunda: grave 1 reflexao de 30-40s olhando direto na lente. Comece pela frase mais forte.",
    "Terca: revise a bio do YouTube, Instagram e Facebook — todas apontando para t.me/achadosmagnum.",
    "Quarta: publique 1 Story com Sticker de Link da melhor oferta do dia e salve no Destaque Achados.",
    "Quinta: responda todos os comentarios no YouTube Studio e Meta Business Suite com pergunta aberta.",
    "Sexta: teste um gancho direto de 2 segundos ('Pare 30 segundos e escute isso'). Sem edicao externa.",
    "Sabado: escolha 2 metricas simples para anotar (retencao do video e cliques/vendas no afiliado).",
    "Domingo: leia suas notas da semana e escreva 3 linhas do que voce aprendeu para deixar registrado.",
]

_DIAS_SEMANA_PT = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]


def gerar_diario_txt(dt=None):
    dt = dt or agora_brt()
    slots = obter_slots_hoje()
    with STATE_LOCK:
        ult_short = ESTADO.get("ultimo_short", "-")
        ult_est = ESTADO.get("ultimo_estoico", "-")
        ult_erro = ESTADO.get("ultimo_erro", "nenhum")
    dia_pt = _DIAS_SEMANA_PT[dt.weekday() % 7]
    dica_dia = _DICAS_DIARIO_ROTATIVAS[dt.weekday() % 7]
    ofertas_h = slots.get("ofertas") or []
    comun_h = slots.get("comunidade") or []
    enq_ok = "sim" if slots.get("enquete") else "nao"
    linhas = [
        f"DIARIO MAGNUM — {dt.strftime('%d/%m/%Y')} ({dia_pt}) · {VERSAO}",
        "=" * 54,
        "",
        "1) RESUMO DO BOT HOJE",
        f"- Ofertas enviadas no canal: {len(ofertas_h)} (horarios: {ofertas_h or '-'})",
        f"- Mensagens de comunidade: {len(comun_h)} (horarios: {comun_h or '-'})",
        f"- Enquete 12h: {enq_ok}",
        f"- Ultimo Short Achados: {ult_short}",
        f"- Ultimo video Estoicismo: {ult_est}",
        f"- Ultimo erro: {ult_erro}",
        "",
        "2) CHECKLIST DO DIA",
        "[ ] Gravar/subir 1 video Estoicismo (30-40s, voz natural)",
        "[ ] Aprovar e postar usando Kits 1-Toque (YT, IG, FB, WA)",
        "[ ] Postar 1 oferta Achados (Story/Destaque IG + 1o comentario FB)",
        "[ ] Conferir comentarios no YouTube Studio e Meta Business Suite",
        "[ ] Responder pelo menos 1 comentario (gera entrega organica)",
        "",
        "3) METRICAS MANUAIS (preencher a noite)",
        "- YouTube Shorts: ___ views | ___ curtidas | ___ salvos | ___ coment.",
        "- Instagram Reels: ___ views | ___ curtidas | ___ coment.",
        "- Facebook Pagina: ___ views | ___ movimentacao | ___ coment.",
        "- Telegram / WhatsApp cliques: ___",
        "- Vendas / comissao afiliado (R$): ___",
        "",
        "4) SUGESTAO DO DIA (R$ 0,00)",
        f"- {dica_dia}",
        "",
        "5) NOTAS E HISTORIA (registro para os filhos / Samsung Notes)",
        "- O que funcionou hoje: ",
        "- O que ajustar amanha: ",
        "- Pensamento do dia: ",
        "",
        "Canal central: https://t.me/achadosmagnum",
    ]
    return "\\n".join(linhas)


def enviar_diario_noturno(forcar=False):
    slots = obter_slots_hoje()
    if slots.get("diario") and not forcar:
        return False
    dt = agora_brt()
    conteudo = gerar_diario_txt(dt)
    nome_arq = f"diario_magnum_{dt.strftime('%Y-%m-%d')}.txt"
    caminho = os.path.join("/tmp", nome_arq)
    ok_doc = False
    ok_txt = False
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(conteudo)
        res_doc = enviar_documento_txt_privado(
            caminho,
            caption=(
                f"📓 <b>Diário Magnum — {dt.strftime('%d/%m/%Y')}</b>\\n"
                "<i>Arquivo .TXT pronto para salvar ou arquivar. Abaixo segue o bloco para copiar em 1 toque no Samsung Notes.</i>"
            ),
        )
        ok_doc = bool(res_doc.get("ok"))
    except Exception as exc:
        registrar_ultimo_erro(f"Diario TXT arq: {_mascarar_segredo(exc)[:100]}")
    finally:
        if os.path.exists(caminho):
            try:
                os.remove(caminho)
            except Exception:
                pass
    res_msg = enviar_mensagem_privada(
        f"📋 <b>Samsung Notes (1 toque copia):</b>\\n<code>{_esc(conteudo[:3800])}</code>"
    )
    ok_txt = bool(res_msg.get("ok"))
    if (ok_doc or ok_txt) and not forcar:
        slots["diario"] = True
        salvar_slots_hoje(slots)
    return ok_doc or ok_txt


def enviar_video_telegram(chat_id, caminho_mp4, caption="", reply_markup=None):'''
    src = _trocar(src, "diario_helpers", old_after_env_priv, new_after_env_priv)

    # 7) Scheduler: troca Pauta Pos-Almoco (13:41) por Diario TXT (20:00 BRT)
    old_almoco_blk = '''    if (hora > HORA_ALMOCO or (hora == HORA_ALMOCO and minuto >= MINUTO_ALMOCO)) and not slots.get("almoco"):
        termo_v = random.choice(TERMOS_OFERTA)
        enviar_mensagem_privada(
            f"🎬 <b>Pauta Pós-Almoço ({_esc(INSTAGRAM_VITRINE)})</b>\\n"
            f"Tema sugerido: <b>{_esc(termo_v)}</b>\\n"
            "• Gancho (0–2s): \\"Pare de pagar caro nisso antes de ver esse achado\\"\\n"
            "• Tela: preço real na cara + para quem serve\\n"
            "• CTA: \\"Link na bio e no Telegram @achadosmagnum\\"\\n"
            "• CONAR: marcar parceria paga / #publicidade"
        )
        slots["almoco"] = True
        salvar_slots_hoje(slots)
        executou_algo = True'''
    new_diario_blk = '''    if (hora > HORA_DIARIO or (hora == HORA_DIARIO and minuto >= MINUTO_DIARIO)) and not slots.get("diario"):
        if enviar_diario_noturno():
            executou_algo = True'''
    src = _trocar(src, "scheduler_diario", old_almoco_blk, new_diario_blk)

    # 8) Comando manual /diario + ajuda atualizada
    old_cmd_resumo = '''    if low.startswith("/resumo"):
        enviar_resumo_domingo(forcar=True)
        return'''
    new_cmd_resumo = '''    if low.startswith("/diario"):
        enviar_diario_noturno(forcar=True)
        return

    if low.startswith("/resumo"):
        enviar_resumo_domingo(forcar=True)
        return'''
    src = _trocar(src, "cmd_diario", old_cmd_resumo, new_cmd_resumo)

    old_help_line = '''            "• <code>/resumo</code> — prévia do resumo semanal\\n"'''
    new_help_line = '''            "• <code>/diario</code> — gera o Diário Magnum TXT (Samsung Notes) agora\\n"
            "• <code>/resumo</code> — prévia do resumo semanal\\n"'''
    src = _trocar(src, "help_diario", old_help_line, new_help_line)

    # 9) /health flags
    src = _trocar(
        src,
        "health_flags",
        "preview_tg=480p | kits_1toque=on",
        "preview_tg=480p | kits_1toque=on | link_af_kit=on | almoco=off | diario_20h=on | cine_vig=on | logo_dom=on",
    )
    src = _trocar(
        src,
        "health_almoco",
        'f"Gatilho pos-almoco: 13:41 BRT (enviado={slots.get(\'almoco\', False)})",',
        'f"Diario TXT 20:00 BRT: enviado={slots.get(\'diario\', False)} | Pauta almoco: desativada",',
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_6()
    final_src = _aplicar_patches_v15_10(base_src)
    with open(OUT_V15_10, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.10 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.10 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_10}
    exec(compile(final_src, OUT_V15_10, "exec"), ns)


if __name__ == "__main__":
    _main()
