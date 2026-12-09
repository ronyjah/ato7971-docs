#!/usr/bin/env python3
"""Baixa as referencias normativas do Ato Anatel 7971/2023 (e as de apoio) em referencias/.

  python3 tools/fetch_refs.py            # tudo
  python3 tools/fetch_refs.py --only rfc # rfc | 3gpp | etsi | ipv6ready

Os arquivos baixados sao dados (nao versionar os .zip/.pdf; ver .gitignore).
"""
import argparse
import os
import re
import sys
import urllib.request
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "referencias")
UA = {"User-Agent": "Mozilla/5.0 (ref-fetcher)"}

# RFC: (numero, motivo)
RFCS = [
    (8200, "IPv6 (Ato 2.5; grupos 1-3 do IPv6 Ready)"),
    (7084, "CE Router (Ato 2.6; secao 4, fixo)"),
    (4291, "Arquitetura de enderecamento (RQ_000_7050)"),
    (4861, "Neighbor Discovery (RS/RA no PDP/PDN)"),
    (4862, "SLAAC (RQ_000_7001..7030)"),
    (4443, "ICMPv6 (Parameter Problem, Time Exceeded)"),
    (7066, "IPv6 para hosts celulares 3GPP"),
    (6459, "IPv6 no 3GPP EPS"),
    (7112, "Cadeia de cabecalhos com fragmentos"),
    (5722, "Fragmentos sobrepostos"),
    (8021, "Fragmentos atomicos"),
    (5095, "Deprecacao do RH0"),
    (8981, "Enderecos temporarios (Android)"),
    (2464, "IPv6 sobre Ethernet (formato EUI-64, referencia do TAHI)"),
]

# 3GPP: (spec, release-letter ou versao exata, motivo). 'g' = Rel-16 (mais recente).
SPECS_3GPP = [
    ("36.523-1", "gb0", "Conformidade de protocolo do UE (Ato 2.1, versao exigida 16.11.0)"),
    ("36.523-2", "g", "ICS/IXIT dos testes do 36.523-1"),
    ("36.508", "g", "Ambiente comum de teste E-UTRA (celulas, mensagens default)"),
    ("34.108", "f", "Ambiente comum de teste UTRA (celulas 3G dos testes inter-RAT)"),
    ("24.301", "g", "NAS EPS (attach, TAU, detach, ESM/PDN)"),
    ("24.008", "g", "NAS 2G/3G (MM/GMM/SM, PDP IPv4v6)"),
    ("36.331", "g", "RRC LTE (SIB6, idleModeMobilityControlInfo)"),
    ("25.331", "g", "RRC UTRA (SIB19, dedicatedPriorityInformation, CELL_PCH)"),
    ("36.304", "g", "Procedimentos de idle LTE (reselecao por prioridade)"),
    ("25.304", "g", "Procedimentos de idle UTRA (reselecao para E-UTRA)"),
    ("23.401", "g", "Arquitetura EPS e interfuncionamento Gn/S3"),
    ("23.060", "g", "GPRS/UMTS (PDP IPv4v6, RAU)"),
    ("29.060", "g", "GTPv1-C (Gn: SGSN Context Request/Response)"),
    ("29.061", "g", "Interfuncionamento com redes IP (RA/SLAAC no PDP)"),
    ("33.401", "g", "Seguranca EPS (contexto mapeado, K'ASME)"),
    ("33.102", "g", "Seguranca 3G"),
]

ETSI = [
    ("102514", "02.01.01_60", "ts_102514v020101p.pdf", "Catalogo de requisitos IPv6 (Ato 2.2, RQ_000_70xx)"),
    ("102516", "03.01.01_60", None, "TSS&TP IPv6 core: propositos de teste dos RQ do 102 514"),
]

IPV6READY = [
    ("https://www.ipv6ready.org/docs/Core_Conformance_5_1_2.pdf", "IPv6Ready_Core_Conformance_5_1_2.pdf",
     "IPv6 Ready Core Protocols 5.1.2 (Ato 2.4; V6LC.1.x)"),
    ("https://www.ipv6ready.org/docs/CE_Router_Conformance_Latest.pdf", "IPv6Ready_CE_Router_Conformance_Latest.pdf",
     "IPv6 Ready CE Router (Ato 2.3; base do AutoBECR6)"),
]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def vkey(v):
    return [int(c) if c.isdigit() else 10 + ord(c) - ord("a") for c in v]


def fetch_rfc(out):
    for n, why in RFCS:
        p = os.path.join(out, "rfc", f"rfc{n}.txt")
        if not os.path.exists(p):
            save(p, get(f"https://www.rfc-editor.org/rfc/rfc{n}.txt"))
        print(f"ok RFC {n:<5} {why}")


def fetch_3gpp(out):
    for spec, ver, why in SPECS_3GPP:
        series = spec.split(".")[0]
        base = f"https://www.3gpp.org/ftp/Specs/archive/{series}_series/{spec}/"
        stem = spec.replace(".", "")
        try:
            if len(ver) == 3:
                name = f"{stem}-{ver}"
            else:
                page = get(base).decode(errors="replace")
                vs = set(re.findall(rf"{re.escape(stem)}-({ver}[0-9a-z]{{2}})\.zip", page))
                if not vs:
                    raise RuntimeError(f"sem versao {ver}xx")
                name = f"{stem}-{max(vs, key=vkey)}"
            z = os.path.join(out, "3gpp", name + ".zip")
            if not os.path.exists(z):
                save(z, get(base + name + ".zip"))
            with zipfile.ZipFile(z) as zf:
                zf.extractall(os.path.join(out, "3gpp", name))
            print(f"ok {name:<14} {why}")
        except Exception as e:  # noqa: BLE001
            print(f"FALHOU {spec}: {e}", file=sys.stderr)


def fetch_etsi(out):
    for num, ver, fname, why in ETSI:
        base = f"https://www.etsi.org/deliver/etsi_ts/102500_102599/{num}/{ver}/"
        try:
            if fname is None:
                fname = re.findall(r"(ts_\d+v\d+p\.pdf)", get(base).decode(errors="replace"))[0]
            p = os.path.join(out, "etsi", fname)
            if not os.path.exists(p):
                save(p, get(base + fname))
            print(f"ok ETSI TS {num} {ver}  {why}")
        except Exception as e:  # noqa: BLE001
            print(f"FALHOU ETSI {num}: {e}", file=sys.stderr)


def fetch_ipv6ready(out):
    for url, fname, why in IPV6READY:
        p = os.path.join(out, "ipv6ready", fname)
        try:
            if not os.path.exists(p):
                save(p, get(url))
            print(f"ok {fname}  {why}")
        except Exception as e:  # noqa: BLE001
            print(f"FALHOU {url}: {e}", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=("rfc", "3gpp", "etsi", "ipv6ready"))
    ap.add_argument("--out", default=ROOT)
    a = ap.parse_args()
    steps = {"rfc": fetch_rfc, "3gpp": fetch_3gpp, "etsi": fetch_etsi, "ipv6ready": fetch_ipv6ready}
    for k, fn in steps.items():
        if a.only in (None, k):
            fn(a.out)


if __name__ == "__main__":
    main()
