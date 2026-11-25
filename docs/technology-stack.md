# RetailOne — Technology Stack

## 1. Document Control

| Field | Value |
|---|---|
| Project | Retail Data Integration & CDC Platform |
| Version | 0.2.0 |
| Date | 2026-11-25 |
| Status | PostgreSQL local validation completed; CDC validation pending |
| Baseline commit | `e04e571` |
| Decisions | TV-001, TV-002 |
| Related ADRs | ADR-001, ADR-002, ADR-003 |

## 2. Purpose and Scope

Centralizar a seleção tecnológica e as evidências de compatibilidade da RetailOne. Este documento complementa os ADRs aprovados, sem alterar o escopo funcional ou declarar a infraestrutura homologada.

## 3. Development Environment

| Component | Observed value |
|---|---|
| Host | MacBook Air M1 / macOS ARM64 |
| Physical memory | 8 GiB (previously reported) |
| Docker Desktop | 4.74.0 |
| Docker Engine | 29.4.3 |
| Docker Compose | 5.1.4 |
| Docker architecture | Linux ARM64 / aarch64 |
| Docker CPUs | 8 |
| Docker memory | 4108828672 bytes (~3.83 GiB) |
| Host available disk | 30 GiB |
| Existing containers before smoke tests | 0 |
| Python | 3.14.3 (previously validated) |

Os valores de recursos são observações locais, não requisitos universais. Preservar os volumes preexistentes de outros projetos.

## 4. Approved Technology Decisions

### 4.1. TV-001 — PostgreSQL

Aprovada em 2026-11-25, sem observações. Utilizar PostgreSQL 16.14 nas duas instâncias independentes: `postgres-oltp` (`retail_oltp`) e `postgres-analytics` (`retail_analytics`). Fixar a imagem por digest. PostgreSQL 18.4 permanece como alternativa local, não como dependência da baseline.

A seleção privilegia maturidade e reutilização da imagem local. Inicialização, permissões, persistência e replicação lógica permanecem pendentes.

### 4.2. TV-002 — Kafka and Debezium

Aprovada em 2026-11-25, sem observações, condicionada à homologação funcional. Utilizar Apache Kafka 4.3.2 em KRaft e Debezium 3.7.1.Final com o Kafka Connect incorporado à imagem. A versão esperada do Connect é 4.3.1, ainda a confirmar em execução. Implantação CDC prevista para a Fase 4.

## 5. Container Image References

| Service | Image reference |
|---|---|
| PostgreSQL OLTP and Analytics | `postgres@sha256:4b7183ac05f8ef417db21fd72d71047a4238340c261d3cc3ddb6d579ab5071ae` |
| Kafka | `apache/kafka:4.3.2@sha256:852a0d49fc4e656b022e7f23785411802c9a088c78a7c5e39f33969de9c227a7` |
| Debezium Connect | `quay.io/debezium/connect:3.7.1.Final@sha256:4281e3b55ce64e2991024d54f874e5798088e940d337567258dd996c2f2cd1a7` |

Kafka ARM64 manifest: `sha256:46381c24a695b004d4f0a3a1ca7e5f5de20b3e406b95ab31c05d33327f21339e`.

Debezium ARM64 manifest: `sha256:58c968b9ad5f478240813ce5e57c09b2e4dba27ac0accecd9c31bb05c6f5e60e`.

Os índices Kafka e Debezium incluem ARM64 e AMD64. O digest PostgreSQL foi obtido por inspeção local; sua cobertura multiplataforma ainda precisa ser verificada. Não presumir compatibilidade AMD64 da baseline completa. Não utilizar tags flutuantes como referência única.

## 6. Python Dependencies

Baseline anteriormente instalada e verificada; manter `requirements.txt` como fonte de configuração.

| Dependency | Version |
|---|---|
| psycopg[binary] | 3.3.9 |
| confluent-kafka | 2.16.2 |
| dbt-core | 1.12.7 |
| dbt-postgres | 1.11.0 |
| Faker | 40.63.0 |
| pytest | 9.2.0 |
| python-dotenv | 1.2.4 |

Python, dbt e testes executados no host conforme estratégia aprovada; não houve nova instalação nesta atividade.

## 7. Validation Evidence

Evidências fornecidas pelo operador em 2026-11-25.

```bash
uname -m
docker version
docker compose version
docker info --format 'Architecture: {{.Architecture}} | CPUs: {{.NCPU}} | Memory: {{.MemTotal}} bytes'
df -h .
docker image ls
docker ps -a
docker image inspect postgres:16
docker image inspect postgres:18
docker run --rm --pull=never postgres:16 postgres --version
docker run --rm --pull=never postgres:18 postgres --version
docker buildx imagetools inspect apache/kafka:4.3.2
docker buildx imagetools inspect quay.io/debezium/connect:3.7.1.Final
docker buildx imagetools inspect quay.io/debezium/connect:3.7
```

| Check | Result |
|---|---|
| Docker and Compose | Operational |
| Local PostgreSQL architecture | ARM64 for both images |
| PostgreSQL executable smoke test | 16.14 and 18.4 reported successfully |
| Kafka remote manifest | ARM64 and AMD64 available |
| Debezium remote manifest | ARM64 and AMD64 available |
| Debezium floating tag | Different digest; not selected |
| Kafka and Connect downloads/startup | Not executed |
| End-to-end CDC | Not executed |

Manifest inspection is not a runtime test. Attestation entries marked `unknown/unknown` are not executable platform variants.

## 8. Resource Strategy

Orçamento experimental para a futura execução conjunta: 512 MiB por PostgreSQL, 1024 MiB para Kafka e 1024 MiB para Connect, total de 3072 MiB. Restam aproximadamente 846 MiB na VM para demais processos e overhead. Não são medições nem limites homologados. Ajustar heap JVM e limites de containers com testes de carga e observação de OOM, disco e latência.

Fase 2: provisionar somente os dois bancos. Fase 4: acrescentar Kafka e Connect incrementalmente. Monitorar WAL, retenção Kafka e volumes. Não executar limpeza global de Docker.

## 9. Functional Validation Gates

| ID | Validation | Status |
|---|---|---|
| TV-V01 | PostgreSQL startup and SQL connectivity | Validated in local scope |
| TV-V02 | Independent volumes and persistence | Validated in local scope |
| TV-V03 | Roles, permissions and logical WAL configuration | Validated in local scope |
| TV-V04 | Kafka and Connect native ARM64 startup | Pending — Phase 4 |
| TV-V05 | Confirm actual Kafka Connect version and PostgreSQL connector | Pending — Phase 4 |
| TV-V06 | Snapshot, INSERT, UPDATE, DELETE and recovery | Pending — Phase 4 |
| TV-V07 | Resource usage under representative workload | Pending — Phases 2 and 4 |
| TV-V08 | Image vulnerability review and compatibility documentation | Pending before deployment/publication |
| TV-V09 | AMD64 reproduction and CI | Pending |

## 10. References and Change Control

Internal: `architecture.md`, `requirements.md`, `data-model.md`, `cdc-contract.md`, `decisions/adr-001-docker-compose.md`, `decisions/adr-002-postgresql-isolation.md`, `decisions/adr-003-debezium-kafka.md`.

Official reference entry points for subsequent compatibility and security review:

- https://www.postgresql.org/docs/16/
- https://kafka.apache.org/
- https://debezium.io/documentation/
- https://docs.docker.com/reference/cli/docker/buildx/imagetools/inspect/

A matriz oficial de interoperabilidade e os avisos de segurança devem ser reconfirmados antes da implantação CDC. A aprovação de versões não equivale à homologação funcional. Registrar mudanças de versões e digests com justificativa e repetir testes afetados.

| Version | Date | Change |
|---|---|---|
| 0.1.0 | 2026-11-25 | Initial technology baseline; TV-001 and TV-002 approved; functional validation pending |


## Phase 2 — Recorded validation (2026-11-25)

Local logs: 29 pytest cases passed in 4.13 s (19 unit, 10 integration); eight accounts connected; both committed probes survived sequential container restarts and cleanup reported PASS. Cluster identifiers remained unchanged; both histories initialized and empty. Both services healthy; loopback ports 5433/5434. Memory snapshot after restart: OLTP 19.42 MiB, Analytics 19.62 MiB, each limited to 512 MiB. No workload benchmark, crash recovery, backup/restore, CDC or production security certification. Final repository audit and commit remain pending. This dated record supersedes earlier pending statements for the specific checks reported here.
