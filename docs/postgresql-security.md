# PostgreSQL Security, Authentication and Role-Based Access Control (RBAC)

| Metadata | Value |
|---|---|
| Project | Retail Data Integration & CDC Platform — RetailOne |
| Version | 0.2.0 |
| Date | 2026-11-25 |
| Activity | 2.1.7.5.8 |
| Status | Technical RBAC baseline validated; final repository audit pending |
| Environment | Local development, synthetic data |
| Previous Git baseline | `e04e571` |

## 1. Objective and scope

Documentar a configuração de segurança PostgreSQL implementada e as evidências de homologação reportadas no terminal local. O escopo abrange autenticação, autorização, ownership e provisionamento inicial; não inclui a homologação dos futuros objetos comerciais nem uma certificação de segurança para produção.

## 2. Security architecture

| Instance | Database | Host endpoint | Project schemas |
|---|---|---|---|
| postgres-oltp | retail_oltp | 127.0.0.1:5433 | retail |
| postgres-analytics | retail_analytics | 127.0.0.1:5434 | bronze, silver, gold |

PostgreSQL 16.14 em containers separados, com volumes nomeados independentes, rede Compose e portas publicadas apenas em loopback. A imagem selecionada é `postgres@sha256:4b7183ac05f8ef417db21fd72d71047a4238340c261d3cc3ddb6d579ab5071ae`. OLTP utiliza `wal_level=logical`; Analytics utiliza `wal_level=replica`. A configuração lógica não comprova funcionamento do CDC.

## 3. Authentication

`password_encryption=scram-sha-256`; inicialização com `--auth-local=scram-sha-256 --auth-host=scram-sha-256`. O healthcheck realiza consulta autenticada. Oito roles LOGIN possuem verificadores SCRAM; duas roles NOLOGIN não possuem senha. Nenhum verificador ou segredo é reproduzido neste documento.

## 4. Host-based authentication

Arquivos `infrastructure/postgres/{oltp,analytics}/pg_hba.conf` montados em modo somente leitura. Cada instância possui seis regras SCRAM e quatro regras reject. A ordem é relevante: primeira regra correspondente determina o método.

```conf
local postgres oltp_admin scram-sha-256
local retail_oltp oltp_admin scram-sha-256
host retail_oltp oltp_admin all scram-sha-256
host retail_oltp oltp_app all scram-sha-256
host retail_oltp oltp_cdc all scram-sha-256
host retail_oltp oltp_readonly all scram-sha-256
local all all reject
host all all all reject
local replication all reject
host replication all all reject
```

Analytics segue a mesma estrutura com `retail_analytics`, `analytics_admin`, `analytics_ingest`, `analytics_transform` e `analytics_readonly`. As regras de replication referem-se à replicação física; a conexão de replicação lógica utiliza o banco de dados nominal. Acesso administrativo ao banco postgres via socket local; TCP para esse banco negado. A rede interna não é uma fronteira de isolamento absoluto; TLS não foi homologado.

## 5. Credential management

`.env` privado, ignorado pelo Git, modo 600 observado; `.env.example` contém placeholders, modo 644 observado. Oito senhas independentes de 64 caracteres hexadecimais foram geradas. Não versionar senhas, verificadores, dumps de ambiente ou logs contendo segredos.

Variáveis administrativas: `OLTP_DB_PASSWORD`, `ANALYTICS_DB_PASSWORD`. Variáveis operacionais: `OLTP_APP_PASSWORD`, `OLTP_CDC_PASSWORD`, `OLTP_READONLY_PASSWORD`, `ANALYTICS_INGEST_PASSWORD`, `ANALYTICS_TRANSFORM_PASSWORD`, `ANALYTICS_READONLY_PASSWORD`. As roles operacionais possuem variáveis USER correspondentes. Owners não recebem credenciais.

## 6. RBAC policy

RB-001 a RB-008: menor privilégio, cinco roles por instância, ownership NOLOGIN, CDC dedicado, Bronze imutável como objetivo, leitura analítica Gold, SCRAM e credenciais independentes com testes. RI-001 a RI-008: scripts modulares, transação por instância, segredos fora do SQL versionado, ownership explícito, ausência de membership operacional em owners, restrição PUBLIC, grants por objeto nas migrations e recusa de reexecução.

## 7. OLTP roles

| Role | LOGIN | REPLICATION | Schema retail | Future object policy |
|---|---|---|---|---|
| oltp_admin | Yes | Yes | Administrative superuser | Provisioning and maintenance |
| oltp_owner | No | No | Owner | Own commercial objects |
| oltp_app | Yes | No | USAGE | SELECT and controlled business operations |
| oltp_cdc | Yes | Yes | USAGE | SELECT on published tables; logical replication |
| oltp_readonly | Yes | No | USAGE | Explicit SELECT grants |

As três roles operacionais têm CONNECT no banco do projeto, sem CREATE ou TEMP. Nenhuma possui SUPERUSER, CREATEDB, CREATEROLE, BYPASSRLS ou INHERIT. As permissões futuras por objeto ainda não foram concedidas. REPLICATION não restringe por si só o acesso a uma única publicação.

## 8. Analytics roles

| Role | LOGIN | Bronze | Silver | Gold |
|---|---|---|---|---|
| analytics_admin | Yes | Administrative | Administrative | Administrative |
| analytics_owner | No | Owner | Owner | Owner |
| analytics_ingest | Yes | USAGE | None | None |
| analytics_transform | Yes | USAGE | USAGE, CREATE | USAGE, CREATE |
| analytics_readonly | Yes | None | None | USAGE |

As três roles operacionais têm CONNECT no banco do projeto, sem CREATE ou TEMP no nível do banco e sem atributos administrativos ou REPLICATION. Ingestão futura: SELECT/INSERT em eventos Bronze e UPDATE somente nos checkpoints autorizados. Transformação futura: leitura Bronze e manipulação de objetos próprios Silver/Gold. Readonly: SELECT Gold conforme grants. Imutabilidade e permissões de DML ainda pendentes.

## 9. Ownership and default privileges

| Creator | Scope | Object type | Grantee | Privilege |
|---|---|---|---|---|
| oltp_owner | Global | Functions | oltp_owner | EXECUTE |
| analytics_owner | Global | Functions | analytics_owner | EXECUTE |
| analytics_transform | Global | Functions | analytics_transform | EXECUTE |
| analytics_transform | gold | Tables | analytics_readonly | SELECT |

PUBLIC não recebe EXECUTE por padrão nas funções criadas pelas três roles acima. O grant Gold é específico do criador e do schema; não se aplica retroativamente nem a objetos de outros criadores. Os schemas pertencem aos owners NOLOGIN; objetos dbt criados por analytics_transform pertencem a essa role. Não foram observados memberships das roles não predefinidas. PUBLIC sem grants nos schemas auditados e bancos não template. Catálogos de sistema e bancos template não são abrangidos por essa afirmação.

## 10. Transactional provisioning

Arquivos por instância: `roles.sql`, `schemas.sql`, `privileges.sql`. Orquestração: `scripts/provision_postgres.py`; auditoria: `sql/checks/security_checks.sql`. O script valida configuração, credenciais, identidade do banco e baseline, obtém advisory transaction lock, gera verificadores SCRAM via libpq e aplica as alterações em uma transação por instância. Não há atomicidade distribuída entre clusters. O identificador do cluster é exibido, não comparado automaticamente com uma lista fixa.

## 11. Reexecution protection

O provisionamento é de execução única, não uma migration idempotente. A guarda rejeita roles preexistentes antes da aplicação. Ambos os preflights posteriores retornaram código 1 e ValueError; o código inspecionado e os catálogos são consistentes com a recusa esperada. A mensagem não identifica inequivocamente a guarda acionada. Reexecução com `--apply` não foi testada e não deve ser realizada no ambiente já provisionado.

## 12. Validation evidence

Resultados reportados pelo operador em 2026-11-25:

| Group | Passed | Total |
|---|---:|---:|
| Hardening regression | 20 | 20 |
| Isolated fresh bootstrap | 34 | 34 |
| Credential checks | 12 | 12 |
| Operational authentication | 6 | 6 |
| Negative RBAC tests | 36 | 36 |
| Schema CREATE authorization | 12 | 12 |
| Analytics transform ownership/default privileges | 15 | 15 |
| OLTP owner function checks | 5 | 5 |
| Analytics owner function checks | 5 | 5 |

Os três primeiros grupos totalizam 66 verificações; os seis últimos, 79. São grupos de verificações, não uma suíte de 145 testes automatizados independentes. Separadamente: 54/54 privilégios efetivos conferidos nos catálogos (21 OLTP, 33 Analytics); 10/10 roles auditadas quanto a credenciais; quatro default ACLs; dois preflights recusados. Os 36 testes negativos incluem seis senhas inválidas e 30 operações negadas com SQLSTATE 42501. Os 12 testes CREATE incluem duas permissões e dez recusas. Os testes de privilégios sobre tabelas e funções descartáveis consultaram privilégios efetivos, sem executar todas as operações DML/EXECUTE como beneficiário. Rollback confirmado; consultas de resíduos retornaram zero linhas. Bootstrap isolado utilizou docker run, não um clone completo via Compose.

Última auditoria: ambos os containers healthy, Compose válido (exit 0), dois commits locais, `.env` ignorado. Oito arquivos RBAC e dois HBA presentes. Não houve publicação GitHub.

## 13. Limitations and risks

- Ambiente local, sem homologação de TLS, HA, recuperação de desastre ou produção.
- Grants comerciais, funções SECURITY DEFINER, imutabilidade Bronze, dbt e CDC ainda pendentes. Funções privilegiadas futuras exigem search_path seguro e EXECUTE explícito.
- Replicação lógica, publicação, slot e retenção WAL exigem validação específica.
- Testes manuais ainda não compõem uma suíte permanente; logs de terminal são evidência reportada, não execução independente deste documento.
- Reexecução apply e bootstrap completo de clone limpo ainda não homologados.
- Arquivos da fase ainda não versionados; revisão de segredos antes do commit permanece obrigatória.

## 14. Operational procedures

Comandos de inspeção a partir da raiz do projeto, com ambiente virtual ativo:

```bash
docker compose config --quiet
docker compose ps
git check-ignore -v .env
```

Auditoria somente leitura:

```bash
for service in postgres-oltp postgres-analytics; do
  docker compose exec -T "$service" sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < sql/checks/security_checks.sql
done
```

Não utilizar `docker compose down -v` nem reaplicar provisionamento sobre a baseline existente. Investigar divergências antes de corrigir; não mascarar drift com criação condicional indiscriminada. Não imprimir `.env` nem verificadores.

## 15. Acceptance and next gate

| Criterion | Status |
|---|---|
| Authentication and schema RBAC baseline | Validated |
| Ownership and default privileges | Validated in tested scope |
| PUBLIC restrictions | Validated in audited scope |
| Safe preflight refusal | Observed; exact cause not isolated |
| Documentation | Installed; final revision pending |
| Final PostgreSQL security gate (2.1.7.6) | Passed in previously audited local scope |
| Commercial object authorization and CDC | Pending future phases |

Após incorporar este documento, encerrar 2.1.7.5.8 e realizar a validação final de segurança. O terceiro commit permanece previsto para o encerramento da Fase 2. Este documento não altera decisões arquiteturais existentes.


## Phase 2 — Recorded validation (2026-11-25)

Local logs: 29 pytest cases passed in 4.13 s (19 unit, 10 integration); eight accounts connected; both committed probes survived sequential container restarts and cleanup reported PASS. Cluster identifiers remained unchanged; both histories initialized and empty. Both services healthy; loopback ports 5433/5434. Memory snapshot after restart: OLTP 19.42 MiB, Analytics 19.62 MiB, each limited to 512 MiB. No workload benchmark, crash recovery, backup/restore, CDC or production security certification. Final repository audit and commit remain pending. This dated record supersedes earlier pending statements for the specific checks reported here.
