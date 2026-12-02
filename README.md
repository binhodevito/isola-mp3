# 🎵 Isola.mp3

![Licença](https://img.shields.io/badge/licença-MIT-blue)
![Plataforma](https://img.shields.io/badge/plataforma-Windows-0078D6)
![Offline](https://img.shields.io/badge/uso-100%25%20offline-4fd18b)

**Isola.mp3** separa qualquer música nos seus instrumentos — voz, bateria,
baixo, guitarra, piano e outros — direto no seu computador. Sem enviar seus
arquivos pra nenhum servidor, sem assinatura, sem internet depois da
primeira instalação.

Feito pra quem estuda música por ouvido: isola a guitarra do solo que você
quer aprender, tira a voz pra cantar no modo instrumental, ou deixa só a
base rítmica (bateria + baixo) pra treinar junto.

A separação usa o [Demucs](https://github.com/facebookresearch/demucs)
(Meta AI Research), um dos melhores modelos abertos de separação de áudio
que existem hoje.

## 📥 Baixar e usar

> Quer só usar o app, sem programar? Vá até a aba
> **[Releases](../../releases)** deste repositório e baixe o
> `Isola.mp3-Setup.exe` mais recente.

1. Baixe e execute o `Isola.mp3-Setup.exe`.
2. O Windows pode mostrar um aviso do SmartScreen (app sem assinatura
   digital paga) — clique em **"Mais informações" → "Executar assim
   mesmo"**. É esperado para projetos independentes/open source.
3. Siga o instalador (escolher pasta é opcional, o padrão já funciona).
4. Abra o Isola.mp3 pelo atalho criado — a janela do app abre sozinha, sem
   navegador e sem terminal.

Detalhes de uso no dia a dia estão no [LEIA-ME.txt](LEIA-ME.txt), incluído
também dentro do instalador.

## ✨ Funcionalidades

- Arrastar e soltar MP3, WAV, FLAC ou M4A.
- Dois modelos: **Padrão** (6 stems — voz, bateria, baixo, outros, guitarra
  e piano) ou **Alta qualidade** (mais lento, melhor resultado, 4 stems).
- Barra de progresso real durante a separação, com fallback automático para
  segmento menor / CPU se a GPU ficar sem memória.
- Mini player sincronizado com volume e mudo independentes por stem.
- Exportação de mix personalizada: escolha quais stems entram, ajuste o
  ganho em dB de cada um, e exporte em MP3 (até 320kbps) ou WAV sem perdas.
- Atalhos rápidos de mix: instrumental, sem guitarra, só voz, só base
  rítmica (bateria + baixo).
- Reaproveita separações já feitas — reabrir a mesma música não reprocessa.
- Tema claro/escuro, com a identidade visual própria do Isola.mp3.
- Tudo roda localmente: nenhum áudio sai da sua máquina.

## Instalação para desenvolvimento

1. **ffmpeg** — necessário para ler/gravar MP3 e M4A.
   ```
   winget install Gyan.FFmpeg
   ```
   Depois de instalar, abra um novo terminal (ou reinicie o PC) para o PATH
   atualizar.

2. **Ambiente virtual Python** (na pasta do projeto):
   ```
   python -m venv venv
   ```

3. **PyTorch** — escolha a linha certa para sua máquina:
   - Com GPU NVIDIA (CUDA 12.4 ou compatível):
     ```
     .\venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
     ```
   - Sem GPU (CPU apenas):
     ```
     .\venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
     ```

4. **Demais dependências**:
   ```
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

> Na primeira separação, o Demucs baixa os pesos do modelo escolhido da
> internet (uma única vez, alguns centenas de MB, ficam em cache em
> `%USERPROFILE%\.cache`). Depois disso o app funciona 100% offline.

## Como usar no dia a dia (modo desenvolvimento)

Dê duplo clique em **`iniciar.bat`**. Ele abre o servidor local em segundo
plano e, em poucos segundos, abre a janela do aplicativo (sem navegador).
Rodando a partir do código-fonte dessa forma, uma janela de terminal com
logs também aparece atrás (útil para desenvolvimento); na versão
empacotada/instalada, o terminal não aparece — só a janela do app. Para
fechar, basta fechar a janela do app (ou o terminal, se estiver em modo
desenvolvimento).

### Passo a passo na interface

1. Arraste um áudio (MP3/WAV/FLAC/M4A) para a página, ou clique em "Escolher
   arquivo".
2. Escolha o modelo: **Padrão (6 stems)** — inclui voz, bateria, baixo,
   outros, guitarra e piano — ou **Alta qualidade** (mais lento, melhor
   resultado, mas sem guitarra/piano separados).
3. Clique em "Separar faixas" e acompanhe a barra de progresso real.
4. Ouça os stems no mini player: ajuste volume e mudo por stem, tudo
   sincronizado.
5. Baixe stems individuais ou abra a pasta de saída pelos botões.
6. Na seção "Exportar mix", marque os stems desejados (ou use os atalhos:
   instrumental, sem guitarra, só voz, bateria+baixo...), ajuste o ganho em
   dB se quiser e exporte. O padrão é MP3 320kbps (máxima qualidade do
   formato); WAV sem perdas também está disponível. O botão "Exportar o que
   estou ouvindo" usa exatamente o volume/mudo configurado no player.

Se você reabrir uma música já separada com o mesmo modelo, o app reaproveita
os stems em vez de processar de novo.

## Onde ficam os arquivos

```
saida/<nome-da-musica>/
  original.<ext>
  stems/<modelo>/vocals.wav, drums.wav, bass.wav, other.wav, ...
  mixes/<nome-da-musica>_<combinacao>.wav|mp3
```

## Estrutura do projeto

```
app/
  main.py          - rotas da API (FastAPI)
  separador.py     - chama a API do Demucs com progresso real e fallback de memória
  mixador.py       - soma os stems escolhidos, evita clipping, exporta
  armazenamento.py - organização das pastas de saída e cache
  constantes.py    - modelos, stems e nomes em pt-BR
  utilitarios.py   - localizar ffmpeg, gerar slugs
  bootstrap.py     - localiza recursos embutidos (ffmpeg/modelos) no .exe ou no projeto
  static/          - HTML/CSS/JS da interface (tema claro/escuro, marca Isola.mp3)
iniciar.py          - inicializa o servidor + janela nativa (pywebview), grava log.txt
iniciar.bat         - inicialização com um clique, em modo desenvolvimento
empacotar.spec      - spec do PyInstaller para gerar o .exe distribuível
instalador.iss      - script do Inno Setup para gerar o Setup.exe com wizard
recursos/           - ffmpeg + pesos do Demucs embutidos no .exe (não versionado)
isola-brand-pack/   - identidade visual oficial (cores, logos, ícones)
requirements.txt
LICENSE
```

## Solução de problemas

- **"ffmpeg não encontrado"**: instale com `winget install Gyan.FFmpeg` e
  reinicie o app (feche e abra o `iniciar.bat` de novo).
- **Erro de memória da GPU**: o app tenta automaticamente de novo com um
  segmento menor e, se ainda falhar, usa a CPU — mais lento, mas funciona.
- **Separação lenta na versão distribuída**: é esperado — o `.exe`
  publicado é CPU-only (não usa GPU, mesmo que a máquina tenha uma NVIDIA),
  para funcionar em qualquer PC e manter o download menor. Uma música de
  ~3 minutos leva cerca de 1-2 minutos no modelo padrão.
- **"Já existe uma separação em andamento"**: é intencional, não é bug — o
  app processa uma música por vez para não sobrecarregar a memória da
  GPU/CPU. Espere a atual terminar antes de iniciar outra.
- Todo log do que acontece na sessão fica em `log.txt`, na pasta do app.
  Útil para diagnosticar problemas ou anexar a uma
  [issue](../../issues) no GitHub.

## Gerando o executável (.exe) para distribuir

O projeto já vem com tudo pronto para gerar um `.exe` autônomo (ninguém
precisa instalar Python, ffmpeg nem baixar modelos — tudo vai embutido). A
versão distribuída é **CPU-only** (não usa GPU), para funcionar em qualquer
PC Windows e manter o tamanho do pacote razoável (~600MB compactado).

1. Crie um ambiente de build separado do `venv` de desenvolvimento, com
   PyTorch **CPU**:
   ```
   python -m venv venv_build
   .\venv_build\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
   .\venv_build\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
   ```
2. Prepare a pasta `recursos/` (não versionada no git) com:
   - `recursos/ffmpeg/ffmpeg.exe` e `ffprobe.exe` (build "essentials" do
     ffmpeg — menor que o build "full").
   - `recursos/modelos/hub/models--adefossez--HTDemucs-6s/` e
     `models--adefossez--HTDemucs-ft/` — copiados do cache do Hugging Face
     (`%USERPROFILE%\.cache\huggingface\hub\`) depois de rodar cada modelo
     ao menos uma vez.
3. Gere o executável:
   ```
   .\venv_build\Scripts\python.exe -m PyInstaller empacotar.spec --noconfirm
   Copy-Item "LEIA-ME.txt" "dist\Isola.mp3\LEIA-ME.txt"
   ```
   O resultado fica em `dist/Isola.mp3/` — já é um app funcional (pasta
   portátil, não precisa instalar: pode compactar em `.zip` e distribuir
   assim, se preferir).

4. Para gerar um **instalador de verdade** (wizard com Avançar/Avançar,
   escolher pasta, atalhos no Menu Iniciar/Desktop e desinstalador), instale
   o [Inno Setup](https://jrsoftware.org/isinfo.php) (`winget install
   JRSoftware.InnoSetup`) e compile:
   ```
   & "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" instalador.iss
   ```
   O instalador final fica em `instalador_saida\Isola.mp3-Setup.exe`. Ele
   instala por usuário (sem precisar de administrador), em
   `%LOCALAPPDATA%\Programs\Isola.mp3` por padrão — a pessoa pode escolher
   outra pasta na tela do wizard.

Também existe um workflow do GitHub Actions (`.github/workflows/build-exe.yml`)
que faz esse processo todo automaticamente (baixa ffmpeg, baixa os modelos,
gera o `.exe`, compila o instalador e publica os dois — `.zip` portátil e
`Setup.exe`) sempre que uma tag `v*` é publicada, ou manualmente pela aba
Actions do repositório.

## Contribuindo

Issues, sugestões e pull requests são bem-vindos. Se for reportar um
problema, anexar o `log.txt` ajuda bastante a diagnosticar.

## Licença

Código deste projeto sob [licença MIT](LICENSE) — pode usar, modificar,
redistribuir e até usar comercialmente, bastando manter o aviso de direitos
autorais. É a licença mais comum em projetos de comunidade justamente por
não restringir o que você pode fazer com o código.

Componentes de terceiros embutidos têm suas próprias licenças (Demucs: MIT;
ffmpeg: GPLv3) — detalhes no arquivo [LICENSE](LICENSE) e no
`LEIA-ME.txt`.

---

Desenvolvido por [Fábio Devito](https://fabiodevito.com.br).
