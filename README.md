# Projeto Final de Observabilidade — Missão Chapéu Preto vs. Chapéu Azul

**Nota máxima:** `10,0` pontos (em todas as 3 trilhas) | **Documentação centralizada:** [`docs/`](docs/)

---

## Índice

- [1. Visão Geral da Missão](#1-visão-geral-da-missão)
- [2. Documentos, Guias e Referências (`docs/`)](#2-documentos-guias-e-referências-docs)
- [3. Escolha sua Trilha (Todas Valem 10,0 Pontos)](#3-escolha-sua-trilha-todas-valem-100-pontos)
  - [Protocolo de Aterrissagem Segura](#protocolo-de-aterrissagem-segura)
- [4. Mapa de Arquivos do Projeto](#4-mapa-de-arquivos-do-projeto)
- [5. Resumo Rápido das 3 Rodadas](#5-resumo-rápido-das-3-rodadas)
- [6. Validação Final (`selfcheck.py`) e Entrega (`.zip`)](#6-validação-final-selfcheckpy-e-entrega-zip)
- [7. Resumo da Rubrica de Avaliação (10,0 Pontos)](#7-resumo-da-rubrica-de-avaliação-100-pontos)

---

## 1. Visão Geral da Missão

Neste desafio prático, você assume dois papéis em sequência dentro de uma esteira corporativa de entregas de software (**CI/CD** — Integração e Entrega Contínua): primeiro o de **Chapéu Preto** (atacante controlado, para enxergar onde a telemetria está cega) e, logo em seguida, o de **Chapéu Azul** (defensor de observabilidade e segurança, para fechar a brecha e comprovar a proteção nos painéis).

Ao longo de **3 rodadas**, você conecta os pilares de **Observabilidade** — logs estruturados, métricas, traces distribuídos e trilhas de auditoria — com proteções reais de **DevSecOps** (proteção de segredos e análise estática **SAST**) e **Supply Chain Security** (**SBOM**, validado com **OPA/Rego v1**).

---

## 2. Documentos, Guias e Referências (`docs/`)

Todos os documentos, guias passo a passo, material conceitual e templates de entrega ficam organizados dentro de [`docs/`](docs/):

| Documento | Para que serve | Link |
| :--- | :--- | :--- |
| **Guia da Trilha 1 (Offline)** | Passo a passo completo sem Docker (simulador HTML + código local) | [docs/GUIA_TRILHA_1_OFFLINE.md](docs/GUIA_TRILHA_1_OFFLINE.md) |
| **Guia da Trilha 2 (Docker Local)** | Passo a passo completo com Docker Compose, Grafana, Tempo, Loki e Prometheus | [docs/GUIA_TRILHA_2_DOCKER.md](docs/GUIA_TRILHA_2_DOCKER.md) |
| **Guia da Trilha 3 (CI / GitHub Actions)** | Passo a passo completo para automação contínua na nuvem além da Trilha 2 | [docs/GUIA_TRILHA_3_CI.md](docs/GUIA_TRILHA_3_CI.md) |
| **Material de Referência Técnica** | Glossário completo e simplificado de todos os conceitos, termos e ferramentas | [docs/REFERENCIA_CONCEITOS_E_FERRAMENTAS.md](docs/REFERENCIA_CONCEITOS_E_FERRAMENTAS.md) |
| **Apresentação de Apoio (HTML)** | Slides interativos de apoio ao aluno (sem respostas prontas) | [docs/apresentacao_projeto_final_alunos.html](docs/apresentacao_projeto_final_alunos.html) |
| **Relatório de Entrega (Markdown)** | Template oficial em Markdown para preencher e entregar | [docs/TEMPLATE_RELATORIO.md](docs/TEMPLATE_RELATORIO.md) |
| **Relatório de Entrega (Word)** | Template oficial em `.docx` (alternativa equivalente ao `.md`) | [docs/TEMPLATE_RELATORIO.docx](docs/TEMPLATE_RELATORIO.docx) |

> **Dica de estudo:** se algum termo técnico parecer novo (como *OTTL*, *TraceQL*, *Prova Negativa `!~`*, *SBOM*, *Rego v1*, *Derived Fields* ou *SHA-256*), consulte o [Material de Referência Técnica](docs/REFERENCIA_CONCEITOS_E_FERRAMENTAS.md) antes ou durante a execução.

---

## 3. Escolha sua Trilha (Todas Valem 10,0 Pontos)

Todas as três trilhas avaliam os mesmos conceitos, exigem a edição dos mesmos 3 arquivos de configuração e levam à nota máxima (**10,0 pontos**). Escolha a trilha e siga o respectivo guia detalhado:

| Trilha | Requisitos de Ambiente | O que Você Vai Executar | Guia Detalhado |
| :--- | :--- | :--- | :--- |
| **Trilha 1 — Offline & Código** | **Zero Docker e Zero Nuvem.** Navegador + editor de texto + Python 3 padrão. | Dispara os ataques no [simulador offline](simulador-offline/simulador_ui_projeto_final.html), corrige os 3 arquivos, gera o dossiê com [`gerar_dossie.py`](politicas/gerar_dossie.py) e valida com [`selfcheck.py`](selfcheck.py). | [Abrir Guia da Trilha 1](docs/GUIA_TRILHA_1_OFFLINE.md) |
| **Trilha 2 — Docker Local** | **Docker Compose** funcionando localmente. | Sobe a stack real ([`docker-compose.yml`](docker-compose.yml)), ataca o portal `:8080`, corrige os 3 arquivos, valida nos painéis reais e roda [`selfcheck.py`](selfcheck.py). | [Abrir Guia da Trilha 2](docs/GUIA_TRILHA_2_DOCKER.md) |
| **Trilha 3 — Docker + CI** | **Docker Compose + GitHub Actions.** | Conclui a Trilha 2, ativa [`.github/workflows/observability_gate.yml`](.github/workflows/observability_gate.yml), commita `dist/` e o relatório preenchido e valida na nuvem. | [Abrir Guia da Trilha 3](docs/GUIA_TRILHA_3_CI.md) |

### Protocolo de Aterrissagem Segura

Se você iniciou na **Trilha 2** ou na **Trilha 3** e enfrentou limitação de memória RAM, conflito de portas ou erro no Docker perto do prazo, **você pode migrar para a Trilha 1 a qualquer momento sem nenhuma penalidade na nota**:
1. Abra o [simulador offline](simulador-offline/simulador_ui_projeto_final.html) no navegador.
2. Siga o [Guia da Trilha 1](docs/GUIA_TRILHA_1_OFFLINE.md) **reaproveitando 100% das edições** já feitas nos 3 arquivos de configuração e no mesmo relatório em [`docs/TEMPLATE_RELATORIO.md`](docs/TEMPLATE_RELATORIO.md) (ou [`.docx`](docs/TEMPLATE_RELATORIO.docx)).

---

## 4. Mapa de Arquivos do Projeto

| Caminho | Papel no Projeto | Quando Mexer |
| :--- | :--- | :--- |
| [`observability/otel-collector-config.yaml`](observability/otel-collector-config.yaml) | Configuração do OpenTelemetry Collector e pipeline de logs | **Rodada 1** (editar) |
| [`observability/alert-rules.yml`](observability/alert-rules.yml) | Regras de alerta do Prometheus (`ComplianceGateBypassed`) | **Rodada 2** (editar) |
| [`politicas/sbom_policy.rego`](politicas/sbom_policy.rego) | Política OPA/Rego v1 para exigência de SBOM | **Rodada 3** (editar) |
| [`docs/TEMPLATE_RELATORIO.md`](docs/TEMPLATE_RELATORIO.md) / [`.docx`](docs/TEMPLATE_RELATORIO.docx) | Relatório de evidências e tabela regulatória | **Todas as rodadas** (preencher) |
| [`politicas/gerar_dossie.py`](politicas/gerar_dossie.py) | Gera `dist/dossie_compliance.json` e `dist/MANIFEST.sha256` | **Fechamento** (executar) |
| [`selfcheck.py`](selfcheck.py) | Validador automático pré-entrega (`--trilha 1\|2\|3`) | **Antes do `.zip`** (executar) |
| [`.github/workflows/observability_gate.yml`](.github/workflows/observability_gate.yml) | Workflow de CI no GitHub Actions | **Apenas Trilha 3** (editar) |
| [`simulador-offline/simulador_ui_projeto_final.html`](simulador-offline/simulador_ui_projeto_final.html) | Simulador completo no navegador (sem Docker) | **Trilha 1** (abrir) |
| [`docker-compose.yml`](docker-compose.yml) | Orquestração local dos 6 containers da stack | **Trilhas 2 e 3** (subir) |
| [`esteira-app/app.py`](esteira-app/app.py) | Aplicação Flask que gera os sinais OTLP e chama `opa eval` | Consulta técnica |
| [`observability/prometheus.yml`](observability/prometheus.yml) | Configuração de scrape do Prometheus (`:8889`) | Consulta técnica |
| [`observability/loki-config.yaml`](observability/loki-config.yaml) | Configuração de ingestão OTLP do Loki (`:3100`) | Consulta técnica |
| [`observability/tempo-config.yaml`](observability/tempo-config.yaml) | Configuração do Grafana Tempo (`:3200`) | Consulta técnica |
| [`observability/grafana/dashboards/painel_projeto_final.json`](observability/grafana/dashboards/painel_projeto_final.json) | Dashboard pré-provisionado no Grafana (`projeto-final-obs`) | Consulta técnica |

---

## 5. Resumo Rápido das 3 Rodadas

Para o passo a passo completo com comandos exatos e troubleshooting, abra o guia da sua trilha ([Trilha 1](docs/GUIA_TRILHA_1_OFFLINE.md) | [Trilha 2](docs/GUIA_TRILHA_2_DOCKER.md) | [Trilha 3](docs/GUIA_TRILHA_3_CI.md)):

1. **Rodada 1 — O Vazamento Silencioso (`2,5 pts`):**
   - **Ataque 1:** expõe CPF e `api_token` em texto claro nos logs operacionais (`channel="app"`).
   - **Defesa 1:** conectar o processador `transform/scrub_pii` no pipeline de `logs` em [`observability/otel-collector-config.yaml`](observability/otel-collector-config.yaml), mascarando dados pessoais sem destruir `trace_id` nem o canal dedicado [`channel="audit"`](docs/REFERENCIA_CONCEITOS_E_FERRAMENTAS.md#canal-operacional-vs-trilha-de-auditoria).
2. **Rodada 2 — O Pulo do Portão (`2,5 pts`):**
   - **Ataque 2:** simula um deploy de emergência pulando a etapa `security.sast_scan`.
   - **Defesa 2A:** isolar o `trace_id` infrator no Grafana Tempo com uma consulta **TraceQL** usando prova negativa (`!~`).
   - **Defesa 2B:** calibrar o alerta `ComplianceGateBypassed` em [`observability/alert-rules.yml`](observability/alert-rules.yml) para disparar imediatamente ao primeiro bypass (`> 0` e `for: 0m`), observando o comportamento da janela deslizante `[5m]`.
3. **Rodada 3 — O Artefato Sem Etiqueta de Origem (`2,0 pts`):**
   - **Ataque 3:** tenta publicar pacote em produção sem **SBOM** (`sbom.present=false`).
   - **Defesa 3:** ativar `require_sbom := true` em [`politicas/sbom_policy.rego`](politicas/sbom_policy.rego) para bloquear o artefato via **OPA/Rego v1** com a mensagem `"BLOQUEIO DE COMPLIANCE: Artefato rejeitado por ausência de SBOM válido."`.
4. **Dossiê, Tabela Regulatória e Manifesto (`2,0 pts`):**
   - Executar [`politicas/gerar_dossie.py`](politicas/gerar_dossie.py) para gerar `dist/dossie_compliance.json` e `dist/MANIFEST.sha256` e preencher a tabela regulatória na Seção 4 de [`docs/TEMPLATE_RELATORIO.md`](docs/TEMPLATE_RELATORIO.md) (ou [`.docx`](docs/TEMPLATE_RELATORIO.docx)).

---

## 6. Validação Final (`selfcheck.py`) e Entrega (`.zip`)

Antes de compactar e enviar sua entrega, execute [`selfcheck.py`](selfcheck.py) na raiz do projeto informando sua trilha (`1`, `2` ou `3`):

```bash
python selfcheck.py --trilha 1
```
*(Substitua `1` por `2` ou `3` conforme a trilha escolhida.)*

**Saída esperada:** resumo indicando `APROVADO PARA ENVIO` (`[OK]` em todas as checagens) e criação do arquivo `resumo_entrega.txt` na raiz do projeto.
*(Exceção para a Trilha 1 em computadores corporativos sem Python: entregue os 3 arquivos de configuração corrigidos + [`docs/TEMPLATE_RELATORIO.docx`](docs/TEMPLATE_RELATORIO.docx) completamente preenchido.)*

### O que incluir no arquivo `.zip` de entrega
- [`docs/TEMPLATE_RELATORIO.md`](docs/TEMPLATE_RELATORIO.md) **ou** [`docs/TEMPLATE_RELATORIO.docx`](docs/TEMPLATE_RELATORIO.docx) *(totalmente preenchido, sem `<<PREENCHA_AQUI>>`; mantenha `N/A` no link de CI se não for Trilha 3)*
- [`observability/otel-collector-config.yaml`](observability/otel-collector-config.yaml) *(corrigido)*
- [`observability/alert-rules.yml`](observability/alert-rules.yml) *(corrigido)*
- [`politicas/sbom_policy.rego`](politicas/sbom_policy.rego) *(corrigido)*
- Pasta `dist/` (`dossie_compliance.json` e `MANIFEST.sha256`)
- `resumo_entrega.txt` *(gerado pelo [`selfcheck.py`](selfcheck.py))*

---

## 7. Resumo da Rubrica de Avaliação (10,0 Pontos)

| Critério | Peso | O que é Avaliado |
| :--- | :---: | :--- |
| **1. Rodada 1 — Privacidade e Logs (LGPD / PCI-DSS)** | **2,5 pts** | Ativação de `transform/scrub_pii` em [`otel-collector-config.yaml`](observability/otel-collector-config.yaml), preservação de `trace_id` e `channel="audit"`, e explicação do risco evitado. |
| **2. Rodada 2 — Tracing Distribuído e Alerta Imediato** | **2,5 pts** | Prova negativa (`!~`) no TraceQL identificando o bypass e calibração de [`alert-rules.yml`](observability/alert-rules.yml) (`> 0` e `for: 0m`). |
| **3. Rodada 3 — Governança de Supply Chain (SBOM)** | **2,0 pts** | Regra `require_sbom := true` ativada em [`sbom_policy.rego`](politicas/sbom_policy.rego) bloqueando artefato sem SBOM. |
| **4. Dossiê de Auditoria e Visão Regulatória** | **2,0 pts** | Integridade de `dist/dossie_compliance.json` + `dist/MANIFEST.sha256` e preenchimento da Seção 4 do relatório (LGPD, PCI-DSS Req. 10, CMN 4.893 e ISO/IEC 27001). |
| **5. Clareza, Evidências e Validação (`selfcheck.py`)** | **1,0 pt** | Relatório limpo, sem marcadores pendentes, validado por [`selfcheck.py`](selfcheck.py). |
