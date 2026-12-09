#!/usr/bin/env python3
"""Gera os diagramas do plano (docs/img/*.png): topologia convencional, bancada proposta e
arquitetura de software.  python3 tools/diagramas.py"""
import os

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["text.parse_math"] = False
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "img")

AZUL, AZUL_C = "#1F4E79", "#DCE8F5"
VERDE, VERDE_C = "#2E7D32", "#E3F2E1"
LARANJA, LARANJA_C = "#C55A11", "#FBE5D6"
CINZA, CINZA_C = "#595959", "#F2F2F2"
VERM, VERM_C = "#A61C1C", "#F8DEDE"


def fig(w, h):
    f, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, w * 10)
    ax.set_ylim(0, h * 10)
    ax.axis("off")
    return f, ax


def box(ax, x, y, w, h, title, body="", edge=AZUL, face=AZUL_C, fs=8, tfs=9, dashed=False, align="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2",
                                lw=1.4, ec=edge, fc=face, ls="--" if dashed else "-"))
    if body:
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=tfs, weight="bold", color=edge)
        tx = x + w / 2 if align == "center" else x + 1.2
        ax.text(tx, y + h - 1.6 - tfs * 0.42, body, ha=align, va="top", fontsize=fs, color="#222", linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=tfs, weight="bold", color=edge)


def frame(ax, x, y, w, h, label, color=CINZA):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=2",
                                lw=1.2, ec=color, fc="none", ls="--"))
    ax.text(x + 1.5, y + h - 1.2, label, ha="left", va="top", fontsize=8.5, style="italic", color=color, weight="bold")


def arrow(ax, x1, y1, x2, y2, label="", color="#333", both=False, fs=7, off=(0, 0), ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="<|-|>" if both else "-|>", color=color, lw=1.2, ls=ls,
                                shrinkA=2, shrinkB=2, mutation_scale=9))
    if label:
        ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], label, ha="center", va="center", fontsize=fs,
                color=color, bbox=dict(fc="white", ec="none", pad=0.6))


def legend(ax, x, y, items):
    for i, (txt, e, f) in enumerate(items):
        ax.add_patch(FancyBboxPatch((x, y - i * 3.2), 3, 2, boxstyle="round,pad=0.1", ec=e, fc=f, lw=1.2))
        ax.text(x + 4, y - i * 3.2 + 1, txt, va="center", fontsize=7.5)


def convencional():
    f, ax = fig(13, 7.2)
    ax.text(65, 70, "Topologia convencional de laboratório de conformidade (3GPP + IPv6)",
            ha="center", fontsize=12, weight="bold", color=AZUL)

    frame(ax, 2, 6, 34, 58, "Câmara blindada / RF shielded enclosure")
    box(ax, 7, 40, 24, 14, "Terminal em teste (DUT)", "3G + 4G, SIM de teste\nconectado por cabo RF\n(antena desconectada)",
        edge=CINZA, face=CINZA_C)
    box(ax, 7, 12, 24, 16, "Acopladores / divisores", "atenuadores programáveis\nfading opcional\n(p/ reseleção inter-RAT)",
        edge=CINZA, face=CINZA_C, fs=7.5)
    arrow(ax, 19, 28, 19, 40, "RF", both=True)

    box(ax, 44, 30, 38, 30, "Emulador de rede / Radio Comm. Tester",
        "ex.: R&S CMW500 · Keysight UXM E7515\nAnritsu MD8475B (descontinuado)\n\n"
        "· células LTE + WCDMA simultâneas\n· EPC e core 3G embutidos (MME, SGSN, PGW)\n"
        "· modo de sinalização + test loop (TS 36.509)\n· 2–4 caminhos de RF, calibração rastreável")
    arrow(ax, 31, 20, 44, 40, "RF 3G + 4G\n(cabos calibrados)", both=True, off=(0, 2))

    box(ax, 44, 8, 38, 17, "Sistema de conformidade (TTCN-3)",
        "ex.: R&S TS8980 · Keysight T4010S · Anritsu ME7834\n"
        "pacote de casos 36.523-1 validado pelo GCF/PTCRB\n(licença anual por caso / por banda)")
    arrow(ax, 63, 25, 63, 30, "controle", both=True, off=(5, 0))

    box(ax, 92, 40, 34, 20, "Testador IPv6",
        "ex.: Ixia IxANVL · Spirent\nou TAHI v6eval (gratuito,\nexige NUT Ethernet)\n\n"
        "V6LC.1.x do IPv6 Ready")
    arrow(ax, 82, 48, 92, 48, "IP (PDN/APN\ndo emulador)", both=True, off=(0, 3.5))

    box(ax, 92, 8, 34, 25, "PC de controle e relatório",
        "· scripts proprietários do fabricante\n· logs de protocolo (NAS/RRC)\n· relatório por caso\n\n"
        "Operador treinado + manutenção\n(contratos de calibração anual)")
    arrow(ax, 82, 16, 92, 16, "LAN/GPIB", both=True)
    arrow(ax, 109, 33, 109, 40, "", both=True)

    ax.text(65, 2, "Custo típico (ordem de grandeza): emulador US$ 150 mil–400 mil + sistema de conformidade "
            "US$ 0,5–1,5 milhão + licenças anuais.", ha="center", fontsize=8.5, color=VERM, weight="bold")
    os.makedirs(OUT, exist_ok=True)
    f.savefig(os.path.join(OUT, "topologia_convencional.png"), bbox_inches="tight")
    plt.close(f)


def proposta():
    f, ax = fig(13, 8.6)
    ax.text(65, 84, "Bancada proposta (baixo custo, dentro da caixa blindada)",
            ha="center", fontsize=12, weight="bold", color=AZUL)

    frame(ax, 2, 50, 126, 30, "Caixa blindada (≥ 30 dB) — só PLMN de teste 001-01")
    box(ax, 46, 62, 38, 12, "Celular / módulo em teste", "3G Banda V + LTE · SIM Gialer (Ki/OPc próprios)",
        edge=CINZA, face=CINZA_C)
    box(ax, 6, 54, 30, 13, "ADALM-Pluto Nano (Tezuka)", "célula 3G UMTS · UARFCN 4458\n~US$ 150–250 (já temos)",
        edge=VERDE, face=VERDE_C)
    box(ax, 94, 54, 30, 13, "USRP B210", "célula 4G LTE (srsENB)\n~US$ 2,3–2,9 mil (a comprar)",
        edge=LARANJA, face=LARANJA_C)
    arrow(ax, 36, 62, 46, 66, "RF + atenuador", both=True, off=(0, 2.5))
    arrow(ax, 94, 62, 84, 66, "RF + atenuador", both=True, off=(0, 2.5))

    frame(ax, 2, 4, 126, 42, "PC Linux (já existente)")
    box(ax, 6, 25, 30, 16, "Stack 3G própria", "nodeb3g (PHY C++)\nrrc_responder (RRC/MAC/RLC)\ncore 3G → SGSN via Gn",
        edge=VERDE, face=VERDE_C)
    box(ax, 94, 25, 30, 16, "srsENB (srsRAN 4G)", "eNodeB LTE\nSIB6 (vizinhas UTRA)\ncell_gain por console",
        edge=VERDE, face=VERDE_C)
    box(ax, 46, 25, 38, 16, "Open5GS", "MME · HSS · PCRF · SGW · SMF(=GGSN/PGW) · UPF\nGn já implementado (MME e SMF)\nRA IPv6 nos dois RATs",
        edge=VERDE, face=VERDE_C)
    arrow(ax, 21, 54, 21, 41, "USB 2.0", both=True, off=(5, 0))
    arrow(ax, 109, 54, 109, 41, "USB 3.0", both=True, off=(5, 0))
    arrow(ax, 36, 35, 46, 35, "Gn GTPv1", both=True, off=(0, 2))
    arrow(ax, 94, 35, 84, 35, "S1AP/GTP-U", both=True, off=(0, 2))

    box(ax, 6, 6, 118, 14, "AutoBECR6 + perfil TerminalMovel (orquestrador)",
        "cellctl (células)  ·  uectl (adb)  ·  injetor IPv6 (ogstun / GTP-U)  ·  captura + veredito (tshark)  ·  painel web  ·  relatório PDF",
        edge=LARANJA, face=LARANJA_C)
    arrow(ax, 65, 20, 65, 25, "", both=True)
    arrow(ax, 21, 20, 21, 25, "", both=True)
    arrow(ax, 109, 20, 109, 25, "", both=True)
    ax.plot([89, 89], [20, 59], color=CINZA, lw=1.1, ls=":")
    arrow(ax, 89, 59, 76, 62, "", color=CINZA)
    ax.text(90, 49, "adb\n(USB filtrado)", fontsize=7, color=CINZA, ha="left")
    ax.text(65, 0.5, "Verde = já existe / funciona   ·   Laranja = a comprar ou a desenvolver   ·   "
            "Hardware novo: ~US$ 2,5–3,5 mil", ha="center", fontsize=8.5, weight="bold", color=AZUL)
    f.savefig(os.path.join(OUT, "topologia_proposta.png"), bbox_inches="tight")
    plt.close(f)


def software():
    f, ax = fig(13, 10)
    ax.text(65, 98, "Arquitetura de software", ha="center", fontsize=12, weight="bold", color=AZUL)
    E, N = (VERDE, VERDE_C), (LARANJA, LARANJA_C)

    # Camada 1: orquestração
    frame(ax, 2, 70, 126, 25, "Camada 1 — Orquestração e relatório (AutoBECR6)")
    box(ax, 5, 73, 22, 17, "Engine + Profile", "engine.py\nperfil novo\nTerminalMovel", *E, fs=7.5)
    box(ax, 30, 73, 30, 17, "Casos de teste (novos)", "rfc_scripts/mobile/\nv6lc_1_x.py (13)\netsi_70xx.py (6)\n"
        "tc_36523_*.py (9) · ping", *N, fs=7.5)
    box(ax, 63, 73, 20, 17, "Painel web", "painel.py\nProgresso\naguardar_operador\nAPI REST", *E, fs=7.5)
    box(ax, 86, 73, 19, 17, "Relatório", "relatorio.py\ntemplate novo\n\"Ato 7971 – S3\"", *E, fs=7.5)
    box(ax, 108, 73, 17, 17, "Dados", "MongoDB\npropostas\nevidências\n(pcap, logs)", *E, fs=7.5)

    # Camada 2: serviços de bancada
    frame(ax, 2, 42, 126, 25, "Camada 2 — Serviços de bancada (AutoBEC-M, novos)")
    box(ax, 5, 45, 23, 17, "cellctl", "liga/desliga célula\npotência (cell_gain)\nSIB6/SIB19\nprioridade dedicada", *N, fs=7.5)
    box(ax, 31, 45, 23, 17, "uectl", "adb: modo avião\nreboot, ping/ping6\ndumpsys, logcat\nPDN adicional", *N, fs=7.5)
    box(ax, 57, 45, 25, 17, "Injetor IPv6", "SendMsgs (scapy)\nmodo A: AF_PACKET\n   em ogstun\nmodo B: GTP-U (link-local)", *N, fs=7.5)
    box(ax, 85, 45, 20, 17, "Captura", "PacketSniffer\nS1AP/NAS, GTP\nGSMTAP 3G\nogstun", *E, fs=7.5)
    box(ax, 108, 45, 17, 17, "Veredito", "regras por caso\nsobre tshark\n(JSON/pdml)\nPASS/FAIL/INC", *N, fs=7.5)

    # Camada 3: rede
    frame(ax, 2, 14, 126, 25, "Camada 3 — Rede emulada")
    box(ax, 5, 17, 40, 17, "Core 3G Python (pyref)", "rrc_responder · NAS MM/GMM/SM\n"
        "+ gtp1c.py · gn_ggsn.py · gn_mme.py\n+ gtpu.py · subscribers_mongo.py\n+ UEA1 · GSMTAP", *N, fs=7.5)
    box(ax, 49, 17, 45, 17, "Open5GS (C)", "MME (Gn: SGSN Context) · HSS (MongoDB)\nSMF como GGSN (Gn) e PGW · UPF (ogstun)\n"
        "PCRF (Gx RAR p/ 10.3.1) · SGW", *E, fs=7.5)
    box(ax, 98, 17, 27, 17, "srsENB", "RRC/MAC LTE\nSIB6 vizinhas UTRA\nconsole (cell_gain)", *E, fs=7.5)

    # Camada 4: rádio
    frame(ax, 2, 0, 126, 12, "Camada 4 — Rádio")
    box(ax, 5, 2, 40, 7, "nodeb3g (C++) + Pluto/Tezuka — PHY WCDMA", edge=E[0], face=E[1], tfs=8)
    box(ax, 98, 2, 27, 7, "UHD + USRP B210", edge=N[0], face=N[1], tfs=8)

    for x in (16, 42, 69, 95, 116):
        arrow(ax, x, 70, x, 62, "", color=CINZA, both=True)
    arrow(ax, 16, 45, 16, 34, "SIB/potência", color=CINZA, off=(0, 0))
    ax.plot([24, 24, 126.5, 126.5], [45, 42.8, 42.8, 30], color=CINZA, lw=1.1, ls=":")
    arrow(ax, 126.5, 30, 125.3, 30, "", color=CINZA)
    ax.text(100, 43.6, "SIB/potência LTE (console srsENB)", fontsize=6, color=CINZA, ha="center")
    arrow(ax, 69, 45, 69, 34, "pacotes IPv6", color=CINZA)
    arrow(ax, 95, 34, 95, 45, "pcap", color=CINZA, off=(-5, 0))
    arrow(ax, 45, 25, 49, 25, "", both=True)
    arrow(ax, 94, 25, 98, 25, "", both=True)
    ax.text(47, 28, "Gn", fontsize=7, ha="center")
    ax.text(96, 28, "S1", fontsize=7, ha="center")
    arrow(ax, 25, 17, 25, 9, "", both=True)
    arrow(ax, 111, 17, 111, 9, "", both=True)

    ax.text(65, -3, "Verde = reaproveitado (AutoBECR6, Open5GS, srsRAN, stack 3G atual)   ·   Laranja = a desenvolver",
            ha="center", fontsize=8.5, weight="bold", color=AZUL)
    f.savefig(os.path.join(OUT, "arquitetura_software.png"), bbox_inches="tight")
    plt.close(f)


def atual():
    f, ax = fig(13, 8.6)
    ax.text(65, 84, "Bancada em operação (09/12/2026): 4G e IPv6 pelo Pluto, sem B210",
            ha="center", fontsize=12, weight="bold", color=AZUL)
    frame(ax, 2, 52, 126, 28, "Caixa blindada fechada — PLMN de teste 001-01")
    box(ax, 40, 62, 50, 13, "2 celulares (Moto G9 Play / G9 Plus)",
        "Attach LTE IPv4v6 · SLAAC /64 · ping6 nos dois sentidos", edge=CINZA, face=CINZA_C)
    box(ax, 6, 55, 28, 15, "Pluto Nano (Tezuka) + plutod",
        "célula 4G LTE banda 3, 6 PRB\n(alterna com a célula 3G)\nTX com timestamp na placa", edge=VERDE, face=VERDE_C, fs=7.5)
    box(ax, 96, 55, 28, 15, "2º SDR (futuro)", "só para reseleção 3G↔4G\n(2º Pluto ~US$ 200\nem vez do B210)",
        edge=LARANJA, face=LARANJA_C, fs=7.5, dashed=True)
    arrow(ax, 34, 64, 40, 67, "RF", both=True, off=(0, 2))
    arrow(ax, 96, 64, 90, 67, "RF", both=True, off=(0, 2), ls="--")
    frame(ax, 2, 4, 126, 44, "PC Linux")
    box(ax, 6, 26, 28, 16, "srsENB + rf_plutod", "driver novo do srsRAN\nUDP com timestamp\n↔ plutod (rede USB)",
        edge=VERDE, face=VERDE_C, fs=7.5)
    box(ax, 40, 26, 46, 16, "Open5GS (PLMN 001-01)", "MME · HSS (3 SIMs) · SMF/PGW · UPF\nAPNs internet/phone · IPv4v6\nogstun 2001:db8:cafe::/48",
        edge=VERDE, face=VERDE_C, fs=7.5)
    box(ax, 92, 26, 32, 16, "Testador IPv6 (TN1)", "ato7971/tester (scapy)\ninjeção crua na ogstun\n13 testes V6LC · pcap · JSON",
        edge=VERDE, face=VERDE_C, fs=7.5)
    arrow(ax, 20, 55, 20, 42, "USB (RNDIS)", both=True, off=(6, 0))
    arrow(ax, 34, 34, 40, 34, "S1", both=True, off=(0, 2))
    arrow(ax, 86, 34, 92, 34, "ogstun", both=True, off=(0, 2))
    box(ax, 6, 7, 118, 13, "MCP \"bancada\" (automação e verificação)",
        "pc_status · pluto_preparar · plutod_teste · epc · hss_sync · enb · celulares_prontos · ping_celulares · ipv6ready",
        edge=AZUL, face=AZUL_C, fs=7.5)
    ax.plot([93, 93], [42, 58], color=CINZA, lw=1.1, ls=":")
    arrow(ax, 93, 58, 86, 62, "", color=CINZA)
    ax.text(94, 49, "adb", fontsize=7, color=CINZA)
    ax.text(65, 0.5, "Verde = funcionando · Laranja tracejado = necessário só para os testes de reseleção 3G↔4G",
            ha="center", fontsize=8.5, weight="bold", color=AZUL)
    f.savefig(os.path.join(OUT, "topologia_atual.png"), bbox_inches="tight")
    plt.close(f)


if __name__ == "__main__":
    convencional()
    proposta()
    software()
    atual()
    print("ok", os.path.abspath(OUT))
