#!/usr/bin/env python3
"""Suíte IPv6 do Ato 7971, seção 3 (itens que validam IPv6) contra UM celular, com relatório.

  .venv/bin/python3.12 run_suite.py --serial S [--modelo "Moto G9 Plus"] [--sem-etsi] [--testes 1.1.2,...]

Executa: 3.6.3 a) ping (ICMPv6 nos dois sentidos) · 3.4 IPv6 Ready (13 testes V6LC) · 3.5 ETSI TS 102 514 (6 RQ).
Grava resultados/<data>_<serial>_suite/ com JSON, pcaps e RELATORIO_<serial>.md/.docx/.pdf.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
ATO = os.path.abspath(os.path.join(AQUI, ".."))


def sh(cmd, timeout=1800):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, "\n".join(l for l in (p.stdout + p.stderr).splitlines() if "WARNING" not in l)


def adb(serial, cmd):
    return subprocess.run(["adb", "-s", serial, "shell", cmd], capture_output=True, text=True, timeout=20).stdout.strip()


def ping_item(serial, n=5):
    ad = adb(serial, "ip -o addr show | grep -E 'rmnet|ccmni'")
    v6 = re.findall(r"inet6 (2001:db8:[0-9a-f:]+)/64", ad)
    if not v6:
        return {"veredito": "INCONCLUSIVO", "detalhe": "celular sem endereço IPv6 global"}
    _, saida = sh(["adb", "-s", serial, "shell", f"ping6 -c {n} -W 3 2001:db8:cafe::1"], 60)
    _, entrada = sh(["ping", "-c", str(n), "-W", "2", v6[0]], 60)
    rx = lambda t: int(re.search(r"(\d+) received", t).group(1)) if re.search(r"(\d+) received", t) else 0
    ok = rx(saida) > 0 and rx(entrada) > 0
    return {"veredito": "APROVADO" if ok else "REPROVADO",
            "detalhe": f"ping6 celular→rede {rx(saida)}/{n}; rede→celular {rx(entrada)}/{n} (destino {v6[0]})"}


def ultimo_dir(base, sufixo):
    ds = sorted(d for d in os.listdir(base) if d.endswith(sufixo))
    return os.path.join(base, ds[-1]) if ds else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", required=True)
    ap.add_argument("--modelo", default="")
    ap.add_argument("--testes", default="")
    ap.add_argument("--sem-etsi", action="store_true")
    a = ap.parse_args()
    res_base = os.path.join(AQUI, "resultados")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out = os.path.join(res_base, f"{stamp}_{a.serial}_suite")
    os.makedirs(out, exist_ok=True)

    info = {
        "serial": a.serial,
        "modelo": a.modelo or adb(a.serial, "getprop ro.product.model"),
        "fabricante": adb(a.serial, "getprop ro.product.manufacturer"),
        "android": adb(a.serial, "getprop ro.build.version.release"),
        "build": adb(a.serial, "getprop ro.build.fingerprint"),
        "baseband": adb(a.serial, "getprop gsm.version.baseband"),
        "data": time.strftime("%d/%m/%Y %H:%M"),
    }
    print(f"== {info['fabricante']} {info['modelo']} (Android {info['android']}) serial {a.serial}", flush=True)

    # 3.6.3 a) ping
    ping = ping_item(a.serial)
    print(f"ping: {ping['veredito']} {ping['detalhe']}", flush=True)

    # 3.4 IPv6 Ready
    cmd = [PY, os.path.join(AQUI, "run_v6lc.py"), "--serial", a.serial, "--saida", out]
    if a.testes:
        cmd += ["--testes", a.testes]
    rc, txt = sh(cmd)
    print(txt, flush=True)
    d = ultimo_dir(out, f"_{a.serial}")
    v6lc = json.load(open(os.path.join(d, "resultado.json")))["resultados"] if d else []

    # 3.5 ETSI
    etsi = []
    if not a.sem_etsi:
        rc, txt = sh([PY, os.path.join(AQUI, "etsi.py"), "--serial", a.serial, "--saida", out], 300)
        print(txt, flush=True)
        de = ultimo_dir(out, "_etsi")
        if de and os.path.exists(os.path.join(de, "resultado_etsi.json")):
            etsi = json.load(open(os.path.join(de, "resultado_etsi.json")))["resultados"]

    tudo = {"aparelho": info, "ping": ping, "v6lc": v6lc, "etsi": etsi}
    json.dump(tudo, open(os.path.join(out, "suite.json"), "w"), indent=1, ensure_ascii=False)
    md = gerar_md(tudo)
    mdp = os.path.join(out, f"RELATORIO_{a.serial}.md")
    open(mdp, "w").write(md)
    rc, txt = sh(["python3", os.path.join(ATO, "tools", "build_docx.py"), mdp], 120)
    docx = mdp[:-3] + ".docx"
    if os.path.exists(docx):
        sh(["soffice", "--headless", "--convert-to", "pdf", "--outdir", out, docx], 180)
    print(f"relatório: {mdp[:-3]}.pdf / .docx | pasta {out}")
    return 0


SIMB = {"APROVADO": "✅", "REPROVADO": "❌", "INCONCLUSIVO": "⚪"}


def gerar_md(t):
    i = t["aparelho"]
    v6 = t["v6lc"]
    n = lambda lst, v: sum(1 for r in lst if r["veredito"] == v)
    L = [f"# Pré-ensaio IPv6 — Ato Anatel 7971, seção 3 — {i['fabricante']} {i['modelo']}", "",
         f"Data: {i['data']} · Serial: {i['serial']} · Android {i['android']}", "",
         "> **Pré-ensaio** em bancada própria (célula 4G em SDR + Open5GS, PLMN de teste 001-01, caixa "
         "blindada). Não substitui o ensaio em laboratório acreditado.", "",
         "## 1. Aparelho", "", "| Campo | Valor |", "|---|---|",
         f"| Fabricante / modelo | {i['fabricante']} {i['modelo']} |", f"| Android | {i['android']} |",
         f"| Build | `{i['build']}` |", f"| Baseband | `{i['baseband'] or '-'}` |", "",
         "## 2. Resumo", "", "| Item do Ato | Natureza | Resultado |", "|---|---|---|",
         f"| 3.6.3 a) ping | IPv6 | {SIMB[t['ping']['veredito']]} {t['ping']['veredito']} |",
         f"| 3.4 IPv6 Ready Core 5.1.2 (13 testes, {len(v6)} partes) | IPv6 | ✅ {n(v6, 'APROVADO')} · ❌ "
         f"{n(v6, 'REPROVADO')} · ⚪ {n(v6, 'INCONCLUSIVO')} |"]
    if t["etsi"]:
        e = t["etsi"]
        L.append(f"| 3.5 ETSI TS 102 514 (6 requisitos) | IPv6 | ✅ {n(e, 'APROVADO')} · ❌ {n(e, 'REPROVADO')} · "
                 f"⚪ {n(e, 'INCONCLUSIVO')} |")
    L.append("| 3.3 (36.523-1, 9 casos) | misto / não IPv6 | fora desta suíte (fases F3–F5 do plano) |")
    L += ["", "## 3. Item 3.6.3 a) — ping", "", f"{SIMB[t['ping']['veredito']]} {t['ping']['detalhe']}", "",
          "## 4. Item 3.4 — IPv6 Ready Core Protocols 5.1.2", "",
          "| Teste | Parte | Resultado | Detalhe |", "|---|---|---|---|"]
    for r in v6:
        L.append(f"| {r['teste']} | {r['parte']} | {SIMB.get(r['veredito'], '')} {r['veredito']} | "
                 f"{r['detalhe'].replace('|', '/')} |")
    if t["etsi"]:
        L += ["", "## 5. Item 3.5 — ETSI TS 102 514", "", "| Requisito | Resultado | Evidência |", "|---|---|---|"]
        for r in t["etsi"]:
            L.append(f"| RQ_000_{r['requisito']} | {SIMB.get(r['veredito'], '')} {r['veredito']} | "
                     f"{r['detalhe'].replace('|', '/')} |")
    L += ["", "## 6. Método e evidências", "",
          "- O PC atua como TN1 (`2001:db8:cafe::1`): os pacotes são escritos crus na `ogstun` (fora da pilha "
          "IPv6 do PC) e chegam ao celular pelo UPF/GTP-U. Destinos link-local usam o modo B (GTP-U direto ao eNodeB).",
          "- Só contam respostas do celular destinadas ao TN1 (o tráfego de fundo dos apps é ignorado).",
          "- ETSI: captura do S1AP (NAS em claro, EEA0), do GTP-U e da `ogstun` durante uma nova ativação de PDN.",
          "- Cada teste tem um pcap na pasta desta execução; `suite.json` traz todos os resultados.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    sys.exit(main())
