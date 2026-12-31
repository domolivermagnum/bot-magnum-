"""Heitor/Helio: recebe bot.py no privado, testa e sobe ao GitHub so com o botao."""
import base64
import difflib
import hashlib
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import requests

REPO = "domolivermagnum/bot-magnum-"
CAMINHO = "src/bot.py"
API = f"https://api.github.com/repos/{REPO}/contents/{CAMINHO}"
MAX_BYTES = 2 * 1024 * 1024
TTL_PENDENTE = 1800

_LOCK = threading.Lock()
PENDENTES = {}


def _mask(texto):
    s = str(texto or "")
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        s = s.replace(tok, "***")
    return s[:300]


def _headers():
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    return {
        "Authorization": "Bearer " + tok,
        "Accept": "application/vnd.github+json",
    }


def _atual():
    r = requests.get(API, headers=_headers(), timeout=30)
    r.raise_for_status()
    d = r.json()
    conteudo = base64.b64decode(d["content"]).decode("utf-8")
    return d["sha"], conteudo


def _subir(codigo, sha_base, mensagem):
    payload = {
        "message": mensagem,
        "content": base64.b64encode(codigo.encode("utf-8")).decode("ascii"),
        "sha": sha_base,
    }
    r = requests.put(API, headers=_headers(), json=payload, timeout=30)
    return r


def _testar(caminho, codigo):
    compile(codigo, "bot.py", "exec")
    if "MAGNUM_ONLY_BUILD" not in codigo:
        raise ValueError("arquivo sem modo de teste (MAGNUM_ONLY_BUILD)")
    env = {"PATH": os.environ.get("PATH", ""), "MAGNUM_ONLY_BUILD": "1"}
    p = subprocess.run(
        [sys.executable, caminho],
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if p.returncode != 0:
        raise ValueError((p.stderr or p.stdout)[-600:])


def _limpar_expirados(agora=None):
    agora = time.time() if agora is None else agora
    exp = [k for k, v in PENDENTES.items() if agora > v.get("exp", 0.0)]
    for k in exp:
        PENDENTES.pop(k, None)


def _baixar_doc(g, doc):
    tam = int(doc.get("file_size") or 0)
    if tam > MAX_BYTES:
        raise ValueError(f"arquivo muito grande ({tam} bytes; limite {MAX_BYTES})")
    file_id = doc.get("file_id")
    if not file_id:
        raise ValueError("documento sem file_id")
    info = g["telegram_api"]("getFile", {"file_id": file_id}, timeout=20)
    if not info.get("ok"):
        raise ValueError("getFile falhou: " + str(info.get("description", "erro"))[:120])
    f_path = (info.get("result") or {}).get("file_path")
    if not f_path:
        raise ValueError("file_path ausente no retorno do Telegram")
    token = g.get("TELEGRAM_TOKEN") or ""
    if not token:
        raise ValueError("TELEGRAM_TOKEN ausente")
    url = f"https://api.telegram.org/file/bot{token}/{f_path}"
    r = requests.get(url, timeout=60, stream=True)
    r.raise_for_status()
    partes = []
    total = 0
    for chunk in r.iter_content(chunk_size=65536):
        if not chunk:
            continue
        total += len(chunk)
        if total > MAX_BYTES:
            raise ValueError(f"arquivo acima do limite ({MAX_BYTES} bytes)")
        partes.append(chunk)
    raw = b"".join(partes)
    if not raw.strip():
        raise ValueError("arquivo vazio")
    return raw.decode("utf-8")


def _resumo_diff(antigo, novo):
    linhas = list(
        difflib.unified_diff(
            antigo.splitlines(),
            novo.splitlines(),
            fromfile="github/src/bot.py",
            tofile="novo/src/bot.py",
            n=1,
            lineterm="",
        )
    )
    add = sum(1 for ln in linhas if ln.startswith("+") and not ln.startswith("+++"))
    rem = sum(1 for ln in linhas if ln.startswith("-") and not ln.startswith("---"))
    return add, rem


def interceptar(g, chat_id, msg):
    doc = (msg or {}).get("document") or {}
    nome = str(doc.get("file_name", "")).lower()
    if nome not in ("bot.py", "bot.txt"):
        return False
    if str(chat_id) != str(g["ADMIN_CHAT_ID"]):
        return False
    g["threading"].Thread(
        target=_receber,
        args=(g, str(chat_id), doc),
        daemon=True,
    ).start()
    return True


def _receber(g, chat, doc):
    esc = g.get("_esc") or (lambda x: str(x))

    def falar(texto, **kw):
        g["enviar_mensagem_privada"](texto, chat_id=chat, **kw)

    if not os.environ.get("GITHUB_TOKEN", "").strip():
        falar("⚠️ <b>GITHUB_TOKEN</b> não configurado no Render. Não consigo consultar nem subir o script.")
        return

    nome_arq = str(doc.get("file_name") or "bot.py")
    falar(f"📥 Recebi <code>{esc(nome_arq)}</code>. Baixando, validando e testando em modo seguro...")

    tmp_path = None
    try:
        codigo = _baixar_doc(g, doc)
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write(codigo)
            tmp_path = tf.name
        _testar(tmp_path, codigo)
        sha_base, atual = _atual()
    except Exception as exc:
        falar(f"❌ <b>Reprovado antes de subir:</b>\n<code>{esc(_mask(exc))}</code>")
        return
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass

    if codigo == atual:
        falar("ℹ️ O arquivo enviado é idêntico ao <code>src/bot.py</code> atual no GitHub. Nada para subir.")
        return

    add, rem = _resumo_diff(atual, codigo)
    sha256_novo = hashlib.sha256(codigo.encode("utf-8")).hexdigest()[:12]
    job_id = secrets.token_hex(4)

    with _LOCK:
        _limpar_expirados()
        PENDENTES[job_id] = {
            "chat": str(chat),
            "codigo": codigo,
            "sha_base": sha_base,
            "sha256": sha256_novo,
            "nome": nome_arq,
            "add": add,
            "rem": rem,
            "exp": time.time() + TTL_PENDENTE,
        }

    botoes = {
        "inline_keyboard": [
            [
                {"text": "✅ Subir para o GitHub", "callback_data": f"subir:{job_id}"},
                {"text": "❌ Cancelar", "callback_data": f"subir_nao:{job_id}"},
            ]
        ]
    }
    falar(
        "✅ <b>Teste aprovado (MAGNUM_ONLY_BUILD=1)</b>\n"
        f"• Arquivo: <code>{esc(nome_arq)}</code> → <code>{esc(CAMINHO)}</code>\n"
        f"• Linhas: +{add} / -{rem}\n"
        f"• SHA-256 novo: <code>{sha256_novo}</code>\n"
        f"• Base GitHub: <code>{sha_base[:7]}</code>\n\n"
        "<i>Confirma subir agora? (Expira em 30 min.)</i>",
        reply_markup=botoes,
    )


def decidir(g, acao, job_id):
    esc = g.get("_esc") or (lambda x: str(x))

    def falar(texto, chat=None, **kw):
        alvo = str(chat or g["ADMIN_CHAT_ID"])
        g["enviar_mensagem_privada"](texto, chat_id=alvo, **kw)

    with _LOCK:
        _limpar_expirados()
        item = PENDENTES.pop(str(job_id or ""), None)

    if not item:
        falar("⚠️ Envio pendente não encontrado ou expirado. Mande o arquivo novamente.")
        return

    chat = item["chat"]
    if acao == "subir_nao":
        falar("🚫 Upload cancelado. Nada foi alterado no GitHub.", chat=chat)
        return

    if acao != "subir":
        falar("⚠️ Ação inválida.", chat=chat)
        return

    if not os.environ.get("GITHUB_TOKEN", "").strip():
        falar("⚠️ <b>GITHUB_TOKEN</b> ausente no Render. Upload abortado.", chat=chat)
        return

    try:
        sha_agora, _ = _atual()
        if sha_agora != item["sha_base"]:
            falar(
                "⚠️ <b>Conflito detectado:</b> o <code>src/bot.py</code> no GitHub mudou depois do teste "
                f"(<code>{item['sha_base'][:7]}</code> → <code>{sha_agora[:7]}</code>). "
                "Reenvie o arquivo atualizado para não sobrescrever outro commit.",
                chat=chat,
            )
            return
        msg_commit = f"Atualiza src/bot.py via Telegram ({item['sha256']})"
        r = _subir(item["codigo"], item["sha_base"], msg_commit)
        if r.status_code in (200, 201):
            commit_sha = ((r.json() or {}).get("commit") or {}).get("sha", "")[:7]
            falar(
                f"🚀 <b>Subido para o GitHub!</b>\n"
                f"• Arquivo: <code>{esc(CAMINHO)}</code>\n"
                f"• Diff: +{item['add']} / -{item['rem']}\n"
                f"• Commit: <code>{esc(commit_sha or 'ok')}</code>",
                chat=chat,
            )
        elif r.status_code == 409:
            falar("⚠️ Conflito (HTTP 409): o GitHub recebeu outro commit antes. Reenvie o arquivo.", chat=chat)
        else:
            falar(f"❌ GitHub recusou o upload (HTTP {r.status_code}): <code>{esc(_mask(r.text))}</code>", chat=chat)
    except Exception as exc:
        falar(f"❌ Falha ao subir para o GitHub: <code>{esc(_mask(exc))}</code>", chat=chat)
