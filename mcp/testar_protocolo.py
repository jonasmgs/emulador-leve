#!/usr/bin/env python3
# Prova do protocolo MCP sem emulador: sobe o servidor em modo mock,
# faz initialize, tools/list e chama screenshot, ler_tela, tocar,
# trocar_tela, listar_apps e uma ferramenta invalida.
import json
import os
import subprocess
import sys

aqui = os.path.dirname(os.path.abspath(__file__))
env = dict(os.environ, EMULADOR_LEVE_MOCK="1")
proc = subprocess.Popen(
    [sys.executable, os.path.join(aqui, "emulador_leve_mcp.py")],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)


def enviar(msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def receber():
    return json.loads(proc.stdout.readline())


enviar({"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                   "clientInfo": {"name": "teste", "version": "0"}}})
r = receber()
assert r["result"]["serverInfo"]["name"] == "emulador-leve", r
print("initialize OK:", r["result"]["serverInfo"])

enviar({"jsonrpc": "2.0", "method": "notifications/initialized"})
enviar({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
r = receber()
nomes = [t["name"] for t in r["result"]["tools"]]
print(f"tools/list OK: {len(nomes)} ferramentas:", ", ".join(nomes))
assert len(nomes) == 13

for i, (nome, args) in enumerate([
        ("screenshot", {}),
        ("ler_tela", {}),
        ("tocar", {"x": 540, "y": 1860}),
        ("trocar_tela", {"perfil": "pequeno"}),
        ("trocar_idioma", {"idioma": "en-US"}),
        ("listar_apps", {}),
        ("abrir_app", {"pacote": "com.jonas.vence"}),
        ("abrir_app", {"pacote": "pacote invalido; rm -rf"}),
        ("ferramenta_que_nao_existe", {}),
], start=3):
    enviar({"jsonrpc": "2.0", "id": i, "method": "tools/call",
            "params": {"name": nome, "arguments": args}})
    r = receber()
    conteudo = r["result"]["content"]
    resumo = conteudo[0].get("text") or f"[imagem {conteudo[0]['mimeType']}]"
    print(f"tools/call {nome}: isError={r['result']['isError']} -> "
          f"{resumo[:110]!r}")

proc.stdin.close()
proc.wait(timeout=10)
print("PROVA OK: protocolo MCP respondeu a tudo, servidor encerrou limpo.")
