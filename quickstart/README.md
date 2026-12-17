# Quickstart (demonstração)

Este é um caminho curto para comprovar, em poucos minutos, que o núcleo do IMS roda: a infraestrutura de streaming sobe e a suíte de testes do gerador de dados industriais valida o comportamento determinístico da simulação.

> Escopo da demonstração: infraestrutura mínima + testes. Dados reais de planta, credenciais e o runbook operacional completo dos serviços não fazem parte deste repositório público.

## Pré-requisitos

- Docker com Docker Compose
- Python 3.12 ou superior

## 1. Clonar o repositório

```bash
git clone https://github.com/CFNascimento86/Industrial-Mill-Streaming.git
cd Industrial-Mill-Streaming
```

## 2. Subir o Kafka

O Compose do Kafka usa um volume e uma rede externos, criados uma única vez:

```bash
docker volume create ims-kafka-data
docker network create ims-kafka-observability
docker compose -f infrastructure/kafka/docker-compose.kafka.yml up -d
```

Verifique se o broker responde listando os tópicos (a lista pode vir vazia em uma instalação nova — o importante é o comando responder sem erro de conexão):

```bash
docker exec ims-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

## 3. Rodar os testes do gerador de dados

```bash
cd industrial-data-generator
python -m venv .venv
```

Ative o ambiente virtual — no Windows (PowerShell): `.venv\Scripts\Activate.ps1` — no Linux/macOS: `source .venv/bin/activate`. Depois:

```bash
pip install -e ".[test]"
python -m pytest -q
```

Resultado esperado: a suíte passa, validando determinismo, transição de cenários, correlação causal e invariância de ordem do modelo sintético da moenda.

## Para onde ir depois

- Arquitetura e decisões: `../docs/architecture/` e `../docs/adr/`
- Contratos de informação (Avro): `../contracts/`
- Catálogo de informações da moenda: `../information-catalog/`
- Serviços: `../service/`
