#!/usr/bin/env python3
"""Verifica o modo B (GTP-U direto ao eNodeB): Echo ao link-local do celular e ao global pelo túnel."""
import sys, time
from bancada6 import Bancada, resumo
from scapy.layers.inet6 import ICMPv6EchoRequest, ICMPv6EchoReply

b = Bancada(serial=sys.argv[1] if len(sys.argv) > 1 else None)
try:
    b.descobrir_nut()
    teid = b.preparar_modo_b()
    print(f"NUT {b.nut} | link-local {b.nut_ll} | TN1 link-local {b.tn1_ll} | TEID descida 0x{teid:08x}")
    for nome, pkt, ident in (("link-local", b.base_ll() / ICMPv6EchoRequest(id=0x5b01, seq=1, data=b"modoB-ll"), 0x5b01),
                             ("global via túnel", b.base() / ICMPv6EchoRequest(id=0x5b02, seq=1, data=b"modoB-gl"), 0x5b02)):
        t0 = time.time()
        b.enviar_gtp(pkt)
        r = b.esperar(lambda p: p.haslayer(ICMPv6EchoReply) and p[ICMPv6EchoReply].id == ident, 3, t0)
        print(f"{nome}: {'OK ' + resumo(r) + ' -> ' + r.dst if r else 'sem resposta'}")
        time.sleep(1.2)
finally:
    b.fechar()
