# RetailOne — Retail Data Integration & CDC Platform

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white)
![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-4.3.2-231F20?logo=apachekafka&logoColor=white)
![Debezium](https://img.shields.io/badge/Debezium-3.7.1-E34F26)
![dbt](https://img.shields.io/badge/dbt%20Core-1.12.7-FF694B?logo=dbt&logoColor=white)
![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-2.11.0-017CEE?logo=apacheairflow&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-43%20passed-success?logo=pytest)
![dbt Tests](https://img.shields.io/badge/dbt%20Tests-31%20passed-success)
[![CI](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/actions/workflows/ci.yml/badge.svg)](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/actions)
[![Release](https://img.shields.io/badge/Release-v2.0.0-blue)](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/releases/tag/v2.0.0)

---

Plataforma demonstrativa de Engenharia de Dados, Integração de Dados e Business Intelligence para captura, processamento, armazenamento e análise de eventos transacionais do setor varejista.

O projeto integra Python, PostgreSQL, Apache Kafka, Debezium, dbt, Apache Airflow, Docker e Streamlit, implementando uma arquitetura Medallion com camadas Bronze, Silver e Gold, Change Data Capture (CDC), modelagem dimensional, histórico SCD Type 2, qualidade de dados, observabilidade, recuperação controlada de falhas e integração contínua.

A plataforma simula o ciclo de vida dos dados de uma operação varejista, desde o registro das transações comerciais até a disponibilização de indicadores analíticos.

> **Escopo:** projeto pessoal de portfólio, desenvolvido e homologado em ambiente local com dados sintéticos. Não constitui uma plataforma certificada para operação em produção.

---

## 1. Visão Geral

### Problema de Negócio

Organizações do setor varejista precisam integrar informações provenientes de sistemas transacionais para acompanhar vendas, pagamentos, devoluções, reembolsos, estoques, clientes e desempenho comercial.

A integração desses dados apresenta desafios relacionados a:

- Atualização dos registros transacionais.
- Consistência entre sistemas operacionais e analíticos.
- Duplicidade de eventos.
- Integridade referencial.
- Rastreabilidade das alterações.
- Recuperação após falhas de processamento.
- Histórico de alterações cadastrais.
- Qualidade e confiabilidade dos indicadores.

Esses desafios dificultam responder a perguntas como:

- Qual é a receita bruta e líquida da operação?
- Quais produtos e lojas apresentam maior volume de vendas?
- Qual é o impacto das devoluções e dos reembolsos?
- Quais são os métodos de pagamento utilizados?
- Qual é a posição atual dos estoques?
- Como os atributos de clientes, produtos e lojas evoluem?
- Os dados analíticos permanecem consistentes com os registros transacionais?
- Existem eventos pendentes de processamento?

### Solução

O RetailOne implementa uma plataforma de integração de dados baseada em Change Data Capture, utilizando o PostgreSQL como sistema transacional e o Apache Kafka como infraestrutura de transporte de eventos.

A solução contempla:

1. Geração de transações comerciais sintéticas.
2. Captura de alterações por meio do PostgreSQL WAL.
3. Publicação de eventos com Debezium e Apache Kafka.
4. Persistência dos eventos originais na Bronze.
5. Normalização e reconstrução dos registros na Silver.
6. Histórico dimensional com SCD Type 2.
7. Modelagem dimensional e transformações com dbt.
8. Orquestração com Apache Airflow.
9. Reconciliação comercial e financeira.
10. Observabilidade e recuperação controlada de falhas.
11. Visualização analítica com Streamlit.
12. Testes automatizados e integração contínua.

### Objetivo

Demonstrar como uma arquitetura de Engenharia de Dados orientada a eventos pode transformar dados transacionais em informações analíticas confiáveis, preservando rastreabilidade, integridade e capacidade de reprocessamento.

### Público-alvo

Projeto demonstrativo direcionado a cenários de:

- Engenharia de Dados.
- Integração de sistemas.
- Analytics Engineering.
- Business Intelligence.
- Inteligência comercial.
- Análise de operações varejistas.
- DataOps e qualidade de dados.
- Arquitetura de dados.

---

## 2. Tech Stack

### Linguagem e Processamento

| Tecnologia             | Aplicação                                        |
| ---------------------- | ------------------------------------------------ |
| Python 3.14            | Desenvolvimento do pipeline principal            |
| Python 3.12            | Ambientes auxiliares de analytics e orquestração |
| Pandas                 | Preparação e análise dos dados                   |
| Faker                  | Geração de dados sintéticos                      |
| Psycopg                | Comunicação com PostgreSQL                       |
| Python-dotenv          | Configuração por variáveis de ambiente           |
| Confluent Kafka Python | Consumo de eventos Kafka                         |
| SQL                    | Transformações, consultas e reconciliação        |
| PL/pgSQL               | Regras transacionais e funções de banco de dados |

### Armazenamento e Modelagem

| Tecnologia             | Aplicação                                 |
| ---------------------- | ----------------------------------------- |
| PostgreSQL             | Bancos transacional e analítico           |
| JSONB                  | Metadados e atributos semiestruturados    |
| BYTEA                  | Preservação dos payloads originais do CDC |
| UUID                   | Identificação de entidades e registros    |
| dbt Core 1.12.7        | Transformações e testes analíticos        |
| dbt-postgres 1.11.0    | Integração entre dbt e PostgreSQL         |
| Medallion Architecture | Organização Bronze, Silver e Gold         |
| Dimensional Modeling   | Dimensões, fatos e data marts             |
| SCD Type 2             | Histórico de alterações dimensionais      |

### Streaming e Integração

| Tecnologia           | Aplicação                            |
| -------------------- | ------------------------------------ |
| Apache Kafka 4.3.2   | Transporte e persistência de eventos |
| Kafka KRaft          | Gerenciamento de metadados Kafka     |
| Kafka Connect        | Execução do conector CDC             |
| Debezium 3.7.1.Final | Captura de alterações PostgreSQL     |
| PostgreSQL WAL       | Origem das alterações transacionais  |
| Logical Replication  | Replicação lógica das alterações     |
| Change Data Capture  | Integração orientada a eventos       |

### Orquestração e Infraestrutura

| Tecnologia            | Aplicação                          |
| --------------------- | ---------------------------------- |
| Apache Airflow 2.11.0 | Orquestração do pipeline analítico |
| Docker                | Containerização dos serviços       |
| Docker Compose        | Gerenciamento da infraestrutura    |
| Git                   | Controle de versão                 |
| GitHub                | Hospedagem e versionamento         |
| GitHub Actions        | Integração contínua                |

### Analytics e Qualidade

| Tecnologia             | Aplicação                         |
| ---------------------- | --------------------------------- |
| Streamlit              | Dashboard analítico               |
| Pandas                 | Preparação dos indicadores        |
| Pytest                 | Testes automatizados              |
| dbt Tests              | Qualidade dos modelos analíticos  |
| PostgreSQL SQL         | Auditoria e reconciliação         |
| Checkpoints            | Controle do progresso da ingestão |
| Pipeline Observability | Diagnóstico de processamento      |

---

## 3. Arquitetura do Sistema

A plataforma utiliza uma arquitetura orientada a eventos, combinada com o padrão Medallion Architecture.

### Fluxo de Dados

```mermaid
flowchart TD
    A["Python + Faker<br/>Synthetic Retail Data"]
    B["PostgreSQL OLTP<br/>Commercial Transactions"]
    C["PostgreSQL WAL<br/>Logical Replication"]
    D["Debezium<br/>Change Data Capture"]
    E["Apache Kafka<br/>Event Streaming"]
    F["Python Consumer<br/>Validation and Checkpoints"]

    subgraph ANALYTICS["PostgreSQL Analytics"]
        G["BRONZE<br/>Raw Events"]
        H["SILVER<br/>Typed Current State"]
        I["Dimension History<br/>SCD Type 2"]
        J["GOLD - dbt<br/>Dimensions, Facts and Marts"]

        G --> H
        G --> I
        H --> J
        I --> J
    end

    K["Streamlit<br/>Retail Analytics Dashboard"]
    L["Apache Airflow<br/>Pipeline Orchestration"]
    M["Observability<br/>Audit and Reconciliation"]
    N["GitHub Actions<br/>Unit Checks"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    J --> K

    L -.-> F
    L -.-> H
    L -.-> I
    L -.-> J
    L -.-> M

    B -.->|Reconciliation| M
    G -.-> M
    H -.-> M
    J -.-> M

    M -.-> K

    classDef source fill:#336791,color:#ffffff,stroke:#264d73
    classDef streaming fill:#374151,color:#ffffff,stroke:#1f2937
    classDef bronze fill:#a66b3d,color:#ffffff,stroke:#80502d
    classDef silver fill:#64748b,color:#ffffff,stroke:#475569
    classDef gold fill:#a17c21,color:#ffffff,stroke:#806117
    classDef dashboard fill:#b83d4c,color:#ffffff,stroke:#8e2936
    classDef orchestration fill:#087e8b,color:#ffffff,stroke:#065d67

    class A,B,C source
    class D,E,F streaming
    class G bronze
    class H,I silver
    class J gold
    class K dashboard
    class L,M,N orchestration
```

### Responsabilidades

| Componente        | Responsabilidade                              |
| ----------------- | --------------------------------------------- |
| PostgreSQL OLTP   | Registrar as operações comerciais             |
| Debezium          | Capturar alterações transacionais             |
| Apache Kafka      | Transportar e armazenar eventos               |
| Bronze            | Preservar os eventos originais                |
| Silver            | Reconstruir registros estruturados e tipados  |
| Dimension History | Preservar versões históricas das dimensões    |
| Gold              | Disponibilizar dimensões, fatos e indicadores |
| Airflow           | Coordenar as etapas do pipeline               |
| Streamlit         | Apresentar informações analíticas             |
| Observability     | Registrar métricas e resultados de auditoria  |
| GitHub Actions    | Executar verificações automatizadas de código |

### Separação dos Bancos

A infraestrutura utiliza dois clusters PostgreSQL independentes.

| Banco            | Porta local | Finalidade                              |
| ---------------- | ----------: | --------------------------------------- |
| retail_oltp      |        5433 | Operações transacionais                 |
| retail_analytics |        5434 | Processamento e armazenamento analítico |

A separação reduz o acoplamento entre as operações comerciais e as consultas analíticas.

Os metadados do Airflow são mantidos separadamente, utilizando SQLite no ambiente demonstrativo containerizado.

### Características da Arquitetura

- Integração baseada em eventos.
- Separação entre OLTP e Analytics.
- Captura de alterações por replicação lógica.
- Persistência de eventos originais.
- Processamento com checkpoints duráveis.
- Reconstrução do estado transacional.
- Histórico dimensional.
- Reconciliação entre camadas.
- Orquestração e observabilidade.

---

## 4. Modelo de Dados

### Modelo Transacional — OLTP

O modelo transacional representa operações de uma empresa varejista.

As entidades são armazenadas no schema `retail`.

| Tabela              | Responsabilidade         |
| ------------------- | ------------------------ |
| stores              | Cadastro de lojas        |
| products            | Cadastro de produtos     |
| customers           | Cadastro de clientes     |
| sales               | Registro de vendas       |
| sale_items          | Itens das vendas         |
| payments            | Pagamentos               |
| returns             | Devoluções               |
| return_items        | Itens devolvidos         |
| refunds             | Reembolsos               |
| inventory_movements | Movimentações de estoque |

O modelo utiliza chaves UUID, relacionamentos, constraints e funções transacionais para preservar a consistência das operações.

### Relacionamentos Conceituais

```mermaid
erDiagram
    STORES ||--o{ SALES : registers
    CUSTOMERS ||--o{ SALES : purchases
    SALES ||--o{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : identifies
    SALES ||--o{ PAYMENTS : receives
    SALES ||--o{ RETURNS : generates
    RETURNS ||--o{ RETURN_ITEMS : contains
    SALE_ITEMS ||--o{ RETURN_ITEMS : references
    RETURNS ||--o{ REFUNDS : generates
    STORES ||--o{ INVENTORY_MOVEMENTS : records
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : identifies
```

O diagrama apresenta os relacionamentos conceituais principais. As definições físicas, constraints e cardinalidades detalhadas estão nas migrations SQL.

### Schema Bronze

A camada Bronze preserva os eventos recebidos do Apache Kafka.

| Tabela             | Responsabilidade                    |
| ------------------ | ----------------------------------- |
| bronze.events      | Armazenamento dos eventos originais |
| bronze.checkpoints | Controle dos offsets processados    |
| bronze.errors      | Registro de erros de ingestão       |

Entre os atributos preservados estão:

- Identidade da origem e do stream.
- Tópico Kafka.
- Partição.
- Offset.
- Chave e valor originais.
- Headers.
- Timestamp Kafka.
- Timestamp de ingestão.
- Hash do payload.
- Hash do schema.
- Status de validação.

A camada Bronze permite rastreabilidade, auditoria e reconstrução dos dados derivados.

### Schema Silver

A camada Silver contém a representação estruturada e tipada das dez entidades comerciais.

| Componente           | Responsabilidade              |
| -------------------- | ----------------------------- |
| Entidades comerciais | Estado atual reconstruído     |
| silver.lineage       | Rastreabilidade dos registros |
| silver.runs          | Histórico de processamento    |

A normalização considera tipos de dados, operações CDC, integridade referencial e identidade dos eventos.

### Schema Gold

A camada Gold utiliza modelagem dimensional implementada com dbt.

#### Dimensões

| Modelo        | Finalidade                 |
| ------------- | -------------------------- |
| dim_date      | Dimensão temporal          |
| dim_stores    | Dimensão de lojas          |
| dim_products  | Dimensão de produtos       |
| dim_customers | Dimensão de clientes       |
| dim_history   | Histórico dimensional SCD2 |

#### Tabelas Fato

| Modelo                  | Granularidade               |
| ----------------------- | --------------------------- |
| fct_sales               | Uma venda                   |
| fct_sale_items          | Um item de venda            |
| fct_payments            | Um pagamento                |
| fct_refunds             | Um reembolso                |
| fct_return_items        | Um item devolvido           |
| fct_inventory_movements | Uma movimentação de estoque |

#### Data Marts

| Modelo               | Finalidade                             |
| -------------------- | -------------------------------------- |
| mart_sales_daily     | Indicadores comerciais por data e loja |
| mart_product_sales   | Desempenho comercial de produtos       |
| mart_payment_methods | Análise dos métodos de pagamento       |
| mart_inventory       | Posição de estoque por loja e produto  |

A implementação final disponibiliza 15 tabelas analíticas materializadas, além dos modelos intermediários e de staging.

---

## 5. Engenharia de Dados

### Geração de Dados Sintéticos

O projeto utiliza Python e Faker para simular operações comerciais.

A geração contempla:

- Lojas.
- Produtos.
- Clientes.
- Vendas.
- Itens de vendas.
- Pagamentos.
- Cancelamentos.
- Devoluções.
- Reembolsos.
- Movimentações de estoque.

A versão 2.0.0 inclui dados comerciais distribuídos temporalmente, permitindo análises por diferentes datas.

### Change Data Capture

A integração utiliza Debezium para capturar alterações no PostgreSQL por meio de replicação lógica.

O pipeline considera as seguintes operações:

| Operação  | Significado                   |
| --------- | ----------------------------- |
| r         | Leitura durante snapshot      |
| c         | Criação de registro           |
| u         | Atualização de registro       |
| d         | Exclusão de registro          |
| Tombstone | Mensagem Kafka com valor nulo |

O Debezium publica os eventos no Apache Kafka, preservando metadados necessários ao processamento.

### Organização dos Tópicos

A geração CDC ativa utiliza o prefixo `retailone_v2`.

```text
retailone_v2.retail.stores
retailone_v2.retail.products
retailone_v2.retail.customers
retailone_v2.retail.sales
retailone_v2.retail.sale_items
retailone_v2.retail.payments
retailone_v2.retail.returns
retailone_v2.retail.return_items
retailone_v2.retail.refunds
retailone_v2.retail.inventory_movements
retailone_v2.transaction
```

Cada tópico utiliza uma partição no ambiente demonstrativo.

### Ingestão Kafka → Bronze

O consumidor Python realiza:

1. Leitura dos eventos Kafka.
2. Validação da estrutura das mensagens.
3. Identificação do evento pela origem, tópico, partição e offset.
4. Preservação dos payloads originais.
5. Registro de erros.
6. Persistência transacional.
7. Atualização dos checkpoints.
8. Confirmação dos offsets Kafka após a persistência no banco.

A estratégia utiliza checkpoints duráveis e mecanismos de idempotência, sem declarar garantia de exactly-once de ponta a ponta.

### Transformação Bronze → Silver

Os eventos armazenados na Bronze são utilizados para reconstruir o estado atual das entidades comerciais.

O processamento considera:

- Operações de criação, atualização e exclusão.
- Tipagem dos atributos.
- Conversão de valores decimais.
- Identificadores UUID.
- Timestamps normalizados.
- Identidade semântica dos eventos.
- Tratamento de duplicidades.
- Rastreabilidade dos registros.
- Reconciliação com o banco transacional.

### Transformação Silver → Gold

A camada Gold utiliza dbt para implementar:

- Modelos de staging.
- Modelos intermediários.
- Dimensões.
- Tabelas fato.
- Data marts.
- Testes de integridade.
- Reconciliação de indicadores.

### Slowly Changing Dimensions — SCD Type 2

O projeto mantém versões históricas dos atributos de:

- Clientes.
- Produtos.
- Lojas.

As versões dimensionais possuem intervalos de validade, permitindo distinguir o estado atual das alterações históricas observadas pelo CDC.

O histórico é reconstruído a partir dos eventos disponíveis na Bronze.

Os testes verificam identificadores, sobreposição de intervalos e vínculos temporais previstos nos modelos.

### Schema Evolution

A implementação contempla mecanismos de compatibilidade de schemas.

Os testes unitários verificam:

- Aceitação de atributos opcionais adicionais.
- Validação dos atributos obrigatórios.
- Rejeição de estruturas incompatíveis.
- Preservação das regras de tipagem.

A execução de alterações reais de DDL em um ambiente CDC independente não foi homologada.

### Reprocessamento

A plataforma permite reconstruir os dados derivados utilizando os eventos preservados na Bronze.

O reprocessamento da Silver possui verificações de equivalência entre o estado reconstruído e o estado persistido.

A reconstrução da Gold é realizada com dbt.

### Recuperação de Falhas

A estratégia de recuperação considera a diferença entre o checkpoint persistido no PostgreSQL e o offset confirmado no Kafka.

Foi realizada uma simulação controlada de falha após a persistência do checkpoint e antes da confirmação do offset Kafka.

A execução subsequente recuperou o processamento.

Esse teste demonstra recuperação no cenário controlado, mas não equivale à certificação de recuperação após falhas físicas ou perda completa da infraestrutura.

---

## 6. Orquestração com Apache Airflow

O projeto utiliza Apache Airflow 2.11.0 em ambiente Docker.

### DAG RetailOne

A DAG coordena a execução do pipeline analítico.

Arquivo:

```text
orchestration/dags/retailone.py
```

O pipeline orquestrado contempla:

1. Ingestão dos eventos pendentes na Bronze.
2. Reconstrução da Silver.
3. Reconstrução e verificação por replay.
4. Processamento do histórico dimensional.
5. Execução dos modelos e testes dbt.
6. Reconciliação comercial e financeira.
7. Auditoria e observabilidade.

### Configurações Principais

| Parâmetro         | Configuração       |
| ----------------- | ------------------ |
| Schedule          | Manual             |
| Catchup           | False              |
| Max active runs   | 1                  |
| Retries           | 1                  |
| Retry delay       | 2 minutos          |
| Execution timeout | 30 minutos         |
| Executor          | SequentialExecutor |
| Ambiente          | Docker             |
| Interface local   | Porta 8081         |

A implementação utiliza uma tarefa de orquestração que executa o pipeline integrado.

O controle de concorrência também utiliza um mecanismo de lock local para evitar execuções simultâneas do processamento.

### Evidências de Execução

A orquestração foi validada localmente em novembro de 2026, com execuções bem-sucedidas do pipeline, transformações dbt e auditoria final.

A DAG possui acionamento manual. A plataforma não implementa um serviço de processamento analítico contínuo.

Documentação complementar:

- [Airflow Docker](docs/airflow-docker.md)
- [Validação do Airflow](docs/airflow-validation.md)
- [Orquestração analítica](docs/analytics-orchestration.md)
- [Validação avançada](docs/advanced-airflow-validation.md)

---

## 7. Indicadores Implementados

Os indicadores foram definidos para apoiar análises comerciais, financeiras, operacionais e de qualidade dos dados.

### Indicadores Comerciais

| Indicador              | Definição                                               |
| ---------------------- | ------------------------------------------------------- |
| Receita bruta          | Valor comercial dos itens antes das deduções aplicáveis |
| Receita líquida        | Receita após descontos e devoluções                     |
| Total de vendas        | Quantidade de vendas registradas                        |
| Vendas concluídas      | Quantidade de vendas com status concluído               |
| Ticket médio           | Receita líquida dividida pelas vendas concluídas        |
| Taxa de cancelamento   | Proporção de vendas canceladas                          |
| Taxa de devolução      | Proporção de vendas identificadas como devolvidas       |
| Desempenho por produto | Receita consolidada por produto                         |
| Desempenho por loja    | Receita consolidada por loja                            |

### Indicadores Financeiros

| Indicador             | Definição                                    |
| --------------------- | -------------------------------------------- |
| Recebimentos brutos   | Valor consolidado dos recebimentos elegíveis |
| Reembolsos            | Valor dos reembolsos concluídos              |
| Recebimentos líquidos | Recebimentos brutos menos reembolsos         |
| Métodos de pagamento  | Distribuição dos recebimentos por método     |

### Indicadores de Estoque

| Indicador           | Definição                             |
| ------------------- | ------------------------------------- |
| Saldo de estoque    | Soma das movimentações de estoque     |
| Movimentações       | Registros de entrada e saída          |
| Estoque por loja    | Saldo consolidado por estabelecimento |
| Estoque por produto | Saldo consolidado por produto         |

### Indicadores de Observabilidade

| Indicador          | Definição                                              |
| ------------------ | ------------------------------------------------------ |
| Eventos válidos    | Eventos classificados como válidos                     |
| Tombstones         | Mensagens Kafka com valor nulo                         |
| Erros de ingestão  | Erros registrados durante a ingestão                   |
| Checkpoints        | Posições persistidas de processamento                  |
| Offset distance    | Distância entre checkpoint e limite superior observado |
| Retention coverage | Verificação da posição do checkpoint na faixa retida   |
| Latência p50       | Mediana do atraso de ingestão observado                |
| Latência p95       | Percentil 95 do atraso de ingestão observado           |
| WAL retido         | Volume de WAL retido pelo replication slot             |
| Registros Silver   | Quantidade de registros estruturados                   |
| Tabelas Gold       | Quantidade de tabelas analíticas acessíveis            |

### Fórmulas

**Receita bruta**

```text
Receita bruta =
    Soma da quantidade × preço unitário
    dos itens comercialmente elegíveis
```

**Receita líquida**

```text
Receita líquida =
    Receita bruta - Descontos - Devoluções
```

**Recebimentos líquidos**

```text
Recebimentos líquidos =
    Recebimentos brutos - Reembolsos concluídos
```

**Ticket médio**

```text
Ticket médio =
    Receita líquida / Vendas concluídas
```

**Saldo de estoque**

```text
Saldo de estoque =
    Soma das quantidades assinadas das movimentações
```

**Distância de offsets**

```text
Offset distance =
    Kafka high watermark - Checkpoint persistido
```

A distância de offsets não representa necessariamente a quantidade exata de mensagens pendentes, pois podem existir lacunas legítimas na sequência de offsets.

### Interpretação

Os indicadores comerciais e financeiros representam conceitos distintos.

A receita considera as regras comerciais de vendas, descontos e devoluções. Os recebimentos representam os fluxos financeiros elegíveis de pagamentos e reembolsos.

Os impostos registrados separadamente não integram a definição de receita comercial utilizada pelo projeto.

As datas analíticas seguem a normalização temporal adotada pelo pipeline. Devoluções comerciais são atribuídas à data da venda original nos modelos correspondentes.

Os indicadores não representam resultados de uma empresa real.

---

## 8. Dashboard — Retail Analytics

O dashboard foi desenvolvido em Streamlit para disponibilizar informações comerciais, financeiras, operacionais e de observabilidade.

A interface está organizada em seis páginas.

### Executive Overview

Apresenta:

- Receita bruta.
- Receita líquida.
- Total de vendas.
- Vendas concluídas.
- Ticket médio.
- Taxas de cancelamento e devolução.
- Evolução temporal dos indicadores.
- Filtros de loja e período.

### Sales Analytics

Permite:

- Analisar o desempenho comercial.
- Comparar receitas por período.
- Consultar resultados por loja.
- Avaliar o desempenho de produtos.
- Filtrar categorias.
- Explorar tabelas analíticas.

### Financial Analytics

Apresenta:

- Recebimentos brutos.
- Reembolsos.
- Recebimentos líquidos.
- Métodos de pagamento.
- Evolução temporal dos recebimentos.
- Filtros de loja, período e método de pagamento.

### Inventory Analytics

Permite:

- Consultar o saldo atual de estoque.
- Analisar estoques por loja.
- Filtrar produtos e categorias.
- Consultar movimentações.
- Acompanhar movimentações por período.

### Dimension History

Apresenta:

- Histórico de clientes, produtos e lojas.
- Total de versões dimensionais.
- Versões vigentes.
- Versões encerradas.
- Intervalos de validade.
- Atributos históricos.
- Filtros por entidade.

### Pipeline Monitoring

Apresenta:

- Resultado da última auditoria.
- Eventos válidos e tombstones.
- Checkpoints.
- Erros de ingestão.
- Distância de offsets.
- Cobertura de retenção.
- Latência observada.
- Informações do replication slot.
- Registros Silver.
- Tabelas Gold acessíveis.
- Histórico de execuções e duração do pipeline.

Os indicadores de monitoramento são derivados dos registros produzidos pelas execuções do pipeline. Não representam monitoramento contínuo em tempo real.

### Recursos Implementados

| Funcionalidade                 | Disponibilidade |
| ------------------------------ | --------------- |
| KPIs executivos                | Implementado    |
| Filtros por período            | Implementado    |
| Filtros por loja               | Implementado    |
| Filtros por categoria          | Implementado    |
| Análise comercial              | Implementado    |
| Análise financeira             | Implementado    |
| Análise de estoque             | Implementado    |
| Histórico SCD2                 | Implementado    |
| Monitoramento do pipeline      | Implementado    |
| Exportação CSV                 | Implementado    |
| Tema visual personalizado      | Implementado    |
| Consultas analíticas read-only | Implementado    |

### Evidências Visuais

As capturas reais do dashboard podem ser adicionadas ao diretório `docs/images/`.

<!--
Adicionar as imagens somente após incluir os respectivos arquivos no repositório.

### Executive Overview

![Executive Overview](docs/images/executive-overview.png)

### Sales Analytics

![Sales Analytics](docs/images/sales-analytics.png)

### Financial Analytics

![Financial Analytics](docs/images/financial-analytics.png)

### Inventory Analytics

![Inventory Analytics](docs/images/inventory-analytics.png)

### Dimension History

![Dimension History](docs/images/dimension-history.png)

### Pipeline Monitoring

![Pipeline Monitoring](docs/images/pipeline-monitoring.png)
-->

Documentação complementar: [Dashboard](docs/dashboard.md).

---

## 9. Qualidade e Integridade dos Dados

A qualidade dos dados é avaliada em diferentes etapas do pipeline.

### Bronze

- Validação da estrutura dos eventos.
- Preservação dos payloads originais.
- Verificação da identidade dos registros.
- Controle dos offsets.
- Registro de erros.
- Validação dos checkpoints.

### Silver

- Normalização de tipos.
- Tratamento das operações CDC.
- Verificação de duplicidades.
- Reconstrução do estado atual.
- Integridade referencial.
- Reconciliação com o OLTP.
- Rastreabilidade dos registros.
- Verificação de replay.

### Gold

- Testes de unicidade.
- Testes de valores obrigatórios.
- Testes de relacionamentos.
- Verificação dos modelos dimensionais.
- Validação de intervalos históricos.
- Reconciliação de indicadores comerciais e financeiros.

### Resultado da Validação Local

Validação consolidada em 28 de novembro de 2026:

| Verificação                     | Resultado |
| ------------------------------- | --------: |
| Eventos Bronze válidos          |       724 |
| Tombstones                      |         7 |
| Total de registros CDC          |       731 |
| Checkpoints                     |        11 |
| Erros de ingestão registrados   |         0 |
| Registros Silver                |       506 |
| Tabelas Gold acessíveis         |        15 |
| Versões dimensionais observadas |        58 |
| Reconciliações aprovadas        |       6/6 |

### Distribuição dos Registros Silver

| Entidade            | Registros |
| ------------------- | --------: |
| stores              |         4 |
| products            |        20 |
| customers           |        20 |
| sales               |        90 |
| sale_items          |        90 |
| payments            |        81 |
| returns             |        20 |
| return_items        |        20 |
| refunds             |        20 |
| inventory_movements |       141 |
| **Total**           |   **506** |

### Histórico Dimensional

| Entidade  | Versões |
| --------- | ------: |
| Lojas     |       4 |
| Produtos  |      20 |
| Clientes  |      34 |
| **Total** |  **58** |

### Reconciliação Comercial e Financeira

| Indicador             |      Resultado | Validação |
| --------------------- | -------------: | --------- |
| Receita bruta         |   R$ 16.865,54 | PASS      |
| Receita líquida       |   R$ 13.919,05 | PASS      |
| Recebimentos brutos   |   R$ 16.865,54 | PASS      |
| Reembolsos            |    R$ 2.946,49 | PASS      |
| Saldo de estoque      | 5.275 unidades | PASS      |
| Recebimentos líquidos |   R$ 13.919,05 | PASS      |

```text
GOLD RECONCILIATION: PASS
FINAL LOCAL AUDIT: PASS
```

Os resultados representam o estado observado durante a homologação local, não valores fixos ou continuamente atualizados.

---

## 10. Testes Automatizados

O projeto utiliza Pytest e dbt Tests para verificar diferentes componentes da plataforma.

### Testes Python

A suíte contempla verificações relacionadas a:

- Configuração do ambiente.
- Conectividade com PostgreSQL.
- Identidade do deployment.
- Execução de migrations.
- Integridade transacional.
- Operações comerciais.
- Change Data Capture.
- Validação dos eventos Bronze.
- Checkpoints e recuperação.
- Normalização Silver.
- Compatibilidade de schemas.
- Histórico dimensional.

### Resultado Final dos Testes Unitários

Validação realizada em 28 de novembro de 2026:

```text
43 passed in 0.16s
```

### Testes dbt

Os testes analíticos contemplam:

- Unicidade.
- Valores obrigatórios.
- Relacionamentos.
- Integridade dimensional.
- Histórico temporal.
- Cobertura e vínculos dos registros históricos.

Resultado observado durante a homologação avançada:

```text
PASS=46 WARN=0 ERROR=0 SKIP=0 TOTAL=46
```

O resultado corresponde a:

| Componente                   | Quantidade |
| ---------------------------- | ---------: |
| Modelos materializados       |         15 |
| Testes dbt aprovados         |         31 |
| Total de operações aprovadas |         46 |

### Executar os Testes Unitários

Na raiz do repositório:

```bash
python -m pytest tests/unit -q
```

### Verificar as Dependências

```bash
python -m pip check
```

### Validar a Gold

Com o ambiente analítico configurado:

```bash
python scripts/build_gold.py
```

### Executar a Auditoria Final

```bash
python scripts/audit_final.py
```

A suíte completa de integração exige a infraestrutura local provisionada.

Alguns testes de integração realizam alterações em dados sintéticos e reinicializam componentes CDC. Portanto, não devem ser tratados como operações exclusivamente de leitura.

---

## 11. CI/CD — GitHub Actions

O repositório utiliza GitHub Actions para integração contínua.

Workflow:

```text
.github/workflows/ci.yml
```

### Eventos de Execução

- Push.
- Pull requests.

### Etapas do Pipeline

1. Checkout do repositório.
2. Configuração do Python 3.14.
3. Instalação das dependências.
4. Verificação das dependências instaladas.
5. Compilação dos módulos Python.
6. Execução dos testes unitários.

### Evidência

| Propriedade          | Resultado   |
| -------------------- | ----------- |
| Workflow             | Unit checks |
| Commit de referência | 7c22359     |
| Branch               | main        |
| Resultado            | Sucesso     |
| Data                 | 28/11/2026  |

[Consultar execuções do GitHub Actions](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/actions)

O workflow de CI valida os componentes unitários do projeto.

A execução integrada de PostgreSQL, Kafka, Debezium, dbt, Airflow e Streamlit é homologada separadamente no ambiente local.

O projeto não implementa implantação automatizada em produção.

---

## 12. Ambiente de Desenvolvimento

O projeto foi desenvolvido e homologado em ambiente local.

| Componente          | Ambiente            |
| ------------------- | ------------------- |
| Sistema operacional | macOS               |
| Arquitetura         | Apple Silicon ARM64 |
| Python principal    | 3.14                |
| Python auxiliar     | 3.12                |
| Editor              | Visual Studio Code  |
| Containerização     | Docker Desktop      |
| Gerenciamento       | Docker Compose      |
| Banco de dados      | PostgreSQL          |
| Streaming           | Apache Kafka        |
| CDC                 | Debezium            |
| Transformações      | dbt Core            |
| Orquestração        | Apache Airflow      |
| Visualização        | Streamlit           |
| Versionamento       | Git e GitHub        |

### Serviços Locais

| Serviço              | Endereço              |
| -------------------- | --------------------- |
| PostgreSQL OLTP      | localhost:5433        |
| PostgreSQL Analytics | localhost:5434        |
| Apache Kafka         | localhost:9092        |
| Kafka Connect        | http://localhost:8083 |
| Apache Airflow       | http://localhost:8081 |
| Streamlit            | http://localhost:8501 |

### Ambientes Python

O projeto utiliza ambientes separados para reduzir conflitos de dependências.

```text
.venv/
.venv-airflow/
.venv-dashboard/
```

O ambiente Airflow containerizado possui dependências próprias.

Os ambientes virtuais locais não são versionados.

---

## 13. Como Reproduzir

### Pré-requisitos

- Git.
- Python 3.14.
- Python 3.12 para os componentes auxiliares.
- Docker Desktop.
- Docker Compose.
- Recursos locais suficientes para executar os serviços.
- Visual Studio Code ou editor equivalente.

> A instalação independente em um ambiente completamente novo ainda não foi homologada. Os procedimentos abaixo devem ser utilizados em conjunto com o runbook e a documentação de infraestrutura.

### 1. Clonar o Repositório

```bash
git clone https://github.com/rodrigodesouza7/retailone-data-integration-cdc.git

cd retailone-data-integration-cdc
```

Caso o repositório esteja privado, será necessário possuir autorização de acesso.

### 2. Criar o Ambiente Virtual

```bash
python3.14 -m venv .venv

source .venv/bin/activate
```

Instalar as dependências:

```bash
python -m pip install -r requirements.txt
```

Verificar as dependências:

```bash
python -m pip check
```

### 3. Configurar as Variáveis de Ambiente

Em uma instalação nova, criar os arquivos locais a partir dos templates:

```bash
cp -n .env.example .env

cp -n .env.identity.example .env.identity
```

Configurar os parâmetros e credenciais de acordo com a infraestrutura local.

Os identificadores de deployment devem corresponder aos clusters e ao stream efetivamente provisionados.

Não reutilizar indiscriminadamente identificadores de ambientes anteriores.

Nunca versionar credenciais reais.

### 4. Preparar a Infraestrutura

Os arquivos Docker Compose estão organizados em:

| Arquivo               | Finalidade                      |
| --------------------- | ------------------------------- |
| compose.yaml          | Infraestrutura PostgreSQL       |
| compose.cdc.yaml      | Kafka e Kafka Connect           |
| compose.recovery.yaml | Configuração de recuperação CDC |
| compose.airflow.yaml  | Ambiente Airflow                |

A preparação dos bancos, usuários, migrations, tópicos, conectores e identidades deve seguir a documentação operacional.

Consultar:

- [Release Runbook](docs/release-runbook.md)
- [CDC Contract](docs/cdc-contract.md)
- [Disaster Recovery](docs/disaster-recovery.md)

A configuração de recuperação não deve ser aplicada automaticamente sobre uma instalação nova ou sobre outro ambiente existente.

### 5. Gerar Dados Sintéticos

Após provisionar e validar o banco transacional, o gerador pode ser executado para criar operações comerciais de demonstração.

```bash
python scripts/generate_retail.py --sales 30 --seed 42
```

A execução gera um novo lote de dados e modifica o banco transacional.

Não executar repetidamente caso o objetivo seja preservar exatamente a base utilizada na homologação.

### 6. Executar o Pipeline Analítico

Com PostgreSQL, Kafka e Debezium provisionados, identidades configuradas e operações comerciais temporariamente pausadas:

```bash
python scripts/run_analytics.py
```

O pipeline integrado executa as etapas de ingestão, transformação, histórico dimensional, dbt, auditoria e observabilidade.

### 7. Executar as Etapas Individualmente

Ingestão Bronze:

```bash
python scripts/ingest_bronze.py
```

Reconstrução Silver:

```bash
python scripts/build_silver.py
```

Verificação por replay:

```bash
python scripts/build_silver.py --replay
```

Histórico dimensional:

```bash
python scripts/build_history.py
```

Transformações Gold:

```bash
python scripts/build_gold.py
```

Observabilidade:

```bash
python scripts/observe_pipeline.py
```

Auditoria:

```bash
python scripts/audit_final.py
```

A ingestão inicial requer procedimentos específicos de bootstrap e configuração dos checkpoints, descritos no runbook.

### 8. Configurar o Ambiente Analítico Auxiliar

```bash
bash scripts/setup_analytics.sh
```

O script prepara os ambientes auxiliares utilizados pelos componentes analíticos.

### 9. Executar o Apache Airflow

Com a infraestrutura principal em funcionamento:

```bash
bash scripts/start_airflow_docker.sh
```

Acessar:

[http://localhost:8081](http://localhost:8081)

Na interface do Airflow:

1. Autenticar-se com as credenciais locais.
2. Localizar a DAG RetailOne.
3. Ativar a DAG.
4. Acionar uma execução manual.
5. Acompanhar o status da tarefa.
6. Consultar os logs de processamento.

### 10. Executar o Dashboard

```bash
bash scripts/start_dashboard.sh
```

Acessar:

[http://localhost:8501](http://localhost:8501)

O dashboard utiliza os dados analíticos previamente processados e os resultados de auditoria disponíveis no ambiente local.

### 11. Executar os Testes Unitários

```bash
python -m pytest tests/unit -q
```

### 12. Executar a Auditoria Final

```bash
python scripts/audit_final.py
```

### 13. Executar a Validação Integrada

Somente no ambiente demonstrativo provisionado:

```bash
python scripts/validate_final.py
```

A validação integrada pode criar e remover registros sintéticos de teste, reinicializar o Kafka Connect e reconstruir camadas analíticas.

Não executar contra sistemas de produção.

### 14. Preservação do Ambiente

Os bancos de dados e o Kafka utilizam armazenamento persistente.

A interrupção dos serviços não deve envolver exclusão de volumes.

Antes de qualquer operação de manutenção ou recuperação, consultar o runbook e verificar a disponibilidade de backups.

---

## 14. Estrutura do Projeto

```text
retailone-data-integration-cdc/
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── .streamlit/
│   └── config.toml
│
├── dashboard/
│   └── app.py
│
├── dbt/
│   ├── config/
│   │   └── profiles.yml.example
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── tests/
│   └── dbt_project.yml
│
├── docs/
│   ├── advanced-airflow-validation.md
│   ├── advanced-validation.md
│   ├── airflow-docker.md
│   ├── airflow-validation.md
│   ├── analytics-orchestration.md
│   ├── cdc-contract.md
│   ├── dashboard.md
│   ├── disaster-recovery.md
│   ├── final-validation.md
│   └── release-runbook.md
│
├── infrastructure/
│   ├── airflow/
│   │   ├── Dockerfile
│   │   ├── entrypoint.sh
│   │   └── requirements-pipeline.txt
│   └── debezium/
│       └── retailone-postgres-v2.json
│
├── orchestration/
│   └── dags/
│       └── retailone.py
│
├── scripts/
│   ├── audit_final.py
│   ├── backup_databases.py
│   ├── build_gold.py
│   ├── build_history.py
│   ├── build_silver.py
│   ├── generate_retail.py
│   ├── ingest_bronze.py
│   ├── migrate.py
│   ├── observe_pipeline.py
│   ├── reconcile_gold.py
│   ├── restore_retailone.py
│   ├── run_analytics.py
│   ├── setup_analytics.sh
│   ├── start_airflow.sh
│   ├── start_airflow_docker.sh
│   ├── start_dashboard.sh
│   ├── validate_advanced.py
│   └── validate_final.py
│
├── sql/
│   └── migrations/
│       ├── oltp/
│       └── analytics/
│
├── src/
│   └── retail_data/
│       ├── bronze/
│       ├── common/
│       └── silver/
│
├── tests/
│   ├── unit/
│   └── integration/
│
├── .env.example
├── .env.identity.example
├── .gitignore
├── CHANGELOG.md
├── compose.yaml
├── compose.cdc.yaml
├── compose.recovery.yaml
├── compose.airflow.yaml
├── requirements.txt
└── README.md
```

A estrutura apresenta os principais componentes do projeto, não uma listagem exaustiva de todos os arquivos.

---

## 15. Segurança e Boas Práticas

O projeto utiliza práticas de segurança proporcionais ao ambiente demonstrativo.

### Credenciais

As credenciais são configuradas por variáveis de ambiente.

Os arquivos privados incluem:

- `.env`
- `.env.identity`
- `.streamlit/secrets.toml`
- `profiles.yml`

Esses arquivos não devem ser versionados.

### Role-Based Access Control — RBAC

A plataforma utiliza usuários e permissões separados para responsabilidades operacionais.

| Responsabilidade | Finalidade                |
| ---------------- | ------------------------- |
| Administração    | Configuração e migrations |
| Aplicação        | Operações comerciais      |
| CDC              | Replicação lógica         |
| Ingestão         | Persistência Bronze       |
| Transformação    | Processamento analítico   |
| Read-only        | Consultas e visualização  |

O modelo busca limitar permissões de acordo com as responsabilidades de cada componente.

### Isolamento

- Bancos OLTP e Analytics separados.
- Serviços locais com portas vinculadas ao ambiente de desenvolvimento.
- Ambientes virtuais independentes.
- Infraestrutura containerizada.
- Identidades de origem e stream explícitas.
- Separação dos metadados do Airflow.

### Integridade e Rastreabilidade

- Chaves primárias UUID.
- Integridade referencial.
- Constraints de banco de dados.
- Operações transacionais.
- Hashes de payloads.
- Checkpoints duráveis.
- Registro de erros.
- Lineage dos registros.
- Histórico dimensional.
- Reconciliação entre camadas.

### Proteção do Repositório

O `.gitignore` protege:

- Credenciais.
- Ambientes virtuais.
- Caches.
- Artefatos dbt.
- Arquivos de runtime.
- Bancos SQLite locais.
- Backups e dumps.
- Arquivos temporários do sistema operacional.

A auditoria por nomes de arquivos no histórico Git não identificou arquivos confidenciais correspondentes aos padrões pesquisados.

Essa verificação não substitui uma análise completa de segredos incorporados ao conteúdo do código.

### Backup e Recuperação

O projeto possui procedimentos de backup PostgreSQL e recuperação de dados a partir de eventos CDC preservados.

A recuperação das entidades comerciais foi demonstrada durante um incidente local documentado.

A integridade dos arquivos de backup foi verificada. Entretanto, a restauração integral dos dumps PostgreSQL não foi homologada.

### Privacidade

A base comercial utilizada no projeto é sintética.

Não são utilizados registros reais de clientes ou transações de empresas.

---

## 16. Aprendizados Técnicos

### Engenharia de Dados

- Integração orientada a eventos.
- Change Data Capture.
- Replicação lógica PostgreSQL.
- Apache Kafka e Kafka Connect.
- Processamento de eventos Debezium.
- Arquitetura Medallion.
- Persistência de eventos originais.
- Normalização de dados.
- Processamento com checkpoints.
- Idempotência.
- Reconciliação e reprocessamento.
- Recuperação controlada de falhas.

### Arquitetura e Modelagem de Dados

- Separação OLTP e Analytics.
- Modelagem relacional.
- Modelagem dimensional.
- Dimensões e tabelas fato.
- Data marts.
- Slowly Changing Dimensions.
- Histórico temporal.
- Lineage.
- Controle de identidade da origem.
- Integridade referencial.

### Analytics Engineering

- Desenvolvimento de modelos dbt.
- Organização de staging e marts.
- Testes de qualidade.
- Transformações SQL.
- Definição de granularidade.
- Reconciliação de indicadores.
- Documentação das regras de negócio.

### Business Intelligence

- Definição de indicadores comerciais.
- Análise de receitas.
- Análise financeira.
- Análise de estoques.
- Análise temporal.
- Desenvolvimento de dashboards.
- Filtros analíticos.
- Exportação de dados.
- Interpretação de indicadores.

### DevOps e DataOps

- Containerização com Docker.
- Gerenciamento com Docker Compose.
- Orquestração com Apache Airflow.
- Integração contínua.
- Testes automatizados.
- Observabilidade.
- Gerenciamento de dependências.
- Versionamento com Git e GitHub.
- Documentação operacional.
- Publicação de releases.

### Segurança e Confiabilidade

- Controle de acesso baseado em responsabilidades.
- Separação de credenciais.
- Validação de entradas.
- Persistência transacional.
- Controle de concorrência.
- Recuperação de processamento.
- Backup de bancos de dados.
- Proteção de artefatos locais.

---

## 17. Resultados e Evidências

### Resultados Técnicos

| Componente                | Evidência                                  |
| ------------------------- | ------------------------------------------ |
| Infraestrutura PostgreSQL | Validada localmente                        |
| Change Data Capture       | Captura de operações demonstrada           |
| Apache Kafka              | Transporte de eventos validado             |
| Bronze                    | Ingestão e checkpoints validados           |
| Silver                    | Reconstrução e replay validados            |
| Gold                      | 15 tabelas analíticas acessíveis           |
| SCD Type 2                | 58 versões dimensionais observadas         |
| Schema compatibility      | Testes unitários aprovados                 |
| Recuperação               | Cenário controlado validado                |
| Airflow                   | Execuções locais bem-sucedidas             |
| Dashboard                 | Seis páginas funcionais                    |
| Testes Python             | 43 testes unitários aprovados              |
| Testes dbt                | 31 testes aprovados                        |
| Reconciliação             | 6 indicadores aprovados                    |
| GitHub Actions            | Workflow aprovado na referência da release |
| Auditoria final           | PASS                                       |

### Resultados Analíticos

A plataforma permite:

- Acompanhar o desempenho comercial por loja.
- Avaliar receitas por período.
- Identificar produtos com maior receita.
- Consultar vendas concluídas e canceladas.
- Analisar devoluções e reembolsos.
- Avaliar métodos de pagamento.
- Consultar posições de estoque.
- Analisar alterações históricas de entidades.
- Acompanhar indicadores de qualidade e processamento.

### Evolução das Releases

| Versão | Escopo                                                                                         |
| ------ | ---------------------------------------------------------------------------------------------- |
| v1.0.0 | Plataforma CDC e arquitetura Medallion homologadas localmente                                  |
| v2.0.0 | Airflow, SCD2, observabilidade, recuperação controlada, dados temporais e dashboard definitivo |

### Principais Marcos de Versionamento

| Commit  | Entrega                               |
| ------- | ------------------------------------- |
| 66d1296 | Local Portfolio Release               |
| 7b004aa | Airflow e orquestração                |
| 890a95d | Funcionalidades avançadas             |
| 8418ecf | Dashboard analítico                   |
| 145216e | Proteção do repositório               |
| 7c22359 | Documentação técnica da release final |

### Documentação e Evidências

- [Changelog](CHANGELOG.md)
- [Validação Final](docs/final-validation.md)
- [Release Runbook](docs/release-runbook.md)
- [Contrato CDC](docs/cdc-contract.md)
- [Disaster Recovery](docs/disaster-recovery.md)
- [Validação Avançada](docs/advanced-validation.md)
- [Dashboard](docs/dashboard.md)
- [GitHub Actions](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/actions)
- [Release v2.0.0](https://github.com/rodrigodesouza7/retailone-data-integration-cdc/releases/tag/v2.0.0)

### Interpretação dos Resultados

Os resultados demonstram o funcionamento técnico da plataforma no ambiente homologado.

Não comprovam ganhos financeiros, redução de custos, desempenho em escala empresarial ou melhorias operacionais em uma organização real.

---

## 18. Status do Projeto

**Versão:** v2.0.0 — Final Portfolio Release

**Status:** concluído no escopo demonstrativo local.

**Data de conclusão técnica:** 28 de novembro de 2026.

| Componente                 | Status                        |
| -------------------------- | ----------------------------- |
| Planejamento e arquitetura | Concluído                     |
| Infraestrutura PostgreSQL  | Validada                      |
| Modelo transacional        | Implementado                  |
| Dados sintéticos           | Implementados                 |
| Apache Kafka               | Validado                      |
| Debezium CDC               | Validado                      |
| Bronze                     | Validada                      |
| Silver                     | Validada                      |
| Gold                       | Validada                      |
| dbt                        | Validado                      |
| SCD Type 2                 | Validado localmente           |
| Compatibilidade de schemas | Validada por testes unitários |
| Recuperação controlada     | Validada                      |
| Observabilidade            | Implementada                  |
| Apache Airflow             | Validado localmente           |
| Dashboard Streamlit        | Validado localmente           |
| Testes automatizados       | Aprovados                     |
| GitHub Actions             | Aprovado na release           |
| Documentação técnica       | Concluída                     |
| Release v2.0.0             | Publicada                     |

### Limitações Conhecidas

- Infraestrutura Kafka com um único broker.
- Uma partição por tópico CDC.
- Ausência de alta disponibilidade distribuída.
- Ingestão Bronze executada em lotes delimitados.
- Reconstrução integral das camadas Silver e Gold.
- Ausência de publicação atômica entre todos os modelos Gold.
- Orquestração Airflow com acionamento manual.
- Airflow demonstrativo utilizando SQLite e SequentialExecutor.
- Observabilidade baseada nas execuções do pipeline.
- Ausência de monitoramento contínuo.
- Histórico SCD2 limitado aos eventos disponíveis.
- Evolução real de DDL não homologada.
- Restauração integral de backups não homologada.
- Instalação independente em ambiente novo não homologada.
- Ausência de testes de carga em escala empresarial.
- Ausência de garantia de exactly-once de ponta a ponta.
- Ausência de SLA de produção.

Essas limitações delimitam o escopo da implementação e não devem ser interpretadas como funcionalidades validadas.

### Possibilidades de Evolução

Futuras versões poderiam contemplar:

- Kafka com múltiplos brokers e partições.
- Processamento analítico incremental.
- Schema Registry.
- Monitoramento contínuo com Prometheus e Grafana.
- Orquestração distribuída.
- Infraestrutura Cloud.
- Testes automatizados de disaster recovery.
- Testes de desempenho e escalabilidade.
- Publicação analítica com mecanismos de consistência entre modelos.

Essas possibilidades não integram a release v2.0.0.

---

## 19. Sobre o Autor

**Rodrigo de Souza Silva**

Profissional de Tecnologia da Informação, com formação em Sistemas de Informação e pós-graduação em Data Science, Machine Learning e Inteligência Artificial.

Interesses e áreas de desenvolvimento profissional:

- Engenharia de Dados.
- Arquitetura de Dados.
- Analytics Engineering.
- Business Intelligence.
- Ciência de Dados.
- Machine Learning.
- Inteligência Artificial.

O RetailOne integra um portfólio pessoal de projetos práticos voltados à aplicação de conceitos de Engenharia de Dados, integração de sistemas, arquitetura analítica e confiabilidade de pipelines.

- GitHub: [rodrigodesouza7](https://github.com/rodrigodesouza7)
- LinkedIn: [rodrigodesouzasilva](https://www.linkedin.com/in/rodrigodesouzasilva/)

---

## 20. Licença

Copyright © 2026 Rodrigo de Souza Silva.

Os termos de licenciamento serão definidos em arquivo `LICENSE` específico do repositório.

A disponibilização do código não implica, por si só, autorização irrestrita de uso, modificação ou redistribuição.

---

**RetailOne — Retail Data Integration & CDC Platform**

Projeto demonstrativo de Engenharia de Dados, Change Data Capture, Analytics Engineering, Business Intelligence e DataOps.

**Final Portfolio Release — v2.0.0**
