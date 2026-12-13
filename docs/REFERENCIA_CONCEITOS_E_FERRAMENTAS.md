# Material de Referência — Conceitos, Termos e Ferramentas

**Voltar ao início:** [README principal](../README.md) | **Guias:** [Trilha 1](GUIA_TRILHA_1_OFFLINE.md) • [Trilha 2](GUIA_TRILHA_2_DOCKER.md) • [Trilha 3](GUIA_TRILHA_3_CI.md) | **Slides:** [Apresentação do Aluno](apresentacao_projeto_final_alunos.html)

Este guia traduz, de forma direta e sem jargões obscuros, **cada conceito, sigla e ferramenta** que aparece ao longo do Projeto Final. Você pode consultá-lo sempre que encontrar um termo novo nos roteiros ou nos arquivos de configuração.

---

## Índice

- [1. Fundamentos da Missão e Observabilidade](#1-fundamentos-da-missão-e-observabilidade)
  - [Observabilidade vs. Monitoramento Tradicional](#observabilidade-vs-monitoramento-tradicional)
  - [Dinâmica Chapéu Preto vs. Chapéu Azul](#dinâmica-chapéu-preto-vs-chapéu-azul)
  - [Log Estruturado (JSON)](#log-estruturado-json)
  - [Canal Operacional vs. Trilha de Auditoria](#canal-operacional-vs-trilha-de-auditoria)
  - [Métrica, Contador e Janela Deslizante](#métrica-contador-e-janela-deslizante)
  - [Trace Distribuído, Span e Waterfall](#trace-distribuído-span-e-waterfall)
- [2. Privacidade, Segurança e Regulação](#2-privacidade-segurança-e-regulação)
  - [PII (Dados Pessoais) e Segredos (Tokens / Chaves)](#pii-dados-pessoais-e-segredos-tokens--chaves)
  - [LGPD e PCI-DSS Req. 10](#lgpd-e-pci-dss-req-10)
  - [Resolução CMN 4.893 e ISO/IEC 27001](#resolução-cmn-4893-e-isoiec-27001)
  - [Cadeia de Custódia, Dossiê JSON e SHA-256](#cadeia-de-custódia-dossiê-json-e-sha-256)
- [3. Ferramentas de Observabilidade do Projeto](#3-ferramentas-de-observabilidade-do-projeto)
  - [OpenTelemetry, OTLP e OTel Collector](#opentelemetry-otlp-e-otel-collector)
  - [OTTL e `transform/scrub_pii`](#ottl-e-transformscrub_pii)
  - [Grafana Loki, LogQL e Derived Fields](#grafana-loki-logql-e-derived-fields)
  - [Grafana Tempo, TraceQL e Prova Negativa (`!~`)](#grafana-tempo-traceql-e-prova-negativa-)
  - [Prometheus, `increase(...[5m])` e `for: 0m`](#prometheus-increase5m-e-for-0m)
  - [Grafana (Dashboards e Explore)](#grafana-dashboards-e-explore)
- [4. DevSecOps, Supply Chain e Infraestrutura](#4-devsecops-supply-chain-e-infraestrutura)
  - [Esteira CI/CD, SAST e Bypass de Portão](#esteira-cicd-sast-e-bypass-de-portão)
  - [Supply Chain Security e SBOM](#supply-chain-security-e-sbom)
  - [Dependências Transitivas e CVEs](#dependências-transitivas-e-cves)
  - [OPA (Open Policy Agent) e Rego v1](#opa-open-policy-agent-e-rego-v1)
  - [Docker Compose e Volumes Somente Leitura (`:ro`)](#docker-compose-e-volumes-somente-leitura-ro)
  - [GitHub Actions e Portão de CI](#github-actions-e-portão-de-ci)
- [5. Mapa Rápido: Onde Cada Item Aparece no Projeto](#5-mapa-rápido-onde-cada-item-aparece-no-projeto)

---

## 1. Fundamentos da Missão e Observabilidade

### Observabilidade vs. Monitoramento Tradicional
- **Monitoramento** responde *"o sistema está de pé ou caiu?"* olhando para sintomas conhecidos (ex.: CPU acima de 90%).
- **Observabilidade** permite investigar *"por que exatamente isso aconteceu?"* mesmo quando o problema é inédito, cruzando **Logs**, **Métricas** e **Traces** produzidos pela aplicação — neste projeto, gerados por [`esteira-app/app.py`](../esteira-app/app.py).

### Dinâmica Chapéu Preto vs. Chapéu Azul
- **Chapéu Preto (simulação controlada):** você dispara falhas reais de segurança de propósito (vazar dados no log, pular etapa de segurança ou publicar pacote sem procedência) para ver como a telemetria atual não enxerga ou não bloqueia o risco.
- **Chapéu Azul (defesa e comprovação):** logo em seguida, você altera arquivos reais de configuração/política e usa as ferramentas de observabilidade para **provar** que a brecha foi fechada.

### Log Estruturado (JSON)
- Em vez de imprimir frases soltas em texto (`"Pagamento falhou para Joao"`), a aplicação grava um registro estruturado em formato **JSON** com chaves e valores claros (`"channel": "app"`, `"trace_id": "..."`, `"outcome": "recorded"`).
- **Por que isso importa:** ferramentas de busca como o **Loki** conseguem filtrar instantaneamente qualquer campo usando `| json`, sem precisar adivinhar texto com expressões complicadas.

### Canal Operacional vs. Trilha de Auditoria
- **Canal operacional (`channel="app"`):** usado diariamente por desenvolvedores e SREs para depurar erros de sistema. **Nunca** deve guardar CPF, número de cartão ou chaves secretas em texto claro.
- **Canal de auditoria (`channel="audit"`):** registro restrito focado em **quem fez o quê e quando** (`actor`, `action`, `outcome`), exigido por auditorias de segurança e reguladores financeiros para garantir não-repúdio (ninguém consegue apagar ou negar que a ação aconteceu).
- Na **Rodada 1**, aprendemos a mascarar o canal `app` preservando o canal `audit` e o `trace_id` intactos em [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml).

### Métrica, Contador e Janela Deslizante
- **Métrica:** número resumido medido ao longo do tempo (ex.: quantas vezes um portão foi pulado). Ocupa pouquíssimo espaço e serve muito bem para gráficos e alertas rápidos.
- **Contador (*Counter*):** métrica que só sobe (0, 1, 2, 3...) durante a vida do serviço, como `cicd_gate_bypass_total` usada no **Prometheus**.
- **Janela deslizante (`[5m]`):** olha continuamente para os últimos 5 minutos a partir do instante atual. À medida que o tempo anda, eventos com mais de 5 minutos saem da janela.

### Trace Distribuído, Span e Waterfall
- **Trace distribuído:** é a "ficha de viagem completa" de uma execução do início ao fim (identificada por um código hexadecimal único de 32 caracteres chamado **`trace_id`**).
- **Span:** cada etapa individual dentro dessa viagem. Na esteira deste projeto, uma execução completa tem um span raiz (**Root Span**) chamado `pipeline.run` e spans filhos:
  1. `build.package`
  2. `security.sast_scan`
  3. `supplychain.sbom_check`
  4. `deploy.production`
- **Waterfall (gráfico em cascata):** desenho visual em barras horizontais que mostra a ordem, duração e eventual ausência de cada span dentro de um trace no **Grafana Tempo**.

---

## 2. Privacidade, Segurança e Regulação

### PII (Dados Pessoais) e Segredos (Tokens / Chaves)
- **PII (*Personally Identifiable Information*):** qualquer dado que identifique diretamente uma pessoa, como **CPF**, e-mail ou telefone. No Ataque 1, um CPF fictício (`123.456.789-00`) vaza no log.
- **Segredos / Tokens (`api_token`):** credenciais de sistema (como `sk_live_987654321`) que dão acesso a APIs de pagamento ou nuvem. Se vazarem em um log compartilhado, qualquer pessoa com acesso ao painel de logs pode se passar pela aplicação.

### LGPD e PCI-DSS Req. 10
- **LGPD (Lei Geral de Proteção de Dados):** exige proteção técnica contra exposição indevida de dados pessoais (minimização e mascaramento em ambientes operacionais).
- **PCI-DSS (*Payment Card Industry Data Security Standard*, Requisito 10):** padrão global de segurança para pagamentos que obriga a manter trilhas de auditoria íntegras e rastreáveis **sem** expor segredos/dados sensíveis em logs comuns.

### Resolução CMN 4.893 e ISO/IEC 27001
- **Resolução CMN 4.893 (Banco Central do Brasil):** exige política formal de segurança cibernética, monitoramento contínuo de controles e capacidade de detectar e registrar violações rapidamente.
- **ISO/IEC 27001:** norma internacional de gestão de segurança da informação que cobra evidências rastreáveis de controles preventivos (como SAST e SBOM) e detetives (alertas imediatos quando controles são contornados).

### Cadeia de Custódia, Dossiê JSON e SHA-256
- **Hash SHA-256:** é uma "impressão digital" matemática de 64 caracteres gerada a partir do conteúdo exato de um arquivo. Se alguém alterar uma única vírgula no arquivo depois, o hash SHA-256 muda completamente.
- **Cadeia de Custódia:** garantia auditável de que as evidências entregues não foram adulteradas após a verificação.
- No fechamento, [`politicas/gerar_dossie.py`](../politicas/gerar_dossie.py) gera `dist/dossie_compliance.json` (resumo de conformidade) e `dist/MANIFEST.sha256` (lista com os hashes de todos os arquivos verificados).

---

## 3. Ferramentas de Observabilidade do Projeto

### OpenTelemetry, OTLP e OTel Collector
- **OpenTelemetry (OTel):** padrão aberto e neutro para gerar, coletar e enviar logs, métricas e traces sem prender o código a um único fornecedor.
- **OTLP (*OpenTelemetry Protocol*):** o "idioma universal" em que a aplicação envia telemetria para o Collector — porta `4317` (gRPC) e porta `4318` (HTTP), configuradas em [`docker-compose.yml`](../docker-compose.yml).
- **OTel Collector:** funciona como uma **portaria central** entre a aplicação e os bancos de observabilidade. Ele tem 3 blocos por pipeline:
  1. `receivers`: quem recebe os dados (`otlp`).
  2. `processors`: quem limpa, filtra ou agrupa os dados no meio do caminho (`memory_limiter`, `transform/scrub_pii`, `batch`).
  3. `exporters`: para onde os dados tratados são enviados (`otlphttp/loki`, `otlp/tempo`, `prometheus`).

### OTTL e `transform/scrub_pii`
- **OTTL (*OpenTelemetry Transformation Language*):** linguagem declarativa usada dentro do OTel Collector para modificar campos e mensagens de telemetria em trânsito, antes mesmo de serem gravados no banco de logs.
- **`transform/scrub_pii`:** nome dado ao processador configurado em [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml) que substitui CPF e `api_token` por `"***"` somente quando `attributes["channel"] != "audit"`.

### Grafana Loki, LogQL e Derived Fields
- **Grafana Loki:** banco especializado em armazenar e buscar logs usando rótulos (*labels*), configurado em [`observability/loki-config.yaml`](../observability/loki-config.yaml).
- **LogQL:** linguagem de consulta do Loki. Exemplo usado na Rodada 1: `{service_name="esteira-cicd"} | json` (lê todos os logs da esteira e interpreta os campos JSON para filtragem).
- **Derived Fields (Campos Derivados):** recurso configurado em [`observability/grafana/provisioning/datasources/datasources.yaml`](../observability/grafana/provisioning/datasources/datasources.yaml) que transforma automaticamente o `trace_id` exibido dentro de um log no Loki em um **botão clicável** que abre o trace correspondente no Grafana Tempo.

### Grafana Tempo, TraceQL e Prova Negativa (`!~`)
- **Grafana Tempo:** banco especializado em armazenar traces distribuídos sem precisar indexar todo o payload, configurado em [`observability/tempo-config.yaml`](../observability/tempo-config.yaml).
- **TraceQL:** linguagem de busca do Tempo que permite filtrar traces pela estrutura de seus spans.
- **Prova Negativa (`!~`):** operador estrutural do TraceQL que significa *"encontre traces em que o padrão à esquerda **não** coexista com o padrão à direita (ou um trace que contém o segundo bloco sem o primeiro)"*. Na **Rodada 2**, ele isola exatamente o deploy em produção (`deploy.production`) que **pulou** a verificação de segurança (`security.sast_scan`).

### Prometheus, `increase(...[5m])` e `for: 0m`
- **Prometheus:** banco de séries temporais e motor de alertas, configurado em [`observability/prometheus.yml`](../observability/prometheus.yml) para coletar métricas (*scraping*) do Collector na porta `8889` a cada 5 segundos.
- **`increase(cicd_gate_bypass_total[5m])`:** calcula quantas unidades o contador de bypass subiu dentro da janela deslizante dos últimos 5 minutos.
- **Estados de um alerta no Prometheus:**
  - `Inactive` (verde): condição não foi atingida.
  - `Pending` (amarelo): condição foi atingida, aguardando o tempo definido em `for:`.
  - `FIRING` (vermelho): tempo de `for:` foi cumprido e o alerta disparou.
- **Por que `for: 0m` em compliance:** oscilações normais de CPU podem esperar `5m` para evitar alarme falso, mas um **bypass de portão de segurança** é um evento grave e pontual; com `for: 0m`, ele entra em `FIRING` imediatamente após o primeiro scrape.

### Grafana (Dashboards e Explore)
- **Grafana:** interface visual unificada na porta `3000` que conecta Loki, Tempo e Prometheus em um só lugar.
- **Explore:** modo de investigação livre para digitar consultas LogQL (Loki) e TraceQL (Tempo).
- **Dashboard pré-provisionado:** painel pronto em [`observability/grafana/dashboards/painel_projeto_final.json`](../observability/grafana/dashboards/painel_projeto_final.json) acessível em `/d/projeto-final-obs`, que consolida contadores de eventos, alertas, bloqueios SBOM e fluxo de logs.

---

## 4. DevSecOps, Supply Chain e Infraestrutura

### Esteira CI/CD, SAST e Bypass de Portão
- **CI/CD (*Continuous Integration / Continuous Delivery*):** fluxo automatizado que compila, testa e publica alterações de código até produção.
- **SAST (*Static Application Security Testing*):** ferramenta de análise estática que lê o código-fonte antes da compilação/deploy procurando falhas de segurança e vulnerabilidades conhecidas.
- **Bypass de Portão:** prática perigosa (comum em "deploys de emergência") de desativar etapas obrigatórias de segurança para publicar mais rápido sem deixar rastros óbvios.

### Supply Chain Security e SBOM
- **Supply Chain Security (Segurança da Cadeia de Suprimentos de Software):** conjunto de controles que garante que bibliotecas de terceiros e pacotes publicados são autênticos, rastreáveis e livres de adulterações.
- **SBOM (*Software Bill of Materials*):** pense nele como a **"tabela nutricional" de um software** — um inventário padronizado listando todas as bibliotecas e versões que compõem aquele pacote antes de ir para produção.

### Dependências Transitivas e CVEs
- **Dependência transitiva:** uma biblioteca que você não instalou diretamente, mas que veio "de carona" porque outra biblioteca sua precisa dela.
- **CVE (*Common Vulnerabilities and Exposures*):** identificador público oficial de uma falha de segurança descoberta em um software ou biblioteca. Sem um **SBOM**, quando surge uma CVE crítica nova, a equipe não sabe rapidamente quais serviços em produção estão vulneráveis.

### OPA (Open Policy Agent) e Rego v1
- **Policy-as-Code (Política como Código):** em vez de deixar regras de compliance apenas em PDFs, você escreve as regras em arquivos versionáveis que máquinas conseguem validar automaticamente.
- **OPA (*Open Policy Agent*):** motor de decisão leve que recebe dados de entrada em JSON e responde se a ação é permitida ou bloqueada.
- **Rego v1:** linguagem usada pelo OPA em [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego). Na **Rodada 3**, o portal chama `opa eval --stdin-input` passando `{"sbom": {"present": false}}` e avalia a regra `deny`.

### Docker Compose e Volumes Somente Leitura (`:ro`)
- **Docker Compose:** ferramenta que lê [`docker-compose.yml`](../docker-compose.yml) e sobe todos os 6 serviços conectados na mesma rede virtual com um único comando.
- **Volume montado com `:ro` (*Read-Only*):** compartilha uma pasta da sua máquina dentro do container apenas para leitura (`./politicas:/app/politicas:ro`). É por isso que, ao editar `sbom_policy.rego`, o container `esteira-app` passa a aplicar a regra nova **instantaneamente**, sem precisar reconstruir a imagem (`rebuild`).

### GitHub Actions e Portão de CI
- **GitHub Actions:** plataforma de automação executada na nuvem do GitHub a partir de arquivos YAML em `.github/workflows/`.
- Na **Trilha 3**, o arquivo [`.github/workflows/observability_gate.yml`](../.github/workflows/observability_gate.yml) instala o OPA no servidor do GitHub, valida a política Rego com `opa eval` e executa [`selfcheck.py`](../selfcheck.py) automaticamente a cada `git push`.

---

## 5. Mapa Rápido: Onde Cada Item Aparece no Projeto

| Conceito / Ferramenta | Rodada | Onde Enxergar ou Editar no Projeto |
| :--- | :---: | :--- |
| **Logs JSON, `channel="app"` vs. `audit`, OTTL, LGPD, PCI-DSS** | Rodada 1 | [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml) |
| **Traces, Spans, Waterfall, TraceQL (`!~`), `for: 0m`, Janela `[5m]`, CMN 4.893** | Rodada 2 | [`observability/alert-rules.yml`](../observability/alert-rules.yml) + Tempo / Prometheus |
| **SBOM, Supply Chain, Policy-as-Code, OPA / Rego v1, `:ro`** | Rodada 3 | [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego) + [`docker-compose.yml`](../docker-compose.yml) |
| **Dossiê JSON, Cadeia de Custódia, Hash SHA-256** | Fechamento | [`politicas/gerar_dossie.py`](../politicas/gerar_dossie.py) + [`selfcheck.py`](../selfcheck.py) |
| **Automação em Nuvem (CI/CD Gate)** | Trilha 3 | [`.github/workflows/observability_gate.yml`](../.github/workflows/observability_gate.yml) |
| **Entrega e Evidências Regulatórias** | Todas | [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) / [`docs/TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx) |
