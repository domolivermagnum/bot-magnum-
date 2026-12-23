# ==============================================================================
# BOT MAGNUM — LAUNCHER 2026-12-23-v15.2 (encadeado na base imutavel f7ad22a)
# ==============================================================================
# Inclui TUDO da v15.1 + catalogo embutido de 16 musicas reais CC-BY 4.0
# (Scott Buckley + Kevin MacLeod / Incompetech — 4 por clima) com:
#   - Download sob demanda em chunks 64 KB (RAM constante, cache max 2 MP3s)
#   - Mix -27 dB + lowpass de voz + corte seco final + bass hit (-14 dB)
#   - Selecao automatica por tema da fala OU campo "musica"/"clima_audio"
#   - Fallback automatico para 4 drones lavfi (ou voz limpa se "sem")
#   - Credito CC-BY 4.0 automatico nas descricoes (YT/IG/FB/Copiar)
#   - Punch-in 100%->112% sincronizado ao Groq Whisper + ouro seletivo
#   - Corte seco inicio/fim + topo 2.6s + preview Telegram 480p
#   - JSON do Aurelio no /upload + botao Copiar Comentario
# ==============================================================================
import hashlib
import os
import sys
import urllib.request

BASE_COMMIT = "f7ad22a1b0a8e552e55e64288d88d5277ec8a87b"
BASE_URL = f"https://raw.githubusercontent.com/domolivermagnum/bot-magnum-/{BASE_COMMIT}/src/bot.py"
BASE_SHA256 = "eaa69ac7dfb8746c8a35fa4f2b691665819d73e0a91775c779d33bae1c2efc42"
CACHE_BASE = "/tmp/_magnum_v15_0_base.py"
OUT_V15_2 = "/tmp/bot_magnum_v15_2.py"


def _baixar_e_validar_base():
    raw = b""
    if os.path.exists(CACHE_BASE):
        with open(CACHE_BASE, "rb") as f:
            cand = f.read()
        if hashlib.sha256(cand).hexdigest() == BASE_SHA256:
            raw = cand
    if not raw:
        req = urllib.request.Request(BASE_URL, headers={"User-Agent": "bot-magnum-v15.2"})
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
        got = hashlib.sha256(raw).hexdigest()
        if got != BASE_SHA256:
            raise RuntimeError(f"SHA256 inesperado da base v15.0: {got}")
        with open(CACHE_BASE, "wb") as f:
            f.write(raw)
    # Executa a base v15.0 apenas em modo build (gera /tmp/bot_magnum_v15.py)
    env_old = os.environ.get("MAGNUM_ONLY_BUILD")
    os.environ["MAGNUM_ONLY_BUILD"] = "1"
    try:
        ns = {"__name__": "__magnum_base__", "__file__": CACHE_BASE}
        exec(compile(raw.decode("utf-8"), CACHE_BASE, "exec"), ns)
    finally:
        if env_old is None:
            os.environ.pop("MAGNUM_ONLY_BUILD", None)
        else:
            os.environ["MAGNUM_ONLY_BUILD"] = env_old
    v15_path = "/tmp/bot_magnum_v15.py"
    if not os.path.exists(v15_path):
        raise RuntimeError("Base v15.0 nao gerou /tmp/bot_magnum_v15.py")
    with open(v15_path, "r", encoding="utf-8") as f:
        return f.read()


def _sub(code, tag, old, new):
    cnt = code.count(old)
    if cnt != 1:
        raise RuntimeError(f"Patch [{tag}] esperava 1 ocorrencia, achou {cnt}")
    return code.replace(old, new, 1)


def _sub_span(code, tag, start_m, end_m, new):
    if code.count(start_m) != 1:
        raise RuntimeError(f"Patch [{tag}] start_m={code.count(start_m)}")
    i = code.index(start_m)
    j = code.find(end_m, i + len(start_m))
    if j == -1:
        raise RuntimeError(f"Patch [{tag}] end_m ausente")
    return code[:i] + new + code[j + len(end_m):]


# ------------------------------------------------------------------------------
# BLOCO NOVO: CONFIG V15.2 + CATALOGO 16 MUSICAS CC-BY 4.0 + HELPERS DE AUDIO
# ------------------------------------------------------------------------------
BLOCO_CONFIG_V15_2 = '''
ESTOICO_HOOK_S = _clamped_float_env("ESTOICO_HOOK_S", 2.6, 1.2, 4.5)
ESTOICO_PREVIEW_MAX_MB = _clamped_float_env("ESTOICO_PREVIEW_MAX_MB", 4.0, 2.0, 45.0)
ESTOICO_TRILHA_DB = _clamped_float_env("ESTOICO_TRILHA_DB", -27.0, -36.0, -16.0)
ESTOICO_HIT_DB = _clamped_float_env("ESTOICO_HIT_DB", -14.0, -28.0, -6.0)
ESTOICO_CLIMA_DEFAULT = _limpar_aspas(os.environ.get("ESTOICO_CLIMA_DEFAULT", "estoico_sereno")).lower()
if ESTOICO_CLIMA_DEFAULT not in ("tensao", "estoico_sereno", "foco_disciplina", "esperanca_clareza", "lavfi", "sem"):
    ESTOICO_CLIMA_DEFAULT = "estoico_sereno"

TRILHAS_CACHE_DIR = "/tmp/trilhas_cache"
TRILHAS_MAX_CACHE = 2
TRILHAS_MAX_BYTES = 28 * 1024 * 1024

# 16 trilhas reais livres (CC-BY 4.0) — verificadas HTTP 200/206 + MP3 em 23/12/2026
_SB = "https://www.scottbuckley.com.au/library/wp-content/uploads/"
_KM = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/"
_TRILHAS_RAW = [
    ("km_anxiety", "tensao", "Anxiety", "Kevin MacLeod", _KM + "Anxiety.mp3"),
    ("km_dark_fog", "tensao", "Dark Fog", "Kevin MacLeod", _KM + "Dark%20Fog.mp3"),
    ("sb_eyes_void", "tensao", "Eyes In The Void", "Scott Buckley", _SB + "2025/06/EyesInTheVoid.mp3"),
    ("sb_incantation", "tensao", "Incantation", "Scott Buckley", _SB + "2024/09/Incantation.mp3"),
    ("km_dark_times", "estoico_sereno", "Dark Times", "Kevin MacLeod", _KM + "Dark%20Times.mp3"),
    ("km_calmant", "estoico_sereno", "Calmant", "Kevin MacLeod", _KM + "Calmant.mp3"),
    ("sb_long_dark", "estoico_sereno", "The Long Dark", "Scott Buckley", _SB + "2023/01/TheLongDark.mp3"),
    ("sb_katabasis_1", "estoico_sereno", "Katabasis I", "Scott Buckley", _SB + "2026/09/Katabasis_I.mp3"),
    ("km_impact_intermezzo", "foco_disciplina", "Impact Intermezzo", "Kevin MacLeod", _KM + "Impact%20Intermezzo.mp3"),
    ("km_black_vortex", "foco_disciplina", "Black Vortex", "Kevin MacLeod", _KM + "Black%20Vortex.mp3"),
    ("sb_uprising", "foco_disciplina", "Uprising", "Scott Buckley", _SB + "2024/07/Uprising.mp3"),
    ("sb_juggernaut", "foco_disciplina", "Juggernaut", "Scott Buckley", _SB + "2022/07/Juggernaut.mp3"),
    ("km_stoic_morning", "esperanca_clareza", "Stoic Morning", "Kevin MacLeod", _KM + "Stoic%20Morning.mp3"),
    ("km_eternal_hope", "esperanca_clareza", "Eternal Hope", "Kevin MacLeod", _KM + "Eternal%20Hope.mp3"),
    ("sb_resolutions", "esperanca_clareza", "Resolutions", "Scott Buckley", _SB + "2022/01/Resolutions.mp3"),
    ("sb_cirrus", "esperanca_clareza", "Cirrus", "Scott Buckley", _SB + "2023/03/Cirrus.mp3"),
]
CATALOGO_TRILHAS = [
    {
        "id": tid, "clima": cl, "titulo": tit, "artista": art, "url": url, "licenca": "CC BY 4.0",
        "credito": (
            f'Música: "{tit}" — Kevin MacLeod (incompetech.com) | CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/)'
            if art == "Kevin MacLeod"
            else f'Música: "{tit}" — Scott Buckley | CC BY 4.0 (https://www.scottbuckley.com.au)'
        ),
    }
    for tid, cl, tit, art, url in _TRILHAS_RAW
]

_TRILHA_HDRS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
}

_STOPWORDS_OURO = {
    "a","o","as","os","um","uma","uns","umas","de","do","da","dos","das","em","no","na","nos","nas",
    "por","para","pra","pro","com","sem","sob","sobre","que","se","eu","tu","ele","ela","nos","vos",
    "eles","elas","meu","minha","seu","sua","isso","isto","aquilo","esse","essa","este","esta","aqui",
    "ali","la","mas","porem","pois","porque","quando","onde","como","quem","qual","quais","mais","menos",
    "muito","muita","pouco","pouca","tudo","nada","cada","todo","toda","todos","todas","ja","ainda","so",
    "nao","sim","ou","e","nem","ao","aos","pelo","pela","num","numa","ser","estar","ter","ir","vir","foi",
    "era","vai","vem","sao","tem","esta","estou","estao","voce","voces","gente","coisa","coisas","vez",
}

_KW_CLIMA = {
    "tensao": ("medo", "crise", "ansiedade", "perder", "verdade dura", "acorda", "pare", "cuidado",
               "mentira", "fraqueza", "erro", "dor", "sangue", "tempestade", "perigo", "traicao",
               "sofrimento", "culpa", "destruir", "escravo", "caos", "fracasso", "ingratidao"),
    "foco_disciplina": ("disciplina", "foco", "habito", "treino", "execucao", "forca", "guerra",
                        "constancia", "coragem", "batalha", "agir", "acao", "meta", "levanta",
                        "resiliencia", "vencer", "rotina", "esforco", "rigor", "inabalavel", "firme"),
    "esperanca_clareza": ("clareza", "esperanca", "recomeco", "luz", "futuro", "proposito", "superacao",
                          "gratidao", "vitoria", "amanhecer", "renovacao", "caminho", "liberdade",
                          "crescer", "evoluir", "horizonte", "sol", "vida", "sentido", "transformar"),
    "estoico_sereno": ("silencio", "paz", "serenidade", "autocontrole", "calma", "estoico", "estoicismo",
                       "seneca", "marco aurelio", "epicteto", "mente", "sabedoria", "equilibrio",
                       "paciencia", "tempo", "presente", "aceitar", "destino", "alma", "virtude"),
}


def _norm_txt_simples(txt):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(txt or "").lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", s).strip()


def _extrair_aurelio_json(raw_txt):
    out = {}
    txt = str(raw_txt or "").strip()
    if not txt:
        return out
    try:
        m = re.search(r"\\{.*\\}", txt, re.DOTALL)
        obj = json.loads(m.group(0) if m else txt)
        if not isinstance(obj, dict):
            return out
    except Exception:
        return out
    for k in ("gancho_topo", "capa_texto", "punch_in_frase", "legenda_post", "comentario_fixado", "musica"):
        val = obj.get(k)
        if isinstance(val, str) and val.strip():
            out[k] = re.sub(r"\\s+", " ", val).strip()[:320]
    pds = obj.get("palavras_douradas")
    if isinstance(pds, list):
        out["palavras_douradas"] = [str(x).strip()[:40] for x in pds if str(x).strip()][:24]
    elif isinstance(pds, str) and pds.strip():
        out["palavras_douradas"] = [x.strip()[:40] for x in pds.split(",") if x.strip()][:24]
    cl = _norm_txt_simples(obj.get("clima_audio", "")).replace(" ", "_").replace("-", "_")
    mapa_cl = {
        "tensao": "tensao", "dark": "tensao", "sombrio": "tensao",
        "estoico_sereno": "estoico_sereno", "estoico": "estoico_sereno", "sereno": "estoico_sereno", "calmo": "estoico_sereno",
        "foco_disciplina": "foco_disciplina", "foco": "foco_disciplina", "disciplina": "foco_disciplina", "epico": "foco_disciplina",
        "esperanca_clareza": "esperanca_clareza", "esperanca": "esperanca_clareza", "clareza": "esperanca_clareza", "luz": "esperanca_clareza",
        "lavfi": "lavfi", "drone": "lavfi", "sintetico": "lavfi",
        "sem": "sem", "none": "sem", "mudo": "sem", "off": "sem", "nativo": "sem",
    }
    if cl in mapa_cl:
        out["clima_audio"] = mapa_cl[cl]
    if "trilha_corte_final" in obj:
        out["trilha_corte_final"] = bool(obj.get("trilha_corte_final"))
    return out


def _detectar_clima_por_texto(texto, fallback="estoico_sereno"):
    norm = _norm_txt_simples(texto)
    if not norm:
        return fallback
    melhor, pts_m = fallback, 0
    for clima, kws in _KW_CLIMA.items():
        pts = sum(1 for kw in kws if kw in norm)
        if pts > pts_m:
            melhor, pts_m = clima, pts
    return melhor


def _escolher_trilha_estoico(texto_base="", aurelio=None):
    import hashlib as _hl
    au = aurelio or {}
    clima_req = (au.get("clima_audio") or "").strip().lower()
    if clima_req == "sem":
        return {"modo": "sem", "clima": "sem", "id": "", "titulo": "voz_pura", "credito": ""}
    if clima_req == "lavfi":
        cl_d = _detectar_clima_por_texto(texto_base, fallback="estoico_sereno")
        return {"modo": "lavfi", "clima": cl_d, "id": f"lavfi_{cl_d}", "titulo": f"drone_{cl_d}", "credito": ""}
    # Selecao explicita por ID ou parte do titulo
    mus_req = _norm_txt_simples(au.get("musica", ""))
    if mus_req in ("sem", "none", "mudo", "off", "nativo"):
        return {"modo": "sem", "clima": "sem", "id": "", "titulo": "voz_pura", "credito": ""}
    if mus_req in ("lavfi", "drone"):
        cl_d = clima_req if clima_req in _KW_CLIMA else _detectar_clima_por_texto(texto_base, fallback="estoico_sereno")
        return {"modo": "lavfi", "clima": cl_d, "id": f"lavfi_{cl_d}", "titulo": f"drone_{cl_d}", "credito": ""}
    if mus_req:
        for tr in CATALOGO_TRILHAS:
            if mus_req == _norm_txt_simples(tr["id"]) or mus_req in _norm_txt_simples(tr["titulo"]):
                return dict(tr, modo="mp3")
    # Selecao automatica por clima + hash deterministico (varia entre videos)
    if clima_req in _KW_CLIMA:
        clima = clima_req
    elif ESTOICO_CLIMA_DEFAULT == "sem":
        return {"modo": "sem", "clima": "sem", "id": "", "titulo": "voz_pura", "credito": ""}
    elif ESTOICO_CLIMA_DEFAULT == "lavfi":
        cl_d = _detectar_clima_por_texto(texto_base, fallback="estoico_sereno")
        return {"modo": "lavfi", "clima": cl_d, "id": f"lavfi_{cl_d}", "titulo": f"drone_{cl_d}", "credito": ""}
    else:
        clima = _detectar_clima_por_texto(texto_base, fallback=ESTOICO_CLIMA_DEFAULT)
    opcoes = [tr for tr in CATALOGO_TRILHAS if tr["clima"] == clima] or CATALOGO_TRILHAS[:4]
    h = int(_hl.sha1(_norm_txt_simples(texto_base or "dom").encode("utf-8")).hexdigest()[:8], 16)
    escolhida = opcoes[h % len(opcoes)]
    return dict(escolhida, modo="mp3")


def _validar_magic_mp3(caminho):
    try:
        if not os.path.exists(caminho) or os.path.getsize(caminho) < 16384:
            return False
        with open(caminho, "rb") as f:
            b = f.read(16)
        return b[:3] == b"ID3" or (len(b) >= 2 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0)
    except Exception:
        return False


def _podar_cache_trilhas():
    try:
        if not os.path.isdir(TRILHAS_CACHE_DIR):
            return
        arqs = [
            os.path.join(TRILHAS_CACHE_DIR, fn)
            for fn in os.listdir(TRILHAS_CACHE_DIR)
            if fn.endswith(".mp3")
        ]
        arqs.sort(key=lambda p: os.path.getmtime(p), reverse=True)
        for velho in arqs[TRILHAS_MAX_CACHE:]:
            try:
                os.remove(velho)
            except Exception:
                pass
    except Exception:
        pass


def _baixar_trilha_ccby(trilha):
    if not trilha or trilha.get("modo") != "mp3":
        return ""
    tid = re.sub(r"[^a-z0-9_]", "", str(trilha.get("id") or "").lower())
    url = str(trilha.get("url") or "").strip()
    if not tid or not url.startswith("https://"):
        return ""
    os.makedirs(TRILHAS_CACHE_DIR, exist_ok=True)
    destino = os.path.join(TRILHAS_CACHE_DIR, f"{tid}.mp3")
    if _validar_magic_mp3(destino):
        try:
            os.utime(destino, None)
        except Exception:
            pass
        return destino
    tmp_p = destino + ".part"
    try:
        req = urllib.request.Request(url, headers=_TRILHA_HDRS)
        total = 0
        with urllib.request.urlopen(req, timeout=22) as resp, open(tmp_p, "wb") as out:
            if getattr(resp, "status", 200) not in (200, 206):
                raise RuntimeError(f"http_{resp.status}")
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > TRILHAS_MAX_BYTES:
                    raise RuntimeError("mp3_acima_limite")
                out.write(chunk)
        if not _validar_magic_mp3(tmp_p):
            raise RuntimeError("mp3_invalido")
        os.replace(tmp_p, destino)
        _podar_cache_trilhas()
        return destino
    except Exception as exc:
        if os.path.exists(tmp_p):
            try:
                os.remove(tmp_p)
            except Exception:
                pass
        registrar_ultimo_erro(f"Trilha {tid}: {_mascarar_segredo(exc)[:70]}")
        return ""


def _expr_drone_lavfi(clima, dur_total):
    d = max(1.0, float(dur_total))
    base = {
        "tensao": "0.18*sin(2*PI*55*t)+0.14*sin(2*PI*58.27*t)+0.10*sin(2*PI*110*t)*(0.5+0.5*sin(2*PI*0.18*t))",
        "estoico_sereno": "0.18*sin(2*PI*65.41*t)+0.13*sin(2*PI*98.00*t)+0.09*sin(2*PI*130.81*t)*(0.6+0.4*sin(2*PI*0.09*t))",
        "foco_disciplina": "0.19*sin(2*PI*73.42*t)+0.12*sin(2*PI*110.0*t)+0.09*sin(2*PI*146.83*t)*(0.55+0.45*sin(2*PI*0.35*t))",
        "esperanca_clareza": "0.17*sin(2*PI*82.41*t)+0.13*sin(2*PI*123.47*t)+0.10*sin(2*PI*164.81*t)*(0.6+0.4*sin(2*PI*0.12*t))",
    }.get(clima, "0.18*sin(2*PI*65.41*t)+0.13*sin(2*PI*98.00*t)")
    return f"aevalsrc='{base}':s=44100:d={d:.2f}"


def _calcular_punch_in_t(legendas, dur_total, punch_frase=""):
    if dur_total < 6.0:
        return 0.0
    alvo = _norm_txt_simples(punch_frase)
    if alvo and legendas:
        vistos = set()
        for s, e, txt in legendas:
            ch = txt.get("chunk") if isinstance(txt, dict) else txt
            cn = _norm_txt_simples(ch)
            if not cn or cn in vistos:
                continue
            vistos.add(cn)
            if alvo in cn or any(tok in cn for tok in alvo.split() if len(tok) >= 5):
                t_cand = max(1.8, min(float(dur_total) - 1.5, float(s)))
                return round(t_cand, 2)
    return round(max(2.0, min(float(dur_total) - 2.0, float(dur_total) * 0.56)), 2)


def _calcular_corte_final_t(legendas, dur_total):
    if dur_total < 4.5:
        return 0.0
    # Tenta cortar logo antes da ultima frase (ou ultimos ~2.8s)
    if legendas:
        inicios = []
        ult = None
        for s, _, txt in legendas:
            ch = (txt.get("chunk") if isinstance(txt, dict) else str(txt)).strip()
            if ch != ult:
                inicios.append(float(s))
                ult = ch
        for st in reversed(inicios):
            if 1.6 <= (dur_total - st) <= 5.0 and st >= 2.2:
                return round(st, 2)
    return round(max(1.8, dur_total - 2.6), 2)


def _selecionar_palavras_ouro(pals, palavras_aurelio=None):
    limpas = [re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w) for w in pals]
    norm_au = {_norm_txt_simples(x) for x in (palavras_aurelio or []) if str(x).strip()}
    # 1) Se o JSON do Aurelio casar palavras neste bloco, respeita exatamente ate 2 delas
    idxs = set()
    if norm_au:
        for i, lw in enumerate(limpas):
            nw = _norm_txt_simples(lw)
            if nw and (nw in norm_au or any(len(a) >= 4 and a in nw for a in norm_au)):
                idxs.add(i)
                if len(idxs) >= 2:
                    return idxs
        if idxs:
            return idxs
    # 2) Fallback automatico: ate 2 palavras fortes (>=4 letras, fora stopwords)
    cands = [
        (len(lw), i)
        for i, lw in enumerate(limpas)
        if len(lw) >= 4 and _norm_txt_simples(lw) not in _STOPWORDS_OURO and i not in idxs
    ]
    cands.sort(reverse=True)
    for _, i in cands[: max(0, 2 - len(idxs))]:
        idxs.add(i)
    if not idxs and limpas:
        best_i = max(range(len(limpas)), key=lambda k: len(limpas[k]))
        if limpas[best_i]:
            idxs.add(best_i)
    return idxs


def _mixar_trilha_e_hit_estoico(video_in, video_out, dur_total, trilha_info, punch_in_t=0.0, corte_final=True):
    """Mixa musica CC-BY 4.0 (-27 dB) ou drone lavfi + corte seco final + bass hit (-14 dB) no punch-in."""
    if not trilha_info or trilha_info.get("modo") == "sem":
        return False, "sem", {}
    if dur_total < 1.2 or not _tem_stream_audio(video_in):
        return False, "sem_audio_base", {}

    mp3_path = ""
    usada = dict(trilha_info)
    if trilha_info.get("modo") == "mp3":
        mp3_path = _baixar_trilha_ccby(trilha_info)
        if not mp3_path:
            cl_fb = trilha_info.get("clima") or "estoico_sereno"
            usada = {"modo": "lavfi", "clima": cl_fb, "id": f"lavfi_{cl_fb}", "titulo": f"drone_{cl_fb}", "credito": ""}

    corte_t = _calcular_corte_final_t([], dur_total) if corte_final else 0.0
    if corte_final and trilha_info.get("corte_t"):
        ct_cand = float(trilha_info["corte_t"])
        if 1.5 <= ct_cand <= max(1.6, dur_total - 0.8):
            corte_t = ct_cand

    inputs = [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", video_in]
    filtros = []
    mix_lbls = ["[0:a]"]
    in_idx = 1

    # Camada 1: musica real CC-BY (-27 dB) OU drone lavfi (-27 dB)
    if usada["modo"] == "mp3" and mp3_path:
        inputs.extend(["-stream_loop", "-1", "-i", mp3_path])
        fade_in = "afade=t=in:st=0:d=0.45"
        corte_flt = ""
        if corte_t > 1.2:
            st_fd = max(0.0, corte_t - 0.09)
            corte_flt = f",afade=t=out:st={st_fd:.2f}:d=0.09,volume='if(gte(t,{corte_t:.2f}),0,1)':eval=frame"
        else:
            st_fd = max(0.0, dur_total - 0.60)
            corte_flt = f",afade=t=out:st={st_fd:.2f}:d=0.55"
        filtros.append(
            f"[{in_idx}:a]atrim=0:{dur_total:.2f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=mono,"
            f"highpass=f=45,lowpass=f=3600,volume={ESTOICO_TRILHA_DB:.1f}dB,{fade_in}{corte_flt}[bg]"
        )
        mix_lbls.append("[bg]")
        in_idx += 1
    else:
        cl_d = usada.get("clima") or "estoico_sereno"
        inputs.extend(["-f", "lavfi", "-i", _expr_drone_lavfi(cl_d, dur_total)])
        corte_flt = ""
        if corte_t > 1.2:
            st_fd = max(0.0, corte_t - 0.09)
            corte_flt = f",afade=t=out:st={st_fd:.2f}:d=0.09,volume='if(gte(t,{corte_t:.2f}),0,1)':eval=frame"
        else:
            st_fd = max(0.0, dur_total - 0.60)
            corte_flt = f",afade=t=out:st={st_fd:.2f}:d=0.55"
        filtros.append(
            f"[{in_idx}:a]lowpass=f=240,volume={ESTOICO_TRILHA_DB + 2.0:.1f}dB,"
            f"afade=t=in:st=0:d=0.40{corte_flt}[bg]"
        )
        mix_lbls.append("[bg]")
        in_idx += 1

    # Camada 2: bass hit sutil (-14 dB, 0.35s) no exato momento do punch-in
    if punch_in_t and 0.6 <= float(punch_in_t) <= max(0.7, dur_total - 0.5):
        delay_ms = int(round(float(punch_in_t) * 1000))
        hit_expr = "aevalsrc='0.75*sin(2*PI*(95*exp(-7*t)+34)*t)*exp(-9*t)':s=44100:d=0.35"
        inputs.extend(["-f", "lavfi", "-i", hit_expr])
        filtros.append(
            f"[{in_idx}:a]lowpass=f=180,volume={ESTOICO_HIT_DB:.1f}dB,"
            f"adelay={delay_ms}|{delay_ms},apad=whole_dur={dur_total:.2f},atrim=0:{dur_total:.2f}[hit]"
        )
        mix_lbls.append("[hit]")
        in_idx += 1

    filtros.append(
        f"{''.join(mix_lbls)}amix=inputs={len(mix_lbls)}:duration=first:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )
    inputs.extend([
        "-filter_complex", ";".join(filtros),
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-ac", "1", "-ar", "44100", "-b:a", "96k",
        "-movflags", "+faststart",
        video_out,
    ])
    try:
        res = subprocess.run(inputs, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
        if res.returncode == 0 and os.path.exists(video_out) and os.path.getsize(video_out) > 2000:
            usada["corte_t"] = corte_t
            usada["hit_t"] = float(punch_in_t or 0.0)
            tid_log = usada.get("id") or f"lavfi_{usada.get('clima') or 'ok'}"
            tag_res = f"{tid_log}(cut={corte_t:.1f}s,hit={usada['hit_t']:.1f}s)"
            return True, tag_res, usada
        err_m = res.stderr.decode("utf-8", errors="ignore")[:120]
        registrar_ultimo_erro(f"Mix trilha v15.2: {err_m}")
    except Exception as exc:
        registrar_ultimo_erro(f"Mix trilha exc: {_mascarar_segredo(exc)[:90]}")
    _remover_arquivo_silencioso(video_out)
    return False, "mix_fallback_voz", {}
'''


def _aplicar_patches_v15_2(src):
    # 1. Versao
    src = _sub(src, "versao", 'VERSAO = "2026-12-22-v15.0"', 'VERSAO = "2026-12-23-v15.2"')

    # 2. Injeta config + catalogo 16 CC-BY 4.0 + helpers logo apos ESTOICO_LEG_BATCH
    src = _sub(
        src,
        "config_v15_2",
        "ESTOICO_LEG_BATCH = 16  # Queima legendas em lotes de 16 PNGs (RAM constante)",
        "ESTOICO_LEG_BATCH = 16  # Queima legendas em lotes de 16 PNGs (RAM constante)\n" + BLOCO_CONFIG_V15_2,
    )

    # 3. Botao Copiar Comentario em revisao + publicacao (Estoicismo)
    src = _sub_span(src, "kb_rev", 'def montar_botoes_estoico_revisao(job_id):', 'return {"inline_keyboard": linhas}', 'def montar_botoes_estoico_revisao(job_id, comentario_fixado=""):\n    linhas = []\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linhas.append([{"text": "⬇️ Baixar MP4 (1 toque)", "url": dl_url}])\n    com_txt = (comentario_fixado or "").strip()[:250]\n    if com_txt:\n        linhas.append([{"text": "📋 Copiar Comentário", "copy_text": {"text": com_txt}}])\n    linhas.append([{"text": "✅ Aprovar Vídeo", "callback_data": f"est_apr:{job_id}"}, {"text": "✏️ Sugerir Mudança", "callback_data": f"est_sug:{job_id}"}])\n    linhas.append([{"text": "🗑️ Descartar", "callback_data": f"est_del:{job_id}"}])\n    return {"inline_keyboard": linhas}')

    src = _sub_span(src, "kb_pub", 'def montar_botoes_estoico_publicar(job_id, legenda_copia):', 'linhas.append(linha_util)', 'def montar_botoes_estoico_publicar(job_id, legenda_copia, comentario_fixado=""):\n    copy_str = (legenda_copia or "Dom Oliver | Estoicismo #shorts #estoicismo")[:250].strip()\n    linhas = [\n        [{"text": "🚀 Publicar em TODAS (YT · IG · FB · TT)", "callback_data": f"est_all:{job_id}"}],\n        [{"text": "▶️ YouTube", "callback_data": f"est_yt:{job_id}"}, {"text": "📸 Instagram", "callback_data": f"est_ig:{job_id}"}],\n        [{"text": "📘 Facebook", "callback_data": f"est_fb:{job_id}"}, {"text": "🎵 TikTok (Inbox)", "callback_data": f"est_tt:{job_id}"}],\n    ]\n    linha_util = [{"text": "📋 Copiar Legenda", "copy_text": {"text": copy_str}}]\n    dl_url = _url_download_estoico(job_id)\n    if dl_url:\n        linha_util.append({"text": "⬇️ Baixar", "url": dl_url})\n    linhas.append(linha_util)\n    com_txt = (comentario_fixado or "").strip()[:250]\n    if com_txt:\n        linhas.append([{"text": "📋 Copiar Comentário", "copy_text": {"text": com_txt}}])')

    # 4. Corte seco inicio/fim (<= 0.05s inicio, <= 0.08s fim) para loop firme
    src = _sub(
        src,
        "silencio_firme",
        '''    # Se houver muitos micro-cortes, junta os menores gaps em vez de truncar o final da fala!
    while len(mesclados) > max_segs:
        menor_i = min(range(len(mesclados) - 1), key=lambda i: mesclados[i + 1][0] - mesclados[i][1])
        mesclados[menor_i] = (mesclados[menor_i][0], mesclados[menor_i + 1][1])
        mesclados.pop(menor_i + 1)

    return _dividir_segmentos_longos(mesclados, max_dur=ESTOICO_MAX_SEG_DUR)''',
        '''    # Se houver muitos micro-cortes, junta os menores gaps em vez de truncar o final da fala!
    while len(mesclados) > max_segs:
        menor_i = min(range(len(mesclados) - 1), key=lambda i: mesclados[i + 1][0] - mesclados[i][1])
        mesclados[menor_i] = (mesclados[menor_i][0], mesclados[menor_i + 1][1])
        mesclados.pop(menor_i + 1)

    # Corte seco de abertura/fechamento (sem respiro morto > 0.08s nas pontas)
    if mesclados:
        try:
            a0, b0 = mesclados[0]
            if b0 - a0 > 0.45:
                mesclados[0] = (round(a0 + min(0.05, max(0.0, pad - 0.05)), 2), b0)
            a1, b1 = mesclados[-1]
            if b1 - a1 > 0.45:
                mesclados[-1] = (a1, round(b1 - min(0.02, max(0.0, pad - 0.08)), 2))
        except Exception:
            pass

    return _dividir_segmentos_longos(mesclados, max_dur=ESTOICO_MAX_SEG_DUR)''',
    )

    # 5. Dourado seletivo (1-2 palavras de impacto em #F0BC4A + base branca limpa)
    src = _sub_span(src, "ouro_seletivo", 'def _criar_png_legenda_estudio(texto, caminho_png, largura=720, altura_faixa=210):', '        y += passo_y\n    im.save(caminho_png)', 'def _criar_png_legenda_estudio(texto, caminho_png, largura=720, altura_faixa=210, palavras_ouro=None):\n    pr = _preset_estoico()\n    im = Image.new("RGBA", (largura, altura_faixa), (0, 0, 0, 0))\n    d = ImageDraw.Draw(im)\n    raw_t = texto.get("chunk") if isinstance(texto, dict) else texto\n    txt_up = re.sub(r"\\s+", " ", str(raw_t or "")).strip().upper()\n    if not txt_up:\n        im.save(caminho_png); return\n    fonte, linhas, tam_f = _auto_ajustar_fonte_legenda(d, txt_up, largura - 136)\n    if not linhas:\n        im.save(caminho_png); return\n    passo_y = int(tam_f * 1.32)\n    idxs_ouro = _selecionar_palavras_ouro([w for ln in linhas for w in ln.split()], palavras_aurelio=palavras_ouro)\n    altura_caixa = min(altura_faixa - 8, len(linhas) * passo_y + 32)\n    y0, x0, x1 = max(4, (altura_faixa - altura_caixa) // 2), 42, largura - 42\n    d.rounded_rectangle([x0, y0, x1, y0 + altura_caixa], radius=14, fill=(10, 10, 12, 208))\n    d.rounded_rectangle([x0, y0 + 8, x0 + 6, y0 + altura_caixa - 8], radius=3, fill=pr["accent"])\n    y, wc = y0 + 16 + passo_y // 2, 0\n    for ln in linhas:\n        pals = ln.split()\n        esp = max(6, d.textbbox((0, 0), " ", font=fonte)[2])\n        lws = [d.textbbox((0, 0), w, font=fonte)[2] for w in pals]\n        cx = max(x0 + 18, (largura - (sum(lws) + esp * max(len(pals) - 1, 0))) // 2)\n        for w, lw in zip(pals, lws):\n            eh_dest = wc in idxs_ouro\n            d.text((cx, y), w, fill=pr["hl"] if eh_dest else (250, 250, 248, 255), font=fonte, anchor="lm", stroke_width=2, stroke_fill=(0, 0, 0, 220))\n            cx += lw + esp; wc += 1\n        y += passo_y\n    im.save(caminho_png)')

    # 6. Punch-in 100%->112% + hook 2.6s + ouro seletivo no lote
    src = _sub_span(src, "queimar_lotes_v15_2", 'def _queimar_legendas_em_lotes(', 'between(t,0,3.5)\'{nxt}"); last = nxt; in_idx += 1', '''def _queimar_legendas_em_lotes(
    video_in,
    legendas,
    video_out,
    prefixo_tmp,
    batch_size=ESTOICO_LEG_BATCH,
    titulo_gancho="",
    dur_total=0.0,
    punch_in_t=0.0,
    palavras_ouro=None,
):
    """Aplica punch-in 112% + legendas ouro seletivo (y=910) + topo continuo + hook curto + barra dourada."""
    pr = _preset_estoico()
    if dur_total <= 0:
        dur_total = _inspecionar_midia(video_in).get("dur", 0.0)
    atual = video_in
    lotes = [legendas[i : i + batch_size] for i in range(0, len(legendas), batch_size)]
    if not lotes:
        lotes = [[]]
    temps_criados = []
    # Dedup visual de chunks contiguos (ouro seletivo nao precisa redesenhar a cada palavra)
    try:
        for b_idx, lote in enumerate(lotes):
            eh_primeiro = b_idx == 0
            eh_ultimo = b_idx == len(lotes) - 1
            destino = video_out if eh_ultimo else f"{prefixo_tmp}_leg_batch_{b_idx}.mp4"
            if not eh_ultimo:
                temps_criados.append(destino)

            inputs = [_FFMPEG_EXE, "-y", "-loglevel", "error", "-i", atual]
            ov_filtros = []
            last = "[0:v]"
            in_idx = 1
            lote_pngs = []

            # Punch-in seco 100% -> 112% na virada de consciencia (so no 1o passe)
            if eh_primeiro and punch_in_t and 1.2 <= float(punch_in_t) <= max(1.3, dur_total - 1.0):
                pt = float(punch_in_t)
                ov_filtros.append(
                    f"[0:v]split=2[vb0][vb1];"
                    f"[vb1]scale=806:1434:flags=fast_bilinear,crop=720:1280:43:64[vbz];"
                    f"[vb0][vbz]overlay=0:0:format=yuv420:enable='gte(t,{pt:.2f})'[vpi]"
                )
                last = "[vpi]"

            # Legendas ouro seletivo (agrupa palavras seguidas do mesmo chunk num unico PNG)
            blocos_vis = []
            for s, e, txt in lote:
                raw_ch = (txt.get("chunk") if isinstance(txt, dict) else str(txt)).strip()
                if blocos_vis and blocos_vis[-1][2] == raw_ch and abs(float(s) - float(blocos_vis[-1][1])) <= 0.35:
                    blocos_vis[-1][1] = float(e)
                else:
                    blocos_vis.append([float(s), float(e), raw_ch])

            for j, (s, e, raw_ch) in enumerate(blocos_vis):
                p_png = f"{prefixo_tmp}_leg_{b_idx}_{j}.png"
                _criar_png_legenda_estudio(raw_ch, p_png, palavras_ouro=palavras_ouro)
                lote_pngs.append(p_png)
                inputs.extend(["-i", p_png])
                nxt = f"[ov{in_idx}]"
                ov_filtros.append(
                    f"{last}[{in_idx}:v]overlay=0:{ESTOICO_LEG_Y}:format=yuv420:enable='between(t,{s:.2f},{e:.2f})'{nxt}"
                )
                last = nxt
                in_idx += 1

            # Topo CONTINUO (0:00 -> fim) + gancho curto (0 -> ESTOICO_HOOK_S) + CTA final (ultimos 3s)
            if eh_primeiro:
                p_fixa = f"{prefixo_tmp}_marca_fixa.png"
                _criar_png_marca_fixa_topo(p_fixa); lote_pngs.append(p_fixa); inputs.extend(["-i", p_fixa])
                nxt = f"[ov{in_idx}]"; ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:0:format=yuv420{nxt}"); last = nxt; in_idx += 1
                p_ini = f"{prefixo_tmp}_marca_ini.png"
                _criar_png_marca_inicio(p_ini, titulo_gancho=titulo_gancho); lote_pngs.append(p_ini); inputs.extend(["-i", p_ini])
                nxt = f"[ov{in_idx}]"; ov_filtros.append(f"{last}[{in_idx}:v]overlay=0:90:format=yuv420:enable='between(t,0,{ESTOICO_HOOK_S:.2f})'{nxt}"); last = nxt; in_idx += 1''')

    # 7. Preview Telegram compacto 480p (acima de ESTOICO_PREVIEW_MAX_MB) preservando master 720p
    src = _sub(
        src,
        "preview_480p",
        '''def _garantir_preview_telegram_mb(caminho_mp4, prefixo_tmp, limite_mb=47.0):
    if not caminho_mp4 or not os.path.exists(caminho_mp4):
        return caminho_mp4
    tam_mb = os.path.getsize(caminho_mp4) / (1024 * 1024)
    if tam_mb <= limite_mb:
        return caminho_mp4
    prev_out = f"{prefixo_tmp}_tgprev.mp4"
    try:
        res = subprocess.run(
            [
                _FFMPEG_EXE, "-y", "-loglevel", "error", "-i", caminho_mp4,
                "-c:v", "libx264", "-preset", "superfast", "-crf", "28", "-threads", "1",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                "-movflags", "+faststart", prev_out,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
        )''',
        '''def _garantir_preview_telegram_mb(caminho_mp4, prefixo_tmp, limite_mb=None):
    if limite_mb is None:
        limite_mb = ESTOICO_PREVIEW_MAX_MB
    if not caminho_mp4 or not os.path.exists(caminho_mp4):
        return caminho_mp4
    tam_mb = os.path.getsize(caminho_mp4) / (1024 * 1024)
    if tam_mb <= limite_mb:
        return caminho_mp4
    prev_out = f"{prefixo_tmp}_tgprev.mp4"
    try:
        res = subprocess.run(
            [
                _FFMPEG_EXE, "-y", "-loglevel", "error", "-i", caminho_mp4,
                "-vf", "scale=480:-2:flags=fast_bilinear",
                "-c:v", "libx264", "-preset", "superfast", "-crf", "28", "-threads", "1",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-ac", "1", "-b:a", "64k",
                "-movflags", "+faststart", prev_out,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
        )''',
    )

    # 8. _aplicar_legendas_em_corte: integra punch-in + ouro seletivo + Aurelio + mix 16 CC-BY 4.0 / lavfi
    src = _sub_span(src, "aplicar_legendas_v15_2", 'def _aplicar_legendas_em_corte(', 'return video_final, legendas, meta_ia, f"ok_{ESTOICO_STYLE}"', '''def _aplicar_legendas_em_corte(video_corte, prefixo_tmp, avisar_progresso=False, titulo_override="", aurelio=None):
    video_final = f"{prefixo_tmp}_final_{int(time.time())}.mp4"
    au = aurelio or {}
    try:
        _definir_etapa_estoico(
            "3/4_gemini",
            "📝 <b>[3/4]</b> Sincronizando legendas ouro seletivo + punch-in + trilha CC-BY 4.0..."
            if avisar_progresso
            else None,
        )
        dur_corte = _inspecionar_midia(video_corte).get("dur", 0.0)
        legendas, meta_ia = _gerar_legendas_e_meta_gemini(video_corte, prefixo_tmp, dur_corte=dur_corte)
        meta_ia = meta_ia or {}
        for k_au in ("capa_texto", "legenda_post", "comentario_fixado"):
            if au.get(k_au):
                meta_ia[k_au] = au[k_au]
        if au.get("gancho_topo"):
            meta_ia["gancho_topo"] = au["gancho_topo"]
        if au.get("legenda_post") and not meta_ia.get("descricao"):
            meta_ia["descricao"] = au["legenda_post"]

        if not legendas:
            _finalizar_sem_legenda_faststart(video_corte, video_final)
            return video_final, [], meta_ia, "ok_solar_sem_legenda"

        punch_in_t = _calcular_punch_in_t(legendas, dur_corte, au.get("punch_in_frase", ""))
        corte_t = _calcular_corte_final_t(legendas, dur_corte)
        meta_ia["punch_in_t"] = punch_in_t

        # Monta texto base da fala + titulo/capa para escolher clima + faixa CC-BY 4.0
        vistos_t, partes_t = set(), []
        for _, _, t_it in legendas:
            ch = (t_it.get("chunk") if isinstance(t_it, dict) else str(t_it)).strip()
            if ch and ch not in vistos_t:
                vistos_t.add(ch); partes_t.append(ch)
        texto_tema = " ".join([
            titulo_override or "",
            au.get("gancho_topo", ""),
            au.get("capa_texto", ""),
            meta_ia.get("titulo", ""),
            " ".join(partes_t),
        ])
        trilha_sel = _escolher_trilha_estoico(texto_tema, aurelio=au)
        trilha_sel["corte_t"] = corte_t

        _definir_etapa_estoico(
            f"4/4_estudio({len(legendas)})",
            f"✨ <b>[4/4]</b> Ouro seletivo + punch-in {punch_in_t:.1f}s + trilha <code>{_esc(trilha_sel.get('titulo',''))}</code> + corte final..."
            if avisar_progresso
            else None,
        )
        tit_gancho = (au.get("gancho_topo") or titulo_override or meta_ia.get("titulo") or "").strip()
        video_ov = f"{prefixo_tmp}_ov_{int(time.time())}.mp4"
        ok_leg, info_leg = _queimar_legendas_em_lotes(
            video_corte,
            legendas,
            video_ov,
            prefixo_tmp,
            titulo_gancho=tit_gancho,
            dur_total=dur_corte,
            punch_in_t=punch_in_t,
            palavras_ouro=au.get("palavras_douradas") or [],
        )
        if not ok_leg:
            registrar_ultimo_erro(f"Legenda overlay fallback: {info_leg[:100]}")
            _finalizar_sem_legenda_faststart(video_corte, video_final)
            meta_ia["diag_legenda"] = f"overlay_erro:{info_leg[:50]}"
            _remover_arquivo_silencioso(video_ov)
            return video_final, legendas, meta_ia, "ok_solar_fallback_sem_overlay"

        # Mixa musica CC-BY 4.0 (-27 dB) / drone lavfi + corte seco + bass hit (-14 dB)
        corte_final_on = au.get("trilha_corte_final", True)
        ok_mix, tag_mix, usada = _mixar_trilha_e_hit_estoico(
            video_ov, video_final, dur_corte, trilha_sel, punch_in_t=punch_in_t, corte_final=corte_final_on
        )
        if ok_mix:
            meta_ia["trilha_info"] = tag_mix
            meta_ia["trilha_titulo"] = usada.get("titulo", "")
            meta_ia["trilha_artista"] = usada.get("artista", "")
            meta_ia["trilha_clima"] = usada.get("clima", "")
            meta_ia["trilha_credito"] = usada.get("credito", "")
            _remover_arquivo_silencioso(video_ov)
        else:
            meta_ia["trilha_info"] = tag_mix
            os.replace(video_ov, video_final)

        return video_final, legendas, meta_ia, f"ok_{ESTOICO_STYLE}"''')

    # 9. Zoom mais calmo em editar_video_estoico + repassa aurelio
    src = _sub(
        src,
        "editar_sig",
        'def editar_video_estoico(caminho_in, prefixo_tmp, avisar_progresso=False, manter_corte=True, titulo_override=""):',
        'def editar_video_estoico(caminho_in, prefixo_tmp, avisar_progresso=False, manter_corte=True, titulo_override="", aurelio=None):',
    )
    src = _sub(
        src,
        "zoom_calmo",
        '''            if idx == 0:
                z_expr = f"1.08+0.36*{ease_expr}"
                sway_expr = "sin(on/36)*(iw*0.005)"
            elif idx % 2 == 0:
                z_expr = f"1.34+0.16*{ease_expr}"
                sway_expr = "sin(on/42)*(iw*0.004)"
            else:
                z_expr = f"1.50-0.16*{ease_expr}"
                sway_expr = "cos(on/46)*(iw*0.004)"''',
        '''            if idx == 0:
                z_expr = f"1.02+0.05*{ease_expr}"
                sway_expr = "sin(on/48)*(iw*0.002)"
            elif idx % 2 == 0:
                z_expr = f"1.04+0.04*{ease_expr}"
                sway_expr = "sin(on/54)*(iw*0.002)"
            else:
                z_expr = f"1.08-0.04*{ease_expr}"
                sway_expr = "cos(on/56)*(iw*0.002)"''',
    )
    src = _sub(
        src,
        "editar_call_leg",
        '''        video_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
            video_corte,
            prefixo_tmp,
            avisar_progresso=avisar_progresso,
            titulo_override=titulo_override,
        )''',
        '''        video_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
            video_corte,
            prefixo_tmp,
            avisar_progresso=avisar_progresso,
            titulo_override=titulo_override,
            aurelio=aurelio,
        )''',
    )

    # 10. Credito CC-BY 4.0 automatico na descricao final (YT/IG/FB/Copiar)
    src = _sub(
        src,
        "desc_ccby",
        '''    corpo = desc_ia or cap or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."
    rodape = f"{tags_txt} {ESTOICO_MENTIONS}".strip() if ESTOICO_MENTIONS else tags_txt
    return f"{titulo}\\n\\n{corpo}\\n\\n{rodape}".strip()''',
        '''    corpo = desc_ia or cap or "Dom Oliver | Estoicismo — disciplina, clareza e autocontrole."
    cred = (job.get("trilha_credito") or "").strip()
    rodape = f"{tags_txt} {ESTOICO_MENTIONS}".strip() if ESTOICO_MENTIONS else tags_txt
    if cred:
        return f"{titulo}\\n\\n{corpo}\\n\\n{cred}\\n\\n{rodape}".strip()
    return f"{titulo}\\n\\n{corpo}\\n\\n{rodape}".strip()''',
    )

    # 11. Previa de revisao + painel publicacao com trilha/punch-in/capa/comentario
    src = _sub(
        src,
        "previa_revisao_v15_2",
        '''    botoes = montar_botoes_estoico_revisao(job_id)

    aviso_leg = ""
    if num_legendas == 0:
        mot_l = f" ({diag_leg})" if diag_leg else ""
        aviso_leg = (
            f"\\n⚠️ <b>Sem legenda agora{_esc(mot_l)}</b> — toque em <b>✏️ Sugerir Mudança</b> e mande "
            "<code>refazer legenda</code> (não perde os cortes!).\\n"
        )

    cap_prev = (
        f"🏛️ <b>Revisão — Dom Oliver | Estoicismo</b>\\n"
        f"📌 Título: <b>{_esc(titulo_sug)}</b>\\n"
        f"🎛️ Estilo: <code>{_esc(status_e)}</code> (sharp={ESTOICO_SHARP:.2f}) | {num_legendas} legendas | {tam_mb:.1f} MB | {elapsed_s}s\\n"
        f"🏷️ Tags: <code>{_esc(' '.join('#' + h for h in hashtags[:6]))}</code>"
        f"{aviso_leg}\\n"
        "<i>1) Baixe/assista · 2) Se quiser ajustar, toque em <b>Sugerir Mudança</b> · "
        "3) Só depois toque em <b>Aprovar Vídeo</b> para publicar.</i>"
    )''',
        '''    com_fix = (job_data.get("comentario_fixado") or "").strip()
    botoes = montar_botoes_estoico_revisao(job_id, comentario_fixado=com_fix)

    aviso_leg = ""
    if num_legendas == 0:
        mot_l = f" ({diag_leg})" if diag_leg else ""
        aviso_leg = (
            f"\\n⚠️ <b>Sem legenda agora{_esc(mot_l)}</b> — toque em <b>✏️ Sugerir Mudança</b> e mande "
            "<code>refazer legenda</code> (não perde os cortes!).\\n"
        )

    extra_lines = []
    if job_data.get("trilha_info"):
        extra_lines.append(f"🎵 Trilha: <code>{_esc(job_data['trilha_info'])}</code>")
    if job_data.get("trilha_credito"):
        extra_lines.append("©️ Crédito CC-BY 4.0 já incluído na legenda de publicação.")
    if job_data.get("capa_texto"):
        extra_lines.append(f"🖼️ Capa: <code>{_esc(job_data['capa_texto'][:60])}</code>")
    if com_fix:
        extra_lines.append(f"💬 Comentário fixado: <i>{_esc(com_fix[:120])}</i>")
    bloco_extra = ("\\n" + "\\n".join(extra_lines)) if extra_lines else ""

    cap_prev = (
        f"🏛️ <b>Revisão — Dom Oliver | Estoicismo</b>\\n"
        f"📌 Título: <b>{_esc(titulo_sug)}</b>\\n"
        f"🎛️ Estilo: <code>{_esc(status_e)}</code> | {num_legendas} legendas | {tam_mb:.1f} MB | {elapsed_s}s\\n"
        f"🏷️ Tags: <code>{_esc(' '.join('#' + h for h in hashtags[:6]))}</code>"
        f"{bloco_extra}"
        f"{aviso_leg}\\n"
        "<i>1) Baixe/assista · 2) Se quiser ajustar, toque em <b>Sugerir Mudança</b> · "
        "3) Só depois toque em <b>Aprovar Vídeo</b> para publicar.</i>"
    )''',
    )

    # 12. Pipeline repassa aurelio e salva metadados de trilha/capa/comentario
    src = _sub(
        src,
        "pipeline_sig",
        'def _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig="", origem="telegram"):',
        'def _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig="", origem="telegram", aurelio=None):',
    )
    src = _sub(
        src,
        "pipeline_call",
        '''        caminho_out, caminho_corte, legendas, meta_ia, status_e = editar_video_estoico(
            caminho_in, prefixo, avisar_progresso=True, manter_corte=True, titulo_override=legenda_orig
        )''',
        '''        caminho_out, caminho_corte, legendas, meta_ia, status_e = editar_video_estoico(
            caminho_in, prefixo, avisar_progresso=True, manter_corte=True, titulo_override=legenda_orig, aurelio=aurelio
        )''',
    )
    src = _sub(
        src,
        "pipeline_job",
        '''            "titulo_manual": bool(legenda_orig.strip()),
            "descricao_ia": meta_ia.get("descricao", ""),
            "hashtags": hashtags,''',
        '''            "titulo_manual": bool(legenda_orig.strip()),
            "descricao_ia": meta_ia.get("descricao", ""),
            "capa_texto": meta_ia.get("capa_texto", ""),
            "comentario_fixado": meta_ia.get("comentario_fixado", ""),
            "trilha_info": meta_ia.get("trilha_info", ""),
            "trilha_titulo": meta_ia.get("trilha_titulo", ""),
            "trilha_artista": meta_ia.get("trilha_artista", ""),
            "trilha_clima": meta_ia.get("trilha_clima", ""),
            "trilha_credito": meta_ia.get("trilha_credito", ""),
            "punch_in_t": meta_ia.get("punch_in_t", 0.0),
            "aurelio": aurelio or {},
            "hashtags": hashtags,''',
    )

    # 13. Web upload worker repassa aurelio
    src = _sub(
        src,
        "web_worker",
        '''def processar_video_estoico_web(caminho_in, prefixo, job_id, legenda_orig="", tam_bytes=0):
    tam_mb = tam_bytes / (1024 * 1024) if tam_bytes else 0.0
    enviar_mensagem_privada(
        f"🏛️ <b>Dom Oliver | Estoicismo — Upload Web ({tam_mb:.1f} MB)</b>\\n"
        "Recebi seu vídeo original! Vou te avisando cada etapa (<b>[1/4] → [4/4]</b>)."
    )
    _executar_pipeline_estoico(
        caminho_in,
        prefixo,
        job_id,
        legenda_orig=legenda_orig,
        origem=f"upload_web({tam_mb:.1f}MB)",
    )''',
        '''def processar_video_estoico_web(caminho_in, prefixo, job_id, legenda_orig="", tam_bytes=0, aurelio=None):
    tam_mb = tam_bytes / (1024 * 1024) if tam_bytes else 0.0
    enviar_mensagem_privada(
        f"🏛️ <b>Dom Oliver | Estoicismo — Upload Web ({tam_mb:.1f} MB)</b>\\n"
        "Recebi seu vídeo original! Vou te avisando cada etapa (<b>[1/4] → [4/4]</b>)."
    )
    _executar_pipeline_estoico(
        caminho_in,
        prefixo,
        job_id,
        legenda_orig=legenda_orig,
        origem=f"upload_web({tam_mb:.1f}MB)",
        aurelio=aurelio,
    )''',
    )

    # 14. Telegram caption tambem aceita JSON do Aurelio
    src = _sub(
        src,
        "tg_aurelio",
        '    _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig=legenda_orig, origem="telegram")',
        '''    au_tg = _extrair_aurelio_json(legenda_orig) if "{" in legenda_orig else {}
    tit_tg = au_tg.get("gancho_topo", "") if au_tg else legenda_orig
    _executar_pipeline_estoico(caminho_in, prefixo, job_id, legenda_orig=tit_tg, origem="telegram", aurelio=au_tg)''',
    )

    # 15. Painel publicacao + botoes passam comentario_fixado
    src = _sub(
        src,
        "painel_pub_btn",
        '    enviar_mensagem_privada(msg, reply_markup=montar_botoes_estoico_publicar(job_id, desc))',
        '    enviar_mensagem_privada(msg, reply_markup=montar_botoes_estoico_publicar(job_id, desc, job.get("comentario_fixado", "")))',
    )
    src = _sub(
        src,
        "rev_btn_est",
        '''        enviar_mensagem_privada(
            "↩️ Voltamos para a <b>Revisão</b>. Baixe/assista ou sugira mudanças antes de aprovar.",
            reply_markup=montar_botoes_estoico_revisao(job_id),
        )''',
        '''        enviar_mensagem_privada(
            "↩️ Voltamos para a <b>Revisão</b>. Baixe/assista ou sugira mudanças antes de aprovar.",
            reply_markup=montar_botoes_estoico_revisao(job_id, job.get("comentario_fixado", "")),
        )''',
    )
    src = _sub(
        src,
        "reproc_leg",
        '''            novo_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
                corte_path, prefixo, avisar_progresso=True, titulo_override=tit_ov
            )''',
        '''            novo_final, legendas, meta_ia, status_e = _aplicar_legendas_em_corte(
                corte_path, prefixo, avisar_progresso=True, titulo_override=tit_ov, aurelio=job.get("aurelio") or {}
            )''',
    )

    # 16. /health mostra status completo v15.2
    src = _sub(
        src,
        "health_v15_2",
        '        f"Legenda Motor: {_status_legenda_motor()} | topo=continuo | karaoke=ativo",',
        '        f"Legenda Motor: {_status_legenda_motor()} | topo=continuo(hook={ESTOICO_HOOK_S:.1f}s) | ouro=seletivo | punch_in=groq_sync | trilhas={len(CATALOGO_TRILHAS)}_ccby4+4_lavfi | clima_default={ESTOICO_CLIMA_DEFAULT} | preview_tg=480p | aurelio_json=ativo",',
    )

    # 17. /upload HTML + textarea opcional "3) JSON do Aurelio" (enviado via base64url ?a=)
    src = _sub(
        src,
        "upload_css",
        "input[type=file],input[type=text]{width:100%;box-sizing:border-box;padding:12px;border-radius:10px;",
        "input[type=file],input[type=text],textarea{width:100%;box-sizing:border-box;padding:12px;border-radius:10px;",
    )
    src = _sub(
        src,
        "upload_textarea",
        '''                "<input type='text' id='t' maxlength='90' placeholder='Ex.: Disciplina vence motivação'>"
                "<button id='btn' onclick='subir()'>Enviar para Edição Turbo Estúdio</button>"''',
        '''                "<input type='text' id='t' maxlength='90' placeholder='Ex.: Disciplina vence motivação'>"
                "<label>3) JSON do Aurélio (opcional — musica, clima_audio, palavras_douradas, capa_texto...)</label>"
                "<textarea id='a' rows='4' placeholder='{&quot;clima_audio&quot;:&quot;foco_disciplina&quot;,&quot;musica&quot;:&quot;Juggernaut&quot;,&quot;palavras_douradas&quot;:[&quot;disciplina&quot;]}'></textarea>"
                "<button id='btn' onclick='subir()'>Enviar para Edição Turbo Estúdio</button>"''',
    )
    src = _sub(
        src,
        "upload_js",
        '''                "x.open('POST','/upload?k='+encodeURIComponent(k)+'&t='+encodeURIComponent(t),true);"''',
        '''                "var araw=document.getElementById('a').value.trim(),ab64='';"
                "if(araw){try{ab64=btoa(unescape(encodeURIComponent(araw))).split('+').join('-').split('/').join('_').replace(/=+$/,'');}catch(e){}}"
                "x.open('POST','/upload?k='+encodeURIComponent(k)+'&t='+encodeURIComponent(t)+(ab64?'&a='+ab64:''),true);"''',
    )
    src = _sub(
        src,
        "upload_post",
        '''        legenda_orig = (qs.get("t") or [""])[0].strip()[:120]''',
        '''        legenda_orig = (qs.get("t") or [""])[0].strip()[:120]
        aurelio_post = {}
        ab64_in = (qs.get("a") or [""])[0].strip()
        if ab64_in:
            try:
                import base64 as _b64
                pad_b = "=" * ((4 - len(ab64_in) % 4) % 4)
                raw_a = _b64.urlsafe_b64decode((ab64_in + pad_b).encode("ascii")).decode("utf-8", errors="ignore")
                aurelio_post = _extrair_aurelio_json(raw_a)
            except Exception:
                aurelio_post = {}''',
    )
    src = _sub(
        src,
        "upload_thread",
        "            args=(caminho_in, prefixo, job_id, legenda_orig, recebido),",
        "            args=(caminho_in, prefixo, job_id, legenda_orig, recebido, aurelio_post),",
    )

    return src


def _main():
    base_src = _baixar_e_validar_base()
    final_src = _aplicar_patches_v15_2(base_src)
    with open(OUT_V15_2, "w", encoding="utf-8") as f:
        f.write(final_src)
    n_lin = final_src.count("\n") + 1
    print(f"[v15.2 boot] OK! {n_lin} linhas, {len(final_src.encode('utf-8'))} bytes (16 trilhas CC-BY 4.0 embutidas)")
    if os.environ.get("MAGNUM_ONLY_BUILD") == "1":
        print("[v15.2 boot] MAGNUM_ONLY_BUILD=1 -> validado sem subir servidor.")
        return
    ns = {"__name__": "__main__", "__file__": OUT_V15_2}
    exec(compile(final_src, OUT_V15_2, "exec"), ns)


if __name__ == "__main__":
    _main()
