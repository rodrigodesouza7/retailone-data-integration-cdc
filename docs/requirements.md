# Requirements Specification — Retail Data Integration & CDC Platform

## 1. Document Control

| Informação          | Descrição                              |
| :------------------ | :------------------------------------- |
| Projeto             | Retail Data Integration & CDC Platform |
| Empresa fictícia    | RetailOne                              |
| Versão do documento | 0.3.0                                  |
| Referência          | Documento Mestre v1.0                  |
| Status              | Approved Baseline — Pending Implementation            |
| Data de aprovação   | 2026-11-24                             |

## 2. Purpose

Este documento especifica os requisitos funcionais, não funcionais e as regras de negócio da plataforma de integração de dados da RetailOne. Os requisitos serão utilizados como referência para modelagem, implementação, testes e validação da solução.

## 3. Business Domains

| Domínio                  | Entidade operacional |
| :----------------------- | :------------------- |
| Lojas e canais de venda  | stores               |
| Produtos                 | products             |
| Clientes fictícios       | customers            |
| Vendas                   | sales                |
| Itens de venda           | sale_items           |
| Pagamentos               | payments             |
| Devoluções | returns |
| Itens devolvidos | return_items |
| Estornos | refunds |
| Movimentações de estoque | inventory_movements  |

## 4. Use Cases

| ID   | Caso de uso                     | Resultado esperado                             |
| :--- | :------------------------------ | :--------------------------------------------- |
| UC01 | Registrar venda                 | Venda e itens íntegros                         |
| UC02 | Confirmar ou estornar pagamento | Estado financeiro consistente                  |
| UC03 | Cancelar venda                  | Impacto correto nas métricas                   |
| UC04 | Alterar produto                 | Captura e histórico dos atributos selecionados |
| UC05 | Movimentar estoque              | Entradas, saídas e ajustes rastreáveis         |
| UC06 | Reexecutar consumidor           | Ausência de duplicação indevida                |
| UC07 | Falhar e recuperar              | Retomada e reconciliação                       |
| UC08 | Excluir registro                | Propagação conforme política de exclusão       |

## 5. Functional Requirements

| ID     | Requisito                                                |
| :----- | :------------------------------------------------------- |
| FR-001 | Gerar dados sintéticos com seed determinística.          |
| FR-002 | Persistir operações em PostgreSQL OLTP.                  |
| FR-003 | Registrar lojas físicas e canais digitais.               |
| FR-004 | Gerenciar produtos e alterações de preços.               |
| FR-005 | Registrar clientes exclusivamente fictícios.             |
| FR-006 | Registrar vendas e seus respectivos itens.               |
| FR-007 | Registrar múltiplas tentativas e operações de pagamento. |
| FR-008 | Registrar cancelamentos e alterações de status.          |
| FR-009 | Registrar entradas, saídas e ajustes de estoque.         |
| FR-010 | Derivar o saldo de estoque das movimentações.            |
| FR-011 | Executar snapshot inicial dos dados operacionais.        |
| FR-012 | Capturar INSERT, UPDATE e DELETE por CDC baseado em WAL. |
| FR-013 | Transportar eventos CDC utilizando Apache Kafka.         |
| FR-014 | Consumir eventos utilizando Python.                      |
| FR-015 | Persistir eventos brutos e metadados na camada Bronze.   |
| FR-016 | Identificar reentregas e evitar efeitos duplicados.      |
| FR-017 | Coordenar persistência e confirmação de offsets.         |
| FR-018 | Recuperar o processamento após falhas.                   |
| FR-019 | Permitir reprocessamento controlado de eventos.          |
| FR-020 | Construir estados correntes na camada Silver.            |
| FR-021 | Preservar histórico dos atributos selecionados.          |
| FR-022 | Aplicar exclusões conforme a política definida.          |
| FR-023 | Construir fatos, dimensões e marts na camada Gold.       |
| FR-024 | Executar transformações utilizando SQL e dbt.            |
| FR-025 | Reconciliar dados operacionais e analíticos.             |
| FR-026 | Disponibilizar indicadores de negócio.                   |
| FR-027 | Registrar logs e métricas operacionais do pipeline.      |
| FR-028 | Tratar eventos incompatíveis sem descarte silencioso.    |

## 6. Non-Functional Requirements

| ID      | Categoria           | Requisito                                                   |
| :------ | :------------------ | :---------------------------------------------------------- |
| NFR-001 | Data Integrity      | Garantir integridade referencial e validação de domínios.   |
| NFR-002 | Idempotency         | Reentregas não devem produzir efeitos duplicados indevidos. |
| NFR-003 | Reliability         | Recuperar o processamento após interrupções.                |
| NFR-004 | Traceability        | Identificar origem, operação e posição dos eventos.         |
| NFR-005 | Data Quality        | Validar unicidade, consistência e reconciliação.            |
| NFR-006 | Security            | Não versionar credenciais ou segredos.                      |
| NFR-007 | Privacy             | Utilizar exclusivamente dados sintéticos.                   |
| NFR-008 | Reproducibility     | Fixar versões e documentar a instalação.                    |
| NFR-009 | Portability         | Validar compatibilidade com ARM64.                          |
| NFR-010 | Maintainability     | Organizar componentes com responsabilidades definidas.      |
| NFR-011 | Testability         | Implementar testes automatizados.                           |
| NFR-012 | Observability       | Disponibilizar logs e métricas operacionais.                |
| NFR-013 | Resource Efficiency | Respeitar os limites computacionais do ambiente local.      |
| NFR-014 | Latency             | Medir a latência ponta a ponta utilizando p50 e p95.        |
| NFR-015 | Version Control     | Versionar código, migrations e documentação.                |
| NFR-016 | Schema Evolution    | Tratar mudanças de schema de maneira controlada.            |

## 7. Business Rules

As decisões comerciais, financeiras e operacionais foram aprovadas em 24 de novembro de 2026. As regras desta seção devem ser interpretadas em conjunto com as decisões de negócio formalizadas na seção 14. Os detalhes de implementação, constraints e mecanismos de validação serão definidos durante a modelagem lógica e física.

### 7.1. Stores

- BR-001: Cada loja deve possuir um identificador único.
- BR-002: Cada loja deve possuir um canal de venda válido.
- BR-003: Cada venda deve estar associada a uma loja.

### 7.2. Products

- BR-004: Cada produto deve possuir um identificador único.
- BR-005: Cada SKU deve ser único.
- BR-006: O preço corrente não pode ser negativo.
- BR-007: Alterações de preço não devem modificar os valores históricos dos itens vendidos.

### 7.3. Customers

- BR-008: Cada cliente deve possuir um identificador único.
- BR-009: O código do cliente deve ser único.
- BR-010: Todos os clientes devem ser fictícios.
- BR-011: A identificação do cliente é obrigatória no canal digital e opcional nas lojas físicas.

### 7.4. Sales

- BR-012: Cada venda deve possuir um identificador único.
- BR-013: Uma venda concluída deve possuir pelo menos um item.
- BR-014: O status comercial deve possuir um domínio válido.
- BR-015: Alterações de status devem respeitar transições válidas.
- BR-016: O cancelamento deve preservar a rastreabilidade da operação original.

### 7.5. Sale Items

- BR-017: Cada item deve estar associado a uma venda.
- BR-018: Cada item deve estar associado a um produto.
- BR-019: A quantidade comercializada deve ser positiva.
- BR-020: O preço unitário praticado deve ser preservado.
- BR-021: O valor bruto do item corresponde à quantidade multiplicada pelo preço unitário.
- BR-022: Descontos devem ser aplicados por item. Impostos devem ser registrados separadamente.

### 7.6. Payments

- BR-023: Cada pagamento deve estar associado a uma venda.
- BR-024: Uma venda pode possuir múltiplas tentativas ou operações de pagamento.
- BR-025: O estado financeiro deve ser independente do estado comercial.
- BR-026: Tentativas rejeitadas não devem ser contabilizadas como valores efetivamente recebidos.
- BR-027: Estornos devem preservar o histórico financeiro.
- BR-028: Pagamentos parciais devem seguir regras de conciliação financeira.

### 7.7. Inventory Movements

- BR-029: Cada movimentação deve estar associada a uma loja e a um produto.
- BR-030: Entradas devem possuir quantidade positiva.
- BR-031: Saídas devem possuir quantidade negativa.
- BR-032: Ajustes devem possuir quantidade diferente de zero.
- BR-033: O saldo deve ser derivado da soma das movimentações.
- BR-034: Reposições e reversões devem ser registradas como movimentações compensatórias.
- BR-035: O saldo negativo de estoque não é permitido nas operações comerciais normais.

### 7.8. Financial Metrics

- BR-036: Receita e recebimentos financeiros devem ser tratados como conceitos distintos.
- BR-037: A receita líquida deve considerar descontos, cancelamentos e devoluções conforme política aprovada.
- BR-038: Estornos não devem produzir dupla dedução de receita quando já refletidos em cancelamentos ou devoluções.
- BR-039: Valores monetários devem utilizar precisão decimal.
- BR-040: A moeda utilizada é BRL. Os valores monetários finais devem utilizar NUMERIC(14,2), com arredondamento comercial para duas casas decimais.

### 7.9. Temporal and Historical Data

- BR-041: Timestamps devem representar instantes em UTC.
- BR-042: O preço praticado na venda deve ser preservado.
- BR-043: Alterações históricas relevantes devem ser rastreáveis.
- BR-044: Exclusões devem seguir uma política documentada.
- BR-045: SCD Type 2 deve ser reservado aos atributos dimensionais selecionados para historização.

## 8. Data Contracts

Os contratos detalhados serão definidos em:

- docs/data-model.md
- docs/cdc-contract.md

O contrato lógico CDC deverá contemplar:

- Source table.
- Record key.
- Operation type: c, u, d, r.
- Before state, when available.
- After state, when available.
- Source position and LSN.
- Source timestamp.
- Event identity.
- Kafka topic.
- Kafka partition.
- Kafka offset.
- Ingestion timestamp.

A representação física será baseada no envelope real da versão selecionada do Debezium.

## 9. Analytical Requirements

### 9.1. Bronze

- Persistir eventos brutos.
- Preservar metadados técnicos.
- Controlar unicidade de registros ingeridos.
- Permitir auditoria e reprocessamento.

### 9.2. Silver

- Normalizar os dados.
- Construir estados correntes.
- Aplicar exclusões conforme política definida.
- Preservar histórico quando requerido.
- Tratar eventos atrasados e reentregas.

### 9.3. Gold

Fatos planejados:

- Sales.
- Sale items.
- Payments.
- Inventory movements.

Dimensões planejadas:

- Product.
- Store.
- Date.

Data marts planejados:

- Revenue.
- Sales cancellations.
- Payment refunds.
- Inventory balances.

## 10. Key Performance Indicators

| ID      | Indicador                           |
| :------ | :---------------------------------- |
| KPI-001 | Receita líquida                     |
| KPI-002 | Vendas por status                   |
| KPI-003 | Taxa de cancelamento                |
| KPI-004 | Valores estornados                  |
| KPI-005 | Saldo de estoque                    |
| KPI-006 | Divergências entre origem e destino |
| KPI-007 | Latência de CDC                     |
| KPI-008 | Duplicatas rejeitadas               |
| KPI-009 | Falhas de processamento             |
| KPI-010 | Reprocessamentos                    |

Cada indicador deverá possuir:

- Definição de negócio.
- Fórmula.
- Fonte de dados.
- Granularidade.
- Filtros e critérios de elegibilidade.
- Timezone.
- Tratamento de valores ausentes.
- Critério de reconciliação.

## 11. Acceptance Criteria

| ID     | Critério                                                                   |
| :----- | :------------------------------------------------------------------------- |
| AC-001 | Zero divergências em cenários determinísticos após convergência.           |
| AC-002 | Reentrega sem duplicação indevida de efeitos.                              |
| AC-003 | Recuperação após falhas sem perda demonstrada.                             |
| AC-004 | Eventos rastreáveis até sua origem.                                        |
| AC-005 | Integridade e qualidade dos dados verificadas.                             |
| AC-006 | Latência p50/p95 medida, com referência exploratória de até cinco minutos. |
| AC-007 | Ausência de credenciais versionadas.                                       |
| AC-008 | Ambiente reproduzível e dados determinísticos.                             |
| AC-009 | Testes obrigatórios executados com evidências.                             |
| AC-010 | Documentação técnica consistente com a implementação.                      |

Esses critérios representam metas de aceitação, não resultados já comprovados.

## 12. Requirements Traceability

| Caso de uso | Requisitos relacionados | Testes planejados |
| :---------- | :---------------------- | :---------------- |
| UC01        | FR-006, FR-012, FR-023  | T02, T11, T12     |
| UC02        | FR-007, FR-025          | T03, T11          |
| UC03        | FR-008, FR-025          | T03, T11          |
| UC04        | FR-004, FR-021          | T03, T10          |
| UC05        | FR-009, FR-010          | T11, T12          |
| UC06        | FR-016, FR-019          | T05, T06, T08     |
| UC07        | FR-017, FR-018          | T07, T08, T09     |
| UC08        | FR-012, FR-022          | T04               |

A matriz será complementada em docs/test-plan.md.

## 13. Mandatory Test Scenarios

| ID  | Cenário                                       |
| :-- | :-------------------------------------------- |
| T01 | Carga inicial e reconciliação                 |
| T02 | Propagação de novas vendas e itens            |
| T03 | Atualização de status                         |
| T04 | Delete físico e tombstone                     |
| T05 | Reentrega sem duplicação                      |
| T06 | Eventos atrasados ou fora de ordem            |
| T07 | Parada e reinício do consumidor               |
| T08 | Falha entre persistência e commit de offset   |
| T09 | Reinício do conector                          |
| T10 | Evolução de schema                            |
| T11 | Reconciliação de vendas, pagamentos e estoque |
| T12 | Integridade, constraints e migrations         |
| T13 | Proteção de segredos e configuração segura    |

## 14. Approved Business Decisions

### 14.1. Decision Control

| Informação        | Descrição                              |
| :---------------- | :------------------------------------- |
| Status            | Approved                               |
| Data de aprovação | 2026-11-24                             |
| Ressalvas         | Nenhuma                                |
| Abrangência       | BD-001 a BD-020 e estados operacionais |

### 14.2. Commercial and Financial Decisions

| ID     | Decisão                 | Regra aprovada                                                              |
| :----- | :---------------------- | :-------------------------------------------------------------------------- |
| BD-001 | Currency                | Real brasileiro (BRL).                                                      |
| BD-002 | Monetary Precision      | NUMERIC(14,2) para valores monetários finais.                               |
| BD-003 | Rounding                | Arredondamento comercial para duas casas decimais.                          |
| BD-004 | Revenue Recognition     | Reconhecimento de vendas concluídas, independentemente do recebimento.      |
| BD-005 | Discounts               | Descontos por item, preservando o preço original.                           |
| BD-006 | Taxes                   | Impostos registrados separadamente, com tratamento tributário simplificado. |
| BD-007 | Partial Payments        | Pagamentos parciais permitidos.                                             |
| BD-008 | Multiple Payments       | Múltiplos pagamentos e métodos permitidos.                                  |
| BD-009 | Refunds                 | Estornos totais e parciais vinculados ao pagamento original.                |
| BD-010 | Cancellations           | Preservação da venda original e de seu histórico.                           |
| BD-011 | Returns                 | Devoluções totais e parciais com rastreabilidade.                           |
| BD-012 | Customer Identification | Obrigatória no canal digital e opcional nas lojas físicas.                  |

### 14.3. Operational Decisions

| ID     | Decisão                 | Regra aprovada                                              |
| :----- | :---------------------- | :---------------------------------------------------------- |
| BD-013 | Inventory Balance       | Saldo derivado das movimentações.                           |
| BD-014 | Negative Inventory      | Não permitido em operações comerciais normais.              |
| BD-015 | Inventory Deduction     | Baixa na conclusão da venda, dentro de uma transação.       |
| BD-016 | Inventory Replenishment | Movimentação compensatória após retorno efetivo do produto. |
| BD-017 | Historical Price        | Preço praticado preservado em sale_items.                   |
| BD-018 | Timezone                | UTC no armazenamento e processamento.                       |
| BD-019 | Logical Deletion        | Exclusão lógica preferencial nas operações comerciais.      |
| BD-020 | Physical Deletion       | Permitida em cenários controlados de validação CDC.         |

### 14.4. Sales State Machine

| Status             | Descrição                             |
| :----------------- | :------------------------------------ |
| PENDING            | Venda iniciada e ainda não concluída. |
| COMPLETED          | Venda comercialmente concluída.       |
| CANCELED           | Venda cancelada antes da conclusão.   |
| PARTIALLY_RETURNED | Venda parcialmente devolvida.         |
| RETURNED           | Venda integralmente devolvida.        |

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> COMPLETED
    PENDING --> CANCELED
    COMPLETED --> PARTIALLY_RETURNED
    COMPLETED --> RETURNED
    PARTIALLY_RETURNED --> RETURNED
    CANCELED --> [*]
    RETURNED --> [*]
```

Devoluções parciais adicionais podem ocorrer enquanto existirem quantidades elegíveis para devolução. O estado PARTIALLY_RETURNED permanece válido até que a devolução integral seja atingida.

### 14.5. Payment State Machine

| Status             | Descrição                           |
| :----------------- | :---------------------------------- |
| PENDING            | Pagamento aguardando processamento. |
| APPROVED           | Pagamento aprovado.                 |
| FAILED             | Tentativa de pagamento rejeitada.   |
| PARTIALLY_REFUNDED | Pagamento parcialmente estornado.   |
| REFUNDED           | Pagamento integralmente estornado.  |

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> APPROVED
    PENDING --> FAILED
    APPROVED --> PARTIALLY_REFUNDED
    APPROVED --> REFUNDED
    PARTIALLY_REFUNDED --> REFUNDED
    FAILED --> [*]
    REFUNDED --> [*]
```

Estornos parciais adicionais podem ocorrer enquanto existir saldo elegível para estorno. Uma tentativa rejeitada não deve ser contabilizada como recebimento financeiro. Novas tentativas devem possuir identidade própria.

### 14.6. Financial Consistency

Receita comercial e recebimentos financeiros são conceitos independentes.

A receita comercial exclui imposto separado e considera descontos, cancelamentos e devoluções. A cobrança inclui o imposto conforme PD-006.

Os recebimentos líquidos devem considerar pagamentos aprovados e estornos efetivamente realizados.

Um estorno financeiro não deve produzir dupla dedução da receita quando a devolução correspondente já tiver sido contabilizada.

### 14.7. Technical Decisions and Remaining Gates

DM-001, LD-001–006, PD-001–008 e CD-001–008 aprovadas em 24/11/2026. Devoluções em returns/return_items; estornos em refunds vinculados ao pagamento. Tipos, constraints, concorrência, alocação cumulativa, snapshot, replay e deletes seguem data-model.md e cdc-contract.md. Imposto separado, adicional ao líquido comercial na cobrança (PD-006); receita comercial exclui esse imposto. Estorno não reduz receita pela segunda vez.

Permanecem para implementação: homologação da identidade semântica e envelope CDC, versões e recursos, grãos Gold definitivos, atributos SCD2 e fórmulas/elegibilidade de KPIs. Nenhuma validação funcional foi executada.

## 15. Approval and Change Control

As decisões BD-001 a BD-020 e os estados comerciais e financeiros foram aprovados em 24 de novembro de 2026, sem ressalvas. A aprovação não equivale à validação técnica da implementação. Os requisitos e as decisões técnicas pendentes deverão ser revisados nos gates de implementação correspondentes.

Decisões arquiteturais relevantes serão registradas em Architecture Decision Records.

Alterações deverão preservar a rastreabilidade entre requisitos, código, testes e evidências.

## 16. References

- Documento Mestre de Planejamento Técnico v1.0.
- Project Charter: docs/project-charter.md.
- Architecture: docs/architecture.md.
- Data Model: docs/data-model.md.
- CDC Contract: docs/cdc-contract.md.
- Test Plan: docs/test-plan.md (planejado).

## Baseline consolidation — 2026-11-24

Versão documental 0.3.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
