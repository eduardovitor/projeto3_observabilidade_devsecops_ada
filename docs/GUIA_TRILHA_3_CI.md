# Guia da Trilha 3 — Automação Contínua com GitHub Actions (CI)

**Voltar ao início:** [README principal](../README.md) | **Pré-requisito obrigatório:** [Guia da Trilha 2 (Docker Local)](GUIA_TRILHA_2_DOCKER.md) | **Material de apoio:** [Referência de Conceitos e Ferramentas](REFERENCIA_CONCEITOS_E_FERRAMENTAS.md)

**Perfil:** Para quem deseja consolidar as entregas locais da Trilha 2 com um portão automatizado de **Policy-as-Code** e validação contínua na nuvem via **GitHub Actions**. **Nota máxima: `10,0` pontos.**

> **Protocolo de Aterrissagem Segura:** se encontrar restrições no Docker ou no GitHub Actions perto do prazo, você pode migrar sem penalidade para a [Trilha 1 (Offline)](GUIA_TRILHA_1_OFFLINE.md) reaproveitando suas configurações e o relatório.

---

## Índice

- [1. Pré-requisitos e Arquitetura do Workflow](#1-pré-requisitos-e-arquitetura-do-workflow)
- [2. Passo 1 — Concluir Toda a Trilha 2 Localmente](#2-passo-1--concluir-toda-a-trilha-2-localmente)
- [3. Passo 2 — Ativar `.github/workflows/observability_gate.yml`](#3-passo-2--ativar-githubworkflowsobservability_gateyml)
- [4. Passo 3 — Ordem Correta de Commit, Push e Link Verde](#4-passo-3--ordem-correta-de-commit-push-e-link-verde)
- [5. Passo 4 — Validação Final com `selfcheck.py --trilha 3`](#5-passo-4--validação-final-com-selfcheckpy---trilha-3)
- [6. Troubleshooting Específico da Trilha 3](#6-troubleshooting-específico-da-trilha-3)
- [7. Checklist Final do `.zip` da Trilha 3](#7-checklist-final-do-zip-da-trilha-3)

---

## 1. Pré-requisitos e Arquitetura do Workflow

- Tudo que compõe a [Trilha 2 (Docker Local)](GUIA_TRILHA_2_DOCKER.md) concluído.
- **Git** instalado e conta no **GitHub** com repositório criado para o projeto.

O workflow [`.github/workflows/observability_gate.yml`](../.github/workflows/observability_gate.yml) executa no runner `ubuntu-latest` sempre que há `push` em `main`/`master` ou `pull_request`:
1. Faz checkout do repositório (`actions/checkout@v4`).
2. Configura Python 3.12 (`actions/setup-python@v5`).
3. Baixa o binário estático oficial do **OPA (`v1.4.2`)**.
4. **Etapa ativada por você:** roda `opa eval` enviando `{"sbom": {"present": false}}` contra [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego) exigindo pelo menos 1 negação (`deny`), e em seguida roda `python selfcheck.py --trilha 3` na nuvem!

---

## 2. Passo 1 — Concluir Toda a Trilha 2 Localmente

1. Execute todas as etapas do [Guia da Trilha 2](GUIA_TRILHA_2_DOCKER.md) (Rodadas 1, 2 e 3 nos arquivos [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml), [`observability/alert-rules.yml`](../observability/alert-rules.yml) e [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego)).
2. Preencha completamente [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) (ou [`.docx`](TEMPLATE_RELATORIO.docx)), marcando `[x]` em `Trilha 3 (Docker + CI)`.
   - *Atenção:* antes do primeiro `git push`, deixe o campo do link de Actions com uma nota provisória sem usar marcadores proibidos (ex.: `"Execucao inicial em andamento — sera atualizado apos push"`), **nunca** com `<<PREENCHA_AQUI>>` ou `TODO`, pois o `selfcheck.py --trilha 3` rodará dentro do Actions e reprovará marcadores pendentes!
3. Com os containers da Trilha 2 ainda ativos (ou após concluí-los), gere o dossiê:
   ```bash
   python politicas/gerar_dossie.py
   ```

---

## 3. Passo 2 — Ativar `.github/workflows/observability_gate.yml`

1. Abra [`.github/workflows/observability_gate.yml`](../.github/workflows/observability_gate.yml).
2. Localize o bloco final comentado com `# TODO (Trilha 3)` (linhas 26 a 32).
3. **Remova a linha do comentário `# TODO (Trilha 3)...`** (muito importante: [`selfcheck.py`](../selfcheck.py) verifica que a palavra `TODO` não existe mais no workflow) e descomente o step exatamente alinhado a 6 espaços sob `steps:`:

```yaml
      - name: Validar politica Rego v1 e entrega completa (Trilha 3)
        run: |
          DENY_COUNT=$(echo '{"sbom": {"present": false}}' | opa eval --format raw --data politicas/sbom_policy.rego --stdin-input 'count(data.cicd.supplychain.deny)')
          echo "Politica Rego retornou $DENY_COUNT bloqueio(s) para artefato sem SBOM."
          test "$DENY_COUNT" -ge 1
          python selfcheck.py --trilha 3
```

4. Salve o arquivo e confira localmente antes do push:
   ```bash
   python selfcheck.py --trilha 3
   ```

---

## 4. Passo 3 — Ordem Correta de Commit, Push e Link Verde

Na Trilha 3, o GitHub Actions clona exatamente o que foi enviado no `git push`. Por isso, **é obrigatório versionar `dist/` e o relatório preenchido** junto com os arquivos de configuração e o workflow:

1. Adicione todos os artefatos obrigatórios e faça o commit:
   ```bash
   git add dist/ docs/TEMPLATE_RELATORIO.* observability/ politicas/ .github/ resumo_entrega.txt
   git commit -m "feat: fechamento controles observabilidade e supply chain"
   git push -u origin main
   ```
   *(Confirme que `.github/workflows/observability_gate.yml` ficou na raiz do seu repositório GitHub para o Actions reconhecê-lo automaticamente.)*
2. Abra seu repositório no GitHub → aba **Actions** → selecione o workflow **"Observability and Supply Chain Gate"**.
3. Aguarde o ícone ficar **verde (`Success`)** e copie a URL completa da execução (ex.: `https://github.com/<usuario>/<repo>/actions/runs/<id>`).
4. Cole essa URL no cabeçalho de [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) (ou [`.docx`](TEMPLATE_RELATORIO.docx)).

---

## 5. Passo 4 — Validação Final com `selfcheck.py --trilha 3`

1. Após colar a URL real do Actions no relatório, execute localmente na raiz do projeto:
   ```bash
   python selfcheck.py --trilha 3
   ```
   *(Se quiser manter o repositório remoto idêntico ao `.zip`, faça um último `git add docs/TEMPLATE_RELATORIO.* resumo_entrega.txt`, `git commit --amend --no-edit` ou novo commit, e `git push`.)*
2. Confirme que o resultado exibe **8 checagens `[OK]`** e `Status Geral: APROVADO PARA ENVIO`.
3. Se a stack Docker ainda estiver ligada, encerre com:
   ```bash
   docker compose down -v
   ```

---

## 6. Troubleshooting Específico da Trilha 3

- **O workflow falhou com erro de YAML (`mapping values are not allowed in this context`):**
  - Faltou alinhar `- name:` com 6 espaços (mesma coluna de `- name: Install OPA static binary`) e `run: |` com 8 espaços.
- **O workflow falhou no `selfcheck.py --trilha 3` dizendo que falta `dist/` ou relatório:**
  - Você esqueceu de incluir `dist/` ou `docs/TEMPLATE_RELATORIO.*` no `git add`, ou deixou algum `<<PREENCHA_AQUI>>` no relatório.
- **O workflow falhou dizendo `Remova o comentario TODO`:**
  - Você descomentou os passos do `run`, mas esqueceu a linha `# TODO (Trilha 3): ...` acima dele. Apague essa linha inteira.
- **Não consigo criar workflow no repositório da empresa ou fiquei sem tempo:**
  - Execute `python selfcheck.py --trilha 2` (ou migre para a [Trilha 1](GUIA_TRILHA_1_OFFLINE.md)) e entregue sem penalidade!

---

## 7. Checklist Final do `.zip` da Trilha 3

- `[ ]` [`docs/TEMPLATE_RELATORIO.md`](TEMPLATE_RELATORIO.md) **ou** [`docs/TEMPLATE_RELATORIO.docx`](TEMPLATE_RELATORIO.docx) preenchido **com o link verde do Actions**
- `[ ]` [`observability/otel-collector-config.yaml`](../observability/otel-collector-config.yaml) corrigido
- `[ ]` [`observability/alert-rules.yml`](../observability/alert-rules.yml) calibrado
- `[ ]` [`politicas/sbom_policy.rego`](../politicas/sbom_policy.rego) ativo
- `[ ]` [`.github/workflows/observability_gate.yml`](../.github/workflows/observability_gate.yml) com o step de validação descomentado
- `[ ]` `dist/dossie_compliance.json` e `dist/MANIFEST.sha256` íntegros
- `[ ]` `resumo_entrega.txt` aprovado para a **Trilha 3** pelo [`selfcheck.py`](../selfcheck.py)
