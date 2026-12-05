# Aqui Tem Ofertas — landing page "Divas dos Achadinhos" com rodizio automatico de grupos

Landing page do grupo de ofertas no WhatsApp, com **link de grupo dinamico** e
**promocao automatica** do proximo grupo quando o atual lotar. O visual e a
identidade "Divas dos Achadinhos" (3 telas raster empilhadas, otimizadas para
celular).

## O que foi resolvido

| Problema do site original | Aqui |
|---|---|
| HTML unico de 8,56 MB (imagens em `data:` URI base64) | `index.html` de ~13 KB + assets em arquivo (WebP, ~250-320 KB cada) |
| Link do grupo fixo no HTML — trocar = editar 8,5 MB e commitar | `links.json` de 847 B — trocar = editar 1 arquivo pequeno |
| Sem `og:` tags: preview no Instagram saia so texto | `og:` + `twitter:card` completos, com `og.png` 1200x630 |
| Nenhuma deteccao de grupo lotado | Sonda HTTP diaria via GitHub Actions |

## Como funciona o rodizio

O WhatsApp **reseta o invite link** quando o grupo bate 1024 membros. A pagina de
convite continua respondendo HTTP 200, mas o `og:title` fica **vazio** (o grupo
nao tem mais nome de exibido). Isso e o sinal usado aqui:

```
HTTP 200 + og:title preenchido   -> grupo saudavel
HTTP != 200                        -> link revogado
og:title vazio                     -> grupo lotado / encerrado
```

O site **nao** tenta adivinhar a contagem de membros — o WhatsApp nao expoe esse
numero. A deteccao e por sondagem do proprio invite.

### Fluxo

```
links.json  ->  index.html (JS) injeta o link ativo em todos os CTAs
                      ^
                      |
   .github/workflows/maintenance.yml (cron diario 03:00 UTC)
                      |
   .github/scripts/check_groups.py --apply
     -> sonda cada invite
     -> se um falhou, promove o proximo saudavel
     -> reordena links.json
     -> commit automatico
```

Trocar de grupo manualmente (quando um estiver quase lotando):

1. Abra `links.json`.
2. Ponha o link do novo grupo em um slot de reserva e marque `status: "ativo"`.
3. Commit. O site passa a usar o novo na proxima visita.

Para **criar um grupo de reserva novo**: copie um bloco `{ id, nome, link, status, prioridade }`
dentro de `grupos`, ponha o link do convite, deixe `status: "reserva"` e o `id`
seguindo a sequencia (`g4`, `g5`, ...). O `check_groups.py --apply` reordena e
reescreve as prioridades sozinho na manutencao diaria.

## Rodizio em fila unica (por que nao "proximo grupo" automatico)

O site envia **um** destino por vez. Mas o `links.json` aceita varios grupos: os
slots `g2`/`g3` servem de reserva. A promocao automatica so acontece **depois**
que um grupo morre — nunca antes. Assim nunca se joga visitante num grupo que
ainda esta valido.

Para rodar **varios grupos em paralelo** ao mesmo tempo, e preciso trocar o CTA
de `href` para um redirect server-side (ex.: Cloudflare Worker) que distribui
por capacidade. O `index.html` atual nao faz isso de proposito: e um site
estatico sem backend, igual ao original.

## Estrutura

```
index.html                     pagina (HTML + CSS + JS inline, sem build)
links.json                     grupos do WhatsApp + pixel id
assets/
  divas-1.png / divas-1.webp   parte 1: hero + cards de produto + CTA VIP
  divas-2.png / divas-2.webp   parte 2: porque fazer parte + categorias
  divas-3.png / divas-3.webp   parte 3: duvidas frequentes + dicas + rodape
  botao-vip.png / .webp        recorte do CTA verde (sobreposto via CSS)
  og.png / og.webp             preview social 1200x630
  favicon.png                  coroa do topo da arte
.github/
  scripts/check_groups.py      sonda de saude + reordenacao
  workflows/maintenance.yml    cron diario + commit automatico
make_assets.py                 extrai as artes do HTML de referencia
optimize_images.py             regerar assets otimizados
test_rotate.py                 testes do rodizio
```

## Arte e layout

O visual e uma landing raster de 3 telas empilhadas (`divas-1`, `divas-2`,
`divas-3`), cada uma 941x1672, empilhadas verticalmente e limitadas a 520px de
largura. O CTA verde "QUERO ENTRAR NO GRUPO VIP" e um link real sobreposto por
CSS (`.btn`) sobre a parte 1, com posicao em fracao da imagem
(`left 1.49%`, `top 73.98%`, `width 98.51%`, `height 13.34%`).

O botao e um PNG com canal alpha (927x223) — o "dedo" clicavel transborda a
pilula verde, entao precisa de transparencia. Por isso o `.btn` nao usa
`border-radius`/`overflow:hidden` no wrapper: o recorte ja vem no formato.

Para regerar as artes a partir do HTML de referencia:

```bash
python -I make_assets.py
```

O script extrai as 4 imagens em base64 do HTML (mantendo o alpha do botao) e
monta `og.png` e `favicon.png`.

## Uso

```bash
# regenerar imagens otimizadas
python -I optimize_images.py

# diagnostico dos grupos (nao escreve nada)
python -I .github/scripts/check_groups.py

# aplicar a troca se necessario
python -I .github/scripts/check_groups.py --apply

# rodar os testes do rodizio
python -I test_rotate.py
```

## Publicar

1. Crie o repositorio de Pages (ex.: `seuusuario.github.io`).
2. Suba esta pasta.
3. Em **Settings > Pages**, aponte para branch `main` / pasta `/` (root).

O workflow de manutencao precisa de permissao de escrita: em **Settings >
Actions > General**, habilite *"Allow GitHub Actions to create and approve
pull requests"* (ou use um PAT no passo de push).

## Meta Pixel

O ID `1806305290725453` esta no `<head>` do `index.html` e no `links.json`.
Troque pelo seu ID se for usar em outra conta de anuncios. Eventos disparados:
`PageView` (carregamento) e `Lead` (clique em qualquer CTA).

## Aviso

As ofertas vem de links de terceiros do Mercado Livre, Shopee e Amazon. A
pagina declara explicitamente que **nao e o site oficial** dessas plataformas e
que preco, frete e condicoes podem mudar a qualquer momento.
