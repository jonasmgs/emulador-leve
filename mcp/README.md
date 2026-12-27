# MCP do Emulador Leve

Conecte a sua IA (Claude Code, Cursor, etc.) ao Emulador Leve instalado no
seu PC. A IA passa a controlar o emulador sozinha: abrir, instalar APK,
tocar na tela, tirar screenshot, ler os botões, trocar o tamanho da tela
e o idioma — ótimo para testar aplicativo sem ficar clicando na mão.

O MCP fica **no PC, do lado do emulador** (não dentro do Android). É um
arquivo Python puro, sem dependências, sem rede: só conversa com o `adb`
local. Grátis.

## Ferramentas (13)

| Ferramenta | O que faz |
|---|---|
| `abrir_emulador` | Abre o Emulador Leve (AVD Leve, 2 GB de RAM) |
| `instalar_apk` | Instala um `.apk` do PC (`caminho`) |
| `abrir_app` / `fechar_app` | Abre/fecha app pelo pacote (ex.: `com.jonas.vence`) |
| `screenshot` | Foto da tela atual (PNG) |
| `ler_tela` | Textos e botões da tela com coordenadas do centro |
| `tocar` | Toque em `x, y` |
| `deslizar` | Deslize de `x1,y1` até `x2,y2` (rolar/arrastar) |
| `digitar_texto` | Digita no campo focado |
| `apertar_botao` | `voltar`, `home`, `enter`, `menu`, `recentes`, `apagar`, `tab` |
| `trocar_tela` | 10 perfis: `pequeno`, `medio`, `poco`, `grande`, `tablet`, `iphone-se`, `iphone`, `iphone-max`, `ipad`, `padrao` (iPhone/iPad é só o tamanho; continua Android) |
| `trocar_idioma` | `pt-BR`, `en-US`, `es-ES`, `fr-FR`, `de-DE`, `it-IT`, `hi-IN`, `ar-EG`, `id-ID`, `ja-JP` |
| `listar_apps` | Apps instalados no emulador |

## Como conectar

Pré-requisitos: Emulador Leve instalado e Python 3 no PC
(https://www.python.org/downloads/ — marque "Add Python to PATH").

O arquivo do servidor é `emulador_leve_mcp.py`, nesta pasta `mcp`.
Ele acha o `adb` sozinho na instalação do Emulador Leve
(`%USERPROFILE%\EmuladorLeve`). Se o seu adb estiver em outro lugar,
defina a variável `ADB_PATH` na configuração.

### Claude Code

Na pasta do seu projeto:

```bash
claude mcp add emulador-leve -- python C:\Users\SeuNome\EmuladorLeve\mcp\emulador_leve_mcp.py
```

Ou no arquivo `.mcp.json` do projeto:

```json
{
  "mcpServers": {
    "emulador-leve": {
      "command": "python",
      "args": ["C:\\Users\\SeuNome\\EmuladorLeve\\mcp\\emulador_leve_mcp.py"]
    }
  }
}
```

### Cursor

Em Settings → MCP → Add new MCP server, ou no arquivo `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "emulador-leve": {
      "command": "python",
      "args": ["C:\\Users\\SeuNome\\EmuladorLeve\\mcp\\emulador_leve_mcp.py"]
    }
  }
}
```

### Outros clientes MCP (stdio)

Qualquer cliente MCP que rode servidor local por stdio usa a mesma
configuração acima: comando `python` + caminho do `emulador_leve_mcp.py`.

Troque `SeuNome` pelo seu usuário do Windows. Se o Python for o da
Microsoft Store, o comando pode ser `python3` ou `py`.

## Como usar (exemplo de pedido para a IA)

> Abre o emulador, instala o `meu-app.apk`, abre o app, lê a tela,
> toca em "Adicionar", preenche o formulário e me mostra o screenshot.
> Depois troca a tela para `pequeno` e confere se o layout quebra.

## Segurança

- Só `adb` **local**: o servidor não abre porta de rede nem acessa a internet.
- **Sem comando arbitrário**: cada ferramenta monta um comando fixo, com
  argumentos validados (nome de pacote, coordenadas, perfil e idioma em
  listas fechadas). Não existe ferramenta de "rodar comando".
- Quem pode usar é só a IA que você conectar, no seu próprio PC.

## Testar sem emulador

```bash
python testar_protocolo.py
```

Sobe o servidor em modo mock e confere o protocolo (initialize,
lista de ferramentas e chamadas), sem tocar em emulador nenhum.
