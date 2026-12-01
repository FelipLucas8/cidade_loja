# Visão geral

## O que é

O **Dever** é um sistema com duas caras sobre o mesmo estoque:

1. **Painel da loja** (`/admin`): cadastro de produtos e fotos, entrada de mercadoria, venda no balcão,
   pedidos do site, entregas, relatórios e configurações.
2. **Loja online** (`/`): vitrine com filtros, página de produto com fotos, sacola, finalização com Pix
   (QR Code e copia e cola) e link para o cliente acompanhar o pedido.

O primeiro cliente é o próprio Felipe (marca **Dever**, `@dever_felps`), vendendo roupas. O desenho já
prevê o plano maior: oferecer o **sistema de estoque grátis** a comércios físicos da cidade e, em troca,
vender **uma fatia do estoque deles** na nossa loja online.

## A ideia central: baldes de estoque

Cada peça (por exemplo, "Camiseta preta M") tem o estoque dividido em dois **baldes**:

- **balcão**: o que a loja física vende;
- **online**: o que o site vende.

O site só enxerga o balde online e o balcão só mexe no balde do balcão. Assim, as duas vendas **nunca disputam a
mesma peça** e a soma dos dois baldes é o estoque real da prateleira. A regra de divisão é da loja
(ex.: "30% das peças novas vão para o site"). Veja detalhes em [03-banco-de-dados.md](03-banco-de-dados.md).

## Como um pedido do site anda

```
cliente escolhe a peça ─► sacola ─► finaliza (nome, WhatsApp, endereço)
        │
        ▼
peça fica RESERVADA (24 h por padrão) ─► cliente paga o Pix (QR Code)
        │
        ▼
cliente toca "Já fiz o pagamento"  (opcional: estende a reserva)
        │
        ▼
loja confere no banco e toca "Confirmar pagamento"  ─► a peça SAI do estoque
        │
        ▼
Separando ─► Saiu para entrega (ou Pronto para retirada) ─► Entregue
        │
        └─ até 7 dias depois de receber o cliente pode pedir devolução (CDC, art. 49)
```

Se ninguém paga no prazo, o pedido é cancelado sozinho e a peça volta para a prateleira.

## Palavras que usamos

| Palavra | Significa |
|---|---|
| Loja (merchant) | Um comércio dono de produtos e estoque. Hoje existe uma: a sua |
| Produto | Ex.: "Camiseta Oversized" |
| Opção / SKU / variante | Uma combinação vendável: "Camiseta Oversized, Preta, M". Tem código único |
| Tipo de produto | Define como as opções se chamam (Tamanho/Cor numa camiseta, Número num tênis) |
| Canal | Onde se vende: `store` (balcão) ou `online` (site) |
| Balde (bucket) | Quantidade de uma opção em um lugar e canal |
| Reserva | Peças seguradas para um pedido ainda não pago |
| Movimento | Cada mudança no estoque. Fica num livro-razão que nunca é editado |
| Checkout | A compra do cliente. Gera **um pedido por loja** (hoje há uma só) |

## O que foi trazido do sistema antigo

O sistema antigo (pasta `dever-estoque`) tinha estoque, fotos, vendas, pedidos e links de acompanhamento.
Tudo isso é importado para o novo por `importar-dados-antigos.bat`: produtos, opções, fotos, saldo,
histórico de vendas e devoluções, pedidos (com os **mesmos links**, então links já enviados a clientes
continuam funcionando) e as configurações da loja.
