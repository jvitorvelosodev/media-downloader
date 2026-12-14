# Media Downloader 3.0

**A Windows desktop media utility built with Python, Tkinter, yt-dlp and FFmpeg.**  
**Um utilitário desktop para Windows desenvolvido com Python, Tkinter, yt-dlp e FFmpeg.**

![Platform](https://img.shields.io/badge/platform-Windows-0078D6)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![Version](https://img.shields.io/badge/version-3.0-ff5a1f)

> **Responsible use / Uso responsável**
>
> Use this application only for media you own, are licensed to download, are in the public domain, or that you otherwise have permission to save. You are responsible for complying with copyright law and the applicable platform terms.
>
> Utilize este aplicativo apenas com conteúdos próprios, licenciados para download, em domínio público ou cujo salvamento tenha sido autorizado. Você é responsável por respeitar os direitos autorais e os termos aplicáveis da plataforma.

---

## 🇧🇷 Português

O **Media Downloader 3.0** é um aplicativo desktop para Windows que recebe um link do YouTube e permite processar o conteúdo em diferentes formatos. A interface utiliza tema escuro, com preto, branco, laranja e detalhes em verde-lima.

### Funcionalidades

- **MP4 compatível (H.264/AVC):** prioriza uma faixa de vídeo H.264 para ampliar a compatibilidade com reprodutores do Windows, quando a fonte disponibiliza esse formato.
- **MP4 — melhor qualidade:** seleciona a melhor qualidade disponível; dependendo da fonte, pode resultar em vídeo AV1 ou VP9.
- **MP3:** extrai o áudio e converte para MP3 em 192 kbps.
- Limite de qualidade: melhor disponível, 1080p, 720p, 480p ou 360p.
- Barra de progresso, velocidade e estimativa de tempo restante.
- Escolha da pasta de destino, cancelamento do processo e abertura da pasta.
- Opção para abrir automaticamente a pasta ao concluir.
- Histórico local dos últimos 20 downloads.
- Script para gerar um executável Windows independente, com FFmpeg e FFprobe empacotados.

### Capturas de tela

As capturas de tela ainda não foram incluídas neste repositório. Adicione imagens reais do aplicativo nesta seção quando estiverem disponíveis.

### Tecnologias

| Tecnologia | Finalidade |
|---|---|
| Python 3.11+ | Linguagem principal |
| Tkinter / ttk | Interface gráfica |
| yt-dlp | Obtenção de informações e processamento de mídia |
| FFmpeg / FFprobe | Junção e conversão de mídia |
| PyInstaller | Empacotamento do executável |
| Pillow | Criação do ícone durante o build |

### Requisitos

- Windows 10 ou 11 (64 bits) para gerar/executar o build descrito.
- Python 3.11 ou superior para executar pelo código-fonte ou gerar o executável.
- FFmpeg e FFprobe instalados e disponíveis no `PATH` para executar pelo código-fonte.
- Conexão com a internet durante o processo de build, pois o script baixa as ferramentas FFmpeg.

### Executar pelo código-fonte

1. Instale Python 3.11+.
2. Instale FFmpeg e FFprobe e certifique-se de que ambos estejam disponíveis no `PATH`.
3. Clone o repositório:

   ```bash
   git clone https://github.com/jvitorvelosodev/media-downloader.git
   cd media-downloader
   ```

4. (Recomendado) Crie e ative um ambiente virtual:

   ```bash
   python -m venv .venv
   ```

   No Windows CMD:

   ```bat
   .venv\Scripts\activate
   ```

   No PowerShell:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

5. Instale as dependências e execute:

   ```bash
   python -m pip install -r requirements.txt
   python media_downloader_v3.py
   ```

### Gerar o executável no Windows

O repositório contém o código-fonte e o script de compilação; **não contém um `.exe` pré-compilado**.

1. Use Windows 10 ou 11 de 64 bits.
2. Instale Python 3.11 ou superior e marque **Add Python to PATH** durante a instalação.
3. Clone ou baixe este repositório.
4. Execute `BUILD_EXE.bat`.
5. Aguarde a criação do ambiente isolado, a instalação das dependências, o download do FFmpeg Essentials e a compilação.
6. Ao concluir, o executável estará em:

   ```text
   dist\MediaDownloader.exe
   ```

O computador que apenas executar o `.exe` gerado não precisa ter Python, yt-dlp ou FFmpeg instalados separadamente. O Windows pode exibir um alerta do SmartScreen para executáveis não assinados; execute apenas builds cuja origem você verificou.

### Dados locais

No Windows, o histórico é armazenado em:

```text
%LOCALAPPDATA%\MediaDownloader\history.json
```

Em sistemas não Windows, o código utiliza:

```text
~/.local/share/media-downloader/history.json
```

O histórico é local ao usuário e mantém os últimos 20 registros.

### Limitações e observações

- A opção H.264 depende da disponibilidade de uma faixa compatível na fonte. Se ela não existir, tente **MP4 — melhor qualidade**.
- A opção de melhor qualidade pode gerar AV1 ou VP9. O VLC reproduz muitos desses formatos mesmo quando o reprodutor padrão do Windows não possui o codec necessário.
- A disponibilidade de formatos e resoluções depende da fonte e pode mudar ao longo do tempo.
- A execução pelo código-fonte requer FFmpeg/FFprobe instalados separadamente.
- Nenhuma licença de código aberto foi selecionada. A publicação do código não concede automaticamente permissão para reutilização ou redistribuição. Consulte o autor antes de reutilizar o projeto.

---

## 🇬🇧 English

**Media Downloader 3.0** is a Windows desktop application that accepts a YouTube URL and processes media into different output formats. Its dark interface uses black, white, orange and lime accents.

### Features

- **Compatible MP4 (H.264/AVC):** prefers an H.264 video stream for broader Windows-player compatibility when the source provides one.
- **MP4 — best quality:** selects the best available quality; depending on the source, the result may use AV1 or VP9.
- **MP3:** extracts audio and converts it to 192 kbps.
- Quality limit options: best available, 1080p, 720p, 480p and 360p.
- Progress bar, download speed and estimated time remaining.
- Output-folder selection, cancellation and open-folder actions.
- Option to open the destination folder automatically when complete.
- Local history of the last 20 downloads.
- Windows build script that bundles FFmpeg and FFprobe into the generated executable.

### Run from source

Python 3.11+ and FFmpeg/FFprobe installed and available on `PATH` are required.

```bash
python -m pip install -r requirements.txt
python media_downloader_v3.py
```

### Build on Windows

The repository contains source code and a build script, **not a precompiled `.exe`**. On a 64-bit Windows 10/11 computer with Python 3.11+ installed and added to `PATH`, run `BUILD_EXE.bat`. The script creates an isolated build environment, installs the build dependencies, downloads FFmpeg Essentials and generates:

```text
dist\MediaDownloader.exe
```

An internet connection is required during the build. The target computer does not need separate Python, yt-dlp or FFmpeg installations to run the generated executable.

### License

No open-source license has been selected for this repository yet. Public visibility does not automatically grant permission to reuse or redistribute the code. Please contact the author before doing so.

---

## Author / Autor

**José Vitor** — [@jvitorvelosodev](https://github.com/jvitorvelosodev)

## Third-party projects

- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [FFmpeg](https://ffmpeg.org/)
- [PyInstaller](https://pyinstaller.org/)
- [Pillow](https://python-pillow.org/)
