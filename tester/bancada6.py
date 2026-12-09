"""Base do testador IPv6 do terminal móvel (Ato 7971, item 3.4 / IPv6 Ready).

O PC faz o papel de TN1 (nó remoto, fora do enlace do celular). Os pacotes de teste são escritos
CRUS na ogstun por um socket AF_PACKET: não passam pela pilha IPv6 do PC (nada de fragmentação,
validação ou correção de cabeçalho). O UPF do Open5GS os encapsula em GTP-U até o celular. As
respostas do celular voltam pelo mesmo caminho e são lidas no mesmo socket (só as de entrada).

Precisa de CAP_NET_RAW no interpretador:  sudo setcap cap_net_raw=ep .venv/bin/python3.12
"""
import os
import re
import socket
import subprocess
import threading
import time
from dataclasses import dataclass, field

from scapy.all import IPv6, raw, wrpcap  # noqa: F401
from scapy.layers.inet6 import ICMPv6EchoReply, ICMPv6EchoRequest

ETH_P_IPV6 = 0x86DD
PACKET_OUTGOING = 4
LINKTYPE_RAW = 101


@dataclass
class Resultado:
    teste: str
    parte: str
    veredito: str            # APROVADO | REPROVADO | INCONCLUSIVO
    detalhe: str = ""
    evidencia: list = field(default_factory=list)   # resumos dos pacotes relevantes

    def linha(self):
        return f"{self.teste:<11} {self.parte:<3} {self.veredito:<12} {self.detalhe}"


GTPU_PORT = 2152


def _gtp_inner(udp_payload):
    """Devolve (teid, pacote interno) de um G-PDU GTPv1-U, ou None."""
    if len(udp_payload) < 8 or (udp_payload[0] >> 5) != 1 or udp_payload[1] != 0xFF:
        return None
    teid = int.from_bytes(udp_payload[4:8], "big")
    off = 8
    if udp_payload[0] & 0x07:                       # E, S ou PN: +4 octetos (seq, N-PDU, next ext)
        off = 12
        nxt = udp_payload[11]
        while nxt and off < len(udp_payload):       # cabeçalhos de extensão encadeados
            ln = udp_payload[off] * 4
            if ln == 0 or off + ln > len(udp_payload):
                return None                         # malformado (evita laço infinito)
            nxt = udp_payload[off + ln - 1]
            off += ln
    return teid, udp_payload[off:]


class Bancada:
    def __init__(self, serial=None, iface="ogstun", tn1="2001:db8:cafe::1", pcap_dir=None):
        self.iface, self.tn1, self.serial = iface, tn1, serial
        self.nut = None          # endereço global do celular (alvo)
        self.prefixo = None      # /64 do PDN do celular (aceita respostas de qualquer IID dele)
        self.pcap_dir = pcap_dir
        self._pcap = []          # (t, bytes, direção)
        self._rx = []            # (t, IPv6) só entrada, vindos do /64 do celular
        self._lock = threading.Lock()
        self._run = True
        self.sock = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(ETH_P_IPV6))
        self.sock.bind((iface, ETH_P_IPV6))
        self.sock.settimeout(0.2)
        self._th = threading.Thread(target=self._leitor, daemon=True)
        self._th.start()
        # modo B (GTP-U direto ao eNodeB)
        self.enb = ("127.0.1.1", GTPU_PORT)
        self.teid_dl = None          # túnel de descida do celular no eNodeB
        self.nut_ll = None           # link-local do celular
        self.tn1_ll = None           # link-local usado pelo TN1 no modo B (= o do roteador do PDN)
        self._udp = None
        self._lo = None
        self._th_lo = None

    # ------------------------------------------------------------- descoberta do celular
    def descobrir_nut(self):
        cmd = ["adb"] + (["-s", self.serial] if self.serial else []) + [
            "shell", "ip -o -6 addr show | grep -E 'rmnet|ccmni' | grep global"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
        addrs = re.findall(r"inet6 ([0-9a-f:]+)/64", out)
        if not addrs:
            raise RuntimeError("celular sem endereço IPv6 global (está registrado na célula?)")
        # prefere o endereço estável (sem 'temporary'), se houver
        estaveis = [a for a, l in zip(addrs, out.splitlines()) if "temporary" not in l]
        self.nut = (estaveis or addrs)[0]
        p = socket.inet_pton(socket.AF_INET6, self.nut)[:8]
        self.prefixo = p
        return self.nut

    # ------------------------------------------------------------- modo B: GTP-U direto ao eNodeB
    def preparar_modo_b(self, timeout=5.0):
        """Descobre o TEID de descida do celular (capturando o GTP-U na lo enquanto um Echo passa pelo UPF),
        o link-local do celular e o do roteador do PDN (usado como origem do TN1 no enlace)."""
        cmd = ["adb"] + (["-s", self.serial] if self.serial else []) + ["shell",
               "ip -o -6 addr show scope link | grep -E 'rmnet|ccmni'; ip -6 route show table all | grep -E '^default.*(rmnet|ccmni)'"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
        lls = re.findall(r"(\S+)\s+inet6 (fe80::[0-9a-f:]+)/64", out)
        # link-local da mesma interface que tem o endereço global
        cmd2 = ["adb"] + (["-s", self.serial] if self.serial else []) + ["shell", f"ip -o -6 addr | grep {self.nut}"]
        dev = (subprocess.run(cmd2, capture_output=True, text=True, timeout=10).stdout.split() + ["", ""])[1]
        self.nut_ll = next((a for d, a in lls if d == dev), lls[0][1] if lls else None)
        r = re.search(r"default via (fe80::[0-9a-f:]+) dev " + re.escape(dev), out) if dev else None
        self.tn1_ll = r.group(1) if r else "fe80::1"
        if not self.nut_ll:
            raise RuntimeError("não achei o link-local do celular")
        self._lo = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0003))   # ETH_P_ALL
        self._lo.bind(("lo", 0))      # protocolo 0 = herda o do socket (o do bind é em ordem de rede)
        self._lo.settimeout(0.2)
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._th_lo = threading.Thread(target=self._leitor_lo, daemon=True)
        self._th_lo.start()
        fim = time.time() + timeout
        while self.teid_dl is None and time.time() < fim:
            self.enviar(self.base() / ICMPv6EchoRequest(id=0x7c7c, seq=1, data=b"descobre-teid"))
            time.sleep(0.5)
        if self.teid_dl is None:
            raise RuntimeError("não capturei o GTP-U de descida na lo (UPF/SGW-U ↔ eNodeB)")
        return self.teid_dl

    def _leitor_lo(self):
        while self._run:
            try:
                data, addr = self._lo.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            if len(data) < 28 or (data[0] >> 4) != 4 or data[9] != 17 or addr[2] == PACKET_OUTGOING:  # IPv4/UDP, 1 cópia
                continue
            try:
                self._trata_lo(data)
            except Exception:  # noqa: BLE001  (a thread não pode morrer)
                continue

    def _trata_lo(self, data):
        if True:
            ihl = (data[0] & 0x0F) * 4
            dport = int.from_bytes(data[ihl + 2:ihl + 4], "big")
            if dport != GTPU_PORT:
                return
            dst = socket.inet_ntoa(data[16:20])
            g = _gtp_inner(data[ihl + 8:])
            if not g or not g[1] or (g[1][0] >> 4) != 6:
                return
            teid, inner = g
            try:
                p = IPv6(inner)
            except Exception:  # noqa: BLE001
                return
            t = time.time()
            if dst == self.enb[0] and self.teid_dl is None and p.dst == self.nut:
                self.teid_dl = teid                        # descida: SGW-U -> eNodeB
            elif dst != self.enb[0] and self.tn1_ll and p.dst == self.tn1_ll and \
                    (p.src == self.nut_ll or self.do_nut(p.src)):
                with self._lock:                           # subida para o link-local do TN1 (só existe no modo B)
                    self._rx.append((t, p))
                    self._pcap.append((t, inner))

    def enviar_gtp(self, pkts, intervalo=0.0):
        """Injeta pacotes IPv6 crus no túnel de descida do celular (direto no eNodeB)."""
        if not isinstance(pkts, (list, tuple)):
            pkts = [pkts]
        for p in pkts:
            payload = raw(p)
            hdr = bytes([0x30, 0xFF]) + len(payload).to_bytes(2, "big") + self.teid_dl.to_bytes(4, "big")
            self._udp.sendto(hdr + payload, self.enb)
            with self._lock:
                self._pcap.append((time.time(), payload))
            if intervalo:
                time.sleep(intervalo)

    def base_ll(self, **kw):
        """Cabeçalho para o enlace: TN1 link-local -> celular link-local (modo B)."""
        return IPv6(src=self.tn1_ll, dst=self.nut_ll, **kw)

    def do_nut(self, src):
        try:
            return socket.inet_pton(socket.AF_INET6, src)[:8] == self.prefixo
        except OSError:
            return False

    # ------------------------------------------------------------- E/S
    def _leitor(self):
        while self._run:
            try:
                data, addr = self.sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            t = time.time()
            saida = addr[2] == PACKET_OUTGOING
            with self._lock:
                self._pcap.append((t, data))
            if saida or self.prefixo is None:
                continue
            try:
                p = IPv6(data)
            except Exception:  # noqa: BLE001
                continue
            # só o que o celular manda AO TN1: o tráfego de fundo dos apps (QUIC/TCP para a internet)
            # também sai do /64 do celular e não pode contar como "resposta"
            if self.do_nut(p.src) and p.dst == self.tn1:
                with self._lock:
                    self._rx.append((t, p))

    def enviar(self, pkts, intervalo=0.0):
        if not isinstance(pkts, (list, tuple)):
            pkts = [pkts]
        for p in pkts:
            self.sock.send(raw(p))
            if intervalo:
                time.sleep(intervalo)

    def limpar(self):
        with self._lock:
            self._rx.clear()

    def recebidos(self, desde=0.0):
        with self._lock:
            return [p for t, p in self._rx if t >= desde]

    def esperar(self, cond, timeout=3.0, desde=None):
        """Espera um pacote do celular que satisfaça cond(p); devolve o pacote ou None."""
        desde = time.time() if desde is None else desde
        fim = time.time() + timeout
        while time.time() < fim:
            for p in self.recebidos(desde):
                if cond(p):
                    return p
            time.sleep(0.05)
        return None

    def silencio(self, janela=5.0, desde=None, ignorar=None):
        """Lista o que o celular mandou na janela (excluindo o que 'ignorar' aceitar)."""
        desde = time.time() if desde is None else desde
        time.sleep(max(0.0, desde + janela - time.time()))
        r = self.recebidos(desde)
        return [p for p in r if not (ignorar and ignorar(p))]

    # ------------------------------------------------------------- utilidades de teste
    def base(self, **kw):
        return IPv6(src=self.tn1, dst=self.nut, **kw)

    def echo_ok(self, ident=0x7a7a, seq=1, timeout=3.0):
        """Common Test Setup 1.1 (parte aplicável ao celular): o RA já veio do P-GW; confere que o
        celular responde a um Echo Request do TN1."""
        t0 = time.time()
        self.enviar(self.base() / ICMPv6EchoRequest(id=ident, seq=seq, data=b"setup1.1"))
        return self.esperar(lambda p: p.haslayer(ICMPv6EchoReply) and p[ICMPv6EchoReply].id == ident,
                            timeout, t0)

    def salvar_pcap(self, nome):
        if not self.pcap_dir:
            return None
        os.makedirs(self.pcap_dir, exist_ok=True)
        path = os.path.join(self.pcap_dir, nome)
        from scapy.utils import RawPcapWriter
        with self._lock:
            pk = list(self._pcap)
            self._pcap.clear()
        if pk:
            w = RawPcapWriter(path, linktype=LINKTYPE_RAW)
            w.write_header(None)
            for t, d in pk:
                w.write_packet(d, sec=int(t), usec=int((t % 1) * 1e6))
            w.close()
        return path

    def fechar(self):
        self._run = False
        self._th.join(timeout=1)
        if self._th_lo:
            self._th_lo.join(timeout=1)
            self._lo.close()
            self._udp.close()
        self.sock.close()


def resumo(p):
    """Uma linha legível de um pacote do celular (evidência)."""
    s = p.summary()
    from scapy.layers.inet6 import ICMPv6ParamProblem, ICMPv6TimeExceeded
    if p.haslayer(ICMPv6ParamProblem):
        pp = p[ICMPv6ParamProblem]
        s = f"ParamProblem code={pp.code} ptr=0x{pp.ptr:02x} de {p.src}"
    elif p.haslayer(ICMPv6TimeExceeded):
        s = f"TimeExceeded code={p[ICMPv6TimeExceeded].code} de {p.src}"
    elif p.haslayer(ICMPv6EchoReply):
        e = p[ICMPv6EchoReply]
        s = f"EchoReply id=0x{e.id:04x} seq={e.seq} tc={p.tc} fl=0x{p.fl:x} de {p.src}"
    return s
