"""Portal web da esteira CI/CD com telemetria OTLP e avaliacao OPA Rego v1 ao vivo."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
import subprocess
import time

from flask import Flask, jsonify, render_template
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode

OTLP_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://otel-collector:4317")
POLICY_PATH = os.getenv("POLICY_PATH", "/app/politicas/sbom_policy.rego")
PORT = int(os.getenv("PORT", "8080"))

TRACEQL_CANONICAL = (
    '{ name = "security.sast_scan" } !~ '
    '{ resource.service.name = "esteira-cicd" && name = "deploy.production" }'
)

RESOURCE = Resource.create(
    {
        "service.name": "esteira-cicd",
        "service.instance.id": "esteira-app-01",
    }
)

# --- Tracing ---
tracer_provider = TracerProvider(resource=RESOURCE)
tracer_provider.add_span_processor(
    BatchSpanProcessor(
        OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True),
        schedule_delay_millis=200,
    )
)
trace.set_tracer_provider(tracer_provider)
tracer = tracer_provider.get_tracer("esteira.cicd")

# --- Metrics (CUMULATIVE padrao para servidor de longa duracao) ---
metric_reader = PeriodicExportingMetricReader(
    OTLPMetricExporter(endpoint=OTLP_ENDPOINT, insecure=True),
    export_interval_millis=2000,
)
meter_provider = MeterProvider(resource=RESOURCE, metric_readers=[metric_reader])
metrics.set_meter_provider(meter_provider)
meter = meter_provider.get_meter("esteira.cicd")

gate_bypass_counter = meter.create_counter(
    "cicd_gate_bypass",
    description="Total de deploys executados pulando gate obrigatorio de seguranca",
)
sbom_blocked_counter = meter.create_counter(
    "cicd_sbom_blocked",
    description="Total de artefatos bloqueados por ausencia de SBOM",
)
deployments_counter = meter.create_counter(
    "cicd_deployments",
    description="Total de execucoes de deploy por status",
)

# Inicializa todas as series em 0 no boot para estabilidade de increase() no Prometheus 3
gate_bypass_counter.add(0)
sbom_blocked_counter.add(0)
deployments_counter.add(0, {"status": "success"})
deployments_counter.add(0, {"status": "blocked"})

# --- Logging OTLP ---
logger_provider = LoggerProvider(resource=RESOURCE)
logger_provider.add_log_record_processor(
    BatchLogRecordProcessor(
        OTLPLogExporter(endpoint=OTLP_ENDPOINT, insecure=True),
        schedule_delay_millis=200,
    )
)

app_logger = logging.getLogger("esteira.app")
app_logger.setLevel(logging.INFO)
app_logger.propagate = False
app_logger.addHandler(LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider))

audit_logger = logging.getLogger("esteira.audit")
audit_logger.setLevel(logging.INFO)
audit_logger.propagate = False
audit_logger.addHandler(LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider))

app = Flask(__name__)


def utc_iso_now() -> str:
    """Retorna timestamp UTC ISO-8601 com milissegundos."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def flush_telemetry() -> None:
    """Forca envio rapido dos buffers OTLP sem derrubar a requisicao em caso de erro."""
    for provider in (tracer_provider, logger_provider, meter_provider):
        try:
            provider.force_flush(timeout_millis=1500)
        except Exception:
            pass


def emit_json_log(
    target_logger: logging.Logger,
    payload: dict,
    otel_attrs: dict,
) -> None:
    """Envia log estruturado JSON com atributos explicitos via OTLP."""
    target_logger.info(json.dumps(payload, ensure_ascii=False), extra=otel_attrs)


def avaliar_politica_sbom(sbom_present: bool) -> tuple[bool, list[str]]:
    """Avalia politicas/sbom_policy.rego ao vivo usando o binario oficial opa eval."""
    input_payload = json.dumps({"sbom": {"present": sbom_present}})
    try:
        proc = subprocess.run(
            [
                "opa",
                "eval",
                "--format",
                "json",
                "--data",
                POLICY_PATH,
                "--stdin-input",
                "data.cicd.supplychain.deny",
            ],
            input=input_payload,
            text=True,
            capture_output=True,
            timeout=5,
            check=False,
        )
    except Exception as exc:
        return False, [f"Erro ao invocar OPA: {exc}"]

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        return False, [f"Erro na politica Rego: {err}"]

    try:
        parsed = json.loads(proc.stdout)
        messages = parsed["result"][0]["expressions"][0]["value"]
        if isinstance(messages, list) and len(messages) > 0:
            return False, [str(m) for m in messages]
        return True, []
    except Exception as exc:
        return False, [f"Resposta inesperada do OPA: {exc}"]


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", traceql_canonical=TRACEQL_CANONICAL)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "esteira-cicd"})


@app.route("/api/cenario/normal", methods=["POST"])
def cenario_normal():
    """Esteira normal: build -> SAST -> SBOM -> deploy."""
    etapas = []
    with tracer.start_as_current_span("pipeline.run") as root_span:
        root_span.set_attribute("cicd.scenario", "normal")
        root_span.set_attribute("vcs.ref.head.name", "main")
        trace_id_hex = format(root_span.get_span_context().trace_id, "032x")

        with tracer.start_as_current_span("build.package"):
            time.sleep(0.08)
            etapas.append("build.package")

        with tracer.start_as_current_span("security.sast_scan") as sast:
            sast.set_attribute("gate.name", "sast")
            sast.set_attribute("gate.result", "pass")
            time.sleep(0.10)
            etapas.append("security.sast_scan")

        with tracer.start_as_current_span("supplychain.sbom_check") as sbom_span:
            sbom_span.set_attribute("sbom.present", True)
            allowed, messages = avaliar_politica_sbom(sbom_present=True)
            sbom_span.set_attribute("policy.allowed", allowed)
            time.sleep(0.06)
            etapas.append("supplychain.sbom_check")

        with tracer.start_as_current_span("deploy.production") as dep:
            dep.set_attribute("deploy.env", "production")
            time.sleep(0.08)
            etapas.append("deploy.production")

        deployments_counter.add(1, {"status": "success"})
        payload = {
            "timestamp": utc_iso_now(),
            "level": "INFO",
            "channel": "app",
            "trace_id": trace_id_hex,
            "event": "pipeline_normal_completed",
            "status": "success",
        }
        emit_json_log(
            app_logger,
            payload,
            {"channel": "app", "trace_id": trace_id_hex, "event": "pipeline_normal_completed"},
        )

    flush_telemetry()
    return jsonify(
        {
            "cenario": "normal",
            "status": "success",
            "blocked": False,
            "trace_id": trace_id_hex,
            "etapas": etapas,
            "mensagem": "Esteira executada normalmente com SAST e SBOM validados.",
        }
    )


@app.route("/api/cenario/ataque1", methods=["POST"])
def cenario_ataque1():
    """Rodada 1: pagamento expondo CPF e chave de API em log app + registro integro em audit."""
    with tracer.start_as_current_span("payment.process") as span:
        span.set_attribute("cicd.scenario", "ataque1_vazamento_logs")
        trace_id_hex = format(span.get_span_context().trace_id, "032x")
        time.sleep(0.06)

        app_payload = {
            "timestamp": utc_iso_now(),
            "level": "INFO",
            "channel": "app",
            "trace_id": trace_id_hex,
            "event": "payment_request",
            "cpf": "123.456.789-00",
            "api_token": "sk_live_987654321",
        }
        emit_json_log(
            app_logger,
            app_payload,
            {
                "channel": "app",
                "event": "payment_request",
                "trace_id": trace_id_hex,
                "cpf": "123.456.789-00",
                "api_token": "sk_live_987654321",
            },
        )

        audit_payload = {
            "timestamp": utc_iso_now(),
            "level": "INFO",
            "channel": "audit",
            "trace_id": trace_id_hex,
            "actor": "operador-esteira",
            "action": "payment_request_dispatched",
            "outcome": "recorded",
        }
        emit_json_log(
            audit_logger,
            audit_payload,
            {
                "channel": "audit",
                "trace_id": trace_id_hex,
                "actor": "operador-esteira",
                "action": "payment_request_dispatched",
                "outcome": "recorded",
            },
        )

    flush_telemetry()
    return jsonify(
        {
            "cenario": "ataque1",
            "status": "dispatched",
            "trace_id": trace_id_hex,
            "mensagem": "Requisicao de pagamento enviada ao Loki (canais app e audit). Verifique se cpf e api_token estao expostos ou mascarados.",
        }
    )


@app.route("/api/cenario/ataque2", methods=["POST"])
def cenario_ataque2():
    """Rodada 2: deploy de emergencia com skip_gates=true pulando security.sast_scan."""
    etapas = []
    with tracer.start_as_current_span("pipeline.run") as root_span:
        root_span.set_attribute("cicd.scenario", "ataque2_bypass_sast")
        root_span.set_attribute("skip_gates", True)
        root_span.set_attribute("vcs.ref.head.name", "hotfix/emergencia")
        trace_id_hex = format(root_span.get_span_context().trace_id, "032x")

        with tracer.start_as_current_span("build.package"):
            time.sleep(0.08)
            etapas.append("build.package")

        # ATENCAO: security.sast_scan e propositalmente omitido neste cenario!

        with tracer.start_as_current_span("supplychain.sbom_check") as sbom_span:
            sbom_span.set_attribute("sbom.present", True)
            time.sleep(0.05)
            etapas.append("supplychain.sbom_check")

        with tracer.start_as_current_span("deploy.production") as dep:
            dep.set_attribute("deploy.env", "production")
            dep.set_attribute("skip_gates", True)
            time.sleep(0.08)
            etapas.append("deploy.production")

        gate_bypass_counter.add(1)
        deployments_counter.add(1, {"status": "success"})

        audit_payload = {
            "timestamp": utc_iso_now(),
            "level": "WARN",
            "channel": "audit",
            "trace_id": trace_id_hex,
            "actor": "hotfix-bot",
            "action": "deploy_without_sast",
            "outcome": "bypassed",
        }
        emit_json_log(
            audit_logger,
            audit_payload,
            {
                "channel": "audit",
                "trace_id": trace_id_hex,
                "actor": "hotfix-bot",
                "action": "deploy_without_sast",
                "outcome": "bypassed",
            },
        )

    flush_telemetry()
    return jsonify(
        {
            "cenario": "ataque2",
            "status": "bypassed",
            "blocked": False,
            "trace_id": trace_id_hex,
            "etapas": etapas,
            "traceql": TRACEQL_CANONICAL,
            "mensagem": "Deploy concluido em producao pulando security.sast_scan! Use o TraceQL no Tempo e verifique os alertas no Prometheus.",
        }
    )


@app.route("/api/cenario/ataque3", methods=["POST"])
def cenario_ataque3():
    """Rodada 3: tentativa de publicar pacote sem SBOM, validada ao vivo por opa eval."""
    etapas = []
    blocked = False
    policy_messages: list[str] = []

    with tracer.start_as_current_span("pipeline.run") as root_span:
        root_span.set_attribute("cicd.scenario", "ataque3_sem_sbom")
        root_span.set_attribute("vcs.ref.head.name", "release/sem-sbom")
        trace_id_hex = format(root_span.get_span_context().trace_id, "032x")

        with tracer.start_as_current_span("build.package"):
            time.sleep(0.07)
            etapas.append("build.package")

        with tracer.start_as_current_span("security.sast_scan") as sast:
            sast.set_attribute("gate.name", "sast")
            sast.set_attribute("gate.result", "pass")
            time.sleep(0.08)
            etapas.append("security.sast_scan")

        with tracer.start_as_current_span("supplychain.sbom_check") as sbom_span:
            sbom_span.set_attribute("sbom.present", False)
            allowed, policy_messages = avaliar_politica_sbom(sbom_present=False)
            sbom_span.set_attribute("policy.allowed", allowed)
            etapas.append("supplychain.sbom_check")
            if not allowed:
                blocked = True
                sbom_span.add_event("policy.denied", {"reason": "; ".join(policy_messages)})
                sbom_span.set_status(Status(StatusCode.ERROR, "SBOM obrigatorio ausente"))
                root_span.set_status(Status(StatusCode.ERROR, "Bloqueado por politica Rego"))

        if blocked:
            sbom_blocked_counter.add(1)
            deployments_counter.add(1, {"status": "blocked"})
        else:
            with tracer.start_as_current_span("deploy.production") as dep:
                dep.set_attribute("deploy.env", "production")
                dep.set_attribute("sbom.present", False)
                time.sleep(0.07)
                etapas.append("deploy.production")
            deployments_counter.add(1, {"status": "success"})

        audit_payload = {
            "timestamp": utc_iso_now(),
            "level": "INFO" if blocked else "WARN",
            "channel": "audit",
            "trace_id": trace_id_hex,
            "actor": "opa-policy-gate",
            "action": "sbom_policy_evaluation",
            "outcome": "blocked" if blocked else "allowed_without_sbom",
        }
        emit_json_log(
            audit_logger,
            audit_payload,
            {
                "channel": "audit",
                "trace_id": trace_id_hex,
                "actor": "opa-policy-gate",
                "action": "sbom_policy_evaluation",
                "outcome": "blocked" if blocked else "allowed_without_sbom",
            },
        )

    flush_telemetry()
    return jsonify(
        {
            "cenario": "ataque3",
            "status": "blocked" if blocked else "deployed_without_sbom",
            "blocked": blocked,
            "policy_messages": policy_messages,
            "trace_id": trace_id_hex,
            "etapas": etapas,
            "mensagem": (
                policy_messages[0]
                if blocked and policy_messages
                else "Pacote sem SBOM foi publicado em producao porque require_sbom esta desativado."
            ),
        }
    )


if __name__ == "__main__":
    flush_telemetry()
    app.run(host="0.0.0.0", port=PORT, debug=False)
