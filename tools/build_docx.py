#!/usr/bin/env python3
"""Gera .docx a partir de um .md de docs/ (pandoc + estilo tools/reference.docx).

  python3 tools/diagramas.py && python3 tools/build_docx.py                 # o plano
  python3 tools/build_docx.py docs/RELATORIO_PROGRESSO_2026-12-09.md        # outro documento
"""
import os
import re
import shutil
import subprocess
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")
SRC = os.path.join(DOCS, "PLANO_DESENVOLVIMENTO.md")
DST = os.path.join(DOCS, "PLANO_DESENVOLVIMENTO.docx")
MAXW = int(17 / 2.54 * 914400)  # largura útil A4 com margens de 2 cm, em EMU


def main():
    import sys
    global SRC, DST
    if len(sys.argv) > 1:
        SRC = os.path.abspath(sys.argv[1])
        DST = os.path.splitext(SRC)[0] + ".docx"
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.docx")
        subprocess.run(["pandoc", SRC, "-f", "gfm", "--resource-path", os.path.dirname(SRC) + os.pathsep + DOCS, "-o", raw,
                        "--reference-doc", os.path.join(HERE, "reference.docx"),
                        "--shift-heading-level-by=-1", "--toc", "--toc-depth=2",
                        "-M", "lang=pt-BR", "-M", "toc-title=Sumário"], check=True)
        u = os.path.join(tmp, "u")
        zipfile.ZipFile(raw).extractall(u)

        p = os.path.join(u, "word", "document.xml")
        s = open(p, encoding="utf-8").read()
        s = s.replace("<w:sectPr /></w:body>",
                      '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" '
                      'w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body>')

        def fit(m):
            cx, cy = int(m.group(1)), int(m.group(2))
            if cx > MAXW:
                cy, cx = cy * MAXW // cx, MAXW
            return f'cx="{cx}" cy="{cy}"'
        s = re.sub(r'cx="(\d+)" cy="(\d+)"', fit, s)
        open(p, "w", encoding="utf-8").write(s)

        p = os.path.join(u, "word", "settings.xml")
        s = open(p, encoding="utf-8").read()
        if "updateFields" not in s:  # Word pergunta e preenche o sumário ao abrir
            s = re.sub(r"(<w:settings[^>]*>)", r'\1<w:updateFields w:val="true"/>', s, count=1)
        open(p, "w", encoding="utf-8").write(s)

        out = os.path.join(tmp, "out.docx")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(u):
                for f in files:
                    full = os.path.join(root, f)
                    z.write(full, os.path.relpath(full, u))
        shutil.copy(out, DST)
    print("ok", os.path.abspath(DST))


if __name__ == "__main__":
    main()
