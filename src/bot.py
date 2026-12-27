# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-27-v16.2 (encadeado na base imutavel 0bf532c)
# ==============================================================================
# Correcao cirurgica de modelos aposentados (404 / 410) no Pool Multi-IA:
#   - Atualiza OpenRouter (:free) e NVIDIA NIM para IDs ativos reais de Dez/2026.
#   - Adiciona auto-descoberta dinamica via /v1/models (cache 6h, sem deps novas)
#     para Groq, OpenRouter (:free) e NVIDIA NIM — quando qualquer provedor
#     aposentar um modelo (404/410), o bot acha o substituto ativo SOZINHO!
#   - Aumenta max_tokens do /testepool de 12 -> 64 (evita vazio em modelos MoE).
#   - Tudo do v16.1 (/testepool, orq=v16(sub=5+rev), ai_pool=5p, mem=turso_ok)
#     e v15.18 (edge_wb_sync, ach_com=full_unificado, logo pos-pi) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "0bf532c"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_V16_1_SHA256 = "63ef6ea6d884a1667aece5e822966afd132a43b3de127b9579f13c4f9e25eb51"
BASE_FILE = "/tmp/_magnum_v16_1_launcher.py"
OUT_V16_2 = "/tmp/bot_magnum_v16_2.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.2 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_1():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.2-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_1_SHA256:
        raise RuntimeError(f"[v16.2 boot] SHA-256 divergente da base {BASE_COMMIT}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.2 boot] falha ao expandir base v16.1:\n{proc.stdout}\n{proc.stderr}")
    v16_1_path = "/tmp/bot_magnum_v16_1.py"
    if not os.path.exists(v16_1_path):
        raise RuntimeError("[v16.2 boot] arquivo expandido /tmp/bot_magnum_v16_1.py nao encontrado.")
    with open(v16_1_path, "r", encoding="utf-8") as f:
        return f.read()


BLOCO_MODELOS_AUTO = r'''
_MODELOS_CACHE = {}
_MODELOS_CACHE_TTL = 21600  # 6h

_FILTRO_NAO_CHAT = (
    "whisper", "tts", "audio", "embed", "guard", "safety", "safeguard",
    "moderation", "rerank", "retriever", "orpheus", "playai", "transcribe",
    "speech", "image", "flux", "sdxl", "clip", "reward", "decision", "toolcall",
    "ocr", "canary", "parakeet", "music", "lyria", "veo", "sora",
)


def _pontuar_modelo_chat(nome, mid):
    low = mid.lower()
    if any(b in low for b in _FILTRO_NAO_CHAT):
        return -1
    score = 10
    if nome == "groq":
        for i, p in enumerate(("llama-4", "qwen", "gpt-oss", "llama-3", "deepseek", "gemma", "kimi", "compound", "mistral")):
            if p in low:
                score = 100 - i * 5
                break
        if "instant" in low or "flash" in low or "mini" in low or "fast" in low:
            score += 3
        if "preview" in low:
            score -= 2
    elif nome == "openrouter":
        if mid == "openrouter/free":
            return 70
        if not low.endswith(":free"):
            return -1
        for i, p in enumerate(("google/gemma-4", "nvidia/nemotron-3.5-lightning", "z-ai/glm", "nvidia/nemotron-3-ultra", "llama", "qwen", "deepseek")):
            if p in low:
                score = 100 - i * 5
                break
        if "vl" in low or "omni" in low:
            score -= 10
    elif nome == "nvidia":
        for i, p in enumerate(("nvidia/nemotron-3.5-lightning", "qwen/qwen4", "google/gemma-3-12b", "nvidia/nemotron-3-ultra", "google/gemma-3-4b", "llama", "deepseek")):
            if p in low:
                score = 100 - i * 5
                break
        if "vl" in low or "omni" in low or "bolt" in low:
            score -= 8
    return score


def _descobrir_modelos_vivos(nome, forcar=False):
    agora = time.time()
    cached = _MODELOS_CACHE.get(nome)
    if cached and not forcar and (agora - cached[0]) < _MODELOS_CACHE_TTL:
        return list(cached[1])
    if nome == "groq":
        url = "https://api.groq.com/openai/v1/models"
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"} if GROQ_API_KEY else {}
    elif nome == "openrouter":
        url = "https://openrouter.ai/api/v1/models"
        headers = {}
    elif nome == "nvidia":
        url = "https://integrate.api.nvidia.com/v1/models"
        headers = {"Authorization": f"Bearer {NVIDIA_API_KEY}"} if NVIDIA_API_KEY else {}
    else:
        return []
    try:
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code != 200:
            return []
        data = r.json()
        cands = []
        for item in (data.get("data") or []):
            mid = str(item.get("id") or "").strip()
            if not mid or mid.startswith("~"):
                continue
            sc = _pontuar_modelo_chat(nome, mid)
            if sc > 0:
                cands.append((sc, mid))
        cands.sort(key=lambda x: (-x[0], x[1]))
        lista = [m for _, m in cands[:6]]
        if lista:
            _MODELOS_CACHE[nome] = (agora, lista)
        return lista
    except Exception:
        return []


def _provedor_modelos(nome, forcar_descoberta=False):
    if nome == "groq":
        vivos = _descobrir_modelos_vivos("groq", forcar=forcar_descoberta)
        env_m = _limpar_aspas(os.environ.get("GROQ_TEXT_MODEL", ""))
        base = ([env_m] if env_m else []) + vivos
        return list(dict.fromkeys(x for x in base if x))[:5]
    if nome == "openrouter":
        env_m = _limpar_aspas(os.environ.get("OPENROUTER_MODEL", ""))
        fixos = [
            "google/gemma-4-31b-it:free",
            "nvidia/nemotron-3.5-lightning:free",
            "google/gemma-4-26b-a4b-it:free",
            "openrouter/free",
        ]
        vivos = _descobrir_modelos_vivos("openrouter", forcar=forcar_descoberta)
        base = ([env_m] if env_m else []) + (vivos if forcar_descoberta and vivos else fixos + vivos)
        return list(dict.fromkeys(x for x in base if x))[:5]
    if nome == "cloudflare":
        m = [CF_TEXT_MODEL, "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/meta/llama-3.1-8b-instruct"]
        return list(dict.fromkeys(x for x in m if x))
    if nome == "nvidia":
        env_m = _limpar_aspas(os.environ.get("NVIDIA_MODEL", ""))
        fixos = [
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            "qwen/qwen4-35b-a3b",
            "google/gemma-3-12b-it",
            "nvidia/nemotron-3-ultra-550b-a55b",
        ]
        vivos = _descobrir_modelos_vivos("nvidia", forcar=forcar_descoberta)
        base = ([env_m] if env_m else []) + (vivos if forcar_descoberta and vivos else fixos + vivos)
        return list(dict.fromkeys(x for x in base if x))[:5]
    return []
'''


def _aplicar_patches_v16_2(src):
    src = _sub_unico(src, 'VERSAO = "2026-12-27-v16.1"', 'VERSAO = "2026-12-27-v16.2"', "VERSAO")

    antigo_mods = (
        "def _provedor_modelos(nome):\n"
        '    if nome == "groq":\n'
        '        m = [GROQ_TEXT_MODEL, "llama-3.1-8b-instant"]\n'
        "        return list(dict.fromkeys(x for x in m if x))\n"
        '    if nome == "openrouter":\n'
        '        m = [OPENROUTER_MODEL, "meta-llama/llama-3.3-70b-instruct:free"]\n'
        "        return list(dict.fromkeys(x for x in m if x))\n"
        '    if nome == "cloudflare":\n'
        '        m = [CF_TEXT_MODEL, "@cf/meta/llama-3.1-8b-instruct"]\n'
        "        return list(dict.fromkeys(x for x in m if x))\n"
        '    if nome == "nvidia":\n'
        '        m = [NVIDIA_MODEL, "meta/llama-3.1-8b-instruct"]\n'
        "        return list(dict.fromkeys(x for x in m if x))\n"
        "    return []"
    )
    src = _sub_unico(src, antigo_mods, BLOCO_MODELOS_AUTO, "provedor_modelos_auto")

    antigo_loop_tail = (
        "                ultimo_mot = f\"HTTP {r.status_code} ({mod})\"\n"
        "                break\n"
        "            except Exception as exc:\n"
        "                ultimo_mot = _sanitizar_segredos_texto(exc)[:90]\n"
        "                _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=180)\n"
        "                return None, f\"{nome}_exc:{ultimo_mot}\", mod\n"
        "    _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=300)\n"
        "    return None, ultimo_mot, (modelos[0] if modelos else \"\")"
    )
    novo_loop_tail = (
        "                ultimo_mot = f\"HTTP {r.status_code} ({mod})\"\n"
        "                break\n"
        "            except Exception as exc:\n"
        "                ultimo_mot = _sanitizar_segredos_texto(exc)[:90]\n"
        "                _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=180)\n"
        "                return None, f\"{nome}_exc:{ultimo_mot}\", mod\n"
        "    if (\"404\" in ultimo_mot or \"410\" in ultimo_mot) and nome in (\"groq\", \"openrouter\", \"nvidia\"):\n"
        "        novos = [m for m in _provedor_modelos(nome, forcar_descoberta=True) if m not in modelos]\n"
        "        for mod2 in novos[:3]:\n"
        "            payload[\"model\"] = mod2\n"
        "            payload.pop(\"response_format\", None)\n"
        "            try:\n"
        "                r2 = requests.post(url, headers=headers, json=payload, timeout=timeout)\n"
        "                if r2.status_code == 200:\n"
        "                    ch2 = (r2.json().get(\"choices\") or [])\n"
        "                    t2 = str(((ch2[0].get(\"message\") or {}) if ch2 else {}).get(\"content\") or \"\").strip()\n"
        "                    if t2:\n"
        "                        if response_json:\n"
        "                            t2 = _strip_json_fences(t2)\n"
        "                        _pool_registrar_ok(nome, mod2)\n"
        "                        return t2, \"ok\", mod2\n"
        "                ultimo_mot = f\"HTTP {r2.status_code} ({mod2})\"\n"
        "            except Exception as exc2:\n"
        "                ultimo_mot = _sanitizar_segredos_texto(exc2)[:90]\n"
        "    _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=300)\n"
        "    return None, ultimo_mot, (modelos[0] if modelos else \"\")"
    )
    src = _sub_unico(src, antigo_loop_tail, novo_loop_tail, "auto_retry_404_410")

    src = _sub_unico(
        src,
        '        txt, mot, mod_usado = _chamar_openai_compat(\n'
        '            nome,\n'
        '            "Responda apenas: OK",\n'
        '            system_txt="",\n'
        '            max_tokens=12,',
        '        txt, mot, mod_usado = _chamar_openai_compat(\n'
        '            nome,\n'
        '            "Responda apenas: OK",\n'
        '            system_txt="",\n'
        '            max_tokens=64,',
        "testepool_tokens_64",
    )

    src = _sub_unico(
        src,
        "| testepool=on\",",
        "| testepool=on | auto_mod=on\",",
        "health_auto_mod",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_1()
    final_src = _aplicar_patches_v16_2(base_src)
    with open(OUT_V16_2, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v16.2 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.2 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_2}
    exec(compile(final_src, OUT_V16_2, "exec"), ns)


if __name__ == "__main__":
    _main()
