# RetailOne — Data Model

## 1. Document Control

| Informação | Descrição |
| --- | --- |
| Projeto | Retail Data Integration & CDC Platform |
| Versão | 0.4.0 |
| Data | 2026-11-24 |
| Escopo | Conceptual, Logical and Physical Data Model — OLTP |
| Status | Approved — Pending Implementation |
| DM-001 | Approved — 2026-11-24 |
| LD-001–006 | Approved — 2026-11-24 |
| PD-001–008 | Approved — 2026-11-24 |
| Implementação | Not Started |

## 2. Purpose and Scope

Representar o domínio comercial da RetailOne, preservando as sete entidades do Documento Mestre e incorporando as três entidades aprovadas em DM-001. Modelo conceitual nas seções 3–16, lógico nas seções 17–24 e físico nas seções 25–33, com DDL de referência não executado.

## 3. Approved Decision — DM-001

Em 24/11/2026, o responsável pelo projeto aprovou a ampliação para dez entidades, incluindo `returns`, `return_items` e `refunds`, sem observações. A decisão complementa as regras de devolução e estorno já aprovadas; não autoriza funcionalidades comerciais adicionais. O Documento Mestre v1.0 permanece como baseline histórico. A alteração deverá ser refletida na arquitetura, nos contratos CDC e nos requisitos afetados durante a revisão documental.

## 4. Entity Catalogue

| Entidade | Grão conceitual | Responsabilidade |
| --- | --- | --- |
| `stores` | Uma unidade comercial | Loja física ou canal digital |
| `products` | Um produto comercializável | Identidade, SKU e preço vigente |
| `customers` | Um cliente fictício | Identificação comercial sem dados pessoais reais |
| `sales` | Uma venda | Cabeçalho, loja, cliente e estado comercial |
| `sale_items` | Uma linha de venda | Produto, quantidade, preço praticado e desconto |
| `payments` | Uma tentativa de pagamento | Valor, método e estado financeiro |
| `inventory_movements` | Uma movimentação de produto por loja | Entrada, saída ou ajuste de estoque |
| `returns` | Uma operação de devolução | Venda original e momento da devolução |
| `return_items` | Uma linha de devolução | Item original, quantidade e valor devolvido |
| `refunds` | Uma operação de estorno | Pagamento original, valor e resultado financeiro |

## 5. Conceptual Entity Relationship Diagram

```mermaid
erDiagram
    stores ||--o{ sales : registers
    customers o|--o{ sales : places
    sales ||--o{ sale_items : contains
    products ||--o{ sale_items : identifies
    sales ||--o{ payments : receives
    stores ||--o{ inventory_movements : records
    products ||--o{ inventory_movements : concerns
    sales ||--o{ returns : permits
    returns ||--|{ return_items : contains
    sale_items ||--o{ return_items : references
    payments ||--o{ refunds : reverses
    sale_items o|--o{ inventory_movements : motivates
    return_items o|--o{ inventory_movements : motivates
```

Os dois últimos vínculos são propostas de rastreabilidade a revisar. O diagrama representa cardinalidades estruturais, não todas as condições dependentes de estado. Não estabelece uma relação obrigatória entre devolução e estorno.

## 6. Relationships and Cardinalities

| Origem | Destino | Por origem | Por destino | Condição |
| --- | --- | --- | --- | --- |
| stores | sales | 0..N | 1 | Toda venda pertence a uma unidade |
| customers | sales | 0..N | 0..1 | Cliente obrigatório no canal digital |
| sales | sale_items | 0..N | 1 | Venda concluída exige pelo menos um item |
| products | sale_items | 0..N | 1 | Item referencia produto original |
| sales | payments | 0..N | 1 | Tentativas distintas, inclusive falhas |
| stores | inventory_movements | 0..N | 1 | Movimento pertence a uma unidade |
| products | inventory_movements | 0..N | 1 | Movimento pertence a um produto |
| sales | returns | 0..N | 1 | Somente vendas concluídas ou parcialmente devolvidas podem receber novas devoluções |
| returns | return_items | 1..N | 1 | Operação registrada contém itens |
| sale_items | return_items | 0..N | 1 | Quantidade acumulada limitada à vendida |
| payments | refunds | 0..N | 1 | Estorno vinculado ao pagamento original |
| sale_items | inventory_movements | 0..N | 0..1 | Proposta: rastrear saída por venda |
| return_items | inventory_movements | 0..N | 0..1 | Proposta: rastrear reposição efetiva |

## 7. Commercial Integrity

- Cada venda pertence a uma loja; cliente obrigatório no digital e opcional no físico.
- A venda concluída possui pelo menos um item. Quantidades vendidas são positivas.
- O preço praticado e os descontos originais são preservados; alterações no cadastro não reprecificam vendas anteriores.
- Cancelamento antes da conclusão preserva a venda e seu histórico. Após conclusão, a redução comercial ocorre por devolução.
- Cada linha devolvida referencia um item da mesma venda da operação de devolução.
- A soma das quantidades devolvidas aceitas não excede a quantidade vendida. O valor devolvido respeita o valor líquido original e a política de arredondamento.
- Devoluções sucessivas permanecem individualmente rastreáveis.

## 8. Financial Integrity

- Pagamentos parciais e múltiplos métodos são permitidos. Cada tentativa é distinta.
- Pagamentos falhos não compõem recebimentos. O estado comercial é independente do financeiro.
- Cada estorno referencia um pagamento original aprovado; estornos efetivados acumulados não excedem o valor aprovado.
- A existência de devolução não comprova que um estorno foi efetivado. Estornos pendentes ou falhos não reduzem recebimentos líquidos.
- Proposta: distinguir o resultado de cada estorno do estado agregado do pagamento. Domínios e transições dos estornos serão definidos no modelo lógico.
- A associação explícita de estornos a devoluções, inclusive quando houver múltiplos pagamentos, permanece decisão aberta. Não presumir correspondência um para um.

## 9. Inventory Integrity

O saldo por loja e produto deriva da soma dos movimentos assinados. Entradas são positivas, saídas negativas e ajustes não nulos. A conclusão da venda e sua baixa de estoque devem ocorrer atomicamente. Operações comerciais normais não podem produzir saldo negativo.

A devolução comercial não implica reposição automática: o movimento compensatório ocorre quando há retorno efetivo do produto ao estoque. Proposta: relacionar movimentos de venda e devolução aos itens de origem, evitando dupla baixa ou dupla reposição. Movimentos independentes, como abastecimento e ajuste, não exigem esses vínculos. Regras de exclusividade, limites acumulados, concorrência e consistência loja/produto serão detalhadas no modelo lógico e físico.

## 10. Lifecycle and State

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> COMPLETED
    PENDING --> CANCELED
    COMPLETED --> PARTIALLY_RETURNED
    COMPLETED --> RETURNED
    PARTIALLY_RETURNED --> PARTIALLY_RETURNED
    PARTIALLY_RETURNED --> RETURNED
```

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> APPROVED
    PENDING --> FAILED
    APPROVED --> PARTIALLY_REFUNDED
    APPROVED --> REFUNDED
    PARTIALLY_REFUNDED --> PARTIALLY_REFUNDED
    PARTIALLY_REFUNDED --> REFUNDED
```

Os estados acima preservam as decisões comerciais e financeiras anteriores. Os estados de uma devolução individual e de um estorno individual ainda não estão definidos. O estado consolidado financeiro deve considerar operações válidas, não apenas a última tentativa.

## 11. Worked Example

Exemplo sintético: venda concluída de cinco unidades a R$ 100,00, sem desconto ou imposto adicional, integralmente paga. Duas devoluções aceitas, de uma unidade cada, e dois estornos efetivados de R$ 100,00 cada.

| Medida | Resultado ilustrativo |
| --- | --- |
| Venda original | R$ 500,00 |
| Quantidade devolvida | 2 |
| Receita líquida comercial | R$ 300,00 |
| Pagamento aprovado original | R$ 500,00 |
| Estornos efetivados | R$ 200,00 |
| Recebimento líquido | R$ 300,00 |
| Variação líquida do estoque | -3 unidades, se ambas forem efetivamente repostas |

Se o segundo estorno estiver pendente, a receita comercial permanece R$ 300,00, mas o recebimento líquido é R$ 400,00. Não subtrair estornos novamente da receita comercial já ajustada por devoluções.

## 12. CDC and Analytical Implications

As dez entidades passam a integrar o escopo proposto de captura CDC. Revisar publication, tópicos, snapshot, contratos e testes para as três novas entidades. Preservar eventos brutos na Bronze, estado corrente na Silver e grãos independentes na Gold. Agregar devoluções e estornos separadamente antes de combinar com vendas e pagamentos para evitar multiplicação por joins. Reconciliação deve ocorrer após convergência e com corte consistente; não presumir ordenação global entre tópicos.

## 13. Conceptual Validation Plan

| ID | Cenário | Resultado esperado |
| --- | --- | --- |
| CM-01 | Venda física sem cliente | Permitida |
| CM-02 | Venda digital sem cliente | Rejeitada |
| CM-03 | Conclusão sem itens | Rejeitada |
| CM-04 | Alteração do preço vigente | Preço histórico preservado |
| CM-05 | Duas devoluções parciais válidas | Ambas rastreáveis |
| CM-06 | Devolução superior ao vendido | Rejeitada |
| CM-07 | Item devolvido de outra venda | Rejeitado |
| CM-08 | Estornos sucessivos válidos | Valores reconciliáveis |
| CM-09 | Estorno acima do aprovado | Rejeitado |
| CM-10 | Devolução sem estorno efetivado | Receita e recebimento distintos |
| CM-11 | Devolução sem reposição efetiva | Sem entrada automática |
| CM-12 | Reposição duplicada | Rejeitada |
| CM-13 | Venda com estoque insuficiente | Sem conclusão parcial ou saldo negativo |

Todos os cenários são planejados; nenhum foi executado. Complementam, sem substituir, os testes obrigatórios do Documento Mestre.

## 14. Academic Foundations and Applied Learning

Claver, Marcos (2024), Fundamentos em Engenharia de Dados, Módulo 1, seção 1.2, páginas 5–6: levantamento de requisitos, alinhamento com negócio, homologação e documentação. Aplicação: converter regras aprovadas em entidades e critérios de validação antes da implementação. A técnica de cardinalidades e normalização aqui utilizada é conhecimento de modelagem relacional aplicado ao projeto, não uma reprodução dessas páginas.

Exercício: explicar a diferença entre venda, item, devolução, pagamento, estorno e movimento de estoque; percorrer CM-05 e CM-10 manualmente; identificar o grão de cada registro e os limites acumulados. A execução SQL fica para fases posteriores.

## 15. Conceptual Open Decisions and Next Steps

- Aprovar o modelo conceitual completo, incluindo os vínculos propostos de estoque.
- Definir atributos, identificadores, chaves e dependências funcionais no modelo lógico.
- Definir estados de devolução e estorno, associação entre ambos, alocação de descontos e impostos, arredondamento de devoluções sucessivas e limites acumulados.
- Definir política de exclusão, concorrência, integridade transacional e índices no modelo físico.
- Atualizar documentos afetados por DM-001, incluindo ADR-002, ADR-003 e contrato CDC; não alterar silenciosamente a baseline histórica.
- Revisar formalmente os ADRs e executar validações apenas quando a infraestrutura estiver disponível.

## 16. References and Change Control

- Documento Mestre de Planejamento Técnico v1.0, 23/11/2026, seções 6–9 (consultadas nesta atividade).
- Claver, Marcos. Fundamentos em Engenharia de Dados. 2024. Módulo 1, seção 1.2, páginas 5–6 (consultadas nesta atividade).
- Decisão DM-001, aprovação explícita de 24/11/2026, sem observações.
- Documentos relacionados: requirements.md v0.2.0, architecture.md v0.1.0 e ADRs 001–003. Revisão integral das cópias locais pendente.

| Versão | Alteração | Status |
| --- | --- | --- |
| 0.1.0 | Modelo conceitual com dez entidades e registro DM-001 | Pending Model Review |
| 0.2.0 | Modelo lógico, dicionário, integridade e propostas LD-001–006 | Pending Model Review |
| 0.3.0 | Aprovação LD-001–006 e especificação física proposta | Historical |
| 0.4.0 | Consolidação PD-001–008 | Approved — Pending Implementation |

## 17. Logical Model — Design Decisions

As decisões LD-001 a LD-006 foram aprovadas em 24/11/2026, sem ressalvas. DM-001 permanece aprovada. A especificação DDL proposta consta na seção 27.

| ID | Proposta | Justificativa |
| --- | --- | --- |
| LD-001 | Identificadores substitutos imutáveis; SKU e customer_code únicos | Chaves estáveis para CDC e integridade |
| LD-002 | Devolução registrada somente quando aceita, com cabeçalho e itens na mesma transação | Evitar estados de solicitação fora do escopo |
| LD-003 | Estorno individual PENDING, COMPLETED ou FAILED; sem vínculo obrigatório com returns | Separar liquidação financeira de devolução comercial |
| LD-004 | Movimento de venda ou reposição referencia exatamente um item de origem; demais movimentos sem referência | Rastreabilidade e prevenção de efeitos duplicados |
| LD-005 | Desconto e imposto como valores totais por linha; alocação cumulativa proporcional em devoluções | Preservar valores históricos e eliminar resíduos de arredondamento |
| LD-006 | Inativação de cadastros; registros comerciais preservados por estados e operações compensatórias | Evitar exclusão de histórico |

## 18. Logical Data Dictionary

Legenda: PK = chave primária; FK = chave estrangeira; AK = chave alternativa; R = obrigatório; O = opcional. Domínios são abstratos; tipos PostgreSQL, defaults e índices serão definidos na versão física. Todos os instantes são UTC; valores monetários finais em BRL com duas casas decimais. Identificadores não são reutilizados.

### 18.1 stores

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| store_id | Identificador | R | PK | Unidade comercial |
| name | Texto | R | — | Nome não vazio |
| channel | Enum | R | — | PHYSICAL ou DIGITAL |
| is_active | Booleano | R | — | Elegibilidade para novas vendas |

### 18.2 products

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| product_id | Identificador | R | PK | Produto |
| sku | Código | R | AK | SKU único e estável |
| name | Texto | R | — | Nome não vazio |
| category | Texto | R | — | Categoria simples, sem cadastro adicional |
| current_price | Monetário | R | — | Preço vigente não negativo |
| updated_at | Instante | R | — | Última alteração |
| is_active | Booleano | R | — | Elegibilidade comercial |

### 18.3 customers

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| customer_id | Identificador | R | PK | Cliente sintético |
| customer_code | Código | R | AK | Código único fictício |
| is_active | Booleano | R | — | Elegibilidade para novas vendas |

### 18.4 sales

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| sale_id | Identificador | R | PK | Venda |
| store_id | Identificador | R | FK | stores |
| customer_id | Identificador | O | FK | customers; obrigatório no digital |
| status | Enum | R | — | Estados comerciais aprovados |
| created_at | Instante | R | — | Abertura |
| completed_at | Instante | O | — | Conclusão original; preservada após devolução |
| canceled_at | Instante | O | — | Cancelamento antes da conclusão |
| updated_at | Instante | R | — | Última alteração |

### 18.5 sale_items

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| sale_item_id | Identificador | R | PK | Linha original |
| sale_id | Identificador | R | FK | sales |
| product_id | Identificador | R | FK | products |
| quantity | Inteiro positivo | R | — | Unidades vendidas |
| unit_price | Monetário | R | — | Preço praticado não negativo |
| discount_amount | Monetário | R | — | Desconto total da linha, entre zero e bruto |
| tax_amount | Monetário | R | — | Imposto total separado, não negativo |

Não impor unicidade sale_id + product_id: o mesmo produto pode aparecer em linhas distintas. Congelar itens após conclusão.

### 18.6 payments

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| payment_id | Identificador | R | PK | Tentativa individual |
| sale_id | Identificador | R | FK | sales |
| amount | Monetário positivo | R | — | Valor original da tentativa |
| method | Enum | R | — | CASH, PIX, CREDIT_CARD, DEBIT_CARD (proposta) |
| status | Enum | R | — | Estados financeiros aprovados |
| created_at | Instante | R | — | Início |
| approved_at | Instante | O | — | Aprovação original, preservada após estorno |
| updated_at | Instante | R | — | Última alteração |

### 18.7 returns

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| return_id | Identificador | R | PK | Operação aceita |
| sale_id | Identificador | R | FK | sales |
| occurred_at | Instante | R | — | Aceitação comercial |

LD-002: existência da operação significa aceitação; não há workflow de solicitação. Cabeçalho sem itens é inválido ao commit.

### 18.8 return_items

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| return_item_id | Identificador | R | PK | Linha devolvida |
| return_id | Identificador | R | FK | returns |
| sale_item_id | Identificador | R | FK | sale_items |
| quantity | Inteiro positivo | R | — | Unidades devolvidas |
| net_amount | Monetário | R | — | Valor comercial devolvido, sem imposto separado |
| tax_amount | Monetário | R | — | Parcela de imposto devolvida |

AK proposta: (return_id, sale_item_id), consolidando cada item original uma vez por operação. A mesma linha pode aparecer em operações distintas. Valores são registros históricos da alocação realizada, não preço vigente.

### 18.9 refunds

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| refund_id | Identificador | R | PK | Tentativa individual de estorno |
| payment_id | Identificador | R | FK | payments |
| amount | Monetário positivo | R | — | Valor solicitado |
| status | Enum | R | — | PENDING, COMPLETED, FAILED (proposta) |
| created_at | Instante | R | — | Solicitação |
| resolved_at | Instante | O | — | Resultado final |

Não adicionar return_id: um estorno pode cobrir mais de uma devolução e uma devolução pode exigir vários pagamentos. A v1 reconcilia no grão da venda e pagamento, sem alocação exata devolução-estorno. Novas tentativas recebem novos IDs.

### 18.10 inventory_movements

| Atributo | Domínio | Obrig. | Chave | Semântica |
| --- | --- | --- | --- | --- |
| movement_id | Identificador | R | PK | Movimento individual |
| store_id | Identificador | R | FK | stores |
| product_id | Identificador | R | FK | products |
| quantity_delta | Inteiro assinado | R | — | Variação não nula |
| type | Enum | R | — | RECEIPT, SALE, RETURN, ADJUSTMENT (proposta) |
| occurred_at | Instante | R | — | Momento efetivo |
| sale_item_id | Identificador | O | FK | Origem de baixa SALE |
| return_item_id | Identificador | O | FK | Origem de reposição RETURN |

SALE: exatamente uma baixa por linha concluída, delta = -quantity; RETURN: uma ou mais reposições efetivas, soma limitada à quantidade devolvida; RECEIPT positivo; ADJUSTMENT não nulo. RECEIPT e ADJUSTMENT não referenciam itens. Loja e produto devem coincidir com a origem quando vinculados; para v1, reposição na loja original é aprovada (PD-005). Não armazenar saldo.

## 19. Logical ERD

```mermaid
erDiagram
    stores ||--o{ sales : registers
    customers o|--o{ sales : places
    sales ||--o{ sale_items : contains
    products ||--o{ sale_items : identifies
    sales ||--o{ payments : receives
    sales ||--o{ returns : permits
    returns ||--|{ return_items : contains
    sale_items ||--o{ return_items : references
    payments ||--o{ refunds : reverses
    stores ||--o{ inventory_movements : records
    products ||--o{ inventory_movements : concerns
    sale_items o|--o| inventory_movements : deducts
    return_items o|--o{ inventory_movements : replenishes
    stores {
        identifier store_id PK
        text name
        enum channel
        boolean is_active
    }
    products {
        identifier product_id PK
        code sku UK
        text name
        text category
        money current_price
        instant updated_at
        boolean is_active
    }
    customers {
        identifier customer_id PK
        code customer_code UK
        boolean is_active
    }
    sales {
        identifier sale_id PK
        identifier store_id FK
        identifier customer_id FK
        enum status
        instant created_at
        instant completed_at
        instant canceled_at
        instant updated_at
    }
    sale_items {
        identifier sale_item_id PK
        identifier sale_id FK
        identifier product_id FK
        integer quantity
        money unit_price
        money discount_amount
        money tax_amount
    }
    payments {
        identifier payment_id PK
        identifier sale_id FK
        money amount
        enum method
        enum status
        instant created_at
        instant approved_at
        instant updated_at
    }
    returns {
        identifier return_id PK
        identifier sale_id FK
        instant occurred_at
    }
    return_items {
        identifier return_item_id PK
        identifier return_id FK
        identifier sale_item_id FK
        integer quantity
        money net_amount
        money tax_amount
    }
    refunds {
        identifier refund_id PK
        identifier payment_id FK
        money amount
        enum status
        instant created_at
        instant resolved_at
    }
    inventory_movements {
        identifier movement_id PK
        identifier store_id FK
        identifier product_id FK
        integer quantity_delta
        enum type
        instant occurred_at
        identifier sale_item_id FK
        identifier return_item_id FK
    }
```

A cardinalidade SALE 0..1 refina a proposta conceitual anterior. Restrições condicionais, chave alternativa composta e limites acumulados são especificados no texto, não apenas no diagrama.

## 20. Functional Dependencies and Normalization

| Relação | Determinantes candidatos | Dependência proposta |
| --- | --- | --- |
| stores | store_id | Identificador determina atributos da unidade |
| products | product_id; sku | Cada chave determina atributos do produto |
| customers | customer_id; customer_code | Cada chave determina atributos do cliente |
| sales | sale_id | Identificador determina cabeçalho |
| sale_items | sale_item_id | Identificador determina linha histórica |
| payments | payment_id | Identificador determina tentativa |
| returns | return_id | Identificador determina operação |
| return_items | return_item_id; (return_id, sale_item_id) | Cada chave determina quantidade e valores alocados |
| refunds | refund_id | Identificador determina tentativa de estorno |
| inventory_movements | movement_id | Identificador determina movimento |

1FN: atributos escalares, sem listas de itens ou pagamentos. 2FN: atributos não-chave dependem da chave inteira, inclusive a chave composta alternativa de return_items. 3FN: evitar dependências transitivas, como nome de produto em sale_items ou nome de loja em sales. Preço praticado é fato histórico distinto de current_price.

Exceção deliberada: inventory_movements preserva store_id e product_id mesmo quando a origem comercial os determina. A dependência é condicional ao tipo de movimento; há redundância controlada e risco de inconsistência. Não declarar 3FN estrita para toda a estrutura sem resolver essa exceção. Validar coerência na transação. Estados agregados de venda/pagamento também são materializados e devem ser sincronizados com operações filhas; não armazenar totais ou saldos redundantes.

## 21. Integrity and Transaction Boundaries

| ID | Regra | Mecanismo físico a avaliar |
| --- | --- | --- |
| LI-01 | PK e AK únicas, FK existentes, campos obrigatórios | PK, UNIQUE, FK, NOT NULL |
| LI-02 | Quantidades, valores, domínios e sinais válidos | CHECK e domínios |
| LI-03 | Cliente obrigatório no digital; cadastros ativos para novas operações | Validação transacional entre tabelas |
| LI-04 | Venda concluída tem itens e baixa integral | Transação única e validação de estado |
| LI-05 | Devolução referencia item da mesma venda e respeita limite acumulado | Bloqueio da venda/item e validação |
| LI-06 | Estornos efetivados mais pendentes não excedem pagamento aprovado | Bloqueio do pagamento e validação; falhas liberam reserva |
| LI-07 | Baixa única por item; reposições acumuladas limitadas | Unicidade condicional e bloqueio do item devolvido |
| LI-08 | Saldo não negativo em operações comerciais normais | Serialização por loja/produto; validar e gravar atomicamente |
| LI-09 | Estados e timestamps coerentes | CHECK local e validação de transições |
| LI-10 | Sem exclusão em cascata de histórico comercial | FK restritiva e política de operação |

CHECK isolado não garante somas entre registros nem integridade sob concorrência. Proposta física a estudar: locks transacionais por par loja/produto em ordem determinística, ou isolamento serializável com retry; todos os escritores devem seguir o mesmo protocolo. Não escolher implementação antes da fase física. Estorno COMPLETED ou FAILED é terminal; PENDING pode transitar para ambos. Atualizar status agregado do pagamento atomicamente com estorno efetivado. Atualizar status comercial atomicamente com devolução aceita. IDs de operação estáveis devem ser reutilizados em retries da mesma operação, não em novas tentativas. CDC idempotente não substitui idempotência OLTP.

## 22. Monetary Allocation and Analytical Grain

Decisão LD-005: bruto = quantity × unit_price; líquido comercial da linha = bruto - discount_amount. Imposto separado, adicional ao líquido comercial na cobrança (PD-006), sem simular legislação fiscal. Para quantidade acumulada devolvida q, alocação cumulativa de valor V = arredondar(V × q / quantidade original, 2); valor da nova devolução = alocação cumulativa nova menos anterior. Aplicar separadamente ao líquido comercial e ao imposto. Exemplo: líquido R$ 100,00 para três unidades, devoluções sucessivas de uma unidade geram R$ 33,33, R$ 33,34 e R$ 33,33; total R$ 100,00. Usar decimal exato e arredondamento comercial, nunca float binário.

Receita comercial reconhecida = soma líquida dos itens de vendas concluídas (incluindo estados de devolução) menos devoluções aceitas. Recebimento líquido = valores originalmente aprovados menos estornos COMPLETED; incluir pagamentos PARTIALLY_REFUNDED e REFUNDED na base original. Impostos reportados separadamente; tratamento de inclusão no valor a cobrar ainda requer aprovação. Cancelamentos antes da conclusão não geram receita; pagamentos aprovados de vendas canceladas continuam no financeiro até estorno efetivo. Não exigir igualdade receita/recebimento a cada instante.

| Fato candidato | Grão |
| --- | --- |
| fact_sales | Uma venda |
| fact_sale_items | Uma linha original |
| fact_payments | Uma tentativa |
| fact_returns | Uma operação aceita |
| fact_return_items | Uma linha devolvida |
| fact_refunds | Uma tentativa de estorno |
| fact_inventory_movements | Um movimento |

Agregar cada fluxo ao grão desejado antes de combinar. Não juntar diretamente múltiplos itens, pagamentos e devoluções por sale_id e somar valores. Definição final Gold e KPIs pendente.

## 23. Logical Validation Plan

| ID | Cenário planejado | Resultado esperado |
| --- | --- | --- |
| LM-01 | SKU ou customer_code repetido | Rejeição |
| LM-02 | FK inexistente | Rejeição |
| LM-03 | Venda digital sem cliente | Rejeição |
| LM-04 | Duas baixas para o mesmo item | Rejeição da segunda |
| LM-05 | Duas vendas concorrentes disputam saldo insuficiente | Sem saldo negativo |
| LM-06 | Devoluções concorrentes excedem quantidade original | Rejeição do excesso |
| LM-07 | Estornos pendentes concorrentes excedem saldo elegível | Rejeição do excesso |
| LM-08 | Estorno falho | Não reduz recebimento e libera reserva |
| LM-09 | Três devoluções com arredondamento residual | Soma igual ao valor original |
| LM-10 | Movimento vinculado a loja/produto divergente | Rejeição |
| LM-11 | Reposição acima da quantidade devolvida | Rejeição |
| LM-12 | Venda com múltiplos itens, pagamentos e devoluções | Reconciliação sem fan-out |

Nenhum teste executado. Complementam CM-01–13 e T01–13; implementação e evidência serão posteriores.

## 24. Academic Application and Logical Review Gate

Documento Mestre v1.0, seções 6–9, e requirements.md v0.2.0, seção 14, reconsultados nesta atividade. Claver (2024), Módulo 1, seções 3.1–3.2, páginas 22–23: distinção entre processamento transacional e analítico. Aplicação: modelo OLTP preserva operações individuais e integridade; agregações e dimensões ficam no Analytics. Dependências funcionais e normalização são técnicas complementares de modelagem relacional, não atribuídas a essas páginas.

Exercício manual: identificar determinantes de return_items, calcular as três parcelas de LD-005, explicar por que uma FK não garante que o item devolvido pertença à mesma venda e por que CHECK não resolve concorrência. Revisar LD-001–006, confirmar tratamento de impostos, revisar exceção de normalização e política de reposição. Somente após revisão avançar para tipos físicos, constraints, índices, migrations e protocolo transacional. Atualizar documentos afetados por DM-001 antes do segundo commit. ADRs aprovados em 24/11/2026.


## 25. Physical Design Decisions

Todas as decisões PD abaixo foram aprovadas em 24/11/2026, sem ressalvas; não implementadas. As seções anteriores preservam a evolução histórica; esta seção e as seguintes prevalecem sobre propostas físicas anteriores.

| ID | Proposta | Justificativa |
| --- | --- | --- |
| PD-001 | Schema retail, IDs UUID fornecidos pela aplicação | IDs estáveis em retries e CDC; sem extensão obrigatória |
| PD-002 | NUMERIC(14,2), INTEGER, TIMESTAMPTZ, TEXT e BOOLEAN | Precisão monetária, unidades inteiras e instantes inequívocos |
| PD-003 | FK restritiva, CHECK locais e índices B-tree seletivos | Integridade e acesso por relacionamentos |
| PD-004 | READ COMMITTED com locks de linhas e advisory locks transacionais por loja/produto | Serializar operações concorrentes sem tabela de saldo |
| PD-005 | Reposição na loja original; manter redundância controlada de loja/produto | Rastreabilidade; validar correspondência com origem |
| PD-006 | Imposto separado, adicional ao líquido comercial no valor a cobrar | Hipótese fiscal simplificada aprovada |
| PD-007 | Publication explícita das dez tabelas; replica identity DEFAULT | Chaves estáveis, sem FULL indiscriminado |
| PD-008 | Migrations SQL versionadas e transacionais | Reprodutibilidade e revisão |

PD-006 não representa legislação tributária. Homologar KPIs de cobrança durante Analytics. PD-005 limita devoluções entre lojas na v1. A redundância de estoque não constitui alegação de 3FN estrita.

## 26. Physical Data Dictionary

A seção 18 permanece como dicionário semântico; a tabela abaixo complementa todos os atributos com tipos físicos. Todos são NOT NULL exceto os explicitamente indicados como opcionais. IDs e timestamps de negócio são fornecidos pela aplicação; defaults de booleanos e valores zero constam no DDL. UUIDs devem ser determinísticos nos fixtures e estáveis nos retries. Não usar FLOAT para dinheiro. TIMESTAMPTZ representa instantes; configurar sessões UTC, não presumir que o tipo preserve o fuso original.

| Entidade | UUID | TEXT | INTEGER | NUMERIC(14,2) | TIMESTAMPTZ | BOOLEAN | Opcionais |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stores | store_id | name, channel | — | — | — | is_active | — |
| products | product_id | sku, name, category | — | current_price | updated_at | is_active | — |
| customers | customer_id | customer_code | — | — | — | is_active | — |
| sales | sale_id, store_id, customer_id | status | — | — | created_at, completed_at, canceled_at, updated_at | — | customer_id, completed_at, canceled_at |
| sale_items | sale_item_id, sale_id, product_id | — | quantity | unit_price, discount_amount, tax_amount | — | — | — |
| payments | payment_id, sale_id | method, status | — | amount | created_at, approved_at, updated_at | — | approved_at |
| returns | return_id, sale_id | — | — | — | occurred_at | — | — |
| return_items | return_item_id, return_id, sale_item_id | — | quantity | net_amount, tax_amount | — | — | — |
| refunds | refund_id, payment_id | status | — | amount | created_at, resolved_at | — | resolved_at |
| inventory_movements | movement_id, store_id, product_id, sale_item_id, return_item_id | type | quantity_delta | — | occurred_at | — | sale_item_id, return_item_id |

## 27. Proposed PostgreSQL DDL

Especificação de referência para revisão, não migration executada. Os CHECK monetários rejeitam NaN; NUMERIC com precisão declarada rejeita infinitos. A aplicação deve validar escala antes de inserir, pois PostgreSQL pode arredondar automaticamente. Limitar bruto de linha ao máximo de NUMERIC(14,2); agregações usam NUMERIC sem limite de precisão intermediária.

```sql
BEGIN;
CREATE SCHEMA retail;
SET LOCAL TIME ZONE 'UTC';
CREATE TABLE retail.stores (
    store_id uuid PRIMARY KEY,
    name text NOT NULL CHECK (btrim(name) <> ''),
    channel text NOT NULL CHECK (channel IN ('PHYSICAL','DIGITAL')),
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.products (
    product_id uuid PRIMARY KEY,
    sku text NOT NULL UNIQUE CHECK (btrim(sku) <> ''),
    name text NOT NULL CHECK (btrim(name) <> ''),
    category text NOT NULL CHECK (btrim(category) <> ''),
    current_price numeric(14,2) NOT NULL CHECK (current_price >= 0 AND current_price <> 'NaN'::numeric),
    updated_at timestamptz NOT NULL,
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.customers (
    customer_id uuid PRIMARY KEY,
    customer_code text NOT NULL UNIQUE CHECK (btrim(customer_code) <> ''),
    is_active boolean NOT NULL DEFAULT true
);
CREATE TABLE retail.sales (
    sale_id uuid PRIMARY KEY,
    store_id uuid NOT NULL REFERENCES retail.stores ON DELETE RESTRICT ON UPDATE RESTRICT,
    customer_id uuid REFERENCES retail.customers ON DELETE RESTRICT ON UPDATE RESTRICT,
    status text NOT NULL CHECK (status IN ('PENDING','COMPLETED','CANCELED','PARTIALLY_RETURNED','RETURNED')),
    created_at timestamptz NOT NULL,
    completed_at timestamptz,
    canceled_at timestamptz,
    updated_at timestamptz NOT NULL,
    CHECK (updated_at >= created_at),
    CHECK (completed_at IS NULL OR completed_at BETWEEN created_at AND updated_at),
    CHECK (canceled_at IS NULL OR canceled_at BETWEEN created_at AND updated_at),
    CHECK ((status = 'PENDING' AND completed_at IS NULL AND canceled_at IS NULL)
        OR (status = 'CANCELED' AND completed_at IS NULL AND canceled_at IS NOT NULL)
        OR (status IN ('COMPLETED','PARTIALLY_RETURNED','RETURNED') AND completed_at IS NOT NULL AND canceled_at IS NULL))
);
CREATE TABLE retail.sale_items (
    sale_item_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    product_id uuid NOT NULL REFERENCES retail.products ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity integer NOT NULL CHECK (quantity > 0),
    unit_price numeric(14,2) NOT NULL CHECK (unit_price >= 0 AND unit_price <> 'NaN'::numeric),
    discount_amount numeric(14,2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0 AND discount_amount <> 'NaN'::numeric),
    tax_amount numeric(14,2) NOT NULL DEFAULT 0 CHECK (tax_amount >= 0 AND tax_amount <> 'NaN'::numeric),
    CHECK (quantity * unit_price <= 999999999999.99),
    CHECK (discount_amount <= quantity * unit_price)
);
CREATE TABLE retail.payments (
    payment_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    amount numeric(14,2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
    method text NOT NULL CHECK (method IN ('CASH','PIX','CREDIT_CARD','DEBIT_CARD')),
    status text NOT NULL CHECK (status IN ('PENDING','APPROVED','FAILED','PARTIALLY_REFUNDED','REFUNDED')),
    created_at timestamptz NOT NULL,
    approved_at timestamptz,
    updated_at timestamptz NOT NULL,
    CHECK (updated_at >= created_at),
    CHECK (approved_at IS NULL OR approved_at BETWEEN created_at AND updated_at),
    CHECK ((status IN ('PENDING','FAILED') AND approved_at IS NULL)
        OR (status IN ('APPROVED','PARTIALLY_REFUNDED','REFUNDED') AND approved_at IS NOT NULL))
);
CREATE TABLE retail.returns (
    return_id uuid PRIMARY KEY,
    sale_id uuid NOT NULL REFERENCES retail.sales ON DELETE RESTRICT ON UPDATE RESTRICT,
    occurred_at timestamptz NOT NULL
);
CREATE TABLE retail.return_items (
    return_item_id uuid PRIMARY KEY,
    return_id uuid NOT NULL REFERENCES retail.returns ON DELETE RESTRICT ON UPDATE RESTRICT,
    sale_item_id uuid NOT NULL REFERENCES retail.sale_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity integer NOT NULL CHECK (quantity > 0),
    net_amount numeric(14,2) NOT NULL CHECK (net_amount >= 0 AND net_amount <> 'NaN'::numeric),
    tax_amount numeric(14,2) NOT NULL CHECK (tax_amount >= 0 AND tax_amount <> 'NaN'::numeric),
    UNIQUE (return_id, sale_item_id)
);
CREATE TABLE retail.refunds (
    refund_id uuid PRIMARY KEY,
    payment_id uuid NOT NULL REFERENCES retail.payments ON DELETE RESTRICT ON UPDATE RESTRICT,
    amount numeric(14,2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
    status text NOT NULL CHECK (status IN ('PENDING','COMPLETED','FAILED')),
    created_at timestamptz NOT NULL,
    resolved_at timestamptz,
    CHECK (resolved_at IS NULL OR resolved_at >= created_at),
    CHECK ((status = 'PENDING' AND resolved_at IS NULL)
        OR (status IN ('COMPLETED','FAILED') AND resolved_at IS NOT NULL))
);
CREATE TABLE retail.inventory_movements (
    movement_id uuid PRIMARY KEY,
    store_id uuid NOT NULL REFERENCES retail.stores ON DELETE RESTRICT ON UPDATE RESTRICT,
    product_id uuid NOT NULL REFERENCES retail.products ON DELETE RESTRICT ON UPDATE RESTRICT,
    quantity_delta integer NOT NULL CHECK (quantity_delta <> 0),
    type text NOT NULL,
    occurred_at timestamptz NOT NULL,
    sale_item_id uuid REFERENCES retail.sale_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    return_item_id uuid REFERENCES retail.return_items ON DELETE RESTRICT ON UPDATE RESTRICT,
    CHECK ((type = 'SALE' AND quantity_delta < 0 AND sale_item_id IS NOT NULL AND return_item_id IS NULL)
        OR (type = 'RETURN' AND quantity_delta > 0 AND return_item_id IS NOT NULL AND sale_item_id IS NULL)
        OR (type = 'RECEIPT' AND quantity_delta > 0 AND sale_item_id IS NULL AND return_item_id IS NULL)
        OR (type = 'ADJUSTMENT' AND sale_item_id IS NULL AND return_item_id IS NULL))
);
CREATE UNIQUE INDEX uq_inventory_sale_item ON retail.inventory_movements (sale_item_id) WHERE type = 'SALE';
CREATE INDEX ix_sales_store ON retail.sales (store_id);
CREATE INDEX ix_sales_customer ON retail.sales (customer_id);
CREATE INDEX ix_sale_items_sale ON retail.sale_items (sale_id);
CREATE INDEX ix_sale_items_product ON retail.sale_items (product_id);
CREATE INDEX ix_payments_sale ON retail.payments (sale_id);
CREATE INDEX ix_returns_sale ON retail.returns (sale_id);
CREATE INDEX ix_return_items_sale_item ON retail.return_items (sale_item_id);
CREATE INDEX ix_refunds_payment ON retail.refunds (payment_id);
CREATE INDEX ix_inventory_store_product ON retail.inventory_movements (store_id, product_id);
CREATE INDEX ix_inventory_product ON retail.inventory_movements (product_id);
CREATE INDEX ix_inventory_return_item ON retail.inventory_movements (return_item_id);
COMMIT;
```

## 28. Index Strategy and Physical ERD

PK e UNIQUE criam índices únicos automaticamente. PostgreSQL não cria automaticamente índices no lado referenciante de FK. O índice composto de return_items atende consultas por return_id; o índice parcial de baixa garante unicidade apenas para SALE. O índice de estoque por loja/produto suporta cálculo de saldo. Índices adicionais por data/status dependem de EXPLAIN (ANALYZE, BUFFERS) em dados sintéticos representativos; não há benchmark.

```mermaid
erDiagram
    stores ||--o{ sales : registers
    customers o|--o{ sales : places
    sales ||--o{ sale_items : contains
    products ||--o{ sale_items : identifies
    sales ||--o{ payments : receives
    sales ||--o{ returns : permits
    returns ||--|{ return_items : contains
    sale_items ||--o{ return_items : references
    payments ||--o{ refunds : reverses
    stores ||--o{ inventory_movements : records
    products ||--o{ inventory_movements : concerns
    sale_items o|--o| inventory_movements : deducts
    return_items o|--o{ inventory_movements : replenishes
    stores {
        uuid store_id PK
        text name
        text channel
        boolean is_active
    }
    products {
        uuid product_id PK
        text sku UK
        text name
        text category
        numeric current_price
        timestamptz updated_at
        boolean is_active
    }
    customers {
        uuid customer_id PK
        text customer_code UK
        boolean is_active
    }
    sales {
        uuid sale_id PK
        uuid store_id FK
        uuid customer_id FK
        text status
        timestamptz created_at
        timestamptz completed_at
        timestamptz canceled_at
        timestamptz updated_at
    }
    sale_items {
        uuid sale_item_id PK
        uuid sale_id FK
        uuid product_id FK
        integer quantity
        numeric unit_price
        numeric discount_amount
        numeric tax_amount
    }
    payments {
        uuid payment_id PK
        uuid sale_id FK
        numeric amount
        text method
        text status
        timestamptz created_at
        timestamptz approved_at
        timestamptz updated_at
    }
    returns {
        uuid return_id PK
        uuid sale_id FK
        timestamptz occurred_at
    }
    return_items {
        uuid return_item_id PK
        uuid return_id FK
        uuid sale_item_id FK
        integer quantity
        numeric net_amount
        numeric tax_amount
    }
    refunds {
        uuid refund_id PK
        uuid payment_id FK
        numeric amount
        text status
        timestamptz created_at
        timestamptz resolved_at
    }
    inventory_movements {
        uuid movement_id PK
        uuid store_id FK
        uuid product_id FK
        integer quantity_delta
        text type
        timestamptz occurred_at
        uuid sale_item_id FK
        uuid return_item_id FK
    }
```

Precisão monetária e nulabilidade estão nas seções 26–27, não no diagrama.

## 29. Transaction and Concurrency Protocol

DDL local não garante regras entre linhas, imutabilidade de PK, transições, limites acumulados ou integridade de origem. A implementação deverá restringir escrita a rotinas autorizadas (funções ou serviço com acesso controlado); revogar DML direto de usuários comuns. Não considerar o DDL isolado suficiente. Protocolo aprovado (PD-004): READ COMMITTED, uma transação por operação, locks de linha em ordem fixa (cadastros quando necessário, venda, itens, pagamentos, devoluções/itens), depois locks de estoque em ordem crescente de chave. Todos os escritores seguem a mesma ordem; reavaliar deadlocks e retry integral com IDs estáveis. Não realizar chamadas externas mantendo locks.

Para estoque, derivar chave bigint estável de cada par UUID loja/produto, por exemplo primeiros 64 bits de SHA-256 da concatenação dos dois UUIDs canônicos em bytes; converter para inteiro assinado. Ordenar e deduplicar chaves antes de adquirir pg_advisory_xact_lock. Colisões apenas serializam pares independentes; todos os escritores devem usar a mesma função e namespace. Adquirir locks em comandos separados antes de consultar saldo, para que READ COMMITTED veja commits anteriores. Não usar SELECT FOR UPDATE sobre agregação como substituto. Validar saldo após locks, inserir movimentos e confirmar na mesma transação. Não permitir saldo negativo também em ajustes na v1 (proposta conservadora).

| Operação | Protocolo obrigatório a implementar |
| --- | --- |
| Venda | Bloquear venda, validar PENDING, cliente digital, cadastros ativos e itens; agregar demanda por produto; bloquear pares; validar saldo; inserir uma baixa por item; atualizar status e timestamp; commit |
| Cancelamento | Bloquear venda; somente PENDING; preservar itens; sem baixa; impedir novas aprovações de pagamento após cancelamento; pagamentos já aprovados permanecem até estorno |
| Devolução | Bloquear venda e itens originais; verificar mesma venda, estado elegível e quantidades acumuladas; calcular alocação decimal cumulativa; gravar cabeçalho e itens; atualizar estado; commit |
| Reposição | Bloquear venda e item devolvido; verificar retorno físico, produto/loja e limite acumulado; bloquear par; inserir movimento positivo; commit |
| Pagamento | Bloquear venda e pagamento; validar transição e timestamps; não confundir aprovação com reconhecimento comercial |
| Estorno | Bloquear venda e pagamento; validar aprovação original e reserva de pendentes + efetivados; atualizar tentativa e status agregado atomicamente; FAILED libera reserva |
| Entrada/ajuste | Bloquear par; validar delta e saldo resultante; inserir movimento; commit |

Itens concluídos, devoluções aceitas e movimentos são imutáveis no fluxo normal; correções por operações compensatórias autorizadas. Reposição não é automática pela mera aceitação comercial. IDs de retry iguais devem corresponder ao mesmo payload; conflito divergente é erro, não sucesso silencioso. Garantir ausência de cabeçalhos de devolução vazios ao commit. Testar falha entre cada passo. Não foram implementadas rotinas ou triggers nesta versão.

## 30. CDC Readiness

Proposta de publication após criação das tabelas, por administrador autorizado, em retail_oltp. Não executar agora. Configuração WAL, slot, permissões, snapshot e envelope dependem dos ADRs e contrato CDC. PK imutável e replica identity DEFAULT em todas as tabelas; before pode conter somente chave em update/delete. Não usar FULL sem necessidade demonstrada.

```sql
CREATE PUBLICATION retail_cdc FOR TABLE
    retail.stores, retail.products, retail.customers, retail.sales,
    retail.sale_items, retail.payments, retail.returns, retail.return_items,
    retail.refunds, retail.inventory_movements;
```

Dez tópicos de dados previstos, sem contar tópicos internos. Exclusão física apenas em fixture isolada e controlada, respeitando FKs; não desativar constraints. Nenhuma garantia de ordenação global ou exactly-once. Validar tipos UUID, NUMERIC e TIMESTAMPTZ no envelope real.

## 31. Migration Strategy

| Ordem | Artefato futuro | Escopo |
| --- | --- | --- |
| 1 | 001_create_oltp.sql | Schema e dez tabelas em ordem de dependência |
| 2 | 002_oltp_indexes.sql | Índices não implícitos |
| 3 | 003_oltp_operations.sql | Rotinas, permissões e integridade transacional |
| 4 | 004_cdc_publication.sql | Publication explícita, após configuração WAL |

Arquivos ainda não criados. Separar o DDL de referência da seção 27 em migrations 001 e 002, cada uma com transação própria. Registrar versão/checksum e execução por mecanismo a definir; não reaplicar cegamente nem mascarar divergências com IF NOT EXISTS. Testar em banco descartável, sem remover volumes existentes. Rollback de alterações destrutivas exige backup e plano aprovado. Não expor credenciais.

## 32. Physical Validation Plan

| ID | Cenário | Evidência esperada |
| --- | --- | --- |
| PM-01 | Executar migrations em banco vazio | Dez tabelas e constraints catalogadas |
| PM-02 | PK, FK, UNIQUE, NOT NULL inválidos | Rejeição SQL |
| PM-03 | NaN, valores negativos, desconto acima do bruto | Rejeição |
| PM-04 | Estados/timestamps incompatíveis | Rejeição |
| PM-05 | Duas baixas por item | Violação de índice único |
| PM-06 | Concorrência de vendas e ajustes | Saldo não negativo |
| PM-07 | Concorrência de devoluções | Quantidade e valores dentro dos limites |
| PM-08 | Concorrência de estornos | Reservas e efetivações dentro do pagamento |
| PM-09 | Falha intermediária em venda/devolução | Rollback integral |
| PM-10 | Retry com ID estável e payload divergente | Sem duplicação; divergência rejeitada |
| PM-11 | Movimento com origem incorreta | Rejeição pela rotina |
| PM-12 | DML direto por usuário não autorizado | Permissão negada |
| PM-13 | Publication e identidade de réplica | Dez tabelas elegíveis; chave disponível |
| PM-14 | Consulta de saldo e joins | Plano inspecionado, sem meta inventada |
| PM-15 | Reconciliação de devolução integral e estornos | Sem resíduo monetário nem dupla dedução |

Todos planejados; nenhum executado. Complementam CM, LM e T01–13.

## 33. Academic Application and Physical Review Gate

Reconsultados nesta atividade: Documento Mestre v1.0, páginas 3–4, seções 6–9; Claver (2024), Módulo 1, páginas 22–23, seções 3.1–3.2; requirements.md v0.2.0, seção 14; data-model.md v0.2.0, seções 17–24. A distinção OLTP/OLAP fundamenta a separação de responsabilidades. DDL, índices, locks e precisão decimal são aplicação complementar de conhecimentos PostgreSQL, não conteúdo atribuído à apostila.

Exercício: explicar por que CHECK não garante saldo agregado; simular duas vendas concorrentes e três devoluções de R$ 100,00; identificar as FKs indexadas e a função do índice parcial. PD-001–008 aprovadas em 24/11/2026, sem ressalvas; baseline alinhada às dez tabelas. Validar sintaxe SQL no PostgreSQL e diagramas Mermaid antes de declarar implementação. CDC Contract aprovado; próxima etapa após commit: setup. Nenhum container, migration ou teste executado nesta atividade.

## Baseline consolidation — 2026-11-24

Versão documental 0.4.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
