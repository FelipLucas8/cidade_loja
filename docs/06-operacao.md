# Operação no dia a dia

## Ligar e desligar (no seu computador)

- **Ligar:** dois cliques em `iniciar.bat`. Ele abre duas janelas pretas (API e site) e o navegador em `http://localhost:3000/admin`.
  Não feche as janelas pretas enquanto estiver usando.
- **Desligar:** feche as duas janelas pretas.
- **Primeira vez:** o `iniciar.bat` instala o que falta (Python e Node precisam estar instalados), cria o arquivo `.env`
  e pede e-mail e senha do painel. Pode levar alguns minutos.

## Rotina da loja

| Quando | O que fazer | Onde |
|---|---|---|
| Chegou mercadoria | **Entrada** na opção (e informe o custo) | Produtos → produto → Opções e estoque |
| Vendeu na loja física | Registre a venda (busque a peça, ajuste o preço se deu desconto) | Vendas |
| Chegou pedido do site | O número vermelho em **Pedidos** avisa. Confira o Pix no app do banco e toque **Confirmar pagamento** | Pedidos → pedido |
| Pagamento confirmado | **Começar a separar** → **Saiu para entrega** → **Entregue**. Combine dia e entregador | Entregas |
| Cliente pediu devolução | Aceite ou recuse no pedido. Aceitar devolve a peça ao estoque | Pedidos → pedido |
| Contou as prateleiras e não bateu | **Ajustar** na opção, motivo "Contagem" | Produtos → produto |
| Uma peça é rara | Mova peças para o balcão com **Mover entre canais** | Produtos → produto |
| Quer saber quem mexeu em quê, ou o que aconteceu com um produto | Filtre por período, produto, categoria, canal, responsável e tipo de ação. Baixe em Excel ou CSV | Relatórios (ou **Ver relatório completo** dentro do produto) |
| Fim do mês | Baixe as planilhas (estoque e vendas) e o relatório do mês | Produtos / Vendas / Relatórios |

## Como o Pix funciona hoje

1. Em **Configurações → Pix**, informe a chave e o nome que aparece no Pix.
2. O cliente vê o QR Code e o copia e cola **com o valor do pedido**.
3. O dinheiro cai direto na **sua conta**. O sistema **não sabe** que caiu: você confere no banco e confirma.
4. Se a chave Pix não estiver configurada, o cliente vê "A loja vai enviar o Pix pelo WhatsApp" e você manda o Pix na mão.

**Com o Asaas ligado** (veja [12-pagamento-asaas.md](12-pagamento-asaas.md)), o QR Code vem do Asaas e o pedido é confirmado sozinho quando o Pix chega. O passo 3 acima deixa de existir; você só olha os pedidos que ficaram com um aviso no histórico (valor diferente, pedido cancelado, reserva vencida).

O botão **Já fiz o pagamento** (do cliente) só avisa a você e impede o cancelamento automático. Ele **não** confirma nada.

## Topo da loja: banner fixo ou carrossel

**Configurações → Topo da loja.** Escolha **Só texto** (padrão), **Banner fixo** (a primeira imagem ligada) ou **Carrossel automático** (todas as ligadas, trocando sozinhas; escolha de 3 a 15 segundos). Tudo neste quadro vale na hora.

- Envie as imagens com **Adicionar imagens** (pode escolher várias). Tamanho ideal: 1920 × 720 pixels. Para celular, envie também uma imagem vertical de 1080 × 1350 em cada uma; sem ela, o centro da imagem larga é usado.
- Cada imagem pode ter título, texto menor, botão e link (`#produtos`, um caminho como `/p/3` ou um `https://`). Sem botão e com link, a imagem inteira vira link.
- Use ↑ e ↓ para a ordem e **Mostrar na loja** para desligar uma imagem sem apagá-la.
- O carrossel pausa quando o mouse está em cima, tem botão de pausa, setas e bolinhas, e não troca sozinho para quem pediu menos animação no aparelho.

## Produtos aleatórios para testar

Dê dois cliques em `adicionar-produtos-aleatorios.bat` e informe quantos quer (padrão 30). Cada rodada cria produtos diferentes (nome, cor, preço, tamanhos, estoque e foto desenhada). Todos levam a marca "Marca exemplo", então **Primeiros passos → Apagar exemplos** tira todos da loja. Pode rodar com o painel aberto. Pela linha de comando: `python -m dever_api.cli random-products --count 30`.

## Páginas e itens por página

- **Loja:** a vitrine mostra 24 produtos por vez, com números de página no fim da lista e a opção "Por página" (24, 48 ou 96). A página e o tamanho ficam no endereço (`?pagina=2&por_pagina=48`), então dá para copiar e compartilhar o link.
- **Painel (Produtos, Pedidos e Relatórios):** 50 itens por página por padrão. Em "Itens por página" dá para escolher 25, 50, 100 ou 200. O navegador lembra a escolha de cada lista.
- A barra de páginas só aparece quando há mais itens do que cabem em uma página.
- O Excel/CSV dos relatórios não depende da página: traz tudo que bate com os filtros (até 50 mil linhas).

## Produtos parecidos na página do produto

O carrossel "Você também pode gostar" mostra até 12 produtos disponíveis. Os mais parecidos vêm primeiro (mesma categoria, depois mesma marca, depois preço mais próximo) e o resto da vitrine completa a fila, para a pessoa continuar navegando. No computador há setas; no celular é só deslizar.

## Clientes: quem mais compra de você

Menu **Clientes**: lista quem comprou pelo site, agrupado pelo WhatsApp (se a pessoa comprar duas vezes com o mesmo número, vira um cliente só). Mostra pedidos, total gasto, ticket médio e a última compra. "Ver pedidos" abre o histórico, o número do WhatsApp abre a conversa e "Baixar CSV" leva a lista para o Excel.

Cada cliente recebe de 0 a 100 pontos:

| Critério | Pontos | Como conta |
|---|---|---|
| Comprou recentemente | até 40 | compra de hoje vale 40; cai em linha reta até 0 em 120 dias |
| Comprou várias vezes | até 30 | 7,5 por pedido, até 4 pedidos |
| Gastou muito | até 30 | em relação ao cliente que mais gastou |

**Quente** = 60 ou mais · **Morno** = 30 a 59 · **Frio** = abaixo de 30. "Fiel" é quem tem 3 pedidos ou mais.

Só contam pedidos com pagamento confirmado, sem cancelados e sem devolvidos. Vendas de balcão não têm dados do cliente e não entram. Os números vêm do `paid_at` do pedido (a data em que você confirmou o Pix).

## Aviso ao entrar na loja

Em **Configurações → Aviso ao entrar na loja** você liga ou desliga uma janela com o nome da loja, o texto que você escrever em destaque (na fonte de títulos da loja), três garantias reais da compra (Pix com QR Code sem cadastro, acompanhamento pelo WhatsApp, devolução em até 7 dias) e o botão "Continuar comprando". No celular ela sobe de baixo, como uma gaveta. Ela aparece uma vez por semana para cada visitante, só na vitrine e nas páginas de produto, nunca na sacola nem no pagamento. Fecha com "Entendi", com o X, com a tecla Esc ou clicando fora.

- A loja que já existia vem com o aviso ligado e o texto "Compras feitas para Alumínio-SP chegam em menos de 24 horas." Mude o texto quando quiser.
- Se você salvar um texto novo, quem já tinha visto o aviso vê de novo.
- É só um aviso: o site não confere o CEP nem bloqueia o pedido. O texto vale como promessa ao cliente, então só escreva o que você consegue cumprir. Para entregar só na sua cidade, marque "Entregar só na minha cidade" em Entrega e reserva.

## Preço com desconto (preço riscado)

No cadastro ou na edição do produto, preencha **Preço original, riscado** além do **Preço de venda**. Exemplo: original 129,90 e venda 89,90. Na loja aparece o preço antigo riscado, o preço de venda em destaque e uma etiqueta "-31%" no cartão e na página do produto. A sacola mostra o preço riscado em cada item e uma linha "Você economiza".

- O cliente **sempre paga o preço de venda**. O preço riscado é só informação; pedidos, estoque e relatórios continuam usando o preço de venda.
- O preço original precisa ser maior que o de venda. O sistema avisa na hora, mostrando como vai aparecer.
- Para encerrar a promoção, apague o campo "Preço original" e salve. Se você subir o preço de venda acima do preço original, a promoção se encerra sozinha.
- Uma opção com preço próprio (por exemplo, um tamanho mais caro) não mostra desconto, porque o preço riscado vale para o preço do produto.
- Toda mudança de preço original entra no relatório de ações de produtos ("Preço original (riscado)").
- A legenda pronta para o Instagram passa a dizer "De R$ X por R$ Y".

**Cuidado legal:** o preço riscado deve ser o preço que o produto realmente tinha antes. Anunciar um "de" inventado é propaganda enganosa pelo Código de Defesa do Consumidor (art. 37) e pode render multa do Procon. Use o desconto só quando ele for real.

## WhatsApp: mensagem de compra, promoções e perguntas frequentes

### Os dois números

| Número | Para quê | Como funciona |
|---|---|---|
| **Acompanhamento** | Manda **uma** mensagem por compra: agradece e entrega o link do pedido | Automático pela API da Meta (opcional) ou manual pelo painel |
| **Atendimento e promoções** | Responde dúvidas e envia as promoções. É o WhatsApp que aparece na loja | Aplicativo normal (Configurações → WhatsApp de atendimento e promoções) |

Usar o mesmo número para atender e promover corta custo e deixa o cliente falar com quem já conhece. A mensagem automática fica em outro número para não misturar com a conversa.

### Mensagem de compra

Menu **WhatsApp → Mensagem de compra**. Quando o cliente finaliza, o sistema guarda uma mensagem: agradece, diz o número do pedido, entrega o link `…/pedido/<código>` e avisa que toda atualização aparece no link (por isso não há mais mensagens, e você não paga por elas).

- **Modo manual (padrão)**: a mensagem aparece em "Para enviar". Toque em **Enviar pelo WhatsApp**: abre a conversa com o texto pronto e a mensagem vai para "Enviadas". Se não for enviar, use **Pular**.
- **Modo automático**: sai sozinha logo depois da compra. Se falhar, o sistema tenta de novo a cada 5 minutos, até 3 vezes; depois ela aparece em "Falharam" e você pode mandar manualmente ou **Voltar para a fila**.
- Preencha o **endereço da loja na internet** em Configurações, senão o link sai incompleto (o painel avisa).

### Ligar o envio automático (opcional)

1. Crie uma conta na WhatsApp Business Platform (Meta) com um número **só de acompanhamento**.
2. Cadastre um **modelo de mensagem** de categoria *Utilidade*, idioma português (Brasil), com o nome `dever_confirmacao_compra` e o texto que aparece em WhatsApp → "Como ligar o envio automático". As variáveis são 1 nome, 2 loja, 3 número do pedido, 4 link, 5 WhatsApp de atendimento.
3. No arquivo `.env` (só você mexe nele; nunca envie a ninguém) acrescente:

```
WHATSAPP_MODE=meta
WHATSAPP_PHONE_ID=<identificador do número, que a Meta mostra>
WHATSAPP_TOKEN=<token de acesso da Meta>
# opcionais, se o modelo tiver outro nome ou idioma:
# WHATSAPP_TEMPLATE=dever_confirmacao_compra
# WHATSAPP_LANG=pt_BR
```

4. Reinicie (`iniciar.bat`). O painel passa a mostrar "Envio automático ligado". O token nunca aparece no painel.
5. Faça uma compra de teste com o **seu** número e confira a mensagem antes de divulgar a loja.

A Meta cobra por mensagem entregue e a categoria muda o preço. Confira a tabela atual no painel da Meta.

### Promoções (só para quem aceitou)

Quem entra na lista: o cliente que marca **"Quero receber promoções"** ao comprar (a caixa vem desmarcada), quem aceita depois na página do pedido, e quem você anota em **WhatsApp → Contatos** (cliente do balcão que disse sim; o sistema pede para você confirmar). Em todos os casos fica gravado quando e como a pessoa aceitou.

Para enviar: **WhatsApp → Promoções → Nova promoção**. Escolha para quem (todos ou só quentes, mornos ou frios, veja Clientes), escreva a mensagem usando `{nome}`, `{loja}` e `{link}` e confira a prévia. O sistema cria a **lista de envio** e adiciona a frase "responda SAIR". Abra a lista e toque em **Enviar pelo WhatsApp** em cada cliente: a conversa abre com o texto pronto. A campanha mostra quantos já foram enviados.

- Quem recebeu uma promoção há menos de **7 dias** fica fora da campanha seguinte.
- Mande aos poucos (20 a 30 por dia) para não ser bloqueado.
- Cliente respondeu SAIR? Em **Contatos**, toque em **Tirar da lista**: as mensagens pendentes dele são canceladas e ele não entra mais em nenhuma campanha. O cliente também pode sair sozinho pela página do pedido.
- Em **Clientes**, quem aceitou aparece com a marca "promoções" e a coluna "Aceita promoções" vai no CSV.

### Perguntas frequentes e contato

A loja ganha a página **/perguntas-frequentes** (link no rodapé e na página do pedido), com as perguntas em formato de sanfona e um quadro de contato com WhatsApp, horário, e-mail e Instagram. Enquanto você não cadastrar as suas, aparecem perguntas sugeridas montadas com os dados da loja (prazo, taxa de entrega, retirada, devolução). Para editar: **Configurações → Perguntas frequentes** (escrever, ligar e desligar, mudar a ordem, apagar; até 30). Depois de salvar, valem só as suas.

### Botão de WhatsApp na tela Entregas

Cada cartão da tela **Entregas** mostra o telefone do cliente e o botão verde **Chamar no WhatsApp**. Ele abre a conversa com uma mensagem pronta que muda conforme a etapa (a caminho, pronto para retirada, entregue, ou um "Olá" simples). O mesmo vale para quem entrega, desde que ele use o painel da loja; ainda não há login separado só para entregador.

## Reservas e cancelamento automático

- Ao finalizar, as peças ficam reservadas por **24 horas** (mude em Configurações → "Horas de reserva sem pagar").
- Passou o prazo, o cliente **não avisou que pagou**: o pedido é cancelado e as peças voltam sozinhas.
- Se o cliente avisou que pagou, o pedido **não** expira sozinho. Você decide (confirma ou cancela).
- A verificação roda dentro da API a cada 5 minutos (`RUN_JOBS=1`). Em hospedagens que "dormem" por falta de visitas
  (plano grátis do Azure), pode atrasar. Alternativa: agendar `python -m dever_api.cli jobs` (ver [04-publicar-no-azure.md](04-publicar-no-azure.md)).

## Trazer os dados do sistema antigo

1. Rode `iniciar.bat` uma vez e crie seu acesso. Depois **feche as janelas pretas**.
2. Dois cliques em `importar-dados-antigos.bat` (ele procura `..\dever-estoque\data`; se estiver em outro lugar, pergunta).
3. Rode `iniciar.bat` de novo e confira: produtos, fotos, saldos, pedidos.

O importador **se recusa a rodar** se a loja já tiver produtos (para não duplicar). Para refazer do zero: apague o arquivo
`dados\dever.db` (SQLite) ou esvazie o banco (SQL Server) e comece de novo. Produtos de exemplo do sistema antigo
não são importados.

## Backup

O que precisa ser guardado: **o banco** e **as fotos**.

| Onde está | Como fazer backup |
|---|---|
| SQLite (teste) | Copie a pasta `dados` inteira (feche as janelas pretas antes) |
| SQL Server local | SQL Server Management Studio → botão direito no banco `dever` → *Tasks* → *Back Up…* ; copie também a pasta de fotos (`MEDIA_DIR` no `.env`) |
| Azure SQL | O Azure faz backup automático (veja o prazo no portal). As fotos no App Service ficam em `/home/data/fotos`; baixe periodicamente |

Faça um backup **antes** de qualquer atualização grande. Guarde uma cópia fora do computador (nuvem ou pendrive).

## Conferir se o estoque está certo

Tela **Estoque e canais** → "Conferência do estoque". Mostra **tudo certo** quando o saldo de cada balde é igual à soma de
todos os movimentos. Se aparecer **atenção**, não mexa no banco: anote a peça e peça ajuda (o livro-razão permite explicar cada diferença).

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Site abre, mas diz "fora do ar por um instante" | A API não está ligada | Veja a janela "Dever - API". Erro de banco: confira o `DATABASE_URL` no `.env` |
| `iniciar.bat` diz que falta Python/Node | Não instalados ou sem "Add to PATH" | Instale Python 3.12+ (marque *Add python.exe to PATH*) e Node.js LTS |
| Erro `pyodbc` / "Data source name not found" | ODBC Driver 18 não instalado | Instale o *ODBC Driver 18 for SQL Server* |
| Erro de login no SQL Server | `trusted_connection` precisa de login do Windows com permissão no banco | Dê permissão ao seu usuário do Windows no banco `dever`, ou use usuário e senha na URL |
| "Seu e-mail ou senha incorretos" muitas vezes | Limite de tentativas ativou | Espere alguns minutos |
| Esqueci a senha do painel | — | Veja "Trocar a senha do painel" abaixo |
| Foto não aparece | Pasta de fotos mudou | Confira `MEDIA_DIR` no `.env` |
| Pedido sumiu de "em andamento" | Foi cancelado/entregue | Aba "Todos" em Pedidos |

### Trocar a senha do painel

Ainda não há tela para isso (está em [07-proximos-passos.md](07-proximos-passos.md)). Por enquanto, num terminal, na pasta `backend`:

```
..\.venv\Scripts\python.exe -m dever_api.cli set-password --email seu@email.com
```

Ele pergunta a nova senha (mínimo 8 caracteres).

## Atualizar o sistema

Quando houver versão nova do código: faça backup, substitua as pastas `backend` e `frontend` (mantenha `.env` e `dados`),
rode `iniciar.bat`. As tabelas são atualizadas sozinhas (`alembic upgrade head`).
