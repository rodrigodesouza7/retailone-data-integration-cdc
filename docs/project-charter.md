# Project Charter — Retail Data Integration & CDC Platform

## 1. Identificação do projeto

| Informação              | Descrição                                            |
| ----------------------- | ---------------------------------------------------- |
| Projeto                 | Retail Data Integration & CDC Platform               |
| Empresa fictícia        | RetailOne                                            |
| Segmento                | Varejo omnichannel                                   |
| Repositório             | retail-data-integration-platform                     |
| Versão do documento | 1.0.0 |
| Versão planejada        | 1.0.0                                                |
| Documento de referência | Documento Mestre de Planejamento Técnico v1.0        |
| Categoria               | Engenharia de Dados                                  |
| Natureza                | Projeto pessoal de portfólio e aprendizagem aplicada |
| Status                  | Em desenvolvimento                                   |

## 2. Contexto de negócio

A RetailOne é uma empresa varejista fictícia que opera por meio
de lojas físicas e canais digitais.

A integração inadequada entre sistemas operacionais e analíticos
pode comprometer a consistência das informações relacionadas a
vendas, pagamentos, produtos e estoque.

Alterações operacionais não propagadas corretamente podem
resultar em divergências de estoque, indicadores financeiros
incorretos e perda de rastreabilidade.

## 3. Problema de negócio

Desenvolver uma solução capaz de integrar alterações de dados
operacionais ao ambiente analítico de maneira contínua,
consistente, rastreável e recuperável.

O problema central não se limita à disponibilidade dos dados,
mas envolve a confiabilidade de todo o processo de integração.

## 4. Objetivo geral

Construir uma plataforma reproduzível de Engenharia de Dados
para integração de operações varejistas utilizando Change Data
Capture (CDC), processamento de eventos, armazenamento
analítico e mecanismos de qualidade e confiabilidade.

## 5. Objetivos específicos

- Gerar dados sintéticos representativos de operações varejistas.
- Implementar um banco de dados transacional PostgreSQL.
- Capturar alterações por meio do WAL lógico do PostgreSQL.
- Executar snapshot inicial e captura contínua com Debezium.
- Transportar eventos utilizando Apache Kafka em modo KRaft.
- Desenvolver um consumidor Python idempotente.
- Preservar eventos brutos e metadados de rastreabilidade.
- Implementar as camadas Bronze, Silver e Gold.
- Desenvolver transformações e modelos analíticos com SQL e dbt.
- Implementar mecanismos de reconciliação e qualidade de dados.
- Demonstrar recuperação após falhas e reprocessamento.
- Automatizar testes e verificações com GitHub Actions.
- Documentar arquitetura, decisões, limitações e resultados.

## 6. Escopo da versão 1.0

### 6.1. Escopo funcional

A plataforma contemplará os seguintes domínios:

- Lojas físicas e canais digitais.
- Produtos.
- Clientes fictícios.
- Vendas.
- Itens de venda.
- Pagamentos.
- Devoluções (`returns`, `return_items`).
- Estornos (`refunds`).
- Movimentações de estoque.

### 6.2. Escopo técnico

- PostgreSQL OLTP.
- PostgreSQL Analytics.
- Python e Faker.
- Debezium PostgreSQL Connector.
- Apache Kafka KRaft.
- Change Data Capture baseado em WAL.
- Processamento idempotente.
- Arquitetura Bronze, Silver e Gold.
- SQL e dbt Core.
- Docker e Docker Compose.
- pytest e testes dbt.
- Observabilidade básica.
- Git e GitHub Actions.
- Documentação técnica.

## 7. Fora do escopo obrigatório

As seguintes tecnologias e funcionalidades não são obrigatórias
para a versão 1.0:

- Integração com sistemas ERP reais.
- Processamento de dados pessoais reais.
- Infraestrutura em nuvem pública.
- Kubernetes.
- Apache Spark e processamento distribuído.
- Apache Airflow.
- Power BI.
- Machine Learning e previsão de demanda.
- Inteligência Artificial generativa.
- Microsserviços de produção.

Esses componentes poderão ser avaliados como extensões futuras,
após a validação da arquitetura principal.

## 8. Arquitetura de referência

```mermaid
flowchart TD
    A[Synthetic Data Generator]
    B[PostgreSQL OLTP]
    C[Debezium CDC]
    D[Apache Kafka KRaft]
    E[Python Consumer]
    F[PostgreSQL Bronze]
    G[PostgreSQL Silver]
    H[PostgreSQL Gold]
    I[Business Analytics]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F -->|SQL / dbt| G
    G -->|SQL / dbt| H
    H --> I
```

## 9. Entregáveis

| ID     | Entregável                                  |
| ------ | ------------------------------------------- |
| DEL-01 | Requisitos, regras de negócio e arquitetura |
| DEL-02 | Modelo de dados e contratos CDC             |
| DEL-03 | Infraestrutura local reproduzível           |
| DEL-04 | Banco operacional e migrations              |
| DEL-05 | Gerador de dados sintéticos                 |
| DEL-06 | Pipeline CDC com Kafka e Debezium           |
| DEL-07 | Consumidor Python idempotente               |
| DEL-08 | Camadas analíticas e modelos dbt            |
| DEL-09 | Testes, reconciliação e observabilidade     |
| DEL-10 | Documentação, demonstração e release v1.0   |

## 10. Ambiente de desenvolvimento

| Componente          | Configuração inicial |
| ------------------- | -------------------- |
| Hardware            | MacBook Air M1       |
| Arquitetura         | ARM64                |
| Memória física      | 8 GiB                |
| Sistema operacional | macOS                |
| IDE                 | Visual Studio Code   |
| Cliente SQL         | DBeaver              |
| Python              | 3.14.3               |
| Docker Engine       | 29.4.3               |
| Docker Compose      | 5.1.4                |
| Git                 | 2.53.0               |
| dbt Core            | 1.12.7               |
| dbt PostgreSQL      | 1.11.0               |

As versões dos serviços de infraestrutura serão definidas
e validadas antes da respectiva implementação.

## 11. Restrições

- Execução prioritariamente local.
- Compatibilidade com arquitetura ARM64.
- Recursos computacionais limitados.
- Utilização exclusiva de dados sintéticos.
- Ausência de credenciais no controle de versão.
- Dependências e configurações reproduzíveis.
- Implementação incremental.
- Ausência de custos obrigatórios com serviços em nuvem.

## 12. Critérios de sucesso

| Critério          | Meta de aceitação                                               |
| ----------------- | --------------------------------------------------------------- |
| Correção          | Zero divergências em cenários determinísticos após convergência |
| Idempotência      | Reentrega sem duplicação indevida de efeitos                    |
| Recuperação       | Retomada após falhas sem perda demonstrada                      |
| Rastreabilidade   | Origem, operação e posição identificáveis                       |
| Qualidade         | Integridade, validação e reconciliação dos dados                |
| Latência          | Medição p50/p95, com referência exploratória de até 5 minutos   |
| Segurança         | Ausência de credenciais versionadas e exposição desnecessária   |
| Reprodutibilidade | Instalação documentada, versões fixadas e dados determinísticos |
| Testabilidade     | Execução documentada dos testes obrigatórios                    |

As metas representam critérios de aceitação planejados,
não resultados previamente alcançados.

## 13. Riscos

| ID      | Risco                                  | Mitigação                                   |
| ------- | -------------------------------------- | ------------------------------------------- |
| RISK-01 | Incompatibilidade ARM64                | Validação de imagens e smoke tests          |
| RISK-02 | Consumo excessivo de recursos          | Limites de memória e execução incremental   |
| RISK-03 | Perda ou duplicação de eventos         | Idempotência, checkpoints e reconciliação   |
| RISK-04 | Crescimento do WAL e retenção          | Monitoramento de slots, lag e armazenamento |
| RISK-05 | Indicadores incorretos                 | Regras de negócio e contratos de métricas   |
| RISK-06 | Eventos fora de ordem                  | Controle de ordenação e posição por chave   |
| RISK-07 | Complexidade excessiva                 | Controle de escopo da versão 1.0            |
| RISK-08 | Dados sintéticos pouco representativos | Seed determinística e cenários adversos     |

## 14. Roadmap

| Fase       | Descrição                             | Status             |
| ---------- | ------------------------------------- | ------------------ |
| Preparação | Configuração preliminar do ambiente   | Concluída          |
| 1          | Arquitetura, requisitos e modelagem   | Em desenvolvimento |
| 2          | Setup e infraestrutura                | Planejada          |
| 3          | Banco operacional e geração de dados  | Planejada          |
| 4          | CDC, Kafka e Debezium                 | Planejada          |
| 5          | Analytics e transformações            | Planejada          |
| 6          | Qualidade, segurança e confiabilidade | Planejada          |
| 7          | Demonstração e validação de negócio   | Planejada          |
| 8          | Documentação e publicação             | Planejada          |

## 15. Aplicação acadêmica e profissional

O projeto tem como finalidade consolidar conhecimentos
de Sistemas de Informação, Engenharia de Dados, Arquitetura
de Dados, Bancos de Dados, Engenharia de Software, Business
Intelligence, Ciência de Dados e DevOps.

A metodologia de desenvolvimento será baseada em:

Conceito → Exercício → Implementação → Teste → Evidência → Documentação.

O projeto constitui uma iniciativa pessoal de aprendizagem
aplicada e portfólio, não uma experiência profissional remunerada.

## 16. Controle de mudanças

Alterações relevantes de arquitetura, tecnologias, escopo
ou regras de negócio deverão ser justificadas e documentadas.

As decisões arquiteturais serão registradas por meio de
Architecture Decision Records (ADRs).

A implementação deverá preservar a rastreabilidade entre
requisitos, decisões, código, testes e evidências.

## 17. Referência principal

Retail Data Integration & CDC Platform.

Documento Mestre de Planejamento Técnico.

Versão 1.0 — 23 de novembro de 2026.

## Baseline consolidation — 2026-11-24

Versão documental 1.0.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
