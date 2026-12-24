# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-24-v15.5 (encadeado na base imutavel 5f5fd8b)
# ==============================================================================
# Ajuste fino cirurgico sobre v15.4 (audio -14 LUFS / -27 dB 100% INTACTO!):
#   1) leg_y=785 + punch-in y_crop=110: tira a legenda de cima da barba/queixo
#      (caixa ~y=821-959, ainda ~125px acima da v15.2) e evita boca descer no zoom
#   2) abertura_seca real: amplia checagem para a0 < 0.65 (pega fallback -28dB!)
#      cortando silencio inicial (-91dB/-41dB) ate ~0.10s antes da fala real
#   3) gemini_404_fix: remove gemini-2.5-flash (HTTP 404) das filas override
#   4) achados_safezone: todo o Short Achados Magnum (header, #publicidade CONAR,
#      titulo, foto, preco e legenda) agora vive em y=158..834 e x=84..604
#   5) /health limpo: remove rotulos antigos (topo=continuo / progbar=True)
# ==============================================================================
import hashlib
import os
import urllib.request

BASE_COMMIT = "5f5fd8b"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "663565efbee439ea0486e3d704dd556189f890e63a090b5b9ea2636a429caa18"
CACHE_BASE = "/tmp/_magnum_v15_4_base.py"
OUT_V15_5 = "/tmp/bot_magnum_v15_5.py"


def _baixar_e_validar_base():
    raw = b""
    if os.path.exists(CACHE_BASE):
        with open(CACHE_BASE, "rb") as f:
            cand = f.read()
        if hashlib.sha256(cand).hexdigest() == BASE_SHA256:
            raw = cand
    if not raw:
        req = urllib.request.Request(BASE_URL, headers={"User-Agent": "bot-magnum-v15.5"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
        got = hashlib.sha256(raw).hexdigest()
        if got != BASE_SHA256:
            raise RuntimeError(f"SHA256 inesperado da base v15.4: {got}")
        with open(CACHE_BASE, "wb") as f:
            f.write(raw)
    # ATENCAO: __name__ == "__main__" obrigatorio para gerar /tmp/bot_magnum_v15_4.py em container limpo!
    env_old = os.environ.get("MAGNUM_ONLY_BUILD")
    os.environ["MAGNUM_ONLY_BUILD"] = "1"
    try:
        ns = {"__name__": "__main__", "__file__": CACHE_BASE}
        exec(compile(raw.decode("utf-8"), CACHE_BASE, "exec"), ns)
    finally:
        if env_old is None:
            os.environ.pop("MAGNUM_ONLY_BUILD", None)
        else:
            os.environ["MAGNUM_ONLY_BUILD"] = env_old
    v15_4_path = "/tmp/bot_magnum_v15_4.py"
    if not os.path.exists(v15_4_path):
        raise RuntimeError("Base v15.4 nao gerou /tmp/bot_magnum_v15_4.py")
    with open(v15_4_path, "r", encoding="utf-8") as f:
        return f.read()


def _sub(code, tag, old, new):
    cnt = code.count(old)
    if cnt != 1:
        raise RuntimeError(f"Patch [{tag}] esperava 1 ocorrencia, achou {cnt}")
    return code.replace(old, new, 1)


def _sub_all(code, tag, old, new, esperado):
    cnt = code.count(old)
    if cnt != esperado:
        raise RuntimeError(f"Patch [{tag}] esperava {esperado} ocorrencias, achou {cnt}")
    return code.replace(old, new)


def _sub_span(code, tag, start_m, end_m, new):
    if code.count(start_m) != 1:
        raise RuntimeError(f"Patch [{tag}] start_m={code.count(start_m)}")
    i = code.index(start_m)
    j = code.find(end_m, i + len(start_m))
    if j == -1:
        raise RuntimeError(f"Patch [{tag}] end_m ausente")
    return code[:i] + new + code[j + len(end_m):]


def _aplicar_patches_v15_5(src):
    # 1. Versao
    src = _sub(src, "versao", 'VERSAO = "2026-12-24-v15.4"', 'VERSAO = "2026-12-24-v15.5"')

    # 2. Legenda abaixo da barba/queixo (y=785 -> box ~821-959) + punch-in sobe o rosto (y_crop=110)
    src = _sub(
        src,
        "leg_y_785",
        "ESTOICO_LEG_Y = 690  # Zona segura universal 2025-26 (box ~y=726-864, acima UI e abaixo da boca)",
        "ESTOICO_LEG_Y = 785  # Sweet spot barba livre (box ~y=821-959, ~125px acima da v15.2)",
    )
    src = _sub(
        src,
        "punch_in_ycrop",
        'f"[vb1]scale=806:1434:flags=fast_bilinear,crop=720:1280:43:64[vbz];"',
        'f"[vb1]scale=806:1434:flags=fast_bilinear,crop=720:1280:43:110[vbz];"',
    )

    # 3. abertura_seca real: pega tambem fallback -28dB (quando a0 vem em 0.47s!)
    src = _sub(
        src,
        "abertura_seca_v15_5",
        '''            if a0 < 0.12 and duracao_total > 4.0:
                segs_ini = _rodar_silencedetect(caminho_video, min(duracao_total, 4.0), "-30dB", 0.20, 0.06)
                if segs_ini and 0.18 <= segs_ini[0][0] <= 1.20 and (b0 - segs_ini[0][0]) > 1.2:
                    a0 = round(max(0.0, segs_ini[0][0] - 0.04), 2)
                    ajustou_ini = True''',
        '''            if a0 < 0.65 and duracao_total > 4.0:
                segs_ini = _rodar_silencedetect(caminho_video, min(duracao_total, 4.0), "-30dB", 0.20, 0.06)
                if segs_ini and max(0.18, a0 + 0.08) <= segs_ini[0][0] <= 1.80 and (b0 - segs_ini[0][0]) > 1.2:
                    a0 = round(max(0.0, segs_ini[0][0] - 0.04), 2)
                    ajustou_ini = True''',
    )

    # 4. Fim do gemini-2.5-flash HTTP 404 (vai direto nos modelos ativos)
    src = _sub_all(
        src,
        "gem_404_meta",
        'modelos_override=["gemini-2.5-flash", "gemini-4-hydrogen", "gemini-3.5-flash-lite"]',
        'modelos_override=["gemini-4-hydrogen", "gemini-3.5-flash-lite"]',
        2,
    )
    src = _sub_all(
        src,
        "gem_404_other",
        'modelos_override=["gemini-4-hydrogen", "gemini-2.5-flash"]',
        'modelos_override=["gemini-4-hydrogen", "gemini-3.5-flash-lite"]',
        2,
    )

    # 5. Achados Magnum na zona segura universal (y=158..834, x=84..604) preservando CONAR + preco + CTA
    src = _sub_span(
        src,
        "achados_safe_base",
        "    f_topo = _carregar_fonte(34)",
        '        draw_f.text((W // 2, caixa_y + caixa_h // 2), "OFERTA\\nCONFERIDA", fill=(255, 204, 77), font=f_preco, anchor="mm", align="center")',
        '''    x0_s, x1_s = 84, 604
    w_s, cx_s = x1_s - x0_s, (x0_s + x1_s) // 2
    f_topo = _carregar_fonte(30)
    f_tit = _carregar_fonte(27)
    f_preco = _carregar_fonte(50)
    f_loja = _carregar_fonte(24)
    f_leg = _carregar_fonte(26)
    f_conar = _carregar_fonte(19)

    fundo = Image.new("RGB", (W, H), (14, 18, 28))
    draw_f = ImageDraw.Draw(fundo)
    # Cabecalho ACHADOS MAGNUM + #publicidade CONAR sempre visiveis dentro da zona segura (y=158..248)
    draw_f.rounded_rectangle([x0_s, 158, x1_s, 218], radius=16, fill=(214, 148, 24))
    draw_f.text((cx_s, 188), "ACHADOS MAGNUM", fill=(12, 14, 20), font=f_topo, anchor="mm")
    draw_f.text(
        (cx_s, 236),
        "#publicidade · Link de afiliado",
        fill=(210, 220, 232),
        font=f_conar,
        anchor="mm",
    )

    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, w_s - 20)[:2]
    y_t = 272
    for ln in tit_linhas:
        draw_f.text((cx_s, y_t), ln, fill=(248, 250, 252), font=f_tit, anchor="mm")
        y_t += 32

    # Card de preco + loja/desconto acima do limite inferior universal (y=640..742)
    draw_f.rounded_rectangle([x0_s, 640, x1_s, 742], radius=18, fill=(24, 31, 48), outline=(214, 148, 24), width=4)
    draw_f.text((cx_s, 678), formatar_brl(oferta["preco"]), fill=(255, 204, 77), font=f_preco, anchor="mm")
    info_extra = oferta["loja"]
    if oferta.get("preco_antigo", 0) > oferta["preco"] and oferta.get("desconto_pct", 0) >= 5:
        info_extra += f" · -{oferta['desconto_pct']}% OFF"
    draw_f.text((cx_s, 720), info_extra, fill=(210, 220, 232), font=f_loja, anchor="mm")

    caixa_x, caixa_y, caixa_w, caixa_h = 114, 338, 460, 290
    if img_prod is None:
        draw_f.rounded_rectangle(
            [caixa_x, caixa_y, caixa_x + caixa_w, caixa_y + caixa_h],
            radius=24,
            fill=(30, 38, 56),
            outline=(214, 148, 24),
            width=3,
        )
        draw_f.text((cx_s, caixa_y + caixa_h // 2), "OFERTA\\nCONFERIDA", fill=(255, 204, 77), font=f_preco, anchor="mm", align="center")''',
    )
    src = _sub_span(
        src,
        "achados_safe_leg",
        "                linhas_l = _quebrar_linhas(d, leg_txt.upper(), f_leg, W - 96)[:2]",
        "                    yl += 48",
        '''                linhas_l = _quebrar_linhas(d, leg_txt.upper(), f_leg, w_s - 40)[:2]
                lh = len(linhas_l) * 32 + 18
                y0 = 752
                d.rounded_rectangle([x0_s, y0, x1_s, y0 + lh], radius=14, fill=(8, 10, 16))
                yl = y0 + 25
                for ln in linhas_l:
                    d.text((cx_s, yl), ln, fill=(255, 232, 130), font=f_leg, anchor="mm")
                    yl += 32''',
    )

    # 6. /health limpo e fiel ao comportamento real da v15.5
    src = _sub(
        src,
        "health_line_1",
        'topo=continuo(hook={ESTOICO_HOOK_S:.1f}s) | ouro=seletivo | punch_in=groq_sync | trilhas={len(CATALOGO_TRILHAS)}_ccby4+4_lavfi | safezone=y690_x84_604 | hook_y=160 | loop_clean=on | dm_share=on | hook_guard=on | meta_auto=on | dedup_pre_lote=on | abertura_seca=on | preview_tg=480p",',
        'topo=limpo(hook={ESTOICO_HOOK_S:.1f}s) | ouro=seletivo | punch_in=groq_sync | trilhas={len(CATALOGO_TRILHAS)}_ccby4+4_lavfi | safezone=y785_x84_604 | pi_ycrop=110 | ach_safe=y158_834 | hook_y=160 | loop_clean=on | dm_share=on | gem_404=fix | dedup_pre_lote=on | abertura_seca=on | preview_tg=480p",',
    )
    src = _sub(
        src,
        "health_line_2",
        "progbar={ESTOICO_PROGBAR} |",
        "progbar=off |",
    )

    return src


def _main():
    base_src = _baixar_e_validar_base()
    final_src = _aplicar_patches_v15_5(base_src)
    with open(OUT_V15_5, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.5 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.5 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_5}
    exec(compile(final_src, OUT_V15_5, "exec"), ns)


if __name__ == "__main__":
    _main()
