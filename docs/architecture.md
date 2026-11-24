# Architecture — Retail Data Integration & CDC Platform

## 1. Document Control

| Informação       | Descrição                                                |
| ---------------- | -------------------------------------------------------- |
| Projeto          | Retail Data Integration & CDC Platform                   |
| Empresa fictícia | RetailOne                                                |
| Versão           | 0.2.0                                                    |
| Data             | 2026-11-24                                               |
| Referência       | Documento Mestre v1.0; Requirements v0.3.0               |
| Status           | Approved Technical Architecture — Pending Implementation |

## 2. Purpose and Scope

A plataforma integra alterações operacionais do varejo omnichannel a um ambiente analítico independente. O objetivo principal é demonstrar confiabilidade, rastreabilidade, recuperação e reconciliação, não apenas disponibilizar indicadores.

O escopo v1.0 inclui dados sintéticos, PostgreSQL OLTP, Debezium, Kafka em modo KRaft, consumidor Python, PostgreSQL Analytics, SQL/dbt, testes, observabilidade básica e CI. ERP real, dados pessoais, cloud pública, Kubernetes, Spark distribuído, Airflow, Power BI e ML não são dependências obrigatórias.

As decisões BD-001 a BD-020 e os estados comerciais e financeiros aprovados em `requirements.md` permanecem vigentes. Este documento não altera essas regras.

## 3. Architectural Principles

- Separação entre processamento transacional e analítico.
- Captura de alterações confirmadas na origem por CDC baseado em WAL.
- Comunicação assíncrona por eventos e consistência eventual.
- Entrega at-least-once com aplicação idempotente.
- Preservação de eventos brutos e rastreabilidade das transformações.
- Transformações SQL reproduzíveis e testes incrementais.
- Segurança por configuração e privilégios mínimos.
- Complexidade proporcional ao ambiente local.

## 4. Logical Architecture

```mermaid
flowchart TD
    G[Python and Faker] --> O[(PostgreSQL OLTP)]
    O -->|Logical WAL and snapshot| D[Debezium PostgreSQL Connector]
    D --> K[Apache Kafka KRaft]
    K --> C[Python Consumer]
    subgraph A[PostgreSQL Analytics]
        B[(Bronze)] -->|SQL and dbt| S[(Silver)]
        S -->|SQL and dbt| M[(Gold)]
    end
    C --> B
    M --> Q[Business Analytics and Reconciliation]
```

Bronze, Silver e Gold são camadas lógicas no mesmo banco analítico, não três servidores independentes. O dbt executa transformações SQL no PostgreSQL Analytics. O gerador escreve na origem, não diretamente nos tópicos CDC.

## 5. Components and Responsibilities

| Componente               | Responsabilidade                                     | Limite                                    |
| ------------------------ | ---------------------------------------------------- | ----------------------------------------- |
| Python / Faker           | Gerar dados e executar operações determinísticas     | Não simular CDC diretamente               |
| PostgreSQL OLTP          | Persistir transações e regras operacionais           | Não executar consultas analíticas pesadas |
| Debezium / Kafka Connect | Snapshot e captura de alterações confirmadas via WAL | Não calcular KPIs                         |
| Apache Kafka             | Transportar e reter eventos particionados            | Não substituir o banco operacional        |
| Python Consumer          | Validar, persistir eventos e coordenar offsets       | Não reconhecer receita por conta própria  |
| PostgreSQL Analytics     | Armazenar eventos, estados e modelos analíticos      | Não receber operações comerciais          |
| dbt Core / dbt-postgres  | Transformar e testar modelos SQL                     | Não substituir consumidor ou orquestrador |
| pytest                   | Testes unitários e de integração                     | Não substituir reconciliação de negócio   |
| GitHub Actions           | Automatizar verificações e testes                    | Não pressupor implantação em produção     |

## 6. Operational Data Model

| Entidade              | Granularidade                        | Responsabilidade                       |
| --------------------- | ------------------------------------ | -------------------------------------- |
| `stores`              | Uma loja ou unidade de canal         | Identificação e canal                  |
| `products`            | Um produto                           | SKU, categoria e preço corrente        |
| `customers`           | Um cliente fictício                  | Identificação sintética                |
| `sales`               | Uma venda                            | Cabeçalho e estado comercial           |
| `sale_items`          | Um item de venda                     | Quantidade e preço praticado           |
| `payments`            | Uma operação ou tentativa financeira | Valor, método e estado financeiro      |
| `returns` | Uma devolução aceita | Cabeçalho de devolução |
| `return_items` | Um item devolvido | Quantidade e valores históricos |
| `refunds` | Uma tentativa de estorno | Vínculo ao pagamento original |
| `inventory_movements` | Uma movimentação                     | Variação de estoque por loja e produto |

As dez entidades são a baseline aprovada por DM-001 e detalhada no modelo físico.

A conclusão da venda e a baixa de estoque devem ocorrer na mesma transação. O controle de concorrência deverá impedir que vendas simultâneas consumam o mesmo saldo disponível. PD-004 define READ COMMITTED, locks de linha e advisory locks transacionais; validar na implementação. Estornos não implicam reposição física automática.

## 7. CDC and Event Flow

1. O gerador ou script executa uma transação no OLTP.
2. O PostgreSQL registra as alterações no WAL.
3. O Debezium realiza o snapshot inicial e continua a captura lógica conforme a configuração escolhida.
4. O Kafka recebe eventos por tabela, com chave e partição.
5. O consumidor valida o envelope e persiste o evento bruto com metadados.
6. Após persistência durável, o consumidor confirma o offset correspondente.
7. O dbt transforma os eventos persistidos em estados, histórico e marts.
8. Consultas e testes reconciliam origem e destino após convergência.

```mermaid
sequenceDiagram
    participant G as Operation script
    participant O as PostgreSQL OLTP
    participant D as Debezium
    participant K as Kafka
    participant C as Python Consumer
    participant B as Analytics Bronze
    G->>O: Execute transaction and commit
    O-->>D: Logical WAL changes
    D->>K: Publish CDC event
    K-->>C: Poll event
    C->>B: Persist event and metadata
    B-->>C: Database commit confirmed
    C->>K: Commit next offset
```

O diagrama representa o caminho normal de streaming, não a implementação completa do snapshot nem uma garantia de atomicidade distribuída.

## 8. Event Contract and Ordering

| Elemento lógico            | Finalidade                                         |
| -------------------------- | -------------------------------------------------- |
| Source table and key       | Identificar entidade e registro                    |
| Operation                  | `c`, `u`, `d`, `r`                                 |
| Before / after             | Representar estados disponíveis                    |
| Source position            | Posição de origem, incluindo LSN quando disponível |
| Source timestamp           | Referência temporal da alteração                   |
| Topic / partition / offset | Identidade da entrega no Kafka                     |
| Ingestion timestamp        | Auditoria e latência de ingestão                   |
| Event identity             | Deduplicação conforme contrato aprovado            |

O contrato físico será baseado no envelope real da versão escolhida do Debezium. O snapshot (`r`) não equivale a uma nova venda. O campo `before` pode estar incompleto ou ausente conforme replica identity. Deletes e tombstones devem ser tratados separadamente; tombstone possui valor nulo e não representa uma segunda exclusão comercial.

A ordenação do Kafka é por partição, não global. A posição de origem e a identidade do evento devem permitir impedir regressões indevidas de estado, inclusive durante snapshot e replay. LSN isolado ou timestamp isolado não será presumido como identificador único. O contrato deverá definir desempates, limites de comparação e comportamento em recriação de tópicos.

## 9. Persistence, Idempotency and Recovery

CD-004 estabelece Bronze como ponto durável de ingestão. A chave técnica de entrega deve considerar a identidade do fluxo e tópico, partição e offset. A identidade lógica de eventos republicados em novos offsets exige tratamento adicional, a homologar com fixtures reais conforme CD-005.

O consumidor deve confirmar apenas o próximo offset após os registros entregues e tratados de forma durável, sem saltar registros pendentes, por partição. A confirmação automática não deve antecipar a persistência. Falhas de banco impedem o avanço do offset afetado.

| Cenário                                   | Comportamento esperado                                                       |
| ----------------------------------------- | ---------------------------------------------------------------------------- |
| Falha antes do commit no Analytics        | Reentrega e nova tentativa                                                   |
| Falha após commit e antes do offset       | Reentrega sem efeito duplicado                                               |
| Evento incompatível                       | Falha controlada, diagnóstico e preservação; sem descarte silencioso         |
| Evento antigo                             | Preservar evidência bruta sem regredir estado corrente                       |
| Reinício do conector                      | Retomar conforme offsets e slot disponíveis                                  |
| Retenção insuficiente ou WAL indisponível | Detectar lacuna e executar recuperação controlada; não presumir continuidade |

A aplicação analítica também deve ser idempotente. A unicidade de Bronze não garante por si só ausência de duplicatas em fatos e históricos. Reprocessamentos devem preservar resultados equivalentes para a mesma entrada e regra de transformação.

Não há promessa de exactly-once ponta a ponta. A recuperação depende da durabilidade, retenção e disponibilidade dos dados necessários.

## 10. Analytical Layers

| Camada | Conteúdo                                                               | Estratégia                                       |
| ------ | ---------------------------------------------------------------------- | ------------------------------------------------ |
| Bronze | Envelope bruto, chave, metadados e instante de ingestão                | Persistência auditável e controle de duplicidade |
| Silver | Estado corrente, dados normalizados, exclusões e histórico selecionado | SQL/dbt com ordenação e regras explícitas        |
| Gold   | Fatos, dimensões e marts                                               | Modelagem dimensional e reconciliação            |

O histórico SCD Type 2 será restrito a atributos dimensionais selecionados. A estratégia deve considerar mudanças intermediárias, não apenas o último estado observado entre execuções do dbt.

| Modelo planejado      | Grão inicial proposto                    |
| --------------------- | ---------------------------------------- |
| Fato de vendas        | Uma venda                                |
| Fato de itens         | Um item de venda                         |
| Fato de pagamentos    | Uma operação financeira identificável    |
| Fato de devoluções | Uma devolução aceita |
| Fato de itens devolvidos | Um item devolvido |
| Fato de estornos | Uma tentativa de estorno |
| Fato de movimentações | Uma movimentação de estoque              |
| Dimensão de produto   | Uma versão do produto quando historizado |
| Dimensão de loja      | Uma loja                                 |
| Dimensão de data      | Um dia                                   |

Os grãos candidatos incluem returns, return_items e refunds; os grãos Gold definitivos serão homologados na fase Analytics. Evitar junções diretas entre fatos de itens e pagamentos que multipliquem valores; agregar cada domínio no grão apropriado antes de reconciliar.

## 11. Business Analytics and Reconciliation

Os indicadores definidos em `requirements.md` incluem receita líquida, vendas por status, taxa de cancelamento, estornos, saldo de estoque, divergências, lag CDC, duplicatas, falhas e reprocessamentos.

Receita comercial e recebimento financeiro são medidas distintas. Devoluções e estornos relacionados não devem reduzir a receita duas vezes. O saldo de estoque deriva da soma das movimentações elegíveis.

A reconciliação deverá comparar chaves, contagens e valores entre origem e destino em um corte consistente, após a convergência do pipeline e a execução das transformações. Diferenças durante processamento não equivalem automaticamente a perda de dados. Fórmulas, filtros, tratamento tributário, arredondamento intermediário e elegibilidade serão detalhados nos contratos de KPI.

## 12. Deployment Architecture

```mermaid
flowchart LR
    subgraph H[MacBook Air M1 - Host]
        P[Python virtual environment]
        T[dbt and pytest]
        V[VS Code and DBeaver]
        subgraph N[Docker Compose network]
            O[(OLTP PostgreSQL)]
            K[Kafka KRaft]
            D[Kafka Connect with Debezium]
            A[(Analytics PostgreSQL)]
            O --> D --> K
        end
        P --> O
        K --> P
        P --> A
        T --> A
        V --> O
        V --> A
    end
```

A topologia física é proposta para execução local. Python, dbt e pytest inicialmente utilizam o ambiente virtual existente no host. Serviços de infraestrutura serão executados em containers. A conectividade host/container exigirá configuração de listeners Kafka e portas locais distintas para os bancos.

| Serviço proposto     | Persistência                                    | Observação                                        |
| -------------------- | ----------------------------------------------- | ------------------------------------------------- |
| `postgres-oltp`      | Volume dedicado                                 | WAL lógico e migrations operacionais              |
| `postgres-analytics` | Volume dedicado                                 | Schemas analíticos independentes                  |
| `kafka`              | Volume dedicado                                 | Broker/controlador KRaft local                    |
| `debezium-connect`   | Estado persistido via tópicos internos do Kafka | Configuração do conector versionada, sem segredos |

Nomes de serviços são sugestões, não configuração já aplicada. Broker único e execução em uma máquina não oferecem alta disponibilidade. Versões de imagens, listeners, portas, memória, retenção e health checks serão definidos e testados nos ADRs e no setup.

## 13. Technology and Resource Strategy

| Tecnologia                            | Situação                                       |
| ------------------------------------- | ---------------------------------------------- |
| Python 3.14.3                         | Ambiente preliminar confirmado                 |
| psycopg / confluent-kafka / Faker     | Dependências instaladas; integração pendente   |
| dbt Core 1.12.7 / dbt-postgres 1.11.0 | CLI e dependências verificadas preliminarmente |
| Docker Engine 29.4.3 / Compose 5.1.4  | Execução preliminar confirmada                 |
| PostgreSQL                            | Imagens e versão final a validar               |
| Kafka / Debezium                      | Versões e compatibilidade ARM64 pendentes      |

O MacBook Air M1 dispõe de 8 GiB de RAM física; a VM Docker foi observada com aproximadamente 3,83 GiB disponíveis. A estratégia é iniciar com dois bancos, medir consumo, adicionar Kafka e Connect progressivamente e executar dbt sob demanda. Não assumir que toda a stack cabe simultaneamente sem teste. Não remover volumes preexistentes para liberar espaço sem autorização.

## 14. Security and Operations

- Dados exclusivamente sintéticos e credenciais fora do Git.
- `.env.example` sem segredos; `.env` ignorado.
- Usuário de replicação dedicado, com permissões necessárias e limitadas.
- Papéis distintos para escrita operacional, ingestão, transformação e leitura.
- Portas publicadas somente em localhost quando necessárias.
- Logs sanitizados e revisão de segredos antes da publicação.
- Volumes persistentes, health checks e verificações de prontidão.
- Monitorar retenção Kafka, offsets, replication slots e crescimento do WAL.
- Documentar backup, restauração e reset controlado no runbook.

O ambiente local não equivale a um ambiente de produção endurecido. TLS, alta disponibilidade e recuperação de desastre distribuída não são funcionalidades demonstradas nesta fase.

## 15. Observability and Quality

| Sinal                              | Finalidade                                         |
| ---------------------------------- | -------------------------------------------------- |
| Consumer lag por partição          | Detectar atraso de consumo                         |
| Latência origem-ingestão           | Medir p50/p95 de CDC                               |
| Latência origem-Gold               | Medir disponibilidade analítica após transformação |
| Eventos duplicados / incompatíveis | Monitorar qualidade de ingestão                    |
| Falhas e reprocessamentos          | Avaliar recuperação                                |
| WAL retido e espaço em disco       | Prevenir esgotamento de armazenamento              |
| Divergências de reconciliação      | Validar consistência após convergência             |

A referência exploratória de até cinco minutos será avaliada conforme os limites de medição definidos, sem tratá-la como SLA comprovado. O pipeline CDC é contínuo; a atualização analítica via dbt depende da execução dos modelos e não é automaticamente em tempo real.

## 16. Validation and Traceability

| Área                        | Testes obrigatórios relacionados |
| --------------------------- | -------------------------------- |
| Snapshot e propagação       | T01, T02, T03                    |
| Deletes e tombstones        | T04                              |
| Idempotência e ordenação    | T05, T06                         |
| Recuperação e offsets       | T07, T08, T09                    |
| Evolução de schema          | T10                              |
| Reconciliação e integridade | T11, T12                         |
| Segurança                   | T13                              |

A suíte será implementada incrementalmente com pytest, SQL e dbt tests. GitHub Actions deverá executar verificações compatíveis com o ambiente de CI. Resultados serão registrados em `docs/results.md`, com comandos, logs sanitizados e limitações. Nenhum dos 13 cenários de aceitação foi executado nesta atividade.

## 17. Implementation Sequence and ADRs

| Etapa | Entrega                                   | Gate                             |
| ----- | ----------------------------------------- | -------------------------------- |
| 1     | Arquitetura, ADRs, modelo e contrato CDC  | Revisão das decisões e regras    |
| 2     | Compose inicial, dois bancos e migrations | Health checks e SQL validados    |
| 3     | Gerador e mutações operacionais           | Integridade e determinismo       |
| 4     | Kafka, Debezium e consumidor              | Snapshot, mudanças e retomada    |
| 5     | Bronze, Silver, Gold e dbt                | Histórico e reconciliação        |
| 6     | Testes, CI e observabilidade              | Evidências executadas            |
| 7     | Demonstração                              | Caso comercial reconciliado      |
| 8     | Publicação                                | Instalação reproduzida e release |

ADRs iniciais previstos:

- ADR-001: Docker Compose para infraestrutura local.
- ADR-002: Instâncias PostgreSQL isoladas para OLTP e Analytics.
- ADR-003: Debezium e Kafka KRaft para CDC.

Os ADRs deverão registrar contexto, alternativas, decisão, consequências e evidências. A escolha de versões e os smoke tests ARM64 permanecem pendentes.

## 18. Academic Foundations and Applied Learning

A apostila _Processamento de Fluxos Contínuos de Dados_, José Carlos Barbosa (2024), Módulo 4 do Bootcamp Engenheiro(a) de Dados, fundamenta os seguintes conceitos:

| Referência consultada                                     | Aplicação na RetailOne                                           |
| --------------------------------------------------------- | ---------------------------------------------------------------- |
| Cap. 1, pp. 5–9: streaming lifecycle                      | Origem, ingestão, processamento, armazenamento e análise         |
| Cap. 2, pp. 11–12: arquitetura orientada a eventos        | Desacoplamento entre captura e consumo via broker                |
| Cap. 3, pp. 14–16: Data Lakehouse e Delta Architecture    | Inspiração para organização em camadas; sem adoção de Delta Lake |
| Cap. 4, pp. 18–20: Lambda, Kappa e Unified                | Comparação de padrões; evitar duas pipelines independentes       |
| Cap. 5, pp. 22–26: PostgreSQL, produtores e Kafka Connect | Adaptação do fluxo de ingestão para a stack local                |

A solução utiliza CDC contínuo e transformações SQL executadas separadamente. Não é uma implementação estrita de Kappa, Lambda ou Lakehouse. O uso de Bronze/Silver/Gold em PostgreSQL não implica Delta Lake. A apostila exemplifica Strimzi/Kubernetes e KsqlDB/Spark; esses componentes não serão reproduzidos na v1.0. Debezium, offsets e idempotência são detalhamentos técnicos do planejamento da RetailOne, não afirmações de que a apostila prescreve essa configuração específica.

Exercício aplicado futuro: registrar uma alteração de produto no OLTP, observar o evento CDC, localizar a entrega em Bronze e verificar o estado e histórico em Silver. Registrar evidência e explicar o fluxo com as próprias palavras. Exercício ainda não executado.

## 19. Risks and Open Decisions

| Risco                           | Mitigação planejada                                          |
| ------------------------------- | ------------------------------------------------------------ |
| Incompatibilidade ARM64         | Verificar imagens e smoke tests                              |
| Pressão de memória e disco      | Implantação incremental, medir consumo e limitar retenção    |
| Duplicidade ou perda de eventos | Persistência antes do offset, deduplicação e testes de falha |
| Regressão por eventos atrasados | Contrato de ordenação e testes                               |
| Histórico incompleto            | Definir representação de devoluções, estornos e SCD2         |
| Indicadores incorretos          | Contratos de KPI e reconciliação por grão                    |
| Crescimento de WAL              | Monitorar slots e retenção                                   |

Permanecem abertas versões, portas, recursos, homologação do envelope e identidade semântica CDC, retenção, grãos Gold definitivos, atributos SCD2 e contratos KPI. DM, LD, PD e CD aprovadas; implementação pendente. PD-006: imposto separado, adicional à cobrança, excluído da receita comercial.

## 20. References and Change Control

- Documento Mestre de Planejamento Técnico v1.0, 23/11/2026, seções 4–17.
- `docs/project-charter.md`.
- `docs/requirements.md`, v0.3.0, decisões BD-001 a BD-020.
- BARBOSA, José Carlos. _Processamento de Fluxos Contínuos de Dados_. Bootcamp Engenheiro(a) de Dados, Módulo 4, 2024.
- `docs/decisions/`, `docs/data-model.md`, `docs/cdc-contract.md`, `docs/test-plan.md`, `docs/runbook.md` e `docs/results.md` — planejados.

Alterações de escopo ou arquitetura exigem justificativa e revisão. Este documento descreve uma arquitetura planejada; não comprova implantação, desempenho ou testes de integração.

## Baseline consolidation — 2026-11-24

Versão documental 0.2.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
