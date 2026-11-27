# RetailOne — CDC Contract

## 1. Document Control

| Field | Value |
| --- | --- |
| Project | Retail Data Integration & CDC Platform |
| Version | 0.2.0 |
| Date | 2026-11-24 |
| Status | Approved — Pending Implementation |
| Implementation | Not Started |
| Baseline | Data Model v0.4.0; DM-001, LD-001–006 and PD-001–008 approved |

## 2. Purpose and Scope

Definir o contrato lógico e a proposta de serialização entre PostgreSQL OLTP, Debezium, Kafka, consumidor Python e PostgreSQL Analytics. Preservar eventos brutos, rastreabilidade, recuperação e consistência eventual. O envelope físico será homologado com fixtures reais da versão fixada do conector; os exemplos deste documento são ilustrativos, não capturas executadas.

## 3. Contract Decisions

| ID | Approved decision |
| --- | --- |
| CD-001 | Envelope original JSON com schemas Kafka Connect habilitados, sem unwrap SMT |
| CD-002 | Prefixo retailone, dez tópicos, uma partição por tópico e RF 1 local |
| CD-003 | Snapshot inicial controlado, sem resnapshot automático para ocultar lacunas |
| CD-004 | Bronze imutável por identidade de transporte e checkpoint durável |
| CD-005 | Ordenação por chave/partição, metadados de transação e identidade semântica homologada |
| CD-006 | Delete lógico em Silver com marcador de versão; tombstone não altera estado comercial |
| CD-007 | Decimal exato, timestamps UTC e validação explícita de schema |
| CD-008 | Falha fechada para incompatibilidade, replay isolado e reconciliação |

Todas as decisões CD-001–008 foram aprovadas em 24/11/2026, sem ressalvas. PD-007 já foi aprovada: publication explícita e replica identity DEFAULT.

## 4. Architecture and Responsibilities

```mermaid
flowchart TD
    A[PostgreSQL retail_oltp] --> B[WAL logical decoding]
    B --> C[Debezium PostgreSQL Connector]
    C --> D[Kafka data topics]
    D --> E[Python consumer]
    E --> F[Bronze raw records]
    F --> G[Silver current state and history]
    G --> H[Gold facts and marts]
    F --> I[Checkpoint and error evidence]
```

PostgreSQL garante atomicidade operacional; Debezium captura mudanças confirmadas; Kafka transporta registros; Python persiste e valida; dbt transforma lotes analíticos. Não existe atomicidade distribuída entre os componentes nem visibilidade simultânea garantida entre tópicos.

## 5. Source and Topic Catalogue

Database `retail_oltp`, schema `retail`, publication `retail_cdc`. Proposta de slot `retailone_cdc_v2`, plugin `pgoutput`, grupo consumidor `retailone-bronze-v1`. Configurar `wal_level=logical`, capacidade de slots/senders e privilégios mínimos. Criar publication por administrador; desabilitar autocriação pelo conector conforme versão homologada.

| Table | Record key | Proposed topic |
| --- | --- | --- |
| stores | store_id | retailone_v2.retail.stores |
| products | product_id | retailone_v2.retail.products |
| customers | customer_id | retailone_v2.retail.customers |
| sales | sale_id | retailone_v2.retail.sales |
| sale_items | sale_item_id | retailone_v2.retail.sale_items |
| payments | payment_id | retailone_v2.retail.payments |
| returns | return_id | retailone_v2.retail.returns |
| return_items | return_item_id | retailone_v2.retail.return_items |
| refunds | refund_id | retailone_v2.retail.refunds |
| inventory_movements | movement_id | retailone_v2.retail.inventory_movements |

Chaves UUID imutáveis. Tópicos internos Connect e eventual tópico de metadados transacionais não integram a contagem de dez tópicos de dados. Proibir TRUNCATE operacional; caso recebido, interromper processamento e investigar, sem tratar como delete individual.

## 6. Event Envelope and Serialization

Propor JSON Converter com schemas habilitados para key e value, `decimal.handling.mode=precise`, metadados de transação habilitados e tombstones habilitados. Confirmar nomes e disponibilidade de propriedades na versão selecionada. Preservar bytes originais da chave, valor e headers; distinguir Kafka null de texto JSON `null` e de campo ausente.

| Logical field | Candidate wire location | Rule |
| --- | --- | --- |
| Record key | key.payload | UUID da PK, validar contra tabela |
| Operation | value.payload.op | c/u/d/r; demais não suportadas inicialmente |
| Before | value.payload.before | Parcial ou nulo; nunca presumir imagem completa |
| After | value.payload.after | Estado posterior para c/u/r |
| Source | value.payload.source | Identidade, db, schema, table |
| LSN | source.lsn | Inteiro exato quando disponível |
| Source timestamp | source.ts_ms | Epoch ms quando disponível; não é horário comercial |
| Connector timestamp | payload.ts_ms | Processamento do conector, não ordem causal |
| Snapshot marker | source.snapshot | Interpretar conforme schema e versão |
| Transaction metadata | payload.transaction | ID e ordem, quando disponíveis |
| Transport metadata | Kafka record | Topic, partition, offset, timestamp, headers |
| Ingestion time | Bronze | UTC, gerado no destino |

Não exigir campos opcionais ausentes em snapshots. Validar schema e payload conjuntamente. Não converter números grandes via float. Não assumir que timestamps adicionais de maior resolução existem em todas as versões.

## 7. Operation Semantics

| Operation | Before | After | Silver effect |
| --- | --- | --- | --- |
| r | null esperado | Estado inicial | Baseline, sem nova venda |
| c | null esperado | Novo registro | Upsert condicionado à versão |
| u | Parcial ou null | Estado posterior | Upsert condicionado à versão |
| d | Chave ou imagem parcial | null | Marcar exclusão e preservar versão |
| Tombstone | Não aplicável | Kafka value null | Auditar transporte, sem nova exclusão |

Replica identity DEFAULT não fornece imagem anterior integral. Campos indisponíveis não são equivalentes a NULL de negócio. Para histórico, reconstruir a partir do estado anterior aceito e dos eventos válidos; se faltar baseline, sinalizar lacuna. Valores TOAST indisponíveis devem ser identificados conforme configuração real e nunca sobrescrever silenciosamente dados conhecidos.

## 8. Illustrative Fixtures

Exemplo de payload normalizado para fins didáticos (não envelope Kafka Connect completo, sem schemas). UUID fictício; valores de posição arbitrários.

```json
{
  "key": {"product_id": "00000000-0000-4000-8000-000000000001"},
  "op": "u",
  "before": null,
  "after": {
    "product_id": "00000000-0000-4000-8000-000000000001",
    "sku": "SKU-001",
    "name": "Synthetic product",
    "category": "DEMO",
    "current_price": "109.90",
    "updated_at": "2026-11-24T18:00:00Z",
    "is_active": true
  },
  "source": {"db": "retail_oltp", "schema": "retail", "table": "products", "lsn": 123456},
  "topic": "retailone_v2.retail.products",
  "partition": 0,
  "offset": 42
}
```

No wire, Decimal preciso pode aparecer como bytes codificados em base64 com schema lógico Decimal e scale; decodificar inteiro assinado big-endian e aplicar escala, sem float. O exemplo acima já representa a forma normalizada. UUID e TIMESTAMPTZ devem ser conferidos com fixtures reais. Para delete, mesma chave, op d, after null; para tombstone, mesma chave e valor Kafka nulo, sem envelope. Não inventar before ausente.

## 9. Snapshot and Bootstrap

Propor modo inicial compatível com a versão fixada. Criar schema e fixtures antes de iniciar conector. Preservar offsets Connect e slot; observar conclusão do snapshot e transição para WAL. Capturar contagens/chaves em ponto de reconciliação controlado, com escritores pausados e destino convergido. Snapshot não representa histórico anterior à captura. Não inferir conclusão global pelo último evento de um tópico. Validar estado do conector e evidências de todas as tabelas.

Resnapshot após perda de WAL exige nova época de origem, staging isolado, reconciliação e promoção explícita. Não misturar snapshots novos com histórico anterior como se fossem transações.

## 10. Bronze Record Contract

| Field | Proposed type / constraint |
| --- | --- |
| stream_epoch | UUID NOT NULL; geração controlada do fluxo Kafka |
| topic | TEXT NOT NULL |
| partition_id | INTEGER NOT NULL, nonnegative |
| kafka_offset | BIGINT NOT NULL, nonnegative |
| key_bytes | BYTEA nullable |
| value_bytes | BYTEA nullable |
| headers | JSONB, representação ordenada com bytes em base64 |
| kafka_timestamp | TIMESTAMPTZ nullable |
| ingested_at | TIMESTAMPTZ NOT NULL |
| source_epoch | UUID NOT NULL, geração da origem PostgreSQL |
| payload_hash | BYTEA NOT NULL, hash de conteúdo canônico de transporte |
| parse_status | TEXT, valid/invalid/tombstone |
| error_code | TEXT nullable |

PK composta (stream_epoch, topic, partition_id, kafka_offset). A época permanece estável em reinícios normais e muda quando a identidade do log é recriada. Não usar UUID novo a cada execução. Guardar headers repetidos e ordem, distinguir bytes nulos de vazios. Hash não substitui PK; comparar conteúdo integral se conflito. Metadados derivados podem ficar em tabela separada; Bronze bruto permanece imutável. Checkpoint e registro de erros em tabelas de controle separadas, a especificar na fase Analytics.

## 11. Identity, Ordering and Deduplication

Identidade de transporte identifica reentrega do mesmo registro Kafka. Identidade semântica identifica a mesma mudança de origem republicada em outro offset. Não usar PK da entidade, timestamp, LSN isolado ou hash do payload como identidade semântica universal: mudanças legítimas podem repetir conteúdo.

Proposta para streaming: combinar source_epoch, identidade transacional homologada, posição de origem, ordem dentro da transação e tabela/chave/op, somente após confirmar estabilidade e unicidade com fixtures de restart/republicação. Para snapshot, usar identidade de execução controlada e tabela/chave; não confundir com streaming. Sem metadados suficientes, preservar Bronze e bloquear aplicação ambígua, não inventar uma identidade. Gate de implementação: demonstrar a identidade escolhida em T05/T06/T09 antes de declarar idempotência semântica.

Ordem de offsets vale apenas dentro de uma partição e época. Uma partição por tópico simplifica v1; manter chave estável e não reparticionar durante a demonstração. Para Silver, guardar última posição de origem comparável e marcador de exclusão por chave. Evento comprovadamente anterior não regride estado; empate ambíguo ou épocas incompatíveis exigem investigação. Não ordenar globalmente por timestamp nem usar LSN sozinho como desempate. Snapshot baseline só pode ser aplicado antes de mudanças posteriores comprovadas. Reprocessar histórico a partir de Bronze ordenado por origem homologada, não apenas ordem de ingestão.

## 12. Consumer and Checkpoint Protocol

```mermaid
sequenceDiagram
    participant K as Kafka
    participant P as Python
    participant B as Bronze PostgreSQL
    K->>P: Poll record
    P->>B: BEGIN; persist raw and checkpoint
    B-->>P: COMMIT durable
    P->>K: Commit next offset synchronously
    Note over P,B: Crash after DB commit permits safe redelivery
```

Desabilitar auto commit e auto offset store; configurar ausência de offset como erro, com bootstrap explícito autorizado. Processar sequencialmente por partição na v1. Persistir Bronze e checkpoint na mesma transação; checkpoint indica próximo offset após último registro consumido e aceito, sem saltar registros entregues pendentes. Offsets Kafka podem ter lacunas legítimas; não exigir números consecutivos. Confirmar offset Kafka explicitamente após commit PostgreSQL; verificar retorno/erros. Se confirmação falhar, reentrega é esperada. Em conflito de PK idêntico, não inserir novamente nem regredir checkpoint. Se conteúdo divergir, interromper e registrar incidente.

| Failure | Required response |
| --- | --- |
| Before DB commit | Rollback; no Kafka commit |
| After DB commit before Kafka commit | Redelivery; compare and deduplicate |
| Kafka commit failure | Retry or resume; no loss claim without reconciliation |
| Invalid event | Persist raw/error evidence; pause affected partition; no advancement past event |
| Rebalance | Stop revoked work, commit only durable accepted prefix while ownership valid |
| Destination unavailable | Backoff bounded, preserve offsets, monitor lag |

Manter poll/heartbeat dentro dos limites do cliente; não bloquear indefinidamente. Na retomada, comparar checkpoint DB e offset Kafka; Kafka à frente do checkpoint é incidente, DB à frente admite reentrega verificável. Nunca avançar automaticamente para latest. Separar persistência Bronze de aplicação Silver: offset confirmado não significa transformação analítica concluída.

## 13. Silver and Gold Semantics

Silver: estado corrente por PK, versão de origem, indicador de exclusão e linhagem Bronze. Manter marcador de delete para impedir ressurreição por evento antigo. Inativação cadastral é UPDATE, não delete físico. SCD2 para atributos dimensionais selecionados; histórico de status separado. Gold deriva fatos de vendas, itens, pagamentos, devoluções, itens devolvidos, estornos e movimentos. Agregar por grão antes de joins para evitar fanout. Receita comercial líquida exclui imposto separado; cobrança inclui imposto conforme PD-006. Estornos financeiros não são segunda dedução comercial. Snapshot não cria transação adicional. Reconciliação somente após convergência de todas as tabelas relevantes e transformação dbt concluída.

## 14. Schema Evolution and Error Policy

Registrar versão do contrato e fingerprint do schema recebido. Adição de campo opcional pode ser compatível após teste; remoção, mudança de chave, tipo, escala ou significado exige revisão. Preservar campos desconhecidos em Bronze. Não descartar eventos incompatíveis nem confirmar offsets sobre eles. Pausar partição, registrar evidência sanitizada, corrigir parser/configuração, reprocessar registro e reconciliar. Alteração de PK ou reparticionamento exige plano de migração e nova época quando aplicável. Não depender de Schema Registry na v1; schemas embutidos são a decisão local CD-001.

## 15. Retention, Recovery and Replay

Propor cleanup.policy delete para tópicos de dados; retenção dimensionada por taxa medida, janela de recuperação e disco. RF 1 não oferece alta disponibilidade. Tópicos internos Connect seguem requisitos próprios de compactação. Monitorar slot restart_lsn, confirmed_flush_lsn, WAL retido e espaço; não remover slot para resolver lag sem plano. Diferenciar offsets de origem Connect, slot PostgreSQL, offsets do grupo Kafka e checkpoint Bronze.

Replay preferencial a partir de Bronze em schema de staging ou execução isolada; registrar run_id, intervalo, versões, épocas e resultado. Não alterar offsets do grupo ativo para replay analítico. Se Kafka perdeu registros ainda não persistidos, detectar via limites de retenção e checkpoint; não ocultar perda. Recuperar de fonte/backup disponível ou resnapshot controlado, declarar limites históricos. Reconciliar contagens, chaves, valores e hashes normalizados antes de promover.

## 16. Security and Observability

Credenciais em ambiente local ignorado pelo Git; role replicação dedicada com leitura das tabelas elegíveis, administrador para publication, consumidor com acesso mínimo ao Analytics. Restringir portas ao loopback, preservar volumes alheios, dados exclusivamente sintéticos. Não registrar segredos nem payloads indiscriminadamente.

| Metric | Definition |
| --- | --- |
| Consumer lag | Diferença entre posição final disponível e offset confirmado por partição; não contagem exata de eventos |
| Ingestion latency | ingested_at menos source timestamp para streaming válido; p50/p95, excluir snapshot e relógios inválidos |
| Duplicate deliveries | Contagem de reentregas com identidade de transporte e conteúdo iguais |
| Invalid events | Contagem de registros incompatíveis por código |
| WAL retained | Bytes entre WAL atual e restart_lsn do slot, quando disponível |
| Reconciliation | Diferenças de chaves, contagens e valores após convergência |

Referência exploratória de latência p95 até cinco minutos a validar, não SLA. Medir recursos na VM Docker de 3,83 GiB; versões e retenção ainda não fixadas.

## 17. Validation Plan

| ID | Scenario | Expected evidence | Master test |
| --- | --- | --- | --- |
| CC-01 | Snapshot das dez tabelas | Chaves e contagens reconciliadas | T01 |
| CC-02 | INSERT venda e itens | Eventos c e estado convergido | T02 |
| CC-03 | UPDATE preço/status | Evento u, histórico correto | T03 |
| CC-04 | DELETE fixture sem dependências | d e tombstone distintos | T04 |
| CC-05 | Reentrega mesmo offset | Uma linha Bronze, sem efeito duplicado | T05 |
| CC-06 | Republicação mesma mudança | Identidade semântica demonstrada | T05 |
| CC-07 | Evento antigo após novo/delete | Sem regressão ou ressurreição | T06 |
| CC-08 | Reiniciar consumidor | Retomada reconciliada | T07 |
| CC-09 | Falha após commit DB | Reentrega segura | T08 |
| CC-10 | Reiniciar conector | Continuidade e identidade estável | T09 |
| CC-11 | Campo opcional novo | Compatibilidade comprovada | T10 |
| CC-12 | Schema incompatível | Evidência e pausa sem salto | T10 |
| CC-13 | Decimal/UUID/UTC/TOAST | Conversão sem perda ou sobrescrita indevida | T10/T11 |
| CC-14 | Venda/devolução/estorno/estoque | Reconciliação após dbt | T11 |
| CC-15 | Retenção insuficiente | Lacuna detectada, sem reset silencioso | T07/T09 |
| CC-16 | Rebalance e falha de commit | Sem confirmação indevida | T07/T08 |
| CC-17 | Permissões e segredos | Configuração segura | T13 |

Todos planejados, zero executados. Evidências: fixtures reais sanitizadas, comandos, logs, offsets, consultas de reconciliação e resultados pytest/dbt. Testar em ambiente descartável sem excluir volumes existentes.

## 18. Academic Application and Review Gate

Fontes consultadas nesta atividade: Documento Mestre v1.0, seções 6–11; Barbosa (2024), Bootcamp Engenheiro(a) de Dados, Módulo 4, capítulo 5, páginas 22–26 (Faker, PostgreSQL e Kafka Connect); ADR-003, seções 8–14; data-model.md v0.3.0, seções 25–33. A apostila utiliza Strimzi/Kubernetes; RetailOne adapta o conceito para Docker Compose. Identidade semântica, checkpoint, serialização e recuperação são aprofundamentos técnicos propostos, não afirmações extraídas da apostila.

Exercício: explicar a diferença entre LSN e offset; simular falha entre commits; distinguir delete e tombstone; calcular valor decimal a partir de escala; demonstrar por que snapshot não é receita nova.

Gate: CD-001–008 e ADRs aprovados em 24/11/2026; fixar versões ARM64 e homologar envelope, propriedades, ordenação e identidade semântica na fase de implementação. Nenhum serviço, conector, consumidor ou teste executado nesta atividade. Próxima etapa após validação local e segundo commit: setup.

## Baseline consolidation — 2026-11-24

Versão documental 0.2.0. Aprovações sem ressalvas: BD-001–020, DM-001, LD-001–006, PD-001–008, CD-001–008 e ADR-001–003 (46 decisões). O Documento Mestre v1.0 permanece histórico; a baseline vigente inclui dez tabelas. As propostas históricas de etapas anteriores são subordinadas às decisões aprovadas. Implementação e testes funcionais não iniciados. A Fase 1 somente encerra após validação local e segundo commit.

Referências vigentes: project-charter.md v1.0.0; requirements.md v0.3.0; architecture.md v0.2.0; data-model.md v0.4.0; cdc-contract.md v0.2.0; ADR-001–003 v0.2.0.

## Source generation transition — 2026-11-27

Following PostgreSQL disaster recovery, the active CDC
source generation changed from retailone to retailone_v2.

Active configuration:

- Connector: retailone-postgres-v2
- Topic prefix: retailone_v2
- Commercial topics: retailone_v2.retail.<table>
- Transaction topic: retailone_v2.transaction
- Replication slot: retailone_cdc_v2
- Publication: retail_cdc

Earlier references to the retailone topic prefix describe
the historical source generation.

Historical and active CDC generations must not be merged
without explicit source-generation reconciliation.

LSNs from different PostgreSQL clusters are not comparable.

The Bronze implementation must preserve source generation
and Kafka transport identity.

Historical CDC archives must remain available independently
of Kafka retention.
