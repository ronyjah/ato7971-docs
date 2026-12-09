#!/usr/bin/env python3
"""Executa os testes IPv6 Ready (Ato 7971 item 3.4) contra um celular registrado na célula.

  .venv/bin/python run_v6lc.py [--serial S] [--testes 1.1.2,1.2.1] [--saida resultados/]

Imprime uma linha por parte e grava resultados/<data>_<serial>/resultado.json + pcap por teste.
"""
import argparse
import json
import os
import sys
import time
from dataclasses import asdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bancada6 import Bancada, Resultado  # noqa: E402
import v6lc  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial")
    ap.add_argument("--testes", default=",".join(v6lc.TESTES))
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados"))
    a = ap.parse_args()

    stamp = time.strftime("%Y%m%d_%H%M%S")
    outdir = os.path.join(a.saida, f"{stamp}_{a.serial or 'celular'}")
    b = Bancada(serial=a.serial, pcap_dir=outdir)
    res = []
    try:
        nut = b.descobrir_nut()
        print(f"NUT {nut} (serial {a.serial or 'padrão'})  TN1 {b.tn1}  iface {b.iface}")
        if not b.echo_ok():
            print("Common Setup 1.1 falhou: o celular não respondeu ao Echo Request do TN1")
            return 2
        b.salvar_pcap("00_setup.pcap")
        for t in a.testes.split(","):
            fn = v6lc.TESTES.get(t.strip())
            if not fn:
                print(f"teste desconhecido {t}")
                continue
            try:
                rs = fn(b)
            except Exception as e:  # noqa: BLE001
                rs = [Resultado(f"V6LC.{t}", "-", "INCONCLUSIVO", f"erro do testador: {e!r}")]
            pc = b.salvar_pcap(f"V6LC_{t}.pcap")
            for r in rs:
                r.evidencia.append(f"pcap: {os.path.basename(pc) if pc else '-'}")
                print(r.linha(), flush=True)
                res.append(r)
    finally:
        b.fechar()
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "resultado.json"), "w") as f:
        json.dump({"nut": b.nut, "serial": a.serial, "data": stamp, "resultados": [asdict(r) for r in res]}, f,
                  indent=1, ensure_ascii=False)
    n = {v: sum(r.veredito == v for r in res) for v in ("APROVADO", "REPROVADO", "INCONCLUSIVO")}
    print(f"total: {n['APROVADO']} aprovados, {n['REPROVADO']} reprovados, {n['INCONCLUSIVO']} inconclusivos | {outdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
