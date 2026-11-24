# ADR-003 — Debezium and Apache Kafka for Change Data Capture

## 1. Document Control

| Informação       | Descrição                              |
| ---------------- | -------------------------------------- |
| Identificador    | ADR-003                                |
| Projeto          | Retail Data Integration & CDC Platform |
| Empresa fictícia | RetailOne                              |
| Versão           | 0.2.0                                  |
| Data             | 2026-11-24                             |
| Categoria        | Data Integration and Streaming         |
| Status           | Approved — Pending Implementation              |
| Implementação    | Not Started                            |

## 2. Context

A RetailOne precisa propagar alterações operacionais para o ambiente analítico sem depender de consultas periódicas sobre todas as tabelas da origem. A solução deve capturar inserções, atualizações e exclusões, preservar evidências, recuperar falhas e reconciliar indicadores após convergência.

O Documento Mestre v1.0 estabelece CDC baseado em WAL, Debezium, Kafka KRaft e consumidor Python. Os ADRs 001 e 002 propõem Docker Compose e instâncias PostgreSQL independentes. Este documento detalha a decisão de integração, sem alterar BD-001 a BD-020.

## 3. Decision Drivers

- Captura de alterações confirmadas, incluindo exclusões físicas controladas.
- Snapshot inicial e continuidade da captura.
- Desacoplamento entre origem e processamento analítico.
- Retenção, rastreabilidade, reentrega e replay controlado.
- Integridade dos estados analíticos e recuperação verificável.
- Compatibilidade ARM64 e consumo proporcional aos recursos locais.

## 4. Alternatives Considered

| Alternativa                      | Benefícios                                                    | Limitações                                                                                       |
| -------------------------------- | ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Polling SQL                      | Implementação inicial simples                                 | Exclusões e alterações intermediárias exigem mecanismos adicionais; carga de consultas na origem |
| Triggers com tabela de auditoria | Captura explícita de mudanças                                 | Escritas adicionais, manutenção de triggers e mecanismo próprio de transporte                    |
| Debezium e Kafka                 | Logical decoding, snapshot, transporte desacoplado e retenção | Maior complexidade operacional, gerenciamento de WAL, offsets e recursos                         |

A terceira alternativa é recomendada para o objetivo educacional e técnico da v1.0. Não se presume que seja a solução mais econômica para todo projeto de integração.

## 5. Decision

Utilizar Debezium PostgreSQL Connector em Kafka Connect, com logical decoding do PostgreSQL OLTP e Apache Kafka em modo KRaft. O consumidor Python persistirá os registros na Bronze antes de confirmar os offsets de consumo. SQL e dbt produzirão Silver e Gold em etapas posteriores.

A topologia inicial proposta é um broker Kafka local com papéis de broker e controller combinados e um worker Kafka Connect. Não há alta disponibilidade nem tolerância à perda do host. Versões, imagens, configurações e compatibilidade serão verificadas antes da implantação.

## 6. Logical Architecture

```mermaid
flowchart TD
    G[Python Data Generator] --> O[(PostgreSQL OLTP)]
    O -->|Logical WAL and snapshot| D[Debezium in Kafka Connect]
    D --> K[Apache Kafka KRaft]
    K --> C[Python Consumer]
    C --> B[(Analytics Bronze)]
    B -->|SQL and dbt| S[(Silver)]
    S -->|SQL and dbt| M[(Gold)]
```

| Componente           | Responsabilidade                                  |
| -------------------- | ------------------------------------------------- |
| PostgreSQL OLTP      | Fonte de verdade e transações                     |
| Debezium             | Snapshot e captura lógica de alterações           |
| Kafka Connect        | Runtime do conector e gerenciamento de estado     |
| Kafka                | Transporte, particionamento e retenção            |
| Python Consumer      | Validação, ingestão durável e controle de offsets |
| PostgreSQL Analytics | Persistência e processamento analítico            |
| dbt                  | Transformações e testes de dados                  |

## 7. Source Configuration

Configurar `wal_level=logical`, capacidade de slots e WAL senders conforme a versão escolhida. Propor o plugin de logical decoding `pgoutput`, publication restrita às tabelas elegíveis e replication slot dedicado. A criação da publication será administrada explicitamente; permissões de snapshot, replicação e acesso serão verificadas.

| Entidade prevista     | Captura               |
| --------------------- | --------------------- |
| `stores`              | Snapshot e alterações |
| `products`            | Snapshot e alterações |
| `customers`           | Snapshot e alterações |
| `sales`               | Snapshot e alterações |
| `sale_items`          | Snapshot e alterações |
| `payments`            | Snapshot e alterações |
| `returns` | Snapshot e alterações |
| `return_items` | Snapshot e alterações |
| `refunds` | Snapshot e alterações |
| `inventory_movements` | Snapshot e alterações |

A lista das dez tabelas segue DM-001 e PD-007. Publication retail_cdc, schema retail, slot proposto retailone_cdc e plugin pgoutput.

PD-007 estabelece REPLICA IDENTITY DEFAULT nas dez tabelas. A chave primária é a referência inicial; `REPLICA IDENTITY FULL` não será aplicada indiscriminadamente, pois aumenta a quantidade de informação registrada no WAL. O consumidor não pressuporá que `before` contenha todos os atributos.

## 8. Snapshot and Streaming

O snapshot inicial deverá produzir uma representação consistente das tabelas elegíveis e permitir continuidade pelo WAL conforme o mecanismo do conector. Registros de snapshot representam estado existente, não novas transações comerciais.

| Operação lógica | Significado                                                   |
| --------------- | ------------------------------------------------------------- |
| `r`             | Leitura de snapshot                                           |
| `c`             | Inserção                                                      |
| `u`             | Atualização                                                   |
| `d`             | Exclusão                                                      |
| Tombstone       | Registro Kafka com valor nulo; distinto do evento de exclusão |

O modo de snapshot e o comportamento em reinicialização serão definidos para a versão selecionada. A recuperação não deverá iniciar novo snapshot silenciosamente quando houver perda de posição ou WAL indisponível. Backfill e resnapshot exigirão procedimento controlado e reconciliação.

## 9. Kafka Topology and Retention

Propor um tópico de dados por tabela, com prefixo de origem estável e chave baseada na identidade do registro. CD-002 define retailone.retail.<table>; homologar configuração real. Tópicos internos do Kafka Connect deverão ser distintos dos tópicos de negócio e configurados para a topologia local.

CD-002 aprova uma partição por tópico de dados e fator de replicação 1, compatíveis com um broker local. Essa escolha simplifica os testes e não representa configuração de produção. A ordenação é por partição; não existe garantia global entre tabelas ou tópicos.

Os tópicos de dados deverão preservar eventos durante a janela de replay planejada, sem depender exclusivamente de compactação por chave. A política de retenção por tempo e tamanho será dimensionada após medição. Tópicos internos seguirão os requisitos de compactação e configuração do Kafka Connect.

Os listeners internos e externos deverão permitir acesso do Connect pela rede Docker e do consumidor Python pelo host. Portas publicadas serão limitadas ao loopback quando necessárias.

## 10. Event Contract and Ordering

| Elemento lógico          | Finalidade                                         |
| ------------------------ | -------------------------------------------------- |
| Source table and key     | Identificar origem e registro                      |
| Operation                | Distinguir `c`, `u`, `d`, `r` e tombstone          |
| Before and after         | Estados disponíveis no envelope                    |
| Source position          | Posição de origem, incluindo LSN quando disponível |
| Source timestamp         | Referência temporal da alteração                   |
| Topic, partition, offset | Identificar registro transportado                  |
| Ingestion timestamp      | Auditoria e latência                               |
| Event identity           | Deduplicação semântica conforme contrato           |

O contrato lógico aprovado consta em `docs/cdc-contract.md`; homologar formato físico com amostras reais. CD-001 estabelece preservar o envelope JSON original com schemas habilitados, sem transformações destrutivas na origem. Precisão decimal, timestamps, chaves, metadados e evolução de schema serão validados.

LSN ou timestamp isolados não serão considerados identificadores universalmente únicos. A comparação de posições deverá respeitar a origem e a época do fluxo. Eventos atrasados e snapshots não poderão regredir indevidamente o estado corrente. Não presumir atomicidade analítica entre tópicos de uma mesma transação operacional.

## 11. Delivery Semantics and Idempotency

Adotar at-least-once com efeitos idempotentes. Desabilitar confirmação automática de offsets do consumidor e controlar o avanço por partição. Confirmar somente o próximo offset após persistência durável de todos os registros anteriores consumidos naquela partição, sem avançar sobre registros pendentes.

```mermaid
sequenceDiagram
    participant K as Kafka
    participant C as Python Consumer
    participant B as Analytics Bronze
    K-->>C: Deliver record
    C->>B: Persist raw record and metadata
    B-->>C: Commit confirmed
    C->>K: Commit next offset
    Note over C,B: Failure before offset commit permits redelivery
```

A identidade técnica da entrega deve considerar a identidade do fluxo e tópico, partição e offset. Recriação de tópico ou republicação pode exigir outra identidade. Deduplicação semântica será definida separadamente no contrato CDC; a unicidade de Bronze não garante sozinha a idempotência dos fatos e históricos.

| Cenário                      | Comportamento planejado                                                    |
| ---------------------------- | -------------------------------------------------------------------------- |
| Falha antes do commit Bronze | Não confirmar offset; tentar novamente                                     |
| Falha após commit Bronze     | Reentrega sem duplicar a persistência lógica                               |
| Evento incompatível          | Preservar evidência e interromper avanço afetado até tratamento controlado |
| Evento atrasado              | Preservar bruto; impedir regressão analítica                               |
| Rebalanceamento              | Não confirmar trabalho não persistido; retomar conforme offsets válidos    |

Não há garantia de exactly-once ponta a ponta. A transação PostgreSQL e o commit Kafka não formam uma transação distribuída.

## 12. Recovery and Replay

Distinguir a posição do replication slot no PostgreSQL, os offsets de origem gerenciados pelo Connect e os offsets do grupo consumidor Kafka. São estados diferentes, que devem ser preservados e reconciliados.

Reiniciar conector e consumidor com seus estados persistidos. Em caso de indisponibilidade do destino, não avançar offsets sem persistência. Se a retenção Kafka ou o WAL não permitirem continuidade, detectar a lacuna e executar recuperação documentada. Não redefinir offsets automaticamente para ocultar perda.

Replay será executado em procedimento controlado, com identidade de execução, intervalo de eventos e reconciliação. A reconstrução de Silver e Gold deverá produzir resultados equivalentes para as mesmas entradas e regras. Não remover slots, tópicos ou volumes sem procedimento aprovado.

## 13. Security and Resource Management

Utilizar credenciais distintas para replicação, ingestão e administração. Restringir publication, permissões e endpoints; não expor segredos em configurações versionadas ou logs. Utilizar dados sintéticos e preservar volumes de outros projetos.

A VM Docker observada dispõe de aproximadamente 3,83 GiB de RAM. Implantar Kafka e Connect após os bancos, medir memória JVM, CPU, armazenamento e estabilidade. Python e dbt executarão inicialmente no host, conforme ADR-001. Limites e versões serão definidos após smoke tests ARM64; não utilizar tags `latest` na configuração final.

## 14. Observability and Reconciliation

| Indicador                    | Finalidade                                     |
| ---------------------------- | ---------------------------------------------- |
| Estado do connector e tasks  | Detectar falhas de captura                     |
| WAL retido e posição do slot | Detectar atraso e risco de crescimento         |
| Consumer lag por partição    | Medir atraso no consumo                        |
| Latência de ingestão p50/p95 | Medir atraso temporal com definição explícita  |
| Duplicatas e falhas          | Avaliar comportamento do consumidor            |
| Contagens, chaves e valores  | Reconciliar origem e destino após convergência |

Consumer lag em offsets não equivale à latência temporal. A meta exploratória de até cinco minutos será avaliada com corte e método definidos; não representa SLA comprovado. A reconciliação deverá considerar também a execução das transformações analíticas.

## 15. Consequences and Risks

| Consequência ou risco           | Mitigação planejada                                              |
| ------------------------------- | ---------------------------------------------------------------- |
| Desacoplamento e replay         | Retenção dimensionada e procedimentos documentados               |
| Complexidade adicional          | Implantação incremental e runbook                                |
| WAL retido por slot atrasado    | Monitoramento e recuperação controlada                           |
| Duplicatas ou eventos atrasados | Idempotência e ordenação conforme contrato                       |
| Perda de broker ou host         | Documentar ausência de alta disponibilidade e testar recuperação |
| Evolução incompatível de schema | Validação de envelope e falha controlada                         |
| Pressão de memória e disco      | Medições, limites e retenção ajustada                            |

## 16. Validation Criteria

| ID     | Critério planejado                              | Status  |
| ------ | ----------------------------------------------- | ------- |
| CDC-01 | Validar imagens ARM64 e saúde dos serviços      | Pending |
| CDC-02 | Confirmar publication, slot e logical decoding  | Pending |
| CDC-03 | Reconciliar snapshot inicial                    | Pending |
| CDC-04 | Propagar INSERT e UPDATE confirmados            | Pending |
| CDC-05 | Validar DELETE e tombstone separadamente        | Pending |
| CDC-06 | Testar reentrega e deduplicação                 | Pending |
| CDC-07 | Impedir regressão por evento atrasado           | Pending |
| CDC-08 | Recuperar consumidor após interrupção           | Pending |
| CDC-09 | Testar falha entre commit Bronze e commit Kafka | Pending |
| CDC-10 | Reiniciar conector e verificar continuidade     | Pending |
| CDC-11 | Testar evolução compatível e incompatível       | Pending |
| CDC-12 | Reconciliar origem e destino após convergência  | Pending |
| CDC-13 | Medir recursos, lag e retenção                  | Pending |
| CDC-14 | Verificar credenciais e exposição de portas     | Pending |

Critérios complementares aos testes T01–T13 do Documento Mestre. Nenhum foi executado nesta atividade.

## 17. Academic Foundations and Applied Learning

A apostila Processamento de Fluxos Contínuos de Dados, José Carlos Barbosa (2024), Módulo 4, páginas 22–26, apresenta geração de dados com Faker e Python, persistência PostgreSQL e integração com Kafka Connect. O exercício da apostila utiliza Strimzi e Kubernetes; a RetailOne adapta o fundamento de integração para Docker Compose, sem reproduzir aquela infraestrutura ou suas versões.

Exercício planejado: carregar dados sintéticos, iniciar o conector, inspecionar snapshot e eventos de alteração, interromper o consumidor, gerar novas alterações, retomar e reconciliar. Registrar chaves, operações, posições e offsets sem expor credenciais. Exercício ainda não executado.

## 18. Traceability and Related Decisions

| Referência             | Relação                                             |
| ---------------------- | --------------------------------------------------- |
| FR-011 a FR-019        | Snapshot, CDC, transporte, ingestão e recuperação   |
| FR-020 a FR-022        | Estado corrente, histórico e exclusões              |
| FR-025, FR-027, FR-028 | Reconciliação, observabilidade e incompatibilidades |
| UC06, UC07, UC08       | Reexecução, recuperação e exclusão                  |
| T01 a T10              | Snapshot, mutações, falhas e evolução               |
| T11 a T13              | Reconciliação, integridade e segurança              |
| ADR-001                | Docker Compose                                      |
| ADR-002                | Isolamento PostgreSQL                               |

## 19. References and Change Control

- Documento Mestre de Planejamento Técnico v1.0, seções 4, 5, 7, 8, 11 e 17.
- `docs/requirements.md`, v0.3.0.
- `docs/architecture.md`, v0.1.0, seções 7–9.
- `docs/decisions/adr-001-docker-compose.md`.
- `docs/decisions/adr-002-postgresql-isolation.md`, v0.1.0.
- José Carlos Barbosa. Processamento de Fluxos Contínuos de Dados (2024), Módulo 4, páginas 22–26.

ADR-003 aprovado em 24/11/2026, sem ressalvas. Pendentes: versões, imagens, parâmetros efetivos de snapshot, retenção, listeners, recursos e homologação do envelope, identidade semântica e ordenação de origem. CD-001–008 aprovadas; testes CDC ainda não executados.

## Baseline consolidation — 2026-11-24

Versão documental 0.2.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
