# Pagamento automático com o Asaas

Com o Asaas ligado, o cliente paga o Pix e o pedido muda para **Pagamento confirmado** sozinho, em segundos, sem você conferir o banco.
Desligado, tudo continua como antes (Pix manual). Os dois modos convivem: se o Asaas falhar na hora da compra, o cliente recebe o Pix manual.

## Como funciona

1. O cliente finaliza a compra. O sistema pede ao Asaas um **QR Code Pix estático** com o valor exato da compra (peças + entrega) e mostra o QR Code e o "copia e cola" na página do pedido.
2. O cliente paga no app do banco. O dinheiro cai na conta do Asaas.
3. O Asaas avisa o sistema por **webhook** (`PAYMENT_RECEIVED`). O sistema confere o aviso e confirma todos os pedidos daquela compra (a Cidade Loja e as lojas parceiras), do mesmo jeito que o botão "Confirmar pagamento".
4. A página do cliente consulta o pedido de 5 em 5 segundos enquanto o pagamento não chega, então a mudança aparece quase na hora.

**Por que QR Code estático e não "cobrança"?** A cobrança do Asaas exige o CPF ou CNPJ de quem paga. O checkout da loja não pede CPF (menos atrito e menos dado pessoal guardado). O QR Code estático não exige cadastro do cliente.

## O que o sistema confere antes de confirmar

| Situação | O que acontece |
|---|---|
| Token do webhook errado ou ausente | Recusa (401). Sem token configurado, o endereço fica desligado (503) |
| Valor pago diferente do pedido | **Não confirma.** Grava um aviso no histórico do pedido para você conferir no banco |
| Aviso repetido (o Asaas reenvia) | Ignora; nada é confirmado duas vezes |
| Pagamento depois de o pedido ser cancelado | Não reabre o pedido. Grava "Devolva o dinheiro ao cliente" no histórico |
| Pagamento depois de a reserva vencer | Não confirma sozinho (as peças podem ter voltado ao estoque). Aviso no histórico: confira e confirme à mão ou devolva |
| Cobrança do Asaas que não é de um pedido da loja | Ignora |

O sistema responde "ok" ao Asaas em todos esses casos (menos token errado), porque o Asaas pausa a fila de avisos quando o endereço responde com erro várias vezes.

## Como ligar (passo a passo)

> Faça tudo primeiro no **sandbox** (ambiente de teste do Asaas, com dinheiro de mentira). Contas, chaves e dados do sandbox e da produção são separados.

1. **Conta no Asaas** (sandbox: crie em sandbox.asaas.com). Para receber Pix na produção a conta precisa estar aprovada e com a prova de vida feita.
2. **Chave Pix** cadastrada na conta Asaas (a chave que recebe o dinheiro).
3. **Chave de API**: no Asaas, em Integrações. Ela é secreta: coloque só no `.env`, nunca em chat, e-mail ou no código.
4. **Token do webhook**: invente uma senha longa (32 caracteres ou mais). Exemplo para gerar uma:
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`
5. No arquivo `.env` da pasta principal:
   ```
   ASAAS_ENV=sandbox
   ASAAS_API_KEY=cole-a-chave-aqui
   ASAAS_PIX_KEY=a-chave-pix-cadastrada-no-asaas
   ASAAS_WEBHOOK_TOKEN=o-token-de-32-ou-mais-caracteres
   ```
6. No Asaas, em Integrações → Webhooks, crie um webhook de **cobranças**:
   - URL: `https://SEU-SITE/api/v1/webhooks/asaas` (precisa ser um endereço público com HTTPS, ou seja, o site já publicado; no seu computador, só com um túnel como o ngrok);
   - Token de autenticação: o mesmo `ASAAS_WEBHOOK_TOKEN`;
   - Eventos: **PAYMENT_RECEIVED** (e, se quiser, PAYMENT_CONFIRMED; o sistema não confirma duas vezes);
   - Envio: sequencial.
7. Teste a ligação: na pasta `backend`, rode `python -m dever_api.cli asaas-test`. Ele cria um QR Code de R$ 1,00 e mostra o "copia e cola". Se aparecer erro, a mensagem diz o motivo (chave de API errada, chave Pix não cadastrada…).
8. Faça uma compra de teste na loja e pague o QR Code pelo sandbox (veja no Asaas a página "Testar pagamento de QRCodes Pix"). O pedido deve virar **Pagamento confirmado** sozinho.
9. **Para valer:** troque `ASAAS_ENV=production`, use a chave de API e o webhook **de produção**, e refaça o passo 8 com R$ 1,00 de verdade.

Para desligar, apague as quatro linhas do `.env` (ou só a `ASAAS_API_KEY`). O checkout volta ao Pix manual na hora.

## O que ainda não foi testado (leia antes de confiar)

O código foi escrito a partir da documentação do Asaas e testado com **respostas simuladas**. **Nunca falou com o Asaas de verdade.** Pontos para conferir no sandbox:

- Se o Asaas aceita os campos `format` e `expirationSeconds` na criação do QR Code e devolve o "copia e cola" em `payload`. Se a resposta vier diferente, o sistema cai no Pix manual e registra o motivo no log.
- Se o aviso de pagamento traz `pixQrCodeId` (o sistema usa esse campo para achar o pedido) e `value` com o valor pago em reais.
- Se um QR Code estático pode ser pago mais de uma vez. Se puder, um segundo pagamento do mesmo QR Code cairia na conta sem pedido. Confira o painel do Asaas de vez em quando.
- Taxas: o Asaas cobra por pagamento recebido. Os valores mudam; veja a página de preços do Asaas. A isenção das primeiras entradas por mês vale para chave e QR Code estático, segundo o blog do Asaas, mas confirme no seu contrato.
- Conta de **pessoa física (CPF)**: confirme no Asaas se a conta tem acesso à API e aos webhooks.

## Lojas parceiras

O dinheiro de todas as compras cai numa conta só, a da Cidade Loja. A divisão entre a loja e a comissão continua sendo gravada pedido a pedido, e o repasse às parceiras continua manual (veja [11-lojas-parceiras.md](11-lojas-parceiras.md)). O Asaas tem um recurso de divisão automática (split) que poderia pagar a parceira direto; ele **não** foi usado ainda.
