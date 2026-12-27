# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-27-v16.4 (encadeado na base imutavel 1361e7c)
# ==============================================================================
# Melhorias cirurgicas de uso real no Samsung Galaxy S24:
#   1) TikTok (@dom.oliver7): remove @mencoes da LEGENDA em Achados e Estoicismo
#      (no TikTok @ fica so no 1o comentario pronto!).
#   2) Fila progressiva de publicacao (botoes que somem conforme voce publica):
#      - Cada kit (of_kit_*, ach_kit_*, est_kit_*) traz botao "✅ Ja publiquei".
#      - Ao tocar, esconde o botao antigo (editMessageReplyMarkup) e manda uma
#        nova mensagem ABAIXO contendo APENAS as redes que ainda faltam publicar.
#      - Ao terminar todas, mostra "100% publicado" + botao "Reabrir todas".
#   3) Tudo do v16.3 (com_canais=v16.3, ach_li=on, of_kits=6p), v16.2 (auto_mod=on,
#      /testepool, orq=v16(sub=5+rev), ai_pool=5p, mem=turso_ok) e v15.18 INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "1361e7cf0a5e3cb3fb005887cec3b3020c1828a0"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_V16_3_SHA256 = "6fb0b19decba361317e24a11ad8b5ca304125eaa37c32a636f254c80e0651433"
BASE_FILE = "/tmp/_magnum_v16_3_launcher.py"
OUT_V16_4 = "/tmp/bot_magnum_v16_4.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.4 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_3():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.4-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_3_SHA256:
        raise RuntimeError(f"[v16.4 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.4 boot] falha ao expandir base v16.3:\n{proc.stdout}\n{proc.stderr}")
    v16_3_path = "/tmp/bot_magnum_v16_3.py"
    if not os.path.exists(v16_3_path):
        raise RuntimeError("[v16.4 boot] arquivo expandido /tmp/bot_magnum_v16_3.py nao encontrado.")
    with open(v16_3_path, "r", encoding="utf-8") as f:
        return f.read()


BLOCO_FILA_PUB = r'''
_REDES_ORDEM_PUB = ("yt", "ig", "fb", "tt", "li", "wa")
_REDES_LABEL_BTN = {
    "yt": "▶️ Kit YouTube",
    "ig": "📸 Kit Instagram",
    "fb": "📘 Kit Facebook",
    "tt": "🎵 Kit TikTok",
    "li": "💼 Kit LinkedIn",
    "wa": "📣 Kit WhatsApp",
}
_REDES_NOME_CURTO = {
    "yt": "YouTube",
    "ig": "Instagram",
    "fb": "Facebook",
    "tt": "TikTok",
    "li": "LinkedIn",
    "wa": "WhatsApp",
}


def _limpar_teclado_msg(cb):
    try:
        msg = (cb or {}).get("message") or {}
        cid = (msg.get("chat") or {}).get("id")
        mid = msg.get("message_id")
        if cid and mid:
            telegram_api("editMessageReplyMarkup", {
                "chat_id": cid,
                "message_id": mid,
                "reply_markup": {"inline_keyboard": []},
            })
    except Exception:
        pass


def _linhas_kits_restantes(prefixo, item_id, publicadas):
    feitas = set(publicadas or [])
    pendentes = [r for r in _REDES_ORDEM_PUB if r not in feitas]
    botoes = [{"text": _REDES_LABEL_BTN[r], "callback_data": f"{prefixo}_kit_{r}:{item_id}"} for r in pendentes]
    return [botoes[i:i + 2] for i in range(0, len(botoes), 2)], pendentes


def _texto_progresso_pub(titulo_item, publicadas, pendentes):
    total = len(_REDES_ORDEM_PUB)
    feitas = [r for r in _REDES_ORDEM_PUB if r in set(publicadas or [])]
    if not pendentes:
        return (
            f"🎉 <b>Publicado em todas as redes ({total}/{total})!</b>\n"
            f"<i>{_esc(str(titulo_item or '')[:90])}</i>"
        )
    feitas_txt = ", ".join(_REDES_NOME_CURTO[r] for r in feitas) if feitas else "nenhuma ainda"
    return (
        f"📊 <b>Progresso: {len(feitas)}/{total} publicadas</b>\n"
        f"<b>{_esc(str(titulo_item or '')[:90])}</b>\n"
        f"✅ Feitas: {feitas_txt}\n"
        f"<i>Faltam {len(pendentes)} — toque na próxima rede:</i>"
    )


def _marcar_rede_publicada_e_avancar(tipo, item_id, rede, cb=None):
    _limpar_teclado_msg(cb)
    if rede not in _REDES_ORDEM_PUB:
        return
    if tipo == "of":
        cache = _ler_json(ARQ_OFERTAS_KITS, {})
        reg = cache.get(item_id)
        if not reg:
            enviar_mensagem_privada("⚠️ Oferta expirada do cache.")
            return
        pubs = list(reg.get("publicadas") or [])
        if rede not in pubs:
            pubs.append(rede)
        reg["publicadas"] = pubs
        cache[item_id] = reg
        _salvar_json(ARQ_OFERTAS_KITS, cache)
        linhas, pendentes = _linhas_kits_restantes("of", item_id, pubs)
        if not pendentes:
            linhas.append([{"text": "🔄 Reabrir todas as redes", "callback_data": f"of_rst:{item_id}"}])
        else:
            link_af = str(reg.get("link") or "").strip()
            if link_af and len(link_af) <= 250:
                linhas.append([{"text": "📋 Copiar Link Afiliado", "copy_text": {"text": link_af}}])
        enviar_mensagem_privada(
            _texto_progresso_pub(reg.get("titulo") or "Oferta", pubs, pendentes),
            reply_markup={"inline_keyboard": linhas},
        )
        return

    jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
    job = jobs.get(item_id)
    if not job or not os.path.exists(job.get("path", "")):
        enviar_mensagem_privada("⚠️ Vídeo expirado do cache.")
        return
    pubs = list(job.get("publicadas") or [])
    if rede not in pubs:
        pubs.append(rede)
    job["publicadas"] = pubs
    jobs[item_id] = job
    _salvar_json(ARQ_ESTOICO_JOBS, jobs)
    prefixo = "ach" if tipo == "ach" else "est"
    linhas, pendentes = _linhas_kits_restantes(prefixo, item_id, pubs)
    dl_url = _url_download_estoico(item_id)
    if pendentes and dl_url:
        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])
    if not pendentes:
        linhas.append([{"text": "🔄 Reabrir todas as redes", "callback_data": f"{prefixo}_rst:{item_id}"}])
    else:
        linhas.append([{"text": "↩️ Menu completo", "callback_data": f"{prefixo}_apr:{item_id}"}])
    enviar_mensagem_privada(
        _texto_progresso_pub(job.get("titulo") or "Vídeo", pubs, pendentes),
        reply_markup={"inline_keyboard": linhas},
    )


def _reabrir_todas_redes(tipo, item_id, cb=None):
    _limpar_teclado_msg(cb)
    if tipo == "of":
        cache = _ler_json(ARQ_OFERTAS_KITS, {})
        reg = cache.get(item_id)
        if not reg:
            enviar_mensagem_privada("⚠️ Oferta expirada do cache.")
            return
        reg["publicadas"] = []
        cache[item_id] = reg
        _salvar_json(ARQ_OFERTAS_KITS, cache)
        _enviar_cartao_kits_oferta_admin(reg, origem="menu")
        return
    jobs = _ler_json(ARQ_ESTOICO_JOBS, {})
    job = jobs.get(item_id)
    if not job or not os.path.exists(job.get("path", "")):
        enviar_mensagem_privada("⚠️ Vídeo expirado do cache.")
        return
    job["publicadas"] = []
    jobs[item_id] = job
    _salvar_json(ARQ_ESTOICO_JOBS, jobs)
    if tipo == "ach":
        enviar_mensagem_privada(
            "🔄 <b>Redes reabertas!</b> Escolha por onde publicar:",
            reply_markup=montar_botoes_achados_publicar(item_id, job.get("caption") or ""),
        )
    else:
        enviar_mensagem_privada(
            "🔄 <b>Redes reabertas!</b> Escolha por onde publicar:",
            reply_markup=montar_botoes_estoico_publicar(item_id, job.get("caption") or "", job.get("comentario_fixado") or ""),
        )
'''


def _aplicar_patches_v16_4(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.3"',
        'VERSAO = "2026-12-27-v16.4"',
        "VERSAO",
    )

    # 1) TikTok ACHADOS: remove @mencoes da legenda (deixa @ so no 1o comentario)
    src = _sub_unico(
        src,
        '            curto = f"{titulo_raw[:95]} {tags} {mencoes}".strip()',
        '            curto = f"{titulo_raw[:95]} {tags}".strip()',
        "tt_ach_sem_arroba",
    )
    src = _sub_unico(
        src,
        '                "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app) e salve na pasta/playlist \'Achados Magnum\' (separada de Estoicismo!). Link clicável na bio: t.me/achadosmagnum.",',
        '                "dica": "No TikTok @dom.oliver7: legenda SEM @ (cole @ e link no 1º Comentário pronto). Salve na pasta \'Achados Magnum\' (separada de Estoicismo!).",',
        "tt_ach_dica",
    )

    # 2) TikTok ESTOICO: remove @mencoes da legenda (deixa @ so no 1o comentario)
    src = _sub_unico(
        src,
        '        curto_tt = f"{titulo_raw[:95]} {rodape_base}".strip()',
        '        curto_tt = f"{titulo_raw[:95]} {tags}".strip()',
        "tt_est_sem_arroba",
    )
    src = _sub_unico(
        src,
        '            "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app), salve na pasta/playlist \'Estoicismo\' e cole o 1º Comentário pronto.",',
        '            "dica": "No TikTok @dom.oliver7: legenda SEM @ (cole @ no 1º Comentário pronto). Salve na pasta \'Estoicismo\'!",',
        "tt_est_dica",
    )

    # 3) Injeta bloco de fila progressiva logo antes de ARQ_OFERTAS_KITS
    src = _sub_unico(
        src,
        'ARQ_OFERTAS_KITS = "/tmp/magnum_ofertas_kits.json"',
        BLOCO_FILA_PUB + '\n\nARQ_OFERTAS_KITS = "/tmp/magnum_ofertas_kits.json"',
        "bloco_fila_pub",
    )

    # 4) Preserva publicadas em _registrar_oferta_kit
    src = _sub_unico(
        src,
        '    cache = _ler_json(ARQ_OFERTAS_KITS, {})\n'
        '    if not isinstance(cache, dict):\n'
        '        cache = {}\n'
        '    cache[oid] = reg',
        '    cache = _ler_json(ARQ_OFERTAS_KITS, {})\n'
        '    if not isinstance(cache, dict):\n'
        '        cache = {}\n'
        '    anterior = cache.get(oid) if isinstance(cache.get(oid), dict) else {}\n'
        '    reg["publicadas"] = list(oferta.get("publicadas") if oferta.get("publicadas") is not None else (anterior.get("publicadas") or []))\n'
        '    cache[oid] = reg',
        "preservar_publicadas_oferta",
    )

    # 5) _montar_botoes_oferta_redes oculta redes ja publicadas
    antigo_of_btn = (
        'def _montar_botoes_oferta_redes(oid, oferta):\n'
        '    link_af = str((oferta or {}).get("link") or "").strip()\n'
        '    linhas = [\n'
        '        [\n'
        '            {"text": "▶️ Kit YouTube", "callback_data": f"of_kit_yt:{oid}"},\n'
        '            {"text": "📸 Kit Instagram", "callback_data": f"of_kit_ig:{oid}"},\n'
        '        ],\n'
        '        [\n'
        '            {"text": "📘 Kit Facebook", "callback_data": f"of_kit_fb:{oid}"},\n'
        '            {"text": "🎵 Kit TikTok", "callback_data": f"of_kit_tt:{oid}"},\n'
        '        ],\n'
        '        [\n'
        '            {"text": "💼 Kit LinkedIn", "callback_data": f"of_kit_li:{oid}"},\n'
        '            {"text": "📣 Kit WhatsApp", "callback_data": f"of_kit_wa:{oid}"},\n'
        '        ],\n'
        '    ]\n'
        '    if link_af and len(link_af) <= 250:\n'
        '        linhas.append([{"text": "📋 Copiar Link Afiliado", "copy_text": {"text": link_af}}])\n'
        '    return {"inline_keyboard": linhas}'
    )
    novo_of_btn = (
        'def _montar_botoes_oferta_redes(oid, oferta):\n'
        '    link_af = str((oferta or {}).get("link") or "").strip()\n'
        '    pubs = list((oferta or {}).get("publicadas") or [])\n'
        '    linhas, pendentes = _linhas_kits_restantes("of", oid, pubs)\n'
        '    if not pendentes:\n'
        '        linhas.append([{"text": "🔄 Reabrir todas as redes", "callback_data": f"of_rst:{oid}"}])\n'
        '    elif link_af and len(link_af) <= 250:\n'
        '        linhas.append([{"text": "📋 Copiar Link Afiliado", "copy_text": {"text": link_af}}])\n'
        '    return {"inline_keyboard": linhas}'
    )
    src = _sub_unico(src, antigo_of_btn, novo_of_btn, "of_btn_dinamico")

    # 6) Botao "✅ Ja publiquei no ..." dentro de _enviar_kit_1toque (Achados + Estoico)
    src = _sub_unico(
        src,
        '    voltar_cb = f"ach_apr:{job_id}" if canal == "achados" else f"est_apr:{job_id}"\n'
        '    linhas.append([{"text": "↩️ Voltar aos Kits", "callback_data": voltar_cb}])',
        '    pref_done = "ach" if canal == "achados" else "est"\n'
        '    nome_curto_r = _REDES_NOME_CURTO.get(rede, rede.upper())\n'
        '    linhas.append([{"text": f"✅ Já publiquei no {nome_curto_r}", "callback_data": f"{pref_done}_done_{rede}:{job_id}"}])\n'
        '    voltar_cb = f"ach_apr:{job_id}" if canal == "achados" else f"est_apr:{job_id}"\n'
        '    linhas.append([{"text": "↩️ Voltar (só o que falta)", "callback_data": voltar_cb}])',
        "kit_1toque_done_btn",
    )

    # 7) Botao "✅ Ja publiquei no ..." dentro de _enviar_kit_oferta_1toque
    src = _sub_unico(
        src,
        '    linhas.append([{"text": "↩️ Voltar às Redes", "callback_data": f"of_menu:{oid}"}])',
        '    nome_curto_of = _REDES_NOME_CURTO.get(rede, rede.upper())\n'
        '    linhas.append([{"text": f"✅ Já publiquei no {nome_curto_of}", "callback_data": f"of_done_{rede}:{oid}"}])\n'
        '    linhas.append([{"text": "↩️ Voltar (só o que falta)", "callback_data": f"of_menu:{oid}"}])',
        "kit_oferta_done_btn",
    )

    # 8) montar_botoes_estoico_publicar filtra redes ja publicadas
    antigo_est_kb = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"est_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"est_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"est_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"est_kit_tt:{job_id}"}],\n'
        '        [{"text": "💼 Kit LinkedIn", "callback_data": f"est_kit_li:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"est_kit_wa:{job_id}"}],\n'
        '    ]'
    )
    novo_est_kb = (
        '    _pubs_est = ((_ler_json(ARQ_ESTOICO_JOBS, {}) or {}).get(job_id) or {}).get("publicadas") or []\n'
        '    linhas, _pend_est = _linhas_kits_restantes("est", job_id, _pubs_est)\n'
        '    if not _pend_est:\n'
        '        linhas.append([{"text": "🔄 Reabrir todas as redes", "callback_data": f"est_rst:{job_id}"}])'
    )
    src = _sub_unico(src, antigo_est_kb, novo_est_kb, "est_kb_dinamico")

    # 9) montar_botoes_achados_publicar filtra redes ja publicadas
    antigo_ach_kb = (
        '    linhas = [\n'
        '        [{"text": "▶️ Kit YouTube", "callback_data": f"ach_kit_yt:{job_id}"}, {"text": "📸 Kit Instagram", "callback_data": f"ach_kit_ig:{job_id}"}],\n'
        '        [{"text": "📘 Kit Facebook", "callback_data": f"ach_kit_fb:{job_id}"}, {"text": "🎵 Kit TikTok", "callback_data": f"ach_kit_tt:{job_id}"}],\n'
        '        [{"text": "💼 Kit LinkedIn", "callback_data": f"ach_kit_li:{job_id}"}, {"text": "📣 Kit WhatsApp", "callback_data": f"ach_kit_wa:{job_id}"}],\n'
        '    ]'
    )
    novo_ach_kb = (
        '    _pubs_ach = ((_ler_json(ARQ_ESTOICO_JOBS, {}) or {}).get(job_id) or {}).get("publicadas") or []\n'
        '    linhas, _pend_ach = _linhas_kits_restantes("ach", job_id, _pubs_ach)\n'
        '    if not _pend_ach:\n'
        '        linhas.append([{"text": "🔄 Reabrir todas as redes", "callback_data": f"ach_rst:{job_id}"}])'
    )
    src = _sub_unico(src, antigo_ach_kb, novo_ach_kb, "ach_kb_dinamico")

    # 10) Roteamento de callbacks *_done_* e *_rst
    antigo_cb = '    if acao == "of_menu":'
    novo_cb = (
        '    if acao in ("of_rst", "ach_rst", "est_rst"):\n'
        '        _reabrir_todas_redes(acao.split("_", 1)[0], job_id, cb=cb); return\n'
        '    if acao.startswith(("of_done_", "ach_done_", "est_done_")):\n'
        '        _partes_d = acao.split("_", 2)\n'
        '        if len(_partes_d) == 3:\n'
        '            _marcar_rede_publicada_e_avancar(_partes_d[0], job_id, _partes_d[2], cb=cb)\n'
        '        return\n'
        '    if acao == "of_menu":'
    )
    src = _sub_unico(src, antigo_cb, novo_cb, "cb_done_e_rst")

    src = _sub_unico(
        src,
        "| of_kits=6p\",",
        "| of_kits=6p | tt_sem_arroba=on | fila_pub=v16.4\",",
        "health_v16_4",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_3()
    final_src = _aplicar_patches_v16_4(base_src)
    with open(OUT_V16_4, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v16.4 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.4 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_4}
    exec(compile(final_src, OUT_V16_4, "exec"), ns)


if __name__ == "__main__":
    _main()
