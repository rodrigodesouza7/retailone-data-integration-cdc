# ADR-002 — PostgreSQL Isolation for Operational and Analytical Workloads

## 1. Document Control

| Informação       | Descrição                              |
| ---------------- | -------------------------------------- |
| Identificador    | ADR-002                                |
| Projeto          | Retail Data Integration & CDC Platform |
| Empresa fictícia | RetailOne                              |
| Versão           | 0.2.0                                  |
| Data             | 2026-11-24                             |
| Categoria        | Data Architecture                      |
| Status           | Approved — Pending Implementation              |
| Implementação    | Not Started                            |

## 2. Context

A RetailOne necessita de um ambiente operacional para registrar transações comerciais e de um ambiente analítico para consolidar alterações, preservar histórico e calcular indicadores. Consultas analíticas e transformações não devem depender da execução direta sobre as tabelas operacionais.

O Documento Mestre prevê dois bancos PostgreSQL isolados. O ADR-001 propõe Docker Compose como infraestrutura local. Este ADR detalha a separação entre instâncias sem modificar as decisões BD-001 a BD-020.

## 3. Decision Drivers

- Separação dos workloads transacionais e analíticos.
- Integridade das transações e rastreabilidade das alterações.
- Configuração independente de replicação lógica e armazenamento.
- Privilégios mínimos e persistência independente.
- Recuperação e reconciliação verificáveis.
- Compatibilidade ARM64 e consumo proporcional aos recursos locais.

## 4. Alternatives Considered

| Alternativa                             | Benefícios                                                   | Limitações                                                                    |
| --------------------------------------- | ------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| Uma instância e schemas distintos       | Menor consumo e configuração simples                         | Compartilha processos, WAL e recursos da instância; separação lógica limitada |
| Uma instância e bancos distintos        | Separação de catálogos e conexões                            | Compartilha processos, WAL e configuração global da instância                 |
| Duas instâncias em containers distintos | Configuração, processos, credenciais e volumes independentes | Maior consumo e necessidade de integração assíncrona                          |

A terceira alternativa é recomendada porque permite demonstrar CDC entre sistemas independentes. A separação não garante isolamento físico, pois os containers compartilham o mesmo host e a VM Docker.

## 5. Decision

Utilizar duas instâncias PostgreSQL em containers distintos, com volumes nomeados independentes e configuração declarativa em `compose.yaml`.

| Serviço proposto     | Banco proposto     | Responsabilidade                  |
| -------------------- | ------------------ | --------------------------------- |
| `postgres-oltp`      | `retail_oltp`      | Fonte operacional de verdade      |
| `postgres-analytics` | `retail_analytics` | Ingestão, transformação e análise |

Os nomes são propostas para revisão. Versões, portas, limites de recursos e caminhos de volumes serão definidos no setup e validados em ARM64. Não utilizar tags `latest` na configuração final.

## 6. Logical Architecture

```mermaid
flowchart LR
    G[Python Data Generator] --> O[(PostgreSQL OLTP)]
    O -->|Snapshot and logical WAL| D[Debezium]
    D --> K[Kafka KRaft]
    K --> C[Python Consumer]
    subgraph A[PostgreSQL Analytics]
        B[(Bronze)] -->|dbt| S[(Silver)]
        S -->|dbt| M[(Gold)]
    end
    C --> B
    M --> Q[Business Analytics]
```

O fluxo é unidirecional para os dados de negócio. Não haverá sincronização reversa nem escrita comercial a partir do ambiente analítico. Consultas de reconciliação poderão ler ambos os bancos com credenciais específicas.

## 7. Operational Database

| Entidade              | Responsabilidade                   |
| --------------------- | ---------------------------------- |
| `stores`              | Lojas e canais                     |
| `products`            | Produtos e preços correntes        |
| `customers`           | Clientes fictícios                 |
| `sales`               | Cabeçalho e estado comercial       |
| `sale_items`          | Itens e preços praticados          |
| `payments`            | Operações e tentativas financeiras |
| `returns` | Devoluções aceitas |
| `return_items` | Itens devolvidos |
| `refunds` | Estornos vinculados ao pagamento |
| `inventory_movements` | Movimentações de estoque           |

As dez entidades aprovadas em DM-001 seguem data-model.md. PKs, FKs, constraints e transações seguem PD-001–008; venda e baixa de estoque são atômicas, com concorrência conforme PD-004.

## 8. Analytical Database

| Schema proposto | Responsabilidade                                      |
| --------------- | ----------------------------------------------------- |
| `bronze`        | Eventos brutos, chaves, metadados e auditoria         |
| `silver`        | Estado corrente, normalização e histórico selecionado |
| `gold`          | Fatos, dimensões e data marts                         |

As camadas pertencem à mesma instância analítica. Trata-se de uma organização relacional inspirada na arquitetura Medallion, não de um Data Lakehouse. O consumidor escreve na Bronze; dbt transforma os dados em Silver e Gold. A estratégia de materialização e configuração de schemas do dbt será validada posteriormente.

## 9. CDC and Consistency

A origem deverá utilizar `wal_level=logical`, publication limitada às tabelas elegíveis e replication slot dedicado. O Debezium realizará snapshot inicial e captura contínua de alterações confirmadas. O destino não necessita de replicação lógica para cumprir seu papel de consumidor nesta versão.

A entrega será tratada como at-least-once. O consumidor confirmará offsets somente após persistência durável; a identidade do registro Kafka e a identidade semântica do evento serão tratadas separadamente. O contrato CDC definirá ordenação, deduplicação, deletes, tombstones e replay.

A consistência entre instâncias é eventual. Não haverá transação distribuída entre os bancos. A reconciliação será executada após convergência e transformação analítica, utilizando corte consistente, chaves, contagens e valores. Receita comercial e recebimentos financeiros permanecerão distintos.

## 10. Access Control and Networking

| Papel lógico proposto   | Acesso necessário                                           |
| ----------------------- | ----------------------------------------------------------- |
| Operational writer      | Escrita e leitura operacional necessárias                   |
| CDC replication         | Replicação e leitura das tabelas publicadas                 |
| Bronze ingestion        | Persistência e consultas necessárias à deduplicação         |
| dbt transformer         | Leitura Bronze e escrita nos schemas analíticos autorizados |
| Analytics reader        | Leitura dos modelos Gold autorizados                        |
| Reconciliation reader   | Leitura controlada da origem e destino                      |
| Migration administrator | DDL e configuração autorizados por ambiente                 |

Papéis e grants definitivos serão implementados por migrations e configuração específica. O consumidor não receberá credenciais de escrita OLTP. O usuário de replicação não deverá ser superusuário; permissões de snapshot e criação ou uso de publication e slot serão verificadas conforme a configuração escolhida.

As conexões internas usarão nomes de serviço. As portas publicadas para Python, dbt e DBeaver deverão ser distintas e restritas ao loopback. Credenciais ficarão fora do Git, com `.env.example` sem segredos. Não há alegação de segurança equivalente à produção.

## 11. Persistence and Recovery

Cada instância terá volume dedicado, sem compartilhamento do diretório de dados. Os volumes existentes de outros projetos serão preservados. Reiniciar ou recriar containers não deverá apagar os dados persistentes.

Volumes não substituem backups. O runbook deverá definir backup e restauração, incluindo coordenação entre estado do banco analítico, offsets Kafka e posição CDC. Restaurar apenas um banco não garante consistência ponta a ponta. A recuperação dependerá da disponibilidade dos eventos, WAL e checkpoints necessários; lacunas deverão ser detectadas e tratadas explicitamente.

## 12. Resource Management and Operations

O ambiente observado possui 8 GiB de RAM física e aproximadamente 3,83 GiB na VM Docker. A implantação começará pelos dois bancos. Kafka e Connect serão adicionados após validação inicial. Python e dbt executarão inicialmente no host conforme proposta do ADR-001.

Monitorar memória, CPU, conexões, espaço em disco, WAL retido e saúde dos serviços. A configuração de memória, conexões e retenção dependerá de medições. A disponibilidade de imagens PostgreSQL locais não comprova compatibilidade da stack completa.

## 13. Consequences and Risks

| Consequência ou risco                | Tratamento                                                  |
| ------------------------------------ | ----------------------------------------------------------- |
| Maior independência de configuração  | Migrations e credenciais separadas                          |
| Maior consumo de recursos            | Implantação incremental e medição                           |
| Atraso entre origem e destino        | Monitoramento e reconciliação após convergência             |
| Crescimento de WAL por slot atrasado | Monitorar retenção e definir procedimento de recuperação    |
| Falha de um banco ou do host         | Testes de recuperação; sem promessa de alta disponibilidade |
| Escrita indevida no ambiente errado  | Papéis mínimos, endpoints distintos e testes negativos      |
| Perda de dados em reset              | Volumes dedicados, backup e procedimento controlado         |

## 14. Validation Criteria

| ID     | Critério planejado                                        | Status  |
| ------ | --------------------------------------------------------- | ------- |
| ISO-01 | Confirmar duas instâncias e volumes distintos             | Pending |
| ISO-02 | Validar conexão SQL independente a cada banco             | Pending |
| ISO-03 | Verificar migrations e integridade operacional            | Pending |
| ISO-04 | Confirmar schemas Bronze, Silver e Gold                   | Pending |
| ISO-05 | Testar restrições de escrita e privilégios mínimos        | Pending |
| ISO-06 | Confirmar WAL lógico, publication e slot na origem        | Pending |
| ISO-07 | Recriar cada container e verificar persistência           | Pending |
| ISO-08 | Interromper destino e validar recuperação CDC             | Pending |
| ISO-09 | Reconciliar chaves, contagens e valores após convergência | Pending |
| ISO-10 | Medir recursos com os serviços ativos                     | Pending |

Os critérios são complementares aos testes T01–T13 do planejamento e não representam testes executados.

## 15. Academic Foundations and Applied Learning

A apostila Fundamentos em Engenharia de Dados, Marcos Claver (2024), Módulo 1, seção 1.5, páginas 9–10, diferencia workloads transacionais OLTP de workloads analíticos OLAP. O primeiro privilegia transações frequentes; o segundo, consultas sobre conjuntos de dados e histórico. A aplicação desse fundamento na RetailOne é a separação dos ambientes de escrita comercial e análise.

A apostila fundamenta a distinção entre workloads, não prescreve duas instâncias PostgreSQL para este projeto. Essa escolha decorre dos requisitos de CDC, isolamento e aprendizagem. PostgreSQL é um banco relacional que pode atender ambos os tipos de workload; o destino não se torna um motor OLAP colunar por receber modelos dimensionais.

Exercício planejado: iniciar os dois bancos, consultar a identidade de cada instância, inserir dados sintéticos apenas na origem, verificar que o destino não recebe alterações automaticamente e, após implantação CDC, demonstrar propagação e reconciliação. Registrar comandos, resultados e limitações. Exercício não executado.

## 16. Traceability and Related Decisions

| Referência                         | Relação                                                       |
| ---------------------------------- | ------------------------------------------------------------- |
| FR-002, FR-011, FR-012             | Persistência operacional e CDC                                |
| FR-015, FR-020, FR-023, FR-024     | Camadas analíticas e transformações                           |
| FR-018, FR-025                     | Recuperação e reconciliação                                   |
| NFR-001, NFR-006, NFR-009, NFR-013 | Integridade, segurança, ARM64 e recursos                      |
| T01, T07, T09, T11, T12, T13       | Snapshot, recuperação, reconciliação, integridade e segurança |
| ADR-001                            | Infraestrutura Docker Compose                                 |
| ADR-003                            | Debezium e Kafka; planejado                                   |

## 17. References and Change Control

- Documento Mestre de Planejamento Técnico v1.0, seções 4, 5 e 17.
- `docs/requirements.md`, v0.3.0.
- `docs/architecture.md`, v0.1.0, seções 6, 10–14.
- `docs/decisions/adr-001-docker-compose.md`, v0.1.0.
- Marcos Claver. Fundamentos em Engenharia de Dados (2024), seção 1.5, páginas 9–10.

ADR-002 aprovado em 24/11/2026, sem ressalvas. Versões, portas, limites, grants e execução do DDL permanecem pendentes. A aprovação não comprova implementação ou desempenho.

## Baseline consolidation — 2026-11-24

Versão documental 0.2.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
