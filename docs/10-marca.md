# Marca da loja (Selo CL)

A loja usa a marca **Selo CL**: um anel fino com as iniciais do nome da loja em letra serifada
(Instrument Serif, a mesma do site) e um traço azul-claro por baixo. O resto é preto e branco.

## Onde a marca aparece

| Lugar | Como funciona |
|---|---|
| Topo e rodapé da loja | O selo muda sozinho com o nome da loja em **Configurações** (Cidade Loja → CL). |
| Ícone da aba do navegador | Arquivos em `frontend/src/app/`: `favicon.ico`, `icon.svg`, `icon.png`. Valem para a loja e para o painel. |
| Ícone no celular (tela inicial) | `frontend/src/app/apple-icon.png`. |
| Cor da barra do navegador no celular | Preto (`#0A0A0A`), definido nos dois `layout.tsx`. |
| Redes sociais e WhatsApp | Arquivos prontos em `frontend/public/marca/` (veja abaixo). |

## Arquivos em `frontend/public/marca/`

- `foto-de-perfil-1080.png`: selo branco sobre fundo preto, quadrado. Use na foto do WhatsApp e do Instagram.
- `selo-preto.png` e `selo-preto.svg`: selo preto, fundo transparente (para fundos claros).
- `selo-branco.png` e `selo-branco.svg`: selo branco, fundo transparente (para fundos escuros).

## Trocar a marca

1. Os ícones foram gerados com as letras **C** e **L**. Se mudar o nome da loja, as letras do site mudam sozinhas, mas os arquivos acima não.
2. Para trocar: substitua `favicon.ico` (16, 32 e 48 px), `icon.svg`, `icon.png` (192 px) e `apple-icon.png` (180 px) em `frontend/src/app/` por arquivos seus e reinicie o site.
3. O navegador guarda o ícone da aba por muito tempo. Depois de trocar, feche e abra a aba, ou limpe o cache para ver o novo.

## Cores

| Uso | Cor |
|---|---|
| Preto da marca | `#0A0A0A` |
| Azul-claro (traço do selo, ícones de confiança) | `#5AA9E6` (`--sky` no CSS) |
| Fundo azul-claro dos ícones | `#E3F0FC` (`--sky-soft`) |
