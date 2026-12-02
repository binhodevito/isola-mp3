# Pacote de Identidade Visual — ISOLA.MP3

Este pacote contém todos os vetores SVG, tokens de cores e especificações tipográficas prontos para integrar no seu repositório.

## Estrutura das Pastas

- `svg/isola-icon-app.svg`: Ícone principal do aplicativo com fundo escuro (`#121417`) — ideal para gerar PNGs (`16`, `32`, `64`, `256`, `512 px`) e `.ico` do Windows.
- `svg/isola-symbol-transparent.svg`: Apenas o símbolo sem fundo (para favicon transparente ou sobreposição).
- `svg/isola-symbol-mono-black.svg` / `white.svg`: Versões monocromáticas do símbolo.
- `svg/isola-logo-horizontal-dark.svg`: Logo completo (`ISOLA.MP3`) para fundos escuros.
- `svg/isola-logo-horizontal-light.svg`: Logo completo (`ISOLA.MP3`) para fundos claros.
- `svg/isola-logo-mono-black.svg` / `white.svg`: Logo monocromático puro.
- `tokens/isola-tokens.css`: Variáveis CSS prontas para importar no frontend (Electron, Tauri, React, Svelte, HTML/CSS).
- `tokens/isola-tokens.json`: Tokens estruturados em JSON.

## Gerando `.ico` e `.png` no terminal (opcional)

Se estiver usando Node.js / Electron / Tauri, você pode converter `isola-icon-app.svg` automaticamente para `.ico` e todos os tamanhos `.png` com pacotes como `sharp` + `png-to-ico`, ou pelo Inkscape/ImageMagick:

```bash
magick isola-icon-app.svg -define icon:auto-resize=256,128,64,48,32,16 app.ico
```
