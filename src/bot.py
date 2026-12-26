# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.18 (encadeado na base imutavel aaaccbe)
# ==============================================================================
# Correcao cirurgica de sincronia voz x legenda nos Shorts de ACHADOS MAGNUM:
#   - Usa timestamps EXATOS de WordBoundary (e SentenceBoundary como plano B)
#     direto do stream do edge_tts (0 API extra, 0 CPU extra, sincronia exata
#     no milissegundo — inclusive quando a voz le "R$ 882,00" ou "750W"!).
#   - Compativel com edge_tts v7+ (boundary="WordBoundary") e v6.x (fallback).
#   - Fallback fonetico PT-BR em _dividir_legendas_tempo (pondera R$, numeros,
#     % e pausas de pontuacao caso nao venham marcas do TTS).
#   - Tudo do v15.17 (ach_com=full_unificado, ach_tts=fix(0%), ach_hook=4beat,
#     ach_motion=kb24, logo pos-pi, vinheta, diario 20h, CONTAS_ISOLADAS) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "aaaccbe"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "7a74285f4f3987dd7ff8340b2d2c38317bfe41dfc8671995371f29048f4e39f2"
CACHE_BASE = "/tmp/_magnum_v15_17_launcher.py"
OUT_V15_17 = "/tmp/bot_magnum_v15_17.py"
OUT_V15_18 = "/tmp/bot_magnum_v15_18.py"


def _baixar_e_gerar_v15_17():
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
    with open(OUT_V15_17, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.18 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_18(src):
    # 1) Versao
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-26-v15.17"',
        'VERSAO = "2026-12-26-v15.18"',
    )

    # 2) _gerar_tts_edge com captura de WordBoundary / SentenceBoundary em tempo real
    #    + agrupador exato + fallback fonetico PT-BR para _dividir_legendas_tempo
    old_tts_and_leg = (
        'def _gerar_tts_edge(texto, caminho_mp3, voz=None):\n'
        '    import asyncio\n'
        '    import edge_tts\n'
        '\n'
        '    vozes = [voz or TTS_VOZ_ACHADOS, "pt-BR-FranciscaNeural"]\n'
        '    ultimo_exc = None\n'
        '    for v in vozes:\n'
        '        try:\n'
        '            async def _run():\n'
        '                comm = edge_tts.Communicate(texto, voice=v, rate="+0%")\n'
        '                await comm.save(caminho_mp3)\n'
        '\n'
        '            asyncio.run(_run())\n'
        '            if os.path.exists(caminho_mp3) and os.path.getsize(caminho_mp3) > 800:\n'
        '                return True, v\n'
        '        except Exception as exc:\n'
        '            ultimo_exc = exc\n'
        '    return False, str(ultimo_exc)[:80]\n'
        '\n'
        '\n'
        'def _dividir_legendas_tempo(texto, duracao):\n'
        '    palavras = re.sub(r"\\s+", " ", str(texto or "")).strip().split()\n'
        '    if not palavras or duracao <= 0:\n'
        '        return []\n'
        '    blocos = []\n'
        '    for i in range(0, len(palavras), 4):\n'
        '        blocos.append(" ".join(palavras[i : i + 4]))\n'
        '    peso_total = sum(max(len(b), 1) for b in blocos)\n'
        '    t = 0.0\n'
        '    saida = []\n'
        '    for b in blocos:\n'
        '        dt = duracao * (max(len(b), 1) / peso_total)\n'
        '        saida.append((round(t, 2), round(min(duracao, t + dt), 2), b))\n'
        '        t += dt\n'
        '    return saida'
    )
    new_tts_and_leg = (
        'def _gerar_tts_edge(texto, caminho_mp3, voz=None, return_marks=False):\n'
        '    import asyncio\n'
        '    import edge_tts\n'
        '\n'
        '    vozes = [voz or TTS_VOZ_ACHADOS, "pt-BR-FranciscaNeural"]\n'
        '    ultimo_exc = None\n'
        '    for v in vozes:\n'
        '        try:\n'
        '            marcas_wb = []\n'
        '            marcas_sb = []\n'
        '\n'
        '            async def _run():\n'
        '                try:\n'
        '                    comm = edge_tts.Communicate(texto, voice=v, rate="+0%", boundary="WordBoundary")\n'
        '                except TypeError:\n'
        '                    comm = edge_tts.Communicate(texto, voice=v, rate="+0%")\n'
        '                with open(caminho_mp3, "wb") as fp:\n'
        '                    async for chunk in comm.stream():\n'
        '                        ctype = chunk.get("type")\n'
        '                        if ctype == "audio" and chunk.get("data"):\n'
        '                            fp.write(chunk["data"])\n'
        '                        elif ctype == "WordBoundary":\n'
        '                            txt_w = str(chunk.get("text") or "").strip()\n'
        '                            if txt_w:\n'
        '                                off_s = float(chunk.get("offset", 0) or 0) / 10_000_000.0\n'
        '                                dur_s = float(chunk.get("duration", 0) or 0) / 10_000_000.0\n'
        '                                marcas_wb.append((off_s, off_s + max(dur_s, 0.04), txt_w))\n'
        '                        elif ctype == "SentenceBoundary":\n'
        '                            txt_s = str(chunk.get("text") or "").strip()\n'
        '                            if txt_s:\n'
        '                                off_s = float(chunk.get("offset", 0) or 0) / 10_000_000.0\n'
        '                                dur_s = float(chunk.get("duration", 0) or 0) / 10_000_000.0\n'
        '                                marcas_sb.append((off_s, off_s + max(dur_s, 0.15), txt_s))\n'
        '\n'
        '            asyncio.run(_run())\n'
        '            if os.path.exists(caminho_mp3) and os.path.getsize(caminho_mp3) > 800:\n'
        '                marcas = {"wb": marcas_wb, "sb": marcas_sb}\n'
        '                return (True, v, marcas) if return_marks else (True, v)\n'
        '        except Exception as exc:\n'
        '            ultimo_exc = exc\n'
        '    return (False, str(ultimo_exc)[:80], {"wb": [], "sb": []}) if return_marks else (False, str(ultimo_exc)[:80])\n'
        '\n'
        '\n'
        'def _peso_fonetico_ptbr(trecho):\n'
        '    s = str(trecho or "").strip()\n'
        '    if not s:\n'
        '        return 1.0\n'
        '    peso = float(len(s))\n'
        '    # "R$ 882,00" tem poucos caracteres mas leva ~2s falado em PT-BR!\n'
        '    peso += 26.0 * len(re.findall(r"R\\$\\s*\\d+(?:[.,]\\d+)*", s, flags=re.IGNORECASE))\n'
        '    peso += 5.5 * len(re.findall(r"\\d", s))\n'
        '    peso += 11.0 * s.count("%")\n'
        '    peso += 12.0 * len(re.findall(r"[.!?]+", s))\n'
        '    peso += 5.0 * len(re.findall(r"[,;:]+", s))\n'
        '    return max(peso, 1.0)\n'
        '\n'
        '\n'
        'def _agrupar_legendas_marcas(marcas, duracao):\n'
        '    wb = list((marcas or {}).get("wb") or []) if isinstance(marcas, dict) else []\n'
        '    sb = list((marcas or {}).get("sb") or []) if isinstance(marcas, dict) else []\n'
        '\n'
        '    if wb:\n'
        '        wb.sort(key=lambda x: x[0])\n'
        '        blocos = []\n'
        '        atual = []\n'
        '        for s_w, e_w, txt_w in wb:\n'
        '            if atual:\n'
        '                pausa = s_w - atual[-1][1]\n'
        '                txt_atual = " ".join(x[2] for x in atual)\n'
        '                if (\n'
        '                    len(atual) >= 4\n'
        '                    or pausa > 0.32\n'
        '                    or len(txt_atual) + 1 + len(txt_w) > 28\n'
        '                    or atual[-1][2].endswith((".", "!", "?"))\n'
        '                ):\n'
        '                    blocos.append((atual[0][0], atual[-1][1], txt_atual))\n'
        '                    atual = []\n'
        '            atual.append((s_w, e_w, txt_w))\n'
        '        if atual:\n'
        '            blocos.append((atual[0][0], atual[-1][1], " ".join(x[2] for x in atual)))\n'
        '        saida = []\n'
        '        for idx, (s_b, e_b, txt_b) in enumerate(blocos):\n'
        '            prox_s = blocos[idx + 1][0] if idx + 1 < len(blocos) else duracao\n'
        '            e_fim = min(duracao, max(e_b, min(prox_s - 0.01, e_b + 0.18)))\n'
        '            if e_fim <= s_b:\n'
        '                e_fim = min(duracao, s_b + 0.12)\n'
        '            saida.append((round(max(0.0, s_b), 2), round(e_fim, 2), txt_b))\n'
        '        return saida\n'
        '\n'
        '    if sb:\n'
        '        sb.sort(key=lambda x: x[0])\n'
        '        saida = []\n'
        '        for s_st, e_st, txt_st in sb:\n'
        '            dur_st = max(e_st - s_st, 0.2)\n'
        '            sub = _dividir_legendas_tempo(txt_st, dur_st)\n'
        '            for s_l, e_l, txt_l in sub:\n'
        '                saida.append((round(max(0.0, s_st + s_l), 2), round(min(duracao, s_st + e_l), 2), txt_l))\n'
        '        return saida\n'
        '    return []\n'
        '\n'
        '\n'
        'def _dividir_legendas_tempo(texto, duracao):\n'
        '    palavras = re.sub(r"\\s+", " ", str(texto or "")).strip().split()\n'
        '    if not palavras or duracao <= 0:\n'
        '        return []\n'
        '    blocos = []\n'
        '    for i in range(0, len(palavras), 4):\n'
        '        blocos.append(" ".join(palavras[i : i + 4]))\n'
        '    pesos = [_peso_fonetico_ptbr(b) for b in blocos]\n'
        '    peso_total = sum(pesos) or 1.0\n'
        '    t = 0.0\n'
        '    saida = []\n'
        '    for b, p in zip(blocos, pesos):\n'
        '        dt = duracao * (p / peso_total)\n'
        '        saida.append((round(t, 2), round(min(duracao, t + dt), 2), b))\n'
        '        t += dt\n'
        '    return saida'
    )
    src = _trocar(src, "tts_wb_sync", old_tts_and_leg, new_tts_and_leg)

    # 3) renderizar_short_achados usa as marcas exatas de WordBoundary/SentenceBoundary
    src = _trocar(
        src,
        "render_call_marks",
        'ok_tts, info_tts = _gerar_tts_edge(roteiro["narracao"], caminho_mp3)',
        'ok_tts, info_tts, marcas_tts = _gerar_tts_edge(roteiro["narracao"], caminho_mp3, return_marks=True)',
    )
    src = _trocar(
        src,
        "render_use_marks",
        'legendas = _dividir_legendas_tempo(roteiro["narracao"], dur)',
        'legendas = _agrupar_legendas_marcas(marcas_tts, dur) or _dividir_legendas_tempo(roteiro["narracao"], dur)',
    )

    # 4) Flags no /health
    src = _trocar(
        src,
        "health_flags_v15_18",
        "ach_com=full_unificado",
        "ach_com=full_unificado | ach_leg=edge_wb_sync",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_17()
    final_src = _aplicar_patches_v15_18(base_src)
    with open(OUT_V15_18, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.18 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.18 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_18}
    exec(compile(final_src, OUT_V15_18, "exec"), ns)


if __name__ == "__main__":
    _main()
