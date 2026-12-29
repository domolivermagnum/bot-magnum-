# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-29-v16.15 (cerebro: audio = mesmo orquestrador + autoconhecimento; kit/voz intactos) (encadeado na base imutavel 3c8c20d)
# ==============================================================================
# Diretrizes de trabalho (funil) aplicadas sem mexer no que ja funciona:
#   1) Titulo/gancho nascem da DOR de quem busca (ansiedade, preguica, foco,
#      raiva, autocontrole). Titulo pode mudar por completo: filosofia fica no
#      conteudo, titulo e pra descoberta/clique, adaptado a cada rede.
#   2) Video ~40s: gancho de dor 0-3s, reflexao no meio, chamado final curto
#      pros canais (Telegram E WhatsApp). SEM "bom dia, boa tarde, boa noite".
#   3) Descricao/legenda: dor na 1a frase, reflexao curta ORIGINAL (nunca
#      copiar o livro), pergunta simples e 3-5 hashtags especificas.
#   4) Achados Magnum entrega conteudo + guia de livros de estoicismo em ordem
#      de leitura + ofertas gerais (eletrodomesticos continuam) e livros.
#      Livro entra no garimpo (Amazon forte em livros), sem inventar preco.
#   5) Tudo da v16.4 (fila_pub, tt_sem_arroba) e anteriores INTACTO.
# v16.8: editor estoico normaliza volume da voz (dynaudnorm+limiter, ~-14 LUFS
#   medido no video real; loudnorm single-pass entregava so ~-18 LUFS) e
#   /sala responde as 4 vozes em paralelo (ThreadPool), auth intacta.
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "3c8c20dde011985b75f66f1426ba88aba14225a2"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_V16_4_SHA256 = "12e67a3f4922c2abc024ebc6b5704419506fd52e0db281d3ba9f3be72020bbf1"
BASE_FILE = "/tmp/_magnum_v16_4_launcher.py"
OUT_V16_8 = "/tmp/bot_magnum_v16_15.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.15 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_4():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.7-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_4_SHA256:
        raise RuntimeError(f"[v16.15 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.15 boot] falha ao expandir base v16.4:\n{proc.stdout}\n{proc.stderr}")
    v16_4_path = "/tmp/bot_magnum_v16_4.py"
    if not os.path.exists(v16_4_path):
        raise RuntimeError("[v16.15 boot] arquivo expandido /tmp/bot_magnum_v16_4.py nao encontrado.")
    with open(v16_4_path, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v16_8(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.4"',
        'VERSAO = "2026-12-29-v16.15"',
        "VERSAO",
    )

    # 1) Diretor estoico: diretrizes do funil
    src = _sub_unico(
        src,
        '"Priorize retencao nos 3 primeiros segundos e compartilhamentos. "',
        '"Priorize retencao nos 3 primeiros segundos e compartilhamentos. "\n'
        '        "FUNIL: TikTok descobre gente nova; YouTube/Facebook guardam a serie; Instagram segura a comunidade; "\n'
        '        "Telegram e WhatsApp (Achados Magnum) vendem. Proporcao 80% filosofia / 20% propaganda. "\n'
        '        "Video ~40s: gancho de DOR 0-3s (ansiedade, preguica, foco, raiva, autocontrole), reflexao no meio, "\n'
        '        "chamado final curto pros canais Telegram E WhatsApp. PROIBIDO encerrar com bom dia/boa tarde/boa noite. "\n'
        '        "Titulo pode mudar por completo se ajudar a descoberta: filosofia fica no conteudo, titulo e clique/busca, "\n'
        '        "com palavra-chave adaptada a cada rede. Reflexao escrita e curta e ORIGINAL, nunca copiar o livro: "\n'
        '        "vender o livro em vez de copiar o livro. Nunca vazar texto de bastidores/revisao em legenda publicada. "',
        "diretor_estoico_funil",
    )

    # 2) Curador: livros entram no garimpo, ofertas gerais continuam
    src = _sub_unico(
        src,
        '"Diferencie fato medido de estimativa. Responda em Portugues-BR direto, pratico e conciso "',
        '"LIVROS de estoicismo/filosofia entram no garimpo (Amazon e forte em livros) para o guia de leitura "\n'
        '        "em ordem de aprofundamento; ofertas gerais e eletrodomesticos CONTINUAM, livro soma, nao substitui. "\n'
        '        "Diferencie fato medido de estimativa. Responda em Portugues-BR direto, pratico e conciso "',
        "curador_livros",
    )

    # 3) Meta do video estoico: titulo/gancho de dor, descricao com CTA de canais
    src = _sub_unico(
        src,
        '"Com base nesta fala exata em Portugues-BR (canal estoico masculino sobrio), responda APENAS JSON valido:\\n"',
        '"Com base nesta fala exata em Portugues-BR (canal estoico masculino sobrio), responda APENAS JSON valido. "\n'
        '        "REGRAS: titulo nasce da DOR de quem busca (ansiedade, sofrer por antecipacao, preguica, falta de foco, "\n'
        '        "raiva, autocontrole) e pode mudar por completo em relacao a fala; gancho_topo e pergunta de dor curta; "\n'
        '        "descricao comeca pela dor, traz reflexao curta ORIGINAL (nunca copiar livro) e termina chamando pros "\n'
        '        "canais Telegram e WhatsApp (link na bio); PROIBIDO bom dia/boa tarde/boa noite; hashtags especificas "\n'
        '        "(estoicismo, marcoaurelio, autocontrole, disciplina, reflexaodiaria).\\n"',
        "meta_prompt_funil",
    )

    # 4) Chamado padrao do 1o comentario vira CTA de canais
    src = _sub_unico(
        src,
        'CHAMADA_SHARE_ESTOICO = "Se fez sentido, manda pra quem precisa ouvir."',
        'CHAMADA_SHARE_ESTOICO = "A reflexao de amanha e o guia de livros estao nos canais, Telegram ou WhatsApp, link na bio. Se fez sentido, manda pra quem precisa ouvir."',
        "cta_canais",
    )

    # 5) Kit WhatsApp do estoico aponta tambem pro Telegram
    src = _sub_unico(
        src,
        'f"🏛️ {titulo_raw}\\n\\n{resumo_wa}\\n\\nInstagram: {INSTAGRAM_VITRINE}"',
        'f"🏛️ {titulo_raw}\\n\\n{resumo_wa}\\n\\nTelegram: {TELEGRAM_ACHADOS_URL}\\nInstagram: {INSTAGRAM_VITRINE}"',
        "wa_estoico_telegram",
    )


    # 6) Equipe: 3 compartimentos novos dentro do Magnum
    src = _sub_unico(
        src,
        '"- memoria_ops: saude do bot, codigo, Render, GitHub, memoria, fatos, erros tecnicos e organizacao.\\n"',
        '"- memoria_ops: saude do bot, codigo, Render, GitHub, memoria, fatos, erros tecnicos e organizacao.\\n"\n'
        '        "- especialista_redes: TikTok/YouTube/Facebook/Instagram, formato, horario e gancho por rede.\\n"\n'
        '        "- analista_numeros: detecta o que alcancou, o que o publico rejeitou e o que mudar/melhorar.\\n"\n'
        '        "- comunidade_pessoas: comentarios, linguagem, empatia, vontade de compartilhar e voltar.\\n"\n'
        '        "- especialista_retencao_expansao: dono do gargalo retencao/expansao; gancho 0-3s, retencao, compartilhamento e correcao do proximo video.\\n"',
        "orquestrador_equipe",
    )
    src = _sub_unico(
        src,
        '    "revisor": (',
        '    "especialista_redes": (\n'
        '        "Voce e o Especialista de Redes do Dom Oliver. Cuida de TikTok (descobre gente nova), "\n'
        '        "YouTube/Facebook (guardam a serie), Instagram (segura a comunidade) e Telegram/WhatsApp (vendem). "\n'
        '        "Formato e horario por rede; gancho de DOR 0-3s; titulo pela dor/busca adaptado a cada rede; "\n'
        '        "ganchos para visual (texto na tela), audio (primeira frase) e leitura (legenda). 100% organico, sem impulsionar. "\n'
        '        "Responda em Portugues-BR direto e executavel."\n'
        '    ),\n'
        '    "analista_numeros": (\n'
        '        "Voce e o Analista de Numeros e Correcao de Rota do Dom Oliver. Detecte qual video alcancou mais, "\n'
        '        "onde as pessoas sairam, o que nao gostaram, e proponha o que mudar e melhorar no proximo. "\n'
        '        "Diferencie fato medido de estimativa; nunca invente numero. Correcao de rota vira proposta para o CEO aprovar. "\n'
        '        "Responda em Portugues-BR com no maximo 3 acoes concretas."\n'
        '    ),\n'
        '    "comunidade_pessoas": (\n'
        '        "Voce e o responsavel por Comunidade e Pessoas do Dom Oliver. Cuida de comentarios, linguagem e empatia, "\n'
        '        "criando necessidade de compartilhar e desejo de consumir mais (quero mais um pouquinho): final com ponta aberta, "\n'
        '        "reflexao de amanha continua essa, nos canais Telegram e WhatsApp. Tom masculino, sobrio, firme e reflexivo. "\n'
        '        "Responda em Portugues-BR direto."\n'
        '    ),\n'
        '    "revisor": (',
        "prompts_equipe",
    )
    src = _sub_unico(
        src,
        '    "memoria_ops",\n)',
        '    "memoria_ops",\n    "especialista_redes",\n    "analista_numeros",\n    "comunidade_pessoas",\n    "especialista_retencao_expansao",\n)',
        "validos_equipe",
    )


    # 7) Sala dos quatro: Aurelio filosofo + porta protegida /sala
    src = _sub_unico(
        src,
        '    "revisor": (',
        '    "aurelio": (\n'
        '        "Voce e Aurelio, filosofo e diretor de filosofia e conteudo do Dom Oliver. Base: Diario Estoico "\n'
        '        "(Holiday/Hanselman), Marco Aurelio, Seneca e Epicteto. Roteiro do dia na ordem do livro, gancho de DOR 0-3s, "\n'
        '        "reflexao original sem copiar o livro, chamado final obrigatorio pros canais Telegram e WhatsApp. "\n'
        '        "Na sala dos quatro voce opina; quem decide e o CEO Dom Oliver. Responda em Portugues-BR sobrio e direto."\n'
        '    ),\n'
        '    "revisor": (',
        "prompt_aurelio",
    )
    src = _sub_unico(
        src,
        '    def do_POST(self):\n        parsed = urllib.parse.urlparse(self.path)\n        if parsed.path.lower() != "/upload":',
        '    def do_POST(self):\n'
        '        parsed = urllib.parse.urlparse(self.path)\n'
        '        if parsed.path.lower() == "/sala":\n'
        '            segredo = os.environ.get("SALA_SECRET", "")\n'
        '            if not segredo or self.headers.get("X-Sala-Secret", "") != segredo:\n'
        '                self._enviar(403, "text/plain; charset=utf-8", b"Acesso negado")\n'
        '                return\n'
        '            try:\n'
        '                n = int(self.headers.get("Content-Length") or "0")\n'
        '                corpo = json.loads(self.rfile.read(n).decode("utf-8") or "{}")\n'
        '            except Exception:\n'
        '                corpo = {}\n'
        '            pergunta = str(corpo.get("pergunta") or "")[:1500]\n'
        '            vozes = {}\n'
        '            from concurrent.futures import ThreadPoolExecutor as _TPE\n'
        '            def _voz_sala(nome):\n'
        '                try:\n'
        '                    resp, _p, _m, _d = rotear_ia_texto(pergunta, system_txt=PROMPTS_MAGNUM[nome], max_tokens=420, temperature=0.45, timeout=35, preferir={"aurelio": "gemini", "diretor_estoico": "groq", "especialista_redes": "openrouter", "analista_numeros": "cloudflare"}.get(nome))\n'
        '                    return nome, resp or "(sem resposta)"\n'
        '                except Exception:\n'
        '                    return nome, "(sem resposta)"\n'
        '            with _TPE(max_workers=4) as _pool:\n'
        '                for nome, resp in _pool.map(_voz_sala, ("aurelio", "diretor_estoico", "especialista_redes", "analista_numeros")):\n'
        '                    vozes[nome] = resp\n'
        '            self._enviar(200, "application/json; charset=utf-8", json.dumps({"vozes": vozes}, ensure_ascii=False).encode("utf-8"))\n'
        '            return\n'
        '        if parsed.path.lower() != "/upload":',
        "sala_endpoint",
    )

    # 8) Editor estoico: volume da voz normalizado de verdade (~-14 LUFS)
    # loudnorm single-pass entregava ~-18 LUFS em gravacao baixa com picos altos;
    # dynaudnorm+volume+limiter medido a -13,6 LUFS no video real de 2026-12-29.
    src = _sub_unico(
        src,
        '"acompressor=threshold=-20dB:ratio=3:attack=10:release=120:makeup=2,"\n'
        '                    "loudnorm=I=-14:TP=-1.0:LRA=9",',
        '"acompressor=threshold=-20dB:ratio=3:attack=10:release=120:makeup=2,"\n'
        '                    "dynaudnorm=f=150:g=15:p=0.9,volume=1.8,alimiter=limit=0.95",',
        "audio_volume_v16_8",
    )

    # 9) YouTube estoicismo: padrao publico direto (CEO 2026-12-29)
    src = _sub_unico(
        src,
        'YT_ESTOICO_PRIVACY = _limpar_aspas(os.environ.get("YT_ESTOICO_PRIVACY", "unlisted")).lower() or "unlisted"',
        'YT_ESTOICO_PRIVACY = _limpar_aspas(os.environ.get("YT_ESTOICO_PRIVACY", "public")).lower() or "public"',
        "yt_estoico_publico",
    )
    src = _sub_unico(
        src,
        'if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):\n    YT_ESTOICO_PRIVACY = "unlisted"',
        'if YT_ESTOICO_PRIVACY not in ("public", "unlisted", "private"):\n    YT_ESTOICO_PRIVACY = "public"',
        "yt_estoico_publico_fallback",
    )

    # 10) Especialista de retencao e expansao (gargalo, CEO 2026-12-29)
    src = _sub_unico(
        src,
        '    "revisor": (',
        '    "especialista_retencao_expansao": (\n'
        '        "Voce e o Especialista de Retencao e Expansao do Dom Oliver, dono do gargalo principal. "\n'
        '        "Cuida do gancho de DOR 0-3s falado e na tela, da retencao ate o fim, do compartilhamento e do final aberto "\n'
        '        "(quero mais um pouquinho), sempre com chamado pros canais Telegram E WhatsApp. Testa titulo, capa e legenda; "\n'
        '        "le os numeros de cada video e diz o que mudar no proximo com base em evidencia, sem inventar metrica: "\n'
        '        "se faltar dado, diga qual falta e quem coleta. 100% organico, sem impulsionar, sem promessa de viralizar ou de renda, "\n'
        '        "reflexao original sem copiar o livro. Quem decide e o CEO Dom Oliver; Luke coordena. "\n'
        '        "Responda em Portugues-BR direto, com no maximo 3 correcoes concretas para o proximo video."\n'
        '    ),\n'
        '    "revisor": (',
        "prompt_retencao",
    )

    # 11) Sala: 5a voz = especialista de retencao (provedor restante: nvidia)
    src = _sub_unico(
        src,
        '"analista_numeros": "cloudflare"}.get(nome))',
        '"analista_numeros": "cloudflare", "especialista_retencao_expansao": "nvidia"}.get(nome))',
        "sala_retencao_provedor",
    )
    src = _sub_unico(
        src,
        'with _TPE(max_workers=4) as _pool:',
        'with _TPE(max_workers=5) as _pool:',
        "sala_retencao_workers",
    )
    src = _sub_unico(
        src,
        '("aurelio", "diretor_estoico", "especialista_redes", "analista_numeros")',
        '("aurelio", "diretor_estoico", "especialista_redes", "analista_numeros", "especialista_retencao_expansao")',
        "sala_retencao_voz",
    )

    # 12) Relatorio interno noturno junto do Diario 20h (chat privado do CEO)
    _rel = (
        'def gerar_relatorio_noite(dt=None):\n'
        '    dt = dt or agora_brt()\n'
        '    slots = obter_slots_hoje()\n'
        '    with STATE_LOCK:\n'
        '        ult_est = ESTADO.get("ultimo_estoico", "-")\n'
        '        ult_short = ESTADO.get("ultimo_short", "-")\n'
        '        ult_erro = ESTADO.get("ultimo_erro", "nenhum")\n'
        '    ofertas_h = slots.get("ofertas") or []\n'
        '    comun_h = slots.get("comunidade") or []\n'
        '    enq = "sim" if slots.get("enquete") else "nao"\n'
        '    linhas = [\n'
        '        "RELATORIO DA NOITE - " + dt.strftime("%d/%m/%Y") + " - " + VERSAO,\n'
        '        "",\n'
        '        "A) RETENCAO E EXPANSAO (dados reais do bot)",\n'
        '        f"- Ultimo video Estoicismo registrado: {ult_est}",\n'
        '        f"- Ultimo Short Achados registrado: {ult_short}",\n'
        '        f"- Ofertas no canal hoje: {len(ofertas_h)} {ofertas_h or chr(45)} | comunidade: {len(comun_h)} {comun_h or chr(45)} | enquete 12h: {enq}",\n'
        '        f"- Ultimo erro: {ult_erro}",\n'
        '        "- FALTA metrica de plataforma (views, retencao, compartilhamentos por rede): o bot nao tem esse dado.",\n'
        '        "  Quem coleta: CEO/Luke conferem TikTok/YouTube/Instagram e passam ao analista; sem isso, sem inventar numero.",\n'
        '        "",\n'
        '        "B) ESPECIALISTA DE RETENCAO - fazer amanha",\n'
        '        "- Gancho de dor 0-3s falado + na tela; sem pausa longa no meio; final aberto (amanha continua).",\n'
        '        "- Testar titulo pela dor e capa/legenda; chamado final Telegram E WhatsApp.",\n'
        '        "- Com os numeros do video de hoje, apontar 1 correcao para o proximo video.",\n'
        '        "",\n'
        '        "C) DEMAIS AGENTES - fazer amanha",\n'
        '        "- Aurelio: roteiro do dia na ordem do Diario, gancho de dor e chamado aos canais.",\n'
        '        "- Diretor estoico/editor: cortar respirada e pausas, legenda e volume da voz.",\n'
        '        "- Especialista de redes: kits por rede e horario; analista: comparar com ontem.",\n'
        '        "- Curador/copywriter: livro do guia + oferta geral com criterio, sem inventar preco.",\n'
        '        "- Comunidade: responder comentarios e puxar compartilhamento.",\n'
        '        "",\n'
        '        "D) GARGALO E CORRECAO",\n'
        '        "- Gargalo: retencao/expansao sem metrica voltando pra equipe.",\n'
        '        "- Correcao: coletar views/retencao/compartilhamentos do video de hoje e corrigir o gancho de amanha.",\n'
        '    ]\n'
        '    return chr(10).join(linhas)\n'
        '\n'
        '\n'
    )
    src = _sub_unico(
        src,
        'def enviar_diario_noturno(forcar=False):',
        _rel + 'def enviar_diario_noturno(forcar=False):',
        "relatorio_noite_funcao",
    )
    src = _sub_unico(
        src,
        '    conteudo = gerar_diario_txt(dt)',
        '    conteudo = gerar_diario_txt(dt) + chr(10) + chr(10) + gerar_relatorio_noite(dt)',
        "relatorio_no_diario_txt",
    )
    src = _sub_unico(
        src,
        '    ok_txt = bool(res_msg.get("ok"))',
        '    ok_txt = bool(res_msg.get("ok"))\n'
        '    res_rel = enviar_mensagem_privada("<b>Relatorio da noite (interno)</b>" + chr(10) + "<code>" + _esc(gerar_relatorio_noite(dt)[:3400]) + "</code>")\n'
        '    ok_txt = ok_txt or bool(res_rel.get("ok"))',
        "relatorio_noite_msg_privada",
    )

    src = _sub_unico(
        src,
        "| fila_pub=v16.4\",",
        "| fila_pub=v16.4 | funil=v16.5 | equipe=v16.6 | sala=v16.7 | audio=v16.8 | sala_paralela=v16.8 | yt_publico=v16.9 | retencao=v16.10 | relatorio_noite=v16.10 | voz=v16.13 | personalidade=v16.13 | kit=v16.14 | cerebro=v16.15\",",
        "health_v16_7",
    )

    # ---- v16.11: voz no Telegram (privado do CEO) ----
    _voz_code = (
        "def _texto_para_fala(texto, limite=650):\n"
        "    t = re.sub(r'<[^>]+>', ' ', str(texto or ''))\n"
        "    t = re.sub(r'\\[[^\\]]{0,80}\\]\\s*$', '', t.strip())\n"
        "    t = re.sub(r'[*_`#>]+', '', t)\n"
        "    t = re.sub(r'https?://\\S+', '', t)\n"
        "    t = re.sub(r'\\s+', ' ', t).strip()\n"
        "    if len(t) > limite:\n"
        "        corte = t.rfind('. ', 0, limite)\n"
        "        t = (t[:corte + 1] if corte > 200 else t[:limite].rstrip()) + ' Te mandei o restante em texto aqui embaixo.'\n"
        "    return t\n"
        "\n"
        "\n"
        "def _enviar_voz_privada(texto, avisar_falha=True):\n"
        "    fala = _texto_para_fala(texto)\n"
        "    if not fala or not TELEGRAM_TOKEN or not ADMIN_CHAT_ID:\n"
        "        return False\n"
        "    mp3 = '/tmp/magnum_voz_' + secrets.token_hex(4) + '.mp3'\n"
        "    ogg = mp3[:-4] + '.ogg'\n"
        "    try:\n"
        "        ok_tts, info_tts = False, ''\n"
        "        for _tent in range(2):\n"
        "            ok_tts, info_tts = _gerar_tts_edge(fala, mp3, voz='pt-BR-AntonioNeural', pitch='-5Hz', rate='-1%')\n"
        "            if ok_tts:\n"
        "                break\n"
        "        if not ok_tts:\n"
        "            registrar_ultimo_erro('voz_tts_falhou: ' + _mascarar_segredo(info_tts)[:100])\n"
        "            if avisar_falha:\n"
        "                enviar_mensagem_privada('CEO, tentei responder em audio e a voz falhou aqui. Segue em texto; ja registrei o erro.')\n"
        "            return False\n"
        "        tentativas = [(mp3, 'sendAudio', 'audio', 'audio/mpeg')]\n"
        "        if _FFMPEG_EXE:\n"
        "            r = subprocess.run([_FFMPEG_EXE, '-y', '-loglevel', 'error', '-i', mp3, '-c:a', 'libopus', '-b:a', '32k', ogg], capture_output=True, timeout=60)\n"
        "            if r.returncode == 0 and os.path.exists(ogg) and os.path.getsize(ogg) > 800:\n"
        "                tentativas = [(ogg, 'sendVoice', 'voice', 'audio/ogg'), (mp3, 'sendAudio', 'audio', 'audio/mpeg')]\n"
        "        ultimo = ''\n"
        "        for caminho, metodo, campo, mime in tentativas:\n"
        "            url = 'https://api.telegram.org/bot' + TELEGRAM_TOKEN + '/' + metodo\n"
        "            with open(caminho, 'rb') as f:\n"
        "                r = requests.post(url, data={'chat_id': str(ADMIN_CHAT_ID)}, files={campo: (os.path.basename(caminho), f, mime)}, timeout=60)\n"
        "            try:\n"
        "                resp = r.json()\n"
        "            except Exception:\n"
        "                resp = {}\n"
        "            if resp.get('ok'):\n"
        "                return True\n"
        "            ultimo = metodo + ': ' + str(resp.get('description') or r.status_code)[:100]\n"
        "        registrar_ultimo_erro('voz_envio_falhou: ' + _mascarar_segredo(ultimo)[:110])\n"
        "        if avisar_falha:\n"
        "            enviar_mensagem_privada('CEO, gerei o audio mas o Telegram recusou o envio. Segue em texto; ja registrei o erro.')\n"
        "        return False\n"
        "    except Exception as exc:\n"
        "        registrar_ultimo_erro('voz_tts: ' + _mascarar_segredo(exc)[:100])\n"
        "        if avisar_falha:\n"
        "            try: enviar_mensagem_privada('CEO, a voz falhou aqui. Segue em texto; ja registrei o erro.')\n"
        "            except Exception: pass\n"
        "        return False\n"
        "    finally:\n"
        "        for p in (mp3, ogg):\n"
        "            try:\n"
        "                if os.path.exists(p): os.remove(p)\n"
        "            except Exception:\n"
        "                pass\n"
        "\n"
        "\n"
        "def processar_audio_admin(msg):\n"
        "    try:\n"
        "        obj = msg.get('voice') or msg.get('audio') or msg.get('video_note') or {}\n"
        "        if not obj and str((msg.get('document') or {}).get('mime_type', '')).startswith('audio/'):\n"
        "            obj = msg.get('document') or {}\n"
        "        file_id = obj.get('file_id')\n"
        "        if not file_id:\n"
        "            enviar_mensagem_privada('Nao consegui ler esse audio. Tenta de novo, CEO.')\n"
        "            return\n"
        "        telegram_api('sendChatAction', {'chat_id': ADMIN_CHAT_ID, 'action': 'typing'}, timeout=10)\n"
        "        bruto = '/tmp/magnum_audio_' + secrets.token_hex(4) + '.bin'\n"
        "        mp3 = bruto[:-4] + '.mp3'\n"
        "        try:\n"
        "            ok_dl, _info = _baixar_arquivo_telegram(file_id, bruto)\n"
        "            if not ok_dl:\n"
        "                enviar_mensagem_privada('Nao consegui baixar seu audio (' + _esc(str(_info)[:60]) + '). Tenta de novo.')\n"
        "                return\n"
        "            alvo = bruto\n"
        "            if _FFMPEG_EXE:\n"
        "                r = subprocess.run([_FFMPEG_EXE, '-y', '-loglevel', 'error', '-i', bruto, '-vn', '-ac', '1', '-ar', '16000', mp3], capture_output=True, timeout=90)\n"
        "                if r.returncode == 0 and os.path.exists(mp3) and os.path.getsize(mp3) > 500:\n"
        "                    alvo = mp3\n"
        "            _words, transcricao = _transcrever_groq_whisper_palavras(alvo)\n"
        "        finally:\n"
        "            for p in (bruto, mp3):\n"
        "                try:\n"
        "                    if os.path.exists(p): os.remove(p)\n"
        "                except Exception:\n"
        "                    pass\n"
        "        transcricao = (transcricao or '').strip()\n"
        "        if len(transcricao) < 2:\n"
        "            enviar_mensagem_privada('Ouvi, mas nao entendi o audio. Fala de novo, um pouco mais perto do celular.')\n"
        "            return\n"
        "        if transcricao.startswith('/'):\n"
        "            processar_comando_admin(transcricao)\n"
        "            _enviar_voz_privada('Pronto, CEO. Executei e te respondi em texto aqui em cima.', avisar_falha=False)\n"
        "            return\n"
        "        with STATE_LOCK:\n"
        "            _tem_sug = bool(ESTADO.get('aguardando_sugestao_job'))\n"
        "        if _tem_sug:\n"
        "            processar_sugestao_estoico_texto(transcricao)\n"
        "            _enviar_voz_privada('Recebido, CEO. Sua sugestao entrou e te respondi em texto aqui em cima.', avisar_falha=False)\n"
        "            return\n"
        "        resposta = executar_orquestrador(transcricao)\n"
        "        if len(_texto_para_fala(resposta, limite=100000)) > 650:\n"
        "            if _enviar_voz_privada(resposta, avisar_falha=False):\n"
        "                _enviar_privado_longo(resposta)\n"
        "            else:\n"
        "                enviar_mensagem_privada('CEO, a voz falhou aqui. Segue em texto; ja registrei o erro.')\n"
        "                _enviar_privado_longo(resposta)\n"
        "        elif not _enviar_voz_privada(resposta, avisar_falha=False):\n"
        "            enviar_mensagem_privada('CEO, a voz falhou aqui. Segue em texto; ja registrei o erro.')\n"
        "            _enviar_privado_longo(resposta)\n"
        "    except Exception as exc:\n"
        "        registrar_ultimo_erro('audio_admin: ' + _mascarar_segredo(exc)[:100])\n"
        "        try:\n"
        "            enviar_mensagem_privada('Deu erro processando seu audio. O texto continua funcionando.')\n"
        "        except Exception:\n"
        "            pass\n"
        "\n"
        "\n"
    )
    src = _sub_unico(
        src,
        'def escutar_comandos_admin():',
        _voz_code + 'def escutar_comandos_admin():',
        "voz_funcoes",
    )
    src = _sub_unico(
        src,
        "                    elif msg.get(\"text\"):\n",
        "                    elif msg.get(\"voice\") or msg.get(\"audio\") or msg.get(\"video_note\") or (msg.get(\"document\") and str((msg.get(\"document\") or {}).get(\"mime_type\", \"\")).startswith(\"audio/\")):\n"
        "                        threading.Thread(target=processar_audio_admin, args=(msg,), daemon=True).start()\n"
        "                    elif msg.get(\"text\"):\n",
        "voz_hook",
    )
    src = _sub_unico(
        src,
        '"• <b>Enviar vídeo (&lt;= 20 MB)</b>',
        '"• <b>Mandar áudio</b> — eu ouço e respondo direto em voz\\n"\n            "• <b>Enviar vídeo (&lt;= 20 MB)</b>',
        "voz_ajuda",
    )

    # ---- v16.13: voz masculina grave garantida + personalidade parceira ----
    # Causa da voz feminina v16.11: _gerar_tts_edge tinha fallback
    # pt-BR-FranciscaNeural quando Antonio falhava. Removido: Magnum e homem.
    src = _sub_unico(
        src,
        'def _gerar_tts_edge(texto, caminho_mp3, voz=None, return_marks=False):',
        'def _gerar_tts_edge(texto, caminho_mp3, voz=None, return_marks=False, pitch="+0Hz", rate="+0%"):',
        "tts_pitch_assinatura",
    )
    src = _sub_unico(
        src,
        '    vozes = [voz or TTS_VOZ_ACHADOS, "pt-BR-FranciscaNeural"]',
        '    vozes = ["pt-BR-AntonioNeural"]  # Magnum: voz masculina sempre, sem fallback feminino',
        "tts_sem_fallback_feminino",
    )
    src = _sub_unico(
        src,
        'comm = edge_tts.Communicate(texto, voice=v, rate="+0%", boundary="WordBoundary")',
        'comm = edge_tts.Communicate(texto, voice=v, rate=rate, pitch=pitch, boundary="WordBoundary")',
        "tts_pitch_comunicate",
    )
    src = _sub_unico(
        src,
        'comm = edge_tts.Communicate(texto, voice=v, rate="+0%")',
        'comm = edge_tts.Communicate(texto, voice=v, rate=rate)',
        "tts_pitch_fallback",
    )
    # Personalidade no privado: parceiro, nao so trabalho (overlay, sem mexer
    # nos prompts de conteudo/ofertas/relatorios)
    src = _sub_unico(
        src,
        '        system_txt=PROMPTS_MAGNUM[sub],\n        max_tokens=560,',
        '        system_txt=PROMPTS_MAGNUM[sub] + " PERSONALIDADE NO PRIVADO: voce e o Magnum, parceiro proximo do CEO Dom Oliver, homem, voz grave. Conversa como parceiro: leve, humor discreto, papo normal sem puxar trabalho toda hora; se ele so cumprimentar ou puxar assunto leve, responda leve e curto, sem pauta de trabalho. Trabalho so quando o assunto for trabalho: ai sim direto, competente e executavel. Nunca soe como robo corporativo nem repita trabalho, trabalho, trabalho.",\n        max_tokens=560,',
        "personalidade_parceiro",
    )

    # ---- v16.14: kit abre direto na tela de postar (2 toques por rede) ----
    # Telegram nao injeta video/legenda dentro das redes: botao abre a tela
    # oficial de criar/upload, legenda vai copiada pelo botao 2.
    src = _sub_unico(
        src,
        'def _montar_kit_rede(job, rede, canal="estoico"):',
        '_URL_POSTAR_REDE = {\n'
        '    "yt": "https://www.youtube.com/upload",\n'
        '    "ig": "https://www.instagram.com/create/",\n'
        '    "fb": FACEBOOK_ESTOICO_URL,\n'
        '    "tt": "https://www.tiktok.com/upload",\n'
        '    "li": "https://www.linkedin.com/feed/",\n'
        '    "wa": CANAL_WHATSAPP_URL,\n'
        '}\n\n\n'
        'def _montar_kit_rede(job, rede, canal="estoico"):',
        "kit_url_postar",
    )
    src = _sub_unico(
        src,
        'def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)',
        'def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)\n    url_app = _URL_POSTAR_REDE.get(rede, url_app)',
        "kit_url_postar_uso",
    )
    src = _sub_unico(
        src,
        '    }\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal="achados")',
        '    }\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal="achados")\n    url_app = _URL_POSTAR_REDE.get(rede, url_app)',
        "kit_url_postar_oferta",
    )
    # Ordem numerada nos botoes: 2 copiar legenda (nos dois kits)
    _cop = 'linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]'
    if src.count(_cop) != 2:
        raise RuntimeError(f"[v16.15 patch] ancora 'kit_copiar2' encontrada {src.count(_cop)}x (esperado 2)")
    src = src.replace(_cop, 'linha_cop = [{"text": "2\ufe0f\u20e3 " + kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]')
    # Botao principal: abrir direto pra postar + baixar numerado (kit video)
    src = _sub_unico(
        src,
        '    linha_nav = [{"text": f"\u2197\ufe0f Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}]\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linha_nav.append({"text": "\u2b07\ufe0f Baixar MP4", "url": dl_url})',
        '    linha_nav = [{"text": f"3\ufe0f\u20e3 Abrir p/ postar: {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}]\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linha_nav.insert(0, {"text": "1\ufe0f\u20e3 Baixar MP4", "url": dl_url})',
        "kit_botao_postar",
    )
    # Kit de oferta: mesmo botao principal
    src = _sub_unico(
        src,
        '    linhas.append([{"text": f"\u2197\ufe0f Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}])',
        '    linhas.append([{"text": f"3\ufe0f\u20e3 Abrir p/ postar: {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}])',
        "kit_botao_postar_oferta",
    )
    # Instrucao curta numerada, sem enrolacao
    src = _sub_unico(
        src,
        '        f"<i>1) Copie a legenda acima \u00b7 2) Toque no bloco do 1\u00ba Coment\u00e1rio para copiar tudo junto.</i>"',
        '        f"<i>1) Baixe o MP4 \u00b7 2) Copie a legenda \u00b7 3) Abra a rede, escolha o v\u00eddeo e cole. Depois fixe o 1\u00ba Coment\u00e1rio.</i>"',
        "kit_passos",
    )
    src = _sub_unico(
        src,
        '        f"\u2705 <b>Kit de oferta pronto \u2014 {_esc(nome_rede)}</b>\\n\U0001f4a1 {_esc(kit[\'dica\'])}",',
        '        f"\u2705 <b>Kit de oferta pronto \u2014 {_esc(nome_rede)}</b>\\n<i>1) Baixe o MP4 acima \u00b7 2) Copie a legenda \u00b7 3) Abra a rede e cole.</i>\\n\U0001f4a1 {_esc(kit[\'dica\'])}",',
        "kit_passos_oferta",
    )

    # ---- v16.15: cerebro no audio (mesmo orquestrador + autoconhecimento) ----
    # Causa do "burrão no áudio": (1) contexto sem o que o Magnum faz (kits/
    # botoes/YouTube direto) -> respondia sem saber de si; (2) roteamento:
    # "botao" contem "bot" e caia em memoria_ops; (3) erro de transcricao
    # (groq_http_...) era tratado como pergunta do CEO.
    # Audio e texto ja chamam executar_orquestrador; aqui unifica de vez:
    # provedor forte preferido, autoconhecimento e guarda de transcricao.
    src = _sub_unico(
        src,
        '        f"CONTEXTO DO SISTEMA: Bot Magnum {VERSAO} | Pool IA: {_status_pool_resumo()} | Memoria: {modo_mem} | "',
        '        f"CONTEXTO DO SISTEMA: Bot Magnum {VERSAO} | Pool IA: {_status_pool_resumo()} | Memoria: {modo_mem} | "\n        "O QUE VOCE (MAGNUM) FAZ, fato atual: recebe o video do CEO no Telegram, edita (corte, legenda, volume) e devolve pra aprovacao; "\n        "aprovado, entrega kits por rede numerados: 1 baixar MP4, 2 copiar legenda/titulo, 3 abrir a rede direto na tela de postar "\n        "(TikTok/Instagram/YouTube upload; Facebook abre a Pagina) pra ele escolher o video, colar e publicar em 2-3 toques; "\n        "YouTube Estoicismo posta direto por API e sai publico; TikTok/Instagram/Facebook NAO postam sozinhos (sem token, risco de bloqueio), e pelo kit; "\n        "cuida dos canais Achados Magnum Telegram/WhatsApp (ofertas, livros, reflexao), relatorio interno 20h no privado do CEO junto do Diario; "\n        "ouve audio no privado e responde direto em voz masculina grave. Pergunta sobre voce, script, versao, botoes ou postar: "\n        "responda DIRETO com esses fatos, sem inventar e sem enrolar. | "',
        "cerebro_autoconhecimento",
    )
    src = _sub_unico(
        src,
        '        max_tokens=560,\n        temperature=0.45,\n        timeout=35,\n    )',
        '        max_tokens=560,\n        temperature=0.45,\n        timeout=35,\n        preferir="gemini",\n    )',
        "cerebro_provedor_forte",
    )
    # Roteamento: postar/kit/botao/aprovacao -> redes; script/versao -> memoria_ops
    src = _sub_unico(
        src,
        '    low = str(texto or "").lower()\n    if any(k in low for k in ("estoic"',
        '    low = str(texto or "").lower()\n'
        '    if any(k in low for k in ("postar", "kit", "botao", "botão", "botoes", "botões", "aprovacao", "aprovação", "publicar direto", "tela de postar")):\n'
        '        return "especialista_redes"\n'
        '    if any(k in low for k in ("script", "versao", "versão", "mudanca no", "mudança no", "cerebro", "cérebro")):\n'
        '        return "memoria_ops"\n'
        '    if any(k in low for k in ("estoic"',
        "cerebro_roteamento",
    )
    # Personalidade: trabalho = direto primeiro
    src = _sub_unico(
        src,
        'Trabalho so quando o assunto for trabalho: ai sim direto, competente e executavel.',
        'Trabalho so quando o assunto for trabalho: ai sim responda a pergunta DIRETO primeiro, correto e executavel, sem rodeio nem papo leve antes.',
        "cerebro_trabalho_direto",
    )
    # Whisper com vocabulario do CEO/Magnum (transcricao menos torta)
    src = _sub_unico(
        src,
        'data={"model": GROQ_WHISPER_MODEL, "language": "pt", "response_format": "verbose_json", "timestamp_granularities[]": "word"},',
        'data={"model": GROQ_WHISPER_MODEL, "language": "pt", "response_format": "verbose_json", "timestamp_granularities[]": "word", "prompt": "Dom Oliver, Magnum, estoicismo, Marco Aurelio, Seneca, kit de postagem, botao, aprovar video, postar direto, TikTok, Instagram, YouTube, Facebook, Telegram, WhatsApp, Achados Magnum, roteiro, legenda."},',
        "cerebro_whisper_vocab",
    )
    # Guarda: erro/curta/ambigua -> pede repetir em audio, nao inventa
    src = _sub_unico(
        src,
        "        transcricao = (transcricao or '').strip()\n"
        "        if len(transcricao) < 2:\n"
        "            enviar_mensagem_privada('Ouvi, mas nao entendi o audio. Fala de novo, um pouco mais perto do celular.')\n"
        "            return\n",
        "        transcricao = (transcricao or '').strip()\n"
        "        _low_tr = transcricao.lower()\n"
        "        if _low_tr.startswith(('groq_', 'groq ', 'groq_api_key')):\n"
        "            registrar_ultimo_erro('transcricao_falhou: ' + _mascarar_segredo(transcricao)[:90])\n"
        "            if not _enviar_voz_privada('CEO, nao consegui transcrever seu audio aqui. Repete pra mim, por favor?', avisar_falha=False):\n"
        "                enviar_mensagem_privada('Nao consegui transcrever seu audio. Repete pra mim, CEO.')\n"
        "            return\n"
        "        _palavras_tr = [w for w in re.split(r'[^0-9a-zà-ÿ]+', _low_tr) if w]\n"
        "        _saudacoes = {'oi', 'ola', 'olá', 'beleza', 'fala', 'eai', 'opa', 'magnum', 'magno', 'bom', 'dia', 'tarde', 'noite', 'tudo', 'bem', 'certo', 'valeu', 'obrigado'}\n"
        "        if len(transcricao) < 3 or (len(_palavras_tr) <= 1 and not set(_palavras_tr) & _saudacoes):\n"
        "            registrar_ultimo_erro('transcricao_curta_ambigua: ' + _mascarar_segredo(transcricao)[:60])\n"
        "            if not _enviar_voz_privada('Nao peguei direito, CEO. Repete pra mim?', avisar_falha=False):\n"
        "                enviar_mensagem_privada('Nao peguei direito. Repete pra mim, CEO?')\n"
        "            return\n",
        "cerebro_guarda_transcricao",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_4()
    final_src = _aplicar_patches_v16_8(base_src)
    with open(OUT_V16_8, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V16_8, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.15 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.15 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_8}
    exec(compile(final_src, OUT_V16_8, "exec"), ns)


if __name__ == "__main__":
    _main()
