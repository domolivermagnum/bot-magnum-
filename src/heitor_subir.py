falar(f"ℹ️ O arquivo enviado é idêntico ao <code>{esc(destino)}</code> atual no GitHub. Nada para subir.")
        return

    add, rem = _resumo_diff(atual, codigo, destino)
    sha256_novo = hashlib.sha256(codigo.encode("utf-8")).hexdigest()[:12]
    job_id = secrets.token_hex(4)

    with _LOCK:
        _limpar_expirados()
        PENDENTES[job_id] = {
            "chat": str(chat),
            "destino": destino,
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
    base_txt = sha_base[:7] if sha_base else "novo arquivo"
    falar(
        "✅ <b>Teste aprovado</b>\n"
        f"• Arquivo: <code>{esc(nome_arq)}</code> → <code>{esc(destino)}</code>\n"
        f"• Linhas: +{add} / -{rem}\n"
        f"• SHA-256 novo: <code>{sha256_novo}</code>\n"
        f"• Base GitHub: <code>{esc(base_txt)}</code>\n\n"
        "<i>Confirma subir agora? (Expira em 30 min.)</i>",
        reply_markup=botoes,
    )


def decidir(g, acao, job_id):
    esc = g.get("_esc") or (lambda x: html.escape(str(x)))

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
    destino = item.get("destino") or CAMINHO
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
        sha_agora, _ = _atual(destino)
        if sha_agora != item["sha_base"]:
            falar(
                f"⚠️ <b>Conflito detectado:</b> <code>{esc(destino)}</code> no GitHub mudou depois do teste "
                f"(<code>{esc((item['sha_base'] or 'novo')[:7])}</code> → <code>{esc((sha_agora or 'novo')[:7])}</code>). "
                "Reenvie o arquivo atualizado para não sobrescrever outro commit.",
                chat=chat,
            )
            return
        msg_commit = f"Atualiza {destino} via Telegram ({item['sha256']})"
        r = _subir(item["codigo"], item["sha_base"], msg_commit, destino)
        if r.status_code in (200, 201):
            commit_sha = ((r.json() or {}).get("commit") or {}).get("sha", "")[:7]
            falar(
                f"🚀 <b>Subido para o GitHub!</b>\n"
                f"• Arquivo: <code>{esc(destino)}</code>\n"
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
