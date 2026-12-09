"""VAL-U-01: pacotes dos testes V6LC conferidos byte a byte (sem rede)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scapy.all import raw  # noqa: E402
from scapy.layers.inet6 import IPv6  # noqa: E402

import v6lc  # noqa: E402


class FakeBancada:
    tn1, nut = "2001:db8:cafe::1", "2001:db8:cafe:1::2"
    enviados = []

    def base(self, **kw):
        return IPv6(src=self.tn1, dst=self.nut, **kw)

    def enviar(self, p, intervalo=0):
        self.enviados += p if isinstance(p, list) else [p]


def test_1_2_1_ponteiro_0x28_e_nh_zero():
    b = FakeBancada()
    p = (b.base(nh=0) / v6lc.IPv6ExtHdrHopByHop(nh=0, len=0, options=[v6lc.PadN(optlen=4, optdata=b"\0" * 4)])
         / v6lc.IPv6ExtHdrHopByHop(nh=58, len=0, options=[v6lc.PadN(optlen=4, optdata=b"\0" * 4)])
         / v6lc.ICMPv6EchoRequest(id=1))
    r = raw(p)
    assert r[6] == 0          # NH do IPv6 = HbH
    assert r[0x28] == 0       # campo apontado pelo ponteiro esperado: NH do 1o HbH = 0
    assert r[0x29] == 0       # Hdr Ext Len 0 (8 octetos)
    assert r[48] == 58        # 2o HbH aponta para ICMPv6


def test_1_3_3_payload_21_e_ponteiro_0x04():
    b = FakeBancada()
    icmp = v6lc._echo_bytes(b, 0x1303, data=b"12345")
    p = b.base(plen=21, nh=44) / v6lc.IPv6ExtHdrFragment(nh=58, offset=0, m=1, id=1) / v6lc.Raw(icmp)
    r = raw(p)
    assert int.from_bytes(r[4:6], "big") == 21 == len(r) - 40     # ponteiro 0x04 = Payload Length
    assert r[6] == 44 and r[41] == 0 and (r[43] & 1) == 1         # Fragment, offset 0, M=1


def test_1_3_1_fragmentos_88_octetos():
    b = FakeBancada()
    fr = v6lc._fragmentos_1_3_1(b, 0x1301, 0xabc)
    tam = [len(raw(f)) - 48 for f in fr]
    assert tam == [32, 32, 24]
    offs = [(raw(f)[42] << 8 | raw(f)[43]) for f in fr]
    assert [o >> 3 for o in offs] == [0, 4, 8] and [o & 1 for o in offs] == [1, 1, 0]


def test_1_1_6_nh59_carrega_echo():
    b = FakeBancada()
    p = b.base(nh=59) / v6lc.Raw(v6lc._echo_bytes(b, 7, data=b"x"))
    r = raw(p)
    assert r[6] == 59 and r[40] == 128     # depois do cabeçalho vem um Echo Request (tipo 128)


def test_1_1_5_payload_length_coerente():
    b = FakeBancada()
    for plen in (51, 50):
        p = b.base(plen=plen) / v6lc.ICMPv6EchoRequest(id=1, data=b"x" * (plen - 8))
        r = raw(p)
        assert int.from_bytes(r[4:6], "big") == plen == len(r) - 40


def test_ponteiros_parte2():
    b = FakeBancada()
    E = lambda: v6lc.ICMPv6EchoRequest(id=1, data=b"\1\2\3\4\5")
    padn = [v6lc.PadN(optlen=4, optdata=b"\0" * 4)]
    # 1.2.3 B: o offset do Fragment vira a opção 135 em 0x32
    p = (b.base(nh=60) / v6lc.IPv6ExtHdrDestOpt(nh=60, len=0, options=padn)
         / v6lc.IPv6ExtHdrFragment(nh=58, res1=0, offset=0x10E0, res2=2, m=0, id=1) / E())
    r = raw(p)
    assert r[0x30] == 58 and r[0x31] == 0 and r[0x32] == 135 and r[0x33] == 4
    # 1.2.4 A: PL 37, opção 135 em 0x32;  D: opção 135 em 0x3A
    pa = (b.base(nh=0, plen=37) / v6lc.IPv6ExtHdrHopByHop(nh=60, len=0, options=padn)
          / v6lc.IPv6ExtHdrDestOpt(nh=44, len=0, options=[v6lc._opt(135, 4)])
          / v6lc.IPv6ExtHdrFragment(nh=58, offset=0, m=1, id=1) / E())
    ra = raw(pa)
    assert len(ra) - 40 == 37 and ra[0x32] == 135 and ra[0x28] == 60 and ra[0x30] == 44
    pd = (b.base(nh=0, plen=37) / v6lc.IPv6ExtHdrHopByHop(nh=44, len=0, options=padn)
          / v6lc.IPv6ExtHdrFragment(nh=60, offset=0, m=0, id=1)
          / v6lc.IPv6ExtHdrDestOpt(nh=58, len=0, options=[v6lc._opt(135, 4)]) / E())
    rd = raw(pd)
    assert rd[0x3A] == 135 and rd[0x30] == 60 and (rd[0x33] & 1) == 0
    # 1.2.5 B: 2a opção (135) em 0x30, cabeçalho de 32 octetos
    p5 = (b.base(nh=60) / v6lc.IPv6ExtHdrDestOpt(nh=58, len=3, options=[v6lc._opt(17, 4), v6lc._opt(135, 6),
                                                                        v6lc._opt(199, 6), v6lc._opt(71, 6)]) / E())
    r5 = raw(p5)
    assert r5[0x29] == 3 and r5[0x2A] == 17 and r5[0x30] == 135 and r5[40 + 32] == 128
    # 1.2.8 E/F: opção em 0x2A
    for t in (135, 199):
        r8 = raw(b.base(nh=60) / v6lc.IPv6ExtHdrDestOpt(nh=58, len=0, options=[v6lc._opt(t, 4)]) / E())
        assert r8[0x2A] == t
    # 1.2.8 A: 6 Pad1 completam 8 octetos
    rA = raw(b.base(nh=60) / v6lc.IPv6ExtHdrDestOpt(nh=58, len=0, options=[v6lc.Pad1()] * 6) / E())
    assert rA[0x2A:0x30] == b"\0" * 6 and rA[48] == 128


def test_gtp_inner():
    from bancada6 import _gtp_inner
    inner = bytes([0x60]) + b"\0" * 39
    g = _gtp_inner(bytes([0x30, 0xFF, 0, 40, 0, 0, 0, 4]) + inner)
    assert g == (4, inner)
    # com cabeçalho de extensão válido (E=1, 1 extensão de 4 octetos, próximo=0)
    ext = bytes([0x34, 0xFF, 0, 48, 0, 0, 0, 7, 0, 0, 0, 0x85, 1, 0x10, 0x00, 0x00]) + inner
    assert _gtp_inner(ext) == (7, inner)
    # extensão com comprimento 0 (malformada): não pode travar
    bad = bytes([0x34, 0xFF, 0, 48, 0, 0, 0, 7, 0, 0, 0, 0x85, 0, 0, 0, 0]) + inner
    assert _gtp_inner(bad) is None


def test_iid_do_nas():
    """O IE PDN Address (IPv4v6) é achado pelo IPv4 do celular: 0x0D 0x03 <IID> <IPv4>."""
    import socket
    import etsi

    class C:
        lo = []
    iid = bytes.fromhex("0000000000000006")
    sctp = bytes([0x45]) + b"\0" * 8 + bytes([132]) + b"\0" * 30 + b"\x0d\x03" + iid + socket.inet_aton("10.45.0.4") + b"\x00"
    C.lo = [(0.0, sctp)]
    assert etsi.iid_do_nas(C, "10.45.0.4") == iid
    assert etsi.iid_do_nas(C, "10.45.0.9") is None
