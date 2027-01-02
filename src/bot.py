# ==============================================================================
# BOT MAGNUM — LAUNCHER 2027-01-02-v16.53 (encadeado na base imutavel 71cd334f)
# Inclui:
#   - Tudo da v16.47 a v16.52 (heitor_subir, AMAZON_TAG 19h, Gemini cooldown,
#     conversa natural, memoria ampliada, YouTube Shorts, Diario de Marco Aurelio,
#     preservacao de pontuacao e escape FFmpeg).
#   - v16.53: Conecta src/video_promo_magnum.py (padrao esmerilhadeira) com os
#     dados reais da oferta (nome, preco, beneficio, url_produto, desconto, loja).
# ==============================================================================
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

BASE_COMMIT = "71cd334f21381840302411d9e47b18c2f12d52f2"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "7c90203ce7eac9b9a64027e2a3445ae0ba376c3f0566b720062a82d47344cf08"
BASE_LAUNCHER = "/tmp/_magnum_v16_47_launcher.py"
BASE_EXPANDED = "/tmp/bot_magnum_v16.47.py"
OUT_V53 = "/tmp/bot_magnum_v16.53.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.53 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_base_v47():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.53-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_SHA256:
        raise RuntimeError(f"[v16.53 boot] SHA-256 divergente da base {BASE_COMMIT[:7]}: {sha}")
    with open(BASE_LAUNCHER, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_LAUNCHER], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.53 boot] falha ao expandir base v16.47:\n{proc.stdout}\n{proc.stderr}")
    if not os.path.exists(BASE_EXPANDED):
        raise RuntimeError(f"[v16.53 boot] arquivo expandido {BASE_EXPANDED} nao encontrado.")
    with open(BASE_EXPANDED, "r", encoding="utf-8") as f:
        return f.read()


def _aplicar_patches_v53(src):
    # 1) Atualiza versao
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-30-v16.45"',
        'VERSAO = "2027-01-02-v16.53"',
        "v53_versao",
    )

    # 2) Injeta helpers de pontuacao, escape FFmpeg, data BRT, B-roll Pexels e Video Promo v16.53
    helpers_v53 = '''
# --- [v16.51/v16.53] Helpers de Pontuacao, Escape FFmpeg, Data BRT, B-roll Pexels e Promo Real ---
import datetime as _dt_v51
import re as _re_v51
import urllib.parse as _urlparse_v51
import urllib.request as _urlreq_v51
import json as _json_v51

try:
    from video_promo_magnum import gerar_video_propaganda_magnum as _gerar_promo_local_v53
    _PROMO_LOCAL_OK = True
except Exception as _e_promo_v53:
    _gerar_promo_local_v53 = None
    _PROMO_LOCAL_OK = False

def _data_hoje_brt_str() -> str:
    """Retorna a data atual no fuso de Brasilia (UTC-3) em formato legivel."""
    fuso_brt = _dt_v51.timezone(_dt_v51.timedelta(hours=-3))
    agora = _dt_v51.datetime.now(fuso_brt)
    return agora.strftime("%d/%m/%Y")

def limpar_texto_preservando_pontuacao(texto: str) -> str:
    """Mantem acentos e pontuacao gramatical (. , ! ? ; : ... - ' ")."""
    if not texto:
        return ""
    texto = _re_v51.sub(r'\\s+', ' ', str(texto)).strip()
    texto = _re_v51.sub(r'[^\\w\\s.,!?;:\\'"\\-áàâãéèêíïóôõöúçñÁÀÂÃÉÈÊÍÏÓÔÕÖÚÇÑ]', '', texto)
    texto = _re_v51.sub(r'([.,!?;:])([^\\s\\d.,!?;:])', r'\\1 \\2', texto)
    texto = _re_v51.sub(r'\\s+([.,!?;:])', r'\\1', texto)
    return texto

def escapar_para_ffmpeg_drawtext(texto: str) -> str:
    """Escapa caracteres especiais para drawtext sem apagar pontuacao visivel."""
    texto = str(texto or "")
    texto = texto.replace("\\\\", "\\\\\\\\")
    texto = texto.replace(":", "\\\\:")
    texto = texto.replace("'", "\\\\'")
    texto = texto.replace("%", "\\\\%")
    return texto

def ajustar_blocos_json(dados_json: list) -> list:
    """Garante que frases terminadas em '.', '?' ou '!' sejam preservadas no JSON."""
    blocos_corrigidos = []
    for item in (dados_json or []):
        texto_limpo = limpar_texto_preservando_pontuacao(item.get("texto", ""))
        novo_item = dict(item)
        novo_item["texto"] = texto_limpo
        novo_item["texto_ffmpeg"] = escapar_para_ffmpeg_drawtext(texto_limpo)
        blocos_corrigidos.append(novo_item)
    return blocos_corrigidos

def buscar_clipes_pexels(query: str, qtd: int = 3) -> list:
    """Busca URLs de videos verticais (.mp4) na API gratuita do Pexels."""
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key or not query:
        return []
    q_enc = _urlparse_v51.quote(str(query).strip())
    url = f"https://api.pexels.com/videos/search?query={q_enc}&orientation=portrait&per_page={max(1, int(qtd))}"
    req = _urlreq_v51.Request(url, headers={"Authorization": api_key, "User-Agent": "Magnum-v16.53"})
    try:
        with _urlreq_v51.urlopen(req, timeout=20) as resp:
            data = _json_v51.loads(resp.read().decode("utf-8"))
        urls = []
        for vid in (data.get("videos") or []):
            files = vid.get("video_files") or []
            mp4s = [f for f in files if str(f.get("file_type")) == "video/mp4" and f.get("link")]
            if mp4s:
                mp4s.sort(key=lambda x: int(x.get("height") or 0), reverse=True)
                urls.append(mp4s[0]["link"])
        return urls[:qtd]
    except Exception:
        return []

def _magnum_v53_detectar_loja(url: str, fallback: str = "Oferta") -> str:
    """Detecta automaticamente a loja a partir da URL da oferta."""
    u = str(url or "").lower()
    if "amazon." in u or "amzn." in u:
        return "Amazon"
    if "lojadomecanico." in u:
        return "Loja do Mecânico"
    if "mercadolivre." in u or "mercadolibre." in u or "meli." in u:
        return "Mercado Livre"
    if "magazineluiza." in u or "magalu." in u:
        return "Magalu"
    if "shopee." in u:
        return "Shopee"
    return fallback

def _magnum_v53_obter_ultima_oferta() -> dict:
    """Tenta ler automaticamente a ultima oferta real salva no ESTADO do bot."""
    cand = ESTADO.get("ultima_oferta") or ESTADO.get("oferta_atual") or {}
    if isinstance(cand, dict) and (cand.get("url") or cand.get("link") or cand.get("titulo") or cand.get("nome")):
        url = str(cand.get("url") or cand.get("link") or "").strip()
        return {
            "nome": str(cand.get("nome") or cand.get("titulo") or "Oferta do Dia").strip(),
            "preco": str(cand.get("preco") or "Consulte no link").strip(),
            "beneficio": str(cand.get("beneficio") or cand.get("descricao") or "Condição especial por tempo limitado").strip(),
            "url_produto": url,
            "desconto": str(cand.get("desconto") or "").strip(),
            "loja": str(cand.get("loja") or _magnum_v53_detectar_loja(url)).strip(),
        }
    return {}

def _magnum_v53_disparar_video_promo(
    nome=None,
    preco=None,
    beneficio=None,
    url_produto="",
    desconto="",
    loja="",
):
    """Gera o video de propaganda no padrao esmerilhadeira usando dados reais e envia ao Telegram."""
    if not _PROMO_LOCAL_OK or not _gerar_promo_local_v53:
        return "Modulo src/video_promo_magnum.py nao carregado."

    # Se nao vierem parametros explicitos, tenta puxar automaticamente a ultima oferta do bot
    if not nome or not url_produto:
        ultima = _magnum_v53_obter_ultima_oferta()
        if ultima:
            nome = nome or ultima["nome"]
            preco = preco or ultima["preco"]
            beneficio = beneficio or ultima["beneficio"]
            url_produto = url_produto or ultima["url_produto"]
            desconto = desconto or ultima["desconto"]
            loja = loja or ultima["loja"]

    nome = nome or "Esmerilhadeira Angular 115mm 500W"
    preco = preco or "R$ 84,55"
    beneficio = beneficio or "Oferta selecionada automaticamente pelo Achados Magnum"
    loja = loja or _magnum_v53_detectar_loja(url_produto, "Loja Parceira")

    try:
        caminho = _gerar_promo_local_v53(
            nome_produto=nome,
            preco=preco,
            beneficio=beneficio,
            url_produto=url_produto or None,
            desconto=desconto,
            loja=loja,
        )
        token = os.environ.get("TELEGRAM_TOKEN", "").strip()
        chat_id = os.environ.get("TELEGRAM_ADMIN_ID", "").strip() or os.environ.get("ADMIN_CHAT_ID", "").strip()
        if token and chat_id and os.path.exists(caminho):
            import requests as _req_v53
            url_vid = f"https://api.telegram.org/bot{token}/sendVideo"
            legenda = f"Promoção Magnum v16.53\\n{nome} | {preco} ({loja})"
            if desconto:
                legenda += f" | {desconto}"
            with open(caminho, "rb") as f_vid:
                _req_v53.post(
                    url_vid,
                    data={"chat_id": chat_id, "caption": legenda},
                    files={"video": f_vid},
                    timeout=90,
                )
            return f"Video gerado e enviado com sucesso para o Telegram! ({nome} - {preco} na {loja})"
        return f"Video gerado ({caminho}), mas faltou TELEGRAM_TOKEN ou ADMIN_CHAT_ID para enviar."
    except Exception as e:
        return f"Erro ao gerar video de propaganda: {e}"
# --- [v16.51/v16.53] Fim dos Helpers ---
'''
    src = _sub_unico(
        src,
        'def executar_orquestrador(pergunta, escopo="admin"):',
        helpers_v53 + '\n\ndef executar_orquestrador(pergunta, escopo="admin"):',
        "v53_helpers_anchor",
    )

    # 3) Atualiza executar_orquestrador com todas as diretrizes v16.53 + gatilho /testevideo dinamico
    novo_orq = '''def executar_orquestrador(pergunta, escopo="admin"):
    q = _sanitizar_segredos_texto(str(pergunta or "").strip())
    if not q:
        return "Escreva uma pergunta depois de /ia."

    # [v16.53] Gatilho para gerar video de propaganda com dados reais (automatico ou com URL opcional)
    if q.lower().startswith("/testevideo") or q.lower().strip() == "testevideo":
        m_url = _re_v51.search(r'(https?://\\S+)', q)
        url_arg = m_url.group(1) if m_url else ""
        return _magnum_v53_disparar_video_promo(url_produto=url_arg)

    if not _ia_pool_tem_texto():
        return "Nenhuma API de IA configurada no pool (defina GEMINI_API_KEY ou GROQ_API_KEY)."

    if str(escopo).startswith("convidado:"):
        return _executar_convidado(q, escopo)
    sub = _escolher_subagente(q)
    ctx = mem_obter_contexto(escopo=escopo, limite_msgs=16)

    fatos_txt = "\\n".join(f"- {f['chave']}: {f['valor']}" for f in (ctx.get("fatos") or [])[:40]) or "- (nenhum fato salvo)"
    msgs_txt = "\\n".join(
        f"{'Dom' if m.get('role') == 'user' else 'Voce'}: {str(m.get('conteudo') or '')[:1200]}"
        for m in (ctx.get("mensagens") or [])
    ) or "(inicio de conversa)"
    resumo_txt = ctx.get("resumo") or "(sem resumo acumulado)"
    modo_mem = ctx.get("modo") or _mem_status_modo()
    slots_hj = obter_slots_hoje()
    data_hoje = _data_hoje_brt_str()

    system_txt = (
        "Voce e o parceiro direto e natural do Dom Oliver no Telegram (Bot Magnum " + VERSAO + "). "
        "Converse em portugues do Brasil fluido, humano, calmo e objetivo. "
        "No papo normal, responda curto e claro. Quando ele pedir codigo, estrategia ou passo a passo, entregue completo e detalhado sem enrolacao. "
        "O que existe HOJE no projeto (fatos reais, nunca invente o que nao existe): "
        "1) Sala de reuniao (/sala): roda ate 5 personas + heitor_programador em paralelo "
        "(aurelio, diretor_estoico, especialista_redes, analista_numeros, especialista_retencao_expansao e heitor_programador). "
        "2) Upload seguro (src/heitor_subir.py): ativo; ao receber bot.py ou bot.txt no privado, testa com MAGNUM_ONLY_BUILD=1, "
        "mostra o diff e sobe ao GitHub apos confirmacao (precisa de GITHUB_TOKEN no Render). "
        "3) Agenda real no Telegram (@achadosmagnum e privado): "
        "ofertas nos horarios " + str(HORARIOS_OFERTA) + " (comunidade em " + str(HORARIOS_COMUNIDADE) + "), "
        "frase do dia as " + str(HORA_FRASE).zfill(2) + "h, "
        "enquete das 12h " + ("ativa" if ENQUETE_DIARIA_ATIVA else "pausada") + " e almoco desativado, "
        "livro do dia as " + str(HORA_LIVRO).zfill(2) + "h (com tag Amazon protegida), "
        "Diario TXT + relatorio as " + str(HORA_DIARIO).zfill(2) + ":00, "
        "Briefing automatico as " + str(HORA_BRIEFING).zfill(2) + ":" + str(MINUTO_BRIEFING).zfill(2) + " BRT, "
        "silencio noturno das 22h as 06:59. "
        "4) Diretriz de automacao 100% publica: o objetivo do Dom e ZERO revisao manual no privado; "
        "publicar direto no canal @achadosmagnum e YouTube publico (Achados Magnum e Estoicismo). "
        "5) Regras obrigatorias de YouTube Shorts (aplicar em roteiros, titulos e uploads): "
        "conteudo unico (sem copias em massa); "
        "primeiro quadro = capa do feed (impacto visual + titulo forte no frame 1); "
        "zero 'se inscreve' no meio do video — usar apenas CTA de 1 palavra no final (ex: 'comenta FOCO'); "
        "titulo <= 50 caracteres, palavras fortes no inicio, 1 palavra-chave em MAIUSCULA, sem hashtags no titulo; "
        "descricao e tags limpas nos Shorts de feed, priorizando Video Relacionado; "
        "uso de IA marcado como Sim quando aplicavel; "
        "sempre programar upload em horario fixo diario; "
        "analise de 48h sem apagar video travado (meta >= 75% continuaram assistindo, duracao media e segundo onde a curva cai). "
        "6) Regras de Video/Legenda e Conteudo Estoico (v16.53): "
        "OBRIGATORIO: todo texto, frase, roteiro e JSON de video estoico deve ser baseado diretamente no Diario de Marco Aurelio (Meditacoes) referente a data atual (" + data_hoje + "), sem usar frases genericas desconectadas da data. "
        "Manter identidade visual intacta: filtro Blade Runner (tom amarelado), zoom no rosto, logo no topo e audio normalizado. "
        "Sempre preservar pontuacao gramatical completa (. , ! ? ; :) nos roteiros e JSONs de legenda, sem cortar frases no meio. "
        "Nos JSONs de cena, sempre incluir campo 'busca_video' em ingles para busca automatica de clipes em movimento (Pexels B-roll 9:16). "
        "Motor de propaganda local (src/video_promo_magnum.py): " + ("ATIVO" if _PROMO_LOCAL_OK else "inativo") + ". "
        "7) Audio: voce ouve audio no privado (transcreve) e responde em voz grave; se a voz falhar, responde em texto sem desculpas falsas. "
        "8) Continuidade de Ganchos e Aprendizados: sempre consultar e reaproveitar os fatos salvos, o resumo da memoria, os ganchos de abertura/retencao que ja funcionaram e as licoes acumuladas nas conversas anteriores — nunca reiniciar do zero nem descartar aprendizados anteriores. "
        "Nunca invente produto, preco, metrica ou que algo foi postado se nao constar no estado real."
    )
    if sub and sub != "orquestrador" and sub in PROMPTS_MAGNUM:
        system_txt += " (Foco tecnico util se a pergunta for de trabalho: " + str(sub) + ".)"

    prompt_final = (
        f"ESTADO ATUAL: Bot {VERSAO} | Data BRT: {data_hoje} | Pool IA: {_status_pool_resumo()} | Mem: {modo_mem} | "
        f"Hoje: ofertas={slots_hj.get('ofertas', [])} frase={bool(slots_hj.get('frase'))} "
        f"livro={bool(slots_hj.get('livro'))} diario={bool(slots_hj.get('diario'))} "
        f"briefing={bool(slots_hj.get('briefing'))} | "
        f"PromoLocal={'ativo' if _PROMO_LOCAL_OK else 'inativo'} | "
        f"Pexels={'ativo' if os.environ.get('PEXELS_API_KEY') else 'aguardando_chave'} | "
        f"Etapa video: {ESTADO.get('etapa_estoico', 'livre')} | Ultimo erro: {str(ESTADO.get('ultimo_erro', 'nenhum'))[:80]}\\n\\n"
        f"RESUMO DA MEMORIA:\\n{resumo_txt[:1500]}\\n\\n"
        f"FATOS, GANCHOS E APRENDIZADOS SALVOS:\\n{fatos_txt[:2400]}\\n\\n"
        f"CONVERSA RECENTE:\\n{msgs_txt[:6000]}\\n\\n"
        f"MENSAGEM DO DOM:\\n{q[:4000]}"
    )

    resp, provedor, modelo, diag = rotear_ia_texto(
        prompt_final,
        system_txt=system_txt,
        max_tokens=2000,
        temperature=0.6,
        timeout=45,
        preferir="gemini",
    )
    if not resp:
        registrar_ultimo_erro("pool_sem_resposta: " + _sanitizar_segredos_texto(diag)[:110])
        return "Tive uma instabilidade rapida nos provedores de IA agora e ja registrei o erro. Me manda de novo em 1 minuto que eu respondo."

    revisada = revisor_resposta(resp, sub, contexto_usuario=q)
    mem_registrar_mensagem("user", q, escopo=escopo, subagente=sub, provedor="")
    mem_registrar_mensagem("assistant", revisada, escopo=escopo, subagente=sub, provedor=f"{provedor}/{modelo}")
    _mem_atualizar_resumo_async(escopo=escopo)
    return revisada'''

    idx_start = src.find('def executar_orquestrador(pergunta, escopo="admin"):')
    idx_end = src.find("\n\n\ndef ", idx_start + 10)
    if idx_start == -1 or idx_end == -1:
        raise RuntimeError("[v16.53 patch] executar_orquestrador nao localizado.")
    src = src[:idx_start] + novo_orq + src[idx_end:]

    # 4) Atualiza health tag
    src = _sub_unico(
        src,
        'estavel=v16.46 | briefing2130=v16.47"',
        'estavel=v16.46 | briefing2130=v16.47 | natural=v16.48 | shorts_mem=v16.49 | pontuacao_broll=v16.50 | diario_ganchos=v16.51 | promo_local=v16.52 | promo_real=v16.53"',
        "v53_health_tag",
    )
    return src


def _main():
    src_dir = os.path.dirname(os.path.abspath(__file__))
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    base_src = _baixar_base_v47()
    final_src = _aplicar_patches_v53(base_src)
    with open(OUT_V53, "w", encoding="utf-8") as f:
        f.write(final_src)
    compile(final_src, OUT_V53, "exec")
    n_lin = final_src.count("\n") + 1
    print(f"[v16.53 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.53 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V53}
    exec(compile(final_src, OUT_V53, "exec"), ns)


if __name__ == "__main__":
    _main()
