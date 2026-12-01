# Próximos passos (tarefas futuras)

Ordem sugerida. Marque `[x]` quando concluir.

## Fase A: colocar a loja no ar e vender de verdade

- [ ] **Rodar tudo no seu SQL Server local** e anotar qualquer erro (o SQL Server ainda não foi testado, ver [08](08-limites-conhecidos.md)).
- [ ] **Importar os dados antigos** (`importar-dados-antigos.bat`) e conferir produto por produto.
- [ ] **Preencher Configurações**: WhatsApp, Instagram, Pix, entrega, e a seção "Quem vende" (nome, CPF, endereço, e-mail).
- [ ] **Revisar os textos legais** (Quem somos, Entrega e devolução, Privacidade). São modelos em português claro, **não** foram
      escritos por advogado. Mostre a um contador ou advogado antes de vender em volume.
- [ ] **Decidir o CPF público**: o CPF aparece no rodapé e nas políticas (exigência de identificação do vendedor). Quando abrir o CNPJ, troque em Configurações.
- [ ] **Publicar no Azure** ([04-publicar-no-azure.md](04-publicar-no-azure.md)) com plano grátis para demonstração.
- [ ] **Domínio próprio** (ex.: `dever.com.br`) e HTTPS no Azure; colocar o link na bio do Instagram.
- [ ] **Primeira venda real**: aí migrar de plano grátis para um plano pago pequeno (o grátis dorme e não tem garantia).
- [ ] **Backup automático** das fotos (hoje ficam no disco do App Service).

## Fase B: melhorar a operação

- [ ] Tela **Trocar senha / criar usuários** (funcionários com papéis).
- [ ] **Recuperar senha** por e-mail.
- [x] Mensagem de WhatsApp na compra, com o link de acompanhamento (manual ou automática pela Meta).
- [ ] **Ligar o envio automático da Meta** e testar com seu número (veja [06](06-operacao.md)).
- [ ] **E-mail** ao cliente (o WhatsApp só manda a mensagem de compra; as mudanças aparecem no link).
- [ ] **Login do entregador** com tela só de entregas.
- [ ] Receber o "SAIR" automaticamente (hoje você tira o cliente da lista à mão).
- [ ] Fotos: enviar para **Azure Blob Storage** em vez do disco (o disco do plano grátis tem 1 GB e some se o plano mudar).
- [ ] Fotos melhores: remoção de fundo/tratamento (a loja já gera versão principal e original).
- [ ] **Etiquetas e código de barras** (impressão) e leitura por câmera no celular na tela de Vendas.
- [ ] **Contagem de estoque** em lote (conferir prateleira por prateleira).
- [ ] Cupom de desconto e frete por faixa de CEP/bairro.
- [ ] Painel responsivo para celular (hoje a loja é; o painel é pensado para computador/tablet).

## Fase C: pagamento automático (exige CNPJ)

- [ ] Abrir **CNPJ** (MEI serve para começar).
- [x] Integração com o **Asaas** escrita: QR Code Pix pela API e **webhook** que confirma o pedido sozinho ([12](12-pagamento-asaas.md)).
- [ ] **Testar no sandbox do Asaas** (o código só rodou com respostas simuladas) e depois com R$ 1,00 de verdade.
- [ ] Conta no Asaas aprovada, chave Pix cadastrada e site publicado com HTTPS (o webhook precisa de endereço público).
- [ ] **Split do Asaas** para pagar as lojas parceiras automaticamente (hoje o repasse é manual).
- [ ] Cartão de crédito (taxas maiores; avaliar se compensa).

## Fase D: o plano de negócio (vender o sistema de estoque)

- [x] **Cadastro de novas lojas** pelo painel da plataforma (senha provisória). Falta o **convite por e-mail**.
- [x] Lojas parceiras, extrato e repasse por loja. Falta um **painel geral da plataforma** (vendas de todas as lojas somadas, comissão do mês).
- [ ] **Chaves de API** (`api_keys`) para PDV/ERP de outras lojas lerem e baixarem estoque (as tabelas existem; falta a rota e a tela).
- [x] **Vitrine multi-loja** com a origem escondida (o cliente vê só a Cidade Loja). Não haverá filtro por loja de propósito.
- [x] **Carrinho com várias lojas**: um pedido por loja, frete cobrado uma vez com as regras da Cidade Loja e Pix único.
- [x] **Divisão do pagamento** e **repasse** com a comissão, liberado 7 dias depois da entrega. Falta o repasse **automático** (hoje o dono paga por Pix e registra).
- [x] **Retirada nas lojas parceiras** e **nota fiscal** (a loja informa a chave). Veja [11](11-lojas-parceiras.md).
- [ ] **Conferir com um contador** o modelo fiscal (nota no nome da loja, comissão como receita) antes da primeira parceira real.
- [ ] **Travar a porcentagem online** da parceira (hoje ela mesma pode mudar em Estoque e canais).
- [ ] **Devolução depois do repasse**: definir se desconta do próximo repasse.
- [ ] **PDF/XML da nota** guardado no sistema (hoje só número e chave).
- [ ] **Confirmar pagamento por pedido** quando a compra mistura lojas (hoje a confirmação é por pedido).
- [ ] **Termos de uso e contrato** com as lojas parceiras (peça a um advogado).
- [ ] **Importador de planilha** (Excel/CSV) para a loja parceira migrar o estoque dela em minutos.
- [ ] **Separar o serviço de estoque** (`modules/inventory`) em outra aplicação, se a escala exigir. Os avisos `outbox_events` já estão no lugar.

## Ideias para o topo da loja

- [ ] Agendar imagens por data (por exemplo, Black Friday só entre dois dias).
- [ ] Escolher o ponto de corte da imagem (topo, centro ou base) em vez de sempre cortar pelo centro.
- [ ] Contar cliques de cada imagem para saber qual chama mais atenção.

## Fase E: tecnologia e custo

- [ ] **Migrar para PostgreSQL** (mais barato no Azure). Os testes já rodam nele. Falta o roteiro de cópia dos dados (SQL Server → PostgreSQL).
- [ ] **Integração contínua** (GitHub Actions rodando os testes a cada mudança). O arquivo de publicação já existe em `.github/workflows/`.
- [ ] **Monitoramento**: Azure Application Insights e alerta de site fora do ar.
- [ ] **Container (Docker)** do backend e do site, se sair do App Service.
- [ ] Testes automáticos de tela (Playwright) para loja e painel.
- [ ] Revisão de segurança antes de abrir a outras lojas: limite de tentativas por IP em toda a API, cabeçalhos de segurança, política de senhas. A auditoria já grava as mudanças no cadastro de produtos; falta gravar também as de pedidos, configurações e tipos.

## Ideias guardadas

Integração com Mercado Livre/Shopee como novos canais; programa de pontos; avaliação do cliente; lista de espera
("avise quando chegar"); transferência de estoque entre duas lojas da mesma pessoa.

## Ideias a partir da tela de Clientes

- Botão "chamar no WhatsApp" com mensagem pronta para clientes frios que gastaram bem (reativação).
- Lista de aniversariantes ou de quem comprou um produto específico, para avisar de reposição.
- Anonimizar os dados de um cliente a pedido dele (LGPD) e, opcionalmente, após alguns anos sem compra. Hoje os dados ficam guardados sem prazo.

## Ideias a partir do preço riscado

- Data de término da promoção ("até domingo"), com o preço voltando ao normal sozinho.
- Filtro "Em promoção" na vitrine e uma faixa de liquidação na página inicial.
- Desconto em vários produtos de uma vez (por categoria ou marca).
- Guardar o preço original no pedido, para medir quanto de desconto a loja deu no mês.

