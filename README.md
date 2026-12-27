# Emulador Leve

Um celular Android que roda numa janela do Windows — leve, sem Play Store e sem propaganda. Serve para testar aplicativos (`.apk`) no PC, igual a um celular de verdade.

![Emulador Leve aberto na tela do PC](imagens/emulador-na-tela-do-pc.png)

*Foto real: o Emulador Leve aberto na tela do PC, com um aplicativo rodando dentro dele.*

![Aplicativo rodando dentro do emulador](imagens/app-rodando-no-emulador.png)

## O que é

- Android 11 (API 30), imagem oficial do Google (`google_apis x86_64`)
- Tela 1920×1080, 2 GB de RAM, 2 núcleos, aceleração de vídeo do PC (`-gpu host`)
- Sem Play Store, sem serviços do Google e sem propaganda — só o Android puro e os apps que você instalar
- Muda de idioma igual a um celular (Configurações > Sistema > Idiomas), ótimo para testar app em várias línguas

## Como funciona

O instalador (`instalar-emulador.ps1`) faz tudo sozinho:

1. Baixa as ferramentas oficiais do Google (Android SDK) e o Java, se precisar — só de sites oficiais, nada pago
2. Instala o emulador + a imagem do Android 11
3. Cria o aparelho virtual **Leve** já configurado
4. Cria dois atalhos na área de trabalho: **Emulador Leve** (abre o emulador) e **APKs do Emulador** (pasta para guardar seus `.apk` organizados)

Na instalação ele baixa cerca de **2 GB**; instalado, ocupa uns **5 GB**.

## Requisitos

- Windows 10 ou 11, 64 bits
- Cerca de 8 GB livres no disco
- Internet só na instalação
- Virtualização ligada na BIOS/UEFI (Intel VT-x ou AMD SVM) — se o emulador não abrir ou ficar muito lento, é isso

## Como instalar

Baixe o pacote pronto no Drive: https://drive.google.com/drive/folders/1woRLEm7_QrKzD_6_7FR4E83n4ZSkG9k3

Ou baixe deste repositório o `instalar-emulador.ps1` e o `LEIA-ME.txt`. Depois:

1. Clique com o botão direito em `instalar-emulador.ps1` → **Executar com o PowerShell**
   - Se o Windows bloquear, abra o PowerShell na pasta e rode:
     `powershell -ExecutionPolicy Bypass -File .\instalar-emulador.ps1`
2. Espere baixar e instalar (pode demorar, é normal)
3. Abra pelo atalho **Emulador Leve** na área de trabalho e espere o Android ligar (a primeira vez demora mais)

## Como instalar um aplicativo (.apk)

- Com o emulador ligado, **arraste o arquivo `.apk` para dentro da janela dele** — instala sozinho
- Ou pelo terminal: `adb install nome-do-app.apk`
- A pasta **APKs do Emulador** é só para guardar os arquivos organizados; jogar o `.apk` nela **não** instala sozinho

## Onde fica instalado

Na pasta `EmuladorLeve` dentro da sua pasta de usuário (ex.: `C:\Users\SeuNome\EmuladorLeve`). Para desinstalar, apague essa pasta, os dois atalhos e a pasta `.android\avd\Leve.avd`.

---

Tudo que o instalador baixa vem dos sites oficiais do Google e do Eclipse Adoptium (Java). Nada é pago.
