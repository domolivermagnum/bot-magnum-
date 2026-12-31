"""Heitor: recebe bot.py no privado, testa e sobe ao GitHub so com o botao."""
import base64, difflib, hashlib, os, subprocess, sys
import requests

REPO = "domolivermagnum/bot-magnum-"
CAMINHO = "src/bot.py"
API = f"https://api.github.com/repos/{REPO}/contents/{CAMINHO}"
PENDENTES = {}


def _headers():
    return {"Authorization": "Bearer " + os.environ.get("GITHUB_TOKEN", "").strip(),
            "Accept": "application/vnd.github+json"}


def _atual():
    r = requests.get(API, headers=_headers(), timeout=30)
    r.raise_for_status()
    d = r.json()
    return d["sha"], base64.b64decode(d["content"]).decode("utf-8")


def _testar(caminho, codigo):
    compile(codigo, "bot.py", "exec")
    if "MAGNUM_ONLY_BUILD" not in codigo:
        raise ValueError("arquivo sem modo de teste (MAGNUM_ONLY_BUILD)")
    env = {"PATH": os.environ.get("PATH", ""), "MAGNUM_ONLY_BUILD": "1"}
    p = subprocess.run([sys.executable, caminho], env=env, capture_output=True,
                       text=True, timeout=180)
    if p.returncode != 0:
        raise ValueError((p.stderr or p.stdout)[-600:])


def interceptar(g, chat_id, msg):
    doc = msg.get("document") or {}
    if str(doc.get("file_name", "")).lower() not in ("bot.py", "bot.txt"):
        return False
    if str(chat_id) != str(g["ADMIN_CHAT_ID"]):
        return False
    g["threading"].Thread(target=_receber, args=(g, str(chat_id), doc), daemon=True).start()
    return True


def _receber(g, chat, doc):
    def falar(texto, **kw):
        g["enviar_mensagem_privada"](texto, chat_id=chat, **kw)
