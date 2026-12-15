# Relatório de Entrega — Missão Chapéu Preto vs. Chapéu Azul

## Identificação

- **Nome completo:** Eduardo Vitor Vieira Torres
- **Trilha escolhida (marque com `x`):** `[ ]` Trilha 1 (Offline)  |  `[ X ]` Trilha 2 (Docker Local)  |  `[ ]` Trilha 3 (Docker + CI)
- **Link da execução verde no GitHub Actions** *(preencher apenas na Trilha 3; nas Trilhas 1 e 2, mantenha `N/A`)*: N/A

---

## 1. Rodada 1 — O Vazamento Silencioso (Logs & Privacidade)

1. **O que você observou no Loki ao executar o Ataque 1 antes da correção?**

CPF e Token da API expostos na requisição.

<code>
   2026-12-13 16:01:42.582 info {

  "timestamp": "2026-12-13T19:01:42.581Z",

  "level": "INFO",

  "channel": "app",

  "trace_id": 
  "13592a1053554f5b2429d1a666e1a7b8",
  
  "event": "payment_request",

  "cpf": "123.456.789-00",

  "api_token": "sk_live_987654321"

} 
</code>

2. **Qual alteração foi aplicada em `observability/otel-collector-config.yaml`?**

Adição do transform/scrub_pii:

   processors: [memory_limiter, transform/scrub_pii, batch]

3. **Após a correção, o `trace_id` e o canal de auditoria (`channel="audit"`) permaneceram preservados?**

O trace_id é alterado porque ele é único para cada requisição, porém o canal de auditoria permaneceu o mesmo.

<code>

2026-12-13 16:05:22.933 INFO {

  "timestamp": "2026-12-13T19:05:22.932Z",

  "level": "INFO",

  "channel": "app",

  "trace_id": "bd199cda420d313459b307099f35fb10",

  "event": "payment_request",

  "cpf": "***",

  "api_token": "***"

} 

</code>

4. **Qual risco regulatório (LGPD / PCI-DSS Req. 10) essa correção evitou?**

A LGPD exige que os dados pessoais dos titulares sejam minimizados por meio de pseudoanonimização para que seja cumprido o princípio da necessidade (uso do mínimo de dados possíveis para o alcance do propósito do negócio). Igualmente, a norma PCI DSS exige ocultação/mascaramento de dados sensíveis (como números de cartão de crédito, códigos de segurança, entre outros) em telas, relatórios e registros de sistema.

---

## 2. Rodada 2 — O Pulo do Portão (Tracing Distribuído & Alerta Imediato)

1. **Consulta TraceQL com prova negativa usada no Tempo para isolar o deploy sem SAST:**
   ```traceql

   { name = "security.sast_scan" } !~ { resource.service.name = "esteira-cicd" && name = "deploy.production" }

   ```

   ![Resultado da consulta traceql](prints/consulta_traceql.png)

2. **`trace_id` infrator localizado na execução do Ataque 2:**
   38cce11bd74e4110db39d18e524d5885

3. **Quais valores foram corrigidos em `observability/alert-rules.yml` e por que alertas de compliance usam `for: 0m`?**

increase(cicd_gate_bypass_total[5m]) > 0.

for: 0m

`cicd_gate_bypass_total` representa o total acumulado de vezes que algum gate (trava de qualidade, segurança, aprovação, testes, etc.) de CI/CD foi ignorado ou contornado (bypass). O increase calcula o aumento da métrica nos últimos cinco minutos (5m) e a condição > 0 disparará o alarme sempre que houver pelo menos 1 ocorrência dentro do intervalo definido (5m). Já no que se refere a `for: 0m`, o for é um parâmetro para definir o tempo de espera/persistência antes que uma condição verdadeira mude de estado Pending (pendente) para Firing (disparado). Quando o valor de for é 0, isso significa disparo imediato; assim que a expressão increase(...) > 0 for avaliada como verdadeira na primeira coleta/avaliação, o alerta já entra em estado Firing e é enviado para o roteamento de notificações (Slack, PagerDuty, e-mail, SIEM, etc.), sem aguardar confirmação em ciclos seguintes.

---

## 3. Rodada 3 — O Artefato Sem Etiqueta de Origem (Supply Chain & SBOM)

1. **Qual alteração foi aplicada em `politicas/sbom_policy.rego` e qual mensagem apareceu ao repetir o Ataque 3?**

A alteração aplicada foi ativar a obrigatoriedade de se ter um arquivo SBOM antes do deploy.

![Resultado do bloqueio do ataque pós configuração do SBOM](prints/ataque_pos_politicaSBOM.png)

2. **Por que exigir um SBOM ("tabela nutricional" do software) antes do deploy reduz riscos na cadeia de suprimentos?**

SBOM (Software Bill of Materials) antes do deploy é um controle de qualidade e rastreabilidade no pipeline de entrega. Em vez de descobrir o que está rodando em produção apenas após um incidente, a equipe passa a saber exatamente o que entra no ambiente antes mesmo de publicar. Ele pode ajudar em diversas situações como, por exemplo, em uma situação de vulnerabilidade de uma dependência, ele permite consultar rapidamente quais aplicações e versões em produção contêm o componente afetado, sem depender de buscas manuais. Outra situação possível é atacantes tentando mudar o processo de build da aplicação, o SBOM ajuda verificar se o pacote implantado corresponde ao que foi de fato compilado e aprovado, dificultando substituições ou adulterações silenciosas.

---

## 4. Tabela de Mapeamento Regulatório e Dossiê

| Controle Técnico Implementado | Norma / Regulação Associada | Evidência Gerada na Sua Entrega |
| :--- | :--- | :--- |
| Mascaramento de CPF e chave de API no Collector | LGPD e PCI-DSS Req. 10 | observability/otel-collector-config.yaml, adição do processor transform/scrub_pii |
| Detecção de pulo de etapa (`!~`) e alerta imediato (`for: 0m`) | Resolução CMN 4.893 e ISO/IEC 27001 | observability/alert-rules.yml, alerta ComplianceGateBypassed, consulta TraceQL { name = "security.sast_scan" } !~ { resource.service.name = "esteira-cicd" && name = "deploy.production" }, adição de increase(cicd_gate_bypass_total[5m]) > 0 e for 0m    |
| Bloqueio automático de artefato sem SBOM em Rego v1 | Supply Chain / CMN 4.893 / ISO/IEC 27001 | politicas/sbom_policy.rego, adição de require_sbom := true |
| Consolidação em `dist/dossie_compliance.json` + `dist/MANIFEST.sha256` | Cadeia de Custódia e Auditoria Contínua | dossie_compliance.json e MANIFEST.sha256 gerados a partir de python politicas/gerar_dossie.py
 |

---

## 5. Checklist Final Antes de Enviar o `.zip`

- `[ ]` `observability/otel-collector-config.yaml` corrigido
- `[ ]` `observability/alert-rules.yml` corrigido
- `[ ]` `politicas/sbom_policy.rego` corrigido
- `[ ]` `dist/dossie_compliance.json` e `dist/MANIFEST.sha256` gerados por `python politicas/gerar_dossie.py`
- `[ ]` `python selfcheck.py --trilha <1|2|3>` executado com sucesso e `resumo_entrega.txt` incluído
