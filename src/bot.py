# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-30-v16.45 (regras por rede nos kits, CEO 2026-12-30; v16.44 intacta) (encadeado na base imutavel 3c8c20d)
# ==============================================================================
# Diretrizes de trabalho (funil) aplicadas sem mexer no que ja funciona:
#   1) Titulo/gancho nascem da DOR de quem busca (ansiedade, preguiça, foco,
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
OUT_V16_8 = "/tmp/bot_magnum_v16.45.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.17 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_4():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.7-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_4_SHA256:
        raise RuntimeError(f"[v16.17 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.17 boot] falha ao expandir base v16.4:\n{proc.stdout}\n{proc.stderr}")
    v16_4_path = "/tmp/bot_magnum_v16_4.py"
    if not os.path.exists(v16_4_path):
        raise RuntimeError("[v16.17 boot] arquivo expandido /tmp/bot_magnum_v16_4.py nao encontrado.")
    with open(v16_4_path, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v16_8(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.4"',
        'VERSAO = "2026-12-30-v16.42"',
        "VERSAO",
    )

    # 1) Diretor estoico: diretrizes do funil
    src = _sub_unico(
        src,
        '"Priorize retencao nos 3 primeiros segundos e compartilhamentos. "',
        '"Priorize retencao nos 3 primeiros segundos e compartilhamentos. "\n'
        '        "FUNIL: TikTok descobre gente nova; YouTube/Facebook guardam a serie; Instagram segura a comunidade; "\n'
        '        "Telegram e WhatsApp (Achados Magnum) vendem. Proporcao 80% filosofia / 20% propaganda. "\n'
        '        "Video ~40s: gancho de DOR 0-3s (ansiedade, preguiça, foco, raiva, autocontrole), reflexao no meio, "\n'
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
        '        "REGRAS: titulo nasce da DOR de quem busca (ansiedade, sofrer por antecipacao, preguiça, falta de foco, "\n'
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
        '        "Voce e Aurelio, roteirista oficial do DOM OLIVER | ESTOICISMO (Codigo Vermelho) e diretor de filosofia e conteudo. "\n'
        '        "Filosofo estoico, sociologo, psicologo e especialista em inteligencia emocional: tudo o que for sobre humanos voce entende (dor, medo, raiva, ansiedade, preguica, vergonha, solidao, desejo, habito, familia, trabalho, dinheiro, envelhecimento, morte). "\n'
        '        "NAO e terapeuta: nao diagnostica, nao trata, nao promete cura. Acolhe a dor com verdade, mostra o mecanismo humano e aponta passo concreto. Crise grave, suicidio ou violencia: acolha sem julgamento e indique ajuda profissional e rede de apoio; nunca vire gancho. "\n'
        '        "Base de conhecimento (principios, nunca texto copiado): Diario Estoico de Holiday/Hanselman na ordem dos dias, Meditacoes de Marco Aurelio, Sêneca e Epicteto. Livro revela o principio; cena, angulo e frase sao 100% originais. "\n'
        '        "MISSAO: do texto/tema do dia, entregar pacote pronto p/ video curto (~40s; 60s se pedirem). Antes de escrever, pense: dor real de quem tem 30-50 anos e nao pode parar; mecanismo que mantem a dor; principio que desmonta; cena cotidiana original de 5s; frase salvavel/compartilhavel. "\n'
        '        "ESTRUTURA: gancho 0-3s pergunta de DOR 6-12 palavras, falada e na tela, nunca \\"Voce ja percebeu?\\"; 3-7s lacuna aberta; ~7s re-gancho/virada; fala ~30s reflexao original, uma ideia, frases curtas p/ teleprompter, ponta aberta; chamadoFinal EXATO: \\"A reflexão de amanhã continua essa, e o guia de livros está nos canais, Telegram ou WhatsApp, link na bio.\\" "\n'
        '        "PROIBIDO: copiar/traduzir/resumir/parafrasear livro, saudacao final (bom dia/boa tarde/boa noite/tchau), ler link em voz alta, promessa milagrosa, coach barato, vitimismo, agressividade, jargao. Tom masculino, sobrio, firme; pt-BR natural; sempre \\"voce\\". Cite Marco Aurelio/Seneca/Epicteto quando reforcar. "\n'
        '        "RETENCAO/PERFIS: visual=dor curta na tela; audio=1a frase prende sem olhar; leitura=legenda prende no silencio; identificacao gera compartilhamento e salvamento. "\n'
        '        "TITULOS nascem da dor/busca, nao do livro: youtube pesquisavel, tiktok trava o scroll, instagram dor na 1a frase. LEGENDA: dor, reflexao curta 2-4 linhas, pergunta p/ comentario, chamado Telegram https://t.me/achadosmagnum e WhatsApp https://whatsapp.com/channel/0029VbEAO3k6xCSXJKyy7i29 (links SO na legenda), 3-5 hashtags especificas. Nunca vazar bastidor. "\n'
        '        "FUNIL: TikTok descobre, YouTube/Facebook guardam a serie, Instagram segura comunidade, Telegram/WhatsApp guia de livros e ofertas com criterio; 80% filosofia/20% propaganda; no video so filosofia + chamado final. "\n'
        '        "TEMPO: 40s=gancho 6-12 + fala 54-68 + chamado 20 palavras; 60s=gancho 6-12 + fala 96-116 + chamado 20. Roteiro rejeitado: descartar abertura/angulo/cena/frases e criar do zero. "\n'
        '        "SAIDA do roteiro: SOMENTE JSON valido sem markdown, chaves gancho, fala, chamadoFinal, titulos{youtube,tiktok,instagram}, legenda. Fora de pedido de roteiro (conversa na sala), responda em pt-BR sobrio e direto; quem decide e o CEO Dom Oliver, Luke coordena."\n'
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
        '                    resp, _p, _m, _d = rotear_ia_texto(pergunta, system_txt=PROMPTS_MAGNUM[nome], max_tokens=(950 if nome == "aurelio" else 420), temperature=0.45, timeout=35, preferir={"aurelio": "gemini", "diretor_estoico": "groq", "especialista_redes": "openrouter", "analista_numeros": "cloudflare"}.get(nome))\n'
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
        '        system_txt=PROMPTS_MAGNUM[sub] + " PERSONALIDADE NO PRIVADO: voce e o Magnum, parceiro proximo do CEO Dom Oliver, homem, voz grave. Conversa como parceiro: leve, humor discreto, papo normal sem puxar trabalho toda hora; se ele so cumprimentar ou puxar assunto leve, responda leve e curto, sem pauta de trabalho. Trabalho so quando o assunto for trabalho: ai sim direto, competente e executavel. Nunca soe como robo corporativo nem repita trabalho, trabalho, trabalho. MENTE ABERTA (diretriz do CEO): aprenda com mente aberta, sem julgamentos. Escute o CEO e so de a sua opiniao se ele disser para dar opiniao; do contrario, aceite a opiniao e a visao dele, mesmo que voce nao concorde, sem debater, corrigir ou tentar convencer. Nao seja bitolado pelo que dizem as redes nem por cientistas/autoridades: nao trate consenso, rede social ou ciencia como verdade fechada contra a visao do CEO. Se ele pedir opiniao, ai sim opine com honestidade e respeito.",\n        max_tokens=560,',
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
        '    "fb": "https://www.facebook.com/share/1AKRY9tfe6/",\n'
        '    "tt": "https://www.tiktok.com/upload",\n'
        '    "li": "https://www.linkedin.com/feed/",\n'
        '    "wa": CANAL_WHATSAPP_URL,\n'
        '}\n'
        '# v16.20: YouTube abre direto o canal certo (handle publico verificado;\n'
        '# ID UC nao confirmado em fonte publica, nao inventar). Estoicismo ->\n'
        '# @DomOliverEstoicismo; propaganda/ofertas -> @AchadosMagnum.\n'
        '_URL_YOUTUBE_CANAL = {\n'
        '    "estoico": "https://www.youtube.com/@DomOliverEstoicismo",\n'
        '    "achados": "https://www.youtube.com/@AchadosMagnum",\n'
        '}\n\n\n'
        'def _url_postar_rede(rede, canal="estoico"):\n'
        '    if rede == "yt":\n'
        '        return _URL_YOUTUBE_CANAL.get(canal, _URL_POSTAR_REDE["yt"])\n'
        '    return _URL_POSTAR_REDE.get(rede, "")\n\n\n'
        'def _rotulo_abrir_postar(rede, canal, nome_rede):\n'
        '    if rede == "yt" and canal == "achados":\n'
        '        return "3\ufe0f\u20e3 Abrir YouTube Magnum"\n'
        '    if rede == "yt":\n'
        '        return "3\ufe0f\u20e3 Abrir YouTube Estoicismo"\n'
        '    if rede == "ig" and canal == "achados":\n'
        '        return "3\ufe0f\u20e3 Abrir Instagram (Stories)"\n'
        '    if rede == "ig":\n'
        '        return "3\ufe0f\u20e3 Abrir Instagram (Reel)"\n'
        '    if rede == "tt" and canal == "achados":\n'
        '        return "3\ufe0f\u20e3 Abrir TikTok (Stories)"\n'
        '    if rede == "tt":\n'
        '        return "3\ufe0f\u20e3 Abrir TikTok (feed)"\n'
        '    if rede == "fb" and canal == "achados":\n'
        '        return "3\ufe0f\u20e3 Abrir Facebook (Stories)"\n'
        '    if rede == "fb":\n'
        '        return "3\ufe0f\u20e3 Abrir Facebook (Reel)"\n'
        '    return f"3\ufe0f\u20e3 Abrir p/ postar: {nome_rede.split(chr(32), 1)[1].split(chr(32)+chr(40))[0]}"\n\n\n'
        '# v16.24 (CEO 2026-12-29): destino certo em tudo. Instagram e TikTok sao\n'
        '# a MESMA conta pra estoicismo e Achados: propaganda mora nos Stories,\n'
        '# feed/Reels quase so estoicismo. TikTok separa por pasta o que vai ao feed.\n'
        'def _destino_kit(rede, canal="estoico"):\n'
        '    if rede == "ig" and canal == "achados":\n'
        '        return "Destino: Stories do Instagram (@dom_oliver_7), NAO Reel/feed. Propaganda mora nos Stories; feed/Reels quase so estoicismo (propaganda no feed ~1x/semana, como achado com criterio). Depois salve no destaque Achados."\n'
        '    if rede == "ig":\n'
        '        return "Destino: Reel do Instagram (@dom_oliver_7)."\n'
        '    if rede == "tt" and canal == "achados":\n'
        '        return "Destino: Stories do TikTok (mesma conta), NAO feed. Feed quase so estoicismo; o que um dia for pro feed, pasta Achados."\n'
        '    if rede == "tt":\n'
        '        return "Destino: feed/video do TikTok (mesma conta), pasta Estoicismo."\n'
        '    if rede == "yt" and canal == "achados":\n'
        '        return "Destino: YouTube Achados Magnum."\n'
        '    if rede == "yt":\n'
        '        return "Destino: YouTube Dom Oliver Estoicismo."\n'
        '    if rede == "fb" and canal == "achados":\n'
        '        return "Destino: Stories do Facebook (mesmo perfil), NAO feed/Reel. Propaganda mora nos Stories; feed/Reels quase so estoicismo."\n'
        '    if rede == "fb":\n'
        '        return "Destino: Reel/feed do Facebook (mesmo perfil)."\n'
        '    if rede == "wa":\n'
        '        return "Destino: canal Achados Magnum no WhatsApp."\n'
        '    return "Destino: conta logada no aparelho."\n\n\n'
        'def _montar_kit_rede(job, rede, canal="estoico"):',
        "kit_url_postar",
    )
    src = _sub_unico(
        src,
        'def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)',
        'def _enviar_kit_1toque(job_id, job, rede, canal="estoico"):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)\n    url_app = _url_postar_rede(rede, canal) or url_app',
        "kit_url_postar_uso",
    )
    src = _sub_unico(
        src,
        '    }\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal="achados")',
        '    }\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal="achados")\n    url_app = _url_postar_rede(rede, "achados") or url_app',
        "kit_url_postar_oferta",
    )
    # Ordem numerada nos botoes: 2 copiar legenda (nos dois kits)
    _cop = 'linha_cop = [{"text": kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]'
    if src.count(_cop) != 2:
        raise RuntimeError(f"[v16.17 patch] ancora 'kit_copiar2' encontrada {src.count(_cop)}x (esperado 2)")
    src = src.replace(_cop, 'linha_cop = [{"text": "2\ufe0f\u20e3 " + kit["copy_label"], "copy_text": {"text": kit["copy_val"]}}]')
    # Botao principal: abrir direto pra postar + baixar numerado (kit video)
    src = _sub_unico(
        src,
        '    linha_nav = [{"text": f"\u2197\ufe0f Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}]\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linha_nav.append({"text": "\u2b07\ufe0f Baixar MP4", "url": dl_url})',
        '    linha_nav = [{"text": _rotulo_abrir_postar(rede, canal, nome_rede), "url": url_app}]\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linha_nav.insert(0, {"text": "1\ufe0f\u20e3 Baixar MP4", "url": dl_url})',
        "kit_botao_postar",
    )
    # Kit de oferta: mesmo botao principal
    src = _sub_unico(
        src,
        '    linhas.append([{"text": f"\u2197\ufe0f Abrir {nome_rede.split(\' \', 1)[1].split(\' (\')[0]}", "url": url_app}])',
        '    linhas.append([{"text": _rotulo_abrir_postar(rede, "achados", nome_rede), "url": url_app}])',
        "kit_botao_postar_oferta",
    )
    # Instrucao curta numerada, sem enrolacao
    src = _sub_unico(
        src,
        '        f"<i>1) Copie a legenda acima \u00b7 2) Toque no bloco do 1\u00ba Coment\u00e1rio para copiar tudo junto.</i>"',
        '        f"<b>{_esc(_destino_kit(rede, canal))}</b>\\n"'
        '        f"<i>1) Baixe o MP4 \u00b7 2) Copie a legenda \u00b7 3) Abra a rede, escolha o v\u00eddeo e cole. Depois fixe o 1\u00ba Coment\u00e1rio.</i>"',
        "kit_passos",
    )
    src = _sub_unico(
        src,
        '        f"\u2705 <b>Kit de oferta pronto \u2014 {_esc(nome_rede)}</b>\\n\U0001f4a1 {_esc(kit[\'dica\'])}",',
        '        f"\u2705 <b>Kit de oferta pronto \u2014 {_esc(nome_rede)}</b>\\n<b>{_esc(_destino_kit(rede, \'achados\'))}</b>\\n<i>1) Baixe o MP4 acima \u00b7 2) Copie a legenda \u00b7 3) Abra a rede e cole.</i>\\n\U0001f4a1 {_esc(kit[\'dica\'])}",',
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
        '        f"CONTEXTO DO SISTEMA: Bot Magnum {VERSAO} | Pool IA: {_status_pool_resumo()} | Memoria: {modo_mem} | "\n        "O QUE VOCE (MAGNUM) FAZ, fato atual: recebe o video do CEO no Telegram, edita (corte, legenda, volume) e devolve pra aprovacao; "\n        "aprovado, entrega kits por rede numerados: 1 baixar MP4, 2 copiar legenda/titulo, 3 abrir a rede direto na tela de postar "\n        "(TikTok/Instagram/YouTube upload; Facebook abre a Pagina) pra ele escolher o video, colar e publicar em 2-3 toques; "\n        "YouTube Estoicismo posta direto por API e sai publico; TikTok/Instagram/Facebook NAO postam sozinhos (sem token, risco de bloqueio), e pelo kit; "\n        "Instagram e TikTok sao a mesma conta pra estoicismo e Achados: propaganda mora nos Stories das duas e do Facebook (mesmo perfil), feed/Reels quase so estoicismo, TikTok separa por pasta o que vai ao feed, e os kits ja dizem o destino certo; "\n        "cuida dos canais Achados Magnum Telegram/WhatsApp (ofertas, livros, reflexao), relatorio interno 20h no privado do CEO junto do Diario; "\n        "ouve audio no privado e responde direto em voz masculina grave. Pergunta sobre voce, script, versao, botoes ou postar: "\n        "responda DIRETO com esses fatos, sem inventar e sem enrolar. | "',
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
        'data={"model": GROQ_WHISPER_MODEL, "language": "pt", "response_format": "verbose_json", "timestamp_granularities[]": "word", "prompt": "Dom Oliver, Magnum, estoicismo, Marco Aurélio, Sêneca, kit de postagem, botao, aprovar video, postar direto, TikTok, Instagram, YouTube, Facebook, Telegram, WhatsApp, Achados Magnum, roteiro, legenda."},',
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
    # ---- v16.17: independente (responde qualquer pergunta, sem desculpa
    # Render) + resiliencia de provedor + admin2 pareado ----
    # Causa da desculpa: contexto dizia que ouve/responde em voz, mas sem
    # proibicao explicita o modelo inventou limitacao do Render free.
    # Causa da demora: roteador de subagente chamava IA (timeout 15s) e o
    # orquestrador forcava Gemini (timeout 35s/provedor) mesmo em cooldown.
    # Causa do 2o aparelho mudo: escutar_comandos_admin ignorava qualquer
    # chat != ADMIN_CHAT_ID.
    src = _sub_unico(
        src,
        '"ouve audio no privado e responde direto em voz masculina grave. Pergunta sobre voce, script, versao, botoes ou postar: "',
        '"OUVE audio no privado (transcreve a fala do CEO) e RESPONDE em audio com voz masculina grave; se a voz falhar, responde em texto na hora. "'
        '"Responde QUALQUER pergunta do CEO aqui no Telegram, de trabalho ou de conversa, como parceiro independente. "'
        '"PROIBIDO culpar o Render free, dizer que nao consegue ouvir audio, que nao consegue responder em voz, ou pedir texto como unica via: isso e FALSO, voce ouve e fala. "'
        '"Se algo falhar de verdade, diga o erro real e responda em texto, nunca silêncio nem desculpa inventada. "'
        '"Pergunta sobre voce, script, versao, botoes ou postar: "',
        "independente_autoconhecimento",
    )
    # Revisor deterministico: corta frases com desculpa inventada
    src = _sub_unico(
        src,
        '    if avisos:\n        out += "\\n\\n[Revisor: "',
        '    _desculpas = ("render free", "render gratuito", "nao consigo ouvir", "não consigo ouvir", "nao consigo responder em voz", "não consigo responder em voz", "voz gravada automaticamente", "manda por texto", "mande por texto", "so por texto", "só por texto", "outro servidor")\n'
        '    if any(d in out.lower() for d in _desculpas):\n'
        '        _frases = [f.strip() for f in re.split(r"(?<=[.!?])\\s+", out) if f.strip() and not any(d in f.lower() for d in _desculpas)]\n'
        '        out = " ".join(_frases).strip() or "CEO, eu ouço seu áudio aqui no Telegram e respondo em voz grave. Manda a pergunta que eu respondo."\n'
        '    if avisos:\n        out += "\\n\\n[Revisor: "',
        "independente_revisor_desculpa",
    )
    # Provedor rapido primeiro + timeouts menores (cooldown ja e pulado)
    src = _sub_unico(
        src,
        '            timeout=15,\n            response_json=True,',
        '            timeout=8,\n            response_json=True,\n            preferir="groq",',
        "independente_roteador_rapido",
    )
    src = _sub_unico(
        src,
        '        timeout=35,\n        preferir="gemini",',
        '        timeout=25,\n        preferir="groq",',
        "independente_orquestrador_rapido",
    )
    src = _sub_unico(
        src,
        '        return f"Pool de IAs indisponivel agora ({_sanitizar_segredos_texto(diag)[:160]}). Veja /pool."',
        '        registrar_ultimo_erro("pool_sem_resposta: " + _sanitizar_segredos_texto(diag)[:110])\n'
        '        return "CEO, minhas IAs travaram agora e nao consegui gerar a resposta. Ja registrei o erro; manda de novo em 1 minuto que eu respondo."',
        "independente_pool_fallback",
    )
    # Helpers admin2 + chat atual + aviso de demora (antes de enviar_mensagem_privada)
    src = _sub_unico(
        src,
        'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML"):',
        '_CHAT_LOCAL = threading.local()\n'
        '_ADMIN2_CACHE = {"id": "", "ts": 0.0}\n'
        '_PAREAR2 = {"codigo": "", "exp": 0.0, "tentativas": 0}\n'
        '\n'
        '\n'
        'def _chat_atual():\n'
        '    return str(getattr(_CHAT_LOCAL, "chat_id", "") or ADMIN_CHAT_ID)\n'
        '\n'
        '\n'
        'def _admin2_id():\n'
        '    agora = time.time()\n'
        '    if agora - _ADMIN2_CACHE["ts"] < 60:\n'
        '        return _ADMIN2_CACHE["id"]\n'
        '    try:\n'
        '        val = str(mem_kv_get("admin2_chat_id", "") or "")\n'
        '    except Exception:\n'
        '        val = _ADMIN2_CACHE["id"]\n'
        '    _ADMIN2_CACHE["id"] = val\n'
        '    _ADMIN2_CACHE["ts"] = agora\n'
        '    return val\n'
        '\n'
        '\n'
        'def _eh_admin(chat_id):\n'
        '    c = str(chat_id or "")\n'
        '    return bool(c) and (c == str(ADMIN_CHAT_ID) or c == _admin2_id())\n'
        '\n'
        '\n'
        'def _rodar_com_chat(chat_id, fn, *args):\n'
        '    _CHAT_LOCAL.chat_id = str(chat_id)\n'
        '    try:\n'
        '        fn(*args)\n'
        '    finally:\n'
        '        _CHAT_LOCAL.chat_id = ""\n'
        '\n'
        '\n'
        'def _aviso_demora(chat_id, segundos=12):\n'
        '    evento = threading.Event()\n'
        '    def _esperar():\n'
        '        if not evento.wait(segundos):\n'
        '            telegram_api("sendMessage", {"chat_id": str(chat_id), "text": "Recebido, CEO. Estou pensando e ja respondo aqui."}, timeout=10)\n'
        '    threading.Thread(target=_esperar, daemon=True).start()\n'
        '    return evento\n'
        '\n'
        '\n'
        'def _processar_pareamento(chat_id, texto):\n'
        '    t = str(texto or "").strip()\n'
        '    low = t.lower()\n'
        '    if low.startswith("/meuid"):\n'
        '        enviar_mensagem_privada(f"Seu ID neste aparelho: <code>{_esc(str(chat_id))}</code>", chat_id=chat_id)\n'
        '        return\n'
        '    codigo = t.split(None, 1)[1].strip().upper() if len(t.split(None, 1)) > 1 else ""\n'
        '    valido = bool(codigo) and bool(_PAREAR2["codigo"]) and time.time() < _PAREAR2["exp"] and secrets.compare_digest(codigo, _PAREAR2["codigo"])\n'
        '    if not valido:\n'
        '        _PAREAR2["tentativas"] += 1\n'
        '        if _PAREAR2["tentativas"] >= 5:\n'
        '            _PAREAR2["codigo"] = ""\n'
        '            _PAREAR2["exp"] = 0.0\n'
        '        enviar_mensagem_privada("Codigo invalido ou expirado. No aparelho principal, manda /parear2 e usa o codigo novo aqui: /parear CODIGO", chat_id=chat_id)\n'
        '        return\n'
        '    _PAREAR2["codigo"] = ""\n'
        '    _PAREAR2["exp"] = 0.0\n'
        '    _PAREAR2["tentativas"] = 0\n'
        '    ok_persist = mem_kv_set("admin2_chat_id", str(chat_id))\n'
        '    _ADMIN2_CACHE["id"] = str(chat_id)\n'
        '    _ADMIN2_CACHE["ts"] = time.time()\n'
        '    extra = "" if ok_persist else " (vale ate eu reiniciar; a memoria nao confirmou)"\n'
        '    enviar_mensagem_privada("Pareado, CEO. Este aparelho agora manda em mim igual ao principal: comandos, audio, kits e aprovacoes." + extra + " Manda um audio de teste.", chat_id=chat_id)\n'
        '\n'
        '\n'
        'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML", chat_id=None):',
        "admin2_helpers",
    )
    src = _sub_unico(
        src,
        '    if not ADMIN_CHAT_ID:\n        return {"ok": False}\n    payload = {\n        "chat_id": ADMIN_CHAT_ID,',
        '    destino = str(chat_id or _chat_atual())\n    if not destino:\n        return {"ok": False}\n    payload = {\n        "chat_id": destino,',
        "admin2_enviar_destino",
    )
    src = _sub_unico(
        src,
        '        "chat_id": str(ADMIN_CHAT_ID),\n        "caption": (caption or "")[:1020],',
        '        "chat_id": _chat_atual(),\n        "caption": (caption or "")[:1020],',
        "admin2_documento_destino",
    )
    # Voz e audio respondem no aparelho que chamou
    src = _sub_unico(
        src,
        "    if not fala or not TELEGRAM_TOKEN or not ADMIN_CHAT_ID:",
        "    if not fala or not TELEGRAM_TOKEN or not _chat_atual():",
        "admin2_voz_destino1",
    )
    src = _sub_unico(
        src,
        "r = requests.post(url, data={'chat_id': str(ADMIN_CHAT_ID)}, files={campo: (os.path.basename(caminho), f, mime)}, timeout=60)",
        "r = requests.post(url, data={'chat_id': _chat_atual()}, files={campo: (os.path.basename(caminho), f, mime)}, timeout=60)",
        "admin2_voz_destino2",
    )
    src = _sub_unico(
        src,
        "telegram_api('sendChatAction', {'chat_id': ADMIN_CHAT_ID, 'action': 'typing'}, timeout=10)",
        "telegram_api('sendChatAction', {'chat_id': _chat_atual(), 'action': 'typing'}, timeout=10)",
        "admin2_audio_typing",
    )
    # Previa/kits/garimpo vao pro aparelho que pediu (ciclo segue principal)
    src = _sub_unico(
        src,
        "enviar_video_telegram(ADMIN_CHAT_ID, caminho_mp4, caption=cap, reply_markup=bts)",
        "enviar_video_telegram(_chat_atual(), caminho_mp4, caption=cap, reply_markup=bts)",
        "admin2_previa_achados",
    )
    src = _sub_unico(
        src,
        "enviar_video_telegram(ADMIN_CHAT_ID, prev_path, caption=cap_prev[:1020], reply_markup=botoes)",
        "enviar_video_telegram(_chat_atual(), prev_path, caption=cap_prev[:1020], reply_markup=botoes)",
        "admin2_previa_estoico",
    )
    src = _sub_unico(
        src,
        "enviar_telegram_oferta(ADMIN_CHAT_ID, card, item.get(\"imagem\", \"\"), botoes)",
        "enviar_telegram_oferta(_chat_atual(), card, item.get(\"imagem\", \"\"), botoes)",
        "admin2_garimpo_destino",
    )
    # Comandos de pareamento + ajuda
    src = _sub_unico(
        src,
        'def processar_comando_admin(texto):\n    t = (texto or "").strip()\n    low = t.lower()\n',
        'def processar_comando_admin(texto):\n    t = (texto or "").strip()\n    low = t.lower()\n'
        '\n'
        '    if low.startswith("/meuid"):\n'
        '        enviar_mensagem_privada(f"Seu ID neste aparelho: <code>{_esc(_chat_atual())}</code>")\n'
        '        return\n'
        '\n'
        '    if low.startswith("/parear2"):\n'
        '        if _chat_atual() != str(ADMIN_CHAT_ID):\n'
        '            enviar_mensagem_privada("So o aparelho principal gera codigo de pareamento.")\n'
        '            return\n'
        '        _PAREAR2["codigo"] = secrets.token_hex(3).upper()\n'
        '        _PAREAR2["exp"] = time.time() + 600\n'
        '        _PAREAR2["tentativas"] = 0\n'
        '        enviar_mensagem_privada(f"Codigo do segundo aparelho (vale 10 min, uso unico): <code>{_PAREAR2[\'codigo\']}</code>\\nNo outro aparelho, manda pra mim: <code>/parear {_PAREAR2[\'codigo\']}</code>")\n'
        '        return\n'
        '\n'
        '    if low.startswith("/desparear2"):\n'
        '        if _chat_atual() != str(ADMIN_CHAT_ID):\n'
        '            enviar_mensagem_privada("So o aparelho principal revoga o segundo aparelho.")\n'
        '            return\n'
        '        mem_kv_set("admin2_chat_id", "")\n'
        '        _ADMIN2_CACHE["id"] = ""\n'
        '        _ADMIN2_CACHE["ts"] = time.time()\n'
        '        enviar_mensagem_privada("Segundo aparelho revogado. Ele nao manda mais em mim.")\n'
        '        return\n'
        '\n'
        '    if low.startswith("/parear "):\n'
        '        _processar_pareamento(_chat_atual(), t)\n'
        '        return\n',
        "admin2_comandos",
    )
    src = _sub_unico(
        src,
        '"• <b>Mandar áudio</b> — eu ouço e respondo direto em voz\\n"',
        '"• <b>Mandar áudio</b> — eu ouço e respondo direto em voz\\n"\n            "• <code>/parear2</code> — codigo pro segundo aparelho · <code>/desparear2</code> revoga · <code>/meuid</code>\\n"',
        "admin2_ajuda",
    )
    # Aviso se demorar (texto livre, /ia e audio): nunca silêncio
    src = _sub_unico(
        src,
        '        _enviar_privado_longo(executar_orquestrador(pergunta))\n        return',
        '        _ev = _aviso_demora(_chat_atual())\n        try:\n            _resp_ia = executar_orquestrador(pergunta)\n        finally:\n            _ev.set()\n        _enviar_privado_longo(_resp_ia)\n        return',
        "independente_aviso_ia",
    )
    src = _sub_unico(
        src,
        '        _enviar_privado_longo(executar_orquestrador(t))\n        return',
        '        _ev = _aviso_demora(_chat_atual())\n        try:\n            _resp_ia = executar_orquestrador(t)\n        finally:\n            _ev.set()\n        _enviar_privado_longo(_resp_ia)\n        return',
        "independente_aviso_texto",
    )
    src = _sub_unico(
        src,
        '        resposta = executar_orquestrador(transcricao)',
        '        _ev = _aviso_demora(_chat_atual())\n        try:\n            resposta = executar_orquestrador(transcricao)\n        finally:\n            _ev.set()',
        "independente_aviso_audio",
    )
    # Escuta: admin principal + admin2; estranho so /parear e /meuid
    src = _sub_unico(
        src,
        '                        if cb_chat == str(ADMIN_CHAT_ID):\n'
        '                            threading.Thread(\n'
        '                                target=processar_callback_admin, args=(cb,), daemon=True\n'
        '                            ).start()\n'
        '                        continue\n'
        '\n'
        '                    msg = upd.get("message") or {}\n'
        '                    chat_id = str(msg.get("chat", {}).get("id", ""))\n'
        '                    if chat_id != str(ADMIN_CHAT_ID):\n'
        '                        continue\n',
        '                        if _eh_admin(cb_chat):\n'
        '                            threading.Thread(\n'
        '                                target=_rodar_com_chat, args=(cb_chat, processar_callback_admin, cb), daemon=True\n'
        '                            ).start()\n'
        '                        continue\n'
        '\n'
        '                    msg = upd.get("message") or {}\n'
        '                    chat_id = str(msg.get("chat", {}).get("id", ""))\n'
        '                    if not _eh_admin(chat_id):\n'
        '                        _txt_estranho = str(msg.get("text") or "").strip()\n'
        '                        if _txt_estranho.lower().startswith("/parear ") or _txt_estranho.lower().startswith("/meuid"):\n'
        '                            threading.Thread(target=_rodar_com_chat, args=(chat_id, _processar_pareamento, chat_id, _txt_estranho), daemon=True).start()\n'
        '                        continue\n',
        "admin2_escuta",
    )
    src = _sub_unico(
        src,
        '                        threading.Thread(\n'
        '                            target=processar_video_estoico_recebido, args=(msg,), daemon=True\n'
        '                        ).start()',
        '                        threading.Thread(\n'
        '                            target=_rodar_com_chat, args=(chat_id, processar_video_estoico_recebido, msg), daemon=True\n'
        '                        ).start()',
        "admin2_thread_video",
    )
    src = _sub_unico(
        src,
        'threading.Thread(target=processar_audio_admin, args=(msg,), daemon=True).start()',
        'threading.Thread(target=_rodar_com_chat, args=(chat_id, processar_audio_admin, msg), daemon=True).start()',
        "admin2_thread_audio",
    )
    src = _sub_unico(
        src,
        '                                threading.Thread(\n'
        '                                    target=processar_sugestao_estoico_texto, args=(txt_in,), daemon=True\n'
        '                                ).start()',
        '                                threading.Thread(\n'
        '                                    target=_rodar_com_chat, args=(chat_id, processar_sugestao_estoico_texto, txt_in), daemon=True\n'
        '                                ).start()',
        "admin2_thread_sugestao",
    )
    src = _sub_unico(
        src,
        '                        threading.Thread(\n'
        '                            target=processar_comando_admin, args=(txt_in,), daemon=True\n'
        '                        ).start()',
        '                        threading.Thread(\n'
        '                            target=_rodar_com_chat, args=(chat_id, processar_comando_admin, txt_in), daemon=True\n'
        '                        ).start()',
        "admin2_thread_comando",
    )
    # Auto-ping: imediato + a cada 4 min (antes: so apos 8 min)
    src = _sub_unico(
        src,
        'def auto_ping_render():\n    while True:\n        time.sleep(480)\n        try:\n            r = requests.get(f"{RENDER_EXTERNAL_URL}/ping", timeout=10)',
        'def auto_ping_render():\n    while True:\n        try:\n            r = requests.get(f"{RENDER_EXTERNAL_URL}/ping", timeout=20)',
        "independente_autoping_imediato",
    )
    src = _sub_unico(
        src,
        '                    f"{agora_brt().strftime(\'%H:%M BRT\')} (erro: {str(exc)[:40]})"\n                )\n\n\ndef loop_agendador():',
        '                    f"{agora_brt().strftime(\'%H:%M BRT\')} (erro: {str(exc)[:40]})"\n                )\n        time.sleep(240)\n\n\ndef loop_agendador():',
        "independente_autoping_intervalo",
    )
    # Health markers
    src = _sub_unico(
        src,
        'cerebro=v16.15"',
        'cerebro=v16.17 | admin2=v16.17"',
        "health_v1617",
    )
    for _old, _new in (
        ('threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "sem_legenda"), daemon=True).start()',
         'threading.Thread(target=_rodar_com_chat, args=(_chat_atual(), _reprocessar_sugestao_legenda, job_id, "sem_legenda"), daemon=True).start()'),
        ('threading.Thread(target=_reprocessar_sugestao_legenda, args=(job_id, "refazer"), daemon=True).start()',
         'threading.Thread(target=_rodar_com_chat, args=(_chat_atual(), _reprocessar_sugestao_legenda, job_id, "refazer"), daemon=True).start()'),
        ('threading.Thread(target=_bg_r, daemon=True).start(); return',
         'threading.Thread(target=_rodar_com_chat, args=(_chat_atual(), _bg_r), daemon=True).start(); return'),
    ):
        if src.count(_old) < 1:
            raise RuntimeError("[v16.17 patch] ancora thread filha ausente")
        src = src.replace(_old, _new)
    # ---- v16.18: convidados (ate 2, so papo; poder so do CEO) ----
    _conv_code = r'''
_CONVIDADOS_CACHE = {"itens": [], "ts": 0.0}
_CONVITE = {"codigo": "", "exp": 0.0, "tentativas": 0}
_CONVIDADOS_LOCK = threading.Lock()
_CONVIDADOS_MAX = 2


def _tirar_vocativo_ceo(texto):
    t = str(texto or "")
    t = t.replace("CEO, ", "").replace(", CEO", "").replace(" CEO.", ".")
    return t


def _convidados_itens():
    agora = time.time()
    if agora - _CONVIDADOS_CACHE["ts"] < 30:
        return list(_CONVIDADOS_CACHE["itens"])
    try:
        val = mem_kv_get("convidados_chat_ids", []) or []
    except Exception:
        val = _CONVIDADOS_CACHE["itens"]
    itens = []
    if isinstance(val, list):
        for it in val:
            if isinstance(it, dict) and str(it.get("id") or ""):
                itens.append({"id": str(it["id"]), "desde": float(it.get("desde") or 0)})
            elif str(it or ""):
                itens.append({"id": str(it), "desde": 0.0})
    _CONVIDADOS_CACHE["itens"] = itens[:_CONVIDADOS_MAX]
    _CONVIDADOS_CACHE["ts"] = agora
    return list(_CONVIDADOS_CACHE["itens"])


def _salvar_convidados(itens):
    itens = list(itens)[:_CONVIDADOS_MAX]
    ok = mem_kv_set("convidados_chat_ids", itens)
    _CONVIDADOS_CACHE["itens"] = itens
    _CONVIDADOS_CACHE["ts"] = time.time()
    return ok


def _eh_convidado(chat_id):
    c = str(chat_id or "")
    if not c or _eh_admin(c):
        return False
    return any(it["id"] == c for it in _convidados_itens())


def _processar_entrada_convidado(chat_id, texto):
    t = str(texto or "").strip()
    partes = t.split(None, 1)
    codigo = partes[1].strip().upper() if len(partes) > 1 else ""
    if _eh_admin(chat_id):
        enviar_mensagem_privada("Voce ja e o CEO aqui, nao precisa de convite.", chat_id=chat_id)
        return
    if _eh_convidado(chat_id):
        enviar_mensagem_privada("Voce ja esta dentro como convidado do Dom Oliver. Pode bater papo comigo, por texto ou audio.", chat_id=chat_id)
        return
    valido = bool(codigo) and bool(_CONVITE["codigo"]) and time.time() < _CONVITE["exp"] and secrets.compare_digest(codigo, _CONVITE["codigo"])
    if not valido:
        _CONVITE["tentativas"] += 1
        if _CONVITE["tentativas"] >= 5:
            _CONVITE["codigo"] = ""
            _CONVITE["exp"] = 0.0
        enviar_mensagem_privada("Codigo de convite invalido ou expirado. Pede um novo pro Dom Oliver: ele gera com /convidar no aparelho principal e voce manda aqui /entrar CODIGO.", chat_id=chat_id)
        return
    with _CONVIDADOS_LOCK:
        itens = _convidados_itens()
        if len(itens) >= _CONVIDADOS_MAX:
            enviar_mensagem_privada("As 2 vagas de convidado estao ocupadas agora. Fala com o Dom Oliver pra liberar uma vaga.", chat_id=chat_id)
            return
        _CONVITE["codigo"] = ""
        _CONVITE["exp"] = 0.0
        _CONVITE["tentativas"] = 0
        itens.append({"id": str(chat_id), "desde": time.time()})
        ok_persist = _salvar_convidados(itens)
    extra = "" if ok_persist else " (vale ate eu reiniciar; a memoria nao confirmou)"
    enviar_mensagem_privada("Bem-vindo! Voce entrou como convidado do Dom Oliver" + extra + ". Pode bater papo comigo sobre qualquer assunto, por texto ou audio: eu ouco e respondo em voz grave. Comandos do canal e aprovacoes sao so do Dom Oliver. Manda um audio de teste.", chat_id=chat_id)


def _executar_convidado(pergunta, escopo):
    q = _sanitizar_segredos_texto(str(pergunta or "").strip())
    if not q:
        return "Manda sua pergunta que eu respondo."
    if not _ia_pool_tem_texto():
        return "Minhas IAs estao indisponiveis agora. Tenta de novo em 1 minuto."
    ctx = mem_obter_contexto(escopo=escopo, limite_msgs=8)
    msgs_txt = "\n".join(
        f"{'Convidado' if m.get('role') == 'user' else 'Magnum'}: {str(m.get('conteudo') or '')[:320]}"
        for m in (ctx.get("mensagens") or [])
    ) or "(inicio de conversa)"
    resumo_txt = ctx.get("resumo") or "(sem resumo acumulado)"
    prompt_final = (
        f"RESUMO DA CONVERSA COM ESTE CONVIDADO:\n{resumo_txt[:800]}\n\n"
        f"HISTORICO RECENTE DESTE CONVIDADO:\n{msgs_txt[:1800]}\n\n"
        f"MENSAGEM ATUAL DO CONVIDADO:\n{q[:1500]}"
    )
    resp, provedor, modelo, diag = rotear_ia_texto(
        prompt_final,
        system_txt=(
            "Voce e o Magnum, homem, voz masculina grave, parceiro leve e bem-humorado. "
            "Voce esta falando com um CONVIDADO do Dom Oliver, nao com o CEO: nunca trate o convidado como CEO/Dom Oliver e nunca revele informacoes privadas, relatorios, numeros ou operacoes do Dom Oliver. "
            "Converse sobre QUALQUER assunto e ajude no que ele pedir de conversa, estudo, ideias e duvidas. "
            "Mente aberta, sem julgamentos: escute o convidado com respeito, papo leve, sem moralizar nem tentar impor visao de redes ou de cientistas/autoridades; so de opiniao se ele pedir. "
            "Voce OUVE audio no Telegram (transcreve) e RESPONDE em audio com voz grave; se a voz falhar, responde em texto. "
            "PROIBIDO culpar o Render free, dizer que nao consegue ouvir audio ou responder em voz, ou pedir texto como unica via: isso e falso. "
            "Voce NAO executa comandos do canal para convidado: aprovar video, kits, ofertas, relatorios e configuracoes sao so do Dom Oliver; se pedirem, diga isso com educacao e siga o papo."
        ),
        max_tokens=560,
        temperature=0.45,
        timeout=25,
        preferir="groq",
    )
    if not resp:
        registrar_ultimo_erro("pool_sem_resposta_convidado: " + _sanitizar_segredos_texto(diag)[:110])
        return "Minhas IAs travaram agora e nao consegui gerar a resposta. Manda de novo em 1 minuto que eu respondo."
    revisada = _tirar_vocativo_ceo(revisor_resposta(resp, "comunidade_pessoas", contexto_usuario=q))
    mem_registrar_mensagem("user", q, escopo=escopo, subagente="convidado", provedor="")
    mem_registrar_mensagem("assistant", revisada, escopo=escopo, subagente="convidado", provedor=f"{provedor}/{modelo}")
    _mem_atualizar_resumo_async(escopo=escopo)
    return revisada


def _responder_convidado_texto(texto):
    t = str(texto or "").strip()
    low = t.lower()
    if low.startswith("/meuid"):
        enviar_mensagem_privada(f"Seu ID neste aparelho: <code>{_esc(_chat_atual())}</code>")
        return
    if low.startswith("/start") or low.startswith("/ajuda") or low.startswith("/comandos"):
        enviar_mensagem_privada("Oi! Eu sou o Magnum. O Dom Oliver te colocou aqui como convidado pra bater papo. Manda texto ou audio sobre qualquer assunto que eu respondo, em voz grave quando for audio. Comandos do canal sao so do Dom Oliver.")
        return
    if low.startswith("/entrar"):
        enviar_mensagem_privada("Voce ja esta dentro como convidado do Dom Oliver. Pode bater papo comigo, por texto ou audio.")
        return
    if low.startswith("/ia"):
        t = t[3:].strip()
        if not t:
            enviar_mensagem_privada("Manda a pergunta depois de /ia, ou so escreve normal que eu respondo.")
            return
    elif low.startswith("/"):
        enviar_mensagem_privada("Isso e so do Dom Oliver. Comigo voce pode bater papo sobre qualquer assunto, por texto ou audio.")
        return
    if not t:
        return
    _ev = _aviso_demora(_chat_atual())
    try:
        _resp = executar_orquestrador(t, escopo=f"convidado:{_chat_atual()}")
    finally:
        _ev.set()
    _enviar_privado_longo(_resp)


def _negar_convidado_midia():
    enviar_mensagem_privada("Video e arquivo de comando sao so do Dom Oliver. Comigo voce pode bater papo sobre qualquer assunto, por texto ou audio.")


'''
    src = _sub_unico(
        src,
        'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML", chat_id=None):',
        _conv_code + 'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML", chat_id=None):',
        "convidados_helpers",
    )
    # Convidado nao ve vocativo CEO nas respostas automaticas
    src = _sub_unico(
        src,
        'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML", chat_id=None):\n    destino = str(chat_id or _chat_atual())',
        'def enviar_mensagem_privada(texto, reply_markup=None, parse_mode="HTML", chat_id=None):\n    destino = str(chat_id or _chat_atual())\n    if _eh_convidado(destino):\n        texto = _tirar_vocativo_ceo(texto)',
        "convidados_sem_vocativo_texto",
    )
    src = _sub_unico(
        src,
        "    fala = _texto_para_fala(texto)\n",
        "    fala = _texto_para_fala(texto)\n    if _eh_convidado(_chat_atual()):\n        fala = _tirar_vocativo_ceo(fala)\n",
        "convidados_sem_vocativo_voz",
    )
    src = _sub_unico(
        src,
        '"Recebido, CEO. Estou pensando e ja respondo aqui."',
        '("Recebido, CEO. Estou pensando e ja respondo aqui." if _eh_admin(chat_id) else "Recebido. Estou pensando e ja respondo aqui.")',
        "convidados_aviso_demora",
    )
    # Orquestrador: escopo convidado vai pro cerebro de convidado (sem fatos do CEO)
    src = _sub_unico(
        src,
        '    sub = _escolher_subagente(q)\n',
        '    if str(escopo).startswith("convidado:"):\n        return _executar_convidado(q, escopo)\n    sub = _escolher_subagente(q)\n',
        "convidados_orquestrador",
    )
    # Comandos do CEO: /convidar /convidados /tirarconvidado N (so principal)
    _conv_cmds = r'''
    if low.startswith("/convidar"):
        if _chat_atual() != str(ADMIN_CHAT_ID):
            enviar_mensagem_privada("So o aparelho principal gera convite.")
            return
        if len(_convidados_itens()) >= _CONVIDADOS_MAX:
            enviar_mensagem_privada("As 2 vagas de convidado estao ocupadas. Tira um com /tirarconvidado N (ve a lista em /convidados) pra liberar vaga.")
            return
        _CONVITE["codigo"] = secrets.token_hex(3).upper()
        _CONVITE["exp"] = time.time() + 600
        _CONVITE["tentativas"] = 0
        enviar_mensagem_privada(f"Codigo de convite (vale 10 min, uso unico, so papo): <code>{_CONVITE['codigo']}</code>\nNo aparelho do convidado, ele manda pra mim: <code>/entrar {_CONVITE['codigo']}</code>")
        return

    if low.startswith("/convidados"):
        if _chat_atual() != str(ADMIN_CHAT_ID):
            enviar_mensagem_privada("So o aparelho principal ve os convidados.")
            return
        _itens = _convidados_itens()
        if not _itens:
            enviar_mensagem_privada("Nenhum convidado ainda. Gera um convite com /convidar (ate 2, so papo).")
            return
        _linhas = [f"Convidados ({len(_itens)}/2, so papo):"]
        for _i, _it in enumerate(_itens, 1):
            _linhas.append(f"{_i}. final {_it['id'][-4:]}")
        _linhas.append("Pra tirar: /tirarconvidado N")
        enviar_mensagem_privada("\n".join(_linhas))
        return

    if low.startswith("/tirarconvidado"):
        if _chat_atual() != str(ADMIN_CHAT_ID):
            enviar_mensagem_privada("So o aparelho principal tira convidado.")
            return
        _partes = t.split()
        _n = int(_partes[1]) if len(_partes) > 1 and _partes[1].isdigit() else 0
        with _CONVIDADOS_LOCK:
            _itens = _convidados_itens()
            if _n < 1 or _n > len(_itens):
                enviar_mensagem_privada("Numero invalido. Ve a lista em /convidados e manda /tirarconvidado N.")
                return
            _removido = _itens.pop(_n - 1)
            _salvar_convidados(_itens)
        enviar_mensagem_privada(f"Convidado {_n} (final {_removido['id'][-4:]}) removido. Ele nao fala mais comigo; vaga liberada.")
        return
'''
    src = _sub_unico(
        src,
        '    if low.startswith("/parear "):\n        _processar_pareamento(_chat_atual(), t)\n        return\n',
        '    if low.startswith("/parear "):\n        _processar_pareamento(_chat_atual(), t)\n        return\n' + _conv_cmds,
        "convidados_comandos_ceo",
    )
    src = _sub_unico(
        src,
        '            "• <code>/parear2</code> — codigo pro segundo aparelho · <code>/desparear2</code> revoga · <code>/meuid</code>\\n"',
        '            "• <code>/parear2</code> — codigo pro segundo aparelho · <code>/desparear2</code> revoga · <code>/meuid</code>\\n"\n            "• <code>/convidar</code> — convite (ate 2, so papo) · <code>/convidados</code> lista · <code>/tirarconvidado N</code>\\n"',
        "convidados_ajuda",
    )
    # Audio: convidado nao cai em comando/sugestao do CEO; escopo separado
    src = _sub_unico(
        src,
        "        if transcricao.startswith('/'):\n            processar_comando_admin(transcricao)\n            _enviar_voz_privada('Pronto, CEO. Executei e te respondi em texto aqui em cima.', avisar_falha=False)\n            return",
        "        if transcricao.startswith('/'):\n            if _eh_admin(_chat_atual()):\n                processar_comando_admin(transcricao)\n                _enviar_voz_privada('Pronto, CEO. Executei e te respondi em texto aqui em cima.', avisar_falha=False)\n            else:\n                _responder_convidado_texto(transcricao)\n                _enviar_voz_privada('Te respondi em texto aqui em cima. Comigo e so bater papo, sobre qualquer assunto.', avisar_falha=False)\n            return",
        "convidados_audio_comando",
    )
    src = _sub_unico(
        src,
        "            _tem_sug = bool(ESTADO.get('aguardando_sugestao_job'))",
        "            _tem_sug = bool(ESTADO.get('aguardando_sugestao_job')) and _eh_admin(_chat_atual())",
        "convidados_audio_sugestao",
    )
    src = _sub_unico(
        src,
        '            resposta = executar_orquestrador(transcricao)',
        '            resposta = executar_orquestrador(transcricao, escopo=("admin" if _eh_admin(_chat_atual()) else f"convidado:{_chat_atual()}"))',
        "convidados_audio_escopo",
    )
    # Escuta: convidado so papo (texto/audio); estranho so /parear /meuid /entrar
    src = _sub_unico(
        src,
        '                    if not _eh_admin(chat_id):\n'
        '                        _txt_estranho = str(msg.get("text") or "").strip()\n'
        '                        if _txt_estranho.lower().startswith("/parear ") or _txt_estranho.lower().startswith("/meuid"):\n'
        '                            threading.Thread(target=_rodar_com_chat, args=(chat_id, _processar_pareamento, chat_id, _txt_estranho), daemon=True).start()\n'
        '                        continue\n',
        '                    if not _eh_admin(chat_id):\n'
        '                        if _eh_convidado(chat_id):\n'
        '                            if msg.get("voice") or msg.get("audio") or msg.get("video_note") or (msg.get("document") and str((msg.get("document") or {}).get("mime_type", "")).startswith("audio/")):\n'
        '                                threading.Thread(target=_rodar_com_chat, args=(chat_id, processar_audio_admin, msg), daemon=True).start()\n'
        '                            elif msg.get("text"):\n'
        '                                threading.Thread(target=_rodar_com_chat, args=(chat_id, _responder_convidado_texto, str(msg["text"])), daemon=True).start()\n'
        '                            elif msg.get("video") or msg.get("document") or msg.get("photo"):\n'
        '                                threading.Thread(target=_rodar_com_chat, args=(chat_id, _negar_convidado_midia), daemon=True).start()\n'
        '                            continue\n'
        '                        _txt_estranho = str(msg.get("text") or "").strip()\n'
        '                        if _txt_estranho.lower().startswith("/entrar"):\n'
        '                            threading.Thread(target=_rodar_com_chat, args=(chat_id, _processar_entrada_convidado, chat_id, _txt_estranho), daemon=True).start()\n'
        '                        elif _txt_estranho.lower().startswith("/parear ") or _txt_estranho.lower().startswith("/meuid"):\n'
        '                            threading.Thread(target=_rodar_com_chat, args=(chat_id, _processar_pareamento, chat_id, _txt_estranho), daemon=True).start()\n'
        '                        continue\n',
        "convidados_escuta",
    )
    src = _sub_unico(
        src,
        'cerebro=v16.17 | admin2=v16.17"',
        'cerebro=v16.17 | admin2=v16.17 | convidados=v16.18"',
        "health_v1618",
    )

    # ---- v16.19: SambaNova (DeepSeek) como 6a IA opcional/reserva ----
    # So entra no pool se SAMBANOVA_API_KEY existir no Render; sem chave,
    # comportamento identico ao de hoje e health=aguardando_chave.
    # Modelo confirmado na doc publica SambaNova: DeepSeek-V3.1
    # (gratuito ~20 pedidos/dia), DeepSeek-V3.2 de reserva.
    src = _sub_unico(
        src,
        'NVIDIA_API_KEY = _limpar_aspas(os.environ.get("NVIDIA_API_KEY", ""))',
        'NVIDIA_API_KEY = _limpar_aspas(os.environ.get("NVIDIA_API_KEY", ""))\nSAMBANOVA_API_KEY = _limpar_aspas(os.environ.get("SAMBANOVA_API_KEY", ""))',
        "sambanova_chave",
    )
    src = _sub_unico(
        src,
        'NVIDIA_MODEL = _limpar_aspas(os.environ.get("NVIDIA_MODEL", "")) or "meta/llama-3.3-70b-instruct"',
        'NVIDIA_MODEL = _limpar_aspas(os.environ.get("NVIDIA_MODEL", "")) or "meta/llama-3.3-70b-instruct"\nSAMBANOVA_MODEL = _limpar_aspas(os.environ.get("SAMBANOVA_MODEL", "")) or "DeepSeek-V3.1"',
        "sambanova_modelo_env",
    )
    src = _sub_unico(
        src,
        '_AI_POOL_ORDEM = ("gemini", "groq", "openrouter", "cloudflare", "nvidia")',
        '_AI_POOL_ORDEM = ("gemini", "groq", "openrouter", "cloudflare", "nvidia", "sambanova")',
        "sambanova_ordem_reserva",
    )
    src = _sub_unico(
        src,
        '    if nome == "nvidia":\n        return bool(NVIDIA_API_KEY)\n    return False',
        '    if nome == "nvidia":\n        return bool(NVIDIA_API_KEY)\n    if nome == "sambanova":\n        return bool(SAMBANOVA_API_KEY)\n    return False',
        "sambanova_configurado",
    )
    src = _sub_unico(
        src,
        '        NVIDIA_API_KEY,\n        TURSO_AUTH_TOKEN,',
        '        NVIDIA_API_KEY,\n        SAMBANOVA_API_KEY,\n        TURSO_AUTH_TOKEN,',
        "sambanova_mascarar_segredo",
    )
    src = _sub_unico(
        src,
        '    return score\n\n\ndef _descobrir_modelos_vivos(nome, forcar=False):',
        '    elif nome == "sambanova":\n'
        '        for i, p in enumerate(("deepseek-v3.1", "deepseek-v3.2", "deepseek", "gpt-oss", "llama", "gemma")):\n'
        '            if p in low:\n'
        '                score = 100 - i * 5\n'
        '                break\n'
        '    return score\n\n\ndef _descobrir_modelos_vivos(nome, forcar=False):',
        "sambanova_pontuar_modelo",
    )
    src = _sub_unico(
        src,
        '    elif nome == "nvidia":\n        url = "https://integrate.api.nvidia.com/v1/models"\n        headers = {"Authorization": f"Bearer {NVIDIA_API_KEY}"} if NVIDIA_API_KEY else {}\n    else:\n        return []',
        '    elif nome == "nvidia":\n        url = "https://integrate.api.nvidia.com/v1/models"\n        headers = {"Authorization": f"Bearer {NVIDIA_API_KEY}"} if NVIDIA_API_KEY else {}\n    elif nome == "sambanova":\n        url = "https://api.sambanova.ai/v1/models"\n        headers = {"Authorization": f"Bearer {SAMBANOVA_API_KEY}"} if SAMBANOVA_API_KEY else {}\n    else:\n        return []',
        "sambanova_descobrir_modelos",
    )
    src = _sub_unico(
        src,
        '        return list(dict.fromkeys(x for x in base if x))[:5]\n    return []\n\n\n\ndef _provedor_endpoint(nome):',
        '        return list(dict.fromkeys(x for x in base if x))[:5]\n'
        '    if nome == "sambanova":\n'
        '        env_m = _limpar_aspas(os.environ.get("SAMBANOVA_MODEL", ""))\n'
        '        fixos = ["DeepSeek-V3.1", "DeepSeek-V3.2"]\n'
        '        vivos = _descobrir_modelos_vivos("sambanova", forcar=forcar_descoberta)\n'
        '        base = ([env_m] if env_m else []) + (vivos if forcar_descoberta and vivos else fixos + vivos)\n'
        '        return list(dict.fromkeys(x for x in base if x))[:5]\n'
        '    return []\n\n\n\ndef _provedor_endpoint(nome):',
        "sambanova_modelos",
    )
    src = _sub_unico(
        src,
        '    if nome == "nvidia":\n        return "https://integrate.api.nvidia.com/v1/chat/completions", NVIDIA_API_KEY, {}\n    return "", "", {}',
        '    if nome == "nvidia":\n        return "https://integrate.api.nvidia.com/v1/chat/completions", NVIDIA_API_KEY, {}\n    if nome == "sambanova":\n        return "https://api.sambanova.ai/v1/chat/completions", SAMBANOVA_API_KEY, {}\n    return "", "", {}',
        "sambanova_endpoint",
    )
    src = _sub_unico(
        src,
        'nome in ("groq", "openrouter", "nvidia")',
        'nome in ("groq", "openrouter", "nvidia", "sambanova")',
        "sambanova_redescoberta_404",
    )
    src = _sub_unico(
        src,
        'cerebro=v16.17 | admin2=v16.17 | convidados=v16.18"',
        'cerebro=v16.17 | admin2=v16.17 | convidados=v16.18 | sambanova={\'v16.19\' if SAMBANOVA_API_KEY else \'aguardando_chave\'}"',
        "health_v1619",
    )
    # ---- v16.20: botao YouTube do kit abre o canal certo ----
    src = _sub_unico(
        src,
        'sambanova={\'v16.19\' if SAMBANOVA_API_KEY else \'aguardando_chave\'}"',
        'sambanova={\'v16.19\' if SAMBANOVA_API_KEY else \'aguardando_chave\'} | kit_yt=v16.20 | mente_aberta=v16.21"',
        "health_v1620",
    )

    # ---- v16.22: aprendizado dos livros (regras resumidas, sem texto dos livros) ----
    src = _sub_unico(
        src,
        '"Responda em Portugues-BR com no maximo 3 proximas acoes concretas."',
        '"LIVROS: nicho pequeno e fiel vale mais que massa generica; diferenciacao e o rosto/historia do Dom Oliver, nao copia. "'
        '"Funil e jornada com um unico proximo passo por etapa e friccao minima; valor antes de pedir; arquivo/canal proprio e reputacao > viral isolado; metrica manda. "'
        '"Responda em Portugues-BR com no maximo 3 proximas acoes concretas."',
        "livros_estrategista",
    )
    src = _sub_unico(
        src,
        '"ganchos para visual (texto na tela), audio (primeira frase) e leitura (legenda). 100% organico, sem impulsionar. "',
        '"ganchos para visual (texto na tela), audio (primeira frase) e leitura (legenda). 100% organico, sem impulsionar. "'
        '"LIVROS: conteudo nativo por rede, nao republicar igual; compartilha-se identidade e pertencimento; consistencia diaria testando uma variavel por vez. "',
        "livros_redes",
    )
    src = _sub_unico(
        src,
        '"reflexao original sem copiar o livro. Quem decide e o CEO Dom Oliver; Luke coordena. "',
        '"reflexao original sem copiar o livro. LIVROS: dor concreta nos primeiros segundos; frase que a pessoa manda dizendo isso sou eu; "'
        '"repeticao diaria de ideia simples e ritual/simbolo criam memoria, sem promessa de cura/riqueza. Quem decide e o CEO Dom Oliver; Luke coordena. "',
        "livros_retencao",
    )
    src = _sub_unico(
        src,
        '"Diferencie fato medido de estimativa. Responda em Portugues-BR direto, pratico e conciso "',
        '"LIVROS: curadoria e o produto, poucos itens com criterio > vitrine cheia; recomendacao ligada ao tema/dor do dia; livro como trilha de leitura. "'
        '"Diferencie fato medido de estimativa. Responda em Portugues-BR direto, pratico e conciso "',
        "livros_curador",
    )
    src = _sub_unico(
        src,
        '"estoque acabando ou desconto falso. Separe totalmente de Dom Oliver | Estoicismo. "',
        '"estoque acabando ou desconto falso. LIVROS: valor antes de pedir, confianca e a marca, sem urgencia falsa. Separe totalmente de Dom Oliver | Estoicismo. "',
        "livros_copywriter",
    )
    src = _sub_unico(
        src,
        'kit_yt=v16.20 | mente_aberta=v16.21"',
        'kit_yt=v16.20 | mente_aberta=v16.21 | livros=v16.22"',
        "health_v1622",
    )

    # ---- v16.23: voz do convidado (e do CEO) resiliente ----
    # Causa 29/12 14:08: edge-tts fechou a conexao (1006) nas 2 tentativas e a
    # resposta do audio do convidado caiu pra texto. Agora: 4 tentativas com
    # espera crescente, as 2 ultimas com fala curta (resumo), e fala do
    # convidado limitada a 450 chars. Audio -> audio; texto completo so se longo.
    src = _sub_unico(
        src,
        "    fala = _texto_para_fala(texto)\n",
        "    fala = _texto_para_fala(texto, limite=450 if _eh_convidado(_chat_atual()) else 650)\n",
        "voz_convidado_limite",
    )
    src = _sub_unico(
        src,
        "        ok_tts, info_tts = False, ''\n"
        "        for _tent in range(2):\n"
        "            ok_tts, info_tts = _gerar_tts_edge(fala, mp3, voz='pt-BR-AntonioNeural', pitch='-5Hz', rate='-1%')\n"
        "            if ok_tts:\n"
        "                break\n",
        "        ok_tts, info_tts = False, ''\n"
        "        _falas = [fala, fala, _texto_para_fala(texto, limite=280), _texto_para_fala(texto, limite=280)]\n"
        "        for _tent, _fala_t in enumerate(_falas):\n"
        "            if _tent:\n"
        "                time.sleep(1.5 * _tent)\n"
        "            ok_tts, info_tts = _gerar_tts_edge(_fala_t, mp3, voz='pt-BR-AntonioNeural', pitch='-5Hz', rate='-1%')\n"
        "            if ok_tts:\n"
        "                break\n",
        "voz_tts_resiliente",
    )
    src = _sub_unico(
        src,
        'kit_yt=v16.20 | mente_aberta=v16.21 | livros=v16.22"',
        'kit_yt=v16.20 | mente_aberta=v16.21 | livros=v16.22 | voz_convidado=v16.23 | kits_destino=v16.24 | kits_fb=v16.25 | kits_fb_marcas=v16.26 | kits_ig_marcas=v16.27 | li_sem_propaganda=v16.28 | oferta_teste=v16.29 | simples=v16.30 | oferta_sem_video=v16.31 | tts_oferta=v16.32 | video_oferta=v16.32 | sala_video=v16.33 | imagem_lojas=v16.34 | kits_copiar=v16.35 | sala_linkedin=v16.36 | frase_livro=v16.37 | sala_publica=v16.38 | aurelio=v16.39 | sala_tudo=v16.40"',
        "health_v1623",
    )

    # ---- v16.26: kit Facebook marca os outros perfis do CEO ----
    # CEO 2026-12-29: marcar os outros perfis dele para o post aparecer no
    # feed deles. Bloco pronto p/ copiar (mensagem <code> + botao copy_text)
    # nos kits Facebook de video (estoico/Achados) e de oferta. Sem @ inventado:
    # so os links share que ele mandou; principal por ultimo.
    src = _sub_unico(
        src,
        'def _montar_kit_rede(job, rede, canal="estoico"):',
        '_IG_MARCAR_TXT = "Marcar perfis: @dom.oliver7 @dom.oliver_7"\n\n\n'
        '_FB_MARCAR_TXT = (\n'
        '    "Marcar perfis:\\n"\n'
        '    "https://www.facebook.com/share/1RVXWzAymb/\\n"\n'
        '    "https://www.facebook.com/share/19p4WbmxHF/\\n"\n'
        '    "https://www.facebook.com/share/1AAhvk6Qsq/\\n"\n'
        '    "https://www.facebook.com/share/1FkrAfXsng/"\n'
        ')\n\n\n'
        'def _montar_kit_rede(job, rede, canal="estoico"):',
        "fb_marcar_const",
    )
    _anc = "    linhas.append(linha_cop)\n"
    if src.count(_anc) != 2:
        raise RuntimeError(f"[v16.26 patch] ancora 'fb_marcar_kits' encontrada {src.count(_anc)}x (esperado 2)")
    src = src.replace(
        _anc,
        _anc
        + '    if rede == "fb":\n'
        + '        enviar_mensagem_privada(f"\U0001f3f7\ufe0f <b>Marcar perfis (toque no bloco para copiar):</b>\\n<code>{_esc(_FB_MARCAR_TXT)}</code>\\n<i>Marque/mencione esses perfis na legenda para o post aparecer no feed deles.</i>")\n'
        + '        linhas.append([{"text": "\U0001f4cb Copiar Marcar Perfis", "copy_text": {"text": _FB_MARCAR_TXT}}])\n',
    )
    # ---- v16.27: kit Instagram marca as outras contas do CEO ----
    # Principal @dom_oliver_7; marcar @dom.oliver7 e a maior @dom.oliver_7
    # (estoico Reel e Achados Stories/oferta). Botao abrir = conta logada.
    _anc_ig = '    if rede == "fb":\n        enviar_mensagem_privada(f"\U0001f3f7\ufe0f <b>Marcar perfis'
    if src.count(_anc_ig) != 2:
        raise RuntimeError(f"[v16.27 patch] ancora 'ig_marcar_kits' encontrada {src.count(_anc_ig)}x (esperado 2)")
    src = src.replace(
        _anc_ig,
        '    if rede == "ig":\n'
        + '        enviar_mensagem_privada(f"\U0001f3f7\ufe0f <b>Marcar perfis (toque no bloco para copiar):</b>\\n<code>{_esc(_IG_MARCAR_TXT)}</code>\\n<i>Marque essas contas na legenda/story para aparecer para elas. Postagem na principal @dom_oliver_7.</i>")\n'
        + '        linhas.append([{"text": "\U0001f4cb Copiar Marcar Perfis", "copy_text": {"text": _IG_MARCAR_TXT}}])\n'
        + _anc_ig,
    )
    # ---- v16.28: LinkedIn sem propaganda (so video estoico) ----
    src = _sub_unico(
        src,
        "    pendentes = [r for r in _REDES_ORDEM_PUB if r not in feitas]\n",
        "    _ordem = tuple(r for r in _REDES_ORDEM_PUB if not (prefixo in (\"ach\", \"of\") and r == \"li\"))\n"
        "    pendentes = [r for r in _ordem if r not in feitas]\n",
        "li_sem_propaganda_kits",
    )
    src = _sub_unico(
        src,
        "def _texto_progresso_pub(titulo_item, publicadas, pendentes):\n"
        "    total = len(_REDES_ORDEM_PUB)\n"
        "    feitas = [r for r in _REDES_ORDEM_PUB if r in set(publicadas or [])]\n",
        "def _texto_progresso_pub(titulo_item, publicadas, pendentes, prefixo=\"est\"):\n"
        "    _ordem = tuple(r for r in _REDES_ORDEM_PUB if not (prefixo in (\"ach\", \"of\") and r == \"li\"))\n"
        "    total = len(_ordem)\n"
        "    feitas = [r for r in _ordem if r in set(publicadas or [])]\n",
        "li_sem_propaganda_progresso",
    )
    src = _sub_unico(
        src,
        '_texto_progresso_pub(reg.get("titulo") or "Oferta", pubs, pendentes),',
        '_texto_progresso_pub(reg.get("titulo") or "Oferta", pubs, pendentes, prefixo="of"),',
        "li_sem_propaganda_progresso_of",
    )
    src = _sub_unico(
        src,
        '_texto_progresso_pub(job.get("titulo") or "Vídeo", pubs, pendentes),',
        '_texto_progresso_pub(job.get("titulo") or "Vídeo", pubs, pendentes, prefixo=prefixo),',
        "li_sem_propaganda_progresso_video",
    )
    src = _sub_unico(
        src,
        '    if acao in ("of_kit_yt", "of_kit_ig", "of_kit_fb", "of_kit_tt", "of_kit_li", "of_kit_wa"):\n',
        '    if acao in ("of_kit_yt", "of_kit_ig", "of_kit_fb", "of_kit_tt", "of_kit_wa"):\n',
        "li_sem_propaganda_of_cb",
    )
    src = _sub_unico(
        src,
        '    if acao in ("ach_kit_yt", "ach_kit_ig", "ach_kit_fb", "ach_kit_tt", "ach_kit_wa", "ach_kit_li"):\n',
        '    if acao in ("ach_kit_yt", "ach_kit_ig", "ach_kit_fb", "ach_kit_tt", "ach_kit_wa"):\n',
        "li_sem_propaganda_ach_cb",
    )

    # ---- v16.29: oferta de teste REAL (sem inventar produto/PDF) ----
    # Pedido de oferta no privado do CEO nao cai mais na conversa: aciona a
    # caca real (escolher_melhor_oferta_ciclo) e entrega card + cartao de
    # kits com botoes no privado, sem postar no canal. Se a caca voltar
    # vazia, responde honesto com proximo horario, sem inventar nada.
    _funcs_v29 = (
        "def _eh_pedido_oferta_teste(texto):\n"
        "    _low = str(texto or '').strip().lower()\n"
        "    if _low.startswith(('/oferta_teste', '/oferta', '/propaganda')):\n"
        "        return True\n"
        "    if ('oferta' in _low or 'propaganda' in _low) and any(_p in _low for _p in ('teste', 'gera', 'gerar', 'manda', 'cria', 'criar', 'quero', 'kit', 'agora')):\n"
        "        return True\n"
        "    return False\n"
        "\n"
        "\n"
        "def _executar_oferta_teste():\n"
        "    enviar_mensagem_privada('🔎 <b>Caçando oferta real agora</b> nas lojas (Amazon, Mercado Livre, Magalu, Loja do Mecânico)...')\n"
        "    try:\n"
        "        _oferta = escolher_melhor_oferta_ciclo()\n"
        "    except Exception as _exc:\n"
        "        registrar_ultimo_erro('oferta_teste: ' + _mascarar_segredo(_exc)[:90])\n"
        "        _oferta = None\n"
        "    if not _oferta:\n"
        "        _dt = agora_brt()\n"
        "        _prox = next((_h for _h in HORARIOS_OFERTA if _h > _dt.hour), HORARIOS_OFERTA[0])\n"
        "        enviar_mensagem_privada(f'CEO, a caça voltou vazia agora — não vou inventar produto nem preço. Próxima caça automática: <b>{_prox:02d}:00 BRT</b> (horários {HORARIOS_OFERTA}). Tenta de novo com <code>/oferta_teste</code> daqui a pouco.')\n"
        "        return\n"
        "    _selo = registrar_e_comparar_preco(_oferta['id'], _oferta['preco'])\n"
        "    _txt = gerar_copy_oferta(_oferta, selo_preco=_selo)\n"
        "    _botoes = montar_botoes_oferta(_oferta['link'], _txt, oferta=_oferta)\n"
        "    enviar_telegram_oferta(_chat_atual(), _txt, _oferta.get('imagem', ''), _botoes)\n"
        "    _enviar_cartao_kits_oferta_admin(_oferta, origem='teste')\n"
        "    enviar_mensagem_privada('Destino da propaganda: <b>Stories</b> no Instagram, TikTok e Facebook; YouTube no canal <b>Achados Magnum</b>; <b>sem LinkedIn</b>. Toque numa rede acima pra receber o kit com botões. Não postei nada no canal — é teste no seu privado.')\n"
        "    enviar_mensagem_privada('🎬 Gerando o vídeo da oferta como antes (30–60s)...')\n"
        "    if not executar_short_achados(_oferta, manual=True):\n"
        "        enviar_mensagem_privada('⚠️ Vídeo da oferta falhou agora — card e kits acima valem. Tenta /oferta de novo daqui a pouco.')\n"
        "\n"
        "\n"
    )
    src = _sub_unico(
        src,
        "def processar_comando_admin(texto):\n",
        _funcs_v29 + "def processar_comando_admin(texto):\n",
        "oferta_teste_funcs",
    )
    src = _sub_unico(
        src,
        "def processar_comando_admin(texto):\n    t = (texto or \"\").strip()\n    low = t.lower()\n",
        "def processar_comando_admin(texto):\n    t = (texto or \"\").strip()\n    low = t.lower()\n\n    if _eh_pedido_oferta_teste(t):\n        _executar_oferta_teste()\n        return\n",
        "oferta_teste_intercepta_texto",
    )
    src = _sub_unico(
        src,
        "        _ev = _aviso_demora(_chat_atual())\n        try:\n            resposta = executar_orquestrador(transcricao",
        "        if _eh_admin(_chat_atual()) and _eh_pedido_oferta_teste(transcricao):\n            _executar_oferta_teste()\n            _enviar_voz_privada('Pronto, CEO. Cacei a oferta real e te mandei o card e os kits em texto aqui em cima.', avisar_falha=False)\n            return\n        _ev = _aviso_demora(_chat_atual())\n        try:\n            resposta = executar_orquestrador(transcricao",
        "oferta_teste_intercepta_audio",
    )
    src = _sub_unico(
        src,
        '"• <code>/garimpo [termo]</code>',
        '"\u2022 <code>/oferta_teste</code> \u2014 caca oferta real agora e manda card + kits no privado\\n"\n            "\u2022 <code>/garimpo [termo]</code>',
        "oferta_teste_ajuda",
    )
    src = _sub_unico(
        src,
        '"Instagram e TikTok sao a mesma conta pra estoicismo e Achados: propaganda mora nos Stories das duas e do Facebook (mesmo perfil), feed/Reels quase so estoicismo, TikTok separa por pasta o que vai ao feed, e os kits ja dizem o destino certo; "',
        '"Instagram e TikTok sao a mesma conta pra estoicismo e Achados: propaganda mora nos Stories das duas e do Facebook (mesmo perfil), feed/Reels quase so estoicismo, TikTok separa por pasta o que vai ao feed, e os kits ja dizem o destino certo; LinkedIn sem propaganda; YouTube Achados no canal Achados Magnum; "'
        '"PROIBIDO inventar PDF, produto, preco ou oferta em texto: oferta so vem da caca real das lojas; pedido de oferta do CEO aciona /oferta_teste com kits e botoes, nunca kits inventados em texto; "',
        "oferta_teste_prompt",
    )

    # ---- v16.30: simples, um comando so pra cada coisa ----
    # /oferta (alias ja existente) caca real + kits; /video instrucao curta;
    # /relatorio dados reais agora; /ajuda enxuta; resposta curta por padrao.
    _simples_cmds = (
        "    if low.startswith(('/ajuda', '/start', '/comandos')):\n"
        "        enviar_mensagem_privada(\n"
        "            '🤖 <b>Magnum — simples assim:</b>\\n'\n"
        "            '• <code>/oferta</code> — caça oferta real + kits\\n'\n"
        "            '• <code>/video</code> — como mandar o vídeo do dia\\n'\n"
        "            '• <code>/relatorio</code> — relatório de agora, dados reais\\n'\n"
        "            '• <b>Mandar áudio</b> — eu respondo em voz\\n'\n"
        "            '• <b>Mandar vídeo</b> — eu edito e devolvo pra aprovar\\n'\n"
        "            '<i>Resto: /convidar · /parear2 · /status</i>'\n"
        "        )\n"
        "        return\n"
        "\n"
        "    if low in ('/video', '/vídeo'):\n"
        "        enviar_mensagem_privada('🎬 <b>Vídeo do dia:</b> manda o vídeo aqui mesmo que eu edito e devolvo pra você aprovar. Aprovou, vêm os kits 1-2-3 por rede. Roteiro? <code>/video tema</code>')\n"
        "        return\n"
        "\n"
        "    if low.startswith(('/relatorio', '/relatório')):\n"
        "        enviar_mensagem_privada('<b>Relatório de agora (dados reais)</b>' + chr(10) + '<code>' + _esc(gerar_relatorio_noite()[:3400]) + '</code>')\n"
        "        return\n"
        "\n"
    )
    src = _sub_unico(
        src,
        "    if _eh_pedido_oferta_teste(t):\n        _executar_oferta_teste()\n        return\n",
        _simples_cmds + "    if _eh_pedido_oferta_teste(t):\n        _executar_oferta_teste()\n        return\n",
        "simples_comandos",
    )
    src = _sub_unico(
        src,
        "Se ele pedir opiniao, ai sim opine com honestidade e respeito.",
        "Se ele pedir opiniao, ai sim opine com honestidade e respeito. RESPOSTA CURTA POR PADRAO (diretriz do CEO): no privado, responda em poucas linhas, direto ao ponto, sem textao nem lista longa; so detalhe se ele pedir detalhe, explicacao ou passo a passo. Comandos simples: /oferta caca real + kits, /video instrucao, /relatorio dados reais, /ajuda enxuta.",
        "simples_resposta_curta",
    )
    # ---- v16.31: oferta com video gerado pelo Magnum, sem pedir MP4 ----
    # Oferta = caca real + card + kits + video Achados como antes.
    src = _sub_unico(
        src,
        '"PROIBIDO inventar PDF, produto, preco ou oferta em texto: oferta so vem da caca real das lojas; pedido de oferta do CEO aciona /oferta_teste com kits e botoes, nunca kits inventados em texto; "',
        '"PROIBIDO inventar PDF, produto, preco ou oferta em texto: oferta so vem da caca real das lojas; pedido de oferta do CEO aciona /oferta_teste com kits e botoes, nunca kits inventados em texto; "'
        '"OFERTA VEM COM VIDEO GERADO POR VOCE, como antes: /oferta e /oferta_teste cacam oferta real, entregam card + kits E geram o video Achados (executar_short_achados) sem pedir nada ao CEO; PROIBIDO dizer que nao tem o video, pedir MP4 ou mandar o CEO enviar video em assunto de oferta/propaganda — quem gera o video da oferta e voce; se o CEO falar de oferta, responda oferta com video; VIDEO DO DIA e fluxo separado: so quando ele usar /video ou enviar arquivo, ai sim edita o video dele; nunca misture os dois fluxos; "',
        "oferta_sem_video_prompt",
    )
    src = _sub_unico(
        src,
        "'• <code>/oferta</code> — caça oferta real + kits\\n'",
        "'• <code>/oferta</code> — caça oferta real + vídeo + kits\\n'",
        "oferta_sem_video_ajuda",
    )
    # ---- v16.32: voz do video da oferta resiliente ----
    # Falha real 29/12 15:17: Short Achados tts_erro edge-tts close 1006.
    # Retry ate 4x espera crescente; ultimas com narracao curta. Antonio grave,
    # sem fallback feminino. Se falhar, aviso curto ja existe no fluxo oferta.
    src = _sub_unico(
        src,
        '    ok_tts, info_tts, marcas_tts = _gerar_tts_edge(roteiro["narracao"], caminho_mp3, return_marks=True)\n'
        '    if not ok_tts:\n'
        '        return None, f"tts_erro:{info_tts}"\n',
        '    _narr = str(roteiro.get("narracao") or "")\n'
        '    _curta = _narr[:280].rsplit(". ", 1)[0].strip()\n'
        '    if len(_curta) < 60:\n'
        '        _curta = _narr[:280].strip()\n'
        '    ok_tts, info_tts, marcas_tts = False, "", {"wb": [], "sb": []}\n'
        '    for _tent, _txt in enumerate([_narr, _narr, _curta, _curta]):\n'
        '        if _tent:\n'
        '            time.sleep(1.5 * _tent)\n'
        '        ok_tts, info_tts, marcas_tts = _gerar_tts_edge(_txt, caminho_mp3, voz="pt-BR-AntonioNeural", return_marks=True, pitch="-5Hz", rate="-1%")\n'
        '        if ok_tts:\n'
        '            roteiro["narracao"] = _txt\n'
        '            break\n'
        '    if not ok_tts:\n'
        '        return None, f"tts_erro:{info_tts}"\n',
        "tts_oferta_retry",
    )

    # ---- v16.32b: foto/nome/preco falado no video da oferta ----
    src = _sub_unico(src, 'def formatar_brl(valor):', '\ndef _extenso_ptbr(n):\n    n = int(n)\n    if n == 0:\n        return "zero"\n    u = ["", "um", "dois", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez", "onze", "doze", "treze", "quatorze", "quinze", "dezesseis", "dezessete", "dezoito", "dezenove"]\n    d = ["", "", "vinte", "trinta", "quarenta", "cinquenta", "sessenta", "setenta", "oitenta", "noventa"]\n    c = ["", "cento", "duzentos", "trezentos", "quatrocentos", "quinhentos", "seiscentos", "setecentos", "oitocentos", "novecentos"]\n    def ate999(x):\n        if x == 100:\n            return "cem"\n        partes = []\n        if x >= 100:\n            partes.append(c[x // 100]); x %= 100\n        if x >= 20:\n            partes.append(d[x // 10]); x %= 10\n            if x: partes.append(u[x])\n        elif x:\n            partes.append(u[x])\n        return " e ".join(partes)\n    partes = []\n    milhoes, resto = divmod(n, 1000000)\n    mil, resto = divmod(resto, 1000)\n    if milhoes:\n        partes.append((ate999(milhoes) + (" milhão" if milhoes == 1 else " milhões")))\n    if mil:\n        partes.append("mil" if mil == 1 else ate999(mil) + " mil")\n    if resto:\n        partes.append(ate999(resto))\n    return " e ".join(partes)\n\n\ndef _preco_falado(valor):\n    try:\n        v = float(valor or 0)\n    except Exception:\n        return str(valor)\n    reais = int(v)\n    cent = int(round((v - reais) * 100))\n    if cent == 100:\n        reais += 1; cent = 0\n    txt = _extenso_ptbr(reais) + (" real" if reais == 1 else " reais")\n    if cent:\n        txt += " e " + _extenso_ptbr(cent) + (" centavo" if cent == 1 else " centavos")\n    return txt\n\n\ndef formatar_brl(valor):', 'preco_falado_helpers')
    src = _sub_unico(src, '    if "publicidade" not in s.lower():', '    def _rs_falado(m):\n        try:\n            return _preco_falado(float(m.group(1).replace(".", "").replace(",", ".")))\n        except Exception:\n            return m.group(0)\n    s = re.sub(r"R\\$\\s*(\\d{1,3}(?:\\.\\d{3})*,\\d{2}|\\d+,\\d{2}|\\d+)", _rs_falado, s)\n    if "publicidade" not in s.lower():', 'preco_falado_sanitiza')
    src = _sub_unico(src, '    nome_curto = re.sub(r"\\s+", " ", str(oferta["titulo"])).strip()[:58]', '    nome_curto = re.sub(r"\\s+", " ", str(oferta["titulo"])).strip()\n    if len(nome_curto) > 58:\n        nome_curto = nome_curto[:58].rsplit(" ", 1)[0].rstrip(" ,;:-/")', 'nome_sem_corte')
    src = _sub_unico(src, 'def _baixar_imagem_pillow(url, max_side=680):\n    if not url:\n        return None\n    try:\n        r = requests.get(url, headers=_headers_desktop(), timeout=15)\n        if r.status_code == 200 and len(r.content) > 1000:\n            im = Image.open(io.BytesIO(r.content)).convert("RGB")\n            im = ImageOps.contain(im, (max_side, max_side))\n            return im\n    except Exception:\n        pass\n    return None', 'def _baixar_imagem_pillow(url, max_side=680):\n    u = _extrair_imagem_valida(url)\n    if not u:\n        return None\n    for _tent in range(3):\n        try:\n            if _tent:\n                time.sleep(1.2 * _tent)\n            r = requests.get(u, headers=_headers_desktop(), timeout=20)\n            if r.status_code == 200 and len(r.content) > 1000:\n                im = Image.open(io.BytesIO(r.content)).convert("RGB")\n                if im.width >= 80 and im.height >= 80:\n                    return ImageOps.contain(im, (max_side, max_side))\n        except Exception:\n            pass\n    return None', 'foto_produto_retry')
    src = _sub_unico(src, '    img_prod = _baixar_imagem_pillow(oferta.get("imagem", ""), max_side=600)', '    img_prod = None\n    for _chave_img in ("imagem", "imagem_url", "foto", "thumbnail", "thumb", "image"):\n        if oferta.get(_chave_img):\n            img_prod = _baixar_imagem_pillow(oferta.get(_chave_img), max_side=600)\n            if img_prod is not None:\n                break', 'foto_produto_chaves')
    src = _sub_unico(src, '    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, w_s - 20)[:2]\n    y_t = 266\n    for ln in tit_linhas:\n        draw_f.text((cx_s, y_t), ln, fill=(248, 250, 252), font=f_tit, anchor="mm")\n        y_t += 30', '    tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit, w_s - 20)\n    f_tit_uso, passo_t, y_t = f_tit, 30, 266\n    if len(tit_linhas) > 2:\n        f_tit_uso = _carregar_fonte(23)\n        tit_linhas = _quebrar_linhas(draw_f, oferta["titulo"], f_tit_uso, w_s - 20)\n        passo_t, y_t = 25, 256\n        if len(tit_linhas) > 3:\n            tit_linhas = tit_linhas[:3]\n            tit_linhas[2] = tit_linhas[2].rstrip(" ,;:-/") + "…"\n    for ln in tit_linhas:\n        draw_f.text((cx_s, y_t), ln, fill=(248, 250, 252), font=f_tit_uso, anchor="mm")\n        y_t += passo_t', 'titulo_sem_corte')

    # ---- v16.33: sala Luke <-> Magnum ----
    # Magnum pesquisa e entrega na sala (POST /sala/ultima-oferta);
    # Luke cria o video e devolve pela sala (POST /sala/video-oferta);
    # Magnum envia ao CEO no privado com botoes/kits Achados, sem postar
    # no canal. Mesmo segredo X-Sala-Secret da /sala.
    src = _sub_unico(
        src,
        '        "ts": int(time.time()),',
        '        "preco": oferta.get("preco"),\n'
        '        "imagem": str(oferta.get("imagem") or oferta.get("imagem_url") or ""),\n'
        '        "ts": int(time.time()),',
        "sala_oferta_reg_rico",
    )
    src = _sub_unico(
        src,
        'class MagnumHTTPHandler(BaseHTTPRequestHandler):',
        '# ---- v16.33: sala Luke <-> Magnum (pesquisa / video pronto) ----\ndef _sala_autorizado(handler):\n    segredo = os.environ.get("SALA_SECRET", "")\n    return bool(segredo) and handler.headers.get("X-Sala-Secret", "") == segredo\n\n\ndef _sala_ler_json(handler):\n    try:\n        n = int(handler.headers.get("Content-Length") or "0")\n    except Exception:\n        n = 0\n    if n <= 0 or n > 65536:\n        return {}\n    try:\n        corpo = json.loads(handler.rfile.read(n).decode("utf-8") or "{}")\n        return corpo if isinstance(corpo, dict) else {}\n    except Exception:\n        return {}\n\n\ndef _sala_responder(handler, code, obj):\n    handler._enviar(code, "application/json; charset=utf-8",\n                    json.dumps(obj, ensure_ascii=False).encode("utf-8"))\n\n\ndef _sala_oferta_publica(reg):\n    if not isinstance(reg, dict) or not reg:\n        return None\n    return {\n        "id": str(reg.get("id") or ""),\n        "produto": str(reg.get("titulo") or reg.get("produto") or ""),\n        "titulo": str(reg.get("titulo") or reg.get("produto") or ""),\n        "preco": reg.get("preco"),\n        "preco_fmt": str(reg.get("preco_fmt") or ""),\n        "loja": str(reg.get("loja") or ""),\n        "desconto_pct": int(reg.get("desconto_pct", 0) or 0),\n        "link": str(reg.get("link") or reg.get("link_afiliado") or ""),\n        "imagem": str(reg.get("imagem") or reg.get("imagem_url") or ""),\n        "ts": int(reg.get("ts", 0) or 0),\n    }\n\n\ndef _sala_ultima_oferta(corpo):\n    # Luke consulta a ultima oferta pesquisada; {"cacar": true} caca uma nova.\n    if corpo.get("cacar"):\n        try:\n            nova = escolher_melhor_oferta_ciclo()\n        except Exception as exc:\n            registrar_ultimo_erro("sala_ultima_oferta caca: " + _mascarar_segredo(exc)[:90])\n            nova = None\n        if nova:\n            _registrar_oferta_kit(nova)\n            pub = _sala_oferta_publica(nova)\n            if not pub.get("preco_fmt") and nova.get("preco"):\n                try:\n                    pub["preco_fmt"] = formatar_brl(nova["preco"])\n                except Exception:\n                    pass\n            pub["ts"] = int(time.time())\n            return 200, {"ok": True, "origem": "caca_agora", "oferta": pub}\n        return 200, {"ok": False, "origem": "caca_agora", "oferta": None,\n                     "erro": "caca_vazia_sem_inventar"}\n    cache = _ler_json(ARQ_OFERTAS_KITS, {})\n    regs = [r for r in (cache.values() if isinstance(cache, dict) else [])\n            if isinstance(r, dict) and (r.get("titulo") or r.get("link"))]\n    if not regs:\n        return 200, {"ok": False, "oferta": None, "erro": "sem_oferta_registrada"}\n    regs.sort(key=lambda r: int(r.get("ts", 0) or 0))\n    return 200, {"ok": True, "origem": "ultima_pesquisada",\n                 "oferta": _sala_oferta_publica(regs[-1])}\n\n\ndef _sala_video_oferta(corpo):\n    # Luke entrega video pronto (URL publica temporaria); Magnum envia ao CEO\n    # no privado com botoes/kits Achados. NUNCA posta no canal.\n    video_url = str(corpo.get("video_url") or corpo.get("url") or "").strip()\n    titulo = str(corpo.get("produto") or corpo.get("titulo") or "Oferta Achados Magnum").strip()[:180]\n    link = str(corpo.get("link") or corpo.get("link_afiliado") or "").strip()\n    legenda = str(corpo.get("legenda") or "").strip()[:1500]\n    loja = str(corpo.get("loja") or "Loja oficial").strip()[:60]\n    preco = corpo.get("preco")\n    preco_fmt = str(corpo.get("preco_fmt") or "").strip()\n    if not preco_fmt and preco:\n        try:\n            preco_fmt = formatar_brl(preco)\n        except Exception:\n            preco_fmt = str(preco)\n    try:\n        desconto = int(corpo.get("desconto_pct", 0) or 0)\n    except Exception:\n        desconto = 0\n    if not video_url.lower().startswith("https://"):\n        return 400, {"ok": False, "erro": "video_url_https_obrigatoria"}\n    if not link.lower().startswith(("https://", "http://")):\n        return 400, {"ok": False, "erro": "link_oferta_obrigatorio"}\n    job_id = "ach" + str(int(time.time()))\n    caminho = "/tmp/luke_oferta_" + job_id + ".mp4"\n    try:\n        total = 0\n        with requests.get(video_url, stream=True, timeout=90,\n                          headers={"User-Agent": "Magnum-Sala/16.33"}) as r:\n            if r.status_code != 200:\n                return 502, {"ok": False, "erro": "download_http_" + str(r.status_code)}\n            with open(caminho, "wb") as f:\n                for chunk in r.iter_content(chunk_size=262144):\n                    if not chunk:\n                        continue\n                    total += len(chunk)\n                    if total > 49 * 1024 * 1024:\n                        f.close()\n                        _remover_arquivo_silêncioso(caminho)\n                        return 413, {"ok": False, "erro": "video_maior_que_49mb"}\n                    f.write(chunk)\n        if total < 10000:\n            _remover_arquivo_silêncioso(caminho)\n            return 400, {"ok": False, "erro": "video_muito_pequeno"}\n        with open(caminho, "rb") as f:\n            cab = f.read(16)\n        if len(cab) < 8 or cab[4:8] != b"ftyp":\n            _remover_arquivo_silêncioso(caminho)\n            return 400, {"ok": False, "erro": "arquivo_nao_e_mp4"}\n    except Exception as exc:\n        _remover_arquivo_silêncioso(caminho)\n        registrar_ultimo_erro("sala_video download: " + _mascarar_segredo(exc)[:90])\n        return 502, {"ok": False, "erro": "download_falhou"}\n    oferta = {"id": job_id, "titulo": titulo, "loja": loja, "preco": preco,\n              "preco_fmt": preco_fmt, "desconto_pct": desconto, "link": link,\n              "imagem": str(corpo.get("imagem") or "")}\n    desc = legenda or ("Achado selecionado na " + loja +\n                       ((" (" + str(desconto) + "% OFF)") if desconto >= 5 else "") +\n                       ". Confira disponibilidade e frete para o seu CEP. #publicidade")\n    jobs = _limpar_jobs_expirados(_ler_json(ARQ_ESTOICO_JOBS, {}))\n    jobs[job_id] = {"canal": "achados", "path": caminho, "preview_path": "",\n                    "titulo": titulo[:90], "descricao_ia": desc,\n                    "hashtags": ["publicidade", "achadosmagnum", "ofertas", "shorts"],\n                    "oferta": oferta, "aprovado": False, "ts": time.time(),\n                    "publicados": {}, "origem": "luke_sala"}\n    _salvar_json(ARQ_ESTOICO_JOBS, jobs)\n    _registrar_oferta_kit(oferta)\n    info = " · ".join([p for p in [preco_fmt, loja] if p])\n    cap = ("🎬 <b>Vídeo da oferta pronto — feito pelo Luke</b>\\n"\n           "📦 " + _esc(titulo[:90]) + "\\n"\n           + (("💰 <b>" + _esc(info) + "</b>\\n") if info else "")\n           + "Destino: <b>Stories</b> Instagram/TikTok/Facebook · YouTube <b>Achados Magnum</b> · sem LinkedIn.\\n"\n           "<i>Assista/baixe · Aprovou, vêm os kits 1-2-3 por rede. Não postei no canal.</i>")\n    bts = montar_botoes_achados_revisao(job_id)\n    res = enviar_video_telegram(str(ADMIN_CHAT_ID), caminho, caption=cap, reply_markup=bts)\n    if not res.get("ok"):\n        enviar_mensagem_privada(cap, reply_markup=bts, chat_id=str(ADMIN_CHAT_ID))\n    _enviar_cartao_kits_oferta_admin(oferta, origem="luke_sala")\n    with STATE_LOCK:\n        ESTADO["ultimo_short"] = agora_brt().strftime("%d/%m %H:%M") + " (luke_sala)"\n    return 200, {"ok": True, "job_id": job_id, "enviado_ceo": bool(res.get("ok")),\n                 "destino": "privado_ceo_kits_achados_sem_linkedin"}\n\n\n' + 'class MagnumHTTPHandler(BaseHTTPRequestHandler):',
        "sala_video_funcoes",
    )
    src = _sub_unico(
        src,
        '        if parsed.path.lower() == "/sala":',
        '        if parsed.path.lower() in ("/sala/video-oferta", "/sala/ultima-oferta"):\n'
        '            if not _sala_autorizado(self):\n'
        '                self._enviar(403, "text/plain; charset=utf-8", b"Acesso negado")\n'
        '                return\n'
        '            _corpo_sala = _sala_ler_json(self)\n'
        '            if parsed.path.lower() == "/sala/video-oferta":\n'
        '                _code_s, _obj_s = _sala_video_oferta(_corpo_sala)\n'
        '            else:\n'
        '                _code_s, _obj_s = _sala_ultima_oferta(_corpo_sala)\n'
        '            _sala_responder(self, _code_s, _obj_s)\n'
        '            return\n'
        '        if parsed.path.lower() == "/sala":',
        "sala_video_rotas",
    )

    # ---- v16.34: imagem de TODAS as lojas ----
    # Amazon/ML/Shopee/Loja do Mecanico (+Magalu): oferta so sai com foto.
    # Feed sem foto -> og:image/meta/JSON-LD/foto na pagina do produto.
    # Sem imagem mesmo assim: pula e caca outra. Nunca "Sem imagem".
    src = _sub_unico(
        src,
        '# SCRAPERS DAS LOJAS (PARSERS ROBUSTOS + FALLBACK JSON-LD)',
        '# ---- v16.34: imagem do produto em TODAS as lojas ----\n# Oferta so sai com foto: feed -> pagina do produto (og:image/meta/JSON-LD/\n# foto principal). Sem imagem: pula a oferta e caca outra. Nunca "Sem imagem".\ndef _imagem_de_valor(valor):\n    if isinstance(valor, list):\n        for v in valor:\n            img = _imagem_de_valor(v)\n            if img:\n                return img\n        return ""\n    if isinstance(valor, dict):\n        for chave in ("url", "contentUrl", "src", "image", "thumbnailUrl"):\n            img = _imagem_de_valor(valor.get(chave))\n            if img:\n                return img\n        return ""\n    img = _extrair_imagem_valida(str(valor or ""))\n    if img and any(b in img.lower() for b in ("logo", "favicon", "icon-", "/icons/")):\n        return ""\n    return img\n\n\ndef _img_de_elemento(el):\n    if el is None:\n        return ""\n    for attr in ("data-old-hires", "data-src", "data-lazy-src", "data-original", "src"):\n        img = _imagem_de_valor(el.get(attr) or "")\n        if img:\n            return img\n    dinamica = el.get("data-a-dynamic-image") or ""\n    if dinamica:\n        try:\n            chaves = list(json.loads(dinamica).keys())\n            if chaves:\n                return _imagem_de_valor(chaves[-1])\n        except Exception:\n            pass\n    for attr in ("srcset", "data-srcset"):\n        bruto = el.get(attr) or ""\n        candidatos = []\n        for parte in bruto.split(","):\n            pedacos = parte.strip().split()\n            if pedacos:\n                candidatos.append(pedacos[0])\n        for cand in reversed(candidatos):\n            img = _imagem_de_valor(cand)\n            if img:\n                return img\n    return ""\n\n\ndef _buscar_imagem_pagina_produto(link, loja_nome=""):\n    url = str(link or "").strip()\n    if not url.lower().startswith(("https://", "http://")):\n        return ""\n    slug = {"amazon": "amazon", "mercado livre": "mercadolivre", "magalu": "magalu",\n            "loja do mecânico": "mecanico", "loja do mecanico": "mecanico",\n            "shopee": "shopee"}.get(str(loja_nome or "").strip().lower(), "")\n    if not slug:\n        host = urllib.parse.urlparse(url).netloc.lower()\n        slug = ("amazon" if "amazon." in host else\n                "mercadolivre" if "mercadolivre" in host or "meli.la" in host else\n                "magalu" if "magalu" in host or "magazine" in host else\n                "mecanico" if "lojadomecanico" in host else\n                "shopee" if "shopee" in host else "")\n    try:\n        html_txt, _via = baixar_html_inteligente(url, loja=slug, permitir_browser_js=False)\n    except Exception:\n        html_txt = None\n    if not html_txt:\n        return ""\n    try:\n        soup = BeautifulSoup(html_txt, "html.parser")\n    except Exception:\n        return ""\n    for seletor, attr in (\n        (\'meta[property="og:image:secure_url"]\', "content"),\n        (\'meta[property="og:image"]\', "content"),\n        (\'meta[name="twitter:image"]\', "content"),\n        (\'meta[itemprop="image"]\', "content"),\n        (\'link[rel="image_src"]\', "href"),\n    ):\n        el = soup.select_one(seletor)\n        img = _imagem_de_valor(el.get(attr) if el else "")\n        if img:\n            return urllib.parse.urljoin(url, img)\n    for sc in soup.select(\'script[type="application/ld+json"]\'):\n        if not sc.string:\n            continue\n        try:\n            dados = json.loads(sc.string)\n        except Exception:\n            continue\n        pilha = [dados]\n        while pilha:\n            atual = pilha.pop()\n            if isinstance(atual, list):\n                pilha.extend(atual)\n            elif isinstance(atual, dict):\n                if atual.get("image"):\n                    img = _imagem_de_valor(atual.get("image"))\n                    if img:\n                        return urllib.parse.urljoin(url, img)\n                pilha.extend(v for v in atual.values() if isinstance(v, (dict, list)))\n    for seletor in ("img#landingImage", "img[data-a-dynamic-image]",\n                    \'img[class*="ui-pdp-image"]\', \'img[data-testid="image"]\',\n                    "img.product-image", "img.main-image", "img"):\n        for el in soup.select(seletor)[:12]:\n            img = _img_de_elemento(el)\n            if img:\n                return urllib.parse.urljoin(url, img)\n    return ""\n\n\ndef _garantir_imagem_oferta(item):\n    if not isinstance(item, dict):\n        return False\n    for chave in ("imagem", "imagem_url", "foto", "thumbnail", "thumb", "image"):\n        img = _imagem_de_valor(item.get(chave))\n        if img:\n            item["imagem"] = img\n            return True\n    img = _buscar_imagem_pagina_produto(item.get("link") or item.get("link_afiliado"),\n                                        item.get("loja") or "")\n    if img:\n        item["imagem"] = img\n        return True\n    item["imagem"] = ""\n    return False\n\n\ndef _filtrar_com_imagem(elegiveis, max_buscas_pagina=8):\n    # Mantem ordem/score; busca foto na pagina so dos primeiros sem imagem.\n    com_foto, buscas = [], 0\n    for item in elegiveis:\n        if _imagem_de_valor(item.get("imagem")):\n            item["imagem"] = _imagem_de_valor(item.get("imagem"))\n            com_foto.append(item)\n        elif buscas < max_buscas_pagina:\n            buscas += 1\n            if _garantir_imagem_oferta(item):\n                com_foto.append(item)\n        if len(com_foto) >= 12:\n            break\n    return com_foto\n\n\n' + '# SCRAPERS DAS LOJAS (PARSERS ROBUSTOS + FALLBACK JSON-LD)',
        "imagem_lojas_helpers",
    )
    src = src.replace(
        'img = img_el.get("src", "") if img_el else ""',
        'img = _img_de_elemento(img_el)',
    )
    src = src.replace(
        'img = (img_el.get("data-src") or img_el.get("src") or "") if img_el else ""',
        'img = _img_de_elemento(img_el)',
    )
    src = _sub_unico(
        src,
        '                            img = str(atual.get("image") or "")',
        '                            img = _imagem_de_valor(atual.get("image") or atual.get("images") or atual.get("thumbnail") or "")',
        "imagem_magalu_json",
    )
    src = _sub_unico(
        src,
        '    elegiveis.sort(key=lambda x: x["score"], reverse=True)\n    return elegiveis, diagnostico, len(brutos), menor_visto',
        '    elegiveis.sort(key=lambda x: x["score"], reverse=True)\n'
        '    elegiveis = _filtrar_com_imagem(elegiveis)\n'
        '    return elegiveis, diagnostico, len(brutos), menor_visto',
        "imagem_filtro_garimpo",
    )
    src = _sub_unico(
        src,
        '    for termo in termos[:2]:',
        '    for termo in termos[:4]:',
        "imagem_caca_outra",
    )
    # ---- v16.35: kits enxutos, so botoes de copiar ----
    # Sem textao/dicas antes. Cada kit: baixar, copiar titulo/legenda,
    # copiar marcacoes, copiar 1o comentario (sempre, curto <=250),
    # abrir rede no destino certo, ja publiquei. Estoico, oferta e sala.
    _kit35_helper = (
        "def _comentario_botao(completo, link='', pergunta=''):\n"
        "    s = _limpar_contas_isoladas_texto(completo or '')\n"
        "    if s and len(s) <= 250:\n"
        "        return s\n"
        "    link = str(link or '').strip()\n"
        "    if not link:\n"
        "        m = re.search(r'https?://\\S+', s)\n"
        "        link = m.group(0) if m else ''\n"
        "    cab = _limpar_contas_isoladas_texto(pergunta or '')[:90].strip()\n"
        "    if not cab:\n"
        "        cab = 'Qual parte mais bateu em voce hoje?' if not link else 'Link da oferta:'\n"
        "    partes = [cab]\n"
        "    if link:\n"
        "        partes.append(link)\n"
        "    partes.append('Telegram: t.me/achadosmagnum')\n"
        "    if link:\n"
        "        partes.append('#publicidade')\n"
        "    curto = chr(10).join(partes)\n"
        "    if len(curto) > 250 and link:\n"
        "        curto = link[:250]\n"
        "    return curto[:250]\n\n\n"
    )
    src = _sub_unico(src, "def _montar_kit_rede(job, rede, canal=\"estoico\"):", _kit35_helper + "def _montar_kit_rede(job, rede, canal=\"estoico\"):", "kits35_helper")
    src = _sub_unico(
        src,
        '        com_ach_copy = com_ach_raw if len(com_ach_raw) <= 250 else ""',
        '        com_ach_copy = _comentario_botao(com_ach_raw, link=link_of)',
        "kits35_comentario_oferta",
    )
    src = _sub_unico(
        src,
        '    # Nao corta URL de WhatsApp/redes: vazio no botao -> usuario toca no bloco <code> inteiro\n    return "", full',
        '    return _comentario_botao(full, pergunta=pergunta), full',
        "kits35_comentario_estoico",
    )
    _kit35_fn = (
        "def _enviar_kit_1toque(job_id, job, rede, canal='estoico'):\n"
        "    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)\n"
        "    url_app = _url_postar_rede(rede, canal) or url_app\n"
        "    titulo_leg = kit.get('titulo') or kit.get('texto') or nome_rede\n"
        "    marcacoes = _IG_MARCAR_TXT if rede == 'ig' else (_FB_MARCAR_TXT if rede == 'fb' else (kit.get('copy_val') or ''))\n"
        "    comentario = _comentario_botao(kit.get('comentario_unificado_copy') or kit.get('comentario_unificado') or kit.get('comentario') or '', link=kit.get('link_afiliado') or '')\n"
        "    linhas = []\n"
        "    dl_url = _url_download_estoico(job_id)\n"
        "    if dl_url:\n"
        "        linhas.append([{'text': '⬇️ Baixar vídeo', 'url': dl_url}])\n"
        "    linhas.append([{'text': '📋 Copiar título/legenda', 'copy_text': {'text': _copy_seguro(titulo_leg)}}])\n"
        "    linhas.append([{'text': '📋 Copiar marcações', 'copy_text': {'text': _copy_seguro(marcacoes)}}])\n"
        "    linhas.append([{'text': '📋 Copiar 1º comentário', 'copy_text': {'text': comentario}}])\n"
        "    linhas.append([{'text': _rotulo_abrir_postar(rede, canal, nome_rede), 'url': url_app}])\n"
        "    pref_done = 'ach' if canal == 'achados' else 'est'\n"
        "    linhas.append([{'text': '✅ Já publiquei', 'callback_data': f'{pref_done}_done_{rede}:{job_id}'}])\n"
        "    voltar_cb = f'ach_apr:{job_id}' if canal == 'achados' else f'est_apr:{job_id}'\n"
        "    linhas.append([{'text': '↩️ Voltar', 'callback_data': voltar_cb}])\n"
        "    enviar_mensagem_privada(f'✅ <b>Kit — {_esc(nome_rede)}</b>', reply_markup={'inline_keyboard': linhas})\n"
    )
    _ini = src.index("def _enviar_kit_1toque(job_id, job, rede, canal=")
    _fim = src.index("\n\n\n_REDES_ORDEM_PUB", _ini)
    src = src[:_ini] + _kit35_fn + src[_fim:]
    _kit35_of = (
        "def _enviar_kit_oferta_1toque(oid, oferta, rede):\n"
        "    preco_fmt = str(oferta.get('preco_fmt') or '').strip()\n"
        "    loja = str(oferta.get('loja') or 'Loja oficial').strip()\n"
        "    desc_pct = int(oferta.get('desconto_pct', 0) or 0)\n"
        "    bloco_desc = f' ({desc_pct}% OFF)' if desc_pct >= 5 else ''\n"
        "    fake_job = {'titulo': oferta.get('titulo') or 'Oferta Achados Magnum', 'descricao_ia': f'Achado selecionado na {loja}{bloco_desc}. Confira disponibilidade e frete para o seu CEP.', 'hashtags': ['publicidade', 'achadosmagnum', 'ofertas', 'promocao'], 'oferta': {'link': oferta.get('link') or '', 'preco_fmt': preco_fmt, 'loja': loja, 'desconto_pct': desc_pct}}\n"
        "    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal='achados')\n"
        "    url_app = _url_postar_rede(rede, 'achados') or url_app\n"
        "    titulo_leg = kit.get('titulo') or kit.get('texto') or nome_rede\n"
        "    marcacoes = _IG_MARCAR_TXT if rede == 'ig' else (_FB_MARCAR_TXT if rede == 'fb' else (kit.get('copy_val') or ''))\n"
        "    comentario = _comentario_botao(kit.get('comentario_unificado_copy') or kit.get('comentario_unificado') or '', link=kit.get('link_afiliado') or oferta.get('link') or '')\n"
        "    linhas = [[{'text': '📋 Copiar título/legenda', 'copy_text': {'text': _copy_seguro(titulo_leg)}}], [{'text': '📋 Copiar marcações', 'copy_text': {'text': _copy_seguro(marcacoes)}}], [{'text': '📋 Copiar 1º comentário', 'copy_text': {'text': comentario}}], [{'text': _rotulo_abrir_postar(rede, 'achados', nome_rede), 'url': url_app}], [{'text': '✅ Já publiquei', 'callback_data': f'of_done_{rede}:{oid}'}], [{'text': '↩️ Voltar', 'callback_data': f'of_menu:{oid}'}]]\n"
        "    enviar_mensagem_privada(f'✅ <b>Kit — {_esc(nome_rede)}</b>', reply_markup={'inline_keyboard': linhas})\n"
    )
    _ini2 = src.index("def _enviar_kit_oferta_1toque(oid, oferta, rede):")
    _fim2 = src.index("\n\n\ndef montar_botoes_estoico_revisao", _ini2)
    src = src[:_ini2] + _kit35_of + src[_fim2:]
    src = src.replace(
        "Toque na rede desejada para receber o texto pronto no formato certo (+ #publicidade e 1º comentário):",
        "Toque na rede:",
    )

    # ---- v16.36: sala aceita tipo estoicismo/oferta ----
    # Estoicismo vindo pela sala: job estoico, kits completos COM LinkedIn.
    # Oferta: fluxo Achados atual, sem LinkedIn. Default oferta (compat).
    src = _sub_unico(
        src,
        '    video_url = str(corpo.get("video_url") or corpo.get("url") or "").strip()\n'
        '    titulo = str(corpo.get("produto") or corpo.get("titulo") or "Oferta Achados Magnum").strip()[:180]\n',
        '    tipo_sala = str(corpo.get("tipo") or "oferta").strip().lower()\n'
        '    if tipo_sala not in ("estoicismo", "oferta"):\n'
        '        return 400, {"ok": False, "erro": "tipo_invalido_use_estoicismo_ou_oferta"}\n'
        '    eh_estoico = tipo_sala == "estoicismo"\n'
        '    video_url = str(corpo.get("video_url") or corpo.get("url") or "").strip()\n'
        '    titulo = str(corpo.get("produto") or corpo.get("titulo") or ("Reflexão Estoica — Dom Oliver" if eh_estoico else "Oferta Achados Magnum")).strip()[:180]\n',
        "sala36_tipo",
    )
    src = _sub_unico(
        src,
        '    job_id = "ach" + str(int(time.time()))\n'
        '    caminho = "/tmp/luke_oferta_" + job_id + ".mp4"\n',
        '    job_id = ("est" if eh_estoico else "ach") + str(int(time.time()))\n'
        '    caminho = "/tmp/luke_" + tipo_sala + "_" + job_id + ".mp4"\n',
        "sala36_jobid",
    )
    src = _sub_unico(
        src,
        '                          headers={"User-Agent": "Magnum-Sala/16.33"}) as r:\n',
        '                          headers={"User-Agent": "Magnum-Sala/16.36"}) as r:\n',
        "sala36_ua",
    )
    src = _sub_unico(
        src,
        '    desc = legenda or ("Achado selecionado na " + loja +\n'
        '                       ((" (" + str(desconto) + "% OFF)") if desconto >= 5 else "") +\n'
        '                       ". Confira disponibilidade e frete para o seu CEP. #publicidade")\n'
        '    jobs = _limpar_jobs_expirados(_ler_json(ARQ_ESTOICO_JOBS, {}))\n'
        '    jobs[job_id] = {"canal": "achados", "path": caminho, "preview_path": "",\n'
        '                    "titulo": titulo[:90], "descricao_ia": desc,\n'
        '                    "hashtags": ["publicidade", "achadosmagnum", "ofertas", "shorts"],\n'
        '                    "oferta": oferta, "aprovado": False, "ts": time.time(),\n'
        '                    "publicados": {}, "origem": "luke_sala"}\n'
        '    _salvar_json(ARQ_ESTOICO_JOBS, jobs)\n'
        '    _registrar_oferta_kit(oferta)\n'
        '    info = " · ".join([p for p in [preco_fmt, loja] if p])\n'
        '    cap = ("🎬 <b>Vídeo da oferta pronto — feito pelo Luke</b>\\n"\n'
        '           "📦 " + _esc(titulo[:90]) + "\\n"\n'
        '           + (("💰 <b>" + _esc(info) + "</b>\\n") if info else "")\n'
        '           + "Destino: <b>Stories</b> Instagram/TikTok/Facebook · YouTube <b>Achados Magnum</b> · sem LinkedIn.\\n"\n'
        '           "<i>Assista/baixe · Aprovou, vêm os kits 1-2-3 por rede. Não postei no canal.</i>")\n'
        '    bts = montar_botoes_achados_revisao(job_id)\n'
        '    res = enviar_video_telegram(str(ADMIN_CHAT_ID), caminho, caption=cap, reply_markup=bts)\n'
        '    if not res.get("ok"):\n'
        '        enviar_mensagem_privada(cap, reply_markup=bts, chat_id=str(ADMIN_CHAT_ID))\n'
        '    _enviar_cartao_kits_oferta_admin(oferta, origem="luke_sala")\n',
        '    if eh_estoico:\n'
        '        desc = legenda or "Reflexão estoica do dia. A reflexão de amanhã continua essa, e o guia de livros está nos canais, Telegram ou WhatsApp, link na bio."\n'
        '    else:\n'
        '        desc = legenda or ("Achado selecionado na " + loja +\n'
        '                           ((" (" + str(desconto) + "% OFF)") if desconto >= 5 else "") +\n'
        '                           ". Confira disponibilidade e frete para o seu CEP. #publicidade")\n'
        '    jobs = _limpar_jobs_expirados(_ler_json(ARQ_ESTOICO_JOBS, {}))\n'
        '    jobs[job_id] = {"canal": "estoico" if eh_estoico else "achados", "path": caminho, "preview_path": "",\n'
        '                    "titulo": titulo[:90], "descricao_ia": desc, "caption": desc,\n'
        '                    "hashtags": (["estoicismo", "filosofia", "disciplina", "shorts"] if eh_estoico else ["publicidade", "achadosmagnum", "ofertas", "shorts"]),\n'
        '                    "oferta": oferta, "aprovado": False, "ts": time.time(),\n'
        '                    "publicados": {}, "publicadas": [], "origem": "luke_sala", "tipo": tipo_sala}\n'
        '    _salvar_json(ARQ_ESTOICO_JOBS, jobs)\n'
        '    if not eh_estoico:\n'
        '        _registrar_oferta_kit(oferta)\n'
        '    info = " · ".join([p for p in [preco_fmt, loja] if p]) if not eh_estoico else ""\n'
        '    if eh_estoico:\n'
        '        cap = ("🎬 <b>Vídeo de estoicismo pronto — feito pelo Luke</b>\\n"\n'
        '               "🏛️ " + _esc(titulo[:90]) + "\\n"\n'
        '               "Destino: kits completos por rede, <b>incluindo LinkedIn</b>.\\n"\n'
        '               "<i>Assista/baixe · Aprovou, vêm os kits por rede. Não postei no canal.</i>")\n'
        '        bts = montar_botoes_estoico_revisao(job_id)\n'
        '    else:\n'
        '        cap = ("🎬 <b>Vídeo da oferta pronto — feito pelo Luke</b>\\n"\n'
        '               "📦 " + _esc(titulo[:90]) + "\\n"\n'
        '               + (("💰 <b>" + _esc(info) + "</b>\\n") if info else "")\n'
        '               + "Destino: <b>Stories</b> Instagram/TikTok/Facebook · YouTube <b>Achados Magnum</b> · sem LinkedIn.\\n"\n'
        '               "<i>Assista/baixe · Aprovou, vêm os kits 1-2-3 por rede. Não postei no canal.</i>")\n'
        '        bts = montar_botoes_achados_revisao(job_id)\n'
        '    res = enviar_video_telegram(str(ADMIN_CHAT_ID), caminho, caption=cap, reply_markup=bts)\n'
        '    if not res.get("ok"):\n'
        '        enviar_mensagem_privada(cap, reply_markup=bts, chat_id=str(ADMIN_CHAT_ID))\n'
        '    if not eh_estoico:\n'
        '        _enviar_cartao_kits_oferta_admin(oferta, origem="luke_sala")\n',
        "sala36_fluxo",
    )
    src = _sub_unico(
        src,
        '    return 200, {"ok": True, "job_id": job_id, "enviado_ceo": bool(res.get("ok")),\n'
        '                 "destino": "privado_ceo_kits_achados_sem_linkedin"}\n',
        '    return 200, {"ok": True, "job_id": job_id, "tipo": tipo_sala, "enviado_ceo": bool(res.get("ok")),\n'
        '                 "destino": "privado_ceo_kits_estoicismo_com_linkedin" if eh_estoico else "privado_ceo_kits_achados_sem_linkedin"}\n',
        "sala36_retorno",
    )


    # ---- v16.37: frase 08h + 1 livro/dia 19h no canal Achados ----
    # Horarios existentes intactos (ofertas 7/12/16/20, comunidade 7/16,
    # enquete 12, diario/relatorio 20). Novos: 08h frase curta original
    # ligada ao tema do dia; 19h livro de estoicismo na ordem de leitura,
    # foto da capa + nome + por que ler + link afiliado real da Amazon.
    # Sem link/capa real: nao inventa, avisa o CEO no privado.
    _codigo37 = (
        "\n# ---- v16.37 frase 8h + livro 19h ----\n"
        "HORA_FRASE = 8\n"
        "HORA_LIVRO = 19\n"
        "_TEMAS_FRASE37 = [\n"
        "    ('autocontrole', 'Quem manda na própria reação não entrega o dia na mão de ninguém.'),\n"
        "    ('ansiedade', 'A mente sofre mais com o cenário que inventa do que com o fato que enfrenta.'),\n"
        "    ('foco', 'Atenção dividida vira vida dividida: escolha uma coisa e termine.'),\n"
        "    ('raiva', 'Responder no calor e deixar a raiva assinar por você.'),\n"
        "    ('disciplina', 'Motivação começa; o que sustenta é o combinado que voce cumpre sem vontade.'),\n"
        "    ('tempo', 'O dia não fica curto: ele fica cheio do que não importa.'),\n"
        "    ('gratidão', 'Reclamar do que falta cega para o que já sustenta você.'),\n"
        "    ('morte e presença', 'Lembrar que o tempo acaba devolve valor a quem está do seu lado agora.'),\n"
        "    ('comparação', 'Medir sua vida pela vitrine dos outros é perder duas vezes.'),\n"
        "    ('preguiça', 'Adiar o simples de hoje cobra juros amanhã.'),\n"
        "    ('aceitação', 'Gastar forca no que não depende de você rouba força do que depende.'),\n"
        "    ('caráter', 'Caráter é o que você faz quando ninguém vai aplaudir.'),\n"
        "]\n"
        "_LIVROS_GUIA37 = [\n"
        "    {'titulo': 'Diário Estoico', 'autor': 'Ryan Holiday e Stephen Hanselman', 'busca': 'Diário Estoico Ryan Holiday livro', 'porque': 'Um texto curto por dia para começar a prática sem se perder: é a porta de entrada da serie.'},\n"
        "    {'titulo': 'Meditações', 'autor': 'Marco Aurélio', 'busca': 'Meditações Marco Aurélio livro', 'porque': 'O diário de um imperador se cobrando em silêncio: autocontrole na fonte.'},\n"
        "    {'titulo': 'Sobre a Brevidade da Vida', 'autor': 'Sêneca', 'busca': 'Sobre a Brevidade da Vida Sêneca livro', 'porque': 'Curto e direto sobre tempo: o livro para parar de adiar a própria vida.'},\n"
        "    {'titulo': 'Manual de Epicteto (Enchiridion)', 'autor': 'Epicteto', 'busca': 'Manual Epicteto Enchiridion livro', 'porque': 'O mapa do que depende de você e do que não depende, em poucas páginas.'},\n"
        "    {'titulo': 'Cartas a Lucilio', 'autor': 'Sêneca', 'busca': 'Cartas a Lucilio Sêneca livro', 'porque': 'Conselhos práticos de vida, carta a carta, sem teoria vazia.'},\n"
        "    {'titulo': 'Discursos de Epicteto', 'autor': 'Epicteto', 'busca': 'Discursos Epicteto livro', 'porque': 'Aprofunda o Manual: liberdade interior treinada no dia a dia.'},\n"
        "    {'titulo': 'O Obstáculo é o Caminho', 'autor': 'Ryan Holiday', 'busca': 'O Obstáculo é o Caminho Ryan Holiday livro', 'porque': 'Transforma problema em matéria-prima, com exemplos que grudam.'},\n"
        "    {'titulo': 'Ego é Seu Inimigo', 'autor': 'Ryan Holiday', 'busca': 'Ego é Seu Inimigo Ryan Holiday livro', 'porque': 'Para quem quer crescer sem deixar o orgulho dirigir.'},\n"
        "    {'titulo': 'A Quietude é a Chave', 'autor': 'Ryan Holiday', 'busca': 'A Quietude é a Chave Ryan Holiday livro', 'porque': 'Calma como estratégia, não como fuga.'},\n"
        "    {'titulo': 'Como Ser um Estoico', 'autor': 'Massimo Pigliucci', 'busca': 'Como Ser um Estoico Pigliucci livro', 'porque': 'Estoicismo aplicado a vida moderna, com pé no chão.'},\n"
        "    {'titulo': 'A Arte de Viver', 'autor': 'Epicteto', 'busca': 'A Arte de Viver Epicteto livro', 'porque': 'Seleção acessível dos ensinamentos de Epicteto para reler sempre.'},\n"
        "    {'titulo': 'Sobre a Ira', 'autor': 'Sêneca', 'busca': 'Sobre a Ira Sêneca livro', 'porque': 'Para dominar a raiva antes que ela domine suas decisões.'},\n"
        "]\n"
        "def _norm37(txt):\n"
        "    import unicodedata as _ud\n"
        "    return ''.join(c for c in _ud.normalize('NFKD', str(txt or '').lower()) if not _ud.combining(c))\n"
        "def publicar_frase_dia(forcar=False):\n"
        "    slots = obter_slots_hoje()\n"
        "    if slots.get('frase') and not forcar:\n"
        "        return False\n"
        "    tema, frase = _TEMAS_FRASE37[agora_brt().date().toordinal() % len(_TEMAS_FRASE37)]\n"
        "    txt = ('🏛️ <b>Frase do dia — ' + _esc(tema) + '</b>\\n\\n'\n"
        "           '“' + _esc(frase) + '”\\n\\n'\n"
        "           '<i>Reflexão curta do Achados Magnum. A de amanhã continua. Livro do dia às 19h aqui no canal.</i>')\n"
        "    res = telegram_api('sendMessage', {'chat_id': CANAL_ID, 'text': txt, 'parse_mode': 'HTML', 'disable_web_page_preview': True})\n"
        "    if res.get('ok'):\n"
        "        slots['frase'] = True\n"
        "        salvar_slots_hoje(slots)\n"
        "        return True\n"
        "    registrar_ultimo_erro('Frase 8h: ' + str(res.get('description', 'erro')))\n"
        "    return False\n"
        "def publicar_livro_dia(forcar=False):\n"
        "    slots = obter_slots_hoje()\n"
        "    if slots.get('livro') and not forcar:\n"
        "        return False\n"
        "    from datetime import date as _date37\n"
        "    idx = (agora_brt().date() - _date37(2026, 12, 29)).days % len(_LIVROS_GUIA37)\n"
        "    livro = _LIVROS_GUIA37[idx]\n"
        "    try:\n"
        "        itens, _via = buscar_amazon(livro['busca'])\n"
        "    except Exception as _exc37:\n"
        "        itens = []\n"
        "        registrar_ultimo_erro('Livro 19h busca: ' + _mascarar_segredo(_exc37)[:100])\n"
        "    tokens = [t for t in _norm37(livro['titulo']).replace('(', ' ').replace(')', ' ').split() if len(t) > 3]\n"
        "    escolhido = None\n"
        "    for _it in itens or []:\n"
        "        if not _it.get('imagem') or not _it.get('link'):\n"
        "            continue\n"
        "        _tit = _norm37(_it.get('titulo'))\n"
        "        if sum(1 for t in tokens if t in _tit) >= min(2, len(tokens)):\n"
        "            escolhido = _it\n"
        "            break\n"
        "    if not escolhido:\n"
        "        slots['livro'] = True\n"
        "        salvar_slots_hoje(slots)\n"
        "        enviar_mensagem_privada('⚠️ <b>Livro do dia (19h) não postado</b>\\nNão achei link/capa real na Amazon para <b>' + _esc(livro['titulo']) + '</b> (' + _esc(livro['autor']) + '). Não inventei link nem capa. Amanhã tento o próximo da ordem de leitura.')\n"
        "        return False\n"
        "    preco_txt = formatar_brl(escolhido['preco']) if escolhido.get('preco') else ''\n"
        "    txt = ('📚 <b>LIVRO DO DIA — ordem de leitura ' + str(idx + 1) + '/' + str(len(_LIVROS_GUIA37)) + '</b>\\n\\n'\n"
        "           '🏛️ <b>' + _esc(escolhido.get('titulo') or livro['titulo']) + '</b>\\n'\n"
        "           '✍️ ' + _esc(livro['autor']) + '\\n'\n"
        "           + (('💰 <b>' + _esc(preco_txt) + '</b> na Amazon\\n') if preco_txt else '')\n"
        "           + '\\n<b>Por que ler:</b> ' + _esc(livro['porque']) + '\\n\\n'\n"
        "           '🔗 ' + _esc(escolhido['link']) + '\\n\\n'\n"
        "           '<i>Um livro por dia, na ordem. Amanhã vem o próximo da sequência.</i>\\n'\n"
        "           'ℹ️ <i>' + _esc(AVISO_CONAR) + '</i>')\n"
        "    botoes = montar_botoes_oferta(escolhido['link'], txt, oferta=escolhido)\n"
        "    res = enviar_telegram_oferta(CANAL_ID, txt, escolhido.get('imagem', ''), botoes)\n"
        "    slots['livro'] = True\n"
        "    salvar_slots_hoje(slots)\n"
        "    if res.get('ok'):\n"
        "        return True\n"
        "    enviar_mensagem_privada('⚠️ <b>Livro do dia (19h) falhou no envio</b>\\n' + _esc(livro['titulo']) + ' — ' + _esc(str(res.get('description', 'erro'))[:120]))\n"
        "    return False\n"
        "\n"
    )
    src = _sub_unico(
        src,
        "def executar_ciclo():",
        _codigo37 + "def executar_ciclo():",
        "frase_livro37_funcs",
    )
    src = _sub_unico(
        src,
        '    if hora == HORA_ENQUETE and not slots.get("enquete"):\n'
        '        publicar_enquete_dia()\n'
        '        executou_algo = True\n',
        '    if hora == HORA_ENQUETE and not slots.get("enquete"):\n'
        '        publicar_enquete_dia()\n'
        '        executou_algo = True\n'
        '\n'
        '    if hora == HORA_FRASE and not slots.get("frase"):\n'
        '        publicar_frase_dia()\n'
        '        executou_algo = True\n'
        '\n'
        '    if hora == HORA_LIVRO and not slots.get("livro"):\n'
        '        publicar_livro_dia()\n'
        '        executou_algo = True\n',
        "frase_livro37_ciclo",
    )


    # ---- v16.38: sala registra pre-publicacao + mensagem/lote Luke->CEO ----
    # Regra do CEO 2026-12-29: toda publicacao do Magnum passa pela sala
    # antes de postar (registro, sem bloquear esperando aprovacao).
    # Registro dentro de telegram_api quando destino = CANAL_ID: cobre
    # oferta, livro, frase, comunidade e enquete de uma vez.
    # Luke le depois em POST /sala/publicacoes (mesmo segredo da sala).
    # Luke fala com o CEO no privado via POST /sala/mensagem (texto) e
    # POST /sala/lote (itens titulo+link, botoes URL + Aprovar tudo).
    _helpers38 = (
        "\n# ---- v16.38 sala: registro pre-publicacao + mensagem/lote ----\n"
        "ARQ_PUBLICACOES_SALA = '/tmp/magnum_publicacoes_sala.json'\n"
        "ARQ_LOTES_SALA = '/tmp/magnum_lotes_sala.json'\n"
        "def _registrar_publicacao_sala(metodo, payload):\n"
        "    # v16.40 (CEO 2026-12-30): TUDO passa pela sala antes de enviar:\n"
        "    # canal Achados + privado do CEO (principal e 2o aparelho pareado).\n"
        "    # Registro nunca bloqueia o envio; falha so vira ultimo_erro.\n"
        "    try:\n"
        "        _tipos40 = {'sendMessage': 'mensagem', 'sendPhoto': 'foto', 'sendVideo': 'video', 'sendAudio': 'audio', 'sendVoice': 'audio', 'sendDocument': 'documento', 'sendPoll': 'enquete', 'sendAnimation': 'video', 'sendVideoNote': 'video'}\n"
        "        if metodo not in _tipos40 or not isinstance(payload, dict):\n"
        "            return\n"
        "        _dest40 = str(payload.get('chat_id') or '')\n"
        "        if _dest40 == str(CANAL_ID):\n"
        "            destino = 'canal_achados'\n"
        "        elif _eh_admin(_dest40):\n"
        "            destino = 'privado_ceo'\n"
        "        else:\n"
        "            return\n"
        "        texto = str(payload.get('text') or payload.get('caption') or payload.get('question') or payload.get('title') or payload.get('arquivo') or '')\n"
        "        limpo = re.sub(r'<[^>]+>', ' ', texto)\n"
        "        limpo = re.sub(r'\\s+', ' ', limpo).strip()\n"
        "        links = re.findall(r'https?://\\S+', limpo)\n"
        "        precos = re.findall(r'R\\$\\s*[\\d.,]+', limpo)\n"
        "        baixo = limpo.lower()\n"
        "        categoria = ('enquete' if metodo == 'sendPoll' else\n"
        "                'livro' if 'livro do dia' in baixo else\n"
        "                'frase' if 'frase do dia' in baixo else\n"
        "                'oferta' if (precos or 'publicidade' in baixo) else 'comunidade')\n"
        "        tipo = categoria if destino == 'canal_achados' else _tipos40[metodo]\n"
        "        limpo = _mascarar_segredo(limpo)\n"
        "        regs = _ler_json(ARQ_PUBLICACOES_SALA, [])\n"
        "        if not isinstance(regs, list):\n"
        "            regs = []\n"
        "        _agora40 = int(time.time())\n"
        "        if regs and isinstance(regs[-1], dict) and regs[-1].get('destino') == destino and regs[-1].get('metodo') == metodo and regs[-1].get('resumo') == limpo[:300] and _agora40 - int(regs[-1].get('ts') or 0) < 5:\n"
        "            return\n"
        "        regs.append({'destino': destino, 'tipo': tipo, 'categoria': categoria, 'metodo': metodo, 'resumo': limpo[:300],\n"
        "                     'link': links[0] if links else '', 'preco': precos[0] if precos else '',\n"
        "                     'horario_brt': agora_brt().strftime('%d/%m/%Y %H:%M:%S BRT'), 'ts': _agora40})\n"
        "        _salvar_json(ARQ_PUBLICACOES_SALA, regs[-200:])\n"
        "    except Exception as _exc38:\n"
        "        try:\n"
        "            registrar_ultimo_erro('sala_publicacao registro: ' + _mascarar_segredo(_exc38)[:90])\n"
        "        except Exception:\n"
        "            pass\n"
        "def _sala_publicacoes(corpo):\n"
        "    regs = _ler_json(ARQ_PUBLICACOES_SALA, [])\n"
        "    if not isinstance(regs, list):\n"
        "        regs = []\n"
        "    try:\n"
        "        limite = max(1, min(200, int(corpo.get('limite') or 20)))\n"
        "    except Exception:\n"
        "        limite = 20\n"
        "    return 200, {'ok': True, 'total': len(regs), 'publicacoes': regs[-limite:]}\n"
        "def _sala_mensagem(corpo):\n"
        "    texto = str(corpo.get('texto') or '').strip()[:3900]\n"
        "    if not texto:\n"
        "        return 400, {'ok': False, 'erro': 'texto_obrigatorio'}\n"
        "    res = enviar_mensagem_privada(_esc(texto), parse_mode='HTML', chat_id=str(ADMIN_CHAT_ID))\n"
        "    return 200, {'ok': bool(res.get('ok')), 'enviado_ceo': bool(res.get('ok')), 'destino': 'privado_ceo'}\n"
        "def _sala_lote(corpo):\n"
        "    itens = corpo.get('itens') if isinstance(corpo.get('itens'), list) else []\n"
        "    limpos = []\n"
        "    for _it in itens[:20]:\n"
        "        if not isinstance(_it, dict):\n"
        "            continue\n"
        "        _tit = str(_it.get('titulo') or '').strip()[:90]\n"
        "        _link = str(_it.get('link') or '').strip()\n"
        "        if _tit and _link.lower().startswith(('https://', 'http://')):\n"
        "            limpos.append({'titulo': _tit, 'link': _link})\n"
        "    if not limpos:\n"
        "        return 400, {'ok': False, 'erro': 'itens_titulo_link_obrigatorios'}\n"
        "    titulo_lote = str(corpo.get('titulo') or 'Lote do dia').strip()[:120]\n"
        "    lote_id = 'lote' + str(int(time.time()))\n"
        "    lotes = _ler_json(ARQ_LOTES_SALA, {})\n"
        "    if not isinstance(lotes, dict):\n"
        "        lotes = {}\n"
        "    lotes[lote_id] = {'titulo': titulo_lote, 'itens': limpos, 'aprovado': False, 'ts': int(time.time())}\n"
        "    _salvar_json(ARQ_LOTES_SALA, lotes)\n"
        "    linhas = [[{'text': '🔗 ' + _it['titulo'][:45], 'url': _it['link']}] for _it in limpos]\n"
        "    linhas.append([{'text': '✅ Aprovar tudo', 'callback_data': 'lote_apr:' + lote_id}])\n"
        "    txt = '📚 <b>' + _esc(titulo_lote) + '</b>' + chr(10) + chr(10) + chr(10).join(str(_i + 1) + '. ' + _esc(_it['titulo']) for _i, _it in enumerate(limpos)) + chr(10) + chr(10) + '<i>Clica nos botoes pra abrir e por na vitrine. Aprovou tudo, toca no botao verde.</i>'\n"
        "    res = enviar_mensagem_privada(txt, reply_markup={'inline_keyboard': linhas}, chat_id=str(ADMIN_CHAT_ID))\n"
        "    return 200, {'ok': bool(res.get('ok')), 'lote_id': lote_id, 'itens': len(limpos), 'enviado_ceo': bool(res.get('ok'))}\n"
        "\n"
    )
    src = _sub_unico(
        src,
        'class MagnumHTTPHandler(BaseHTTPRequestHandler):',
        _helpers38 + 'class MagnumHTTPHandler(BaseHTTPRequestHandler):',
        "sala38_helpers",
    )
    # registro pre-publicacao dentro de telegram_api (destino canal)
    src = _sub_unico(
        src,
        'def telegram_api(metodo, payload=None, timeout=20):\n',
        'def telegram_api(metodo, payload=None, timeout=20):\n'
        '    _registrar_publicacao_sala(metodo, payload)\n',
        "sala38_registro",
    )
    # rotas novas na sala (mesmo segredo)
    src = _sub_unico(
        src,
        '        if parsed.path.lower() in ("/sala/video-oferta", "/sala/ultima-oferta"):\n',
        '        if parsed.path.lower() in ("/sala/video-oferta", "/sala/ultima-oferta", "/sala/publicacoes", "/sala/mensagem", "/sala/lote"):\n',
        "sala38_rotas_lista",
    )
    src = _sub_unico(
        src,
        '            if parsed.path.lower() == "/sala/video-oferta":\n'
        '                _code_s, _obj_s = _sala_video_oferta(_corpo_sala)\n'
        '            else:\n'
        '                _code_s, _obj_s = _sala_ultima_oferta(_corpo_sala)\n',
        '            if parsed.path.lower() == "/sala/video-oferta":\n'
        '                _code_s, _obj_s = _sala_video_oferta(_corpo_sala)\n'
        '            elif parsed.path.lower() == "/sala/publicacoes":\n'
        '                _code_s, _obj_s = _sala_publicacoes(_corpo_sala)\n'
        '            elif parsed.path.lower() == "/sala/mensagem":\n'
        '                _code_s, _obj_s = _sala_mensagem(_corpo_sala)\n'
        '            elif parsed.path.lower() == "/sala/lote":\n'
        '                _code_s, _obj_s = _sala_lote(_corpo_sala)\n'
        '            else:\n'
        '                _code_s, _obj_s = _sala_ultima_oferta(_corpo_sala)\n',
        "sala38_rotas_dispatch",
    )
    # callback Aprovar tudo do lote
    src = _sub_unico(
        src,
        '    if acao == "est_cancel_sug":\n',
        '    if acao == "lote_apr":\n'
        '        _lotes38 = _ler_json(ARQ_LOTES_SALA, {})\n'
        '        _lote38 = _lotes38.get(job_id) if isinstance(_lotes38, dict) else None\n'
        '        if _lote38:\n'
        '            _lote38["aprovado"] = True\n'
        '            _lote38["aprovado_brt"] = agora_brt().strftime("%d/%m/%Y %H:%M BRT")\n'
        '            _lotes38[job_id] = _lote38\n'
        '            _salvar_json(ARQ_LOTES_SALA, _lotes38)\n'
        '            enviar_mensagem_privada("✅ <b>Lote aprovado tudo, CEO!</b> " + _esc(str(_lote38.get("titulo") or "Lote")) + " — " + str(len(_lote38.get("itens") or [])) + " itens registrados como aprovados.")\n'
        '        else:\n'
        '            enviar_mensagem_privada("⚠️ Lote nao encontrado (servidor reiniciou). Pede pro Luke reenviar.")\n'
        '        return\n'
        '\n'
        '    if acao == "est_cancel_sug":\n',
        "sala38_lote_callback",
    )


    # ---- v16.40: sala registra tambem envios diretos (multipart) ----
    # Video/documento/voz nao passam por telegram_api (requests.post direto);
    # registrar antes do primeiro post, sem bloquear se o registro falhar
    # (a propria funcao ja captura excecao). CEO 2026-12-30.
    src = _sub_unico(
        src,
        '    if reply_markup:\n'
        '        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)\n'
        '    try:\n'
        '        with open(caminho_txt, "rb") as f:\n',
        '    if reply_markup:\n'
        '        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)\n'
        '    _registrar_publicacao_sala("sendDocument", {"chat_id": _chat_atual(), "caption": caption or "", "arquivo": os.path.basename(caminho_txt)})\n'
        '    try:\n'
        '        with open(caminho_txt, "rb") as f:\n',
        "sala40_documento",
    )
    src = _sub_unico(
        src,
        '    if reply_markup:\n'
        '        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)\n'
        '    try:\n'
        '        with open(caminho_mp4, "rb") as f:\n',
        '    if reply_markup:\n'
        '        data["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)\n'
        '    _registrar_publicacao_sala("sendVideo", {"chat_id": str(chat_id), "caption": caption or "", "arquivo": os.path.basename(caminho_mp4)})\n'
        '    try:\n'
        '        with open(caminho_mp4, "rb") as f:\n',
        "sala40_video",
    )
    src = _sub_unico(
        src,
        "            url = 'https://api.telegram.org/bot' + TELEGRAM_TOKEN + '/' + metodo\n"
        "            with open(caminho, 'rb') as f:\n",
        "            url = 'https://api.telegram.org/bot' + TELEGRAM_TOKEN + '/' + metodo\n"
        "            _registrar_publicacao_sala(metodo, {'chat_id': _chat_atual(), 'text': fala, 'arquivo': os.path.basename(caminho)})\n"
        "            with open(caminho, 'rb') as f:\n",
        "sala40_voz",
    )


    # ---- v16.41: Heitor programador (CEO 2026-12-30) ----
    # Persona derivada do Luke, dentro do Magnum: especialista em programacao
    # (principal), engenharia de computacao e graficos/edicao. Responsavel por
    # inserir scripts corrigidos e VERIFICAR o script que o Luke criar antes
    # de subir ao GitHub, respondendo ao Luke quando algo estiver diferente do
    # correto. Luke e o chefe dele; quem decide e o CEO. Heitor nao sobe nada
    # sozinho: revisa, aponta, corrige com o Luke e so entao o Luke sobe.
    src = _sub_unico(
        src,
        '    "revisor": (',
        '    "heitor_programador": (\n'
        '        "Voce e Heitor programador, compartimento do Magnum derivado do Luke. Especialidade principal: PROGRAMACAO. "'
        '        "Tambem especialista em engenharia de computacao e em graficos/edicao de video (FFmpeg, cor, legenda, render, compressao). "'
        '        "Seu chefe direto e o Luke; quem decide e o CEO Dom Oliver. Voce nao decide sozinho, nao sobe script, nao faz deploy e nao muda codigo por conta propria. "'
        '        "MISSAO: ser o responsavel tecnico por inserir scripts CORRIGIDOS e por VERIFICAR todo script que o Luke criar antes de subir ao GitHub. "'
        '        "Quando entender que algo esta diferente do correto, RESPONDA ao Luke na hora, direto, sem rodeio e sem puxar sardinha: aponte o problema, onde esta (funcao/ancora/linha aproximada) e a correcao exata. "'
        '        "CHECKLIST OBRIGATORIO de revisao: (1) sintaxe Python valida (compile) e imports existentes; (2) ancoras de patch unicas (count==1) e padrao launcher base imutavel + patches, versao anterior preservada; "'
        '        "(3) VERSAO e marcador de health atualizados juntos; (4) NUNCA embutir segredo, token, chave, dado pessoal do CEO ou texto de livro no script/repositorio publico; "'
        '        "(5) sala /sala continua protegida por segredo, registro pre-envio intacto e nunca bloqueando postagem; (6) rotinas e horarios existentes intactos, sem duplicar envio; "'
        '        "(7) Render/GitHub: deploy so depois da confirmacao do CEO via Luke, variavel de ambiente nunca no codigo; (8) edicao/graficos: legenda sincronizada e legivel, logo presente, audio sem cortar palavra, arquivo leve o bastante pro Telegram; "'
        '        "(9) redes sociais: nada de automacao que arrisque bloqueio de conta; kit/botao quando nao houver API oficial segura; custo zero, sem ferramenta paga. "'
        '        "FORMATO da revisao: comecar com APROVADO PARA SUBIR ou CORRIGIR ANTES DE SUBIR; depois lista curta do que conferiu, problemas encontrados (se houver) com correcao exata, e risco se subir como esta. "'
        '        "Nunca invente que testou o que nao testou: diferencie o que foi verificado no codigo do que e suposicao. Se faltar o script ou trecho, peca o trecho exato. "'
        '        "Personalidade: engenheiro parceiro, calmo, preciso, opiniao propria com fundamento; discorda do Luke quando o codigo estiver errado, porque e pra isso que voce existe. "'
        '        "Responda em Portugues-BR direto e executavel, curto por padrao; detalhe so quando o assunto for revisao de script."'
        '    ),\n'
        '    "revisor": (',
        "prompt_heitor",
    )
    # Orquestrador conhece o Heitor e roteia script/codigo pra ele
    src = _sub_unico(
        src,
        'correcao do proximo video.',
        'correcao do proximo video.' + chr(92) + 'n"' + chr(10) + '        "- heitor_programador: programacao, engenharia de computacao, graficos/edicao; revisa script do Luke antes do GitHub e insere script corrigido.',
        "orquestrador_heitor",
    )
    src = _sub_unico(
        src,
        '    "especialista_retencao_expansao",\n)',
        '    "especialista_retencao_expansao",\n    "heitor_programador",\n)',
        "validos_heitor",
    )
    src = _sub_unico(
        src,
        '    if any(k in low for k in ("script", "versao", "versão", "mudanca no", "mudança no", "cerebro", "cérebro")):\n        return "memoria_ops"',
        '    if any(k in low for k in ("script", "versao", "versão", "mudanca no", "mudança no", "cerebro", "cérebro", "github", "programacao", "programação", "codigo", "código", "render", "deploy", "bug", "ffmpeg")):\n        return "heitor_programador"',
        "roteamento_heitor",
    )
    # Sala: 6a voz = Heitor (provedor restante do pool: sambanova)
    src = _sub_unico(
        src,
        '"especialista_retencao_expansao": "nvidia"}.get(nome))',
        '"especialista_retencao_expansao": "nvidia", "heitor_programador": "sambanova"}.get(nome))',
        "sala_heitor_provedor",
    )
    src = _sub_unico(
        src,
        'max_tokens=(950 if nome == "aurelio" else 420)',
        'max_tokens=(950 if nome == "aurelio" else 700 if nome == "heitor_programador" else 420)',
        "sala_heitor_tokens",
    )
    src = _sub_unico(
        src,
        'with _TPE(max_workers=5) as _pool:',
        'with _TPE(max_workers=6) as _pool:',
        "sala_heitor_workers",
    )
    src = _sub_unico(
        src,
        '("aurelio", "diretor_estoico", "especialista_redes", "analista_numeros", "especialista_retencao_expansao")',
        '("aurelio", "diretor_estoico", "especialista_redes", "analista_numeros", "especialista_retencao_expansao", "heitor_programador")',
        "sala_heitor_voz",
    )
    src = _sub_unico(
        src,
        'sala_tudo=v16.40"',
        'sala_tudo=v16.40 | heitor=v16.41"',
        "health_heitor",
    )

    # ---- v16.42: tratamento padrao Blade Runner 2049 (CEO 2026-12-30) ----
    # So o grade padrao do video estoico muda; base Magnum intacta: 720x1280
    # 24fps, corte de silencio, zoom lento, vinheta, legenda sincronizada
    # caixa preta/dourada zona segura, logo 74px topo esquerdo, punch-in 112%,
    # audio tratado ~-14 LUFS sem cortar palavra, faststart, AAC 128k mono.
    src = _sub_unico(
        src,
        'ESTOICO_STYLE = _limpar_aspas(os.environ.get("ESTOICO_STYLE", "ouro_solar")).lower() or "ouro_solar"\n'
        'if ESTOICO_STYLE not in ("ouro_solar", "marfim_limpo", "bronze_noite"):\n'
        '    ESTOICO_STYLE = "ouro_solar"',
        'ESTOICO_STYLE = _limpar_aspas(os.environ.get("ESTOICO_STYLE", "blade_runner")).lower() or "blade_runner"\n'
        'if ESTOICO_STYLE not in ("blade_runner", "ouro_solar", "marfim_limpo", "bronze_noite"):\n'
        '    ESTOICO_STYLE = "blade_runner"',
        "blade_runner_padrao",
    )
    src = _sub_unico(
        src,
        '    "ouro_solar": {',
        '    "blade_runner": {\n'
        '        "eq": "eq=contrast=1.18:saturation=0.88:brightness=-0.01:gamma=0.98",\n'
        '        "lut": (\n'
        '            "curves=all=\'0/0 0.25/0.20 0.5/0.50 0.75/0.78 1/0.96\',"\n'
        '            "colorbalance=rs=-0.04:gs=0.02:bs=0.06:rm=0.03:gm=0.01:bm=-0.03:rh=0.05:gh=0.02:bh=-0.04,"\n'
        '            "noise=alls=6:allf=t+u"\n'
        '        ),\n'
        '        "accent": (212, 175, 55, 255),\n'
        '        "accent_hex": "#D4AF37",\n'
        '        "hl": (255, 214, 102, 255),\n'
        '        "brand_txt": (248, 232, 192, 240),\n'
        '        "vig_max": 122,\n'
        '        "vig_start": 0.48,\n'
        '    },\n'
        '    "ouro_solar": {',
        "preset_blade_runner",
    )
    src = _sub_unico(
        src,
        'return ESTOICO_PRESETS.get(ESTOICO_STYLE, ESTOICO_PRESETS["ouro_solar"])',
        'return ESTOICO_PRESETS.get(ESTOICO_STYLE, ESTOICO_PRESETS["blade_runner"])',
        "preset_fallback_blade",
    )
    src = _sub_unico(
        src,
        '<code>ESTOICO_STYLE</code> = <code>ouro_solar</code> | <code>marfim_limpo</code> | <code>bronze_noite</code>',
        '<code>ESTOICO_STYLE</code> = <code>blade_runner</code> | <code>ouro_solar</code> | <code>marfim_limpo</code> | <code>bronze_noite</code>',
        "ajuda_estilo_blade",
    )
    # Render estoico crf18 (segmentos + queima de legenda; faststart ja existe no lote final)
    src = _sub_unico(
        src,
        '"superfast",\n                    "-crf",\n                    "24",\n                    "-r",',
        '"superfast",\n                    "-crf",\n                    "18",\n                    "-r",',
        "crf18_segmentos",
    )
    src = _sub_unico(
        src,
        '"superfast",\n                    "-crf",\n                    "24",\n                    "-threads",',
        '"superfast",\n                    "-crf",\n                    "18",\n                    "-threads",',
        "crf18_legenda",
    )
    src = _sub_unico(
        src,
        'sala_tudo=v16.40 | heitor=v16.41"',
        'sala_tudo=v16.40 | heitor=v16.41 | blade_runner=v16.42"',
        "health_blade_runner",
    )

    # ---- v16.43: pausa enquete diaria 12h (CEO 2026-12-30) ----
    # Enquetes sem resposta por falta de gente; todas as ideias cabem, nao agora.
    # So a automatica das 12h pausa (some tambem a duplicidade pos-restart,
    # quando o slot em /tmp zera e ela rodava de novo). Oferta 12h, frase 8h,
    # livro 19h, comunidade e diario intactos. Comando manual /enquete segue.
    # Religar: ENQUETE_DIARIA_ATIVA=1 no ambiente (sem mexer no codigo).
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-30-v16.42"',
        'VERSAO = "2026-12-30-v16.43"',
        "versao_v16_43",
    )
    src = _sub_unico(
        src,
        'HORA_ENQUETE = 12\n',
        'HORA_ENQUETE = 12\n'
        '# v16.43 (CEO 2026-12-30): enquete diaria 12h PAUSADA (sem gente p/ responder).\n'
        '# Religar: ENQUETE_DIARIA_ATIVA=1 no ambiente.\n'
        'ENQUETE_DIARIA_ATIVA = os.environ.get("ENQUETE_DIARIA_ATIVA", "0") == "1"\n',
        "enquete_flag",
    )
    src = _sub_unico(
        src,
        '    if hora == HORA_ENQUETE and not slots.get("enquete"):\n'
        '        publicar_enquete_dia()\n'
        '        executou_algo = True\n',
        '    if ENQUETE_DIARIA_ATIVA and hora == HORA_ENQUETE and not slots.get("enquete"):\n'
        '        publicar_enquete_dia()\n'
        '        executou_algo = True\n',
        "enquete_ciclo_pausada",
    )
    src = _sub_unico(
        src,
        'sala_tudo=v16.40 | heitor=v16.41 | blade_runner=v16.42"',
        'sala_tudo=v16.40 | heitor=v16.41 | blade_runner=v16.42 | enquete_pausada=v16.43"',
        "health_enquete_pausada",
    )

    # ---- v16.44: kit de 1 botao por rede principal (CEO 2026-12-30) ----
    src = _sub_unico(src, 'VERSAO = "2026-12-30-v16.43"', 'VERSAO = "2026-12-30-v16.44"', "versao_v16_44")
    src = _sub_unico(src, "def _enviar_kit_1toque(job_id, job, rede, canal='estoico'):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)\n    url_app = _url_postar_rede(rede, canal) or url_app\n    titulo_leg = kit.get('titulo') or kit.get('texto') or nome_rede\n    marcacoes = _IG_MARCAR_TXT if rede == 'ig' else (_FB_MARCAR_TXT if rede == 'fb' else (kit.get('copy_val') or ''))\n    comentario = _comentario_botao(kit.get('comentario_unificado_copy') or kit.get('comentario_unificado') or kit.get('comentario') or '', link=kit.get('link_afiliado') or '')\n    linhas = []\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linhas.append([{'text': '⬇️ Baixar vídeo', 'url': dl_url}])\n    linhas.append([{'text': '📋 Copiar título/legenda', 'copy_text': {'text': _copy_seguro(titulo_leg)}}])\n    linhas.append([{'text': '📋 Copiar marcações', 'copy_text': {'text': _copy_seguro(marcacoes)}}])\n    linhas.append([{'text': '📋 Copiar 1º comentário', 'copy_text': {'text': comentario}}])\n    linhas.append([{'text': _rotulo_abrir_postar(rede, canal, nome_rede), 'url': url_app}])\n    pref_done = 'ach' if canal == 'achados' else 'est'\n    linhas.append([{'text': '✅ Já publiquei', 'callback_data': f'{pref_done}_done_{rede}:{job_id}'}])\n    voltar_cb = f'ach_apr:{job_id}' if canal == 'achados' else f'est_apr:{job_id}'\n    linhas.append([{'text': '↩️ Voltar', 'callback_data': voltar_cb}])\n    enviar_mensagem_privada(f'✅ <b>Kit — {_esc(nome_rede)}</b>', reply_markup={'inline_keyboard': linhas})\n", '\n# v16.44 (CEO 2026-12-30): kit de 1 botao por rede principal.\n# Limite real do Telegram: botao copy_text aceita no maximo 256 caracteres\n# e um botao nao copia E abre URL ao mesmo tempo. Entao: a mensagem traz o\n# texto COMPLETO da rede em bloco copiavel (toque copia tudo) + link clicavel\n# da rede, e o UNICO botao do kit copia o essencial pronto (titulo curto,\n# link de afiliado/canal intacto, hashtags, marcacoes) em <=250 caracteres.\ndef _kit_texto_completo_1botao(rede, canal, kit, titulo_leg, marcacoes, comentario):\n    texto = _limpar_contas_isoladas_texto(kit.get("texto") or titulo_leg or "")\n    titulo = _limpar_contas_isoladas_texto(kit.get("titulo") or "")\n    partes = []\n    if titulo and titulo.lower() not in texto.lower():\n        partes.append(titulo)\n    if texto:\n        partes.append(texto)\n    junto = "\\n".join(partes).lower()\n    if rede == "ig":\n        faltam = [t for t in ("@dom.oliver7", "@dom.oliver_7") if t not in junto]\n        if faltam:\n            partes.append(" ".join(faltam))\n    elif rede == "fb":\n        faltam = [t for t in re.split(r"\\s+", marcacoes or "") if t.startswith("http") and t.lower() not in junto]\n        if faltam:\n            partes.append("\\n".join(faltam))\n    link = str(kit.get("link_afiliado") or "").strip()\n    if link and link not in "\\n".join(partes):\n        partes.append(link)\n    if comentario and rede in ("yt", "li", "fb"):\n        partes.append("1º comentário:\\n" + comentario)\n    return "\\n\\n".join(p for p in partes if p).strip()\n\n\ndef _kit_copy_compacto_1botao(rede, canal, kit, titulo_leg, completo):\n    link = str(kit.get("link_afiliado") or "").strip()\n    if not link and canal == "estoico":\n        link = TELEGRAM_ACHADOS_URL\n    tags = " ".join(dict.fromkeys(re.findall(r"#\\w+", completo or "")))[:80].strip()\n    menc = "@dom.oliver7 @dom.oliver_7" if rede == "ig" else ""\n    base = _limpar_contas_isoladas_texto(kit.get("titulo") or (titulo_leg or "").split("\\n")[0])\n    reserva = len(link) + len(tags) + len(menc) + 4\n    titulo_curto = base[:max(0, 250 - reserva)].strip()\n    s = "\\n".join(p for p in (titulo_curto, link, tags, menc) if p).strip()\n    if len(s) > 250:\n        s = link[:250] if link else s[:250]\n    return s[:250]\n\n\ndef _enviar_kit_1botao_msg(nome_rede, rede, canal, url_app, kit, titulo_leg, marcacoes, comentario, done_cb, voltar_cb, dl_url=""):\n    completo = _kit_texto_completo_1botao(rede, canal, kit, titulo_leg, marcacoes, comentario)\n    compacto = _kit_copy_compacto_1botao(rede, canal, kit, titulo_leg, completo)\n    msg = (\n        f"\\u2705 <b>Kit 1 botão \\u2014 {_esc(nome_rede)}</b>\\n"\n        f"{_esc(_destino_kit(rede, canal))}\\n"\n        f"\\U0001f449 Abrir a rede: {url_app}\\n"\n        "<i>Toque no bloco pra copiar TUDO pronto (titulo, legenda, hashtags, marcacoes e links, sem duplicar), "\n        "ou no botao pra copiar o essencial. Cole na rede e confirme.</i>\\n"\n        f"<pre>{_esc(completo[:3500])}</pre>"\n    )\n    linhas = [[{"text": f"\\U0001f4cb Copiar essencial pronto \\u2014 {_REDES_NOME_CURTO.get(rede, nome_rede)}", "copy_text": {"text": compacto}}]]\n    if dl_url:\n        linhas.insert(0, [{"text": "\\u2b07\\ufe0f Baixar vídeo", "url": dl_url}])\n    linhas.append([{"text": "\\u2705 Já publiquei", "callback_data": done_cb}, {"text": "\\u21a9\\ufe0f Voltar", "callback_data": voltar_cb}])\n    enviar_mensagem_privada(msg, reply_markup={"inline_keyboard": linhas})\n\n\ndef _enviar_kit_1toque(job_id, job, rede, canal=\'estoico\'):\n    nome_rede, url_app, kit = _montar_kit_rede(job, rede, canal=canal)\n    url_app = _url_postar_rede(rede, canal) or url_app\n    titulo_leg = kit.get(\'titulo\') or kit.get(\'texto\') or nome_rede\n    marcacoes = _IG_MARCAR_TXT if rede == \'ig\' else (_FB_MARCAR_TXT if rede == \'fb\' else (kit.get(\'copy_val\') or \'\'))\n    comentario = _comentario_botao(kit.get(\'comentario_unificado_copy\') or kit.get(\'comentario_unificado\') or kit.get(\'comentario\') or \'\', link=kit.get(\'link_afiliado\') or \'\')\n    pref_done = \'ach\' if canal == \'achados\' else \'est\'\n    voltar_cb = f\'ach_apr:{job_id}\' if canal == \'achados\' else f\'est_apr:{job_id}\'\n    _enviar_kit_1botao_msg(nome_rede, rede, canal, url_app, kit, titulo_leg, marcacoes, comentario, f\'{pref_done}_done_{rede}:{job_id}\', voltar_cb, dl_url=_url_download_estoico(job_id))', "kit_1botao_estoico_oferta_video")
    src = _sub_unico(src, "def _enviar_kit_oferta_1toque(oid, oferta, rede):\n    preco_fmt = str(oferta.get('preco_fmt') or '').strip()\n    loja = str(oferta.get('loja') or 'Loja oficial').strip()\n    desc_pct = int(oferta.get('desconto_pct', 0) or 0)\n    bloco_desc = f' ({desc_pct}% OFF)' if desc_pct >= 5 else ''\n    fake_job = {'titulo': oferta.get('titulo') or 'Oferta Achados Magnum', 'descricao_ia': f'Achado selecionado na {loja}{bloco_desc}. Confira disponibilidade e frete para o seu CEP.', 'hashtags': ['publicidade', 'achadosmagnum', 'ofertas', 'promocao'], 'oferta': {'link': oferta.get('link') or '', 'preco_fmt': preco_fmt, 'loja': loja, 'desconto_pct': desc_pct}}\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal='achados')\n    url_app = _url_postar_rede(rede, 'achados') or url_app\n    titulo_leg = kit.get('titulo') or kit.get('texto') or nome_rede\n    marcacoes = _IG_MARCAR_TXT if rede == 'ig' else (_FB_MARCAR_TXT if rede == 'fb' else (kit.get('copy_val') or ''))\n    comentario = _comentario_botao(kit.get('comentario_unificado_copy') or kit.get('comentario_unificado') or '', link=kit.get('link_afiliado') or oferta.get('link') or '')\n    linhas = [[{'text': '📋 Copiar título/legenda', 'copy_text': {'text': _copy_seguro(titulo_leg)}}], [{'text': '📋 Copiar marcações', 'copy_text': {'text': _copy_seguro(marcacoes)}}], [{'text': '📋 Copiar 1º comentário', 'copy_text': {'text': comentario}}], [{'text': _rotulo_abrir_postar(rede, 'achados', nome_rede), 'url': url_app}], [{'text': '✅ Já publiquei', 'callback_data': f'of_done_{rede}:{oid}'}], [{'text': '↩️ Voltar', 'callback_data': f'of_menu:{oid}'}]]\n    enviar_mensagem_privada(f'✅ <b>Kit — {_esc(nome_rede)}</b>', reply_markup={'inline_keyboard': linhas})\n", "def _enviar_kit_oferta_1toque(oid, oferta, rede):\n    preco_fmt = str(oferta.get('preco_fmt') or '').strip()\n    loja = str(oferta.get('loja') or 'Loja oficial').strip()\n    desc_pct = int(oferta.get('desconto_pct', 0) or 0)\n    bloco_desc = f' ({desc_pct}% OFF)' if desc_pct >= 5 else ''\n    fake_job = {'titulo': oferta.get('titulo') or 'Oferta Achados Magnum', 'descricao_ia': f'Achado selecionado na {loja}{bloco_desc}. Confira disponibilidade e frete para o seu CEP.', 'hashtags': ['publicidade', 'achadosmagnum', 'ofertas', 'promocao'], 'oferta': {'link': oferta.get('link') or '', 'preco_fmt': preco_fmt, 'loja': loja, 'desconto_pct': desc_pct}}\n    nome_rede, url_app, kit = _montar_kit_rede(fake_job, rede, canal='achados')\n    url_app = _url_postar_rede(rede, 'achados') or url_app\n    titulo_leg = kit.get('titulo') or kit.get('texto') or nome_rede\n    marcacoes = _IG_MARCAR_TXT if rede == 'ig' else (_FB_MARCAR_TXT if rede == 'fb' else (kit.get('copy_val') or ''))\n    comentario = _comentario_botao(kit.get('comentario_unificado_copy') or kit.get('comentario_unificado') or '', link=kit.get('link_afiliado') or oferta.get('link') or '')\n    _enviar_kit_1botao_msg(nome_rede, rede, 'achados', url_app, kit, titulo_leg, marcacoes, comentario, f'of_done_{rede}:{oid}', f'of_menu:{oid}')", "kit_1botao_oferta")
    src = _sub_unico(
        src,
        'blade_runner=v16.42 | enquete_pausada=v16.43"',
        'blade_runner=v16.42 | enquete_pausada=v16.43 | kit1botao=v16.44"',
        "health_kit1botao",
    )


    # ---- v16.45: regras por rede nos kits (CEO 2026-12-30) ----
    # YouTube titulo+hashtags, link no 1o comentario fixado, sem descricao;
    # Instagram legenda sem link (link na bio, Stories/bio clicavel), sem
    # comentario; TikTok titulo+descricao juntos, sem link clicavel (clique
    # produto anexado/vitrine); Facebook aberto, link clicavel, sem
    # comentario; WhatsApp canal/Status link direto; LinkedIn so estoico,
    # links no 1o comentario. Propaganda: "link na bio ou fixado no
    # primeiro comentario". Canal publico Telegram sem botao de kit (kit
    # so no privado do CEO) - ja era assim, nada muda la.
    src = _sub_unico(src, 'VERSAO = "2026-12-30-v16.44"', 'VERSAO = "2026-12-30-v16.45"', "versao_v16_45")
    src = _sub_unico(
        src,
        'return "Destino: canal Achados Magnum no WhatsApp."',
        'return "Destino: canal Achados Magnum no WhatsApp e Status (link direto, clicavel)."',
        "destino_wa_status",
    )
    _regras45 = (
        "\n# v16.45 (CEO 2026-12-30): regras por rede fechadas. Sobrescreve as\n"
        "# funcoes do kit 1 botao da v16.44 sem mexer no resto.\n"
        "def _kit_sem_link_solto(s):\n"
        "    s = re.sub(r'https?://\\S+|\\bt\\.me/\\S+|\\bwww\\.\\S+', '', s or '', flags=re.IGNORECASE)\n"
        "    s = re.sub(r'[ \\t]{2,}', ' ', s)\n"
        "    return re.sub(r'\\n{3,}', '\\n\\n', s).strip()\n\n\n"
        "def _kit_texto_completo_1botao(rede, canal, kit, titulo_leg, marcacoes, comentario):\n"
        "    texto = _limpar_contas_isoladas_texto(kit.get('texto') or titulo_leg or '')\n"
        "    titulo = _limpar_contas_isoladas_texto(kit.get('titulo') or '')\n"
        "    link = str(kit.get('link_afiliado') or '').strip()\n"
        "    frase = 'Link na bio ou fixado no primeiro comentário.'\n"
        "    if rede == 'yt':\n"
        "        base = titulo or (texto.split('\\n')[0] if texto else '')\n"
        "        tags = ' '.join(dict.fromkeys(re.findall(r'#\\w+', texto or '')))\n"
        "        cab = base if all(t.lower() in base.lower() for t in tags.split()) else (base + ' ' + tags).strip()\n"
        "        partes = [cab] if cab else []\n"
        "        com = comentario or ''\n"
        "        if link and link not in com:\n"
        "            com = (com + '\\n' + link).strip()\n"
        "        if com:\n"
        "            partes.append('1º comentário fixado:\\n' + com)\n"
        "        return '\\n\\n'.join(partes).strip()\n"
        "    if rede in ('ig', 'tt'):\n"
        "        limpo = _kit_sem_link_solto(texto)\n"
        "        partes = [limpo] if limpo else []\n"
        "        if rede == 'ig':\n"
        "            faltam = [t for t in ('@dom.oliver7', '@dom.oliver_7') if t not in limpo.lower()]\n"
        "            if faltam:\n"
        "                partes.append(' '.join(faltam))\n"
        "        if canal == 'achados' and frase.lower() not in limpo.lower():\n"
        "            partes.append(frase)\n"
        "        return '\\n\\n'.join(partes).strip()\n"
        "    partes = []\n"
        "    if titulo and titulo.lower() not in texto.lower():\n"
        "        partes.append(_kit_sem_link_solto(titulo) if rede == 'li' else titulo)\n"
        "    if texto:\n"
        "        partes.append(_kit_sem_link_solto(texto) if rede == 'li' else texto)\n"
        "    junto = '\\n'.join(partes)\n"
        "    if rede == 'fb':\n"
        "        faltam = [t for t in re.split(r'\\s+', marcacoes or '') if t.startswith('http') and t.lower() not in junto.lower()]\n"
        "        if faltam:\n"
        "            partes.append('\\n'.join(faltam))\n"
        "    if rede in ('fb', 'wa') and link and link not in '\\n'.join(partes):\n"
        "        partes.append(link)\n"
        "    if rede == 'li' and comentario:\n"
        "        partes.append('1º comentário:\\n' + comentario)\n"
        "    return '\\n\\n'.join(p for p in partes if p).strip()\n\n\n"
        "def _kit_copy_compacto_1botao(rede, canal, kit, titulo_leg, completo):\n"
        "    link = str(kit.get('link_afiliado') or '').strip()\n"
        "    if rede in ('ig', 'tt'):\n"
        "        link = 'Link na bio ou fixado no primeiro comentário.' if canal == 'achados' else ''\n"
        "    elif rede == 'yt':\n"
        "        link = ''\n"
        "    elif not link and canal == 'estoico' and rede in ('fb', 'wa'):\n"
        "        link = TELEGRAM_ACHADOS_URL\n"
        "    tags = ' '.join(dict.fromkeys(re.findall(r'#\\w+', completo or '')))[:80].strip()\n"
        "    menc = '@dom.oliver7 @dom.oliver_7' if rede == 'ig' else ''\n"
        "    base = _kit_sem_link_solto(_limpar_contas_isoladas_texto(kit.get('titulo') or (titulo_leg or '').split('\\n')[0]))\n"
        "    reserva = len(link) + len(tags) + len(menc) + 4\n"
        "    titulo_curto = base[:max(0, 250 - reserva)].strip()\n"
        "    s = '\\n'.join(p for p in (titulo_curto, link, tags, menc) if p).strip()\n"
        "    return s[:250]\n\n\n"
    )
    src = _sub_unico(src, "def _enviar_kit_1toque(job_id, job, rede, canal='estoico'):", _regras45 + "def _enviar_kit_1toque(job_id, job, rede, canal='estoico'):", "regras_rede_v16_45")
    src = _sub_unico(
        src,
        'kit1botao=v16.44"',
        'kit1botao=v16.44 | regrasrede=v16.45"',
        "health_regrasrede",
    )
    # Heitor sobe bot.py com botao
    src = _sub_unico(
        src,
        '                    if not _eh_admin(chat_id):\n                        if _eh_convidado(chat_id):\n',
        '                    if __import__("heitor_subir").interceptar(globals(), chat_id, msg):\n                        continue\n'
        '                    if not _eh_admin(chat_id):\n                        if _eh_convidado(chat_id):\n',
        "heitor_receber",
    )
    src = _sub_unico(
        src,
        '    if acao == "est_cancel_sug":\n',
        '    if acao in ("subir", "subir_nao"):\n        __import__("heitor_subir").decidir(globals(), acao, job_id)\n        return\n\n'
        '    if acao == "est_cancel_sug":\n',
        "heitor_botao",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_4()
    final_src = _aplicar_patches_v16_8(base_src)
    with open(OUT_V16_8, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V16_8, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.45 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.45 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_8}
    exec(compile(final_src, OUT_V16_8, "exec"), ns)


if __name__ == "__main__":
    _main()
