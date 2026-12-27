#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP do Emulador Leve — servidor MCP leve (Python puro, sem dependencias).

Fica no PC, do lado do emulador (NAO dentro do Android). A IA do usuario
(Claude Code, Cursor, etc.) conecta por stdio e controla o emulador local
via adb: abrir, instalar APK, tocar, screenshot, ler a tela, trocar
tela/idioma, listar/fechar apps.

Seguranca:
- So adb LOCAL (emulador nesta maquina). Sem rede externa, sem servidor HTTP.
- Sem comando arbitrario: cada ferramenta monta um comando adb fixo,
  com argumentos validados (pacote, coordenadas, perfil, idioma em lista).
- Nenhum shell=True; subprocess sempre com lista de argumentos.

Uso:  python emulador_leve_mcp.py
Teste sem emulador (mock):  EMULADOR_LEVE_MOCK=1 python emulador_leve_mcp.py

Variaveis opcionais:
  ADB_PATH            caminho do adb.exe
  EMULADOR_LEVE_HOME  pasta do Emulador Leve (padrao: ~/EmuladorLeve)
  EMULADOR_LEVE_AVD   nome do aparelho virtual (padrao: Leve)
"""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

VERSAO = "1.0.0"
MOCK = os.environ.get("EMULADOR_LEVE_MOCK") == "1"
AVD = os.environ.get("EMULADOR_LEVE_AVD", "Leve")

PERFIS_TELA = {
    "pequeno":    ("720x1280", 320),
    "medio":      ("1080x1920", 420),
    "poco":       ("1220x2712", 480),
    "grande":     ("1440x3120", 560),
    "tablet":     ("1600x2560", 320),
    "iphone-se":  ("750x1334", 326),
    "iphone":     ("1179x2556", 460),
    "iphone-max": ("1290x2796", 460),
    "ipad":       ("1640x2360", 264),
    "padrao":     (None, None),
}

IDIOMAS = ["pt-BR", "en-US", "es-ES", "fr-FR", "de-DE", "it-IT",
           "hi-IN", "ar-EG", "id-ID", "ja-JP"]

BOTOES = {"voltar": 4, "home": 3, "enter": 66, "menu": 82,
          "recentes": 187, "apagar": 67, "tab": 61}

RE_PACOTE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


class ErroFerramenta(Exception):
    pass


# ---------------------------------------------------------------- adb ----
def _candidatos(*relativos):
    home = os.environ.get("EMULADOR_LEVE_HOME") or os.path.join(
        os.path.expanduser("~"), "EmuladorLeve")
    aqui = os.path.dirname(os.path.abspath(__file__))
    bases = [home, os.path.dirname(aqui), aqui, r"D:\ferramentas"]
    for base in bases:
        for rel in relativos:
            yield os.path.join(base, rel)


def achar_adb():
    env = os.environ.get("ADB_PATH")
    if env and os.path.isfile(env):
        return env
    for cand in _candidatos(os.path.join("android-sdk", "platform-tools", "adb.exe"),
                            os.path.join("platform-tools", "adb.exe"),
                            os.path.join("android-sdk", "platform-tools", "adb"),
                            os.path.join("platform-tools", "adb")):
        if os.path.isfile(cand):
            return cand
    achado = shutil.which("adb")
    if achado:
        return achado
    raise ErroFerramenta(
        "Nao achei o adb. Instale o Emulador Leve ou defina ADB_PATH.")


def achar_emulador():
    for cand in _candidatos(os.path.join("android-sdk", "emulator", "emulator.exe"),
                            os.path.join("emulator", "emulator.exe"),
                            os.path.join("android-sdk", "emulator", "emulator")):
        if os.path.isfile(cand):
            return cand
    raise ErroFerramenta(
        "Nao achei o emulator.exe. Instale o Emulador Leve primeiro.")


def adb(*args, timeout=60, binario=False):
    """Roda um comando adb fixo (lista de argumentos, sem shell)."""
    if MOCK:
        return _adb_mock(args, binario)
    cmd = [achar_adb()] + [str(a) for a in args]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ErroFerramenta(f"adb demorou demais: {' '.join(map(str, args))}")
    if binario:
        if r.returncode != 0:
            raise ErroFerramenta(r.stderr.decode("utf-8", "replace").strip()
                                 or "adb falhou")
        return r.stdout
    saida = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
    if r.returncode != 0:
        raise ErroFerramenta(saida or "adb falhou")
    return saida


def _adb_mock(args, binario):
    a = [str(x) for x in args]
    if binario:  # screenshot: PNG 1x1 valido
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
            "Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")
    if a[:1] == ["devices"]:
        return "List of devices attached\nemulator-5554\tdevice"
    if "uiautomator" in a:
        return "UI hierchary dumped to: /sdcard/window_dump.xml"
    if a[:2] == ["shell", "cat"]:
        return ('<?xml version="1.0" encoding="UTF-8"?>'
                '<hierarchy><node text="Vence" class="android.widget.TextView" '
                'bounds="[40,80][400,160]" clickable="false"/>'
                '<node text="Adicionar" class="android.widget.Button" '
                'bounds="[40,1800][1040,1920]" clickable="true"/></hierarchy>')
    if a[:3] == ["shell", "pm", "list"]:
        return "package:com.jonas.vence\npackage:com.exemplo.app"
    return "OK (mock): " + " ".join(a)


def exigir_emulador():
    saida = adb("devices", timeout=15)
    ligados = [l for l in saida.splitlines()
               if l.strip().endswith("\tdevice") or l.strip().endswith(" device")]
    if not ligados:
        raise ErroFerramenta(
            "Emulador desligado. Use a ferramenta abrir_emulador e espere ligar.")
    return ligados[0].split()[0]


def validar_pacote(pacote):
    if not isinstance(pacote, str) or not RE_PACOTE.match(pacote):
        raise ErroFerramenta(f"Nome de pacote invalido: {pacote!r} "
                             "(ex.: com.jonas.vence)")
    return pacote


def validar_coord(valor, nome):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErroFerramenta(f"{nome} precisa ser numero.")
    v = int(valor)
    if not 0 <= v <= 10000:
        raise ErroFerramenta(f"{nome} fora do limite (0 a 10000): {v}")
    return v


def texto(s):
    return {"content": [{"type": "text", "text": s}], "isError": False}


# ---------------------------------------------------------- ferramentas ----
def t_abrir_emulador(_args):
    try:
        aparelho = exigir_emulador()
        return texto(f"Emulador ja esta ligado ({aparelho}).")
    except ErroFerramenta:
        pass
    if MOCK:
        return texto("OK (mock): emulador abriria agora (AVD Leve).")
    exe = achar_emulador()
    env = dict(os.environ)
    env.setdefault("ANDROID_AVD_HOME",
                   os.path.join(os.path.expanduser("~"), ".android", "avd"))
    kwargs = {"env": env, "stdout": subprocess.DEVNULL,
              "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([exe, "-avd", AVD, "-no-boot-anim", "-no-snapshot",
                      "-gpu", "host", "-memory", "2048", "-cores", "2"],
                     **kwargs)
    return texto("Abrindo o Emulador Leve (AVD %s). Espere o Android ligar "
                 "(a 1a vez demora mais) e chame screenshot ou ler_tela." % AVD)


def t_instalar_apk(args):
    caminho = args.get("caminho", "")
    if not isinstance(caminho, str) or not caminho.lower().endswith(".apk"):
        raise ErroFerramenta("caminho precisa apontar para um arquivo .apk")
    if not MOCK and not os.path.isfile(caminho):
        raise ErroFerramenta(f"Arquivo nao encontrado: {caminho}")
    exigir_emulador()
    saida = adb("install", "-r", caminho, timeout=300)
    return texto(f"APK instalado: {os.path.basename(caminho)}\n{saida}")


def t_abrir_app(args):
    pacote = validar_pacote(args.get("pacote", ""))
    exigir_emulador()
    adb("shell", "monkey", "-p", pacote,
        "-c", "android.intent.category.LAUNCHER", "1", timeout=30)
    return texto(f"App aberto: {pacote}")


def t_fechar_app(args):
    pacote = validar_pacote(args.get("pacote", ""))
    exigir_emulador()
    adb("shell", "am", "force-stop", pacote, timeout=30)
    return texto(f"App fechado: {pacote}")


def t_screenshot(_args):
    exigir_emulador()
    png = adb("exec-out", "screencap", "-p", timeout=30, binario=True)
    if not png.startswith(b"\x89PNG"):
        raise ErroFerramenta("Screenshot nao veio como PNG. Emulador ligou?")
    return {"content": [
        {"type": "image", "data": base64.b64encode(png).decode(),
         "mimeType": "image/png"},
        {"type": "text", "text": f"Screenshot do emulador ({len(png)} bytes)."}],
        "isError": False}


def t_tocar(args):
    x = validar_coord(args.get("x"), "x")
    y = validar_coord(args.get("y"), "y")
    exigir_emulador()
    adb("shell", "input", "tap", x, y, timeout=15)
    return texto(f"Toque em ({x}, {y}).")


def t_deslizar(args):
    x1 = validar_coord(args.get("x1"), "x1")
    y1 = validar_coord(args.get("y1"), "y1")
    x2 = validar_coord(args.get("x2"), "x2")
    y2 = validar_coord(args.get("y2"), "y2")
    dur = args.get("duracao_ms", 300)
    if isinstance(dur, bool) or not isinstance(dur, (int, float)) \
            or not 50 <= int(dur) <= 5000:
        raise ErroFerramenta("duracao_ms precisa ficar entre 50 e 5000.")
    exigir_emulador()
    adb("shell", "input", "swipe", x1, y1, x2, y2, int(dur), timeout=15)
    return texto(f"Deslize de ({x1},{y1}) para ({x2},{y2}).")


def t_digitar_texto(args):
    valor = args.get("texto", "")
    if not isinstance(valor, str) or not valor or len(valor) > 500:
        raise ErroFerramenta("texto vazio ou longo demais (max. 500).")
    if any(ord(c) < 32 for c in valor):
        raise ErroFerramenta("texto com caractere de controle nao permitido.")
    exigir_emulador()
    # input text: espaco vira %s e caracteres de shell sao escapados.
    escapado = valor.replace("\\", "\\\\")
    for c in " \"'&|;<>()$`!#*?~":
        escapado = escapado.replace(c, "\\" + c)
    escapado = escapado.replace("\\ ", "%s")
    adb("shell", "input", "text", escapado, timeout=30)
    return texto(f"Texto digitado ({len(valor)} caracteres).")


def t_apertar_botao(args):
    botao = args.get("botao", "")
    if botao not in BOTOES:
        raise ErroFerramenta("botao precisa ser um de: " + ", ".join(BOTOES))
    exigir_emulador()
    adb("shell", "input", "keyevent", BOTOES[botao], timeout=15)
    return texto(f"Botao apertado: {botao}.")


def t_ler_tela(_args):
    exigir_emulador()
    adb("shell", "uiautomator", "dump", "/sdcard/window_dump.xml", timeout=30)
    xml = adb("shell", "cat", "/sdcard/window_dump.xml", timeout=30)
    try:
        raiz = ET.fromstring(xml[xml.index("<"):])
    except (ValueError, ET.ParseError):
        raise ErroFerramenta("Nao consegui ler a tela (dump invalido).")
    itens = []
    for no in raiz.iter("node"):
        rotulo = (no.get("text") or no.get("content-desc") or "").strip()
        clicavel = no.get("clickable") == "true"
        if not rotulo and not clicavel:
            continue
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", no.get("bounds", ""))
        if not m:
            continue
        x1, y1, x2, y2 = map(int, m.groups())
        if x2 <= x1 or y2 <= y1:
            continue
        itens.append({
            "texto": rotulo,
            "classe": (no.get("class") or "").rsplit(".", 1)[-1],
            "clicavel": clicavel,
            "centro": [(x1 + x2) // 2, (y1 + y2) // 2],
            "limites": [x1, y1, x2, y2],
        })
        if len(itens) >= 200:
            break
    return texto(json.dumps(
        {"elementos": itens,
         "dica": "Use o centro do elemento na ferramenta tocar."},
        ensure_ascii=False, indent=1))


def t_trocar_tela(args):
    perfil = args.get("perfil", "")
    if perfil not in PERFIS_TELA:
        raise ErroFerramenta("perfil precisa ser um de: "
                             + ", ".join(PERFIS_TELA))
    exigir_emulador()
    tamanho, densidade = PERFIS_TELA[perfil]
    if tamanho is None:
        adb("shell", "wm", "size", "reset", timeout=15)
        adb("shell", "wm", "density", "reset", timeout=15)
        return texto("Tela de volta ao padrao do emulador.")
    adb("shell", "wm", "size", tamanho, timeout=15)
    adb("shell", "wm", "density", densidade, timeout=15)
    return texto(f"Tela agora: perfil {perfil} ({tamanho} @{densidade}). "
                 "iPhone/iPad e so o tamanho; continua Android.")


def t_trocar_idioma(args):
    idioma = args.get("idioma", "")
    if idioma not in IDIOMAS:
        raise ErroFerramenta("idioma precisa ser um de: " + ", ".join(IDIOMAS))
    exigir_emulador()
    adb("shell", "setprop", "persist.sys.locale", idioma, timeout=15)
    adb("shell", "setprop", "ctl.restart", "zygote", timeout=15)
    return texto(f"Idioma trocado para {idioma}. O Android reinicia a "
                 "interface; espere alguns segundos e chame ler_tela.")


def t_listar_apps(args):
    exigir_emulador()
    comando = ["shell", "pm", "list", "packages"]
    if not args.get("todos"):
        comando.append("-3")  # so apps instalados pelo usuario
    saida = adb(*comando, timeout=30)
    pacotes = sorted(l.split(":", 1)[1].strip()
                     for l in saida.splitlines() if l.startswith("package:"))
    return texto(json.dumps({"apps": pacotes, "total": len(pacotes)},
                            ensure_ascii=False, indent=1))


def _obj(props, required):
    return {"type": "object", "properties": props, "required": required}


_NUM = {"type": "number"}
_STR = {"type": "string"}

FERRAMENTAS = [
    ("abrir_emulador", "Abre o Emulador Leve (se ja estiver ligado, avisa).",
     _obj({}, []), t_abrir_emulador),
    ("instalar_apk", "Instala um arquivo .apk do PC no emulador.",
     _obj({"caminho": dict(_STR, description="Caminho completo do .apk")},
          ["caminho"]), t_instalar_apk),
    ("abrir_app", "Abre um app pelo nome do pacote (ex.: com.jonas.vence).",
     _obj({"pacote": _STR}, ["pacote"]), t_abrir_app),
    ("fechar_app", "Fecha um app pelo nome do pacote (force-stop).",
     _obj({"pacote": _STR}, ["pacote"]), t_fechar_app),
    ("screenshot", "Tira foto da tela atual do emulador (imagem PNG).",
     _obj({}, []), t_screenshot),
    ("tocar", "Toca num ponto da tela (coordenadas em pixels).",
     _obj({"x": _NUM, "y": _NUM}, ["x", "y"]), t_tocar),
    ("deslizar", "Desliza o dedo de um ponto a outro (rolar, arrastar).",
     _obj({"x1": _NUM, "y1": _NUM, "x2": _NUM, "y2": _NUM,
           "duracao_ms": dict(_NUM, description="Padrao 300")},
          ["x1", "y1", "x2", "y2"]), t_deslizar),
    ("digitar_texto", "Digita texto no campo focado.",
     _obj({"texto": _STR}, ["texto"]), t_digitar_texto),
    ("apertar_botao", "Aperta um botao do aparelho.",
     _obj({"botao": {"type": "string", "enum": list(BOTOES)}},
          ["botao"]), t_apertar_botao),
    ("ler_tela", "Le a tela: textos e botoes com coordenadas do centro, "
                  "para tocar sem adivinhar.",
     _obj({}, []), t_ler_tela),
    ("trocar_tela", "Simula a tela de outro celular (10 perfis). "
                     "iPhone/iPad e so tamanho; continua Android.",
     _obj({"perfil": {"type": "string", "enum": list(PERFIS_TELA)}},
          ["perfil"]), t_trocar_tela),
    ("trocar_idioma", "Troca o idioma do Android do emulador.",
     _obj({"idioma": {"type": "string", "enum": IDIOMAS}},
          ["idioma"]), t_trocar_idioma),
    ("listar_apps", "Lista os apps instalados (pacotes).",
     _obj({"todos": {"type": "boolean",
                     "description": "true inclui apps do sistema"}},
          []), t_listar_apps),
]
POR_NOME = {nome: fn for nome, _d, _s, fn in FERRAMENTAS}


# ------------------------------------------------------------- protocolo ----
def responder(id_, resultado=None, erro=None):
    msg = {"jsonrpc": "2.0", "id": id_}
    if erro is not None:
        msg["error"] = erro
    else:
        msg["result"] = resultado
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def tratar(msg):
    metodo = msg.get("method", "")
    id_ = msg.get("id")
    params = msg.get("params") or {}
    if metodo == "initialize":
        responder(id_, {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "emulador-leve", "version": VERSAO},
        })
    elif metodo.startswith("notifications/"):
        pass  # notificacao nao tem resposta
    elif metodo == "ping":
        responder(id_, {})
    elif metodo == "tools/list":
        responder(id_, {"tools": [
            {"name": nome, "description": desc, "inputSchema": schema}
            for nome, desc, schema, _fn in FERRAMENTAS]})
    elif metodo == "tools/call":
        nome = params.get("name", "")
        fn = POR_NOME.get(nome)
        if fn is None:
            responder(id_, {"content": [{"type": "text",
                        "text": f"Ferramenta desconhecida: {nome}"}],
                        "isError": True})
            return
        try:
            responder(id_, fn(params.get("arguments") or {}))
        except ErroFerramenta as e:
            responder(id_, {"content": [{"type": "text", "text": str(e)}],
                            "isError": True})
        except Exception as e:  # nao derruba o servidor
            responder(id_, {"content": [{"type": "text",
                        "text": f"Erro inesperado: {e}"}], "isError": True})
    elif id_ is not None:
        responder(id_, erro={"code": -32601,
                             "message": f"Metodo nao suportado: {metodo}"})


def main():
    for linha in sys.stdin:
        linha = linha.strip()
        if not linha:
            continue
        try:
            msg = json.loads(linha)
        except json.JSONDecodeError:
            continue
        tratar(msg)


if __name__ == "__main__":
    main()
