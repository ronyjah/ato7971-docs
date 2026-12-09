"""Testes IPv6 Ready Core Protocols 5.1.2 exigidos pelo Ato 7971 (item 3.4), adaptados ao terminal
móvel (NUT = host atrás do PDN; TN1 = PC na ogstun). Texto da norma em spec/V6LC_*.txt.

Cada função recebe a Bancada e devolve uma lista de Resultado (uma por parte).
Os Echo Request de cada teste usam um identificador próprio, para não confundir respostas.
"""
import time

from scapy.all import Raw, raw
from scapy.layers.inet6 import (HBHOptUnknown, ICMPv6EchoReply, ICMPv6EchoRequest, ICMPv6ParamProblem,
                                ICMPv6TimeExceeded, IPv6, IPv6ExtHdrDestOpt, IPv6ExtHdrFragment,
                                IPv6ExtHdrHopByHop, Pad1, PadN)

from bancada6 import Resultado, resumo

ESPERA = 3.0      # janela para respostas esperadas (4G)
SILENCIO = 5.0    # janela de "não deve responder"
INTERVALO = 1.2   # entre partes: o Linux limita ICMPv6 de erro a 1/s por destino


def _reply(ident):
    return lambda p: p.haslayer(ICMPv6EchoReply) and p[ICMPv6EchoReply].id == ident


def _pp(code=None, ptr=None):
    def f(p):
        if not p.haslayer(ICMPv6ParamProblem):
            return False
        pp = p[ICMPv6ParamProblem]
        return (code is None or pp.code == code) and (ptr is None or pp.ptr == ptr)
    return f


def _qualquer_pp(p):
    return p.haslayer(ICMPv6ParamProblem)


def _echo_bytes(b, ident, seq=1, data=b""):
    """Bytes de um Echo Request com checksum correto para TN1->NUT (para pôr atrás de NH=59 etc.)."""
    return raw(IPv6(src=b.tn1, dst=b.nut) / ICMPv6EchoRequest(id=ident, seq=seq, data=data))[40:]


def _pausa():
    time.sleep(INTERVALO)


# --------------------------------------------------------------------------------------- 1.1.x

def t_1_1_2(b):
    ident = 0x1102
    t0 = time.time()
    b.enviar(b.base(tc=32) / ICMPv6EchoRequest(id=ident, seq=1, data=b"V6LC.1.1.2"))
    r = b.esperar(_reply(ident), ESPERA, t0)
    _pausa()
    if not r:
        return [Resultado("V6LC.1.1.2", "-", "REPROVADO", "sem Echo Reply ao Echo com Traffic Class 32")]
    return [Resultado("V6LC.1.1.2", "-", "APROVADO",
                      f"Echo Reply com TC={r.tc} ({'zero' if r.tc == 0 else 'não zero: aceito se o terminal usa TC'})",
                      [resumo(r)])]


def t_1_1_4(b):
    ident = 0x1104
    t0 = time.time()
    b.enviar(b.base(fl=0x34567) / ICMPv6EchoRequest(id=ident, seq=1, data=b"V6LC.1.1.4"))
    r = b.esperar(_reply(ident), ESPERA, t0)
    _pausa()
    if not r:
        return [Resultado("V6LC.1.1.4", "A", "REPROVADO", "sem Echo Reply ao Echo com Flow Label 0x34567")]
    return [Resultado("V6LC.1.1.4", "A", "APROVADO",
                      f"Echo Reply com FL=0x{r.fl:x} ({'zero' if r.fl == 0 else 'não zero: aceito se o terminal usa FL'})",
                      [resumo(r)])]


def t_1_1_5(b):
    res = []
    for parte, plen in (("A", 51), ("C", 50)):
        ident = 0x1105 + (0 if parte == "A" else 0x10)
        data = b"x" * (plen - 8)
        t0 = time.time()
        b.enviar(b.base(plen=plen) / ICMPv6EchoRequest(id=ident, seq=1, data=data))
        r = b.esperar(_reply(ident), ESPERA, t0)
        res.append(Resultado("V6LC.1.1.5", parte, "APROVADO" if r else "REPROVADO",
                             f"Payload Length {plen}: " + ("Echo Reply" if r else "sem Echo Reply"),
                             [resumo(r)] if r else []))
        _pausa()
    return res


def t_1_1_6(b):
    ident = 0x1106
    t0 = time.time()
    b.enviar(b.base(nh=59) / Raw(_echo_bytes(b, ident, data=b"V6LC.1.1.6")))
    resp = b.silencio(SILENCIO, t0)
    if resp:
        return [Resultado("V6LC.1.1.6", "A", "REPROVADO", f"{len(resp)} pacote(s) em resposta a NH=59",
                          [resumo(p) for p in resp[:3]])]
    return [Resultado("V6LC.1.1.6", "A", "APROVADO", f"nenhum pacote em {SILENCIO:.0f} s")]


# --------------------------------------------------------------------------------------- 1.2.x

def t_1_2_1(b):
    ident = 0x1201
    pkt = (b.base(nh=0)
           / IPv6ExtHdrHopByHop(nh=0, len=0, options=[PadN(optlen=4, optdata=b"\x00" * 4)])
           / IPv6ExtHdrHopByHop(nh=58, len=0, options=[PadN(optlen=4, optdata=b"\x00" * 4)])
           / ICMPv6EchoRequest(id=ident, seq=1, data=b"V6LC.1.2.1"))
    t0 = time.time()
    b.enviar(pkt)
    resp = b.silencio(ESPERA, t0)
    pp = [p for p in resp if _pp(1, 0x28)(p)]
    rep = [p for p in resp if _reply(ident)(p)]
    outros_pp = [p for p in resp if _qualquer_pp(p) and p not in pp]
    _pausa()
    ev = [resumo(p) for p in resp[:4]]
    if rep:
        return [Resultado("V6LC.1.2.1", "-", "REPROVADO", "respondeu Echo Reply (devia descartar)", ev)]
    if pp:
        return [Resultado("V6LC.1.2.1", "-", "APROVADO", "Parameter Problem código 1, ponteiro 0x28; sem Echo Reply", ev)]
    if outros_pp:
        return [Resultado("V6LC.1.2.1", "-", "REPROVADO", "Parameter Problem com código/ponteiro errado", ev)]
    # a norma usa "should": sem PP e sem Reply não é falha grave, mas não comprova
    return [Resultado("V6LC.1.2.1", "-", "INCONCLUSIVO", "descartou (sem Reply), mas não enviou Parameter Problem", ev)]


def t_1_2_2(b):
    ident = 0x1202
    pkt = (b.base(nh=60)
           / IPv6ExtHdrDestOpt(nh=59, len=0, options=[PadN(optlen=4, optdata=b"\x00" * 4)])
           / Raw(_echo_bytes(b, ident, data=b"V6LC.1.2.2")))
    t0 = time.time()
    b.enviar(pkt)
    resp = b.silencio(SILENCIO, t0)
    if resp:
        return [Resultado("V6LC.1.2.2", "A", "REPROVADO", f"{len(resp)} pacote(s) em resposta",
                          [resumo(p) for p in resp[:3]])]
    return [Resultado("V6LC.1.2.2", "A", "APROVADO", f"nenhum pacote em {SILENCIO:.0f} s")]


# --------------------------------------------------------------------------------------- 1.3.x

def _fragmentos_1_3_1(b, ident, frag_id):
    icmp = _echo_bytes(b, ident, data=bytes(range(80)))       # 8 + 80 = 88 octetos
    assert len(icmp) == 88
    f = []
    for off, ini, fim, m in ((0, 0, 32, 1), (4, 32, 64, 1), (8, 64, 88, 0)):
        f.append(b.base(nh=44) / IPv6ExtHdrFragment(nh=58, offset=off, m=m, id=frag_id) / Raw(icmp[ini:fim]))
    return f


def t_1_3_1(b):
    res = []
    for parte, ordem in (("A", (0, 1, 2)), ("B", (2, 1, 0))):
        ident = 0x1301 + (0 if parte == "A" else 0x10)
        if not b.echo_ok(ident=0x7a00 + ord(parte)):      # Common Setup 1.1 em cada parte
            res.append(Resultado("V6LC.1.3.1", parte, "INCONCLUSIVO", "Common Setup 1.1: sem Echo Reply"))
            continue
        fr = _fragmentos_1_3_1(b, ident, frag_id=0x13010000 + ord(parte))
        t0 = time.time()
        b.enviar([fr[i] for i in ordem], intervalo=0.01)
        r = b.esperar(_reply(ident), ESPERA, t0)
        res.append(Resultado("V6LC.1.3.1", parte, "APROVADO" if r else "REPROVADO",
                             f"fragmentos em ordem {'direta' if parte == 'A' else 'inversa'}: "
                             + ("Echo Reply ao Echo remontado" if r else "sem Echo Reply"),
                             [resumo(r)] if r else []))
        _pausa()
    return res


def t_1_3_3(b):
    ident = 0x1303
    icmp = _echo_bytes(b, ident, data=b"\x01\x02\x03\x04\x05")      # 8 + 5 = 13 octetos
    pkt = b.base(plen=21, nh=44) / IPv6ExtHdrFragment(nh=58, offset=0, m=1, id=0x1303) / Raw(icmp)
    assert len(raw(pkt)) == 40 + 21
    t0 = time.time()
    b.enviar(pkt)
    resp = b.silencio(ESPERA, t0)
    pp = [p for p in resp if _pp(0, 0x04)(p)]
    rep = [p for p in resp if _reply(ident)(p)]
    _pausa()
    ev = [resumo(p) for p in resp[:4]]
    if rep:
        return [Resultado("V6LC.1.3.3", "-", "REPROVADO", "respondeu Echo Reply (fragmento devia ser descartado)", ev)]
    if pp:
        return [Resultado("V6LC.1.3.3", "-", "APROVADO", "Parameter Problem código 0, ponteiro 0x04; sem Echo Reply", ev)]
    if any(_qualquer_pp(p) for p in resp):
        return [Resultado("V6LC.1.3.3", "-", "REPROVADO", "Parameter Problem com código/ponteiro errado", ev)]
    return [Resultado("V6LC.1.3.3", "-", "INCONCLUSIVO", "descartou (sem Reply), mas não enviou Parameter Problem", ev)]


# --------------------------------------------------------------------------------------- parte 2

def _opt(t, n):
    return HBHOptUnknown(otype=t, optlen=n, optdata=b"\x00" * n)


def _avaliar_pp(b, nome, parte, resp, ident, code, ptrs, must=True, origem=True, origem_esperada=None):
    """Veredito padrão: PP(code, ptr em ptrs) do endereço alvo e nenhum Echo Reply."""
    ev = [resumo(p) for p in resp[:4]]
    if any(_reply(ident)(p) for p in resp):
        return Resultado(nome, parte, "REPROVADO", "respondeu Echo Reply (devia descartar)", ev)
    ok = [p for p in resp if p.haslayer(ICMPv6ParamProblem) and p[ICMPv6ParamProblem].code == code
          and p[ICMPv6ParamProblem].ptr in ptrs]
    if ok:
        p = ok[0]
        esperada = origem_esperada or b.nut
        if origem and p.src != esperada:
            return Resultado(nome, parte, "REPROVADO", f"PP correto mas origem {p.src} != destino do Echo {esperada}", ev)
        if len(p) > 1280:
            return Resultado(nome, parte, "REPROVADO", f"mensagem de erro com {len(p)} octetos (> MTU mínimo)", ev)
        return Resultado(nome, parte, "APROVADO",
                         f"Parameter Problem código {code}, ponteiro 0x{p[ICMPv6ParamProblem].ptr:02x}; sem Echo Reply", ev)
    if any(_qualquer_pp(p) for p in resp):
        return Resultado(nome, parte, "REPROVADO", "Parameter Problem com código/ponteiro errado", ev)
    return Resultado(nome, parte, "REPROVADO" if must else "INCONCLUSIVO",
                     "descartou (sem Reply), mas não enviou Parameter Problem", ev)


def t_1_2_3(b):
    res = []
    # Parte A: NH desconhecido 144..252 no DestOpt, cada um seguido de um Echo válido
    falhas_pp, falhas_echo, n = [], [], 0
    for nh in range(144, 253):
        t0 = time.time()
        b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=nh, len=0, options=[PadN(optlen=4, optdata=b"\x00" * 4)]))
        if not b.esperar(_pp(1, 0x28), ESPERA, t0):
            falhas_pp.append(nh)
        ident = 0x2300 + nh
        t1 = time.time()
        b.enviar(b.base() / ICMPv6EchoRequest(id=ident, seq=nh, data=b"V6LC.1.2.3"))
        if not b.esperar(_reply(ident), ESPERA, t1):
            falhas_echo.append(nh)
        n += 1
        _pausa()
    det = f"{n} valores (144-252): PP(1,0x28) em {n - len(falhas_pp)}, Echo Reply em {n - len(falhas_echo)}"
    if falhas_pp:
        det += f"; sem PP para {falhas_pp[:8]}{'...' if len(falhas_pp) > 8 else ''}"
    v = "APROVADO" if not falhas_pp and not falhas_echo else ("REPROVADO" if falhas_echo else "INCONCLUSIVO")
    res.append(Resultado("V6LC.1.2.3", "A", v, det))
    # Parte B: DestOpt com NH=60 seguido de um Fragment cujo offset vira a opção 135
    ident = 0x2399
    pkt = (b.base(nh=60)
           / IPv6ExtHdrDestOpt(nh=60, len=0, options=[PadN(optlen=4, optdata=b"\x00" * 4)])
           / IPv6ExtHdrFragment(nh=58, res1=0, offset=0x10E0, res2=2, m=0, id=0x12345678)
           / ICMPv6EchoRequest(id=ident, seq=1, data=b"V6LC.1.2.3B"))
    t0 = time.time()
    b.enviar(pkt)
    res.append(_avaliar_pp(b, "V6LC.1.2.3", "B", b.silencio(ESPERA, t0), ident, 2, (0x32,), must=False))
    _pausa()
    return res


def t_1_2_4(b):
    res = []
    eco = lambda ident: ICMPv6EchoRequest(id=ident, seq=1, data=b"\x01\x02\x03\x04\x05")
    padn = [PadN(optlen=4, optdata=b"\x00" * 4)]
    casos = {
        # parte: (pacote, code, ptrs aceitos, must)
        "A": (lambda i: b.base(nh=0, plen=37) / IPv6ExtHdrHopByHop(nh=60, len=0, options=padn)
              / IPv6ExtHdrDestOpt(nh=44, len=0, options=[_opt(135, 4)])
              / IPv6ExtHdrFragment(nh=58, offset=0, m=1, id=0x1240A) / eco(i), 2, (0x32,), True),
        "B": (lambda i: b.base(nh=0, plen=37) / IPv6ExtHdrHopByHop(nh=60, len=0, options=padn)
              / IPv6ExtHdrDestOpt(nh=44, len=0, options=[_opt(17, 4)])
              / IPv6ExtHdrFragment(nh=58, offset=0, m=1, id=0x1240B) / eco(i), 0, (0x04,), False),
        "C": (lambda i: b.base(nh=0, plen=37) / IPv6ExtHdrHopByHop(nh=44, len=0, options=padn)
              / IPv6ExtHdrFragment(nh=60, offset=0, m=1, id=0x1240C)
              / IPv6ExtHdrDestOpt(nh=58, len=0, options=[_opt(135, 4)]) / eco(i), 0, (0x04,), False),
        # D: com o Fragment citado no erro o ponteiro é 0x3A; sem ele, 0x32 (a norma aceita os dois)
        "D": (lambda i: b.base(nh=0, plen=37) / IPv6ExtHdrHopByHop(nh=44, len=0, options=padn)
              / IPv6ExtHdrFragment(nh=60, offset=0, m=0, id=0x1240D)
              / IPv6ExtHdrDestOpt(nh=58, len=0, options=[_opt(135, 4)]) / eco(i), 2, (0x3A, 0x32), True),
    }
    for parte, (mk, code, ptrs, must) in casos.items():
        ident = 0x2400 + ord(parte)
        t0 = time.time()
        b.enviar(mk(ident))
        res.append(_avaliar_pp(b, "V6LC.1.2.4", parte, b.silencio(ESPERA, t0), ident, code, ptrs, must=must))
        _pausa()
    return res


def t_1_2_5(b):
    res = []
    eco = lambda i: ICMPv6EchoRequest(id=i, seq=1, data=b"V6LC.1.2.5")
    # A: 17,71,135,199 -> 71 (01b) descarta em silêncio
    ident = 0x2501
    t0 = time.time()
    b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=3, options=[_opt(17, 4), _opt(71, 6), _opt(135, 6),
                                                                      _opt(199, 6)]) / eco(ident))
    resp = b.silencio(SILENCIO, t0)
    res.append(Resultado("V6LC.1.2.5", "A", "REPROVADO" if resp else "APROVADO",
                         f"{len(resp)} pacote(s) em resposta" if resp else f"descartou em silêncio ({SILENCIO:.0f} s)",
                         [resumo(p) for p in resp[:3]]))
    _pausa()
    # B: 17,135,199,71 -> PP(2, 0x30)
    ident = 0x2502
    t0 = time.time()
    b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=3, options=[_opt(17, 4), _opt(135, 6), _opt(199, 6),
                                                                      _opt(71, 6)]) / eco(ident))
    res.append(_avaliar_pp(b, "V6LC.1.2.5", "B", b.silencio(ESPERA, t0), ident, 2, (0x30,), must=True))
    _pausa()
    # C: destino link-local. O UPF não encaminha link-local, então o pacote entra direto no túnel de
    # descida do celular no eNodeB (modo B), com o TN1 no papel de nó do enlace (link-local do roteador).
    try:
        if b.teid_dl is None:
            b.preparar_modo_b()
    except Exception as e:  # noqa: BLE001
        res.append(Resultado("V6LC.1.2.5", "C", "INCONCLUSIVO", f"modo B indisponível: {e}"))
        return res
    ident = 0x2503
    t0 = time.time()
    b.enviar_gtp(b.base_ll(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=3, options=[_opt(17, 4), _opt(199, 6), _opt(71, 6),
                                                                           _opt(135, 6)]) / eco(ident))
    r = _avaliar_pp(b, "V6LC.1.2.5", "C", b.silencio(ESPERA, t0), ident, 2, (0x30,), must=True,
                    origem_esperada=b.nut_ll)
    r.detalhe += f" (modo B: {b.tn1_ll} -> {b.nut_ll})"
    res.append(r)
    _pausa()
    return res


def t_1_2_8(b):
    res = []
    eco = lambda i: ICMPv6EchoRequest(id=i, seq=1, data=b"V6LC.1.2.8")
    for parte, opts in (("A", [Pad1()] * 6), ("B", [PadN(optlen=4, optdata=b"\x00" * 4)]), ("C", [_opt(17, 4)])):
        ident = 0x2800 + ord(parte)
        t0 = time.time()
        b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=0, options=opts) / eco(ident))
        r = b.esperar(_reply(ident), ESPERA, t0)
        nomes = {"A": "6×Pad1", "B": "PadN(4)", "C": "opção 17 (00b, pular)"}
        res.append(Resultado("V6LC.1.2.8", parte, "APROVADO" if r else "REPROVADO",
                             f"{nomes[parte]}: " + ("Echo Reply" if r else "sem Echo Reply"), [resumo(r)] if r else []))
        _pausa()
    ident = 0x2844
    t0 = time.time()
    b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=0, options=[_opt(71, 4)]) / eco(ident))
    resp = b.silencio(SILENCIO, t0)
    res.append(Resultado("V6LC.1.2.8", "D", "REPROVADO" if resp else "APROVADO",
                         "opção 71 (01b): " + (f"{len(resp)} pacote(s)" if resp else "descartou em silêncio"),
                         [resumo(p) for p in resp[:3]]))
    _pausa()
    for parte, t in (("E", 135), ("F", 199)):
        ident = 0x2800 + ord(parte)
        t0 = time.time()
        b.enviar(b.base(nh=60) / IPv6ExtHdrDestOpt(nh=58, len=0, options=[_opt(t, 4)]) / eco(ident))
        res.append(_avaliar_pp(b, "V6LC.1.2.8", parte, b.silencio(ESPERA, t0), ident, 2, (0x2A,), must=True))
        _pausa()
    return res


def t_1_3_2(b):
    """Tempo de remontagem (60 s). Partes A, B, C e E (a D é excluída pelo Ato)."""
    res = []

    def te(p):
        return p.haslayer(ICMPv6TimeExceeded) and p[ICMPv6TimeExceeded].code == 1

    for parte, atraso in (("A", 55), ("B", 65), ("C", None), ("E", "so_A2")):
        ident = 0x3200 + ord(parte)
        if not b.echo_ok(ident=0x7b00 + ord(parte)):
            res.append(Resultado("V6LC.1.3.2", parte, "INCONCLUSIVO", "Common Setup 1.1: sem Echo Reply"))
            continue
        fr = _fragmentos_1_3_1(b, ident, frag_id=0x13020000 + ord(parte))
        t0 = time.time()
        if atraso == "so_A2":
            b.enviar(fr[1])
            resp = b.silencio(65, t0)
            ruim = [p for p in resp if te(p) or _reply(ident)(p)]
            res.append(Resultado("V6LC.1.3.2", parte, "REPROVADO" if ruim else "APROVADO",
                                 "só o 2o fragmento: " + ("respondeu " + resumo(ruim[0]) if ruim
                                                          else "nenhum Echo Reply nem Time Exceeded em 65 s"),
                                 [resumo(p) for p in resp[:3]]))
            _pausa()
            continue
        b.enviar(fr[0])
        if atraso is None:                                   # C: só o 1o fragmento
            resp = b.silencio(70, t0)
        else:
            time.sleep(max(0.0, t0 + atraso - time.time()))
            b.enviar(fr[1:], intervalo=0.01)
            # janela contada a partir do envio de A.2/A.3 (não do início): espera o Reply de verdade
            resp = b.silencio((time.time() - t0) + ESPERA + 2, t0)
        rep = [p for p in resp if _reply(ident)(p)]
        tes = [p for p in resp if te(p)]
        ev = [resumo(p) for p in (rep + tes)[:3]]
        if parte == "A":
            det = "55 s entre fragmentos: " + ("Echo Reply ao Echo remontado" if rep else "sem Echo Reply")
            if tes:
                det += f" + Time Exceeded ~{tes[0].time - t0:.0f} s após o 1o fragmento (remontagem expirou antes de 60 s)"
            res.append(Resultado("V6LC.1.3.2", "A", "APROVADO" if rep and not tes else "REPROVADO", det, ev))
        else:
            if rep:
                res.append(Resultado("V6LC.1.3.2", parte, "REPROVADO", "respondeu Echo Reply (não devia remontar)", ev))
            elif not tes:
                res.append(Resultado("V6LC.1.3.2", parte, "INCONCLUSIVO",
                                     "sem Echo Reply, mas não enviou Time Exceeded (norma: should)", ev))
            else:
                p = tes[0]
                dt = p.time - t0 if hasattr(p, "time") else 0
                ok_src = p.src == b.nut
                ok_t = 55 <= dt <= 70          # RFC 8200 §4.5: 60 s após o 1o fragmento
                v = "APROVADO" if ok_src and len(p) <= 1280 and ok_t else "REPROVADO"
                res.append(Resultado("V6LC.1.3.2", parte, v,
                                     f"Time Exceeded código 1 ~{dt:.0f} s após o 1o fragmento"
                                     + ("" if ok_t else " (esperado ~60 s)")
                                     + ("" if ok_src else f"; origem {p.src} != {b.nut}"), ev))
        _pausa()
    return res


TESTES = {
    "1.1.2": t_1_1_2, "1.1.4": t_1_1_4, "1.1.5": t_1_1_5, "1.1.6": t_1_1_6,
    "1.2.1": t_1_2_1, "1.2.2": t_1_2_2, "1.2.3": t_1_2_3, "1.2.4": t_1_2_4, "1.2.5": t_1_2_5, "1.2.8": t_1_2_8,
    "1.3.1": t_1_3_1, "1.3.2": t_1_3_2, "1.3.3": t_1_3_3,
}
