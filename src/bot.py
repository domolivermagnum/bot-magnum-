# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-29-v16.5 (encadeado na base imutavel 3c8c20d)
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
OUT_V16_5 = "/tmp/bot_magnum_v16_5.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.5 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v16_4():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.5-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_V16_4_SHA256:
        raise RuntimeError(f"[v16.5 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.5 boot] falha ao expandir base v16.4:\n{proc.stdout}\n{proc.stderr}")
    v16_4_path = "/tmp/bot_magnum_v16_4.py"
    if not os.path.exists(v16_4_path):
        raise RuntimeError("[v16.5 boot] arquivo expandido /tmp/bot_magnum_v16_4.py nao encontrado.")
    with open(v16_4_path, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v16_5(src):
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-27-v16.4"',
        'VERSAO = "2026-12-29-v16.5"',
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

    src = _sub_unico(
        src,
        "| fila_pub=v16.4\",",
        "| fila_pub=v16.4 | funil=v16.5\",",
        "health_v16_5",
    )
    return src


def _main():
    base_src = _baixar_e_gerar_v16_4()
    final_src = _aplicar_patches_v16_5(base_src)
    with open(OUT_V16_5, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V16_5, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.5 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.5 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_5}
    exec(compile(final_src, OUT_V16_5, "exec"), ns)


if __name__ == "__main__":
    _main()
