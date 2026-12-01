# Limites conhecidos

Sem enfeite: o que **não** foi testado e o que **não** existe.

## Não testado

| Item | Situação |
|---|---|
| **SQL Server** | O código usa SQLAlchemy e o script SQL é gerado, mas **nunca rodou num SQL Server de verdade**. O ambiente de construção só tinha SQLite e PostgreSQL. Seu computador será o primeiro teste |
| **Azure** | Os arquivos em `infra/azure/` e o guia seguem a documentação da Microsoft, mas **nada foi publicado nem testado** em conta Azure |
| **Windows** | Os `.bat` foram escritos com cuidado, mas não rodaram no seu Windows. Se algum passo falhar, a mensagem na janela preta diz qual |
| **Pix no app do banco** | O código do Pix (BR Code + CRC) segue o padrão do Banco Central e é testado, mas ainda não foi pago de verdade num app. Faça **um teste de R$ 1,00** com a sua chave antes de divulgar a loja |
| **Consulta de CEP** | Depende de um serviço público na internet. Se cair, o checkout deixa o cliente digitar o endereço à mão |

## WhatsApp: o que é real e o que depende de você

| Item | Situação |
|---|---|
| **Mensagem de compra no modo manual** | Funciona sem conta nenhuma: a mensagem fica pronta no painel e você toca para enviar pelo seu WhatsApp |
| **Envio automático (Meta)** | O código existe e é testado com respostas simuladas, mas **nunca enviou uma mensagem de verdade**. Depende de conta Meta, número verificado e modelo aprovado. Faça um teste com o seu próprio número antes de confiar |
| **Verificação do negócio na Meta** | Pode pedir documentos de empresa. Quem só tem CPF pode ter dificuldade; não confirmei a exigência. Por isso o modo manual é o ponto de partida |
| **Custo da Meta** | A Meta cobra por mensagem entregue, por categoria (utilidade, marketing…). O valor em reais não pude confirmar. Veja a tabela de preços no painel da Meta antes de ligar |
| **Dois números** | O número de acompanhamento (mensagem automática) precisa ser **outro** número, só com a API da Meta. O de atendimento e promoções é o WhatsApp da loja (Configurações) e continua no aplicativo normal |
| **Promoções** | Saem uma a uma pelo seu WhatsApp, sem automação, só para quem aceitou. Isso evita custo e reduz o risco de bloqueio, mas dá trabalho manual. Mandar em massa para quem não aceitou, ou muitas mensagens por dia, pode levar ao **bloqueio do número**. A Meta exige aceite claro e a LGPD também |
| **Registro do aceite** | Guardamos quando e como o cliente aceitou (compra, página do pedido ou loja). Quem responder SAIR deve ser tirado da lista por você, em WhatsApp → Contatos |

## Não existe ainda

- Confirmação automática de pagamento **só existe se o Asaas estiver ligado** ([12](12-pagamento-asaas.md)); por padrão você confere no banco. A integração nunca falou com o Asaas de verdade.
- Aviso automático por e-mail (por WhatsApp existe: uma mensagem de compra com o link; veja abaixo).
- Login separado para o entregador. Hoje quem entrega usa o painel da loja; o botão de WhatsApp está na tela Entregas.
- Troca de senha e múltiplos usuários pela tela.
- Cálculo de frete por distância (há um valor fixo).
- Painel geral da plataforma (vendas de todas as lojas somadas). O cadastro de lojas parceiras, extrato e repasse **existem**.
- Painel pensado para celular.

## Lojas parceiras: limites

| Item | Situação |
|---|---|
| **Nota fiscal** | O sistema **não emite** nota; a loja emite e informa número/chave (chave conferida por tamanho, dígito e CNPJ). Não guarda PDF/XML e não consulta a SEFAZ |
| **Regra tributária** | Não foi validada por contador. Nota no nome da loja e comissão como receita da Cidade Loja é a **intenção**, não parecer fiscal |
| **Repasse** | Registrado à mão (o dono paga o Pix e informa o comprovante). Só libera 7 dias depois da entrega |
| **Devolução depois do repasse** | Não tratada. Hoje o repasse já feito não é desfeito |
| **Porcentagem online** | A loja parceira consegue alterar a própria regra em Estoque e canais |
| **Compra com várias lojas** | O cliente vê **dois números de pedido** e um Pix só. A confirmação do pagamento é feita por pedido |
| **Retirada** | Depende do endereço preenchido em Dados da loja; sem ele a lista mostra "Endereço não informado" |
| **SQL Server** | Migração `0006` testada em SQLite e gerada para SQL Server/PostgreSQL, mas **não executada** em SQL Server real |
| **Senha provisória** | Aparece uma vez na tela. Sem e-mail, o dono precisa repassar à pessoa (e pode gerar outra) |

## Decisões que são suas

- **CPF público**: a lei exige identificar o vendedor, então o CPF fica visível no rodapé enquanto não houver CNPJ.
- **Textos legais** são modelos, não parecer jurídico.
- **Plano grátis do Azure**: serve para demonstrar. Dorme quando ninguém visita, tem limite de uso por dia e **não tem garantia**.
  Não use para vender de verdade.

## Observações técnicas

- O plano grátis do App Service **não tem "Always On"**: a tarefa que cancela reservas vencidas só roda enquanto a API está acordada.
- As fotos ficam no disco (`MEDIA_DIR`). No Azure, use o diretório persistente `/home` e faça cópia; depois, mova para Blob Storage.
- O carrinho fica no navegador do cliente. Se ele trocar de aparelho, a sacola não vai junto (o pedido, sim, pelo link).
- O limite de tentativas de login usa e-mail + endereço de quem chama. Como o site repassa as chamadas para a API, todas chegam
  do mesmo endereço; então alguém que erre a senha de propósito pode **bloquear temporariamente o seu login** (não consegue entrar, só atrapalhar).
  Melhoria prevista: ler o IP real do visitante (cabeçalho `X-Forwarded-For`) antes de abrir para outras lojas.
