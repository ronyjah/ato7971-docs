#!/usr/bin/env python3
"""ETSI TS 102 514 (Ato 7971, item 3.5): RQ_000_7001, 7002, 7003, 7024, 7030, 7050.

Verificação passiva durante uma ativação de PDN: força um novo attach do celular (modo avião), captura
o S1AP (NAS) e o GTP-U na lo e o tráfego na ogstun, e compara:
  - IID que a rede manda no PDN Address (NAS Activate Default EPS Bearer Context Request)
    x link-local formado pelo celular                              -> 7003, 7024, 7030
  - Router Advertisement recebido x endereço global formado         -> 7002, 7050
  - DHCPv6 com estado (Solicit/Request) enquanto faz SLAAC           -> 7001

  .venv/bin/python3.12 etsi.py --serial S [--saida resultados/]
"""
import argparse
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scapy.layers.inet6 import ICMPv6ND_RA, ICMPv6ND_RS, ICMPv6NDOptPrefixInfo, IPv6  # noqa: E402
from scapy.layers.dhcp6 import DHCP6_Request, DHCP6_Solicit  # noqa: E402
from scapy.utils import RawPcapWriter  # noqa: E402

from bancada6 import PACKET_OUTGOING, _gtp_inner  # noqa: E402


def adb(serial, cmd, timeout=15):
    return subprocess.run(["adb", "-s", serial, "shell", cmd], capture_output=True, text=True, timeout=timeout).stdout


class Captura:
    """Captura na lo (S1AP/SCTP e GTP-U) e na ogstun, com timestamp."""

    def __init__(self):
        self.lo, self.tun, self._run = [], [], True
        self.s_lo = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0003))
        self.s_lo.bind(("lo", 0))
        self.s_tun = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0003))
        self.s_tun.bind(("ogstun", 0))
        for s in (self.s_lo, self.s_tun):
            s.settimeout(0.2)
        self.th = [threading.Thread(target=self._ler, args=(self.s_lo, self.lo), daemon=True),
                   threading.Thread(target=self._ler, args=(self.s_tun, self.tun), daemon=True)]
        for t in self.th:
            t.start()

    def _ler(self, s, dst):
        while self._run:
            try:
                d, a = s.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            if a[2] == PACKET_OUTGOING and s is self.s_lo:
                continue                                # lo: cada pacote aparece 2x
            if s is self.s_lo and not ((d[0] >> 4) == 4 and d[9] in (17, 132)):
                continue
            dst.append((time.time(), d))

    def parar(self):
        self._run = False
        for t in self.th:
            t.join(timeout=1)
        self.s_lo.close()
        self.s_tun.close()

    def gtp_ipv6(self):
        """Pacotes IPv6 de dentro do GTP-U na lo: (t, sentido, IPv6) com sentido 'dl' (para o eNodeB) ou 'ul'."""
        out = []
        for t, d in self.lo:
            if d[9] != 17:
                continue
            ihl = (d[0] & 0x0F) * 4
            if int.from_bytes(d[ihl + 2:ihl + 4], "big") != 2152:
                continue
            g = _gtp_inner(d[ihl + 8:])
            if g and g[1] and (g[1][0] >> 4) == 6:
                try:
                    out.append((t, "dl" if socket.inet_ntoa(d[16:20]) == "127.0.1.1" else "ul", IPv6(g[1])))
                except Exception:  # noqa: BLE001
                    pass
        return out

    def salvar(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        for nome, pk in (("etsi_lo_s1ap_gtpu.pcap", self.lo), ("etsi_ogstun.pcap", self.tun)):
            w = RawPcapWriter(os.path.join(outdir, nome), linktype=101)
            w.write_header(None)
            for t, d in pk:
                w.write_packet(d, sec=int(t), usec=int((t % 1) * 1e6))
            w.close()


def iid_do_nas(cap, ipv4):
    """Procura o IE PDN Address (LV) do tipo IPv4v6 no NAS em claro (EEA0) dentro do S1AP:
    0x0D 0x03 <IID 8 octetos> <IPv4 4 octetos>. Devolve o IID (8 bytes) ou None."""
    alvo = socket.inet_aton(ipv4)
    for t, d in cap.lo:
        if d[9] != 132:
            continue
        i = d.find(alvo)
        while i >= 10:
            if d[i - 10] == 0x0D and d[i - 9] == 0x03:
                return d[i - 8:i]
            i = d.find(alvo, i + 1)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", required=True)
    ap.add_argument("--saida", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados"))
    ap.add_argument("--espera", type=float, default=60)
    a = ap.parse_args()
    outdir = os.path.join(a.saida, f"{time.strftime('%Y%m%d_%H%M%S')}_{a.serial}_etsi")

    cap = Captura()
    time.sleep(0.5)
    adb(a.serial, "cmd connectivity airplane-mode enable")
    time.sleep(4)
    adb(a.serial, "cmd connectivity airplane-mode disable")
    t0 = time.time()
    glob = None
    while time.time() - t0 < a.espera:
        out = adb(a.serial, "ip -o addr show | grep -E 'rmnet|ccmni'")
        g = re.findall(r"inet6 (2001:db8:[0-9a-f:]+)/(\d+)", out)
        v4 = re.search(r"inet (10\.45\.[\d.]+)", out)
        if g and v4:
            glob = g
            break
        time.sleep(1)
    time.sleep(8)                                  # deixa passar RS/RA/DHCPv6 iniciais
    cap.parar()
    cap.salvar(outdir)
    if not glob:
        print("o celular não reativou o PDN a tempo")
        return 2

    out = adb(a.serial, "ip -o -6 addr show | grep -E 'rmnet|ccmni'")
    dev = re.search(r"\d+: (\S+)\s+inet6 " + re.escape(glob[0][0]), out).group(1)
    ll = re.findall(rf"\d+: {re.escape(dev)}\s+inet6 (fe80::[0-9a-f:]+)/64", out)
    ipv4 = v4.group(1)
    iid_rede = iid_do_nas(cap, ipv4)
    pkt_ll = ipaddress.IPv6Address(ll[0]).packed[8:] if ll else None

    gtp = cap.gtp_ipv6()
    ras = [p for t, s, p in gtp if s == "dl" and p.haslayer(ICMPv6ND_RA)]
    rss = [p for t, s, p in gtp if s == "ul" and p.haslayer(ICMPv6ND_RS)]
    dhcp_estado = [p for t, s, p in gtp if s == "ul" and (p.haslayer(DHCP6_Solicit) or p.haslayer(DHCP6_Request))]
    prefixos = []
    m_flag = o_flag = None
    for ra in ras:
        m_flag, o_flag = ra[ICMPv6ND_RA].M, ra[ICMPv6ND_RA].O
        pi = ra.getlayer(ICMPv6NDOptPrefixInfo)
        while pi:
            prefixos.append(ipaddress.IPv6Network(f"{pi.prefix}/{pi.prefixlen}"))
            pi = pi.payload.getlayer(ICMPv6NDOptPrefixInfo) if pi.payload else None

    res = []

    def r(rq, v, det):
        res.append({"requisito": rq, "veredito": v, "detalhe": det})
        print(f"RQ_000_{rq:<5} {v:<12} {det}", flush=True)

    # 7003 / 7024 / 7030: link-local com o IID da rede
    if iid_rede is None:
        for rq in ("7003", "7024", "7030"):
            r(rq, "INCONCLUSIVO", "IID do PDN Address não encontrado no S1AP capturado")
    else:
        iid_txt = ipaddress.IPv6Address(b"\xfe\x80" + b"\0" * 6 + iid_rede).compressed
        ok = pkt_ll == iid_rede
        det = (f"rede enviou IID {iid_rede.hex(':', 2)} (link-local esperado {iid_txt}); "
               f"celular usa {ll[0] if ll else '?'}")
        for rq in ("7003", "7024", "7030"):
            r(rq, "APROVADO" if ok else "REPROVADO", det)
    # 7002: SLAAC — global formado a partir do prefixo anunciado
    pref = prefixos[0] if prefixos else None
    globais = [ipaddress.IPv6Address(x) for x, _ in glob]
    no_pref = [str(x) for x in globais if pref and x in pref]
    r("7002", "APROVADO" if no_pref else ("INCONCLUSIVO" if not ras else "REPROVADO"),
      f"RA {'recebido' if ras else 'não capturado'} (prefixo {pref}, M={m_flag}, O={o_flag}); RS do celular: {len(rss)}; "
      f"endereços globais no prefixo: {', '.join(no_pref) or 'nenhum'}")
    # 7050: IID de 64 bits
    ok64 = all(int(pl) == 64 for _, pl in glob) and (pref is None or pref.prefixlen == 64)
    r("7050", "APROVADO" if ok64 else "REPROVADO",
      f"endereços globais com prefixo /{', /'.join(sorted({pl for _, pl in glob}))} -> IID de {128 - int(glob[0][1])} bits")
    # 7001: não usar SLAAC e DHCPv6 com estado ao mesmo tempo
    r("7001", "APROVADO" if not dhcp_estado else "REPROVADO",
      f"DHCPv6 Solicit/Request do celular: {len(dhcp_estado)} (SLAAC em uso: {'sim' if no_pref else 'não'})")

    with open(os.path.join(outdir, "resultado_etsi.json"), "w") as f:
        json.dump({"serial": a.serial, "ipv4": ipv4, "globais": glob, "link_local": ll,
                   "iid_rede": iid_rede.hex() if iid_rede else None, "resultados": res}, f, indent=1)
    print(f"evidências: {outdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
