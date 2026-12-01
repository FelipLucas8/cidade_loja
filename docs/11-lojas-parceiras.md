# Lojas parceiras, repasse e nota fiscal

Como o sistema funciona quando **outras lojas** usam o estoque do Dever e vendem uma parte das peças na **Cidade Loja**.

## A ideia em uma frase

Para o cliente, tudo é da **Cidade Loja**. A loja parceira nunca aparece na vitrine, no carrinho, no frete, nas mensagens
de WhatsApp nem na tela do pedido. A Cidade Loja fica com uma **comissão** de cada venda e repassa o resto à loja.

## Dois tipos de loja

| Plano | Mensalidade | Fatia do estoque no site | Comissão |
|---|---|---|---|
| **Assinatura** (`subscription`) | Sim | Opcional | Não |
| **Comissão por venda** (`commission`) | Grátis ou pequena | **Obrigatória** (porcentagem segura) | Sim, por venda |
| **Própria** (`own`) | Não | Todo o estoque | Não (é a Cidade Loja) |

A **porcentagem segura** é o que evita conflito: só essa parte das peças aparece no site. O resto fica no balcão da loja física
(baldes `store` e `online`, veja [03-banco-de-dados.md](03-banco-de-dados.md)). O plano com comissão exige as duas porcentagens
(fatia online e comissão); sem elas a API recusa o cadastro.

## Quem vê o quê

| Tela | Cidade Loja (plataforma) | Loja parceira |
|---|---|---|
| Painel, Produtos, Estoque e canais, Vendas, Relatórios, Tipos de produto | Sim (só os da própria loja) | Sim (só os dela) |
| Pedidos, Clientes, WhatsApp, Entregas, Configurações | Sim | **Não** (a API responde 403) |
| Retirar nas lojas, Lojas parceiras | Sim | Não |
| Extrato e notas, Dados da loja | Não | Sim |

A loja parceira **não vê os dados do cliente** (nome, WhatsApp, endereço). Se for necessário para a nota fiscal, o dono
liga a chave "Mostrar o comprador para a nota fiscal" na ficha da loja (vem desligada). Mesmo assim o telefone nunca aparece.

## O caminho de uma compra com peça de parceira

1. O cliente monta a sacola com peças da Cidade Loja e de uma parceira. O site cria **uma compra** (`checkouts`) e **um pedido por loja** (`orders`).
2. **Regras da compra vêm sempre da Cidade Loja:** retirada, "só entrega na cidade", tempo de reserva e frete. O frete é cobrado **uma vez só**
   (no pedido da Cidade Loja, se houver; os pedidos das parceiras ficam com frete zero). O Pix é um só, com o total da compra.
3. O dono confirma o Pix. O estoque reservado vira saída.
4. **Retirar nas lojas:** a tela mostra, por loja, as peças que o entregador/dono precisa buscar. Não mostra dados do cliente.
   Enquanto as peças não forem marcadas como **retiradas**, o pedido não avança para "separando".
5. A loja parceira emite a **nota fiscal** (veja abaixo) e informa a chave em **Extrato e notas**.
6. Pedido entregue. Passam **7 dias** (prazo de desistência, `REGRET_DAYS`). O valor da venda menos a comissão fica **liberado para repasse**.
7. O dono clica em **Registrar repasse** na ficha da loja (informa o comprovante do Pix). O repasse é gravado e não pode ser repetido.

Cancelamento ou devolução antes do repasse cancelam a divisão (`payment_splits.status = refunded`). **Devolução depois do repasse
ainda não é tratada** (veja [08](08-limites-conhecidos.md)).

## Nota fiscal (Modelo 1)

A Cidade Loja se apresenta ao cliente, mas **a nota fiscal sai no nome e no CNPJ da loja que vendeu a peça**. Assim a receita
da Cidade Loja é só a comissão.

- O Dever **não emite** nota. A loja emite no sistema dela e informa aqui o **número** ou a **chave de acesso de 44 números**.
- A chave é conferida: tamanho, dígito verificador e, quando a loja tem CNPJ cadastrado, se o CNPJ dentro da chave é o dela.
- Só aceita nota depois do pagamento e em pedido que não foi encerrado. Uma loja não consegue mexer na nota de outra (responde "não encontrado").
- O cliente vê "Nota fiscal nº … chave …" na página do pedido, com o link para consultar em `nfe.fazenda.gov.br`.

> **Atenção:** a parte fiscal (quem emite, ICMS, repasse, se a comissão é serviço de intermediação) deve ser **confirmada com um contador**.
> O sistema registra o que acontece; ele não decide a regra tributária. A identificação de quem vende ao consumidor
> (Decreto 7.962/2013) também precisa ser atendida: a nota e os textos legais devem deixar isso claro.

## Cadastro de uma loja parceira (Lojas parceiras → Nova loja)

O dono informa nome da loja, responsável, e-mail, plano e as porcentagens. O sistema:

1. cria a loja (perfil, lugar "Loja", canais, tipos de produto), a regra de estoque online e a comissão;
2. cria o usuário do responsável com uma **senha provisória**, mostrada **uma única vez** na tela (anote e passe à pessoa);
3. a loja entra com essa senha e deve trocá-la em **Dados da loja → Trocar senha** (mínimo 8 caracteres).

Na ficha da loja o dono pode mudar plano, mensalidade, porcentagens, **gerar nova senha**, **pausar** (a loja deixa de entrar e
suas peças saem da vitrine) e ver o extrato com o botão de repasse.

> A loja parceira pode alterar sozinha a regra de divisão em **Estoque e canais**. Para o plano com comissão, o ideal é o dono
> conferir a porcentagem de tempos em tempos (travar isso é uma tarefa futura).

## Onde está no código

| Assunto | Arquivo |
|---|---|
| Cadastro, contrato, extrato, repasse | `backend/dever_api/modules/partners/` |
| Compra, frete único, retirada, nota fiscal | `backend/dever_api/modules/orders/service.py` |
| Quem é a plataforma / bloqueio de telas | `backend/dever_api/core/deps.py` (`platform_ctx`) |
| Testes do modelo | `backend/tests/test_partners.py` |
| Telas | `frontend/src/app/(admin)/admin/(painel)/` (`parceiros`, `retirar`, `extrato`, `dados`) |
