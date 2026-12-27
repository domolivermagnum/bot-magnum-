# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-27-v16.1 (encadeado na base imutavel 217ed8f)
# ==============================================================================
# Melhoria cirurgica:
#   - Novo comando Admin /testepool (e /testepool <provedor>) que testa AO VIVO
#     cada uma das 5 IAs do pool (gemini, groq, openrouter, cloudflare, nvidia)
#     com chamada minima ("Responda apenas: OK", max_tokens=16), mostrando:
#       * OK / FALHA / OFF (sem chave)
#       * modelo exato respondendo + tempo em segundos
#       * erro seguro mascarado (ex: HTTP 403 -> dica Editar na Cloudflare)
#   - Tudo do v16.0 (orq=v16(sub=5+rev), ai_pool=5p, mem=turso_ok) e v15.18
#     (edge_wb_sync, ach_com=full_unificado, ach_tts=fix(0%), logo pos-pi) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "217ed8f"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "34d59815447ba40d5fae9ee246052c7161fbe130e29ca394050146de9bf5763c"
BASE_FILE = "/tmp/_magnum_v16_0_launcher.py"
OUT_V16_1 = "/tmp/bot_magnum_v16_1.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.1 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_0():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.1-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_SHA256:
        raise RuntimeError(f"[v16.1 boot] SHA-256 divergente da base {BASE_COMMIT}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.1 boot] falha ao expandir base v16.0:\n{proc.stdout}\n{proc.stderr}")
    v16_0_path = "/tmp/bot_magnum_v16_0.py"
    if not os.path.exists(v16_0_path):
        raise RuntimeError("[v16.1 boot] arquivo expandido /tmp/bot_magnum_v16_0.py nao encontrado.")
    with open(v16_0_path, "r", encoding="utf-8") as f:
        return f.read()


BLOCO_TESTEPOOL = r'''
def testar_pool_completo(filtro=""):
    alvo = str(filtro or "").strip().lower()
    if alvo and alvo not in _AI_POOL_ORDEM:
        return f"Provedor invalido: {_esc(alvo)}. Use: {', '.join(_AI_POOL_ORDEM)}"
    nomes = [alvo] if alvo else list(_AI_POOL_ORDEM)
    linhas = []
    ok_qtd = 0
    conf_qtd = 0
    for nome in nomes:
        if not _provedor_configurado(nome):
            linhas.append(f"• {nome}: off (sem chave)")
            continue
        conf_qtd += 1
        t0 = time.time()
        if nome == "gemini":
            txt, mot = _chamar_gemini_com_diag(
                "Responda apenas: OK",
                max_tokens=12,
                temperature=0.0,
                inline_audio_path=None,
                timeout=18,
                retries_transiente=0,
            )
            dt = time.time() - t0
            if txt:
                ok_qtd += 1
                _pool_registrar_ok("gemini", "gemini-4-hydrogen/flash-lite")
                linhas.append(f"• gemini: OK ({dt:.1f}s) | {_sanitizar_segredos_texto(txt)[:24]}")
            else:
                mot_s = _sanitizar_segredos_texto(mot)[:65]
                linhas.append(f"• gemini: FALHA ({dt:.1f}s) | {mot_s}")
            continue

        txt, mot, mod_usado = _chamar_openai_compat(
            nome,
            "Responda apenas: OK",
            system_txt="",
            max_tokens=12,
            temperature=0.0,
            timeout=18,
            response_json=False,
        )
        dt = time.time() - t0
        if txt:
            ok_qtd += 1
            linhas.append(f"• {nome}: OK ({dt:.1f}s) | mod={mod_usado}")
        else:
            mot_s = _sanitizar_segredos_texto(mot)[:65]
            dica = ""
            if nome == "cloudflare" and ("401" in mot_s or "403" in mot_s):
                dica = " [verifique permissao Editar + CF_ACCOUNT_ID]"
            elif nome == "openrouter" and "429" in mot_s:
                dica = " [limite temporario :free]"
            elif nome == "nvidia" and ("401" in mot_s or "403" in mot_s):
                dica = " [verifique NVIDIA_API_KEY]"
            linhas.append(f"• {nome}: FALHA ({dt:.1f}s) | {mot_s}{dica}")

    cab = f"Teste real do Pool IA ({VERSAO}) — {ok_qtd}/{conf_qtd} OK | mem={_mem_status_modo()}"
    return cab + "\n" + "\n".join(linhas)
'''


def _aplicar_patches_v16_1(src):
    src = _sub_unico(src, 'VERSAO = "2026-12-27-v16.0"', 'VERSAO = "2026-12-27-v16.1"', "VERSAO")
    src = _sub_unico(
        src,
        "def _status_pool_texto():",
        BLOCO_TESTEPOOL + "\n\ndef _status_pool_texto():",
        "injetar_testepool",
    )
    src = _sub_unico(
        src,
        '            "• <code>/pool</code> — status do pool multi-IA gratuito e memória\\n"\n',
        '            "• <code>/pool</code> — status do pool multi-IA gratuito e memória\\n"\n'
        '            "• <code>/testepool</code> — testa ao vivo as 5 IAs do pool\\n"\n',
        "ajuda_testepool",
    )
    src = _sub_unico(
        src,
        '    if low.startswith("/pool"):\n',
        '    if low.startswith("/testepool"):\n'
        '        filtro = t[10:].strip()\n'
        '        enviar_mensagem_privada("Testando IAs do pool ao vivo (aguarde 5–20s)...", parse_mode=None)\n'
        '        enviar_mensagem_privada(testar_pool_completo(filtro), parse_mode=None)\n'
        '        return\n\n'
        '    if low.startswith("/pool"):\n',
        "cmd_testepool",
    )
    src = _sub_unico(
        src,
        "orq=v16(sub=5+rev) | ai_pool={_ia_pool_ativos_qtd()}p | mem={_mem_status_modo()}\",",
        "orq=v16(sub=5+rev) | ai_pool={_ia_pool_ativos_qtd()}p | mem={_mem_status_modo()} | testepool=on\",",
        "health_testepool",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_0()
    final_src = _aplicar_patches_v16_1(base_src)
    with open(OUT_V16_1, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v16.1 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.1 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_1}
    exec(compile(final_src, OUT_V16_1, "exec"), ns)


if __name__ == "__main__":
    _main()
