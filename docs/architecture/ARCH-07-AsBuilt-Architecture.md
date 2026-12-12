## ARCH-07 — As-Built Architecture

**Industrial Mill Streaming — IMS v1.0**  
**Status:** As-Built / Implemented Reference Architecture  
**Domain:** Milling  
**Architecture Type:** Event-Driven Industrial Data Engineering  
**Release Target:** v1.0.0

---

### 1. Purpose

Este documento registra a arquitetura efetivamente implementada do **Industrial Mill Streaming — IMS v1.0**.

Diferentemente dos documentos arquiteturais anteriores, que descrevem princípios, decisões, responsabilidades e modelos de engenharia, este documento representa o estado **As-Built** da solução ao final do primeiro ciclo de implementação.

Seu objetivo é estabelecer uma referência única entre:

- domínio industrial modelado;
- componentes implementados;
- tecnologias utilizadas;
- fluxos de dados efetivamente validados;
- persistência;
- processamento;
- analytics;
- serving;
- observabilidade da plataforma.

O IMS v1.0 deve ser entendido como uma **Reference Implementation de Engenharia de Dados Industrial**, e não como uma plataforma produtiva de alta disponibilidade.

---

### 2. Architectural Position

O IMS foi construído segundo o princípio:

> **Modelar primeiro. Construir depois. Evoluir continuamente.**

A implementação preserva a separação entre significado industrial e tecnologia.

A arquitetura não utiliza Kafka, PostgreSQL, Avro, Grafana ou qualquer outro componente como fonte primária da semântica industrial. Essas tecnologias materializam modelos e decisões previamente definidos no IPEM, nos documentos ARCH, ADR e Data Models.

A arquitetura resultante mantém três planos distintos:

| Plano | Responsabilidade |
|---|---|
| Industrial Data Plane | Aquisição, transporte, processamento e persistência da informação industrial |
| Analytical Plane | Contextualização, KPI, materialização e disponibilização para consumidores analíticos |
| Platform Observability Plane | Monitoramento operacional da infraestrutura de streaming |

---

### 3. As-Built Architecture Overview

```mermaid
flowchart LR

    subgraph OT["Industrial / Reference Domain"]
        RP["Reference Plant\nMilling M1"]
        MB["Modbus TCP\nPort 1502"]
        RP --> MB
    end

    subgraph ACQ["Industrial Acquisition"]
        AS["Acquisition Service\nPython"]
    end

    subgraph GOV["Contract & Identity Governance"]
        AR["Apicurio Registry\nAvro Contracts"]
        IC["Industrial Identity\nPostgreSQL"]
    end

    subgraph STREAM["Event Streaming"]
        K["Apache Kafka\nKRaft"]
        T1["ims.telemetry.observation"]
        T2["ims.context.transition"]

        K --- T1
        K --- T2
    end

    subgraph PROC["Industrial Processing"]
        PS["Processing Service\nContext Inference"]
    end

    subgraph PERSIST["Industrial Persistence"]
        PT["Telemetry Persistence"]
        PC["Context Persistence"]
        PG["PostgreSQL"]
    end

    subgraph ANALYTICS["Context & Analytics"]
        CTX["analytics.telemetry_contextualized"]
        KPI["KPI Materialization"]
        KRM["analytics.kpi_result_read_model"]
    end

    subgraph SERVING["Analytical Serving"]
        BI["BI / Analytical Consumers\nPower BI\nTableau / Looker compatible"]
    end

    subgraph OBS["Platform Observability"]
        KE["Kafka Exporter"]
        PR["Prometheus"]
        GR["Grafana"]
    end

    MB --> AS

    IC -. startup identity resolution .-> AS
    AR -. telemetry contract .-> AS

    AS -->|Telemetry Observation| T1

    T1 --> PS
    AR -. contract resolution .-> PS

    PS -->|Operational Context Transition| T2

    T1 --> PT
    T2 --> PC

    AR -. contract resolution .-> PT
    AR -. contract resolution .-> PC

    PT --> PG
    PC --> PG

    PG --> CTX
    CTX --> KPI
    KPI --> KRM
    KRM --> BI

    K --> KE
    KE --> PR
    PR --> GR
```

---

### 4. Runtime Topology

A implementação v1.0 utiliza uma combinação deliberada de containers Docker e serviços Python executados no host.

| Component | Runtime v1.0 | Interface principal | Responsabilidade |
|---|---|---|---|
| Reference Plant | Docker | Modbus TCP `1502` | Simulação determinística do domínio M1 |
| Acquisition Service | Python / Host | Modbus TCP, Kafka, PostgreSQL, Apicurio | Aquisição, identidade, transformação e publicação de telemetria |
| Apicurio Registry | Docker | HTTP `8080` | Governança dos contratos Avro |
| Apache Kafka | Docker | Host `9092`, Docker `19092` | Transporte event-driven |
| Processing Service | Python / Host | Kafka | Validação, reconstrução contratual e inferência de contexto |
| Telemetry Persistence | Python / Host | Kafka → PostgreSQL | Persistência idempotente de telemetria |
| Context Persistence | Python / Host | Kafka → PostgreSQL | Persistência temporal dos contextos operacionais |
| PostgreSQL | Docker | Host `5433` | Persistência industrial, contextual e analítica |
| Analytics Service | Python / Host | PostgreSQL | Materialização periódica ou one-shot de KPI |
| Kafka Exporter | Docker | `9308` | Exposição de métricas Kafka |
| Prometheus | Docker | `9090` | Coleta e armazenamento de métricas |
| Grafana | Docker | `3000` | Visualização da saúde da plataforma |
| Analytical Consumer | Externo | PostgreSQL | Consumo read-only do modelo analítico |

A opção por manter Acquisition, Processing, Persistence e Analytics como processos Python no host faz parte do estado real da v1.0. A containerização integral desses serviços não é requisito para caracterizar a Reference Implementation como concluída.

---

### 5. Industrial Acquisition Path

A aquisição utiliza o **Reference Plant** como origem industrial da implementação de referência.

O domínio expõe as variáveis da Moenda M1 por **Modbus TCP**, incluindo sinais associados à alimentação, acionamentos, moagem, lubrificação, embebição, caldo e bagaço.

O Acquisition Service executa o seguinte fluxo:

```text
Reference Plant
      ↓
Modbus TCP
      ↓
Read Windows
      ↓
Industrial Identity Resolution
      ↓
Telemetry Transformation
      ↓
Avro Serialization
      ↓
Apicurio Wire Format
      ↓
Kafka Producer
      ↓
ims.telemetry.observation
```

A resolução da identidade industrial é realizada contra PostgreSQL durante a inicialização.

O contrato Avro é resolvido junto ao Apicurio Registry antes da publicação dos eventos.

O Acquisition Service não delega ao Kafka a responsabilidade de definir identidade ou significado industrial.

---

### 6. Kafka Event Topology

A topologia implementada utiliza dois eventos principais.

| Topic | Semântica | Producer | Consumers |
|---|---|---|---|
| `ims.telemetry.observation` | Observação industrial | Acquisition Service | Processing Service, Telemetry Persistence |
| `ims.context.transition` | Transição de contexto operacional | Processing Service | Context Persistence |

Ambos os tópicos possuem três partições na implementação de referência.

A chave da telemetria preserva `variable_id`, mantendo ordenação relativa por variável.

O contexto utiliza identidade composta por escopo e definição contextual, preservando continuidade semântica das transições.

Os consumidores Kafka operam com grupos independentes, incluindo:

```text
ims-processing
ims-persistence-telemetry
ims-persistence-context
```

A arquitetura utiliza processamento **at-least-once**, com avanço do offset somente após conclusão bem-sucedida da responsabilidade do consumer.

---

### 7. Contract Governance

A troca de informação entre os serviços é governada por contratos Avro registrados no Apicurio Registry.

Os dois contratos fundamentais são:

```text
Telemetry Observation
Operational Context Transition
```

O wire format utilizado preserva o identificador de conteúdo do Registry, permitindo que consumidores reconstruam a mensagem a partir do contrato governado.

Apicurio atua como componente de **contract governance**, e não como parte da semântica industrial.

---

### 8. Processing and Operational Context

O Processing Service consome `ims.telemetry.observation`.

Seu papel é interpretar informação industrial governada e produzir informação contextual derivada.

A primeira implementação de contexto operacional é:

```text
milling_feed_load_condition
```

com estados:

```text
LOW
NORMAL
HIGH
```

A variável `cane_flow` funciona como evidência para inferência da condição de carga da moagem.

O Processing não publica continuamente o estado atual. Ele publica **transições contextuais significativas**, como:

```text
NORMAL → HIGH
HIGH → NORMAL
NORMAL → LOW
LOW → NORMAL
```

Essas transições são publicadas em:

```text
ims.context.transition
```

e preservam evidências, regra de inferência, versão e referência temporal.

---

### 9. Persistence Architecture

PostgreSQL materializa quatro domínios lógicos principais:

| Schema | Responsabilidade |
|---|---|
| `industrial` | Identidade e estrutura industrial |
| `telemetry` | Observações industriais persistidas |
| `context` | Definições e instâncias de contexto operacional |
| `analytics` | Informação analítica derivada e superfícies de consumo |

A evolução física da base é governada pelas migrations do projeto.

A sequência implementada compreende:

```text
001 — Industrial Identity
002 — Telemetry Persistence
003 — Context Persistence
004 — Contextualized Telemetry Read Model
005 — Analytics KPI
006 — KPI Result Read Model
007 — Analytics Consumer Access
008 — Analytical Quality Evidence
```

A persistência de telemetria e contexto é idempotente.

Eventos repetidos por replay Kafka não representam novas ocorrências industriais quando mantêm a mesma identidade.

---

### 10. Contextualized Industrial Read Model

A view:

```text
analytics.telemetry_contextualized
```

constitui a primeira superfície que associa explicitamente:

```text
Telemetry
   +
Industrial Identity
   +
 Process
   +
 Asset
   +
Operational Context
   +
Industrial Time
```

O vínculo temporal entre telemetria e contexto utiliza intervalo semiaberto:

```text
[valid_from, valid_to)
```

Uma observação pertence a um contexto quando:

```text
occurred_at >= valid_from

AND

occurred_at < valid_to
```

ou quando `valid_to` permanece aberto para o contexto vigente.

Esse modelo impede que consumidores analíticos precisem reconstruir a semântica temporal internamente.

---

### 11. Analytical Architecture

O primeiro KPI implementado é:

> **Average Bagasse Moisture by Feed Load Condition**

A escolha evita circularidade analítica: `cane_flow` participa da inferência do contexto, enquanto `bagasse_moisture` é utilizada como medida de desempenho observada dentro desse contexto.

O grão analítico combina:

```text
Industrial Scope
   +
Context Instance
   +
Context State
   +
Temporal Interval
```

A materialização utiliza identidade determinística do resultado, permitindo reprocessamento do mesmo grão sem criação artificial de novos resultados.

O Analytics Service suporta dois modos:

```text
ONE_SHOT
PERIODIC
```

e executa SQL de materialização sobre PostgreSQL.

---

### 12. Analytical Quality Evidence

A v1.0 preserva evidência agregada da qualidade das observações utilizadas na derivação de KPI.

O resultado analítico registra contagens de:

```text
GOOD
UNCERTAIN
BAD
UNKNOWN
```

e mantém regra e versão da avaliação analítica.

A superfície de leitura pode expor razões como:

```text
BAD_EVIDENCE_PRESENT
UNCERTAIN_EVIDENCE_PRESENT
ALL_SOURCE_QUALITY_UNKNOWN
UNKNOWN_EVIDENCE_PRESENT
ALL_EVIDENCE_GOOD
QUALITY_EVIDENCE_INCOMPLETE
```

Essa implementação deve ser interpretada como **Analytical Quality Evidence**.

Ela não constitui uma política completa de avaliação de qualidade da telemetria industrial, tema mantido fora do escopo da v1.0.

---

### 13. Analytical Serving Boundary

A superfície oficial de serving analítico da v1.0 é:

```text
analytics.kpi_result_read_model
```

Consumidores analíticos não recebem acesso direto às tabelas internas de materialização.

O papel:

```text
ims_analytics_reader
```

possui permissão de leitura apenas na superfície analítica governada.

A integração com Power BI foi validada utilizando um login consumidor dedicado.

Tableau e Looker permanecem consumidores compatíveis com o mesmo boundary SQL, mas não constituem requisito de aceitação da v1.0.

O IMS mantém a semântica analítica no lado da Engenharia de Dados, evitando transferir regras fundamentais para ferramentas de BI.

---

### 14. Platform Observability Architecture

Observabilidade da plataforma é deliberadamente separada de analytics industrial.

A implementação utiliza:

```text
Apache Kafka
      ↓
Kafka Exporter
      ↓
 Prometheus
      ↓
   Grafana
```

Componentes implementados:

| Component | Version / Image |
|---|---|
| Kafka | `apache/kafka:4.3.1` |
| Kafka Exporter | `danielqsj/kafka-exporter:v1.10.0` |
| Prometheus | `prom/prometheus:v3.16.0` |
| Grafana | `grafana/grafana:13.3.1` |

O Kafka utiliza dois listeners:

```text
PLAINTEXT_HOST://localhost:9092
PLAINTEXT://ims-kafka:19092
```

O primeiro atende os serviços Python executados no host.

O segundo atende comunicação container-to-container, inclusive Kafka Exporter.

O estado Kafka é persistido em volume Docker dedicado.

---

### 15. Observability Scope

A observabilidade v1.0 monitora a **plataforma de streaming**, não o processo industrial.

As métricas comprovadas incluem:

```text
Kafka Brokers
Topic Partitions
Topic Current Offset
Consumer Group Members
Consumer Group Current Offset
Consumer Group Lag
```

A implementação foi validada operacionalmente interrompendo o Processing Service enquanto a produção de eventos permanecia ativa.

O resultado observado foi:

```text
Processing ativo
      ↓
consumer lag ≈ 0

Processing interrompido
      ↓
Kafka continua recebendo eventos
      ↓
consumer lag aumenta

Processing reiniciado
      ↓
backlog é consumido
      ↓
consumer lag retorna para próximo de 0
```

Esse comportamento constitui a principal evidência de aceitação do plano de observabilidade definido pelo ADR-08.

Grafana não é a ferramenta primária para visualização de KPI industrial no IMS.

Seu papel é apresentar a saúde operacional da plataforma de dados.

---

### 16. Control Plane vs Data Plane

A arquitetura As-Built distingue explicitamente interações de controle das interações contínuas de dados.

```text
CONTROL PLANE

PostgreSQL
   └── Industrial Identity Resolution

Apicurio Registry
   └── Contract Resolution


DATA PLANE

Reference Plant
      ↓
Acquisition
      ↓
Kafka Telemetry
      ↓
Processing
      ↓
Kafka Context
      ↓
Persistence
      ↓
 PostgreSQL
      ↓
  Analytics
```

Essa separação reduz acoplamento e evita consultas desnecessárias aos componentes de governança durante cada passagem do fluxo industrial.

---

### 17. Validated End-to-End Flow

O vertical slice concluído na v1.0 é:

```text
Industrial Signal
      ↓
 Modbus TCP
      ↓
 Acquisition
      ↓
Industrial Identity
      ↓
 Avro Contract
      ↓
Kafka Telemetry Event
      ↓
 Processing
      ↓
Operational Context
      ↓
Kafka Context Event
      ↓
Telemetry + Context Persistence
      ↓
Contextualized Read Model
      ↓
KPI Materialization
      ↓
Analytical Read Model
      ↓
Read-Only Analytical Consumer
```

Em paralelo:

```text
Kafka Runtime
      ↓
Kafka Exporter
      ↓
 Prometheus
      ↓
  Grafana
```

Com isso, o IMS demonstra um ciclo de vida completo de informação industrial, desde sua origem operacional até consumo analítico e observabilidade da infraestrutura responsável pelo transporte.

---

### 18. Architectural Boundaries

O IMS v1.0 não pretende substituir:

```text
DCS
SCADA
PLC Control Logic
Historian proprietário
MES
ERP
Industrial Cybersecurity Platform
Enterprise Data Platform
```

A solução atua como uma implementação de referência da camada de **Industrial Data Engineering**, organizando aquisição, identidade, transporte, contratos, contexto, persistência e disponibilização analítica.

ISA-95, ISA-18.2, IEC 62682, IEC 62443 e referências relacionadas são utilizadas como orientação conceitual quando aplicáveis, e não como imposição normativa integral sobre a arquitetura.

---

### 19. Deployment Boundary

A v1.0 não deve ser caracterizada como arquitetura production-ready.

Os seguintes itens permanecem fora do escopo de aceitação:

| Capability | v1.0 |
|---|---|
| High Availability | Não implementada |
| Multi-broker Kafka | Não implementado |
| Kubernetes | Não utilizado |
| Centralized Secret Management | Não implementado |
| Full CI/CD | Não implementado |
| Disaster Recovery automatizado | Não implementado |
| Distributed Tracing | Não implementado |
| Full Telemetry Quality Policy | Adiado |
| Containerização integral dos serviços Python | Adiada |
| Multi-plant deployment | Fora do escopo |
| Enterprise Data Platform integration | Evolução futura |

Esses itens representam industrialização futura, não lacunas no objetivo da Reference Implementation.

---

### 20. Implementation Status

A arquitetura v1.0 encontra-se implementada e funcional nas seguintes dimensões:

| Capability | Status |
|---|---|
| Industrial Reference Domain | Implemented |
| Modbus Acquisition | Implemented |
| Industrial Identity | Implemented |
| Avro Contracts | Implemented |
| Schema Registry | Implemented |
| Kafka Event Streaming | Implemented |
| Telemetry Processing | Implemented |
| Operational Context Inference | Implemented |
| Telemetry Persistence | Implemented |
| Context Persistence | Implemented |
| Contextualized Read Model | Implemented |
| KPI Materialization | Implemented |
| Analytical Quality Evidence | Implemented |
| Analytical Read Model | Implemented |
| Read-Only BI Boundary | Implemented |
| Kafka Platform Observability | Implemented |
| Consumer Lag Validation | Validated |

---

### 21. As-Built Statement

A arquitetura registrada neste documento representa o estado implementado do:

> **Industrial Mill Streaming — IMS v1.0**

O projeto demonstra que uma solução de Engenharia de Dados Industrial pode ser construída a partir do domínio do processo e evoluir progressivamente até uma arquitetura event-driven, contextualizada, governada, persistente, analítica e observável.

A tecnologia materializa o modelo.

Ela não define seu significado.

> **Modelar primeiro. Construir depois. Evoluir continuamente.**

---

### 22. Repository Consistency Notes Before v1.0.0

A revisão final do repositório identificou pontos de housekeeping que não alteram a arquitetura, mas devem ser normalizados antes da tag `v1.0.0`.

O diretório atualmente publicado como:

```text
service/analitytics_service
```

deve ser revisado para a nomenclatura pretendida:

```text
service/analytics-service
```

ou outra convenção definitiva adotada pelo projeto.

O Analytics Service referencia:

```text
database/analytics/materialize_average_bagasse_moisture.sql
```

e esse artefato deve estar presente no repositório da release.

O arquivo:

```text
infrastructure/observability/.env
```

não deve manter credenciais reais versionadas. Para a release pública, recomenda-se utilizar:

```text
.env.example
```

com valores de exemplo e manter `.env` no `.gitignore`.

Esses ajustes são de consistência e segurança do repositório e não modificam a arquitetura As-Built descrita neste documento.
