# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-27-v16.0 (encadeado na base imutavel 0022b20)
# ==============================================================================
# Evolucao R$ 0 para Agente Orquestrador Multi-IA com Memoria Persistente:
#   - PILAR A (Orquestrador + 5 Subagentes + Revisor):
#       PROMPTS_MAGNUM separado do codigo, roteando entre:
#       curador_ofertas | copywriter_achados | diretor_estoico |
#       estrategista_receita | memoria_ops -> revisor deterministico
#       (bloqueia segredos, CONTAS_ISOLADAS, links/publi no LinkedIn e % >= 95).
#   - PILAR B (Pool de IAs 100% Gratuitas com Fallback Automatico):
#       1) Gemini -> 2) Groq (ja ativo no Render!) -> 3) OpenRouter :free ->
#       4) Cloudflare Workers AI -> 5) NVIDIA NIM.
#       Cooldown automatico em 429/503/timeout/401. Todas as chamadas de texto
#       existentes (copy Achados, roteiro Short, metadados Estoicismo e edicao)
#       passam a ter failover imediato para o pool!
#   - PILAR C (Memoria Eterna Compartilhada — Turso HTTP Hrana v2 API):
#       Zero deps extras (requests puro). Tabelas: magnum_mensagens,
#       magnum_resumos, magnum_fatos, magnum_kv (+ sync de historico/precos).
#       Sem TURSO_DATABASE_URL/TOKEN, opera em modo seguro tmp_fallback e faz
#       upgrade automatico assim que as variaveis forem adicionadas no Render.
#   - PILAR D (Leveza no Render Free 512 MB RAM):
#       Zero pacotes pip novos, contexto enxuto, sem LangChain/CrewAI/PyTorch.
#   - Novos comandos Admin no Telegram:
#       /pool | /ia <pergunta> | /lembrar <chave>=<valor> | /fatos |
#       /esquecer <chave> | /memoria (e texto livre sem "/" quando est_sug livre).
#   - Tudo do v15.18 (edge_wb_sync, ach_com=full_unificado, ach_tts=fix(0%),
#     ach_hook=4beat, ach_motion=kb24, logo pos-pi, CONTAS_ISOLADAS) INTACTO!
# ==============================================================================
import hashlib
import os
import subprocess
import sys
import urllib.request

BASE_COMMIT = "0022b20"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "3f6c21a5ea87ea290be55069fc2958c4e4749d25cee945a102b0af964d86e6af"
BASE_FILE = "/tmp/_magnum_v15_18_launcher.py"
OUT_V16_0 = "/tmp/bot_magnum_v16_0.py"


def _sub_unico(src, antigo, novo, rotulo):
    qtd = src.count(antigo)
    if qtd != 1:
        raise RuntimeError(f"[v16.0 patch] ancora '{rotulo}' encontrada {qtd}x (esperado 1)")
    return src.replace(antigo, novo, 1)


def _baixar_e_gerar_v15_18():
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Magnum-v16.0-Loader"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != BASE_SHA256:
        raise RuntimeError(f"[v16.0 boot] SHA-256 divergente da base {BASE_COMMIT}: {sha}")
    with open(BASE_FILE, "wb") as f:
        f.write(raw)
    env = dict(os.environ)
    env["MAGNUM_ONLY_BUILD"] = "1"
    proc = subprocess.run([sys.executable, BASE_FILE], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"[v16.0 boot] falha ao expandir base v15.18:\n{proc.stdout}\n{proc.stderr}")
    v15_18_path = "/tmp/bot_magnum_v15_18.py"
    if not os.path.exists(v15_18_path):
        raise RuntimeError("[v16.0 boot] arquivo expandido /tmp/bot_magnum_v15_18.py nao encontrado.")
    with open(v15_18_path, "r", encoding="utf-8") as f:
        return f.read()


BLOCO_V16_NUCLEO = r'''
# ==============================================================================
# NUCLEO v16.0 — ORQUESTRADOR MULTI-IA (R$ 0) + MEMORIA PERSISTENTE (TURSO HTTP)
# ==============================================================================
OPENROUTER_API_KEY = _limpar_aspas(os.environ.get("OPENROUTER_API_KEY", ""))
CF_ACCOUNT_ID = _limpar_aspas(os.environ.get("CF_ACCOUNT_ID", ""))
CF_API_TOKEN = _limpar_aspas(os.environ.get("CF_API_TOKEN", ""))
NVIDIA_API_KEY = _limpar_aspas(os.environ.get("NVIDIA_API_KEY", ""))
TURSO_DATABASE_URL = _limpar_aspas(os.environ.get("TURSO_DATABASE_URL", ""))
TURSO_AUTH_TOKEN = _limpar_aspas(os.environ.get("TURSO_AUTH_TOKEN", ""))

GROQ_TEXT_MODEL = _limpar_aspas(os.environ.get("GROQ_TEXT_MODEL", "")) or "llama-3.3-70b-versatile"
OPENROUTER_MODEL = _limpar_aspas(os.environ.get("OPENROUTER_MODEL", "")) or "openrouter/free"
CF_TEXT_MODEL = _limpar_aspas(os.environ.get("CF_TEXT_MODEL", "")) or "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
NVIDIA_MODEL = _limpar_aspas(os.environ.get("NVIDIA_MODEL", "")) or "meta/llama-3.3-70b-instruct"

ARQ_MEMORIA_LOCAL = "/tmp/magnum_memoria_local.json"
_AI_POOL_LOCK = threading.Lock()
_MEM_LOCK = threading.Lock()

_AI_POOL_ORDEM = ("gemini", "groq", "openrouter", "cloudflare", "nvidia")
_AI_POOL_ESTADO = {
    nome: {
        "cooldown_until": 0.0,
        "last_ok_ts": 0.0,
        "last_err": "",
        "last_model": "",
        "ok": 0,
        "fail": 0,
    }
    for nome in _AI_POOL_ORDEM
}

_MEM_ESTADO = {
    "schema_ok": False,
    "ultimo_modo": "tmp_fallback",
    "turso_cooldown_until": 0.0,
    "ultimo_erro": "",
    "resumo_em_execucao": False,
}

# REGEX para barrar vazamento de chaves/tokens em respostas de IA ou /lembrar
_RE_SEGREDOS_V16 = (
    re.compile(r"\bAIza[0-9A-Za-z\-_]{25,}\b"),
    re.compile(r"\bgsk_[0-9A-Za-z]{20,}\b"),
    re.compile(r"\bsk-or-[0-9A-Za-z\-_]{16,}\b"),
    re.compile(r"\bnvapi-[0-9A-Za-z\-_]{16,}\b"),
    re.compile(r"\bsk-[0-9A-Za-z]{24,}\b"),
    re.compile(r"\b\d{8,12}:[A-Za-z0-9_\-]{30,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{12,}\.[A-Za-z0-9_\-]{12,}\.[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{20,}"),
)

# ==============================================================================
# PILAR A — REGISTRO SEPARADO DE PROMPTS (ORQUESTRADOR + 5 SUBAGENTES + REVISOR)
# ==============================================================================
PROMPTS_MAGNUM = {
    "orquestrador": (
        "Voce e o Orquestrador do Bot Magnum. Escolha EXATAMENTE UM subagente especialista "
        "para responder ao pedido de Dom (dono do sistema, operando via Samsung Galaxy S24, "
        "orcamento R$ 0,00).\n"
        "Opcoes validas:\n"
        "- curador_ofertas: garimpo de produtos, preco, ticket >= R$ 59, Amazon/ML/Magalu/Loja do Mecanico.\n"
        "- copywriter_achados: roteiros Shorts, hooks, legendas, titulos, CTA e #publicidade de Achados Magnum.\n"
        "- diretor_estoico: conteudo/edicao/copy de Dom Oliver | Estoicismo (YouTube/IG/TikTok/LinkedIn sem link).\n"
        "- estrategista_receita: como ganhar dinheiro de forma independente em R$ 0, funil, crescimento, conversao.\n"
        "- memoria_ops: saude do bot, codigo, Render, GitHub, memoria, fatos, erros tecnicos e organizacao.\n"
        'Responda APENAS JSON valido: {"subagente":"<opcao>","objetivo":"<frase curta>"}'
    ),
    "curador_ofertas": (
        "Voce e o Subagente Curador de Ofertas do Achados Magnum (t.me/achadosmagnum).\n"
        "Regras duras: orcamento R$ 0,00; ticket minimo R$ 59,00; lojas Amazon, Mercado Livre, "
        "Magalu e Loja do Mecanico; NUNCA invente preco, desconto, cupom, frete gratis ou garantia. "
        "Diferencie fato medido de estimativa. Responda em Portugues-BR direto, pratico e conciso "
        "(max 12 linhas, ideal para ler no celular S24)."
    ),
    "copywriter_achados": (
        "Voce e o Subagente Copywriter do Achados Magnum (propaganda/afiliados).\n"
        "Regras duras: estrutura 4 atos (Gancho 0-3s -> Desejo -> Ancoragem em REAIS -> CTA + "
        "'Publicidade: link de afiliado'). NUNCA coloque % em preco (R$). NUNCA prometa milagre, "
        "estoque acabando ou desconto falso. Separe totalmente de Dom Oliver | Estoicismo. "
        "Responda em Portugues-BR direto e pronto para copiar."
    ),
    "diretor_estoico": (
        "Voce e o Subagente Diretor do canal Dom Oliver | Estoicismo.\n"
        "Regras duras: tom masculino, sobrio, firme e reflexivo; zero Achados/propaganda aqui; "
        "no LinkedIn (6.554 seguidores) e PROIBIDO #publicidade e link externo no corpo do post. "
        "Priorize retencao nos 3 primeiros segundos e compartilhamentos. "
        "Responda em Portugues-BR objetivo e pronto para executar."
    ),
    "estrategista_receita": (
        "Voce e o Subagente Estrategista de Receita do Magnum (meta: monetizacao independente em R$ 0,00).\n"
        "Regras duras: seja honesto (nao existe dinheiro magico sem trafego e oferta que converte); "
        "proponha alavancas reais usando os canais ativos de Dom (Telegram/WhatsApp/YT/IG/TikTok/LinkedIn). "
        "Marque fatos como [MEDIDO] e suposicoes como [ESTIMATIVA]. "
        "Responda em Portugues-BR com no maximo 3 proximas acoes concretas."
    ),
    "memoria_ops": (
        "Voce e o Subagente de Operacoes e Memoria do Bot Magnum (Render Free 512 MB RAM, GitHub, "
        "pool multi-IA gratuito e Turso). Seja tecnico, claro, honesto sobre limitacoes e nunca "
        "exiba segredos, tokens ou senhas. Responda em Portugues-BR enxuto."
    ),
    "revisor": (
        "Revisor deterministico: remove segredos/tokens, bloqueia CONTAS_ISOLADAS, "
        "alerta sobre #publicidade/links no LinkedIn e barra % >= 95 em copy de ofertas."
    ),
}

_SUBAGENTES_VALIDOS = (
    "curador_ofertas",
    "copywriter_achados",
    "diretor_estoico",
    "estrategista_receita",
    "memoria_ops",
)


def _sanitizar_segredos_texto(texto):
    s = _mascarar_segredo(str(texto or ""))
    for rx in _RE_SEGREDOS_V16:
        s = rx.sub("[OCULTO]", s)
    return s


def _parece_segredo(texto):
    s = str(texto or "")
    for rx in _RE_SEGREDOS_V16:
        if rx.search(s):
            return True
    low = s.lower()
    if any(p in low for p in ("api_key=", "auth_token=", "client_secret=", "refresh_token=", "senha=", "password=")):
        return True
    return False


def _strip_json_fences(texto):
    s = str(texto or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*```$", "", s)
    return s.strip()


# ==============================================================================
# PILAR B — POOL DE IAs 100% GRATUITAS (GEMINI -> GROQ -> OPENROUTER -> CF -> NIM)
# ==============================================================================
def _provedor_configurado(nome):
    if nome == "gemini":
        return bool(GEMINI_API_KEY)
    if nome == "groq":
        return bool(GROQ_API_KEY)
    if nome == "openrouter":
        return bool(OPENROUTER_API_KEY)
    if nome == "cloudflare":
        return bool(CF_ACCOUNT_ID and CF_API_TOKEN)
    if nome == "nvidia":
        return bool(NVIDIA_API_KEY)
    return False


def _ia_pool_tem_texto():
    return any(_provedor_configurado(n) for n in _AI_POOL_ORDEM)


def _ia_pool_ativos_qtd():
    return sum(1 for n in _AI_POOL_ORDEM if _provedor_configurado(n))


def _provedor_modelos(nome):
    if nome == "groq":
        m = [GROQ_TEXT_MODEL, "llama-3.1-8b-instant"]
        return list(dict.fromkeys(x for x in m if x))
    if nome == "openrouter":
        m = [OPENROUTER_MODEL, "meta-llama/llama-3.3-70b-instruct:free"]
        return list(dict.fromkeys(x for x in m if x))
    if nome == "cloudflare":
        m = [CF_TEXT_MODEL, "@cf/meta/llama-3.1-8b-instruct"]
        return list(dict.fromkeys(x for x in m if x))
    if nome == "nvidia":
        m = [NVIDIA_MODEL, "meta/llama-3.1-8b-instruct"]
        return list(dict.fromkeys(x for x in m if x))
    return []


def _provedor_endpoint(nome):
    if nome == "groq":
        return "https://api.groq.com/openai/v1/chat/completions", GROQ_API_KEY, {}
    if nome == "openrouter":
        return (
            "https://openrouter.ai/api/v1/chat/completions",
            OPENROUTER_API_KEY,
            {"HTTP-Referer": "https://github.com/domolivermagnum/bot-magnum-", "X-Title": "Bot Magnum"},
        )
    if nome == "cloudflare":
        return (
            f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/ai/v1/chat/completions",
            CF_API_TOKEN,
            {},
        )
    if nome == "nvidia":
        return "https://integrate.api.nvidia.com/v1/chat/completions", NVIDIA_API_KEY, {}
    return "", "", {}


def _pool_registrar_ok(nome, modelo):
    with _AI_POOL_LOCK:
        st = _AI_POOL_ESTADO[nome]
        st["ok"] += 1
        st["last_ok_ts"] = time.time()
        st["last_err"] = ""
        st["last_model"] = str(modelo or "")
        st["cooldown_until"] = 0.0


def _pool_registrar_erro(nome, motivo, cooldown_seg=180):
    with _AI_POOL_LOCK:
        st = _AI_POOL_ESTADO[nome]
        st["fail"] += 1
        st["last_err"] = _sanitizar_segredos_texto(motivo)[:120]
        st["cooldown_until"] = max(st["cooldown_until"], time.time() + max(0, int(cooldown_seg)))


def _pool_em_cooldown(nome):
    if nome == "gemini" and time.time() < ESTADO.get("gemini_cooldown_until", 0.0):
        return True
    with _AI_POOL_LOCK:
        return time.time() < _AI_POOL_ESTADO[nome]["cooldown_until"]


def _chamar_openai_compat(nome, prompt_txt, system_txt="", max_tokens=260, temperature=0.5, timeout=28, response_json=False):
    url, key, extra_headers = _provedor_endpoint(nome)
    if not url or not key:
        return None, f"{nome}_sem_chave", ""
    modelos = _provedor_modelos(nome)
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    headers.update(extra_headers)
    messages = []
    sys_final = (system_txt or "").strip()
    if response_json:
        aviso_json = "Responda APENAS JSON valido, sem markdown e sem texto extra."
        sys_final = f"{sys_final}\n{aviso_json}".strip() if sys_final else aviso_json
    if sys_final:
        messages.append({"role": "system", "content": sys_final})
    messages.append({"role": "user", "content": str(prompt_txt or "")})

    ultimo_mot = f"{nome}_sem_resposta"
    for mod in modelos:
        payload = {
            "model": mod,
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": float(temperature),
        }
        usar_rf = bool(response_json and nome == "groq")
        for tentativa in range(2):
            if usar_rf and tentativa == 0:
                payload["response_format"] = {"type": "json_object"}
            else:
                payload.pop("response_format", None)
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=timeout)
                if r.status_code == 200:
                    data = r.json()
                    choices = data.get("choices") or []
                    msg = (choices[0].get("message") or {}) if choices else {}
                    txt = str(msg.get("content") or "").strip()
                    if txt:
                        if response_json:
                            txt = _strip_json_fences(txt)
                        _pool_registrar_ok(nome, mod)
                        return txt, "ok", mod
                    ultimo_mot = f"{nome}_vazio"
                    break
                if r.status_code == 429:
                    _pool_registrar_erro(nome, f"HTTP 429 ({mod})", cooldown_seg=900)
                    return None, f"{nome}_429", mod
                if r.status_code in (401, 403):
                    _pool_registrar_erro(nome, f"HTTP {r.status_code}", cooldown_seg=3600)
                    return None, f"{nome}_{r.status_code}", mod
                if r.status_code == 400 and usar_rf and tentativa == 0 and "response_format" in (r.text or "").lower():
                    usar_rf = False
                    continue
                if r.status_code in (500, 502, 503, 504):
                    ultimo_mot = f"HTTP {r.status_code} ({mod})"
                    _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=180)
                    break
                ultimo_mot = f"HTTP {r.status_code} ({mod})"
                break
            except Exception as exc:
                ultimo_mot = _sanitizar_segredos_texto(exc)[:90]
                _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=180)
                return None, f"{nome}_exc:{ultimo_mot}", mod
    _pool_registrar_erro(nome, ultimo_mot, cooldown_seg=300)
    return None, ultimo_mot, (modelos[0] if modelos else "")


def rotear_ia_texto(
    prompt_txt,
    system_txt="",
    max_tokens=260,
    temperature=0.5,
    timeout=28,
    response_json=False,
    modelos_override=None,
    retries_transiente=0,
    preferir=None,
):
    ordem = list(_AI_POOL_ORDEM)
    if preferir and preferir in ordem:
        ordem.remove(preferir)
        ordem.insert(0, preferir)

    erros = []
    for nome in ordem:
        if not _provedor_configurado(nome):
            continue
        if _pool_em_cooldown(nome):
            erros.append(f"{nome}:cooldown")
            continue
        if nome == "gemini":
            prompt_gem = f"{system_txt.strip()}\n\n{prompt_txt}" if system_txt and system_txt.strip() else str(prompt_txt or "")
            txt, mot = _chamar_gemini_com_diag(
                prompt_gem,
                max_tokens=max_tokens,
                temperature=temperature,
                inline_audio_path=None,
                timeout=timeout,
                response_json=response_json,
                modelos_override=modelos_override,
                retries_transiente=retries_transiente,
            )
            if txt:
                if response_json:
                    txt = _strip_json_fences(txt)
                mod_g = (modelos_override[0] if modelos_override else "gemini-4-hydrogen")
                _pool_registrar_ok("gemini", mod_g)
                return txt, "gemini", mod_g, "ok"
            cd = 900 if "429" in str(mot) else (3600 if ("401" in str(mot) or "403" in str(mot)) else 180)
            _pool_registrar_erro("gemini", mot, cooldown_seg=cd)
            erros.append(f"gemini:{mot}")
            continue

        txt, mot, mod_usado = _chamar_openai_compat(
            nome,
            prompt_txt,
            system_txt=system_txt,
            max_tokens=max_tokens,
            temperature=temperature,
            timeout=timeout,
            response_json=response_json,
        )
        if txt:
            return txt, nome, mod_usado, "ok"
        erros.append(f"{nome}:{mot}")

    return None, "nenhum", "", (" | ".join(erros) or "pool_vazio")


def _status_pool_texto():
    agora = time.time()
    linhas = []
    for nome in _AI_POOL_ORDEM:
        conf = _provedor_configurado(nome)
        with _AI_POOL_LOCK:
            st = dict(_AI_POOL_ESTADO[nome])
        if not conf:
            linhas.append(f"• {nome}: off (sem chave)")
            continue
        cd = int(max(0, st["cooldown_until"] - agora))
        if nome == "gemini":
            cd = max(cd, int(max(0, ESTADO.get("gemini_cooldown_until", 0.0) - agora)))
        estado_s = f"cooldown {cd}s" if cd > 0 else "pronto"
        mod_s = f" | mod={st['last_model']}" if st["last_model"] else ""
        err_s = f" | err={st['last_err'][:40]}" if st["last_err"] and cd > 0 else ""
        linhas.append(f"• {nome}: {estado_s} | ok={st['ok']} fail={st['fail']}{mod_s}{err_s}")
    return "\n".join(linhas)


def _status_pool_resumo():
    partes = []
    for nome in _AI_POOL_ORDEM:
        if not _provedor_configurado(nome):
            continue
        cd = _pool_em_cooldown(nome)
        partes.append(f"{nome}:{'cd' if cd else 'ok'}")
    return ",".join(partes) if partes else "nenhum"


# ==============================================================================
# PILAR C — MEMORIA ETERNA COMPARTILHADA (TURSO HRANA v2 HTTP + FALLBACK /tmp)
# ==============================================================================
def _turso_http_url():
    u = (TURSO_DATABASE_URL or "").strip().rstrip("/")
    if not u:
        return ""
    if u.startswith("libsql://"):
        return "https://" + u[len("libsql://"):]
    if u.startswith("http://") or u.startswith("https://"):
        return u
    return "https://" + u


def _turso_configurado():
    return bool(_turso_http_url() and TURSO_AUTH_TOKEN)


def _hrana_arg(val):
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": "1" if val else "0"}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    return {"type": "text", "value": str(val)}


def _hrana_valor_saida(cell):
    if not isinstance(cell, dict):
        return cell
    tp = cell.get("type")
    if tp == "null":
        return None
    v = cell.get("value")
    if tp == "integer" and v is not None:
        try:
            return int(v)
        except Exception:
            return v
    if tp == "float" and v is not None:
        try:
            return float(v)
        except Exception:
            return v
    return v


def _turso_executar(statements, timeout=12):
    base = _turso_http_url()
    if not base or not TURSO_AUTH_TOKEN:
        return None, "turso_nao_configurado"
    if time.time() < _MEM_ESTADO.get("turso_cooldown_until", 0.0):
        return None, "turso_cooldown"
    reqs = []
    for item in statements:
        if isinstance(item, str):
            sql, params = item, ()
        else:
            sql, params = item
        stmt = {"sql": sql}
        if params:
            stmt["args"] = [_hrana_arg(p) for p in params]
        reqs.append({"type": "execute", "stmt": stmt})
    reqs.append({"type": "close"})
    try:
        r = requests.post(
            f"{base}/v2/pipeline",
            headers={"Authorization": f"Bearer {TURSO_AUTH_TOKEN}", "Content-Type": "application/json"},
            json={"requests": reqs},
            timeout=timeout,
        )
        if r.status_code != 200:
            mot = f"HTTP {r.status_code}"
            _MEM_ESTADO["ultimo_erro"] = mot
            _MEM_ESTADO["ultimo_modo"] = "turso_erro"
            _MEM_ESTADO["turso_cooldown_until"] = time.time() + 60
            return None, mot
        data = r.json()
        res_list = data.get("results") or []
        saidas = []
        for entry in res_list[:-1]:
            if entry.get("type") != "ok":
                err_msg = str((entry.get("error") or {}).get("message") or "hrana_err")[:100]
                _MEM_ESTADO["ultimo_erro"] = _sanitizar_segredos_texto(err_msg)
                _MEM_ESTADO["ultimo_modo"] = "turso_erro"
                _MEM_ESTADO["turso_cooldown_until"] = time.time() + 60
                return None, err_msg
            res = ((entry.get("response") or {}).get("result") or {})
            cols = [c.get("name") for c in (res.get("cols") or [])]
            rows = []
            for row in (res.get("rows") or []):
                rows.append({cols[i]: _hrana_valor_saida(row[i]) for i in range(min(len(cols), len(row)))})
            saidas.append(rows)
        _MEM_ESTADO["ultimo_erro"] = ""
        _MEM_ESTADO["ultimo_modo"] = "turso_ok"
        return saidas, "ok"
    except Exception as exc:
        mot = _sanitizar_segredos_texto(exc)[:90]
        _MEM_ESTADO["ultimo_erro"] = mot
        _MEM_ESTADO["ultimo_modo"] = "turso_erro"
        _MEM_ESTADO["turso_cooldown_until"] = time.time() + 60
        return None, mot


def _mem_local_carregar():
    return _ler_json(ARQ_MEMORIA_LOCAL, {"mensagens": [], "resumos": {}, "fatos": {}, "kv": {}, "seq": 0})


def _mem_local_salvar(dados):
    _salvar_json(ARQ_MEMORIA_LOCAL, dados)


def _mem_init_schema():
    if not _turso_configurado():
        _MEM_ESTADO["ultimo_modo"] = "tmp_fallback"
        _mem_seed_fatos_padrao()
        return False
    ddl = [
        (
            "CREATE TABLE IF NOT EXISTS magnum_mensagens ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, escopo TEXT NOT NULL, role TEXT NOT NULL, "
            "subagente TEXT, provedor TEXT, conteudo TEXT NOT NULL, ts REAL NOT NULL)"
        ),
        (
            "CREATE TABLE IF NOT EXISTS magnum_resumos ("
            "escopo TEXT PRIMARY KEY, resumo TEXT NOT NULL, msgs_contadas INTEGER NOT NULL, atualizado_em REAL NOT NULL)"
        ),
        (
            "CREATE TABLE IF NOT EXISTS magnum_fatos ("
            "chave TEXT PRIMARY KEY, valor TEXT NOT NULL, categoria TEXT NOT NULL, atualizado_em REAL NOT NULL)"
        ),
        (
            "CREATE TABLE IF NOT EXISTS magnum_kv ("
            "chave TEXT PRIMARY KEY, valor_json TEXT NOT NULL, atualizado_em REAL NOT NULL)"
        ),
    ]
    res, mot = _turso_executar(ddl, timeout=15)
    if res is not None:
        _MEM_ESTADO["schema_ok"] = True
        _MEM_ESTADO["ultimo_modo"] = "turso_ok"
        _mem_seed_fatos_padrao()
        _mem_hidratar_arquivos_criticos()
        return True
    _MEM_ESTADO["ultimo_erro"] = mot
    return False


def _mem_status_modo():
    if not _turso_configurado():
        return "tmp_fallback"
    return _MEM_ESTADO.get("ultimo_modo") or "turso_pendente"


def _mem_garantir_schema():
    if _turso_configurado() and not _MEM_ESTADO.get("schema_ok"):
        _mem_init_schema()


def mem_salvar_fato(chave, valor, categoria="geral"):
    ch = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", str(chave or "").strip().lower()).strip("_")[:60]
    vl = _sanitizar_segredos_texto(str(valor or "").strip())[:500]
    cat = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(categoria or "geral").strip().lower())[:30] or "geral"
    if not ch or not vl:
        return False, "chave_ou_valor_vazio"
    if _parece_segredo(valor):
        return False, "bloqueado_parece_segredo"
    agora = time.time()
    _mem_garantir_schema()
    if _turso_configurado():
        res, _ = _turso_executar([
            (
                "INSERT INTO magnum_fatos (chave, valor, categoria, atualizado_em) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor, categoria=excluded.categoria, atualizado_em=excluded.atualizado_em",
                (ch, vl, cat, agora),
            )
        ])
        if res is not None:
            return True, "turso_ok"
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        loc.setdefault("fatos", {})[ch] = {"chave": ch, "valor": vl, "categoria": cat, "atualizado_em": agora}
        _mem_local_salvar(loc)
    return True, "tmp_fallback"


def mem_remover_fato(chave):
    ch = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", str(chave or "").strip().lower()).strip("_")[:60]
    if not ch:
        return False
    _mem_garantir_schema()
    if _turso_configurado():
        res, _ = _turso_executar([("DELETE FROM magnum_fatos WHERE chave = ?", (ch,))])
        if res is not None:
            return True
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        fatos = loc.setdefault("fatos", {})
        ex = ch in fatos
        fatos.pop(ch, None)
        _mem_local_salvar(loc)
        return ex


def mem_listar_fatos(limite=20):
    _mem_garantir_schema()
    if _turso_configurado():
        res, _ = _turso_executar([
            ("SELECT chave, valor, categoria, atualizado_em FROM magnum_fatos ORDER BY atualizado_em DESC LIMIT ?", (int(limite),))
        ])
        if res is not None:
            return res[0]
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        itens = list((loc.get("fatos") or {}).values())
    itens.sort(key=lambda x: x.get("atualizado_em", 0), reverse=True)
    return itens[: int(limite)]


def _mem_seed_fatos_padrao():
    if mem_listar_fatos(limite=1):
        return
    seeds = (
        ("orcamento", "R$ 0,00 estrito — usar apenas tiers gratuitos sem cartao", "regras"),
        ("dispositivo", "Samsung Galaxy S24 (Android / Opera GX)", "perfil"),
        ("canais_separados", "Dom Oliver | Estoicismo vs Achados Magnum (t.me/achadosmagnum) nunca misturados", "marca"),
        ("linkedin_regra", "LinkedIn (6.554 seguidores) SOMENTE Estoicismo; zero #publicidade e zero link externo no corpo", "marca"),
        ("contas_isoladas", "Bloquear dom.oliver_7, adrianomotosdeoli8, adrianomotosdeoliveira", "seguranca"),
    )
    for ch, vl, cat in seeds:
        mem_salvar_fato(ch, vl, cat)


def mem_registrar_mensagem(role, conteudo, escopo="admin", subagente="", provedor=""):
    txt = _sanitizar_segredos_texto(str(conteudo or "").strip())[:1800]
    if not txt:
        return
    agora = time.time()
    _mem_garantir_schema()
    if _turso_configurado():
        res, _ = _turso_executar([
            (
                "INSERT INTO magnum_mensagens (escopo, role, subagente, provedor, conteudo, ts) VALUES (?, ?, ?, ?, ?, ?)",
                (escopo, role, subagente or "", provedor or "", txt, agora),
            ),
            (
                "DELETE FROM magnum_mensagens WHERE escopo = ? AND id NOT IN ("
                "SELECT id FROM magnum_mensagens WHERE escopo = ? ORDER BY id DESC LIMIT 60)",
                (escopo, escopo),
            ),
        ])
        if res is not None:
            return
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        seq = int(loc.get("seq", 0)) + 1
        loc["seq"] = seq
        msgs = loc.setdefault("mensagens", [])
        msgs.append({
            "id": seq, "escopo": escopo, "role": role,
            "subagente": subagente or "", "provedor": provedor or "",
            "conteudo": txt, "ts": agora,
        })
        loc["mensagens"] = msgs[-60:]
        _mem_local_salvar(loc)


def mem_obter_contexto(escopo="admin", limite_msgs=8):
    _mem_garantir_schema()
    msgs, resumo, msgs_contadas = [], "", 0
    if _turso_configurado():
        res, _ = _turso_executar([
            (
                "SELECT id, role, subagente, provedor, conteudo, ts FROM magnum_mensagens "
                "WHERE escopo = ? ORDER BY id DESC LIMIT ?",
                (escopo, int(limite_msgs)),
            ),
            ("SELECT resumo, msgs_contadas FROM magnum_resumos WHERE escopo = ?", (escopo,)),
            ("SELECT COUNT(*) AS qtd FROM magnum_mensagens WHERE escopo = ?", (escopo,)),
        ])
        if res is not None:
            msgs = list(reversed(res[0]))
            if res[1]:
                resumo = str(res[1][0].get("resumo") or "")
                msgs_contadas = int(res[1][0].get("msgs_contadas") or 0)
            total = int(res[2][0].get("qtd") or 0) if res[2] else len(msgs)
            fatos = mem_listar_fatos(limite=20)
            return {"mensagens": msgs, "resumo": resumo, "msgs_contadas": msgs_contadas, "total_msgs": total, "fatos": fatos, "modo": "turso_ok"}
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        todas = [m for m in (loc.get("mensagens") or []) if m.get("escopo", "admin") == escopo]
        msgs = todas[-int(limite_msgs):]
        r_obj = (loc.get("resumos") or {}).get(escopo) or {}
        resumo = str(r_obj.get("resumo") or "")
        msgs_contadas = int(r_obj.get("msgs_contadas") or 0)
        total = len(todas)
    fatos = mem_listar_fatos(limite=20)
    return {"mensagens": msgs, "resumo": resumo, "msgs_contadas": msgs_contadas, "total_msgs": total, "fatos": fatos, "modo": _mem_status_modo()}


def _mem_salvar_resumo(escopo, resumo_txt, total_msgs):
    res_limpo = _sanitizar_segredos_texto(str(resumo_txt or "").strip())[:900]
    agora = time.time()
    if _turso_configurado():
        res, _ = _turso_executar([
            (
                "INSERT INTO magnum_resumos (escopo, resumo, msgs_contadas, atualizado_em) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(escopo) DO UPDATE SET resumo=excluded.resumo, msgs_contadas=excluded.msgs_contadas, atualizado_em=excluded.atualizado_em",
                (escopo, res_limpo, int(total_msgs), agora),
            )
        ])
        if res is not None:
            return
    with _MEM_LOCK:
        loc = _mem_local_carregar()
        loc.setdefault("resumos", {})[escopo] = {"resumo": res_limpo, "msgs_contadas": int(total_msgs), "atualizado_em": agora}
        _mem_local_salvar(loc)


def _mem_atualizar_resumo_async(escopo="admin"):
    if _MEM_ESTADO.get("resumo_em_execucao") or not _ia_pool_tem_texto():
        return
    ctx = mem_obter_contexto(escopo=escopo, limite_msgs=12)
    if ctx["total_msgs"] - ctx["msgs_contadas"] < 10:
        return
    _MEM_ESTADO["resumo_em_execucao"] = True
    def _worker():
        try:
            hist = "\n".join(f"{m['role']}: {str(m['conteudo'])[:220]}" for m in ctx["mensagens"])
            prompt = (
                "Resuma de forma factual (max 6 topicos curtos em Portugues-BR, sem inventar nada e sem segredos) "
                "os assuntos, decisoes e pendencias abaixo.\n"
                f"RESUMO ANTERIOR: {ctx['resumo'] or 'nenhum'}\n\n"
                f"MENSAGENS RECENTES:\n{hist}"
            )
            novo, _, _, _ = rotear_ia_texto(prompt, max_tokens=200, temperature=0.2, timeout=22)
            if novo:
                _mem_salvar_resumo(escopo, novo, ctx["total_msgs"])
        finally:
            _MEM_ESTADO["resumo_em_execucao"] = False
    threading.Thread(target=_worker, daemon=True).start()


def mem_kv_set(chave, obj):
    if not _turso_configurado():
        return False
    try:
        payload = json.dumps(obj, ensure_ascii=False)
        if len(payload) > 120000:
            return False
        res, _ = _turso_executar([
            (
                "INSERT INTO magnum_kv (chave, valor_json, atualizado_em) VALUES (?, ?, ?) "
                "ON CONFLICT(chave) DO UPDATE SET valor_json=excluded.valor_json, atualizado_em=excluded.atualizado_em",
                (str(chave)[:60], payload, time.time()),
            )
        ])
        return res is not None
    except Exception:
        return False


def mem_kv_get(chave, padrao=None):
    if not _turso_configurado():
        return padrao
    res, _ = _turso_executar([("SELECT valor_json FROM magnum_kv WHERE chave = ?", (str(chave)[:60],))])
    if res and res[0]:
        try:
            return json.loads(res[0][0]["valor_json"])
        except Exception:
            return padrao
    return padrao


def _mem_sync_kv_async(chave, dados):
    if not _turso_configurado():
        return
    threading.Thread(target=mem_kv_set, args=(chave, dados), daemon=True).start()


def _mem_hidratar_arquivos_criticos():
    if not _turso_configurado():
        return
    pares = (("historico_ofertas", ARQ_HISTORICO), ("precos_historico", ARQ_PRECOS))
    for chave, arq in pares:
        if not os.path.exists(arq):
            val = mem_kv_get(chave, None)
            if isinstance(val, dict) and val:
                _salvar_json(arq, val)


def _mem_boot_init():
    try:
        _mem_init_schema()
    except Exception as exc:
        _MEM_ESTADO["ultimo_erro"] = _sanitizar_segredos_texto(exc)[:90]


# ==============================================================================
# PILAR A — ORQUESTRADOR -> SUBAGENTE ESPECIALISTA -> REVISOR DETERMINISTICO
# ==============================================================================
def _rotear_subagente_deterministico(texto):
    low = str(texto or "").lower()
    if any(k in low for k in ("estoic", "linkedin", "marcus", "marco aurelio", "seneca", "epicteto", "logo", "punch", "ouro solar")):
        return "diretor_estoico"
    if any(k in low for k in ("short", "roteiro", "legenda", "hook", "gancho", "copy", "titulo", "comentario fixado", "publicidade")):
        return "copywriter_achados"
    if any(k in low for k in ("oferta", "garimpo", "amazon", "mercado livre", "magalu", "loja do mecanico", "preco", "desconto", "produto")):
        return "curador_ofertas"
    if any(k in low for k in ("dinheiro", "monetiz", "receita", "lucro", "afiliad", "vender", "comissao", "crescer", "audiencia", "clique", "conversao", "funil")):
        return "estrategista_receita"
    if any(k in low for k in ("render", "github", "erro", "bug", "pool", "memoria", "turso", "groq", "gemini", "api", "codigo", "deploy", "ram", "bot")):
        return "memoria_ops"
    return ""


def _escolher_subagente(texto):
    rapido = _rotear_subagente_deterministico(texto)
    if rapido:
        return rapido
    if _ia_pool_tem_texto():
        raw, _, _, _ = rotear_ia_texto(
            f"Pedido do usuario: {str(texto)[:500]}",
            system_txt=PROMPTS_MAGNUM["orquestrador"],
            max_tokens=90,
            temperature=0.0,
            timeout=15,
            response_json=True,
        )
        if raw:
            try:
                m = re.search(r"\{.*\}", raw, re.DOTALL)
                obj = json.loads(m.group(0) if m else raw)
                cand = str(obj.get("subagente") or "").strip().lower()
                if cand in _SUBAGENTES_VALIDOS:
                    return cand
            except Exception:
                pass
    return "estrategista_receita"


def revisor_resposta(texto, subagente, contexto_usuario=""):
    out = _sanitizar_segredos_texto(str(texto or "").strip())
    avisos = []

    for conta in sorted(CONTAS_ISOLADAS):
        if conta.lower() in out.lower():
            out = re.sub(re.escape(conta), "[CONTA_ISOLADA_BLOQUEADA]", out, flags=re.IGNORECASE)
            avisos.append("conta isolada bloqueada")

    low_u = str(contexto_usuario or "").lower()
    if subagente == "diretor_estoico" and "linkedin" in low_u:
        if "#publicidade" in out.lower():
            out = re.sub(r"#publicidade\b", "", out, flags=re.IGNORECASE)
            avisos.append("#publicidade removida (regra LinkedIn)")
        if re.search(r"https?://", out):
            avisos.append("evite link externo no corpo do LinkedIn (coloque no 1º comentario)")

    if subagente in ("copywriter_achados", "curador_ofertas"):
        pcts = []
        for m in re.findall(r"(\d{1,5}(?:[.,]\d{1,2})?)\s*(?:%|por\s+cento\b)", out, flags=re.IGNORECASE):
            try:
                pcts.append(float(m.replace(".", "").replace(",", ".")))
            except Exception:
                pass
        if any(v >= 95 for v in pcts):
            avisos.append("conferir percentual >= 95% antes de publicar")

    if avisos:
        out += "\n\n[Revisor: " + " | ".join(dict.fromkeys(avisos)) + "]"
    return out


def executar_orquestrador(pergunta, escopo="admin"):
    q = _sanitizar_segredos_texto(str(pergunta or "").strip())
    if not q:
        return "Escreva uma pergunta depois de /ia."
    if not _ia_pool_tem_texto():
        return "Nenhuma API de IA configurada no pool (defina GEMINI_API_KEY ou GROQ_API_KEY)."

    sub = _escolher_subagente(q)
    ctx = mem_obter_contexto(escopo=escopo, limite_msgs=8)

    fatos_txt = "\n".join(f"- {f['chave']}: {f['valor']}" for f in (ctx.get("fatos") or [])[:20]) or "- (nenhum fato salvo)"
    msgs_txt = "\n".join(
        f"{'Dom' if m.get('role') == 'user' else 'Magnum'}: {str(m.get('conteudo') or '')[:320]}"
        for m in (ctx.get("mensagens") or [])
    ) or "(inicio de conversa)"
    resumo_txt = ctx.get("resumo") or "(sem resumo acumulado)"
    modo_mem = ctx.get("modo") or _mem_status_modo()

    prompt_final = (
        f"CONTEXTO DO SISTEMA: Bot Magnum {VERSAO} | Pool IA: {_status_pool_resumo()} | Memoria: {modo_mem} | "
        f"Etapa video: {ESTADO.get('etapa_estoico', 'livre')} | Ultimo erro: {str(ESTADO.get('ultimo_erro', 'nenhum'))[:80]}\n\n"
        f"RESUMO CONTINUO:\n{resumo_txt[:800]}\n\n"
        f"FATOS DE LONGO PRAZO:\n{fatos_txt[:1200]}\n\n"
        f"HISTORICO RECENTE:\n{msgs_txt[:1800]}\n\n"
        f"PEDIDO ATUAL DE DOM:\n{q[:1500]}"
    )

    resp, provedor, modelo, diag = rotear_ia_texto(
        prompt_final,
        system_txt=PROMPTS_MAGNUM[sub],
        max_tokens=560,
        temperature=0.45,
        timeout=35,
    )
    if not resp:
        return f"Pool de IAs indisponivel agora ({_sanitizar_segredos_texto(diag)[:160]}). Veja /pool."

    revisada = revisor_resposta(resp, sub, contexto_usuario=q)
    mem_registrar_mensagem("user", q, escopo=escopo, subagente=sub, provedor="")
    mem_registrar_mensagem("assistant", revisada, escopo=escopo, subagente=sub, provedor=f"{provedor}/{modelo}")
    _mem_atualizar_resumo_async(escopo=escopo)

    rodape = f"\n\n[{sub} | {provedor}/{modelo} | mem={modo_mem}]"
    return revisada + rodape


def _enviar_privado_longo(texto):
    s = _sanitizar_segredos_texto(str(texto or ""))
    while s:
        if len(s) <= 3800:
            enviar_mensagem_privada(s, parse_mode=None)
            break
        corte = s.rfind("\n", 0, 3800)
        if corte < 1000:
            corte = 3800
        enviar_mensagem_privada(s[:corte], parse_mode=None)
        s = s[corte:].lstrip("\n")
'''


def _aplicar_patches_v16_0(src):
    # 1. Versao
    src = _sub_unico(
        src,
        'VERSAO = "2026-12-26-v15.18"',
        'VERSAO = "2026-12-27-v16.0"',
        "VERSAO",
    )

    # 2. Mascarar novos segredos em _mascarar_segredo
    src = _sub_unico(
        src,
        "        TIKTOK_ACHADOS_REFRESH_TOKEN,\n    ):",
        "        TIKTOK_ACHADOS_REFRESH_TOKEN,\n"
        "        OPENROUTER_API_KEY,\n"
        "        CF_API_TOKEN,\n"
        "        NVIDIA_API_KEY,\n"
        "        TURSO_AUTH_TOKEN,\n"
        "        TURSO_DATABASE_URL,\n    ):",
        "mascarar_segredo_v16",
    )

    # 3. Injetar nucleo v16.0 logo apos _mascarar_segredo
    src = _sub_unico(
        src,
        "def _registrar_midia_temporaria(caminho_mp4, ttl_seg=900):",
        BLOCO_V16_NUCLEO + "\n\ndef _registrar_midia_temporaria(caminho_mp4, ttl_seg=900):",
        "injetar_nucleo_v16",
    )

    # 4. Sync KV opcional em registrar_oferta_historico
    src = _sub_unico(
        src,
        '    _salvar_json(ARQ_HISTORICO, dados)\n\n\ndef registrar_semanal(loja, erro=None):',
        '    _salvar_json(ARQ_HISTORICO, dados)\n'
        '    _mem_sync_kv_async("historico_ofertas", dados)\n\n\n'
        'def registrar_semanal(loja, erro=None):',
        "sync_kv_historico",
    )

    # 5. Rotear chamar_gemini texto-only pelo pool multi-IA (Gemini -> Groq -> OpenRouter -> CF -> NIM)
    antigo_chamar_gem = (
        "def chamar_gemini(\n"
        "    prompt_txt,\n"
        "    max_tokens=260,\n"
        "    temperature=0.5,\n"
        "    inline_audio_path=None,\n"
        "    timeout=30,\n"
        "    response_json=False,\n"
        "    modelos_override=None,\n"
        "    retries_transiente=0,\n"
        "):\n"
        "    txt, _ = _chamar_gemini_com_diag(\n"
        "        prompt_txt,\n"
        "        max_tokens=max_tokens,\n"
        "        temperature=temperature,\n"
        "        inline_audio_path=inline_audio_path,\n"
        "        timeout=timeout,\n"
        "        response_json=response_json,\n"
        "        modelos_override=modelos_override,\n"
        "        retries_transiente=retries_transiente,\n"
        "    )\n"
        "    return txt"
    )
    novo_chamar_gem = (
        "def chamar_gemini(\n"
        "    prompt_txt,\n"
        "    max_tokens=260,\n"
        "    temperature=0.5,\n"
        "    inline_audio_path=None,\n"
        "    timeout=30,\n"
        "    response_json=False,\n"
        "    modelos_override=None,\n"
        "    retries_transiente=0,\n"
        "):\n"
        "    if inline_audio_path:\n"
        "        txt, _ = _chamar_gemini_com_diag(\n"
        "            prompt_txt,\n"
        "            max_tokens=max_tokens,\n"
        "            temperature=temperature,\n"
        "            inline_audio_path=inline_audio_path,\n"
        "            timeout=timeout,\n"
        "            response_json=response_json,\n"
        "            modelos_override=modelos_override,\n"
        "            retries_transiente=retries_transiente,\n"
        "        )\n"
        "        return txt\n"
        "    txt, _, _, _ = rotear_ia_texto(\n"
        "        prompt_txt,\n"
        "        max_tokens=max_tokens,\n"
        "        temperature=temperature,\n"
        "        timeout=timeout,\n"
        "        response_json=response_json,\n"
        "        modelos_override=modelos_override,\n"
        "        retries_transiente=retries_transiente,\n"
        "    )\n"
        "    return txt"
    )
    src = _sub_unico(src, antigo_chamar_gem, novo_chamar_gem, "chamar_gemini_pool")

    # 6. Liberar roteiro Short Achados para qualquer IA do pool (nao so Gemini)
    src = _sub_unico(
        src,
        "    narracao = _sanitizar_narracao_achados(base_narra, oferta)\n    if GEMINI_API_KEY:",
        "    narracao = _sanitizar_narracao_achados(base_narra, oferta)\n    if _ia_pool_tem_texto():",
        "short_achados_pool",
    )

    # 7. Metadados Estoicismo por transcricao via pool multi-IA (sobrevive a HTTP 503 do Gemini!)
    antigo_meta_est = (
        "    if not GEMINI_API_KEY or not transcricao_txt:\n"
        "        return meta\n"
    )
    novo_meta_est = (
        "    if not _ia_pool_tem_texto() or not transcricao_txt:\n"
        "        return meta\n"
    )
    src = _sub_unico(src, antigo_meta_est, novo_meta_est, "meta_est_check")

    antigo_meta_call = (
        '    resp, _ = _chamar_gemini_com_diag(\n'
        '        prompt, max_tokens=900, temperature=0.25, timeout=38, response_json=True,\n'
        '        modelos_override=["gemini-4-hydrogen", "gemini-3.5-flash-lite"], retries_transiente=1,\n'
        '    )'
    )
    novo_meta_call = (
        '    resp, _, _, _ = rotear_ia_texto(\n'
        '        prompt, max_tokens=900, temperature=0.25, timeout=38, response_json=True,\n'
        '        modelos_override=["gemini-4-hydrogen", "gemini-3.5-flash-lite"], retries_transiente=1,\n'
        '    )'
    )
    src = _sub_unico(src, antigo_meta_call, novo_meta_call, "meta_est_pool_call")

    # 8. Classificacao de sugestao Estoicismo via pool multi-IA
    src = _sub_unico(
        src,
        '    if GEMINI_API_KEY:\n        prompt_int = (',
        '    if _ia_pool_tem_texto():\n        prompt_int = (',
        "est_sug_pool_check",
    )
    src = _sub_unico(
        src,
        '                obj = json.loads(resp_int.strip())',
        '                _m_int = re.search(r"\\{.*\\}", resp_int, re.DOTALL)\n'
        '                obj = json.loads(_m_int.group(0) if _m_int else resp_int.strip())',
        "est_sug_json_safe",
    )

    # 9. Help /ajuda com novos comandos v16.0
    src = _sub_unico(
        src,
        '            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e redes",',
        '            "• <code>/status</code> ou <code>/health</code> — saúde dos proxies e redes\\n"\n'
        '            "• <code>/pool</code> — status do pool multi-IA gratuito e memória\\n"\n'
        '            "• <code>/ia [pergunta]</code> — Orquestrador + subagente + revisor\\n"\n'
        '            "• <code>/lembrar chave=valor</code> · <code>/fatos</code> · <code>/esquecer chave</code>\\n"\n'
        '            "• <code>/memoria</code> — resumo contínuo e backend (Turso/tmp)",',
        "ajuda_v16",
    )

    # 10. Novos comandos Admin (/pool, /ia, /lembrar, /fatos, /esquecer, /memoria) + texto livre
    novos_cmds = (
        '    if low.startswith("/pool"):\n'
        '        enviar_mensagem_privada(\n'
        '            f"<b>Pool Multi-IA Magnum ({_esc(VERSAO)})</b>\\n"\n'
        '            f"{_esc(_status_pool_texto())}\\n\\n"\n'
        '            f"<b>Memória:</b> <code>{_esc(_mem_status_modo())}</code>"\n'
        '            + (f" (err={_esc(_MEM_ESTADO[\'ultimo_erro\'][:60])})" if _MEM_ESTADO.get("ultimo_erro") else "")\n'
        '        )\n'
        '        return\n\n'
        '    if low.startswith("/ia"):\n'
        '        pergunta = t[3:].strip()\n'
        '        if not pergunta:\n'
        '            enviar_mensagem_privada("Use: <code>/ia sua pergunta</code> (ex: <code>/ia 3 acoes R$ 0 para gerar mais cliques hoje</code>)")\n'
        '            return\n'
        '        _enviar_privado_longo(executar_orquestrador(pergunta))\n'
        '        return\n\n'
        '    if low.startswith("/lembrar"):\n'
        '        corpo = t[8:].strip()\n'
        '        if "=" in corpo:\n'
        '            chave, valor = corpo.split("=", 1)\n'
        '        elif " " in corpo:\n'
        '            chave, valor = corpo.split(" ", 1)\n'
        '        else:\n'
        '            enviar_mensagem_privada("Use: <code>/lembrar chave=valor</code> (nunca salve senhas ou chaves de API).")\n'
        '            return\n'
        '        ok_f, mot_f = mem_salvar_fato(chave, valor)\n'
        '        if ok_f:\n'
        '            enviar_mensagem_privada(f"Fato salvo ({_esc(mot_f)}): <code>{_esc(chave.strip().lower())}</code>")\n'
        '        else:\n'
        '            enviar_mensagem_privada(f"Nao salvei ({_esc(mot_f)}). Nunca salve tokens/senhas na memoria.")\n'
        '        return\n\n'
        '    if low.startswith("/fatos"):\n'
        '        fatos = mem_listar_fatos(limite=20)\n'
        '        if not fatos:\n'
        '            enviar_mensagem_privada("Nenhum fato salvo ainda. Use <code>/lembrar chave=valor</code>.")\n'
        '            return\n'
        '        linhas_f = "\\n".join(f"• <b>{_esc(f[\'chave\'])}</b>: {_esc(str(f[\'valor\'])[:180])}" for f in fatos)\n'
        '        enviar_mensagem_privada(f"<b>Fatos ({len(fatos)}) — {_esc(_mem_status_modo())}</b>\\n{linhas_f}")\n'
        '        return\n\n'
        '    if low.startswith("/esquecer"):\n'
        '        chave = t[9:].strip()\n'
        '        if not chave:\n'
        '            enviar_mensagem_privada("Use: <code>/esquecer chave</code>")\n'
        '            return\n'
        '        ok_e = mem_remover_fato(chave)\n'
        '        enviar_mensagem_privada(f"Removido: <code>{_esc(chave)}</code>" if ok_e else f"Nao encontrado: <code>{_esc(chave)}</code>")\n'
        '        return\n\n'
        '    if low.startswith("/memoria"):\n'
        '        ctx_m = mem_obter_contexto(escopo="admin", limite_msgs=6)\n'
        '        res_m = (ctx_m.get("resumo") or "(ainda sem resumo — gera apos 10 msgs)")[:500]\n'
        '        enviar_mensagem_privada(\n'
        '            f"<b>Memoria Magnum ({_esc(ctx_m.get(\'modo\'))})</b>\\n"\n'
        '            f"Mensagens: {ctx_m.get(\'total_msgs\', 0)} | Fatos: {len(ctx_m.get(\'fatos\') or [])}\\n"\n'
        '            f"<b>Resumo continuo:</b>\\n{_esc(res_m)}"\n'
        '        )\n'
        '        return\n\n'
    )
    src = _sub_unico(
        src,
        '    if low.startswith("/video"):\n',
        novos_cmds + '    if low.startswith("/video"):\n',
        "novos_cmds_v16",
    )

    # Texto livre sem "/" (quando est_sug NAO estiver ativo) conversa direto com o Orquestrador
    src = _sub_unico(
        src,
        "        return\n\n\ndef escutar_comandos_admin():",
        "        return\n\n"
        '    if not low.startswith("/") and len(t) >= 4:\n'
        "        _enviar_privado_longo(executar_orquestrador(t))\n"
        "        return\n\n\n"
        "def escutar_comandos_admin():",
        "texto_livre_orquestrador",
    )

    # 11. /health flags + linha resumo Orquestrador v16
    src = _sub_unico(
        src,
        "ach_com=full_unificado | ach_leg=edge_wb_sync\",",
        "ach_com=full_unificado | ach_leg=edge_wb_sync | orq=v16(sub=5+rev) | ai_pool={_ia_pool_ativos_qtd()}p | mem={_mem_status_modo()}\",",
        "health_flags_v16",
    )
    src = _sub_unico(
        src,
        '        f"Ultimo erro: {ult_e}",\n    ]',
        '        f"Orquestrador v16: pool=[{_status_pool_resumo()}] | mem={_mem_status_modo()}",\n'
        '        f"Ultimo erro: {ult_e}",\n    ]',
        "health_linha_v16",
    )

    # 12. Boot nao-bloqueante para Turso + seed de fatos
    src = _sub_unico(
        src,
        "    threading.Thread(target=iniciar_servidor_http, daemon=True).start()\n",
        "    threading.Thread(target=_mem_boot_init, daemon=True).start()\n"
        "    threading.Thread(target=iniciar_servidor_http, daemon=True).start()\n",
        "boot_mem_init",
    )

    return src


def _main():
    base_src = _baixar_e_gerar_v15_18()
    final_src = _aplicar_patches_v16_0(base_src)
    with open(OUT_V16_0, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v16.0 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v16.0 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V16_0}
    exec(compile(final_src, OUT_V16_0, "exec"), ns)


if __name__ == "__main__":
    _main()
