# Guia da Trilha 2 — Ambiente Local Completo (Docker Compose)

**Voltar ao início:** [README principal](../README.md) | **Material de apoio:** [Referência de Conceitos e Ferramentas](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md) | **Slides:** [Apresentação do Aluno](apresentacao_projeto_final_alunos.html)

**Perfil:** Experiência completa rodando os 6 containers reais da stack (Portal Flask + OPA, OpenTelemetry Collector, Prometheus, Grafana Loki, Grafana Tempo e Grafana). **Nota máxima: `10,0` pontos.**

> **Protocolo de Aterrissagem Segura:** se o Docker travar por memória RAM, conflito de portas ou erro de daemon perto do prazo, migre sem penalidade para o [Guia da Trilha 1 (Offline)](GUIA_TRILHA_1_OFFLINE.md) reaproveitando 100% das suas edições nos 3 arquivos e no mesmo relatório.

---

## Índice

- [1. Requisitos e Preparação de Portas](#1-requisitos-e-preparação-de-portas)
- [2. Subindo a Stack Local e Conferindo Saúde](#2-subindo-a-stack-local-e-conferindo-saúde)
- [3. Rodada 1 — O Vazamento Silencioso (Loki + OTel Collector)](#3-rodada-1--o-vazamento-silencioso-loki--otel-collector)
- [4. Rodada 2 — O Pulo do Portão (Tempo TraceQL + Prometheus)](#4-rodada-2--o-pulo-do-portão-tempo-traceql--prometheus)
- [5. Rodada 3 — O Artefato Sem Etiqueta de Origem (OPA / Rego v1 ao Vivo)](#5-rodada-3--o-artefato-sem-etiqueta-de-origem-opa--rego-v1-ao-vivo)
- [6. Dossiê Online, Relatório, `selfcheck.py` e Limpeza](#6-dossiê-online-relatório-selfcheckpy-e-limpeza)
- [7. Troubleshooting Específico da Trilha 2](#7-troubleshooting-específico-da-trilha-2)
- [8. Checklist Final do `.zip` da Trilha 2](#8-checklist-final-do-zip-da-trilha-2)

---

## 1. Requisitos e Preparação de Portas

- **Docker Engine / Docker Desktop** com **Docker Compose** v2 ativo.
- **Python 3** para executar [`politicas/gerar_dossie.py`](../politicas/gerar_dossie.py) e [`selfcheck.py`](../selfcheck.py).
- Portas locais livres: `8080`, `3000`, `9090`, `3100`, `3200`, `4317`, `4318` e `8889`.

Antes de subir a stack do projeto final, caso você tenha executado laboratórios anteriores recentemente, encerre containers antigos para liberar portas:

```bash
docker compose down -v
```

| Arquivo / Serviço | Papel na Stack | Link Direto |
| :--- | :--- | :--- |
| **Orquestração Docker** | Define os 6 serviços, redes, volumes e portas | [../docker-compose.yml](../docker-compose.yml) |
| **Portal da Esteira** | Aplicação Flask com os 4 botões e `opa eval` | [../esteira-app/app.py](../esteira-app/app.py) |
| **Collector (Rodada 1)** | Sanitização OTTL na borda antes do Loki | [../observability/otel-collector-config.yaml](../observability/otel-collector-config.yaml) |
| **Alertas (Rodada 2)** | Regras do Prometheus para bypass de portão | [../observability/alert-rules.yml](../observability/alert-rules.yml) |
| **Política (Rodada 3)** | Regra Rego v1 lida ao vivo pelo volume `:ro` | [../politicas/sbom_policy.rego](../politicas/sbom_policy.rego) |
| **Dashboard Grafana** | Painel pré-provisionado (`projeto-final-obs`) | [../observability/grafana/dashboards/painel_projeto_final.json](../observability/grafana/dashboards/painel_projeto_final.json) |
| **Relatório Oficial** | Documento de respostas e evidências (`.md` ou `.docx`) | [TEMPLATE_RELATORIO.md](TEMPLATE_RELATORIO.md) / [TEMPLATE_RELATORIO.docx](TEMPLATE_RELATORIO.docx) |

---

## 2. Subindo a Stack Local e Conferindo Saúde

Na raiz do projeto, suba todos os containers em segundo plano com build:

```bash
docker compose up -d --build
docker compose ps
```

**Saída esperada:** os 6 containers (`esteira-app`, `otel-collector`, `prometheus`, `loki`, `tempo`, `grafana`) aparecem com status `Up` / `running`. Aguarde **cerca de 10 segundos** após a subida para que o Prometheus conclua o primeiro scrape na porta `8889` e o Tempo inicialize os blocos.

**Acessos rápidos no navegador:**
- **Portal da Esteira:** `http://localhost:8080`
- **Dashboard do Grafana:** `http://localhost:3000/d/projeto-final-obs` *(login anônimo Admin já habilitado)*
- **Grafana Explore:** `http://localhost:3000/explore`
- **Prometheus Alerts:** `http://localhost:9090/alerts`

---

## 3. Rodada 1 — O Vazamento Silencioso (Loki + OTel Collector)

> **Base teórica:** [OpenTelemetry Collector e OTTL](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#opentelemetry-otlp-e-otel-collector), [Loki e LogQL](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#grafana-loki-logql-e-derived-fields) e [LGPD / PCI-DSS](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#lgpd-e-pci-dss-req-10).

1. **Ataque 1 (Chapéu Preto):**
   - Acesse `http://localhost:8080` e clique em **"Ataque 1: Pagamento com Dados Sensíveis"**.
2. **Diagnóstico no Grafana Loki:**
   - Acesse `http://localhost:3000/explore`, selecione o datasource **Loki** e mude para o modo **Code**.
   - Rode a consulta:
     ```logql
     {service_name="esteira-cicd"} | json
     ```
   - Confirme nos logs de `channel="app"` que `cpf` (`123.456.789-00`) e `api_token` (`sk_live_987654321`) aparecem em texto claro.
   - Em seguida, rode `{service_name="esteira-cicd"} | json | channel="audit"` e observe o canal dedicado de auditoria compartilhando o mesmo `trace_id` (você pode clicar no link do `trace_id` via *Derived Fields* para saltar direto ao Tempo).
3. **Defesa 1 (Chapéu Azul):**
   - Abra [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml).
   - Em `service.pipelines.logs.processors`, conecte `transform/scrub_pii` entre `memory_limiter` e `batch`:
     ```yaml
     logs:
       receivers: [otlp]
       processors: [memory_limiter, transform/scrub_pii, batch]
       exporters: [otlphttp/loki]
     ```
   - Reinicie **apenas** o Collector no terminal para carregar o YAML atualizado:
     ```bash
     docker compose restart otel-collector
     ```
4. **Comprovação no Loki Real:**
   - Clique novamente em **Ataque 1** em `http://localhost:8080`, aguarde ~3 segundos e refaça a consulta no Loki.
   - Confirme que os novos logs operacionais mascaram CPF e token com `"***"`, preservando o `trace_id` e o conteúdo íntegro de `channel="audit"`.
5. **Registre suas evidências na Seção 1** de [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) (ou [`.docx`](TEMPLATE_RELATORIO.docx)).

---

## 4. Rodada 2 — O Pulo do Portão (Tempo TraceQL + Prometheus)

> **Base teórica:** [Tempo e Prova Negativa `!~`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#grafana-tempo-traceql-e-prova-negativa-) e [Prometheus `increase(...[5m])` e `for: 0m`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#prometheus-increase5m-e-for-0m).

1. **Ataque 2 (Chapéu Preto):**
   - Em `http://localhost:8080`, clique em **"Ataque 2: Deploy de Emergência (Pular SAST)"**.
   - *(Opcional)* Clique também uma vez no botão verde **Esteira Normal** para comparar o trace completo com o trace violador.
   - Abra `http://localhost:9090/alerts` e observe que, antes da correção, `ComplianceGateBypassed` segue `Inactive`.
2. **Defesa 2A — Isolar o Bypass no Grafana Tempo:**
   - Aguarde **~30 a 40 segundos** para indexação no Tempo.
   - Acesse `http://localhost:3000/explore`, selecione o datasource **Tempo**, escolha a aba **Search** (modo **TraceQL**) e execute:
     ```traceql
     { name = "security.sast_scan" } !~ { resource.service.name = "esteira-cicd" && name = "deploy.production" }
     ```
   - Abra o trace retornado para visualizar no *Waterfall* que `build.package`, `supplychain.sbom_check` e `deploy.production` executaram, mas `security.sast_scan` foi pulado.
   - Copie a consulta e o `trace_id` infrator para o seu relatório. *(Nota: na API JSON de busca, o `trace_id` pode aparecer com 31 caracteres se começar com zero à esquerda; no Trace Inspector ele aparece completo com 32 caracteres.)*
3. **Defesa 2B — Calibrar o Alerta no Prometheus:**
   - Abra [`observability/alert-rules.yml`](../observability/alert-rules.yml) e ajuste `ComplianceGateBypassed` para `> 0` e `for: 0m`:
     ```yaml
     - alert: ComplianceGateBypassed
       expr: increase(cicd_gate_bypass_total[5m]) > 0
       for: 0m
     ```
   - Reinicie **apenas** o serviço `prometheus`:
     ```bash
     docker compose restart prometheus
     ```
   - Em `http://localhost:8080`, clique **novamente** em **"Ataque 2: Deploy de Emergência (Pular SAST)"** (o disparo anterior pode já ter saído da janela de 5 minutos enquanto você editava o arquivo).
   - Aguarde ~10 segundos e recarregue `http://localhost:9090/alerts`. Confirme o estado **`FIRING`** em vermelho.
   - **Lembrete da janela `[5m]`:** mesmo se você clicar no botão verde da Esteira Normal logo após, `ComplianceGateBypassed` continuará `FIRING` por até 5 minutos porque a métrica `increase(...[5m])` reflete ocorrências nos últimos 5 minutos.
4. **Registre suas evidências na Seção 2** de [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md).

---

## 5. Rodada 3 — O Artefato Sem Etiqueta de Origem (OPA / Rego v1 ao Vivo)

> **Base teórica:** [Supply Chain Security e SBOM](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#supply-chain-security-e-sbom), [OPA e Rego v1](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#opa-open-policy-agent-e-rego-v1) e [Volumes `:ro`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#docker-compose-e-volumes-somente-leitura-ro).

1. **Ataque 3 (Chapéu Preto):**
   - Em `http://localhost:8080`, clique em **"Ataque 3: Publicar Pacote sem SBOM"**.
   - Veja que a esteira aprova e publica o pacote mesmo sem SBOM válido.
2. **Defesa 3 (Chapéu Azul sem Rebuild):**
   - Abra [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego) e altere `require_sbom := false` para `require_sbom := true`. Salve o arquivo.
   - Como o [`docker-compose.yml`](../docker-compose.yml) monta `./politicas:/app/politicas:ro` diretamente no container `esteira-app`, **não é necessário reiniciar nem reconstruir nenhum container** — o `esteira-app` executa `opa eval --stdin-input` lendo o `.rego` atualizado em tempo real.
3. **Comprovação Imediata:**
   - Clique novamente em **"Ataque 3: Publicar Pacote sem SBOM"** em `http://localhost:8080`.
   - Confirme o selo **BLOQUEADO PELO OPA** no portal e a resposta com `"blocked": true` e a mensagem `"BLOQUEIO DE COMPLIANCE: Artefato rejeitado por ausência de SBOM válido."`.
   - *(Opcional)* Confira o painel de bloqueios no Grafana (`http://localhost:3000/d/projeto-final-obs`).
4. **Registre suas evidências na Seção 3** do relatório.

---

## 6. Dossiê Online, Relatório, `selfcheck.py` e Limpeza

1. **Gerar Dossiê com Snapshot Real da Stack:**
   - **Com os containers ainda ligados**, execute na raiz do projeto:
     ```bash
     python politicas/gerar_dossie.py
     ```
   - **Saída esperada:** `OK [gerar_dossie]: modo=stack_local_docker | R1=True R2=True R3=True`, gerando `dist/dossie_compliance.json` (com snapshot de `/health` e `/api/v1/alerts`) e `dist/MANIFEST.sha256`.
2. **Finalizar o Relatório (`docs/TEMPLATE_RELATORIO`):**
   - Marque `[x]` em `Trilha 2 (Docker Local)` e mantenha `N/A` no campo de link de CI.
   - Preencha todas as seções (incluindo a tabela regulatória da Seção 4) garantindo que não sobrou nenhum `<<PREENCHA_AQUI>>`, `TODO` ou `[...]`.
3. **Executar o Validador Pré-Entrega:**
   ```bash
   python selfcheck.py --trilha 2
   ```
   - Confirme `Status Geral: APROVADO PARA ENVIO` e o arquivo `resumo_entrega.txt` na raiz.
4. **Desligar e Limpar os Containers:**
   ```bash
   docker compose down -v
   ```

---

## 7. Troubleshooting Específico da Trilha 2

- **Conflito de portas (`port is already allocated`):** rode `docker compose down -v` na pasta de laboratórios anteriores ou finalize o processo usando as portas `8080/3000/9090/3100/3200`.
- **Grafana Tempo volta vazio logo após o Ataque 2:** aguarde **~30 a 40 segundos** após clicar no botão e clique em *Run query* novamente.
- **Prometheus não entra em `FIRING` logo após editar `alert-rules.yml`:** confirme que você rodou `docker compose restart prometheus`, disparou o Ataque 2 **e** esperou pelo menos 10 segundos (dois ciclos de scrape de `5s`).
- **`selfcheck.py` deu `Hash divergente`:** você editou um dos arquivos de configuração após gerar o dossiê. Rode `python politicas/gerar_dossie.py` e depois `python selfcheck.py --trilha 2`.
- **Docker consumindo muita RAM ou travado:** execute `docker compose down -v` e aplique o [Protocolo de Aterrissagem Segura](GUIA_TRILHA_1_OFFLINE.md) sem perder nada do seu progresso.

---

## 8. Checklist Final do `.zip` da Trilha 2

- `[ ]` [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) **ou** [`docs/TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx) completo
- `[ ]` [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml) corrigido
- `[ ]` [`observability/alert-rules.yml`](../observability/alert-rules.yml) calibrado
- `[ ]` [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego) ativo
- `[ ]` `dist/dossie_compliance.json` e `dist/MANIFEST.sha256` atualizados
- `[ ]` `resumo_entrega.txt` gerado por [`selfcheck.py`](../selfcheck.py)
