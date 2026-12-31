# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-31-v16.47 (encadeado na base imutavel c05f5b49)
# Inclui:
#   - Tudo da v16.45 + ganchos heitor_subir (intactos) + contas isoladas intactas
#   - v16.46: AMAZON_TAG segura (19h), cooldown Gemini por modelo,
#             deleteWebhook + log HTTP 401/409/429 mascarado + comando /id
#   - v16.47: briefing diario automatico 21:30 BRT (zero participacao do CEO)
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "c05f5b49155bd1997c90adb5d570128f0dc38660"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "2692acc1434f6099bb0ac8f8abbad89e08efd47878668ed34f0b875044cc0546"
BASE_LAUNCHER = "/tmp/_magnum_v16_45_launcher.py"
BASE_EXPANDED = "/tmp/bot_magnum_v16.45.py"
OUT_V47 = "/tmp/bot_magnum_v16.47.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.47 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_base_v45():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.47-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_SHA256:
        raise RuntimeError(f"[v16.47 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_LAUNCHER, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_LAUNCHER], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.47 boot] falha ao expandir base v16.45:\n{proc.stdout}\n{proc.stderr}")
    if not os.path.exists(BASE_EXPANDED):
        raise RuntimeError(f"[v16.47 boot] arquivo expandido {BASE_EXPANDED} nao encontrado.")
    with open(BASE_EXPANDED, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v47(src):
    # v16.46: estabilidade (AMAZON_TAG 19h, cooldown Gemini por modelo, polling Telegram + /id)
    src = _sub_unico(
        src,
        'AMAZON_TAG = _limpar_aspas(os.environ.get("AMAZON_TAG", "domoliver7-20"))',
        'AMAZON_TAG = _limpar_aspas(os.environ.get("AMAZON_TAG", "")) or "domoliver7-20"',
        "v46_amazon_tag_default",
    )
    src = _sub_unico(
        src,
        "    preco_txt = formatar_brl(escolhido['preco']) if escolhido.get('preco') else ''\n",
        "    _lnk_lv = str(escolhido.get('link') or '')\n"
        "    if 'amazon.com.br' in _lnk_lv.lower() and f'tag={AMAZON_TAG}' not in _lnk_lv:\n"
        "        _lnk_lv = re.sub(r'([?&])tag=[^&]*', r'\\1', _lnk_lv).replace('?&', '?').replace('&&', '&').rstrip('?&')\n"
        "        _lnk_lv = _lnk_lv + ('&' if '?' in _lnk_lv else '?') + 'tag=' + AMAZON_TAG\n"
        "        escolhido['link'] = _lnk_lv\n"
        "    preco_txt = formatar_brl(escolhido['preco']) if escolhido.get('preco') else ''\n",
        "v46_livro_tag_check",
    )
    src = _sub_unico(
        src,
        '    if time.time() < ESTADO.get("gemini_cooldown_until", 0.0):\n        return None, "gemini_cooldown_429"\n',
        '    _gem_cd_mod = ESTADO.setdefault("gemini_mod_cooldown", {})\n',
        "v46_gem_cd_por_modelo_init",
    )
    src = _sub_unico(
        src,
        '    for mod in modelos:\n        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"',
        '    _todos_429 = True\n    for mod in modelos:\n        if time.time() < float(_gem_cd_mod.get(mod, 0.0)):\n            ultimo_mot = f"{mod}_cooldown_429"\n            continue\n        _todos_429 = False\n        url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent?key={GEMINI_API_KEY}"',
        "v46_gem_cd_por_modelo_skip",
    )
    src = _sub_unico(
        src,
        '                if r.status_code == 429:\n                    with STATE_LOCK:\n                        ESTADO["gemini_cooldown_until"] = time.time() + 900\n                    ultimo_mot = f"{mod}_HTTP_429"\n                    registrar_ultimo_erro(f"Gemini ({mod}) HTTP 429 - cooldown 15m")\n                    break',
        '                if r.status_code == 429:\n                    with STATE_LOCK:\n                        _gem_cd_mod[mod] = time.time() + 900\n                    ultimo_mot = f"{mod}_HTTP_429"\n                    registrar_ultimo_erro(f"Gemini ({mod}) HTTP 429 - cooldown 15m")\n                    break',
        "v46_gem_cd_por_modelo_set",
    )
    src = _sub_unico(
        src,
        '    return None, ultimo_mot\n\n\ndef chamar_gemini(',
        '    if _todos_429 or (modelos and all(time.time() < float(_gem_cd_mod.get(m, 0.0)) for m in modelos)):\n        with STATE_LOCK:\n            ESTADO["gemini_cooldown_until"] = min(float(_gem_cd_mod.get(m, 0.0)) for m in modelos)\n    return None, ultimo_mot\n\n\ndef chamar_gemini(',
        "v46_gem_cd_global_only_if_all",
    )
    src = _sub_unico(
        src,
        'def escutar_comandos_admin():\n    offset = 0\n    while True:',
        'def escutar_comandos_admin():\n'
        '    offset = 0\n'
        '    _wh_limpo = False\n'
        '    _ult_log_http = 0.0\n'
        '    while True:\n'
        '        if TELEGRAM_TOKEN and not _wh_limpo:\n'
        '            try:\n'
        '                telegram_api("deleteWebhook", {"drop_pending_updates": False}, timeout=15)\n'
        '            except Exception:\n'
        '                pass\n'
        '            _wh_limpo = True',
        "v46_poll_delete_webhook",
    )
    src = _sub_unico(
        src,
        '            else:\n                time.sleep(5)\n        except Exception as exc:\n            if "timed out" not in str(exc).lower():\n                registrar_ultimo_erro(f"getUpdates: {_mascarar_segredo(exc)[:100]}")',
        '            else:\n'
        '                if r.status_code in (401, 409, 429) and time.time() - _ult_log_http >= 60:\n'
        '                    _ult_log_http = time.time()\n'
        '                    registrar_ultimo_erro(f"getUpdates HTTP {r.status_code}: {_mascarar_segredo(r.text)[:80]}")\n'
        '                time.sleep(5)\n'
        '        except Exception as exc:\n'
        '            if "timed out" not in str(exc).lower():\n'
        '                registrar_ultimo_erro(f"getUpdates: {_mascarar_segredo(exc)[:100]}")',
        "v46_poll_http_log",
    )
    src = _sub_unico(
        src,
        'elif _txt_estranho.lower().startswith("/parear ") or _txt_estranho.lower().startswith("/meuid"):',
        'elif _txt_estranho.lower() == "/id":\n                            enviar_mensagem_privada(f"Seu chat_id: <code>{chat_id}</code>", chat_id=chat_id)\n                        elif _txt_estranho.lower().startswith("/parear ") or _txt_estranho.lower().startswith("/meuid"):',
        "v46_cmd_id",
    )

    # v16.47: briefing autonomo 21:30 BRT (zero participacao do CEO, dados reais do dia + plano de amanha)
    src = _sub_unico(
        src,
        "HORA_DIARIO = 20\nMINUTO_DIARIO = 0",
        "HORA_DIARIO = 20\nMINUTO_DIARIO = 0\nHORA_BRIEFING = 21\nMINUTO_BRIEFING = 30",
        "v47_hora_briefing",
    )
    _fn_briefing = (
        "def enviar_briefing_2130(forcar=False):\n"
        "    slots = obter_slots_hoje()\n"
        "    if slots.get('briefing') and not forcar:\n"
        "        return False\n"
        "    from datetime import date as _date47, timedelta as _td47\n"
        "    dt = agora_brt()\n"
        "    amanha = dt.date() + _td47(days=1)\n"
        "    with STATE_LOCK:\n"
        "        ult_est = ESTADO.get('ultimo_estoico', '-')\n"
        "        ult_short = ESTADO.get('ultimo_short', '-')\n"
        "        ult_erro = ESTADO.get('ultimo_erro', 'nenhum')\n"
        "        err_scr = ESTADO.get('erro_scraper', 'nenhum')\n"
        "    of_h = slots.get('ofertas') or []\n"
        "    cm_h = slots.get('comunidade') or []\n"
        "    sh_n = int(slots.get('shorts', 0))\n"
        "    tema_am = _TEMAS_FRASE37[amanha.toordinal() % len(_TEMAS_FRASE37)][0]\n"
        "    liv_idx = (amanha - _date47(2026, 12, 29)).days % len(_LIVROS_GUIA37)\n"
        "    liv_am = _LIVROS_GUIA37[liv_idx]\n"
        "    alertas = []\n"
        "    if not slots.get('frase'):\n"
        "        alertas.append('frase 08h nao enviada')\n"
        "    if not slots.get('livro'):\n"
        "        alertas.append('livro 19h nao enviado')\n"
        "    if not slots.get('diario'):\n"
        "        alertas.append('diario 20h pendente')\n"
        "    if not of_h:\n"
        "        alertas.append('nenhuma oferta postada hoje')\n"
        "    if ult_erro and ult_erro != 'nenhum':\n"
        "        alertas.append('erro: ' + str(ult_erro)[:70])\n"
        "    if err_scr and err_scr != 'nenhum':\n"
        "        alertas.append('scraper: ' + str(err_scr)[:70])\n"
        "    pend_redes = [r for r, st in (('IG', _status_ig('achados')), ('FB', _status_fb('achados')), ('TikTok', _status_tiktok('achados'))) if st == 'nao_configurado']\n"
        "    linhas = [\n"
        "        f'📋 <b>Briefing automático — {dt.strftime(\"%d/%m/%Y\")} · 21:30 BRT</b>',\n"
        "        '<i>Gerado automaticamente pelo bot (sem ação sua necessária).</i>',\n"
        "        '',\n"
        "        '<b>1) Execução de hoje</b>',\n"
        "        f'• Ofertas no canal: {len(of_h)} ({of_h or \"-\"})',\n"
        "        f'• Comunidade: {len(cm_h)} ({cm_h or \"-\"})',\n"
        "        f'• Frase 08h: {\"ok\" if slots.get(\"frase\") else \"nao\"} | Livro 19h: {\"ok\" if slots.get(\"livro\") else \"nao\"} | Diário 20h: {\"ok\" if slots.get(\"diario\") else \"nao\"}',\n"
        "        f'• Vídeos gerados (revisão): {sh_n} | Último Achados: {ult_short}',\n"
        "        f'• Último Estoico: {ult_est}',\n"
        "        '',\n"
        "        '<b>2) Saúde técnica</b>',\n"
        "        f'• Pool IA: {_status_pool_resumo()} | Memória: {_mem_status_modo()}',\n"
        "        f'• YT Achados: {_status_yt(\"achados\")} | YT Estoico: {_status_yt(\"estoico\")}',\n"
        "        f'• Redes sem API (kit manual): {\", \".join(pend_redes) if pend_redes else \"nenhuma\"}',\n"
        "        f'• Enquete 12h: {\"ativa\" if ENQUETE_DIARIA_ATIVA else \"pausada\"} | Almoço: desativado',\n"
        "        '',\n"
        "        '<b>3) Alertas</b>',\n"
        "        ('• ' + '\\n• '.join(_esc(a) for a in alertas)) if alertas else '• Nenhum alerta hoje.',\n"
        "        '',\n"
        "        f'<b>4) Agenda automática de amanhã ({amanha.strftime(\"%d/%m\")})</b>',\n"
        "        f'• Ofertas: {HORARIOS_OFERTA} | Frase {HORA_FRASE:02d}h: {_esc(tema_am)}',\n"
        "        f'• Livro {HORA_LIVRO:02d}h ({liv_idx + 1}/{len(_LIVROS_GUIA37)}): {_esc(liv_am[\"titulo\"])} — {_esc(liv_am[\"autor\"])}',\n"
        "        f'• Diário {HORA_DIARIO:02d}:00 | Briefing {HORA_BRIEFING:02d}:{MINUTO_BRIEFING:02d} BRT',\n"
        "    ]\n"
        "    res = enviar_mensagem_privada('\\n'.join(linhas), chat_id=str(ADMIN_CHAT_ID))\n"
        "    ok = bool((res or {}).get('ok'))\n"
        "    if ok and not forcar:\n"
        "        slots['briefing'] = True\n"
        "        salvar_slots_hoje(slots)\n"
        "    elif not ok:\n"
        "        registrar_ultimo_erro('Briefing 21:30: ' + str((res or {}).get('description', 'erro'))[:90])\n"
        "    return ok\n\n\n"
    )
    src = _sub_unico(src, "def executar_ciclo():", _fn_briefing + "def executar_ciclo():", "v47_fn_briefing")
    src = _sub_unico(
        src,
        '    if (hora > HORA_DIARIO or (hora == HORA_DIARIO and minuto >= MINUTO_DIARIO)) and not slots.get("diario"):\n        if enviar_diario_noturno():\n            executou_algo = True',
        '    if (hora > HORA_DIARIO or (hora == HORA_DIARIO and minuto >= MINUTO_DIARIO)) and not slots.get("diario"):\n        if enviar_diario_noturno():\n            executou_algo = True\n\n    if (hora > HORA_BRIEFING or (hora == HORA_BRIEFING and minuto >= MINUTO_BRIEFING)) and not slots.get("briefing"):\n        if enviar_briefing_2130():\n            executou_algo = True',
        "v47_ciclo_briefing",
    )
    src = _sub_unico(
        src,
        "        f\"Diario TXT 20:00 BRT: enviado={slots.get('diario', False)} | Pauta almoco: desativada\",",
        "        f\"Diario TXT 20:00 BRT: enviado={slots.get('diario', False)} | Briefing 21:30 BRT: enviado={slots.get('briefing', False)} | Pauta almoco: desativada\",",
        "v47_health_briefing",
    )
    src = _sub_unico(
        src,
        'kit1botao=v16.44 | regrasrede=v16.45"',
        'kit1botao=v16.44 | regrasrede=v16.45 | estavel=v16.46 | briefing2130=v16.47"',
        "v47_health_tag",
    )
    return src


def _main():
    src_dir = os.path.dirname(os.path.abspath(__file__))
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    base_src = _baixar_base_v45()
    final_src = _aplicar_patches_v47(base_src)
    with open(OUT_V47, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V47, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.47 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.47 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V47}
    exec(compile(final_src, OUT_V47, "exec"), ns)


if __name__ == "__main__":
    _main()
