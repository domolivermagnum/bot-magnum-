# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.15 (encadeado na base imutavel 531f82f)
# ==============================================================================
# Evolucao cirurgica sobre v15.11 (logo pos-punch-in, vinheta, diario 20h):
#   - YouTube separado: @domoliverestoicismo vs @achadosmagnum (aviso anti-mix).
#   - Kit TikTok (@dom.oliver7) restaurado nos dois paineis com lembrete de
#     pasta/playlist separada (Estoicismo vs Achados Magnum; zero edicao no TT).
#   - Kit LinkedIn EXCLUSIVO no painel Estoicismo (zero propaganda, zero
#     #publicidade e zero links externos no corpo do post).
#   - 1o COMENTARIO UNIFICADO em 1 unico lugar (TODOS os 6 Kits de Estoicismo
#     + botao do painel aprovado):
#       [Pergunta do video] + "Se fez sentido, manda pra quem precisa ouvir."
#       + suas redes (YT/IG/TT) + Achados (ofertas): t.me/achadosmagnum
#     1 unico bloco <code> + 1 unico botao "📋 Copiar 1º Comentário" (<= 250).
#   - Logo pos-pi, vinheta, diario 20h, link afiliado inteiro, API discreta,
#     audio -14 LUFS / -27 dB e CONTAS_ISOLADAS 100% INTACTOS!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "531f82f"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "203283c19b14912b1f1e3c8751e0360c2a38ff3cd612577dd37d669d29d5ee10"
CACHE_BASE = "/tmp/_magnum_v15_11_launcher.py"
OUT_V15_11 = "/tmp/bot_magnum_v15_11.py"
OUT_V15_15 = "/tmp/bot_magnum_v15_15.py"


def _baixar_e_gerar_v15_11():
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
    with open(OUT_V15_11, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.15 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_15(src):
    # 1) Versao
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-26-v15.11"',
        'VERSAO = "2026-12-26-v15.15"',
    )

    # 2) URLs separadas + helper unico do 1o Comentario (pergunta + envio + redes + Achados TG)
    old_urls = 'YOUTUBE_STUDIO_URL = "https://studio.youtube.com/"'
    new_urls = (
        'YOUTUBE_STUDIO_URL = "https://studio.youtube.com/"\n'
        'YOUTUBE_ESTOICO_URL = "https://youtube.com/@domoliverestoicismo"\n'
        'YOUTUBE_ACHADOS_URL = "https://youtube.com/@achadosmagnum"\n'
        'LINKEDIN_FEED_URL = "https://www.linkedin.com/feed/"\n'
        'CHAMADA_SHARE_ESTOICO = "Se fez sentido, manda pra quem precisa ouvir."\n'
        'PERGUNTA_PADRAO_ESTOICO = "Qual parte mais bateu em você hoje?"\n'
        'REDES_1_COMENTARIO_ESTOICO = (\n'
        '    "YouTube: @domoliverestoicismo\\n"\n'
        '    "Instagram: @dom_oliver_7\\n"\n'
        '    "TikTok: @dom.oliver7\\n"\n'
        '    "Achados (ofertas): t.me/achadosmagnum"\n'
        ')\n'
        '\n'
        '\n'
        'def _montar_1_comentario_estoico(com_fix=""):\n'
        '    base_redes = _limpar_contas_isoladas_texto(REDES_1_COMENTARIO_ESTOICO)\n'
        '    pergunta = _limpar_contas_isoladas_texto(com_fix or "").replace("\\r", " ").strip()\n'
        '    pergunta = re.sub(r"[ \\t]{2,}", " ", pergunta)\n'
        '    if not pergunta:\n'
        '        pergunta = PERGUNTA_PADRAO_ESTOICO\n'
        '    rodape = f"{CHAMADA_SHARE_ESTOICO}\\n\\n{base_redes}"\n'
        '    full = f"{pergunta}\\n\\n{rodape}"\n'
        '    if len(full) <= 250:\n'
        '        return full, full\n'
        '    disp = 250 - len(rodape) - 2\n'
        '    if disp >= 18:\n'
        '        corte = pergunta[:disp - 3].rsplit(" ", 1)[0].strip()\n'
        '        p_curta = (corte if corte else pergunta[:disp - 3]).rstrip(".,;:-") + "..."\n'
        '        return f"{p_curta}\\n\\n{rodape}"[:250], full\n'
        '    return rodape[:250], full'
    )
    src = _trocar(src, "urls_e_helper_com", old_urls, new_urls)

    # 3) Achados Magnum — YouTube @achadosmagnum com aviso anti-mistura
    old_ach_yt = (
        '            return ("▶️ YouTube Shorts (Achados Magnum)", YOUTUBE_STUDIO_URL, {\n'
        '                "titulo": titulo_yt,\n'
        '                "texto": _montar_limite_preservando_rodape(titulo_yt, f"{bloco_preco}{corpo_ach}".strip(), rodape_yt, 3400),\n'
        '                "copy_label": "📋 Copiar Título",\n'
        '                "copy_val": _copy_seguro(titulo_yt, "Achados Magnum #shorts"),\n'
        '                "link_afiliado": link_of,\n'
        '                "link_label": "📋 Copiar Link Afiliado",\n'
        '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n'
        '                "dica": "No YouTube Shorts o link da descrição/comentário não é clicável — use o link clicável do perfil/bio (t.me/achadosmagnum) e Vídeo Relacionado.",\n'
        '            })'
    )
    new_ach_yt = (
        '            return ("▶️ YouTube Shorts (@achadosmagnum)", YOUTUBE_ACHADOS_URL, {\n'
        '                "titulo": titulo_yt,\n'
        '                "texto": _montar_limite_preservando_rodape(titulo_yt, f"{bloco_preco}{corpo_ach}".strip(), rodape_yt, 3400),\n'
        '                "copy_label": "📋 Copiar Título",\n'
        '                "copy_val": _copy_seguro(titulo_yt, "Achados Magnum #shorts"),\n'
        '                "link_afiliado": link_of,\n'
        '                "link_label": "📋 Copiar Link Afiliado",\n'
        '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n'
        '                "dica": "⚠️ CANAL DE PROPAGANDA: confira se está logado em @achadosmagnum (NUNCA misture com @domoliverestoicismo). No Shorts o link clicável fica na bio (t.me/achadosmagnum).",\n'
        '            })'
    )
    src = _trocar(src, "ach_yt_sep", old_ach_yt, new_ach_yt)

    # 4) Achados Magnum — TikTok com aviso de pasta/playlist separada
    old_ach_tt = (
        '        if rede == "tt":\n'
        '            curto = f"{titulo_raw[:95]} {tags} {mencoes}".strip()\n'
        '            return ("🎵 TikTok (@dom.oliver7)", TIKTOK_PERFIL_URL, {\n'
        '                "titulo": "",\n'
        '                "texto": curto[:1950].strip(),\n'
        '                "copy_label": "📋 Copiar TikTok",\n'
        '                "copy_val": _copy_seguro(curto, "Achados Magnum #publicidade"),\n'
        '                "link_afiliado": link_of,\n'
        '                "link_label": "📋 Copiar Link Afiliado",\n'
        '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n'
        '                "dica": "No TikTok: toque em +, escolha o vídeo da galeria, cole e publique.",\n'
        '            })'
    )
    new_ach_tt = (
        '        if rede == "tt":\n'
        '            curto = f"{titulo_raw[:95]} {tags} {mencoes}".strip()\n'
        '            return ("🎵 TikTok @dom.oliver7 (Pasta: Achados)", TIKTOK_PERFIL_URL, {\n'
        '                "titulo": "",\n'
        '                "texto": curto[:1950].strip(),\n'
        '                "copy_label": "📋 Copiar TikTok",\n'
        '                "copy_val": _copy_seguro(curto, "Achados Magnum #publicidade"),\n'
        '                "link_afiliado": link_of,\n'
        '                "link_label": "📋 Copiar Link Afiliado",\n'
        '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n'
        '                "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app) e salve na pasta/playlist \'Achados Magnum\' (separada de Estoicismo!). Link clicável na bio: t.me/achadosmagnum.",\n'
        '            })'
    )
    src = _trocar(src, "ach_tt_pasta", old_ach_tt, new_ach_tt)

    # 5) Estoicismo — YouTube @domoliverestoicismo, TikTok pasta, LinkedIn (SO
    #    Estoicismo, zero propaganda/links no corpo) + 1o comentario UNIFICADO em TODOS
    old_est_all = (
        '    com_fix = _limpar_contas_isoladas_texto(job.get("comentario_fixado") or "")\n'
        '    rodape_full = f"{cred}\\n\\n{rodape_base}".strip() if cred else rodape_base\n'
        '\n'
        '    titulo_yt = titulo_raw[:88].strip()\n'
        '    if "#shorts" not in titulo_yt.lower():\n'
        '        titulo_yt = f"{titulo_yt} #shorts"\n'
        '    titulo_yt = titulo_yt[:98].strip()\n'
        '\n'
        '    if rede == "yt":\n'
        '        return ("▶️ YouTube Shorts (Dom Oliver | Estoicismo)", YOUTUBE_STUDIO_URL, {\n'
        '            "titulo": titulo_yt,\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 3400),\n'
        '            "copy_label": "📋 Copiar Título",\n'
        '            "copy_val": _copy_seguro(titulo_yt, "Dom Oliver | Estoicismo #shorts"),\n'
        '            "comentario": com_fix,\n'
        '            "dica": "No YouTube Studio: toque em +, escolha o vídeo, cole o Título em cima e a Descrição embaixo.",\n'
        '        })\n'
        '    if rede == "ig":\n'
        '        return ("📸 Instagram Reels (@dom_oliver_7)", INSTAGRAM_PERFIL_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 2150),\n'
        '            "copy_label": "📋 Copiar @ e Tags",\n'
        '            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),\n'
        '            "comentario": com_fix,\n'
        '            "dica": "No IG: ative Compartilhar no Facebook para postar nos dois juntos. Nunca marque contas isoladas.",\n'
        '        })\n'
        '    if rede == "fb":\n'
        '        return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 1950),\n'
        '            "copy_label": "📋 Copiar @ e Tags",\n'
        '            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),\n'
        '            "comentario": com_fix,\n'
        '            "dica": "Na Página: escolha o vídeo, cole o texto acima e publique.",\n'
        '        })\n'
        '    if rede == "tt":\n'
        '        curto_tt = f"{titulo_raw[:95]} {rodape_base}".strip()\n'
        '        txt_tt = f"{curto_tt}\\n\\n{cred}".strip() if cred else curto_tt\n'
        '        return ("🎵 TikTok (@dom.oliver7)", TIKTOK_PERFIL_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": txt_tt[:1950].strip(),\n'
        '            "copy_label": "📋 Copiar TikTok",\n'
        '            "copy_val": _copy_seguro(curto_tt, "Dom Oliver | Estoicismo #estoicismo"),\n'
        '            "dica": "No TikTok: toque em +, escolha o vídeo, cole e publique (sem site, sem auditoria!).",\n'
        '        })\n'
        '    resumo_wa = corpo[:240].strip()\n'
        '    txt_wa = _limpar_contas_isoladas_texto(\n'
        '        f"🏛️ {titulo_raw}\\n\\n{resumo_wa}\\n\\nInstagram: {INSTAGRAM_VITRINE}"\n'
        '    )[:1200]\n'
        '    return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {\n'
        '        "titulo": "",\n'
        '        "texto": txt_wa,\n'
        '        "copy_label": "📋 Copiar WhatsApp",\n'
        '        "copy_val": _copy_seguro(txt_wa, "Dom Oliver | Estoicismo"),\n'
        '        "dica": "Compartilhe o vídeo no Canal WhatsApp e cole o texto acima na legenda.",\n'
        '    })'
    )
    new_est_all = (
        '    com_fix = _limpar_contas_isoladas_texto(job.get("comentario_fixado") or "")\n'
        '    com_uni_copy, com_uni_full = _montar_1_comentario_estoico(com_fix)\n'
        '    rodape_full = f"{cred}\\n\\n{rodape_base}".strip() if cred else rodape_base\n'
        '\n'
        '    titulo_yt = titulo_raw[:88].strip()\n'
        '    if "#shorts" not in titulo_yt.lower():\n'
        '        titulo_yt = f"{titulo_yt} #shorts"\n'
        '    titulo_yt = titulo_yt[:98].strip()\n'
        '\n'
        '    if rede == "yt":\n'
        '        return ("▶️ YouTube Shorts (@domoliverestoicismo)", YOUTUBE_ESTOICO_URL, {\n'
        '            "titulo": titulo_yt,\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 3400),\n'
        '            "copy_label": "📋 Copiar Título",\n'
        '            "copy_val": _copy_seguro(titulo_yt, "Dom Oliver | Estoicismo #shorts"),\n'
        '            "comentario_unificado": com_uni_full,\n'
        '            "comentario_unificado_copy": com_uni_copy,\n'
        '            "dica": "⚠️ CANAL DE ESTOICISMO: confira se está em @domoliverestoicismo (NUNCA misture com @achadosmagnum). Após publicar, fixe o 1º Comentário pronto acima (tudo junto em 1 toque)!",\n'
        '        })\n'
        '    if rede == "ig":\n'
        '        return ("📸 Instagram Reels (@dom_oliver_7)", INSTAGRAM_PERFIL_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 2150),\n'
        '            "copy_label": "📋 Copiar @ e Tags",\n'
        '            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),\n'
        '            "comentario_unificado": com_uni_full,\n'
        '            "comentario_unificado_copy": com_uni_copy,\n'
        '            "dica": "No IG: ative Compartilhar no Facebook para postar nos dois juntos e fixe o 1º Comentário pronto logo após publicar. Nunca marque contas isoladas.",\n'
        '        })\n'
        '    if rede == "fb":\n'
        '        return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": _montar_limite_preservando_rodape(titulo_raw, corpo, rodape_full, 1950),\n'
        '            "copy_label": "📋 Copiar @ e Tags",\n'
        '            "copy_val": _copy_seguro(rodape_base, "#estoicismo #domoliver"),\n'
        '            "comentario_unificado": com_uni_full,\n'
        '            "comentario_unificado_copy": com_uni_copy,\n'
        '            "dica": "Na Página: escolha o vídeo, cole o texto acima, publique e fixe o 1º Comentário pronto.",\n'
        '        })\n'
        '    if rede == "tt":\n'
        '        curto_tt = f"{titulo_raw[:95]} {rodape_base}".strip()\n'
        '        txt_tt = f"{curto_tt}\\n\\n{cred}".strip() if cred else curto_tt\n'
        '        return ("🎵 TikTok @dom.oliver7 (Pasta: Estoicismo)", TIKTOK_PERFIL_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": txt_tt[:1950].strip(),\n'
        '            "copy_label": "📋 Copiar TikTok",\n'
        '            "copy_val": _copy_seguro(curto_tt, "Dom Oliver | Estoicismo #estoicismo"),\n'
        '            "comentario_unificado": com_uni_full,\n'
        '            "comentario_unificado_copy": com_uni_copy,\n'
        '            "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app), salve na pasta/playlist \'Estoicismo\' e cole o 1º Comentário pronto.",\n'
        '        })\n'
        '    if rede == "li":\n'
        '        tags_li_raw = [t for t in tags.split() if t.lower() not in ("#publicidade", "#shorts", "#achadosmagnum", "#ofertas")]\n'
        '        tags_li = " ".join(tags_li_raw[:5]).strip() or "#estoicismo #disciplina #lideranca #domoliver"\n'
        '        titulo_li = re.sub(r"\\s*#shorts\\b", "", titulo_raw, flags=re.IGNORECASE).strip()\n'
        '        corpo_li = re.sub(r"https?://\\S+|\\bt\\.me/\\S+|\\bwww\\.\\S+", "", corpo, flags=re.IGNORECASE)\n'
        '        corpo_li = re.sub(r"#publicidade\\b", "", corpo_li, flags=re.IGNORECASE)\n'
        '        corpo_li = re.sub(r"[ \\t]{2,}", " ", corpo_li).strip()\n'
        '        if len(corpo_li) > 1200:\n'
        '            corte_li = corpo_li[:1197].rsplit(" ", 1)[0].strip()\n'
        '            corpo_li = (corte_li if corte_li else corpo_li[:1197]) + "..."\n'
        '        rodape_li = f"{tags_li}\\n\\n{cred}".strip() if cred else tags_li\n'
        '        rodape_li = re.sub(r"https?://\\S+|\\bt\\.me/\\S+|#publicidade\\b", "", rodape_li, flags=re.IGNORECASE).strip()\n'
        '        txt_li = _montar_limite_preservando_rodape(titulo_li, corpo_li, rodape_li, 2600)\n'
        '        return ("💼 LinkedIn (Só Estoicismo)", LINKEDIN_FEED_URL, {\n'
        '            "titulo": "",\n'
        '            "texto": txt_li,\n'
        '            "copy_label": "📋 Copiar LinkedIn",\n'
        '            "copy_val": _copy_seguro(txt_li, "Dom Oliver | Estoicismo #estoicismo"),\n'
        '            "comentario_unificado": com_uni_full,\n'
        '            "comentario_unificado_copy": com_uni_copy,\n'
        '            "dica": "No LinkedIn (6.554 seguidores): SÓ Estoicismo, ZERO propaganda/Achados e ZERO link no corpo do post (protege o alcance). Publique o MP4 e cole o 1º Comentário pronto logo abaixo!",\n'
        '        })\n'
        '    resumo_wa = corpo[:240].strip()\n'
        '    txt_wa = _limpar_contas_isoladas_texto(\n'
        '        f"🏛️ {titulo_raw}\\n\\n{resumo_wa}\\n\\nInstagram: {INSTAGRAM_VITRINE}"\n'
        '    )[:1200]\n'
        '    return ("📣 Canal WhatsApp Magnum", CANAL_WHATSAPP_URL, {\n'
        '        "titulo": "",\n'
        '        "texto": txt_wa,\n'
        '        "copy_label": "📋 Copiar WhatsApp",\n'
        '        "copy_val": _copy_seguro(txt_wa, "Dom Oliver | Estoicismo"),\n'
        '        "comentario_unificado": com_uni_full,\n'
        '        "comentario_unificado_copy": com_uni_copy,\n'
        '        "dica": "Compartilhe o vídeo no Canal WhatsApp, cole o texto acima e use o 1º Comentário pronto se quiser mandar pergunta + suas redes juntas.",\n'
        '    })'
    )
    src = _trocar(src, "est_kits_v15_15", old_est_all, new_est_all)

    # 6) _enviar_kit_1toque — UM unico bloco <code> + UM unico botao 1-toque do 1o Comentario
    old_env_com = (
        '    com_txt = _limpar_contas_isoladas_texto(kit.get("comentario") or "")\n'
        '    if com_txt:\n'
        '        linhas.append([{"text": "📋 Copiar Comentário Fixado", "copy_text": {"text": _copy_seguro(com_txt)}}])'
    )
    new_env_com = (
        '    com_uni = _limpar_contas_isoladas_texto(kit.get("comentario_unificado") or "")\n'
        '    com_uni_copy = _limpar_contas_isoladas_texto(kit.get("comentario_unificado_copy") or "")\n'
        '    com_txt = ""\n'
        '    if com_uni:\n'
        '        enviar_mensagem_privada(\n'
        '            f"💬 <b>1º Comentário pronto (1 toque copia tudo):</b>\\n<code>{_esc(com_uni)}</code>"\n'
        '        )\n'
        '        if com_uni_copy and len(com_uni_copy) <= 250:\n'
        '            linhas.append([{"text": "📋 Copiar 1º Comentário", "copy_text": {"text": com_uni_copy}}])\n'
        '    else:\n'
        '        com_txt = _limpar_contas_isoladas_texto(kit.get("comentario") or "")\n'
        '        if com_txt:\n'
        '            linhas.append([{"text": "📋 Copiar Comentário Fixado", "copy_text": {"text": _copy_seguro(com_txt)}}])'
    )
    src = _trocar(src, "enviar_kit_com_unificado", old_env_com, new_env_com)

    # 7) Grade de botoes Estoicismo: YT|IG / FB|TT / LI|WA + Baixar MP4 + 1o Comentario unificado
    old_btn_est = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}],\n'
        '    ]\n'
        '    if dl_url:\n'
        '        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])\n'
        '    linhas.append([{"text": "📋 Copiar Resumo", "copy_text": {"text": copy_str}}])\n'
        '    com_txt = _limpar_contas_isoladas_texto(comentario_fixado or "")\n'
        '    if com_txt:\n'
        '        linhas.append([{"text": "📋 Copiar Comentário", "copy_text": {"text": _copy_seguro(com_txt)}}])'
    )
    new_btn_est = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"est_kit_tt:{job_id}"}],\n'
        '        [{"text": "💼 Kit LinkedIn", "callback_data": f"est_kit_li:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}],\n'
        '    ]\n'
        '    if dl_url:\n'
        '        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])\n'
        '    linhas.append([{"text": "📋 Copiar Resumo", "copy_text": {"text": copy_str}}])\n'
        '    com_uni_btn, _ = _montar_1_comentario_estoico(comentario_fixado or "")\n'
        '    if com_uni_btn:\n'
        '        linhas.append([{"text": "📋 Copiar 1º Comentário", "copy_text": {"text": com_uni_btn}}])'
    )
    src = _trocar(src, "btn_estoico_grade", old_btn_est, new_btn_est)

    # 8) Grade de botoes Achados Magnum: YT|IG / FB|TT / WA|Baixar MP4 (SEM LinkedIn!)
    old_btn_ach = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}],\n'
        '    ]\n'
        '    if dl_url:\n'
        '        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])'
    )
    new_btn_ach = (
        '    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}]\n'
        '    if dl_url:\n'
        '        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})\n'
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],\n'
        '        linha_wa,\n'
        '    ]'
    )
    src = _trocar(src, "btn_achados_grade", old_btn_ach, new_btn_ach)

    # 9) Roteamento do callback est_kit_li
    src = _trocar(
        src,
        "cb_est_kit_li",
        'if acao in ("est_kit_yt", "est_kit_ig", "est_kit_fb", "est_kit_tt", "est_kit_wa"):',
        'if acao in ("est_kit_yt", "est_kit_ig", "est_kit_fb", "est_kit_tt", "est_kit_wa", "est_kit_li"):',
    )

    # 10) Flags no /health
    src = _trocar(
        src,
        "health_flags_v15_15",
        "logo_dom=on(pos_pi)",
        "logo_dom=on(pos_pi) | yt_sep=on | tt_kit=on(pastas) | li_kit=on(estoico_only) | com_1toque=on",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_11()
    final_src = _aplicar_patches_v15_15(base_src)
    with open(OUT_V15_15, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.15 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.15 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_15}
    exec(compile(final_src, OUT_V15_15, "exec"), ns)


if __name__ == "__main__":
    _main()
