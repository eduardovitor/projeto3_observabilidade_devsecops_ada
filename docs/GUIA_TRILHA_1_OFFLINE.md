# Guia da Trilha 1 — Análise, Simulador Offline e Código

**Voltar ao início:** [README principal](../README.md) | **Material de apoio:** [Referência de Conceitos e Ferramentas](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md) | **Slides:** [Apresentação do Aluno](apresentacao_projeto_final_alunos.html)

**Perfil:** Ideal para notebooks com pouca memória RAM, restrições de rede ou computadores corporativos sem Docker. **Nota máxima: `10,0` pontos.**

---

## Índice

- [1. Requisitos e O que Você Vai Usar](#1-requisitos-e-o-que-você-vai-usar)
- [2. Preparação Inicial](#2-preparação-inicial)
- [3. Rodada 1 — O Vazamento Silencioso (Logs e Privacidade)](#3-rodada-1--o-vazamento-silencioso-logs-e-privacidade)
- [4. Rodada 2 — O Pulo do Portão (Tracing e Alerta Imediato)](#4-rodada-2--o-pulo-do-portão-tracing-e-alerta-imediato)
- [5. Rodada 3 — O Artefato Sem Etiqueta de Origem (SBOM / Rego v1)](#5-rodada-3--o-artefato-sem-etiqueta-de-origem-sbom--rego-v1)
- [6. Preenchimento do Relatório, Dossiê e `selfcheck.py`](#6-preenchimento-do-relatório-dossiê-e-selfcheckpy)
- [7. Plano B (Computador sem Python) e Troubleshooting](#7-plano-b-computador-sem-python-e-troubleshooting)
- [8. Checklist Final do `.zip` da Trilha 1](#8-checklist-final-do-zip-da-trilha-1)

---

## 1. Requisitos e O que Você Vai Usar

- **Navegador Web** (Chrome, Edge ou Firefox) para abrir o simulador local em `file://`.
- **Editor de texto/código** (VS Code, Notepad++ ou equivalente) para editar os 3 arquivos de configuração e o relatório.
- **Python 3** (apenas biblioteca padrão, sem `pip install`) para rodar [`politicas/gerar_dossie.py`](../politicas/gerar_dossie.py) e [`selfcheck.py`](../selfcheck.py).

| Recurso | Finalidade | Caminho Clicável |
| :--- | :--- | :--- |
| **Simulador Offline** | Reproduz portal `:8080`, Loki, Tempo, Prometheus e chaves de defesa | [../simulador-offline/simulador_ui_projeto_final.html](../simulador-offline/simulador_ui_projeto_final.html) |
| **Configuração Rodada 1** | Pipeline do OpenTelemetry Collector (`transform/scrub_pii`) | [../observability/otel-collector-config.yaml](../observability/otel-collector-config.yaml) |
| **Configuração Rodada 2** | Regra de alerta do Prometheus (`ComplianceGateBypassed`) | [../observability/alert-rules.yml](../observability/alert-rules.yml) |
| **Configuração Rodada 3** | Política OPA em Rego v1 (`require_sbom`) | [../politicas/sbom_policy.rego](../politicas/sbom_policy.rego) |
| **Relatório de Entrega** | Formulário oficial (escolha `.md` ou `.docx`) | [TEMPLATE_RELATORIO.md](TEMPLATE_RELATORIO.md) / [TEMPLATE_RELATORIO.docx](TEMPLATE_RELATORIO.docx) |

---

## 2. Preparação Inicial

1. Dê um duplo clique em [simulador_ui_projeto_final.html](../simulador-offline/simulador_ui_projeto_final.html) para abri-lo no navegador.
2. Observe as **4 abas simuladas** no topo da interface:
   - **Portal da Esteira (:8080):** onde ficam o botão verde (**Esteira Normal**) e os 3 botões vermelhos/âmbar (**Ataques 1, 2 e 3**).
   - **Explore - Loki (Grafana):** consulta de logs estruturados em **LogQL**.
   - **Explore - Tempo (Grafana):** consulta de traces distribuídos em **TraceQL** e visualização *Waterfall*.
   - **Alerts - Prometheus:** estado do alerta `ComplianceGateBypassed`.
3. Na barra lateral do simulador ficam as **3 chaves de defesa** (uma para cada rodada). Elas permitem testar visualmente o efeito das correções que você aplicará nos arquivos reais.
4. Abra no seu editor os 3 arquivos reais de configuração listados na tabela acima e o seu relatório escolhido ([`TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) ou [`TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx)).

---

## 3. Rodada 1 — O Vazamento Silencioso (Logs e Privacidade)

> **Base teórica:** [Logs Estruturados](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#log-estruturado-json), [Canal `app` vs. `audit`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#canal-operacional-vs-trilha-de-auditoria), [OTTL / `scrub_pii`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#ottl-e-transformscrub_pii) e [LGPD / PCI-DSS](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#lgpd-e-pci-dss-req-10).

1. **Ataque 1 (Chapéu Preto):**
   - Na aba **Portal da Esteira (:8080)** do simulador, clique em **"Ataque 1: Pagamento com Dados Sensíveis"**.
2. **Diagnóstico no Loki:**
   - Troque para a aba **Explore - Loki (Grafana)** e execute a consulta padrão `{service_name="esteira-cicd"} | json`.
   - Observe que o evento com `channel="app"` exibe `cpf` e `api_token` em texto claro (`"123.456.789-00"` e `"sk_live_987654321"`).
   - Rode também o filtro `{service_name="esteira-cicd"} | json | channel="audit"` e note que existe um canal separado de auditoria (`actor`, `action`, `outcome`), ligado pelo mesmo `trace_id`.
3. **Correção no Código Real (Chapéu Azul):**
   - Abra [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml).
   - Veja que o processador `transform/scrub_pii` já está definido na seção `processors:`, com a condição `where attributes["channel"] != "audit"`.
   - Vá até `service.pipelines.logs.processors` e adicione `transform/scrub_pii` entre `memory_limiter` e `batch`:
     ```yaml
     logs:
       receivers: [otlp]
       processors: [memory_limiter, transform/scrub_pii, batch]
       exporters: [otlphttp/loki]
     ```
   - Salve o arquivo.
4. **Comprovação no Simulador:**
   - Ligue a chave **"Defesa 1: scrub_pii"** na barra lateral.
   - Volte ao portal, dispare o **Ataque 1** novamente e consulte o Loki.
   - Confirme que os novos registros de `channel="app"` mostram `"***"` no lugar de CPF e token, enquanto `trace_id` e `channel="audit"` permanecem preservados.
5. **Registre na Seção 1** do seu [`TEMPLATE_RELATORIO`](TEMPLATE_RELATORIO.md).

---

## 4. Rodada 2 — O Pulo do Portão (Tracing e Alerta Imediato)

> **Base teórica:** [Traces e Waterfall](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#trace-distribuído-span-e-waterfall), [TraceQL com `!~`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#grafana-tempo-traceql-e-prova-negativa-), [PromQL e Janela `[5m]`](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#prometheus-increase5m-e-for-0m) e [CMN 4.893 / ISO 27001](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#resolução-cmn-4893-e-isoiec-27001).

1. **Ataque 2 (Chapéu Preto):**
   - No simulador, clique em **"Ataque 2: Deploy de Emergência (Pular SAST)"**.
   - Se quiser comparar, clique também uma vez no botão verde **Esteira Normal** para enxergar a diferença entre os dois traces.
2. **Defesa 2A — Prova Negativa no Tempo (`!~`):**
   - Abra a aba **Explore - Tempo (Grafana)**.
   - Execute uma consulta com prova negativa (`!~`) para listar apenas traces que chegaram em `deploy.production` sem executar `security.sast_scan`:
     ```traceql
     { name = "security.sast_scan" } !~ { resource.service.name = "esteira-cicd" && name = "deploy.production" }
     ```
   - Verifique o `trace_id` retornado e confira no *Waterfall* que o span `security.sast_scan` está ausente. Anote o código da consulta e o `trace_id` infrator.
3. **Defesa 2B — Calibração do Alerta no Arquivo Real:**
   - Abra [`observability/alert-rules.yml`](../observability/alert-rules.yml).
   - Localize o alerta `ComplianceGateBypassed` e substitua `> 50` por `> 0` e `for: 60m` por `for: 0m`:
     ```yaml
     - alert: ComplianceGateBypassed
       expr: increase(cicd_gate_bypass_total[5m]) > 0
       for: 0m
     ```
   - Salve o arquivo.
4. **Comprovação no Simulador:**
   - Ligue a chave **"Defesa 2: alerta for: 0m"** na lateral e abra a aba **Alerts - Prometheus**.
   - Confirme o estado **`FIRING`** imediato e note que a janela deslizante `[5m]` mantém o alerta aceso mesmo após rodar a Esteira Normal logo em seguida.
5. **Registre na Seção 2** do seu [`TEMPLATE_RELATORIO`](TEMPLATE_RELATORIO.md).

---

## 5. Rodada 3 — O Artefato Sem Etiqueta de Origem (SBOM / Rego v1)

> **Base teórica:** [Supply Chain Security e SBOM](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#supply-chain-security-e-sbom) e [OPA / Rego v1](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#opa-open-policy-agent-e-rego-v1).

1. **Ataque 3 (Chapéu Preto):**
   - No portal do simulador, clique em **"Ataque 3: Publicar Pacote sem SBOM"**.
   - Observe que o artefato chega até `deploy.production` sem bloqueio.
2. **Correção na Política Real (Chapéu Azul):**
   - Abra [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego).
   - Altere a regra `require_sbom := false` para `require_sbom := true` e salve o arquivo.
3. **Comprovação no Simulador:**
   - Ligue a chave **"Defesa 3: require_sbom := true"** na barra lateral e dispare o **Ataque 3** novamente.
   - Confirme o bloqueio com a mensagem `"BLOQUEIO DE COMPLIANCE: Artefato rejeitado por ausência de SBOM válido."`.
4. **Registre na Seção 3** do seu [`TEMPLATE_RELATORIO`](TEMPLATE_RELATORIO.md).

---

## 6. Preenchimento do Relatório, Dossiê e `selfcheck.py`

1. **Conferência do Relatório (`docs/TEMPLATE_RELATORIO`):**
   - Na **Identificação**, marque `[x]` em `Trilha 1 (Offline)` e mantenha `N/A` no campo de link do GitHub Actions.
   - Preencha todas as perguntas das Seções 1, 2, 3 e a tabela da **Seção 4 (Mapeamento Regulatório)**.
   - Garanta que não restou nenhum `<<PREENCHA_AQUI>>`, `TODO` ou `[...]` em nenhuma linha (use `N/A` se algum campo opcional não se aplicar).
   - **Dica:** entregue apenas **um** arquivo de relatório preenchido (`.md` **ou** `.docx`). Se escolher `.docx`, apague ou não edite pela metade o `.md` antes do `selfcheck.py` (pois o script lê o `.md` primeiro se ambos existirem).
2. **Gerar Dossiê e Manifesto SHA-256:**
   - No terminal, na raiz do projeto, execute:
     ```bash
     python politicas/gerar_dossie.py
     ```
   - **Saída esperada:** `OK [gerar_dossie]: modo=offline_estatico | R1=True R2=True R3=True`, criando `dist/dossie_compliance.json` e `dist/MANIFEST.sha256`.
   - *Atenção:* se você editar qualquer um dos 3 arquivos de configuração depois desse passo, rode `gerar_dossie.py` novamente para atualizar os hashes!
3. **Validar com o `selfcheck.py`:**
   ```bash
   python selfcheck.py --trilha 1
   ```
   - **Saída esperada:** `Status Geral: APROVADO PARA ENVIO` e geração de `resumo_entrega.txt` na raiz.

---

## 7. Plano B (Computador sem Python) e Troubleshooting

- **Computador corporativo bloqueia Python ou não tem Python instalado:**
  - Não há penalidade! Preencha completamente [`docs/TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx), revise manualmente os 3 arquivos corrigidos (`otel-collector-config.yaml`, `alert-rules.yml`, `sbom_policy.rego`) e envie os 4 arquivos no `.zip`.
- **O `selfcheck.py` reclamou de `Hash divergente para ...`:**
  - Você salvou uma alteração após gerar o manifesto. Rode `python politicas/gerar_dossie.py` e depois `python selfcheck.py --trilha 1`.
- **O `selfcheck.py` apontou `Preencha todos os campos` ou `TraceQL`:**
  - Dê `Ctrl+F` no seu relatório procurando `<<PREENCHA_AQUI>>`, `TODO` ou `[...]` (inclusive dentro da tabela da Seção 4) e confirme que a consulta TraceQL com `!~` está escrita na Seção 2.
- **Preenchi o `.docx`, mas o `selfcheck.py` continuou lendo o `.md` vazio:**
  - O validador procura `docs/TEMPLATE_RELATORIO.md` antes de `docs/TEMPLATE_RELATORIO.docx`. Remova/mova o `.md` não utilizado se sua entrega oficial for em `.docx`.

---

## 8. Checklist Final do `.zip` da Trilha 1

Compacte mantendo a estrutura de pastas abaixo (não precisa incluir `simulador-offline/`, `esteira-app/` nem `docs/apresentacao_projeto_final_alunos.html`):

- `[ ]` [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) **ou** [`docs/TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx) preenchido
- `[ ]` [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml)
- `[ ]` [`observability/alert-rules.yml`](../observability/alert-rules.yml)
- `[ ]` [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego)
- `[ ]` `dist/dossie_compliance.json` e `dist/MANIFEST.sha256`
- `[ ]` `resumo_entrega.txt` gerado pelo [`selfcheck.py`](../selfcheck.py)
