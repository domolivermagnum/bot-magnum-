# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-26-v15.16 (encadeado na base imutavel 6b09846)
# ==============================================================================
# Upgrade cirurgico nos Shorts de ACHADOS MAGNUM (zero custo, Render Free):
#   - Corrige voz atropelada: edge_tts rate "+8%" -> "+0%" (fala limpa).
#   - Sanitizador anti-"359%": detecta quando a IA troca REAIS por % (ou % >= 95)
#     e corrige automaticamente para "R$ X" sem quebrar descontos reais.
#   - Roteiro 4-atos com gancho forte (proibe "Procurando..."), desejo real,
#     ancoragem limpa de preco e CTA natural (100% honesto / CONAR).
#   - Movimento de estudio real: cache de base_p fora do loop (mais rapido na
#     CPU Free!), Ken Burns 1.04->1.24 com pan/deriva suave, glow radial de
#     estudio, preco "De R$ X" riscado -> "R$ Y", pulso discreto na borda do
#     card de preco e barra de progresso dourada dentro da zona segura.
#   - 1o Comentario pronto (1 toque copia, <= 250) com preco + loja +
#     t.me/achadosmagnum + #publicidade em TODOS os 5 Kits de Achados Magnum.
#   - Estoicismo, logo pos-pi, vinheta, diario 20h, LinkedIn so Estoicismo,
#     com_1toque, audio -14 LUFS / -27 dB e CONTAS_ISOLADAS 100% INTACTOS!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "6b09846"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "99565130b8de3c573f948be2adf4bc451a30ff0cb4c4ee413a4428ffb5f6b0db"
CACHE_BASE = "/tmp/_magnum_v15_15_launcher.py"
OUT_V15_15 = "/tmp/bot_magnum_v15_15.py"
OUT_V15_16 = "/tmp/bot_magnum_v15_16.py"


def _baixar_e_gerar_v15_15():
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
    with open(OUT_V15_15, "r", encoding="utf-8") as f:
        return f.read()


def _trocar(src, tag, old, new):
    count = src.count(old)
    if count != 1:
        raise RuntimeError(f"[v15.16 patch:{tag}] Esperava 1 ocorrencia, achei {count}")
    return src.replace(old, new, 1)


def _aplicar_patches_v15_16(src):
    # 1) Versao
    src = _trocar(
        src,
        "versao",
        'VERSAO = "2026-12-26-v15.15"',
        'VERSAO = "2026-12-26-v15.16"',
    )

    # 2) Helper 1o Comentario de Achados Magnum + integracao nos 5 Kits Achados
    old_ach_head = (
        '        bloco_preco = f"💰 {preco_of}\\n" if preco_of else ""\n'
        '        funil_tg = f"Mais ofertas: {TELEGRAM_ACHADOS_URL}"'
    )
    new_ach_head = (
        '        bloco_preco = f"💰 {preco_of}\\n" if preco_of else ""\n'
        '        funil_tg = f"Mais ofertas: {TELEGRAM_ACHADOS_URL}"\n'
        '        loja_of = str(oferta.get("loja") or "Loja oficial").strip()\n'
        '        desc_of = int(oferta.get("desconto_pct", 0) or 0)\n'
        '        info_desc_com = f" -{desc_of}% OFF" if desc_of >= 5 else ""\n'
        '        linha_of_com = f"Oferta conferida: {preco_of} ({loja_of}{info_desc_com})" if preco_of else f"Oferta conferida ({loja_of})"\n'
        '        com_ach_raw = _limpar_contas_isoladas_texto(\n'
        '            f"{linha_of_com}\\nMais achados 24h: t.me/achadosmagnum\\n#publicidade"\n'
        '        )\n'
        '        com_ach_copy = com_ach_raw[:250]'
    )
    src = _trocar(src, "ach_com_helper", old_ach_head, new_ach_head)

    for tag_k, needle, repl in [
        (
            "ach_com_yt",
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "dica": "⚠️ CANAL DE PROPAGANDA:',
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "comentario_unificado": com_ach_raw,\n                "comentario_unificado_copy": com_ach_copy,\n                "dica": "⚠️ CANAL DE PROPAGANDA:',
        ),
        (
            "ach_com_ig",
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "dica": "No Reels a legenda não é clicável:',
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "comentario_unificado": com_ach_raw,\n                "comentario_unificado_copy": com_ach_copy,\n                "dica": "No Reels a legenda não é clicável:',
        ),
        (
            "ach_com_fb",
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "dica": "No Facebook Reels:',
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "comentario_unificado": com_ach_raw,\n                "comentario_unificado_copy": com_ach_copy,\n                "dica": "No Facebook Reels:',
        ),
        (
            "ach_com_tt",
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app) e salve na pasta/playlist \'Achados Magnum\'',
            '                "canal_tg_url": TELEGRAM_ACHADOS_URL,\n                "comentario_unificado": com_ach_raw,\n                "comentario_unificado_copy": com_ach_copy,\n                "dica": "No TikTok @dom.oliver7: publique o MP4 pronto (zero edição no app) e salve na pasta/playlist \'Achados Magnum\'',
        ),
        (
            "ach_com_wa",
            '            "canal_tg_url": TELEGRAM_ACHADOS_URL,\n            "dica": "No Canal WhatsApp o link é 100% clicável.',
            '            "canal_tg_url": TELEGRAM_ACHADOS_URL,\n            "comentario_unificado": com_ach_raw,\n            "comentario_unificado_copy": com_ach_copy,\n            "dica": "No Canal WhatsApp o link é 100% clicável.',
        ),
    ]:
        src = _trocar(src, tag_k, needle, repl)

    # 3) Sanitizador anti-"359%" + roteiro 4-atos com gancho real de compra
    old_roteiro = (
        'def gerar_roteiro_short_achados(oferta):\n'
        '    preco_txt = formatar_brl(oferta["preco"])\n'
        '    nome_curto = re.sub(r"\\s+", " ", str(oferta["titulo"])).strip()[:58]\n'
        '    desc = int(oferta.get("desconto_pct", 0) or 0)\n'
        '    preco_ant = float(oferta.get("preco_antigo", 0) or 0)\n'
        '    benef = [str(b) for b in (oferta.get("beneficios") or []) if b]\n'
        '\n'
        '    ganchos = [\n'
        '        f"Espera! Olha o preço desse {nome_curto.split()[0]} agora.",\n'
        '        "Antes de comprar mais caro, segura 15 segundos.",\n'
        '        "Achado direto na loja oficial pra você economizar tempo.",\n'
        '    ]\n'
        '    gancho = random.choice(ganchos)\n'
        '\n'
        '    if preco_ant > oferta["preco"] and desc >= 5:\n'
        '        trecho_desc = f" Caiu de {formatar_brl(preco_ant)} para {preco_txt}, {desc} por cento de diferença."\n'
        '    else:\n'
        '        trecho_desc = f" Encontrado por {preco_txt} na {oferta[\'loja\']}."\n'
        '\n'
        '    trecho_benef = f" Destaque real do anúncio: {benef[0]}." if benef else ""\n'
        '    base_narra = (\n'
        '        f"{gancho} {nome_curto}.{trecho_desc}{trecho_benef} "\n'
        '        "Quer o link seguro? Confere no perfil do canal Achados Magnum e entra no Telegram ou WhatsApp. "\n'
        '        "Publicidade: link de afiliado."\n'
        '    )\n'
        '\n'
        '    narracao = base_narra\n'
        '    if GEMINI_API_KEY:\n'
        '        prompt = (\n'
        '            "Escreva um roteiro FALADO em Portugues-BR para Short de 18 a 25 segundos (max 55 palavras).\\n"\n'
        '            "Sem emojis, sem hashtags, sem markdown, apenas o texto corrido para narracao.\\n"\n'
        '            "REGRAS DURAS: comece com um gancho forte nos primeiros 2 segundos; "\n'
        '            "NUNCA invente frete gratis, cupom, estoque acabando, garantia ou desconto falso.\\n"\n'
        '            "Termine com chamada para o perfil/Telegram Achados Magnum e a frase exata: "\n'
        '            "\'Publicidade: link de afiliado.\'\\n"\n'
        '            f"Produto: {nome_curto}\\n"\n'
        '            f"Loja: {oferta[\'loja\']}\\n"\n'
        '            f"Preco real: {preco_txt}\\n"\n'
        '            f"Preco anterior visivel: {formatar_brl(preco_ant) if preco_ant > oferta[\'preco\'] else \'nao informado\'}\\n"\n'
        '            f"Desconto real visivel: {desc if preco_ant > oferta[\'preco\'] else 0}%\\n"\n'
        '            f"Beneficios reais no anuncio: {\' | \'.join(benef) if benef else \'nenhum\'}\\n"\n'
        '        )\n'
        '        ia = chamar_gemini(prompt, max_tokens=180, temperature=0.55)\n'
        '        if ia and 12 <= len(ia.split()) <= 75:\n'
        '            ia_limpo = re.sub(r"[#*`]+", "", ia).strip()\n'
        '            if "publicidade" not in ia_limpo.lower():\n'
        '                ia_limpo = ia_limpo.rstrip(".") + ". Publicidade: link de afiliado."\n'
        '            narracao = ia_limpo'
    )
    new_roteiro = (
        'def _sanitizar_narracao_achados(texto, oferta):\n'
        '    s = re.sub(r"[#*`]+", "", str(texto or ""))\n'
        '    s = re.sub(r"\\s+", " ", s).strip()\n'
        '    preco = float(oferta.get("preco", 0) or 0)\n'
        '    preco_ant = float(oferta.get("preco_antigo", 0) or 0)\n'
        '    desc = int(oferta.get("desconto_pct", 0) or 0)\n'
        '\n'
        '    def _fix_pct(m):\n'
        '        num_raw = m.group(1)\n'
        '        try:\n'
        '            val = float(num_raw.replace(".", "").replace(",", "."))\n'
        '        except Exception:\n'
        '            return m.group(0)\n'
        '        eh_desc_real = (desc >= 5 and abs(val - desc) <= 1.0 and val < 95)\n'
        '        if eh_desc_real:\n'
        '            return m.group(0)\n'
        '        eh_preco_trocado = (\n'
        '            val >= 95\n'
        '            or (preco_ant > 0 and abs(val - preco_ant) <= 2.0)\n'
        '            or (preco > 0 and abs(val - preco) <= 2.0)\n'
        '        )\n'
        '        if eh_preco_trocado:\n'
        '            return f"R$ {num_raw}"\n'
        '        return m.group(0)\n'
        '\n'
        '    s = re.sub(r"(\\d{1,5}(?:[.,]\\d{1,2})?)\\s*(?:%|por\\s+cento\\b)", _fix_pct, s, flags=re.IGNORECASE)\n'
        '    # Evita frases longas demais atropelando a voz perto de R$\n'
        '    s = re.sub(r"\\s*:\\s*(?=R\\$)", " ", s)\n'
        '    s = re.sub(r"([.!?])(?=\\S)", r"\\1 ", s)\n'
        '    s = re.sub(r"\\s{2,}", " ", s).strip()\n'
        '    if "publicidade" not in s.lower():\n'
        '        s = s.rstrip(".") + ". Publicidade: link de afiliado."\n'
        '    return s\n'
        '\n'
        '\n'
        'def gerar_roteiro_short_achados(oferta):\n'
        '    preco_txt = formatar_brl(oferta["preco"])\n'
        '    nome_curto = re.sub(r"\\s+", " ", str(oferta["titulo"])).strip()[:58]\n'
        '    desc = int(oferta.get("desconto_pct", 0) or 0)\n'
        '    preco_ant = float(oferta.get("preco_antigo", 0) or 0)\n'
        '    benef = [str(b) for b in (oferta.get("beneficios") or []) if b]\n'
        '    tem_desc = (preco_ant > oferta["preco"] and desc >= 5)\n'
        '\n'
        '    if tem_desc:\n'
        '        ganchos = [\n'
        '            f"Pagar {formatar_brl(preco_ant)} nisso aqui? Nem pensar.",\n'
        '            f"Queda real de {desc} por cento em loja oficial.",\n'
        '            f"Baixou {desc} por cento de verdade. Presta atenção.",\n'
        '        ]\n'
        '    else:\n'
        '        ganchos = [\n'
        '            f"Se você tava de olho nisso, olha o preço agora.",\n'
        '            f"Achado direto na {oferta[\'loja\']} pra parar de pagar caro.",\n'
        '            f"Antes de fechar compra cara, segura 15 segundos.",\n'
        '        ]\n'
        '    gancho = random.choice(ganchos)\n'
        '\n'
        '    if tem_desc:\n'
        '        trecho_desc = f" Caiu de {formatar_brl(preco_ant)} para {preco_txt}. São {desc} por cento a menos."\n'
        '    else:\n'
        '        trecho_desc = f" Sai por {preco_txt} na {oferta[\'loja\']}."\n'
        '\n'
        '    trecho_benef = f" {benef[0].rstrip(\'.\')}." if benef else ""\n'
        '    base_narra = (\n'
        '        f"{gancho} É o {nome_curto}.{trecho_benef}{trecho_desc} "\n'
        '        "Quer o link seguro? Tá no perfil e no Telegram Achados Magnum. "\n'
        '        "Publicidade: link de afiliado."\n'
        '    )\n'
        '\n'
        '    narracao = _sanitizar_narracao_achados(base_narra, oferta)\n'
        '    if GEMINI_API_KEY:\n'
        '        prompt = (\n'
        '            "Escreva um roteiro FALADO em Portugues-BR para Short de venda (18 a 23 segundos, max 52 palavras).\\n"\n'
        '            "Sem emojis, sem hashtags, sem markdown. Use frases CURTAS e pausas com ponto final.\\n"\n'
        '            "ESTRUTURA EM 4 ATOS:\\n"\n'
        '            "1) GANCHO (0-3s): PROIBIDO comecar com Procurando, Voce sabia, Quer um ou Ola. Comece no choque de preco ou desejo.\\n"\n'
        '            "2) DESEJO (3-10s): 1 frase curta mostrando uma cena real de uso usando SO fatos do anuncio.\\n"\n'
        '            "3) ANCORAGEM (10-16s): Preco antigo e novo SEMPRE em REAIS (ex: R$ 359,00 para R$ 269,25). NUNCA coloque % em preco!\\n"\n'
        '            "4) CTA (16-22s): Mande pro primeiro comentario/perfil e Telegram Achados Magnum, encerrando com: \'Publicidade: link de afiliado.\'\\n"\n'
        '            "PROIBIDO inventar frete gratis, cupom, estoque acabando, garantia ou desconto falso.\\n"\n'
        '            f"Produto: {nome_curto}\\n"\n'
        '            f"Loja: {oferta[\'loja\']}\\n"\n'
        '            f"Preco ATUAL (em REAIS): {preco_txt}\\n"\n'
        '            f"Preco ANTERIOR (em REAIS, NUNCA %!): {formatar_brl(preco_ant) if tem_desc else \'nao informado\'}\\n"\n'
        '            f"Desconto (unico numero que leva %): {desc if tem_desc else 0}%\\n"\n'
        '            f"Beneficios reais no anuncio: {\' | \'.join(benef) if benef else \'nenhum\'}\\n"\n'
        '        )\n'
        '        ia = chamar_gemini(prompt, max_tokens=190, temperature=0.52)\n'
        '        if ia and 14 <= len(ia.split()) <= 72:\n'
        '            ia_limpo = _sanitizar_narracao_achados(ia, oferta)\n'
        '            pcts_estranhos = [\n'
        '                float(x.replace(".", "").replace(",", "."))\n'
        '                for x in re.findall(r"(\\d{1,5}(?:[.,]\\d{1,2})?)\\s*(?:%|por\\s+cento\\b)", ia_limpo, flags=re.IGNORECASE)\n'
        '            ]\n'
        '            if not any(v >= 95 for v in pcts_estranhos):\n'
        '                narracao = ia_limpo'
    )
    src = _trocar(src, "roteiro_4atos_sanit", old_roteiro, new_roteiro)

    # 4) TTS em ritmo natural (+0%) — elimina atropelo de palavras e numeros
    src = _trocar(
        src,
        "tts_rate_natural",
        'comm = edge_tts.Communicate(texto, voice=v, rate="+8%")',
        'comm = edge_tts.Communicate(texto, voice=v, rate="+0%")',
    )

    # 5) Visual de estudio + movimento de camera real (cache base_p fora do loop!)
    old_render_setup = (
        '    fundo = Image.new("RGB", (W, H), (14, 18, 28))\n'
        '    draw_f = ImageDraw.Draw(fundo)\n'
        '    # Cabecalho ACHADOS MAGNUM + #publicidade CONAR sempre visiveis dentro da zona segura (y=158..248)\n'
        '    draw_f.rounded_rectangle([x0_s, 158, x1_s, 218], radius=16, fill=(214, 148, 24))\n'
        '    draw_f.text((cx_s, 188), "ACHADOS MAGNUM", fill=(12, 14, 20), font=f_topo, anchor="mm")\n'
        '    draw_f.text(\n'
        '        (cx_s, 236),\n'
        '        "#publicidade · Link de afiliado",\n'
        '        fill=(210, 220, 232),\n'
        '        font=f_conar,\n'
        '        anchor="mm",\n'
        '    )\n'
        '\n'
        '    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, w_s - 20)[:2]\n'
        '    y_t = 272\n'
        '    for ln in tit_linhas:\n'
        '        draw_f.text((cx_s, y_t), ln, fill=(248, 250, 252), font=f_tit, anchor="mm")\n'
        '        y_t += 32\n'
        '\n'
        '    # Card de preco + loja/desconto acima do limite inferior universal (y=640..742)\n'
        '    draw_f.rounded_rectangle([x0_s, 640, x1_s, 742], radius=18, fill=(24, 31, 48), outline=(214, 148, 24), width=4)\n'
        '    draw_f.text((cx_s, 678), formatar_brl(oferta["preco"]), fill=(255, 204, 77), font=f_preco, anchor="mm")\n'
        '    info_extra = oferta["loja"]\n'
        '    if oferta.get("preco_antigo", 0) > oferta["preco"] and oferta.get("desconto_pct", 0) >= 5:\n'
        '        info_extra += f" · -{oferta[\'desconto_pct\']}% OFF"\n'
        '    draw_f.text((cx_s, 720), info_extra, fill=(210, 220, 232), font=f_loja, anchor="mm")\n'
        '\n'
        '    caixa_x, caixa_y, caixa_w, caixa_h = 114, 338, 460, 290\n'
        '    if img_prod is None:\n'
        '        draw_f.rounded_rectangle(\n'
        '            [caixa_x, caixa_y, caixa_x + caixa_w, caixa_y + caixa_h],\n'
        '            radius=24,\n'
        '            fill=(30, 38, 56),\n'
        '            outline=(214, 148, 24),\n'
        '            width=3,\n'
        '        )\n'
        '        draw_f.text((cx_s, caixa_y + caixa_h // 2), "OFERTA\\nCONFERIDA", fill=(255, 204, 77), font=f_preco, anchor="mm", align="center")'
    )
    new_render_setup = (
        '    fundo = Image.new("RGB", (W, H), (10, 14, 22))\n'
        '    draw_f = ImageDraw.Draw(fundo)\n'
        '    # Glow radial de estudio pre-assado (custo zero por frame na CPU Free!)\n'
        '    for step in range(18, 0, -1):\n'
        '        fr = step / 18.0\n'
        '        rx = int(420 * fr)\n'
        '        ry = int(480 * fr)\n'
        '        cor_g = (int(10 + 36 * (1 - fr)), int(14 + 28 * (1 - fr)), int(22 + 24 * (1 - fr)))\n'
        '        draw_f.ellipse([cx_s - rx, 480 - ry, cx_s + rx, 480 + ry], fill=cor_g)\n'
        '\n'
        '    # Cabecalho ACHADOS MAGNUM + #publicidade CONAR (zona segura y=158..244)\n'
        '    draw_f.rounded_rectangle([x0_s, 158, x1_s, 214], radius=16, fill=(214, 148, 24))\n'
        '    draw_f.text((cx_s, 186), "ACHADOS MAGNUM", fill=(12, 14, 20), font=f_topo, anchor="mm")\n'
        '    draw_f.text(\n'
        '        (cx_s, 232),\n'
        '        "#publicidade · Link de afiliado",\n'
        '        fill=(210, 220, 232),\n'
        '        font=f_conar,\n'
        '        anchor="mm",\n'
        '    )\n'
        '\n'
        '    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, w_s - 20)[:2]\n'
        '    y_t = 266\n'
        '    for ln in tit_linhas:\n'
        '        draw_f.text((cx_s, y_t), ln, fill=(248, 250, 252), font=f_tit, anchor="mm")\n'
        '        y_t += 30\n'
        '\n'
        '    # Palco do produto ampliado com sombra suave e moldura dourada discreta\n'
        '    caixa_x, caixa_y, caixa_w, caixa_h = 104, 326, 480, 300\n'
        '    draw_f.rounded_rectangle(\n'
        '        [caixa_x - 6, caixa_y - 4, caixa_x + caixa_w + 6, caixa_y + caixa_h + 8],\n'
        '        radius=26,\n'
        '        fill=(6, 9, 14),\n'
        '    )\n'
        '    if img_prod is None:\n'
        '        draw_f.rounded_rectangle(\n'
        '            [caixa_x, caixa_y, caixa_x + caixa_w, caixa_y + caixa_h],\n'
        '            radius=24,\n'
        '            fill=(30, 38, 56),\n'
        '            outline=(214, 148, 24),\n'
        '            width=3,\n'
        '        )\n'
        '        draw_f.text((cx_s, caixa_y + caixa_h // 2), "OFERTA\\nCONFERIDA", fill=(255, 204, 77), font=f_preco, anchor="mm", align="center")\n'
        '\n'
        '    # Ancoragem visual "De R$ X" riscado -> "R$ Y" em destaque\n'
        '    tem_desc_card = (oferta.get("preco_antigo", 0) > oferta["preco"] and oferta.get("desconto_pct", 0) >= 5)\n'
        '    f_de = _carregar_fonte(21)\n'
        '    f_cta_sub = _carregar_fonte(18)\n'
        '    preco_card_rect = [x0_s, 638, x1_s, 740]\n'
        '    draw_f.rounded_rectangle(preco_card_rect, radius=18, fill=(22, 28, 44), outline=(214, 148, 24), width=4)\n'
        '    if tem_desc_card:\n'
        '        txt_de = f"De {formatar_brl(oferta[\'preco_antigo\'])}"\n'
        '        draw_f.text((cx_s, 656), txt_de, fill=(165, 178, 198), font=f_de, anchor="mm")\n'
        '        bb_de = draw_f.textbbox((cx_s, 656), txt_de, font=f_de, anchor="mm")\n'
        '        draw_f.line([bb_de[0] - 4, 656, bb_de[2] + 4, 656], fill=(239, 98, 98), width=2)\n'
        '        draw_f.text((cx_s, 690), formatar_brl(oferta["preco"]), fill=(255, 208, 80), font=_carregar_fonte(44), anchor="mm")\n'
        '        info_extra = f"{oferta[\'loja\']} · -{oferta[\'desconto_pct\']}% OFF"\n'
        '        draw_f.text((cx_s, 725), info_extra, fill=(216, 226, 238), font=_carregar_fonte(22), anchor="mm")\n'
        '    else:\n'
        '        draw_f.text((cx_s, 678), formatar_brl(oferta["preco"]), fill=(255, 208, 80), font=f_preco, anchor="mm")\n'
        '        draw_f.text((cx_s, 720), oferta["loja"], fill=(216, 226, 238), font=f_loja, anchor="mm")\n'
        '\n'
        '    # Rodape discreto (preenche o vazio inferior sem poluir)\n'
        '    draw_f.text(\n'
        '        (cx_s, 854),\n'
        '        "Link no 1º comentário e bio · t.me/achadosmagnum",\n'
        '        fill=(152, 166, 188),\n'
        '        font=f_cta_sub,\n'
        '        anchor="mm",\n'
        '    )\n'
        '\n'
        '    # Pre-computa base_p UMA UNICA VEZ fora do loop (mais rapido + movimento fluido!)\n'
        '    base_p = None\n'
        '    if img_prod is not None:\n'
        '        base_p = Image.new("RGB", (caixa_w, caixa_h), (255, 255, 255))\n'
        '        im_fit = ImageOps.contain(img_prod, (caixa_w - 28, caixa_h - 28))\n'
        '        base_p.paste(im_fit, ((caixa_w - im_fit.width) // 2, (caixa_h - im_fit.height) // 2))'
    )
    src = _trocar(src, "render_studio_setup", old_render_setup, new_render_setup)

    old_frame_loop = (
        '            if img_prod is not None:\n'
        '                ease = 0.5 - 0.5 * math.cos(math.pi * prog)\n'
        '                zoom = 1.0 + (0.16 * ease)\n'
        '                nw = int(caixa_w * zoom)\n'
        '                nh = int(caixa_h * zoom)\n'
        '                base_p = Image.new("RGB", (caixa_w, caixa_h), (255, 255, 255))\n'
        '                im_fit = ImageOps.contain(img_prod, (caixa_w - 24, caixa_h - 24))\n'
        '                base_p.paste(im_fit, ((caixa_w - im_fit.width) // 2, (caixa_h - im_fit.height) // 2))\n'
        '                z_im = base_p.resize((nw, nh), Image.BICUBIC)\n'
        '                pan_x = int((nw - caixa_w) * (0.18 + 0.64 * ease))\n'
        '                pan_y = int((nh - caixa_h) * (0.42 + 0.16 * ease))\n'
        '                crop_p = z_im.crop((pan_x, pan_y, pan_x + caixa_w, pan_y + caixa_h))\n'
        '                frame.paste(crop_p, (caixa_x, caixa_y))\n'
        '\n'
        '            leg_txt = ""\n'
        '            for s, e, txt_l in legendas:\n'
        '                if s <= t <= e:\n'
        '                    leg_txt = txt_l\n'
        '                    break\n'
        '            if leg_txt:\n'
        '                d = ImageDraw.Draw(frame)\n'
        '                linhas_l = _quebrar_linhas(d, leg_txt.upper(), f_leg, w_s - 40)[:2]\n'
        '                lh = len(linhas_l) * 32 + 18\n'
        '                y0 = 752\n'
        '                d.rounded_rectangle([x0_s, y0, x1_s, y0 + lh], radius=14, fill=(8, 10, 16))\n'
        '                yl = y0 + 25\n'
        '                for ln in linhas_l:\n'
        '                    d.text((cx_s, yl), ln, fill=(255, 232, 130), font=f_leg, anchor="mm")\n'
        '                    yl += 32'
    )
    new_frame_loop = (
        '            d = ImageDraw.Draw(frame)\n'
        '            if base_p is not None:\n'
        '                # Camera Ken Burns 2-estagios (1.04 -> 1.24) com deriva suave tipo filmagem\n'
        '                ciclo = 0.5 - 0.5 * math.cos(2.0 * math.pi * min(prog, 1.0))\n'
        '                zoom = 1.04 + (0.20 * (0.55 * prog + 0.45 * ciclo))\n'
        '                nw = max(caixa_w, int(caixa_w * zoom))\n'
        '                nh = max(caixa_h, int(caixa_h * zoom))\n'
        '                z_im = base_p.resize((nw, nh), Image.BILINEAR)\n'
        '                drift_x = 0.5 + 0.38 * math.sin(t * 0.72)\n'
        '                drift_y = 0.5 + 0.24 * math.cos(t * 0.54)\n'
        '                pan_x = int(max(0, min(nw - caixa_w, (nw - caixa_w) * drift_x)))\n'
        '                pan_y = int(max(0, min(nh - caixa_h, (nh - caixa_h) * drift_y)))\n'
        '                crop_p = z_im.crop((pan_x, pan_y, pan_x + caixa_w, pan_y + caixa_h))\n'
        '                frame.paste(crop_p, (caixa_x, caixa_y))\n'
        '                d.rectangle([caixa_x, caixa_y, caixa_x + caixa_w, caixa_y + caixa_h], outline=(214, 148, 24), width=2)\n'
        '\n'
        '            # Pulso discreto na borda do card de preco\n'
        '            pulso = 0.5 + 0.5 * math.sin(t * 3.1)\n'
        '            cor_borda = (int(196 + 59 * pulso), int(136 + 72 * pulso), int(20 + 60 * pulso))\n'
        '            d.rounded_rectangle(preco_card_rect, radius=18, outline=cor_borda, width=4)\n'
        '\n'
        '            leg_txt = ""\n'
        '            for s, e, txt_l in legendas:\n'
        '                if s <= t <= e:\n'
        '                    leg_txt = txt_l\n'
        '                    break\n'
        '            if leg_txt:\n'
        '                linhas_l = _quebrar_linhas(d, leg_txt.upper(), f_leg, w_s - 40)[:2]\n'
        '                lh = len(linhas_l) * 30 + 14\n'
        '                y0 = 748\n'
        '                d.rounded_rectangle([x0_s, y0, x1_s, y0 + lh], radius=14, fill=(8, 10, 16))\n'
        '                yl = y0 + 22\n'
        '                for ln in linhas_l:\n'
        '                    d.text((cx_s, yl), ln, fill=(255, 232, 130), font=f_leg, anchor="mm")\n'
        '                    yl += 30\n'
        '\n'
        '            # Barra de progresso dourada dentro da zona segura (y=824..830)\n'
        '            d.rounded_rectangle([x0_s, 824, x1_s, 830], radius=3, fill=(32, 40, 58))\n'
        '            bw = max(8, int((x1_s - x0_s) * prog))\n'
        '            d.rounded_rectangle([x0_s, 824, x0_s + bw, 830], radius=3, fill=(245, 192, 66))'
    )
    src = _trocar(src, "render_motion_loop", old_frame_loop, new_frame_loop)

    # 6) Flags no /health
    src = _trocar(
        src,
        "health_flags_v15_16",
        "com_1toque=on",
        "com_1toque=on | ach_tts=fix(0%) | ach_hook=4beat | ach_motion=kb24 | ach_com=1toque",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v15_15()
    final_src = _aplicar_patches_v15_16(base_src)
    with open(OUT_V15_16, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.16 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.16 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_16}
    exec(compile(final_src, OUT_V15_16, "exec"), ns)


if __name__ == "__main__":
    _main()
