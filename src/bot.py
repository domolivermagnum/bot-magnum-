# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-27-v16.3 (encadeado na base imutavel 53afd4b)
# ==============================================================================
# Upgrade cirurgico (comunidade + distribuicao de propagandas em todas as redes):
#   1) Comunidade (@achadosmagnum): separa CANAIS DE OFERTAS (Telegram + WhatsApp
#      + Shorts @achadosmagnum) e divulga DOM OLIVER | ESTOICISMO (YT, IG @dom_oliver_7,
#      TikTok @dom.oliver7, Facebook, LinkedIn). Zero @dom.oliver_7. Zero linkedin/feed/.
#   2) Shorts de propaganda: adiciona botao Kit LinkedIn (ach_kit_li) com zero link
#      no corpo do post + link/#publicidade no 1o comentario. Corrige rotulo Kit Facebook.
#   3) Ofertas de foto/texto (4x/dia + busca manual): envia cartao no privado do admin
#      com 6 botoes de kit no formato de cada rede (YT, IG, FB, TT, LI, WA) + copiar link.
#   4) Tudo do v16.2 (auto_mod=on, /testepool, orq=v16(sub=5+rev), ai_pool=5p,
#      mem=turso_ok) e v15.18 (edge_wb_sync, ach_com=full_unificado, logo pos-pi) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "53afd4bdef10c46d60502ffc564de605488bb6dd"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_V16_2_SHA256 = "16b9cf9d679fe53620ba6a0b288ee79b507d8631f6a1c5fe406332e49ef05835"
BASE_FILE = "/tmp/_magnum_v16_2_launcher.py"
OUT_V16_3 = "/tmp/bot_magnum_v16_3.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.3 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_2():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.3-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_2_SHA256:
        raise RuntimeError(f"[v16.3 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.3 boot] falha ao expandir base v16.2:\n{proc.stdout}\n{proc.stderr}")
    v16_2_path = "/tmp/bot_magnum_v16_2.py"
    if not os.path.exists(v16_2_path):
        raise RuntimeError("[v16.3 boot] arquivo expandido /tmp/bot_magnum_v16_2.py nao encontrado.")
    with open(v16_2_path, "r", encoding="utf-8") as f:
        return f.read()


BLOCO_OFERTAS_KITS = r'''
ARQ_OFERTAS_KITS = "/tmp/magnum_ofertas_kits.json"
_MAX_OFERTAS_KITS = 25


def _registrar_oferta_kit(oferta):
    if not isinstance(oferta, dict):
        return ""
    oid = re.sub(r"[^A-Za-z0-9_-]", "", str(oferta.get("id") or ""))[:20]
    if not oid:
        oid = hashlib.md5(str(oferta.get("titulo") or time.time()).encode("utf-8", "ignore")).hexdigest()[:12]
    try:
        preco_val = oferta.get("preco")
        preco_fmt = str(oferta.get("preco_fmt") or (formatar_brl(preco_val) if preco_val else "")).strip()
    except Exception:
        preco_fmt = ""
    reg = {
        "id": oid,
        "titulo": str(oferta.get("titulo") or "Oferta Achados Magnum")[:180],
        "loja": str(oferta.get("loja") or "Loja oficial")[:60],
        "preco_fmt": preco_fmt,
        "desconto_pct": int(oferta.get("desconto_pct", 0) or 0),
        "link": str(oferta.get("link") or oferta.get("link_afiliado") or "").strip(),
        "ts": int(time.time()),
    }
    cache = _ler_json(ARQ_OFERTAS_KITS, {})
    if not isinstance(cache, dict):
        cache = {}
    cache[oid] = reg
    if len(cache) > _MAX_OFERTAS_KITS:
        ordenados = sorted(cache.items(), key=lambda kv: int((kv[1] or {}).get("ts", 0)))
        cache = dict(ordenados[-_MAX_OFERTAS_KITS:])
    _salvar_json(ARQ_OFERTAS_KITS, cache)
    return oid


def _montar_botoes_oferta_redes(oid, oferta):
    link_af = str((oferta or {}).get("link") or "").strip()
    linhas = [
        [
            {"text": "▶️ Kit YouTube", "callback_data": f"of_kit_yt:{oid}"},
            {"text": "📸 Kit Instagram", "callback_data": f"of_kit_ig:{oid}"},
        ],
        [
            {"text": "📘 Kit Facebook", "callback_data": f"of_kit_fb:{oid}"},
            {"text": "🎵 Kit TikTok", "callback_data": f"of_kit_tt:{oid}"},
        ],
        [
            {"text": "💼 Kit LinkedIn", "callback_data": f"of_kit_li:{oid}"},
            {"text": "📣 Kit WhatsApp", "callback_data": f"of_kit_wa:{oid}"},
        ],
    ]
    if link_af and len(link_af) <= 250:
        linhas.append([{"text": "📋 Copiar Link Afiliado", "copy_text": {"text": link_af}}])
    return {"inline_keyboard": linhas}


def _enviar_cartao_kits_oferta_admin(oferta, origem="ciclo"):
    oid = _registrar_oferta_kit(oferta)
    if not oid:
        return
    tit = _esc(str(oferta.get("titulo") or "Oferta")[:90])
    loja = _esc(str(oferta.get("loja") or ""))
    try:
        preco_txt = _esc(formatar_brl(oferta["preco"])) if oferta.get("preco") else _esc(str(oferta.get("preco_fmt") or ""))
    except Exception:
        preco_txt = ""
    cab = "📤 <b>Distribuir oferta nas outras redes</b>" if origem == "ciclo" else "📤 <b>Kits rápidos por rede</b>"
    info = " · ".join([p for p in [preco_txt, loja] if p])
    enviar_mensagem_privada(
        f"{cab}\n<b>{tit}</b>\n{info}\n<i>Toque na rede desejada para receber o texto pronto no formato certo (+ #publicidade e 1º comentário):</i>",
        reply_markup=_montar_botoes_oferta_redes(oid, oferta),
    )


def _enviar_kit_oferta_1toque(oid, oferta, rede):
    preco_fmt = str(oferta.get("preco_fmt") or "").strip()
    loja = str(oferta.get("loja") or "Loja oficial").strip()
    desc_pct = int(oferta.get("desconto_pct", 0) or 0)
    bloco_desc = f" ({desc_pct}% OFF)" if desc_pct >= 5 else ""
    fake_job = {
        "titulo": oferta.get("titulo") or "Oferta Achados Magnum",
        "descricao_ia": f"Achado selecionado na {loja}{bloco_desc}. Confira disponibilidade e frete para o seu CEP.",
        "hashtags": ["publicidade", "achadosmagnum", "ofertas", "promocao"],
        "oferta": {
            "link": oferta.get("link") or "",
            "preco_fmt": preco_fmt,
            "loja": loja,
            "desconto_pct": desc_pct,
        },
    }
    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal="achados")
    if kit.get("titulo"):
        enviar_mensagem_privada(f"<b>Título ({_esc(nome_rede)}):</b>\n<code>{_esc(kit['titulo'])}</code>")
    enviar_mensagem_privada(f"<code>{_esc(kit['texto'][:3800])}</code>")
    link_af = str(kit.get("link_afiliado") or "").strip()
    com_uni = _limpar_contas_isoladas_texto(kit.get("comentario_unificado") or "")
    com_uni_copy = _limpar_contas_isoladas_texto(kit.get("comentario_unificado_copy") or "")
    linhas = []
    if link_af and len(link_af) <= 250:
        linhas.append([{"text": kit.get("link_label") or "📋 Copiar Link Afiliado", "copy_text": {"text": link_af}}])
    linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]
    if len(kit["texto"]) <= 250 and kit["copy_val"] != kit["texto"]:
        linha_cop.append({"text": "📋 Copiar Texto", "copy_text": {"text": kit["texto"]}})
    linhas.append(linha_cop)
    if com_uni:
        enviar_mensagem_privada(
            f"💬 <b>1º Comentário COMPLETO (toque no bloco para copiar tudo):</b>\n<code>{_esc(com_uni)}</code>"
        )
        if com_uni_copy and len(com_uni_copy) <= 250:
            linhas.append([{"text": "📋 Copiar 1º Comentário", "copy_text": {"text": com_uni_copy}}])
    linhas.append([{"text": f"↗️ Abrir {nome_rede.split(' ', 1)[1].split(' (')[0]}", "url": url_app}])
    linhas.append([{"text": "↩️ Voltar às Redes", "callback_data": f"of_menu:{oid}"}])
    enviar_mensagem_privada(
        f"✅ <b>Kit de oferta pronto — {_esc(nome_rede)}</b>\n💡 {_esc(kit['dica'])}",
        reply_markup={"inline_keyboard": linhas},
    )
'''


def _aplicar_patches_v16_3(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.2"',
        'VERSAO = "2026-12-27-v16.3"',
        "VERSAO",
    )

    antigo_enquete = (
        '    (\n'
        '        "Você acompanha nossos vídeos curtos de teste e achados no @dom_oliver_7?",\n'
        '        ["Sim, já sigo lá", "Ainda não, vou conferir", "Prefiro só os links aqui"],\n'
        '    ),'
    )
    novo_enquete = (
        '    (\n'
        '        "Você já acompanha os vídeos de Estoicismo e os Shorts de achados nas nossas redes?",\n'
        '        ["Sim, já sigo", "Vou seguir o @domoliverestoicismo", "Quero só ofertas (TG/WhatsApp)"],\n'
        '    ),'
    )
    src = _sub_unico(src, antigo_enquete, novo_enquete, "enquete_comunidade_3")

    antigo_dicas = (
        'DICAS_COMUNIDADE = [\n'
        '    (\n'
        '        "📌 <b>Radar Achados Magnum</b>\\n"\n'
        '        "Aqui filtramos ofertas a partir de R$ 59 focando em utilidade real e procedência.\\n\\n"\n'
        '        f"🎥 Veja análises rápidas e bastidores no Instagram: {INSTAGRAM_VITRINE}\\n"\n'
        '        f"📲 Espelho WhatsApp: {CANAL_WHATSAPP_URL}"\n'
        '    ),\n'
        '    (\n'
        '        "💡 <b>Dica de compra inteligente</b>\\n"\n'
        '        "Antes de clicar em qualquer promoção, confira sempre se o vendedor é oficial ou bem avaliado e se o frete compensa para o seu CEP.\\n\\n"\n'
        '        f"🔎 Precisa de algo específico? Peça no nosso canal ou confira os vídeos no {INSTAGRAM_VITRINE}"\n'
        '    ),\n'
        ']'
    )
    novo_dicas = (
        'DICAS_COMUNIDADE = [\n'
        '    (\n'
        '        "📌 <b>Radar Achados Magnum</b>\\n"\n'
        '        "Aqui filtramos ofertas a partir de R$ 59 focando em utilidade real e procedência.\\n\\n"\n'
        '        "🛒 <b>Canais de ofertas (links diretos):</b>\\n"\n'
        '        f"• Telegram: {CANAL_TELEGRAM_URL}\\n"\n'
        '        f"• WhatsApp: {CANAL_WHATSAPP_URL}\\n"\n'
        '        "• Shorts de achados: https://youtube.com/@achadosmagnum\\n\\n"\n'
        '        "🏛️ <b>Dom Oliver | Estoicismo (vídeos e reflexões):</b>\\n"\n'
        '        "• YouTube: https://youtube.com/@domoliverestoicismo\\n"\n'
        '        f"• Instagram: {INSTAGRAM_VITRINE}\\n"\n'
        '        f"• TikTok: {TIKTOK_PRINCIPAL} (pastas separadas)\\n"\n'
        '        "• Facebook: https://www.facebook.com/share/1E8MDm4Rz7/\\n"\n'
        '        "• LinkedIn: Dom Oliver"\n'
        '    ),\n'
        '    (\n'
        '        "💡 <b>Dica de compra inteligente</b>\\n"\n'
        '        "Antes de clicar em qualquer promoção, confira sempre se o vendedor é oficial ou bem avaliado e se o frete compensa para o seu CEP.\\n\\n"\n'
        '        "🛒 <b>Canais de ofertas:</b>\\n"\n'
        '        f"• Telegram: {CANAL_TELEGRAM_URL}\\n"\n'
        '        f"• WhatsApp: {CANAL_WHATSAPP_URL}\\n"\n'
        '        "• Shorts de achados: https://youtube.com/@achadosmagnum\\n\\n"\n'
        '        "🏛️ <b>Conheça também Dom Oliver | Estoicismo:</b>\\n"\n'
        '        "• YouTube: https://youtube.com/@domoliverestoicismo\\n"\n'
        '        f"• Instagram: {INSTAGRAM_VITRINE}\\n"\n'
        '        f"• TikTok: {TIKTOK_PRINCIPAL} (pastas separadas)\\n"\n'
        '        "• Facebook: https://www.facebook.com/share/1E8MDm4Rz7/\\n"\n'
        '        "• LinkedIn: Dom Oliver"\n'
        '    ),\n'
        ']'
    )
    src = _sub_unico(src, antigo_dicas, novo_dicas, "dicas_comunidade")

    src = _sub_unico(
        src,
        '            return ("📘 Facebook (Página Estoicismo)", FACEBOOK_ESTOICO_URL, {',
        '            return ("📘 Facebook (Achados Magnum)", FACEBOOK_ESTOICO_URL, {',
        "ach_fb_rotulo",
    )

    ancora_ach_wa = '        partes_wa = [f"🔥 {titulo_raw}"]'
    ramo_ach_li = (
        '        if rede == "li":\n'
        '            titulo_li = re.sub(r"\\s*#shorts\\b", "", titulo_raw, flags=re.IGNORECASE).strip()\n'
        '            corpo_li = re.sub(r"https?://\\S+|\\bt\\.me/\\S+|\\bwww\\.\\S+", "", corpo_ach, flags=re.IGNORECASE)\n'
        '            corpo_li = re.sub(r"[ \\t]{2,}", " ", corpo_li).strip()\n'
        '            linha_info_li = f"Referência: {preco_of} ({loja_of}{info_desc_com})" if preco_of else f"Loja: {loja_of}"\n'
        '            rodape_li = "Link oficial no 1º comentário.\\n#publicidade #achadosmagnum #custobeneficio"\n'
        '            txt_li = _limpar_contas_isoladas_texto(\n'
        '                _montar_limite_preservando_rodape(titulo_li, f"{linha_info_li}\\n\\n{corpo_li}".strip(), rodape_li, 2600)\n'
        '            )\n'
        '            return ("💼 LinkedIn (Achados Magnum)", LINKEDIN_FEED_URL, {\n'
        '                "titulo": "",\n'
        '                "texto": txt_li,\n'
        '                "copy_label": "📋 Copiar LinkedIn",\n'
        '                "copy_val": _copy_seguro(txt_li, "Achados Magnum #publicidade"),\n'
        '                "link_afiliado": link_of,\n'
        '                "link_label": "📋 Copiar Link Afiliado (1º Com.!)",\n'
        '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n'
        '                "comentario_unificado": com_ach_raw,\n'
        '                "comentario_unificado_copy": com_ach_copy,\n'
        '                "dica": "No LinkedIn: ZERO link no corpo (protege alcance). Cole o texto acima e fixe o 1º Comentário pronto com o link + #publicidade.",\n'
        '            })\n'
        + ancora_ach_wa
    )
    src = _sub_unico(src, ancora_ach_wa, ramo_ach_li, "ach_kit_li_ramo")

    src = _sub_unico(
        src,
        "def montar_botoes_estoico_revisao(job_id, comentario_fixado=\"\"):",
        BLOCO_OFERTAS_KITS + "\n\ndef montar_botoes_estoico_revisao(job_id, comentario_fixado=\"\"):",
        "bloco_ofertas_kits",
    )

    antigo_ach_kb = (
        '    linha_wa = [{"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}]\n'
        '    if dl_url:\n'
        '        linha_wa.append({"text": "⬇️ Baixar MP4", "url": dl_url})\n'
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],\n'
        '        linha_wa,\n'
        '    ]'
    )
    novo_ach_kb = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],\n'
        '        [{"text": "💼 Kit LinkedIn", "callback_data": f"ach_kit_li:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}],\n'
        '    ]\n'
        '    if dl_url:\n'
        '        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])'
    )
    src = _sub_unico(src, antigo_ach_kb, novo_ach_kb, "ach_kb_linkedin")

    antigo_cb = '    if acao in ("ach_kit_yt", "ach_kit_ig", "ach_kit_fb", "ach_kit_tt", "ach_kit_wa"):'
    novo_cb = (
        '    if acao == "of_menu":\n'
        '        cache_of = _ler_json(ARQ_OFERTAS_KITS, {}); of_reg = cache_of.get(job_id)\n'
        '        if not of_reg:\n'
        '            enviar_mensagem_privada("⚠️ Oferta expirada do cache. Use a última oferta postada."); return\n'
        '        _enviar_cartao_kits_oferta_admin(of_reg, origem="menu"); return\n'
        '    if acao in ("of_kit_yt", "of_kit_ig", "of_kit_fb", "of_kit_tt", "of_kit_li", "of_kit_wa"):\n'
        '        cache_of = _ler_json(ARQ_OFERTAS_KITS, {}); of_reg = cache_of.get(job_id)\n'
        '        if not of_reg:\n'
        '            enviar_mensagem_privada("⚠️ Oferta expirada do cache. Aguarde a próxima oferta ou faça uma nova busca."); return\n'
        '        _enviar_kit_oferta_1toque(job_id, of_reg, acao.rsplit("_", 1)[1]); return\n'
        '    if acao in ("ach_kit_yt", "ach_kit_ig", "ach_kit_fb", "ach_kit_tt", "ach_kit_wa", "ach_kit_li"):'
    )
    src = _sub_unico(src, antigo_cb, novo_cb, "cb_ach_li_e_of_kits")

    src = _sub_unico(
        src,
        '                registrar_semanal(oferta["loja"])\n'
        '                executou_algo = True',
        '                registrar_semanal(oferta["loja"])\n'
        '                executou_algo = True\n'
        '                try:\n'
        '                    _enviar_cartao_kits_oferta_admin(oferta, origem="ciclo")\n'
        '                except Exception as _exc_of:\n'
        '                    print(f"[v16.3] cartao_kits_oferta: {_exc_of}", flush=True)',
        "ciclo_cartao_kits",
    )

    src = _sub_unico(
        src,
        '            enviar_telegram_oferta(ADMIN_CHAT_ID, card, item.get("imagem", ""), botoes)',
        '            enviar_telegram_oferta(ADMIN_CHAT_ID, card, item.get("imagem", ""), botoes)\n'
        '            try:\n'
        '                _enviar_cartao_kits_oferta_admin(item, origem="manual")\n'
        '            except Exception:\n'
        '                pass',
        "manual_cartao_kits",
    )

    src = _sub_unico(
        src,
        "| auto_mod=on\",",
        "| auto_mod=on | com_canais=v16.3 | ach_li=on | of_kits=6p\",",
        "health_v16_3",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_2()
    final_src = _aplicar_patches_v16_3(base_src)
    with open(OUT_V16_3, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v16.3 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.3 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_3}
    exec(compile(final_src, OUT_V16_3, "exec"), ns)


if __name__ == "__main__":
    _main()
