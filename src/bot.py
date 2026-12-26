# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.11 (encadeado na base imutavel da64425)
# ==============================================================================
# Correcao cirurgica sobre v15.10:
#   - O logo do tigre branco sai da camada de vinheta (_criar_png_topo_estudio)
#     e passa a ser aplicado em _queimar_legendas_em_lotes DEPOIS do punch-in
#     (zoom+crop 806x1434 -> 720x1280:43:110), com overlay=38:42 fixo em 100%
#     dos frames (74x74, opacidade 78%). Nunca mais some quando aproxima!
#   - De bonus: FFmpeg mistura apenas 74x74 px (ainda mais leve na CPU Free).
# Tudo da v15.10 (vinheta+contraste, diario 20h, link afiliado nos Kits,
# grade 2x2, API discreta, audio -14 LUFS / -27 dB e CONTAS_ISOLADAS) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "da64425"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "a2eabd45920a6f209c81c52c93f043840f010a8def766b12e4e7df356ed949ee"
CACHE_BASE = "/tmp/_magnum_v15_10_launcher.py"
OUT_V15_10 = "/tmp/bot_magnum_v15_10.py"
OUT_V15_11 = "/tmp/bot_magnum_v15_11.py"


def _baixar_e_gerar_v15_10():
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
    with open(OUT_V15_10, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.11 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_11(src):
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-26-v15.10"',
        'VERSAO = "2026-12-26-v15.11"',
    )

    # 1) Remove o logo de dentro da vinheta (evita duplicata cortada no punch-in)
    old_logo_vinheta = '''    mask_full = alpha_mask.resize((largura, altura), Image.BILINEAR)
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
    new_logo_vinheta = '''    mask_full = alpha_mask.resize((largura, altura), Image.BILINEAR)
    im = Image.new("RGBA", (largura, altura), (8, 9, 12, 255))
    im.putalpha(mask_full)
    im.save(caminho_png)'''
    src = _trocar(src, "remove_logo_vinheta", old_logo_vinheta, new_logo_vinheta)

    # 2) Helper dedicado para gerar logo_dom.png (74x74 RGBA, opacidade 78%)
    helper_logo = '''def _criar_png_logo_dom(caminho_png, tam=74, opacidade=0.78):
    try:
        import base64 as _b64, io as _io
        _logo_bytes = _b64.b64decode(_LOGO_DOM_B64)
        _logo = Image.open(_io.BytesIO(_logo_bytes)).convert("RGBA")
        _logo = _logo.resize((int(tam), int(tam)), Image.LANCZOS)
        _a = _logo.getchannel("A").point(lambda v: 0 if v <= 12 else int(v * opacidade))
        _logo.putalpha(_a)
        _logo.save(caminho_png)
        return os.path.exists(caminho_png)
    except Exception:
        return False


def _criar_png_topo_estudio('''
    src = _trocar(src, "helper_logo_dom", "def _criar_png_topo_estudio(", helper_logo)

    # 3) Aplica o logo DEPOIS do punch-in [vpi] (fixo no canto sup. esq. em 100% dos frames)
    old_pos_pi = '''                    f"[vb0][vbz]overlay=0:0:format=yuv420:enable='gte(t,{pt:.2f})'[vpi]"
                )
                last = "[vpi]"'''
    new_pos_pi = '''                    f"[vb0][vbz]overlay=0:0:format=yuv420:enable='gte(t,{pt:.2f})'[vpi]"
                )
                last = "[vpi]"

            if eh_primeiro:
                p_logo = f"{prefixo_tmp}_logo_dom.png"
                if _criar_png_logo_dom(p_logo, tam=74, opacidade=0.78):
                    lote_pngs.append(p_logo)
                    inputs.extend(["-i", p_logo])
                    nxt = f"[ov{in_idx}]"
                    ov_filtros.append(f"{last}[{in_idx}:v]overlay=38:42:format=yuv420{nxt}")
                    last = nxt
                    in_idx += 1'''
    src = _trocar(src, "logo_pos_pi", old_pos_pi, new_pos_pi)

    # 4) Flag clara no /health
    src = _trocar(
        src,
        "health_logo_pos_pi",
        "logo_dom=on",
        "logo_dom=on(pos_pi)",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_10()
    final_src = _aplicar_patches_v15_11(base_src)
    with open(OUT_V15_11, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.11 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.11 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_11}
    exec(compile(final_src, OUT_V15_11, "exec"), ns)


if __name__ == "__main__":
    _main()
