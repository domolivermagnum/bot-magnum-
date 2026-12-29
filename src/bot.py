# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-29-v16.9 (encadeado na base imutavel 3c8c20d)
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
OUT_V16_8 = "/tmp/bot_magnum_v16_9.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.9 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_4():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.7-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_4_SHA256:
        raise RuntimeError(f"[v16.9 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.9 boot] falha ao expandir base v16.4:\n{proc.stdout}\n{proc.stderr}")
    v16_4_path = "/tmp/bot_magnum_v16_4.py"
    if not os.path.exists(v16_4_path):
        raise RuntimeError("[v16.9 boot] arquivo expandido /tmp/bot_magnum_v16_4.py nao encontrado.")
    with open(v16_4_path, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v16_8(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.4"',
        'VERSAO = "2026-12-29-v16.9"',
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
        '        "- comunidade_pessoas: comentarios, linguagem, empatia, vontade de compartilhar e voltar.\\n"',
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
        '    "memoria_ops",\n    "especialista_redes",\n    "analista_numeros",\n    "comunidade_pessoas",\n)',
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

    src = _sub_unico(
        src,
        "| fila_pub=v16.4\",",
        "| fila_pub=v16.4 | funil=v16.5 | equipe=v16.6 | sala=v16.7 | audio=v16.8 | sala_paralela=v16.8 | yt_publico=v16.9\",",
        "health_v16_7",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_4()
    final_src = _aplicar_patches_v16_8(base_src)
    with open(OUT_V16_8, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V16_8, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.9 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.9 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_8}
    exec(compile(final_src, OUT_V16_8, "exec"), ns)


if __name__ == "__main__":
    _main()
