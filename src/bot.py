# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.17 (encadeado na base imutavel b22f722)
# ==============================================================================
# Unificacao limpa do 1o Comentario (zero confusao, zero link cortado!):
#   - ACHADOS MAGNUM (5 Kits): Oferta + Link de afiliado INTEIRO + Telegram +
#     WhatsApp + TODAS as redes (YT @achadosmagnum / Estoicismo / IG / TT) +
#     #publicidade em UM UNICO bloco <code> (1 toque copia tudo inteiro!).
#     Remove blocos/botoes duplicados de link e Telegram que confundiam!
#   - ESTOICISMO (6 Kits): Pergunta + chamada de envio + Telegram (Achados) +
#     WhatsApp + YT / IG / TT em UM UNICO bloco <code> (1 toque copia tudo!).
#   - Seguranca copy_text: nunca gera botao truncado (> 250 chars) que corte
#     link de afiliado; mantem botao curto de Link Afiliado (Story) se <= 250.
#   - Video Achados (voz 0%, sanitizador, 4 atos, Ken Burns, preco riscado),
#     Estoicismo (logo pos-pi, vinheta), diario 20h e CONTAS_ISOLADAS INTACTOS!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "b22f722"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "f701d9cce569ba8ce2ebd36194d11f7030620ac31cbe11a8020a815c675203cb"
CACHE_BASE = "/tmp/_magnum_v15_16_launcher.py"
OUT_V15_16 = "/tmp/bot_magnum_v15_16.py"
OUT_V15_17 = "/tmp/bot_magnum_v15_17.py"


def _baixar_e_gerar_v15_16():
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
    with open(OUT_V15_16, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.17 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_17(src):
    # 1) Versao
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-26-v15.16"',
        'VERSAO = "2026-12-26-v15.17"',
    )

    # 2) Inclui WhatsApp no bloco unificado do Estoicismo (tudo junto!)
    old_redes_est = (
        'REDES_1_COMENTARIO_ESTOICO = (\n'
        '    "YouTube: @domoliverestoicismo\\n"\n'
        '    "Instagram: @dom_oliver_7\\n"\n'
        '    "TikTok: @dom.oliver7\\n"\n'
        '    "Achados (ofertas): t.me/achadosmagnum"\n'
        ')'
    )
    new_redes_est = (
        'REDES_1_COMENTARIO_ESTOICO = (\n'
        '    "Telegram (Achados): t.me/achadosmagnum\\n"\n'
        '    f"WhatsApp: {CANAL_WHATSAPP_URL}\\n"\n'
        '    "YouTube: @domoliverestoicismo\\n"\n'
        '    "Instagram: @dom_oliver_7\\n"\n'
        '    "TikTok: @dom.oliver7"\n'
        ')'
    )
    src = _trocar(src, "redes_est_com_wa", old_redes_est, new_redes_est)

    # 3) _montar_1_comentario_estoico: NUNCA corta link no botao copy_text
    old_fn_est = (
        '    if len(full) <= 250:\n'
        '        return full, full\n'
        '    disp = 250 - len(rodape) - 2\n'
        '    if disp >= 18:\n'
        '        corte = pergunta[:disp - 3].rsplit(" ", 1)[0].strip()\n'
        '        p_curta = (corte if corte else pergunta[:disp - 3]).rstrip(".,;:-") + "..."\n'
        '        return f"{p_curta}\\n\\n{rodape}"[:250], full\n'
        '    return rodape[:250], full'
    )
    new_fn_est = (
        '    if len(full) <= 250:\n'
        '        return full, full\n'
        '    # Nao corta URL de WhatsApp/redes: vazio no botao -> usuario toca no bloco <code> inteiro\n'
        '    return "", full'
    )
    src = _trocar(src, "fn_est_no_cut", old_fn_est, new_fn_est)

    # 4) ACHADOS MAGNUM — 1o Comentario COMPLETO (Oferta + Link Afiliado + Telegram + WhatsApp + Redes + #publicidade)
    old_com_ach = (
        '        linha_of_com = f"Oferta conferida: {preco_of} ({loja_of}{info_desc_com})" if preco_of else f"Oferta conferida ({loja_of})"\n'
        '        com_ach_raw = _limpar_contas_isoladas_texto(\n'
        '            f"{linha_of_com}\\nMais achados 24h: t.me/achadosmagnum\\n#publicidade"\n'
        '        )\n'
        '        com_ach_copy = com_ach_raw[:250]'
    )
    new_com_ach = (
        '        linha_of_com = f"🔥 Oferta conferida: {preco_of} ({loja_of}{info_desc_com})" if preco_of else f"🔥 Oferta conferida ({loja_of})"\n'
        '        bloco_link_com = f"\\n🛒 Link: {link_of}" if link_of else ""\n'
        '        com_ach_raw = _limpar_contas_isoladas_texto(\n'
        '            f"{linha_of_com}{bloco_link_com}\\n\\n"\n'
        '            "Telegram: t.me/achadosmagnum\\n"\n'
        '            f"WhatsApp: {CANAL_WHATSAPP_URL}\\n"\n'
        '            "YouTube: @achadosmagnum\\n"\n'
        '            "Estoicismo: @domoliverestoicismo\\n"\n'
        '            "Instagram: @dom_oliver_7\\n"\n'
        '            "TikTok: @dom.oliver7\\n\\n"\n'
        '            "#publicidade"\n'
        '        )\n'
        '        # So ativa botao copy_text se couber INTEIRO sem cortar link de afiliado\n'
        '        com_ach_copy = com_ach_raw if len(com_ach_raw) <= 250 else ""'
    )
    src = _trocar(src, "com_ach_completo", old_com_ach, new_com_ach)

    # 5) _enviar_kit_1toque — remove blocos duplicados e deixa UM unico bloco limpo pro 1o Comentario!
    old_env = (
        '    link_af = str(kit.get("link_afiliado") or "").strip()\n'
        '    if link_af:\n'
        '        enviar_mensagem_privada(\n'
        '            f"🔗 <b>Link de afiliado (inteiro, 1 toque copia):</b>\\n<code>{_esc(link_af)}</code>"\n'
        '        )\n'
        '\n'
        '    linhas = []\n'
        '    if link_af and len(link_af) <= 250:\n'
        '        linhas.append([{\n'
        '            "text": kit.get("link_label") or "📋 Copiar Link Afiliado",\n'
        '            "copy_text": {"text": link_af},\n'
        '        }])\n'
        '    canal_tg = str(kit.get("canal_tg_url") or "").strip()\n'
        '    if canal_tg and len(canal_tg) <= 250:\n'
        '        linhas.append([{\n'
        '            "text": "📋 Copiar Link Canal Telegram",\n'
        '            "copy_text": {"text": canal_tg},\n'
        '        }])\n'
        '\n'
        '    linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]\n'
        '    if len(kit["texto"]) <= 250 and kit["copy_val"] != kit["texto"]:\n'
        '        linha_cop.append({"text": "📋 Copiar Texto", "copy_text": {"text": kit["texto"]}})\n'
        '    linhas.append(linha_cop)\n'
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
        '            linhas.append([{"text": "📋 Copiar Comentário Fixado", "copy_text": {"text": _copy_seguro(com_txt)}}])\n'
        '    linha_nav = [{"text": f"↗️ Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}]\n'
        '    dl_url = _url_download_estoico(job_id)\n'
        '    if dl_url:\n'
        '        linha_nav.append({"text": "⬇️ Baixar MP4", "url": dl_url})\n'
        '    linhas.append(linha_nav)\n'
        '    voltar_cb = f"ach_apr:{job_id}" if canal == "achados" else f"est_apr:{job_id}"\n'
        '    linhas.append([{"text": "↩️ Voltar aos Kits", "callback_data": voltar_cb}])\n'
        '\n'
        '    extra_com = f"\\n💬 <b>Comentário fixado:</b>\\n<code>{_esc(com_txt[:300])}</code>\\n" if com_txt else ""\n'
        '    aviso_link = (\n'
        '        "\\n⚠️ <i>Link acima tem mais de 250 caracteres: toque direto no bloco do link para copiar inteiro.</i>"\n'
        '        if (link_af and len(link_af) > 250) else ""\n'
        '    )\n'
        '    enviar_mensagem_privada(\n'
        '        f"✅ <b>Kit pronto — {_esc(nome_rede)}</b>\\n"\n'
        '        f"<i>Toque no bloco acima para copiar tudo inteiro no Android.</i>"\n'
        '        f"{aviso_link}{extra_com}\\n💡 {_esc(kit[\'dica\'])}",\n'
        '        reply_markup={"inline_keyboard": linhas},\n'
        '    )'
    )
    new_env = (
        '    link_af = str(kit.get("link_afiliado") or "").strip()\n'
        '    com_uni = _limpar_contas_isoladas_texto(kit.get("comentario_unificado") or "")\n'
        '    com_uni_copy = _limpar_contas_isoladas_texto(kit.get("comentario_unificado_copy") or "")\n'
        '\n'
        '    # Sem duplicar blocos: se o link ja esta no 1o Comentario unificado, nao envia bloco extra\n'
        '    if link_af and not com_uni:\n'
        '        enviar_mensagem_privada(\n'
        '            f"🔗 <b>Link de afiliado (inteiro, 1 toque copia):</b>\\n<code>{_esc(link_af)}</code>"\n'
        '        )\n'
        '\n'
        '    linhas = []\n'
        '    if link_af and len(link_af) <= 250:\n'
        '        linhas.append([{\n'
        '            "text": kit.get("link_label") or "📋 Copiar Só Link (Story)",\n'
        '            "copy_text": {"text": link_af},\n'
        '        }])\n'
        '\n'
        '    linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]\n'
        '    if len(kit["texto"]) <= 250 and kit["copy_val"] != kit["texto"]:\n'
        '        linha_cop.append({"text": "📋 Copiar Texto", "copy_text": {"text": kit["texto"]}})\n'
        '    linhas.append(linha_cop)\n'
        '    com_txt = ""\n'
        '    if com_uni:\n'
        '        enviar_mensagem_privada(\n'
        '            f"💬 <b>1º Comentário COMPLETO (toque no bloco para copiar tudo):</b>\\n<code>{_esc(com_uni)}</code>"\n'
        '        )\n'
        '        if com_uni_copy and len(com_uni_copy) <= 250:\n'
        '            linhas.append([{"text": "📋 Copiar 1º Comentário", "copy_text": {"text": com_uni_copy}}])\n'
        '    else:\n'
        '        com_txt = _limpar_contas_isoladas_texto(kit.get("comentario") or "")\n'
        '        if com_txt:\n'
        '            linhas.append([{"text": "📋 Copiar Comentário Fixado", "copy_text": {"text": _copy_seguro(com_txt)}}])\n'
        '    linha_nav = [{"text": f"↗️ Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}]\n'
        '    dl_url = _url_download_estoico(job_id)\n'
        '    if dl_url:\n'
        '        linha_nav.append({"text": "⬇️ Baixar MP4", "url": dl_url})\n'
        '    linhas.append(linha_nav)\n'
        '    voltar_cb = f"ach_apr:{job_id}" if canal == "achados" else f"est_apr:{job_id}"\n'
        '    linhas.append([{"text": "↩️ Voltar aos Kits", "callback_data": voltar_cb}])\n'
        '\n'
        '    extra_com = f"\\n💬 <b>Comentário fixado:</b>\\n<code>{_esc(com_txt[:300])}</code>\\n" if com_txt else ""\n'
        '    aviso_bloco = (\n'
        '        "\\nℹ️ <i>O 1º Comentário completo passou de 250 caracteres: toque direto no bloco cinza acima para copiar TUDO inteiro sem cortar links!</i>"\n'
        '        if (com_uni and not com_uni_copy) else ""\n'
        '    )\n'
        '    enviar_mensagem_privada(\n'
        '        f"✅ <b>Kit pronto — {_esc(nome_rede)}</b>\\n"\n'
        '        f"<i>1) Copie a legenda acima · 2) Toque no bloco do 1º Comentário para copiar tudo junto.</i>"\n'
        '        f"{aviso_bloco}{extra_com}\\n💡 {_esc(kit[\'dica\'])}",\n'
        '        reply_markup={"inline_keyboard": linhas},\n'
        '    )'
    )
    src = _trocar(src, "enviar_kit_limpo_v15_17", old_env, new_env)

    # 6) Flags no /health
    src = _trocar(
        src,
        "health_flags_v15_17",
        "ach_com=1toque",
        "ach_com=full_unificado",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_16()
    final_src = _aplicar_patches_v15_17(base_src)
    with open(OUT_V15_17, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.17 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.17 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_17}
    exec(compile(final_src, OUT_V15_17, "exec"), ns)


if __name__ == "__main__":
    _main()
