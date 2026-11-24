# ADR-001 — Docker Compose for Local Infrastructure

## 1. Document Control

| Informação       | Descrição                              |
| ---------------- | -------------------------------------- |
| Identificador    | ADR-001                                |
| Projeto          | Retail Data Integration & CDC Platform |
| Empresa fictícia | RetailOne                              |
| Versão           | 0.2.0                                  |
| Data             | 2026-11-24                             |
| Categoria        | Infrastructure and Deployment          |
| Status           | Approved — Pending Implementation              |
| Implementação    | Not Started                            |

## 2. Context

A RetailOne necessita de uma infraestrutura local capaz de
executar serviços de armazenamento, integração e processamento
de dados de maneira isolada, organizada e reproduzível.

A plataforma utilizará PostgreSQL, Apache Kafka, Debezium,
Python e dbt para implementar um fluxo de integração baseado
em Change Data Capture (CDC).

A infraestrutura deverá permitir a inicialização, interrupção,
reinicialização e recuperação controlada dos serviços.

O ambiente de desenvolvimento possui recursos computacionais
limitados, tornando necessária uma estratégia de implantação
incremental.

## 3. Development Environment

| Recurso              | Configuração verificada na preparação |
| -------------------- | ------------------------------------- |
| Equipamento          | MacBook Air M1                        |
| Arquitetura          | ARM64 / aarch64                       |
| Memória física       | 8 GiB                                 |
| Memória da VM Docker | 3.83 GiB                              |
| Docker Desktop       | 4.74.0                                |
| Docker Engine        | 29.4.3                                |
| Docker Compose       | 5.1.4                                 |
| Python               | 3.14.3                                |
| Git                  | 2.53.0                                |
| IDE                  | Visual Studio Code                    |
| Database Client      | DBeaver                               |

As configurações representam o ambiente observado durante
a preparação preliminar e poderão ser atualizadas mediante
nova verificação.

A compatibilidade das imagens dos serviços com ARM64
ainda deverá ser validada.

## 4. Decision Drivers

- Reprodutibilidade do ambiente.
- Isolamento entre serviços.
- Compatibilidade com ARM64.
- Controle do consumo de memória, CPU e armazenamento.
- Persistência dos dados.
- Facilidade de configuração e manutenção.
- Segurança das credenciais.
- Redução de dependências externas.
- Suporte a testes de integração.
- Portabilidade para outros ambientes de desenvolvimento.

## 5. Alternatives Considered

### 5.1 Native Installation

Instalar PostgreSQL, Kafka e Debezium diretamente
no sistema operacional.

Advantages:

- Menor overhead de virtualização.
- Acesso direto aos processos locais.
- Possibilidade de menor consumo de recursos.

Disadvantages:

- Maior dependência do sistema operacional.
- Possíveis conflitos entre versões.
- Configuração e remoção mais trabalhosas.
- Menor isolamento entre componentes.
- Maior dificuldade de reprodução do ambiente.

### 5.2 Docker Compose

Definir e executar os serviços da plataforma por meio
de containers e configuração declarativa.

Advantages:

- Configuração centralizada e versionável.
- Isolamento dos serviços.
- Gerenciamento de redes e volumes.
- Inicialização e interrupção controladas.
- Facilidade de reprodução do ambiente.
- Implantação incremental.

Disadvantages:

- Overhead da virtualização no macOS.
- Dependência do Docker Engine.
- Consumo adicional de memória e armazenamento.
- Necessidade de validar imagens ARM64.
- Ausência de alta disponibilidade automática.

### 5.3 Kubernetes

Utilizar uma plataforma de orquestração de containers
para gerenciar os serviços da RetailOne.

Advantages:

- Recursos avançados de orquestração.
- Escalabilidade horizontal.
- Mecanismos de recuperação e gerenciamento declarativo.
- Aplicabilidade em ambientes distribuídos.

Disadvantages:

- Maior complexidade operacional.
- Consumo adicional de recursos.
- Maior esforço de configuração e manutenção.
- Complexidade desproporcional ao escopo local da v1.0.

## 6. Decision

A decisão aprovada é utilizar Docker Compose como
mecanismo de provisionamento e gerenciamento da
infraestrutura local da RetailOne.

Os serviços de infraestrutura serão definidos em
`compose.yaml`, localizado na raiz do repositório.

A implantação será incremental, começando pelos bancos
PostgreSQL e adicionando posteriormente os componentes
de CDC e streaming.

A execução inicial dos processos Python e dbt no host,
por meio do ambiente virtual existente, será adotada
como estratégia proposta para reduzir a pressão sobre
os recursos da máquina.

A containerização desses processos poderá ser avaliada
posteriormente, mediante justificativa técnica.

Docker Compose não será utilizado como orquestrador
de pipelines de dados ou agendador de transformações.

## 7. Planned Services

| Componente               | Responsabilidade                  | Execução planejada |
| ------------------------ | --------------------------------- | ------------------ |
| PostgreSQL OLTP          | Banco operacional                 | Container          |
| PostgreSQL Analytics     | Armazenamento analítico           | Container          |
| Apache Kafka             | Transporte de eventos             | Container          |
| Debezium / Kafka Connect | Captura de alterações             | Container          |
| Python Data Generator    | Geração de dados sintéticos       | Host               |
| Python Consumer          | Consumo e persistência de eventos | Host               |
| dbt Core                 | Transformações analíticas         | Host               |
| DBeaver                  | Administração e consultas SQL     | Host               |

Os nomes definitivos dos serviços, versões das imagens,
portas e parâmetros de configuração serão definidos
durante a implementação.

## 8. Deployment Architecture

```mermaid
flowchart TD
    subgraph HOST["macOS Host"]
        GEN["Python Data Generator"]
        CON["Python Consumer"]
        DBT["dbt Core"]
        DBV["DBeaver"]
    end

    subgraph DOCKER["Docker Compose Environment"]
        OLTP["PostgreSQL OLTP"]
        CDC["Debezium / Kafka Connect"]
        KAFKA["Apache Kafka - KRaft"]
        ANALYTICS["PostgreSQL Analytics"]

        OLTP -->|Logical WAL| CDC
        CDC -->|CDC Events| KAFKA
    end

    GEN -->|SQL Transactions| OLTP
    KAFKA -->|Event Consumption| CON
    CON -->|Durable Persistence| ANALYTICS
    DBT -->|SQL Transformations| ANALYTICS
    DBV --> OLTP
    DBV --> ANALYTICS
```

O diagrama representa a arquitetura planejada,
não uma infraestrutura já implantada.

A comunicação entre o host e os containers dependerá
da configuração adequada das portas e dos listeners.

## 9. Deployment Strategy

### 9.1 Stage 1 — Database Infrastructure

- Provisionar PostgreSQL OLTP.
- Provisionar PostgreSQL Analytics.
- Configurar volumes independentes.
- Configurar conectividade local.
- Implementar health checks.
- Executar migrations.
- Validar conectividade e persistência.

### 9.2 Stage 2 — Operational Workload

- Executar o gerador Python.
- Carregar dados sintéticos determinísticos.
- Validar integridade referencial.
- Executar cenários de mutação operacional.

### 9.3 Stage 3 — CDC Infrastructure

- Provisionar Apache Kafka em modo KRaft.
- Provisionar Debezium / Kafka Connect.
- Configurar replicação lógica no PostgreSQL.
- Configurar o conector CDC.
- Validar snapshot inicial e alterações.

### 9.4 Stage 4 — Analytical Processing

- Executar o consumidor Python.
- Persistir eventos na camada Bronze.
- Executar transformações SQL e dbt.
- Validar as camadas Silver e Gold.
- Executar testes e reconciliação.

## 10. Networking

Os containers utilizarão redes gerenciadas pelo
Docker Compose.

A comunicação entre containers deverá utilizar
os nomes dos serviços definidos na configuração.

As portas necessárias para acesso pelo host deverão
ser publicadas preferencialmente na interface local
de loopback.

Os listeners internos e externos do Kafka deverão
ser configurados de acordo com a localização dos clientes.

A publicação de portas será limitada aos serviços
que realmente necessitem de acesso externo à rede Docker.

As portas definitivas permanecem pendentes de definição.

## 11. Data Persistence

Volumes nomeados serão utilizados para preservar
os dados que necessitam sobreviver à recriação
dos containers.

| Componente           | Persistência planejada                          |
| -------------------- | ----------------------------------------------- |
| PostgreSQL OLTP      | Volume independente                             |
| PostgreSQL Analytics | Volume independente                             |
| Apache Kafka         | Volume para logs e metadados                    |
| Kafka Connect        | Estado distribuído em tópicos internos do Kafka |

A persistência dos volumes não substitui uma
estratégia de backup e recuperação.

A remoção de volumes deverá ocorrer exclusivamente
em procedimentos controlados e documentados.

Volumes existentes de outros projetos não deverão
ser modificados ou removidos.

## 12. Health Checks and Dependencies

Os serviços deverão possuir verificações de saúde
adequadas às suas responsabilidades.

A inicialização dos componentes dependentes deverá
considerar a disponibilidade efetiva dos serviços.

A configuração de dependências no Docker Compose
não substitui mecanismos de retry e tratamento
de falhas nas aplicações.

A prontidão do Kafka Connect não comprova que
o conector Debezium esteja operacional.

O estado do conector e de suas tasks deverá ser
verificado separadamente.

## 13. Security

- Utilizar variáveis de ambiente para configuração.
- Manter credenciais reais fora do Git.
- Disponibilizar `.env.example` sem segredos.
- Restringir portas publicadas.
- Utilizar usuários de banco com privilégios adequados.
- Separar credenciais operacionais e de replicação.
- Utilizar exclusivamente dados sintéticos.
- Revisar arquivos e logs antes da publicação.
- Não executar serviços privilegiados sem necessidade.

## 14. Resource Management

O ambiente deverá respeitar os recursos disponíveis
no MacBook Air M1.

A implantação será realizada progressivamente para
identificar problemas de consumo e compatibilidade.

Serão avaliados:

- Consumo de memória por container.
- Utilização de CPU.
- Espaço ocupado por imagens e volumes.
- Crescimento do WAL.
- Retenção de eventos Kafka.
- Configuração de memória dos processos JVM.
- Estabilidade durante testes de integração.

Os limites definitivos serão estabelecidos com base
em medições realizadas durante a implementação.

Não serão declaradas metas de desempenho como
resultados comprovados antes da execução dos testes.

## 15. Consequences

### 15.1 Positive Consequences

- Infraestrutura reproduzível.
- Configuração versionada.
- Isolamento dos componentes.
- Maior facilidade de manutenção.
- Implantação incremental.
- Suporte a testes de recuperação.
- Menor dependência de serviços externos.

### 15.2 Negative Consequences

- Dependência do Docker Engine.
- Overhead de virtualização.
- Consumo adicional de recursos.
- Necessidade de gerenciamento de volumes.
- Necessidade de validação de imagens ARM64.
- Ausência de alta disponibilidade na topologia local.

## 16. Risks and Mitigations

| Risco                        | Mitigação planejada                                 |
| ---------------------------- | --------------------------------------------------- |
| Incompatibilidade ARM64      | Inspecionar imagens e executar smoke tests          |
| Memória insuficiente         | Implantação incremental e ajuste de recursos        |
| Crescimento do armazenamento | Monitoramento de volumes, WAL e retenção            |
| Perda de dados persistentes  | Volumes independentes e backup controlado           |
| Conflito de portas           | Verificar disponibilidade antes da implantação      |
| Exposição de credenciais     | Variáveis de ambiente e revisão do Git              |
| Falha de inicialização       | Health checks, logs e retries                       |
| Falha de serviço único       | Testes de recuperação e documentação das limitações |

## 17. Validation Criteria

| ID     | Critério de validação                 | Status  |
| ------ | ------------------------------------- | ------- |
| VC-001 | Validar sintaxe do compose.yaml       | Pending |
| VC-002 | Verificar compatibilidade ARM64       | Pending |
| VC-003 | Inicializar os bancos PostgreSQL      | Pending |
| VC-004 | Validar health checks                 | Pending |
| VC-005 | Validar conectividade SQL             | Pending |
| VC-006 | Validar persistência após recriação   | Pending |
| VC-007 | Inicializar Kafka e Kafka Connect     | Pending |
| VC-008 | Validar conectividade entre serviços  | Pending |
| VC-009 | Medir consumo de recursos             | Pending |
| VC-010 | Verificar ausência de segredos no Git | Pending |
| VC-011 | Reproduzir a implantação documentada  | Pending |
| VC-012 | Validar recuperação controlada        | Pending |

Nenhum desses critérios foi executado durante
a elaboração deste ADR.

## 18. Planned Validation Commands

Os comandos abaixo serão utilizados quando os arquivos
de infraestrutura estiverem implementados.

```bash
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail=100
docker stats --no-stream
docker compose stop
docker compose start
docker compose down
```

A inicialização deverá respeitar a etapa de implantação
e os serviços selecionados para cada teste.

O comando `docker compose down` não deverá ser executado
com a opção `--volumes` durante operações normais.

Os comandos não constituem evidência de execução.

## 19. Academic Foundations and Applied Learning

Esta decisão aplica princípios de infraestrutura
de software, isolamento de serviços, reprodutibilidade,
gerenciamento de dependências e integração de dados.

A utilização de Docker Compose adapta a infraestrutura
ao escopo local da RetailOne, sem exigir Kubernetes
ou serviços de cloud computing.

A arquitetura orientada a eventos será detalhada
no ADR-003, juntamente com os fundamentos de
processamento contínuo de dados.

Exercício aplicado planejado:

1. Provisionar os bancos PostgreSQL.
2. Verificar a saúde dos containers.
3. Inserir um registro sintético de teste.
4. Recriar o container sem remover seu volume.
5. Confirmar a persistência do registro.
6. Registrar comandos, resultados e limitações.

O exercício permanece pendente de execução.

## 20. Related Decisions

- ADR-002 — PostgreSQL Isolation.
- ADR-003 — Debezium and Kafka.
- Seleção das versões das imagens.
- Configuração de portas e redes.
- Limites de recursos.
- Política de persistência e recuperação.

## 21. References

- Documento Mestre de Planejamento Técnico v1.0.
- `docs/project-charter.md`.
- `docs/requirements.md` — v0.3.0.
- `docs/architecture.md` — v0.1.0.
- Docker Compose Documentation:
  https://docs.docker.com/compose/
- Compose Specification:
  https://compose-spec.io/

As referências externas são indicadas para consulta
durante a implementação.

## 22. Change Control

Alterações nesta decisão deverão ser justificadas,
documentadas e avaliadas quanto ao impacto sobre
a arquitetura e os requisitos aprovados.

ADR-001 aprovado em 24/11/2026, sem ressalvas.

A aprovação da decisão arquitetural não comprova
a implementação ou a validação operacional
da infraestrutura.

## Baseline consolidation — 2026-11-24

Versão documental 0.2.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.
