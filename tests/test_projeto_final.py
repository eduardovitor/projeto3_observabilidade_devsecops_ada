"""Suite de testes automatizados (stdlib pura) do Projeto Final de Observabilidade."""

from __future__ import annotations

import ast
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html import escape
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
    "docs/TEMPLATE_RELATORIO.md",
    "docs/TEMPLATE_RELATORIO.docx",
    "docs/apresentacao_projeto_final_alunos.html",
    "docs/GUIA_TRILHA_1_OFFLINE.md",
    "docs/GUIA_TRILHA_2_DOCKER.md",
    "docs/GUIA_TRILHA_3_CI.md",
    "docs/REFERENCIA_CONCEITOS_E_FERRAMENTAS.md",
    ".gitattributes",
    "docker-compose.yml",
    "selfcheck.py",
    ".github/workflows/observability_gate.yml",
    "esteira-app/Dockerfile",
    "esteira-app/requirements.txt",
    "esteira-app/app.py",
    "esteira-app/templates/index.html",
    "observability/otel-collector-config.yaml",
    "observability/alert-rules.yml",
    "observability/prometheus.yml",
    "observability/loki-config.yaml",
    "observability/tempo-config.yaml",
    "observability/grafana/provisioning/datasources/datasources.yaml",
    "observability/grafana/provisioning/dashboards/dashboards.yaml",
    "observability/grafana/dashboards/painel_projeto_final.json",
    "politicas/sbom_policy.rego",
    "politicas/gerar_dossie.py",
    "simulador-offline/simulador_ui_projeto_final.html",
]

FORBIDDEN_STUDENT_PATTERNS = [
    (r"\bcy-se-010\b", "CY-SE-010"),
    (r"\bcy-se-013\b", "CY-SE-013"),
    (r"\bcy-se-014\b", "CY-SE-014"),
    (r"\bada\b", "Ada"),
    (r"\bcaixa\b(?!-preta)", "Caixa"),
    (r"\bleigo\b", "leigo"),
    (r"sem conhecimento", "sem conhecimento"),
    (r"nível fácil", "nivel facil"),
    (r"básico demais", "basico demais"),
    (r"\bghp_[A-Za-z0-9_]{36}\b", "GitHub token"),
    (r"\bAKIA[0-9A-Z]{16}\b", "AWS key"),
]


def make_filled_docx(text: str, out_path: Path) -> None:
    paras = "".join(
        f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>'
        for line in text.splitlines()
        if line.strip()
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{paras}<w:sectPr/></w:body></w:document>"
    )
    ctypes = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ctypes.encode("utf-8"))
        zf.writestr("_rels/.rels", rels.encode("utf-8"))
        zf.writestr("word/document.xml", doc_xml.encode("utf-8"))


class TestProjetoFinalObservabilidade(unittest.TestCase):
    def test_required_files_and_lf(self) -> None:
        text_exts = {".md", ".py", ".yaml", ".yml", ".rego", ".html", ".json", ".txt", ""}
        for rel in REQUIRED_FILES:
            p = PROJ / rel
            with self.subTest(file=rel):
                self.assertTrue(p.is_file(), f"Arquivo ausente: {rel}")
                if p.suffix in text_exts:
                    raw = p.read_bytes()
                    self.assertNotIn(b"\r", raw, f"CR encontrado em {rel}")

    def test_python_compiles(self) -> None:
        for rel in ("esteira-app/app.py", "politicas/gerar_dossie.py", "selfcheck.py"):
            p = PROJ / rel
            py_compile.compile(str(p), doraise=True)
            ast.parse(p.read_text(encoding="utf-8"))

    def test_no_forbidden_terms_in_student_files(self) -> None:
        for rel in REQUIRED_FILES:
            p = PROJ / rel
            if p.suffix in {".md", ".py", ".yaml", ".yml", ".rego", ".html", ".json", ".txt"}:
                content = p.read_text(encoding="utf-8")
                for pat, desc in FORBIDDEN_STUDENT_PATTERNS:
                    with self.subTest(file=rel, rule=desc):
                        self.assertIsNone(re.search(pat, content, re.IGNORECASE))

    def _prepare_solved_copy(self, dest: Path, include_t3: bool = False) -> str:
        shutil.copytree(PROJ, dest, dirs_exist_ok=True)
        otel = dest / "observability" / "otel-collector-config.yaml"
        otel.write_text(
            otel.read_text(encoding="utf-8").replace(
                "      processors: [memory_limiter, batch]\n      exporters: [otlphttp/loki]",
                "      processors: [memory_limiter, transform/scrub_pii, batch]\n      exporters: [otlphttp/loki]",
            ),
            encoding="utf-8",
            newline="\n",
        )
        alert = dest / "observability" / "alert-rules.yml"
        alert.write_text(
            alert.read_text(encoding="utf-8").replace("> 50", "> 0").replace("for: 60m", "for: 0m"),
            encoding="utf-8",
            newline="\n",
        )
        rego = dest / "politicas" / "sbom_policy.rego"
        rego.write_text(
            rego.read_text(encoding="utf-8").replace("require_sbom := false", "require_sbom := true"),
            encoding="utf-8",
            newline="\n",
        )
        rel_md = dest / "docs" / "TEMPLATE_RELATORIO.md"
        filled_text = rel_md.read_text(encoding="utf-8").replace(
            "<<PREENCHA_AQUI>>",
            "Evidencia validada: { name = \"security.sast_scan\" } !~ { resource.service.name = \"esteira-cicd\" && name = \"deploy.production\" }",
        )
        rel_md.write_text(filled_text, encoding="utf-8", newline="\n")

        if include_t3:
            wf = dest / ".github" / "workflows" / "observability_gate.yml"
            lines = []
            for ln in wf.read_text(encoding="utf-8").splitlines():
                if "# TODO (Trilha 3)" in ln:
                    continue
                if ln.startswith("      # "):
                    lines.append("      " + ln[8:])
                else:
                    lines.append(ln)
            wf.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        subprocess.run([sys.executable, str(dest / "politicas" / "gerar_dossie.py")], check=True, cwd=str(dest))
        return filled_text

    def test_broken_state_fails_selfcheck(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "proj"
            shutil.copytree(PROJ, dest)
            proc = subprocess.run(
                [sys.executable, str(dest / "selfcheck.py"), "--trilha", "1"],
                cwd=str(dest),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)

    def test_solved_trilha_1_2_3_and_docx(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "proj_md"
            filled_text = self._prepare_solved_copy(dest, include_t3=True)
            for trilha in ("1", "2", "3"):
                proc = subprocess.run(
                    [sys.executable, str(dest / "selfcheck.py"), "--trilha", trilha],
                    cwd=str(dest),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"Trilha {trilha} falhou:\n{proc.stdout}\n{proc.stderr}")
            resumo = (dest / "resumo_entrega.txt").read_text(encoding="utf-8")
            self.assertIn("APROVADO PARA ENVIO", resumo)
            self.assertNotIn("[PENDENTE]", resumo)

            # Testa leitura nativa de .docx sem .md presente
            (dest / "docs" / "TEMPLATE_RELATORIO.md").unlink()
            make_filled_docx(filled_text, dest / "docs" / "TEMPLATE_RELATORIO.docx")
            proc_docx = subprocess.run(
                [sys.executable, str(dest / "selfcheck.py"), "--trilha", "1"],
                cwd=str(dest),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_docx.returncode, 0, f"Docx falhou:\n{proc_docx.stdout}\n{proc_docx.stderr}")


if __name__ == "__main__":
    unittest.main()
