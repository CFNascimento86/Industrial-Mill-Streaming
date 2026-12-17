# Industrial Mill Streaming (IMS)

> **Industrial Data Engineering for Smart Manufacturing**

O **Industrial Mill Streaming (IMS)** é um projeto de referência em Engenharia de Dados Industrial que demonstra como dados de processo podem evoluir desde sua aquisição em ambiente industrial até informação contextualizada, persistida, analítica e observável. Partimos do conceito em como construir uma arquitetura de dados industriais moderna utilizando tecnologias abertas, reduzindo a dependência de plataformas proprietárias e oferecendo uma alternativa flexível, escalável e economicamente sustentável para projetos de integração OT/IT.

Utilizando como domínio de referência a Moenda de uma usina sucroenergética, o projeto combina modelagem industrial, arquitetura orientada a eventos, contratos de informação, processamento contextual, persistência, analytics e observabilidade.

O objetivo não é apenas demonstrar tecnologias, mas apresentar uma abordagem estruturada para modelar processos industriais, organizar eventos de negócio e construir soluções escaláveis para a Indústria 4.0.

![Arquitetura geral](https://github.com/CFNascimento86/Industrial-Mill-Streaming/blob/main/images/Moenda_conectada.png)

---
> **Demonstração:** um caminho curto para comprovar que o núcleo do IMS roda a infraestrutura de streaming e testes do gerador de dados. Está em [`quickstart/`](quickstart/README.md).
---

## Sobre o Projeto

A transformação digital da indústria tem ampliado a necessidade de integrar, de forma eficiente, os ambientes de **Tecnologia Operacional (OT)** e **Tecnologia da Informação (IT)**. Embora existam soluções consolidadas para esse desafio, muitas delas estão associadas a ecossistemas proprietários, que podem limitar a flexibilidade arquitetural, a personalização da solução e a independência tecnológica.

O **Industrial Mill Streaming (IMS)** nasceu para demonstrar uma abordagem complementar: projetar uma arquitetura moderna de dados industriais utilizando **tecnologias abertas**, amplamente adotadas pela comunidade, sem abrir mão de robustez, escalabilidade e boas práticas de engenharia.

Mais do que integrar tecnologias, o IMS parte de um princípio fundamental: **a arquitetura deve ser construída a partir do domínio industrial**. Por isso, todo o projeto é desenvolvido com base na modelagem de um processo produtivo real, permitindo que ativos, instrumentação, telemetria, eventos e indicadores sejam representados de forma consistente antes mesmo da implementação.

O resultado é um projeto de referência em Engenharia de Dados Industrial que demonstra como soluções abertas podem apoiar iniciativas de integração OT/IT, servir como base para estudos, prototipação e desenvolvimento de arquiteturas personalizadas, mantendo o foco na engenharia do domínio e não na dependência de um fornecedor específico.

## Arquitetura em Alto Nível

O Industrial Mill Streaming organiza o fluxo de dados industriais em etapas bem definidas, desde a aquisição das informações em campo até sua disponibilização para aplicações analíticas e suporte à tomada de decisão.

```text
Processo Industrial
        │
        ▼
Aquisição de Dados
        │
        ▼
Streaming de Eventos
        │
        ▼
   Persistência
        │
        ▼
 Disponibilização
        │
        ▼
 Consumo dos Dados
```

Cada etapa representa uma responsabilidade arquitetural específica e permanece desacoplada das tecnologias utilizadas em sua implementação.

Essa abordagem permite que a solução evolua ao longo do tempo sem comprometer seus princípios de engenharia.

Os componentes, tecnologias e decisões arquiteturais que materializam esse fluxo encontram-se documentados na seção **Architecture**.

## Diferenciais

O Industrial Mill Streaming foi concebido para demonstrar que projetos de Engenharia de Dados Industrial podem ser desenvolvidos com foco no domínio do processo, utilizando arquiteturas modernas e tecnologias abertas.

Antes da implementação tecnológica, o projeto define:

- processos;

- ativos;

- instrumentação;

- identidade industrial;

- telemetria;

- eventos;

- contexto operacional;

- temporalidade;

- indicadores;

- contratos de informação.
  
*Seus principais diferenciais incluem:*

### Modelagem orientada ao domínio industrial

O projeto é estruturado a partir de um processo produtivo real. Ativos, instrumentação, telemetria, eventos e indicadores são modelados antes da implementação da solução.

### Arquitetura orientada a eventos

A integração entre os componentes é baseada em eventos, favorecendo desacoplamento, escalabilidade e evolução contínua da arquitetura.

### Arquitetura baseada em tecnologias abertas

O IMS demonstra como arquiteturas modernas de integração OT/IT podem ser construídas utilizando tecnologias abertas, reduzindo a dependência de ecossistemas proprietários e ampliando a flexibilidade para desenvolvimento de soluções personalizadas.

### Engenharia antes da implementação

Toda a solução é especificada antes do desenvolvimento por meio do **Industrial Process & Event Model (IPEM)** e dos documentos de arquitetura, promovendo rastreabilidade entre requisitos, decisões técnicas e código.

### Projeto com abordagem profissional

O IMS não busca apenas demonstrar tecnologias. Seu propósito é demonstrar como projetar arquiteturas de dados industriais consistentes, sustentáveis e orientadas ao domínio, utilizando tecnologias abertas e boas práticas de engenharia.

---

**Explore a documentação para conhecer a modelagem do domínio, a arquitetura e as decisões de engenharia que sustentam o projeto.**
````
├── README.md     
│
├── docs/
│    │
│    ├── IPEM/
│    │     ├── IPEM-01 - Introduction.md
|    │     ├── IPEM-02 - Business-Context.md
|    │     ├── IPEM-03 - Reference-Domain.md
|    │     ├── IPEM-04 - Process-Model.md
|    │     ├── IPEM-05 - Asset-Model.md
|    │     ├── IPEM-06 - Instrumentation-Model.md
|    │     ├── IPEM-07 - Telemetry-Model.md
|    │     ├── IPEM-08 - Event-Model.md
|    │     └── IPEM-09 - KPI-Model.md    
|    |
│    ├── architecture/
|    |     ├── ARCH-00 — Architecture Philosophy.md
│    │     ├── ARCH-01 — Overall Architecture.md
|    │     ├── ARCH-02 — Data Architecture.md
|    │     ├── ARCH-03 — Integration Architecture.md
|    │     ├── ARCH-04 — Infrastructure Architecture.md
|    │     ├── ARCH-05 — Security Architecture.md
|    │     ├── ARCH-06 — Analytics Architecture.md
|    |     └── ARCH-07 — As-Built Architecture.md
|    │
│    ├── adr/
|    |     ├── ADR-00 - Architecture-Decision.md
|    |     ├── ADR-01 - Event-Driven-Integration.md 
|    │     ├── ADR-02 - Industrial-Data-Aquisition.md
|    │     ├── ADR-03 - Industrial-Data-Persistence.md
|    │     ├── ADR-04 - Industrial-Information-Contracts.md
|    │     ├── ADR-05 - Event-Processing.md
|    │     ├── ADR-06 - Kafka-Event-Topology.md
|    │     ├── ADR-07 - Containerized.md
|    │     └── ADR-08 - Data-Platform-Observability.md
│    |
|    └── data-model/
│          ├── DM-01 - Conceptual-Industrial.md
|          ├── DM-02 - Industrial-Identity-Model.md
|          ├── DM-03 - Industrial-Temporal-Model.md
|          ├── DM-04 - Operational-Context-Model.md
|          ├── DM-05 - KPI-Model.md
|          ├── DM-06 - Logical-Data-Model.md
|          └── DM-07 - Physical-Data-Model.md
|
|   
├── information-catalog/
|     ├── README.md
|     └── milling-information-catalog.yaml
|
|
├── database/
|     ├── migrations/
│     |     ├── 001_industrial_identity.sql
|     |     ├── 002_telemetry_persistence.sql
|     |     ├── 003_context_persistence.sql
|     |     ├── 004_contextualized_telemetry_read_model.sql
|     |     ├── 005_analytics_kpi.sql
|     |     ├── 006_kpi_result_read_model.sql
|     |     ├── 007_analytics_consumer_access.sql
|     |     └── 008_analytics_quality.sql
|     |
|     ├── seeds/
|     |     ├── processes.yaml
|     |     ├── assets.yaml
|     |     ├── sources.yaml
|     |     ├── variables.yaml
|     |     └── variables_sources.yaml
|     |
|     └── bootstrap.py
|
|
├── contracts/
│     ├── telemetry/
│     |     ├── README.md
│     |     └── telemetry-observation-v1.avsc
│     |    
|     └── context/
|           └── operational-context-transition-v1.avsc
|
|
├── infrastructure/
|      ├── apicurio/
|      |     ├── bootstrap.py
|      |     ├── bootstrap-config.json
|      |     └── bootstrap-context-config.json
|      |
|      ├── kafka/
|      |     └── docker-compose.kafka.yml
|      |
|      └── observability/
|            ├── grafana
|            |     ├── dashboards/
|            |     |     ├── dashboards.yml
|            |     |     └── ims-kafka-streaming.json            
|            |     |
|            |     └── datasources/
|            |           └── prometheus.yml
|            |
|            ├── prometheus/
|            |     └── prometheus.yml
|            |
|            ├── .env
|            └── docker-compose.observability.yml
|
| 
├── industrial-data-generator/
|    ├── src/   
|    |    ├── process/
|    |    |     ├── __init__.py
|    |    |     ├── engine.py
|    │    │     └── state.py
|    |    |
|    │    ├── scenarios/
|    |    |     ├── __init__.py
|    |    |     └── engine.py
|    |    |
|    │    ├── signals/
|    |    |     ├── __init__.py
|    |    |     ├── base.py
|    │    │     ├── bounded_variation.py
|    │    │     ├── load_correlated.py
|    │    │     ├── process_driver.py
|    │    │     ├── process_correlated.py
|    │    │     └── slow_thermal.py
|    |    |
|    │    ├── config/
|    |    |     ├── __init__.py
|    |    |     ├── loader.py
|    |    |     └── factory.py
|    │    |
|    |    ├── modbus/
|    │    |     ├── __init__.py
|    │    |     ├── model.py
|    │    |     ├── encoder.py
|    |    |     ├── factory.py
|    |    |     ├── runtime.py
|    │    |     └── server.py    
|    |    |
|    |    └── main.py
|    |
|    |
|    ├── scripts/
│    |    ├── modbus_black_box_client.py
|    |    └── set_scenario.ps1
|    |
|    |
|    ├── config/
|    │    ├── process.yaml
|    │    ├── reference_modbus_model.yaml
|    │    └── scenarios.yaml
|    |
|    |
|    ├── pyproject.toml
|    └── Dockerfile
|
│
└── services/
     ├── acquisition-service/
     |     ├── config/
     |     │     └── modbus_mapping.yaml
     |     │
     |     ├── src/
     |     │     ├── __init__.py
     |     |     ├── apicurio_wire.py
     |     |     ├── avro_codec.py
     |     │     ├── client.py
     |     |     ├── contract.py
     |     |     ├── cycle_processor.py
     |     │     ├── decoder.py
     |     |     ├── identity.py
     |     |     ├── kafka_producer.py
     |     │     ├── model.py
     |     │     ├── mapping.py
     |     |     ├── model.py
     |     |     ├── postgres_identity.py
     |     |     ├── registry_client.py
     |     |     ├── runtime.py
     |     |     ├── telemetry_publisher.py
     |     |     ├── transformer.py
     |     │     └── main.py
     |     │
     |     └── pyproject.toml
     |
     |
     ├── processing-service/
     |     ├── config/
     |     |     └── context_inference.yaml
     |     |
     |     ├── src/
     |     │     ├── __init__.py
     |     |     ├── apicurio_wire.py
     |     |     ├── avro_codec.py
     |     |     ├── context_avro_codec.py
     |     |     ├── context_kafka_producer.py
     |     |     ├── context_kafka.py
     |     |     ├── context_processor.py
     |     |     ├── context_publisher.py
     |     |     ├── context_state_recovery.py
     |     |     ├── context.py
     |     │     ├── contract.py
     |     │     ├── kafka_consumer.py
     |     │     ├── load_condicion.py
     |     │     ├── process_identity.py
     |     │     ├── registry_client.py
     |     │     ├── telemetry_decoder.py
     |     │     └── main.py
     |     |
     |     └── pyproject.toml
     |
     |
     ├── analitics-service/
     |     ├── src/
     |     │     ├── __init__.py
     |     |     ├── materializer.py
     |     │     └── main.py
     |     |
     |     └── pyproject.toml
     |
     |
     └── persistence-service/
           ├── src/
           │     ├── __init__.py
           |     ├── apicurio_wire.py
           |     ├── avro_codec.py
           |     ├── context_avro_codec.py
           |     ├── context_kafka_consumer.py
           |     ├── context_main.py
           |     ├── context_repository.py
           │     ├── contract.py
           |     ├── kafka_consumer.py
           |     ├── registry_client.py
           |     ├── telemetry_decoder.py
           │     └── telemetry_repository.py
           |
           └── pyproject.toml
````
