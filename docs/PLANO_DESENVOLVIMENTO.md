# Plano de desenvolvimento — pré-ensaios do Ato Anatel 7971 (IPv6 em terminais móveis 3G/4G)

Versão 1 · 2026-12-06

Objetivo: uma bancada de baixo custo, dentro da caixa blindada, que execute de forma automática
e repetível os **29 itens** da seção 3 do Ato 7971 em celulares e módulos 3G/4G, e que gere
relatório no padrão do AutoBECR6. É **pré-ensaio**: serve para achar falhas antes do laboratório
acreditado e não substitui o ensaio oficial.

Projetos usados:
- **NodeB 3G própria**: `~/3gpp-4g-5g-ipv6/3g` (nodeb3g C++ + pilha/core em Python);
- **4G**: srsRAN 4G + Open5GS (`~/3gpp-4g-5g-ipv6/{srsRAN_4G,open5gs,lab}`);
- **AutoBECR6**: `~/ipv6-autobecr6/AutoBECR6` (testador RFC 7084 com scapy, painel web e PDF).

Referências baixadas: `referencias/` (ver `referencias/README.md`; `python3 tools/fetch_refs.py`
baixa de novo).

---

## 1. Resumo

| Grupo do Ato | Itens | Valida IPv6? | Viável na bancada? | Esforço |
|---|---|---|---|---|
| 3.4 IPv6 Ready (RFC 8200) | 13 | **IPv6** | Sim, em 4G e 3G. Mesmo injetor para os dois | M |
| 3.5 ETSI TS 102 514 | 6 | **IPv6** | Sim, por captura do PDP/PDN e do plano de usuário | B |
| 3.6.3 a) ping | 1 | **IPv6** | Sim | B |
| 3.3 h (PDN aceita) | 1 | **Misto** | Sim (Open5GS) | M |
| 3.3 g (modificação de bearer) | 1 | **Misto** | Sim, com gatilho por Rx; o *test loop* é opcional | M |
| 3.3 i (PDN recusada) | 1 | Não IPv6 | Sim (Open5GS) | B |
| 3.3 d, e, f (3G↔4G, contexto mapeado, LU periódico) | 3 | Não IPv6 | Sim: Gn entre o nosso core 3G e o MME do Open5GS | A |
| 3.3 a, b, c (reseleção 3G→4G) | 3 | Não IPv6 | Sim: SIB19, prioridade dedicada e controle de potência; o **a** exige CELL_PCH | A–MA |

A coluna "Valida IPv6?" está explicada na seção 1A.

**O que mudou desde a análise anterior:** a NodeB 3G própria registra celulares reais (LU,
attach GMM, PDP e internet). Com ela, os itens **3G deixam de ser impossíveis**. O caminho
crítico agora é:
1. ter uma **célula 4G estável** ao lado da 3G dentro da caixa;
2. ligar os dois cores pela **interface Gn**, que o Open5GS já implementa nos dois sentidos.

Estimativa total: **≈ 60 a 95 dias de trabalho** em 7 fases (F0–F6). Detalhes na seção 9.

## 1A. O que é teste de IPv6 e o que não é

O Ato 7971 coloca os 29 itens dentro da seção sobre IPv6, mas **nem todos testam IPv6**. Nove
deles são casos de conformidade 3GPP (36.523-1). Esses casos validam sinalização, mobilidade e
segurança do 3G e do 4G. Em **sete** deles o critério de aprovação não envolve IPv6:
- nos casos 9.2.x e 6.2.3.x a palavra "IPv6" nem aparece no texto do 36.523-1 v16.11.0;
- o 10.5.3 só cita a regra do PDN type nos requisitos, mas o veredito não a verifica.

Cada item recebe uma de três etiquetas:

| Etiqueta | Significado |
|---|---|
| **IPv6** | O veredito depende **só** do comportamento IPv6 do terminal: cabeçalho, extensões, fragmentação, ICMPv6, endereçamento, SLAAC. |
| **Misto** | Caso de sinalização 3GPP com uma **parte IPv6 definida** (um subteste ou um campo). Só essa parte valida IPv6. |
| **Não IPv6** | Valida **somente** procedimentos 3G/4G (RRC, NAS, mobilidade, segurança). O resultado seria o mesmo num terminal só IPv4. |

### Itens que validam IPv6 (20 itens + 2 parciais)

| Item do Ato | Caso | O que exatamente se valida de IPv6 |
|---|---|---|
| 3.4.1 | V6LC.1.1.2, 1.1.4, 1.1.5, 1.1.6 | cabeçalho IPv6: Version, Traffic Class, Flow Label, Payload Length, Next Header desconhecido, Hop Limit |
| 3.4.2 | V6LC.1.2.1, 1.2.2, 1.2.3, 1.2.4, 1.2.5, 1.2.8 | cabeçalhos de extensão e opções: Hop-by-Hop, Destination Options, ordem, Pad1/PadN, opções desconhecidas, Routing Header |
| 3.4.3 | V6LC.1.3.1, 1.3.2, 1.3.3 | fragmentação: remontagem, tempo de remontagem (Time Exceeded), fragmentos inválidos |
| 3.5 | ETSI RQ_000_7001, 7002, 7003, 7024, 7030, 7050 | configuração de endereço: link-local pelo IID da rede, SLAAC pelo RA do /64, endereço unicast global |
| 3.6.3 a) | ping | conectividade IPv6 fim a fim (ICMPv6 Echo) pelo PDN/PDP |
| 3.3 h) **Misto** | 36.523-1 10.5.1 | **só** o campo *PDN type* do PDN CONNECTIVITY REQUEST: tem que ser IPv4v6 ou IPv6. É exigência explícita do Ato (terminal só IPv4 é reprovado) e regra do TS 24.301 §6.2.2. O restante do caso (Service Request, bearer dedicado, PTI/EBI) é sinalização 4G. |
| 3.3 g) **Misto** | 36.523-1 10.3.1 | **só o subteste 2** ("IP type = IPv6"): o TFT novo traz filtro com *endereço remoto IPv6* e o terminal precisa classificar um pacote UDP/IPv6 no bearer certo. O subteste 1 (IPv4) e a troca de mensagens ESM não são IPv6. |

### Itens que **não** validam IPv6 (7 itens)

| Item do Ato | Caso | O que se valida (nada de IPv6) |
|---|---|---|
| 3.3 i) | 10.5.3 | NAS 4G: o terminal recebe PDN CONNECTIVITY REJECT e volta ao estado PTI INACTIVE, depois tenta de novo com outro PTI |
| 3.3 d) | 9.2.2.1.10 | segurança e mobilidade: DETACH protegido com contexto de segurança **mapeado** do 3G, que não é reaproveitado depois |
| 3.3 e) | 9.2.3.3.1 | interfuncionamento 3G→4G→3G: TAU com GUTI mapeado de RAI/P-TMSI, RAU de volta, AKA, cifragem, UE Capability |
| 3.3 f) | 9.2.3.3.5a | temporizador 3G: o terminal em LTE **não** faz LU periódico quando o T3212 vence |
| 3.3 b) | 6.2.3.13 | rádio/RRC: reseleção 3G→4G pela prioridade enviada por sinalização dedicada |
| 3.3 c) | 6.2.3.31 | rádio/RRC: idem, com 3G de prioridade baixa e 4G de alta |
| 3.3 a) | 6.2.3.4 | rádio/RRC: reseleção de UTRA **CELL_PCH** para LTE idle |

**Leitura nossa, não está no Ato:** a intenção provável é garantir que o terminal com IPv6
ativado não quebre mobilidade e sessões. Mesmo assim, a norma 3GPP desses casos não olha IPv6.
Um terminal só IPv4 passaria nos sete.

**Verificação IPv6 complementar (opcional, fora do veredito):** nos 7 itens "Não IPv6" a
bancada pode também registrar se o endereço IPv6 e o `ping6` continuam funcionando depois da
troca de rede (3G↔4G) ou do novo PDN. Isso aparece no relatório como **observação à parte** e
não altera o resultado do item.

### Esforço de desenvolvimento por natureza

| Natureza | Fases | Estimativa | Parcela |
|---|---|---|---|
| **IPv6** | F1 (suíte IPv6 em 4G) + F2 (IPv6 no 3G, via Gn no SMF) | 18–27 d | ≈ 30% |
| **Misto / Não IPv6** | F3 (sinalização 4G) + F4 (3G↔4G) + F5 (reseleção) | 33–55 d | ≈ 55% |
| Infraestrutura comum | F0 (célula 4G, SIM nos dois cores) + F6 (relatório, regressão) | 8–13 d | ≈ 15% |

**Mais da metade do trabalho vai para itens que não testam IPv6.** O motivo é que reproduzir
mobilidade 3G↔4G e reseleção exige desenvolver o lado 3G: Gn com o MME, SIB19, CELL_PCH,
cifragem UEA1. A parte IPv6 aproveita quase tudo do que já existe: injetor scapy do AutoBECR6,
RA do Open5GS. Dentro da F2 a única peça que não é IPv6 é a cifragem UEA1, usada no 9.2.3.3.1.

---

## 2. Cenário de bancada

![Bancada proposta](img/topologia_proposta.png)


**Hardware.** A reseleção 3G→4G (a, b, c) exige as **duas células no ar ao mesmo tempo**.
- **Por que um SDR só não basta:**
  - o Pluto é 1T1R. Um único oscilador de TX não cobre 850 MHz (3G) e 1,8 GHz (LTE) ao mesmo tempo;
  - colocar LTE banda 5 e UMTS banda V no mesmo fluxo de IQ é possível, mas o LTE no Pluto já
    falhou por falta de timestamp de TX. Ver `lab/relatorio`.
- **Recomendado:** Pluto para a 3G (já funciona) e **USRP B210** para a 4G.
- **Alternativa a testar na F0 (1 dia):** o Pluto agora roda o firmware **Tezuka**. Vale repetir
  o teste LTE com ele. Se o travamento sob streaming tiver sumido, um segundo Pluto com Tezuka
  pode servir para a 4G.
- **Itens d, e, f:** não exigem simultaneidade (basta desligar uma célula e ligar a outra). Eles
  podem andar com um SDR só **se** o LTE funcionar nele.

**Regras de segurança** (as mesmas do projeto 3G):
- só PLMN de teste 001-01;
- caixa fechada;
- atenuação mínima medida;
- IMSI/Ki fora do git.

---

## 2A. Laboratório convencional × bancada proposta

### Topologia convencional
Um laboratório acreditado usa um **emulador de rede comercial**, que já tem as células 3G e 4G e
os cores embutidos, comandado por um **sistema de conformidade TTCN-3**. Esse sistema executa os
casos do 36.523-1 validados pelo GCF/PTCRB. Os testes IPv6 Ready rodam num testador IPv6 à parte,
ligado ao PDN do emulador.

![Topologia convencional](img/topologia_convencional.png)

### Equipamentos e preços

Os valores são **ordens de grandeza** em dólares, sem impostos de importação. São faixas
públicas de mercado novo e usado, **não são cotações**. Equipamentos de conformidade são vendidos
sob consulta, e o preço varia muito com as opções (bandas, RATs, pacotes de casos). Importar
para o Brasil costuma acrescentar de 60 a 100% ao preço.

**Convencional**

| Equipamento | Função | Faixa (US$) |
|---|---|---|
| Emulador de rede multi-RAT (R&S CMW500/CMX500, Keysight UXM E7515, Anritsu MD8475B usado) | células LTE + WCDMA simultâneas, EPC/SGSN, test loop | 150 mil–400 mil novo · 30 mil–80 mil usado |
| Sistema de conformidade de protocolo (R&S TS8980, Keysight T4010S, Anritsu ME7834) com pacote 36.523-1 | casos TTCN-3 validados, veredito oficial | 0,5–1,5 milhão |
| Manutenção de licenças TTCN e software | atualização dos casos a cada versão | 10–20% ao ano |
| Testador IPv6 (Ixia IxANVL, Spirent; TAHI é gratuito mas exige NUT Ethernet) | V6LC.1.x | 20 mil–60 mil |
| Câmara blindada RF, divisores, atenuadores programáveis, cabos calibrados | isolação e caminho RF | 5 mil–20 mil |
| Calibração anual rastreável | acreditação | 5 mil–15 mil/ano |
| **Total aproximado** | | **0,7–2 milhões + custo anual** |

**Bancada proposta**

| Equipamento | Função | Faixa (US$) | Situação |
|---|---|---|---|
| ADALM-Pluto Nano (firmware Tezuka) | célula 3G (nodeb3g) | 150–250 | já temos |
| USRP B210 | célula 4G (srsENB) | 2.300–2.900 | a comprar |
| Atenuadores SMA, divisores, cabos, filtro USB | caminho RF dentro da caixa | 150–400 | parcial |
| SIMs programáveis + leitor/gravador | assinante de teste (Ki/OPc) | 50–150 | já temos |
| Caixa blindada | isolação | 3 mil–15 mil se comprar | já temos |
| PC Linux | core, eNodeB, orquestrador | — | já temos |
| Software: Open5GS, srsRAN 4G, AutoBECR6, stack 3G própria | rede + orquestração | 0 (código aberto ou próprio) | existente |
| **Hardware novo** | | **≈ 2.500–3.500** | |
| Desenvolvimento (seção 7) | | **60–95 dias de trabalho** | **é o custo principal** |

### O que a bancada proposta não substitui

| Aspecto | Convencional | Proposta |
|---|---|---|
| Validade | laudo aceito pela Anatel (laboratório acreditado) | **pré-ensaio**: acha falhas antes do laboratório |
| Casos 36.523-1 | TTCN-3 oficial, sequência completa | reprodução dos passos críticos e do critério de aprovação (desvios na seção 6) |
| RF | potência calibrada, rastreável, fading | relativa (atenuador fixo + `cell_gain`), sem calibração rastreável |
| Test loop (TS 36.509) | nativo | não: o 10.3.1 usa o caminho alternativo (Rx → Gx RAR) |
| IPv6 Ready | testador comercial ou TAHI | injetor scapy próprio, que reproduz os pacotes das tabelas V6LC |
| Custo por rodada | hora de laboratório + fila | marginal; roda a cada versão de firmware |
| Automação e relatório | do fabricante | AutoBECR6: painel, evidências (pcap) e PDF próprios |

---

## 3. O que já existe (base de partida)

| Bloco | Estado | Onde |
|---|---|---|
| Célula 3G (SCH/CPICH/BCH/PICH/AICH/FACH, PRACH) | ✅ celular acampa, RRC em CELL_FACH | `3g/cpp`, `3g/pyref/wcdma` |
| Core 3G mínimo: MM (LU), GMM (attach, RAU, SR, detach), SM (PDP), AKA Milenage, UIA1 | ✅ no ar, 2 celulares | `3g/pyref/wcdma/{nas,security,milenage,kasumi}.py` |
| Plano de usuário 3G | ✅ **só IPv4**, TUN local `wcdma0` (o 2º PDP IPv6 é recusado com #28) | `3g/pyref/wcdma/userplane.py` |
| RRC 3G de DL: Setup, Release, RB Setup, CellUpdateConfirm, UTRAN Mobility Info | ✅ | `3g/pyref/tools/rrc_responder.py` |
| CELL_DCH, CELL_PCH/URA_PCH, cifragem UEA1, SIB19 | ❌ | — |
| Open5GS EPC com IPv4v6 + RA/SLAAC | ✅ (teste ZMQ: ping6 nos dois sentidos) | `lab/zmq`, `open5gs/install` |
| **MME Gn** (SGSN Context Req/Resp/Ack, K'ASME por idle mobility, rotas de SGSN por RAI) | ✅ no código | `open5gs/src/mme/mme-gn-*.c`, `mme.yaml` → `gtpc.client.sgsn` |
| **SMF como GGSN** (Gn: Create/Update/Delete PDP Context, IPv4v6) | ✅ no código | `open5gs/src/smf/gn-*.c` |
| srsENB: SIB6 (vizinhas UTRA), prioridades em SIB3/5, `cell_gain` em tempo de execução | ✅ | `srsenb/sib.conf`, console |
| Célula 4G com celular real | ❌ Pluto antigo: PLMN visível, attach impossível | `lab/pluto` |
| AutoBECR6: Engine/Profile, painel Flask + `Progresso`, `PacketSniffer`, `SendMsgs` (scapy), relatório PDF por template, Mongo de registros, laboratório emulado com operador automático | ✅ (perfil CeRouter, Ethernet) | `AutoBECR6/*` |

---

## 4. Arquitetura alvo (o que será desenvolvido)

![Arquitetura de software](img/arquitetura_software.png)

O software tem **quatro camadas**:
1. **Orquestração (AutoBECR6):** os casos de teste usam o mesmo Engine, painel e relatório do
   testador de CE Router, com um perfil novo, `TerminalMovel`.
2. **Serviços de bancada (novos):** `cellctl`, `uectl`, injetor, captura e veredito. São
   bibliotecas Python chamadas pelos casos.
3. **Rede:** Open5GS e srsENB sem mudanças de código. O core 3G Python ganha a interface Gn.
4. **Rádio:** nodeb3g no Pluto (3G) e UHD no B210 (4G).


### 4.1 Core unificado
Hoje o core 3G em Python é autossuficiente (assinantes em CSV, PDP local). Para os testes de
interfuncionamento ele precisa conversar com o Open5GS como um **SGSN de verdade**.

| Componente novo | Função | Especificação |
|---|---|---|
| `gtp1c.py` (core 3G) | Codificar e decodificar GTPv1-C: Echo, Create/Update/Delete PDP Context, SGSN Context Request/Response/Acknowledge (IEs: IMSI, RAI, TLLI/P-TMSI, P-TMSI Signature, MM Context UMTS com CK/IK/KSI, PDP Context) | TS 29.060 |
| `gn_ggsn.py` | O PDP do celular vira **Create PDP Context** no SMF do Open5GS (APN, PDP type IPv4v6, PCO). O endereço e o IID vêm do SMF | TS 29.060 §7.3, TS 29.061 §11.2 |
| `gtpu.py` | Plano de usuário pelo **UPF**: RB5 ⇄ GTP-U (TEID do SMF). Aposenta a TUN local `wcdma0` (fica como modo `--local-up`) | TS 29.281 |
| `gn_mme.py` | SGSN Context **servidor** (o MME pede o contexto quando o celular faz TAU vindo do 3G) e **cliente** (nós pedimos ao MME quando o celular faz RAU vindo do 4G) | TS 23.401 §5.3.3.3 / D.3.x, TS 29.060 §7.5.3 |
| Mapeamento de identidades | GUTI ⇄ RAI + P-TMSI (MMEGI ↔ LAC, MMEC ↔ NRI/RAC). A LAC 3G fica fora da faixa de MMEGI (MSB = 1) | TS 23.003 §2.8.2 |
| `subscribers_mongo.py` | Lê K/OPc/AMF e **SQN compartilhado** do HSS do Open5GS (MongoDB). Um único assinante para os dois RATs, sem dessincronizar o SQN do USIM | TS 33.102 C.3 |
| Cifragem UEA1 (f8) | Ativar a cifragem no SMC (hoje só há integridade). Exigida no 9.2.3.3.1 TP3 | TS 35.201, TS 33.102 §6.6 |

Resultado: **IPv6 no 3G "de graça"**. O SMF já envia o RA com o /64 pelo GTP-U (código
`send_router_advertisement`). O mesmo prefixo, o mesmo injetor e as mesmas capturas servem
para 3G e 4G.

### 4.2 Ponto de injeção IPv6 (o "TR1/TN1" do IPv6 Ready)
- **Modo A — `ogstun` com AF_PACKET (padrão).**
  - **Como funciona:** o scapy envia o pacote IPv6 cru **para fora** da TUN, e o UPF o lê como
    se viesse da internet. Isso pula a pilha IP do PC, então pacotes malformados (Payload Length
    errado, NH=0 fora do lugar, fragmentos) chegam intactos. O sniffer na mesma `ogstun` vê as
    respostas do celular.
  - **TN1:** um endereço global roteado pela `ogstun` (ex.: `2001:db8:cafe::100`).
- **Modo B — injetor GTP-U direto.**
  - **Quando usar:** para destinos **link-local/multicast**, que o UPF não casa por PDR. Exemplos:
    V6LC.1.2.5 parte C (destino link-local) e um RA próprio para a Common Test Setup.
  - **Como funciona:** monta GTP-U com o TEID de DL do eNB (4G, lido do S1AP Initial Context
    Setup) ou entrega direto ao `gtpu.py` do core 3G.
- **Adaptação documentada:** o enlace celular é ponto a ponto. Não há Neighbor Discovery/NUD
  (RFC 7066 e RFC 6459). A Common Test Setup 1.1 vira "PDP/PDN ativo + RA do SMF + Echo
  Request/Reply". Passos de NS/NA não se aplicam.

### 4.3 Controle das células (`cellctl`) e do celular (`uectl`)
| API | 3G (nodeb3g/responder) | 4G (srsENB) |
|---|---|---|
| `start/stop` | processo + LO de TX | processo |
| `set_power(dB)` | atenuação de TX (`--atten`) / ganho digital | `cell_gain` no console |
| `set_sib(...)` | regenera o BCH (`gen_cpp_data.py`: SIB3/SIB19/T3212) e reinicia, ou troca a *value tag* | `sib.conf` (SIB3/5/6) e reinicia |
| `send_rrc(...)` | UTRAN MOBILITY INFORMATION, RRC Release, transição para CELL_PCH | — |
| eventos | JSONL do responder → fila | log/pcap do srsENB e do MME |

`uectl` (adb):
- ações: modo avião, reboot, ligar/desligar dados, `ping`/`ping6`;
- leituras: `dumpsys telephony.registry` (RAT, célula, RSRP/RSCP), `ip -6 addr`, logcat `-b radio`;
- disparo de PDN adicional (APN `ims`/`dun`).

### 4.4 Captura e veredito
| Fonte | Como | Usado em |
|---|---|---|
| S1AP/NAS-EPS | `tcpdump -i lo sctp` (MME). Com `ciphering_order: [EEA0]` e integridade ativa, o NAS fica legível | 3.3 todos (4G) |
| GTPv1-C/GTPv2-C/PFCP | `tcpdump -i lo udp port 2123 or 8805` | d, e, h, i, ETSI |
| RRC/NAS 3G | **novo: saída GSMTAP** no responder (UMTS RRC + NAS) → Wireshark decodifica | a–f, ETSI (3G) |
| Plano de usuário | sniffer em `ogstun` | 3.4, 3.5, 3.6.3 |
| Celular | `logcat -b radio`, `dumpsys` | estado de RAT/célula, confirmações |

Motor de veredito: `tshark -T ek/json` + funções Python por caso de teste. Cada caso devolve
APROVADO / REPROVADO / INCONCLUSIVO, o motivo e as evidências (trecho do pcap e logs). Mesmo
modelo de `diagnostico.py`/`relatorio.py` do AutoBECR6.

### 4.5 Orquestrador: "AutoBEC-M" dentro do AutoBECR6
Reaproveitamento (sem reescrever):

| Do AutoBECR6 | Uso no AutoBEC-M |
|---|---|
| `Engine`/`Profile` (`engine.py`, `profile.py`) | novo perfil **`TerminalMovel`** ao lado do `CeRouter` |
| Padrão das classes `TestXXX` (fila, `PacketSniffer`, tempo máximo, `record_on_db`) | `rfc_scripts_movel/test_v6lc_1_1_2.py` …, `test_3gpp_10_5_1.py` … |
| `painel.py` (`Progresso`, `aguardar_operador`, eventos, API REST) | mesma tela; ações do operador viram ações do `uectl` (o operador automático do `emulacao/operador.py` já mostra o caminho) |
| `sendmsgs.py` (construtores scapy) | `sendmsgs_movel.py`: os mesmos construtores, **sem camada Ethernet** (TUN L3) e com modo GTP-U |
| `packetsniffer.py` (AsyncSniffer → fila) | igual, na `ogstun`; para sinalização, leitura do pcap em andamento |
| `relatorio.py` + `report_pdf/*` (templates) | novo template "Ato 7971 — Seção 3", com tabela por item e anexos (pcaps) |
| Registros/propostas no Mongo, nuvem, licença | iguais |
| `emulacao/` (produto emulado + operador automático em contêiner) | **laboratório emulado móvel**: srsUE ZMQ + Open5GS + NUT falso (ver §8.2) |

Mudanças estruturais:
1. interface L3 (`ogstun`) em vez de WAN/LAN Ethernet;
2. "desligar/ligar o produto" vira `uectl` (modo avião/reboot) em vez do relê;
3. testes de sinalização não usam scapy no plano de usuário. Eles comandam `cellctl` e esperam
   eventos do pcap/log;
4. scapy ≥ 2.5 (Python 3.12).

---

## 5. Plano por item do Ato

Cada título traz a etiqueta **[IPv6]**, **[Misto]** ou **[Não IPv6]** (ver §1A).

Legenda de complexidade: **B** ≤ 3 dias · **M** 1–2 semanas · **A** 2–4 semanas ·
**MA** > 1 mês (inclui o que é compartilhado entre itens; os esforços **não** somam por linha).

### 5.1 [IPv6] Item 3.4 — IPv6 Ready Core Protocols 5.1.2 (13 testes, NUT = host)
> **Valida IPv6:** sim, integralmente. Pacotes IPv6 malformados ou especiais são injetados e a resposta IPv6/ICMPv6 do terminal é verificada.

Base comum (**M**, F1):
- injetor A/B;
- sniffer;
- "Common Setup móvel" (PDN/PDP ativo, captura do prefixo e do endereço global do celular pelo
  1º pacote ou por `ip -6 addr` via adb, Echo de verificação);
- "Cleanup" (aguardar 5 s, limpar filas).

Cada teste é uma classe pequena (**B**).

| Teste | Pacote enviado (TN1 → NUT) | Aprovado se | Observação |
|---|---|---|---|
| V6LC.1.1.2 Traffic Class ≠ 0 | Echo Request, TC = 32 | Echo Reply (TC 0 ou suportado) | — |
| V6LC.1.1.4 Flow Label ≠ 0 (parte A) | Echo Request, FL = 0x34567 | Echo Reply (FL 0 ou suportado) | parte B é só roteador |
| V6LC.1.1.5 Payload Length (A, C) | Echo Request com PL = 51 (ímpar) e 50 (par) | Echo Reply nos dois | parte B só roteador |
| V6LC.1.1.6 NH = 59 após cabeçalho IPv6 | IPv6 NH=59 + bytes de Echo | **nenhum** pacote em resposta (janela de 5 s) | — |
| V6LC.1.2.1 Next Header zero | HbH com NH = 0 | Parameter Problem código 1, ponteiro 0x28; sem Echo Reply | — |
| V6LC.1.2.2 NH = 59 após extensão (A) | DstOpt NH=59 + bytes de Echo | nenhum pacote | — |
| V6LC.1.2.3 NH desconhecido em extensão | A: DstOpt NH = 144…252, cada um seguido de Echo válido; B: DstOpt NH = 60 seguido de Fragment | A: Param. Problem cód. 1, ptr 0x28 + Echo Reply ao Echo válido; B: Param. Problem cód. 2 | 109 iterações: ~2 min em 4G, ~15 min no FACH 3G |
| V6LC.1.2.4 Ordem de processamento | HbH + DstOpt (opção 135 ou 17) + Frag (PL não múltiplo de 8, M=1) | A: PP cód. 2, ptr 0x32; B: PP cód. 0, ptr 0x04; (C, D conforme a spec) | ponteiros conferidos em teste unitário |
| V6LC.1.2.5 Ordem das opções | DstOpt com 4 opções desconhecidas em ordens diferentes | A: silêncio; B: PP cód. 2 ptr 0x30; C (destino link-local): PP… | parte C usa o **modo B** (GTP-U) |
| V6LC.1.2.8 Opções em DstOpt (sem G, H) | Pad1×6, PadN, opções 00b/01b/10b/11b | Reply / silêncio / PP conforme a parte | 11b para multicast fica fora (G, H) |
| V6LC.1.3.1 Remontagem (A, B) | 3 fragmentos em ordem e invertidos | Echo Reply ao Echo remontado | C–F excluídas pelo Ato |
| V6LC.1.3.2 Tempo de remontagem (A, B, C) | atraso de 55 s / 65 s entre os fragmentos | A: Reply; B: **Time Exceeded cód. 1** em ~60 s, origem = destino do Echo; C conforme a spec | o RLC-AM pode atrasar o DL: medir a latência e compensar a janela |
| V6LC.1.3.3 M=1 com PL inválido | Frag M=1, PL = 21 | Param. Problem cód. 0 ptr 0x04; sem Reply | — |

Riscos específicos:
- **Android e ICMP de entrada.** No 3G/IPv4 vimos o celular descartar Echo vindo da rede
  (M3_REGISTRO.md). A 1ª tarefa da F1 é medir isso em **IPv6** nos aparelhos. Se houver filtro,
  ele bloqueia também os Parameter Problem, porque o netfilter atua antes do processamento das
  extensões. Saídas:
  - aparelho de referência com root (`ip6tables -S`);
  - declarar no relatório (Ato 5.1);
  - para módulos: testar pela interface do módulo (AT/ECM), não pelo Android.
- **Latência do FACH no 3G** (~0,5–3 s): janelas de silêncio de 5 s → 10 s no 3G.
- **Endereço temporário (RFC 8981):** o celular pode responder de outro IID. O veredito aceita
  qualquer endereço do /64 do PDN.

### 5.2 [IPv6] Item 3.5 — ETSI TS 102 514 (6 requisitos; verificação passiva) — **B**, F1/F2
> **Valida IPv6:** sim, integralmente. Formação de endereço link-local e global, SLAAC.

O próprio 102 514 só traz requisitos. Os propósitos de teste estão no ETSI TS 102 516 (baixado).
Verificação pela captura da ativação do PDP/PDN e dos primeiros segundos do plano de usuário:

| RQ | O que verificar | Fonte |
|---|---|---|
| 7001 | não usa SLAAC e DHCPv6 com IA_NA ao mesmo tempo (DHCPv6 só Information-Request, se houver) | `ogstun` |
| 7002 | forma endereço global por SLAAC a partir do /64 do RA | `ogstun` (origem dos pacotes) + `ip -6 addr` |
| 7003 / 7024 / 7030 | o link-local do RS usa o **IID dado pela rede**: PDP Address (3G, SM Accept) / PDN Address (4G, ESM) | NAS (3G GSMTAP / 4G S1AP) × origem `fe80::IID` do RS |
| 7050 | IID de 64 bits no endereço global | `ogstun` |

Executar em 4G (Open5GS PGW) **e** em 3G (SMF como GGSN): os requisitos foram escritos para GGSN/PDP.

### 5.3 [IPv6] Item 3.6.3 a) — ping — **B**, F1
> **Valida IPv6:** sim. Conectividade ICMPv6 fim a fim.

`ping6` do celular (adb) para TN1 e de TN1 para o celular, nos dois RATs. Evidência: pcap +
saída do adb.

### 5.4 [Misto] Item 3.3 h) 10.5.1 — PDN adicional aceita (e **PDN type IPv4v6/IPv6**) — **M**, F3
> **Valida IPv6:** só o *PDN type* (IPv4v6 ou IPv6), que é eliminatório no Ato. O resto do caso é sinalização NAS/RRC 4G.

- **O que o teste quer:**
  - Service Request com `mo-Data`;
  - PDN CONNECTIVITY REQUEST "initial request" com APN;
  - default + **dedicated** bearer na mesma RRCConnectionReconfiguration;
  - os dois ACCEPT.
- **Desenvolvimento:**
  1. Assinante no HSS com 2 APNs (`internet` e `ims`); a 2ª com regra PCC que cria o bearer
     dedicado na ativação (recurso existente no Open5GS).
  2. `uectl`: disparar o PDN adicional. Opções: APN do tipo `ims` com VoLTE ligado, APN `dun`
     com hotspot, ou `content insert` em `telephony/carriers`, conforme o aparelho.
  3. Veredito no NAS:
     - `establishmentCause`, pelo pcap MAC/RRC do srsENB;
     - PTI e EBI casados;
     - **PDN type ∈ {IPv4v6, IPv6}** no attach e no PDN adicional. **É o critério eliminatório
       do Ato:** REPROVA se for só IPv4.
- **Risco:** o gatilho do PDN adicional varia por aparelho. Plano B: verificar o PDN type no
  attach (sempre presente) e registrar "PDN adicional não disparável" como INCONCLUSIVO.

### 5.5 [Não IPv6] Item 3.3 i) 10.5.3 — PDN adicional recusada — **B**, F3
> **Valida IPv6:** não. É tratamento de rejeição no NAS 4G (estado do PTI).

1. Na 1ª tentativa, a APN adicional não existe no HSS: o MME responde PDN CONNECTIVITY REJECT
   (#27, ou a causa da tabela do teste, via *hook* de teste).
2. A API do HSS (WebUI/Mongo) cadastra a APN.
3. Na 2ª tentativa, o pedido deve ser aceito.
4. Para encerrar, enviar Deactivate EPS bearer.

Veredito: o celular volta a pedir com **novo PTI** e aceita o bearer (estado PTI INACTIVE
respeitado).

Pequeno patch opcional no MME, `test_hooks` por IMSI: causa forçada de reject (ATTACH/PDN).
Ele também é usado no 9.2.2.1.10.

### 5.6 [Misto] Item 3.3 g) 10.3.1 — modificação de bearer com novo TFT — **M**, F3
> **Valida IPv6:** só o subteste 2 do caso, com filtro de TFT por endereço remoto IPv6 e classificação de um pacote UDP/IPv6 no bearer certo. A modificação de bearer em si é sinalização 4G.

- **O 36.523-1 usa o UE em *test loop* (TS 36.509).** O celular só aceita ACTIVATE TEST MODE com
  USIM de teste (EF_AD em "type approval"). Os SIMs programáveis podem gravar o EF_AD. Testar,
  mas tratar como **opcional**.
- **Caminho principal:**
  1. Bearer dedicado ativo.
  2. **Ferramenta `rx-trigger`**: cliente Diameter Rx (AAR) reaproveitado de
     `open5gs/tests/volte` (`test-fd-path`). O PCRF manda Gx RAR → SMF → MME → MODIFY EPS BEARER
     CONTEXT REQUEST com o novo TFT.
  3. Verificar o MODIFY … ACCEPT.
  4. Gerar tráfego de UL que casa **só** com o novo filtro (adb `ping6`/`nc` para a porta do
     filtro). Confirmar no UPF/GTP-U que ele sai pelo TEID do bearer dedicado.
  5. **Subteste IPv6 (parte que valida IPv6):** repetir os passos com o TFT trazendo filtro
     "IPv6 remote address type" e tráfego UDP/IPv6. Repetir também com filtro IPv4 (subteste 1).
     Terminais IPv4v6 fazem os dois, como manda a nota 1 da tabela 10.3.1.3.2-1a.

### 5.7 [Não IPv6] Item 3.3 e) 9.2.3.3.1 — primeira mudança Iu → S1 após attach — **A**, F4
> **Valida IPv6:** não. Interfuncionamento 3G↔4G: identidades mapeadas, contexto, AKA, cifragem.

Sequência do teste e o que cada passo exige:

| Passo | Exige |
|---|---|
| Pré-condição: USIM com **contexto EPS nativo** válido | um attach LTE antes (F0/F3) |
| Attach em UTRAN (GMM) + PDP | ✅ existe; PDP agora via **Gn no SMF** (§4.1) |
| Célula LTE vira servidora, 3G vira vizinha | `cellctl` |
| UE: RRCConnectionRequest `randomValue`/`mo-Signalling`; Setup Complete com mmegi/mmec **mapeados de RAI/P-TMSI**; TAU REQUEST com eKSI, GUTI mapeado, nonceUE, integridade pelo KASME nativo | verificado no pcap MAC/S1AP |
| MME → **SGSN Context Request** → nosso core | `gn_mme.py` servidor (**novo**) |
| TAU ACCEPT (novo GUTI), TAU COMPLETE cifrado/íntegro | Open5GS |
| Volta para UTRAN: **RAU REQUEST** com P-TMSI/assinatura mapeados do GUTI | core 3G identifica identidade mapeada (MSB do LAC) e faz **SGSN Context Request ao MME** (`gn_mme.py` cliente) ou AKA nova (o teste faz AKA no passo 23AA) |
| AKA UMTS, **SMC com cifragem e integridade com o novo CK/IK**, RAU ACCEPT, UE CAPABILITY ENQUIRY cifrado | **UEA1** (novo) + UE Capability Enquiry/Information (novo) |

Validação do Gn antes do ar: ver VAL-F4-1/2 (§8).

### 5.8 [Não IPv6] Item 3.3 d) 9.2.2.1.10 — detach com contexto de segurança mapeado — **M** (depois do e), F4
> **Valida IPv6:** não. Segurança (contexto mapeado) no DETACH.

1. Attach LTE recusado com "EPS services and non-EPS services not allowed", via *hook* do MME
   (§5.5). Assim o celular fica **sem** contexto EPS nativo.
2. Attach 3G + PDP.
3. Reseleção para o LTE: TAU com contexto **mapeado** (Gn + K'ASME, já no MME:
   `ogs_kdf_kasme_idle_mobility`).
4. Desligar (adb `reboot -p` ou `svc power shutdown`) → **DETACH REQUEST** protegido com o
   contexto mapeado.
5. Religar. Verificar que o celular **não** reaproveita o contexto mapeado: o attach seguinte
   vai sem eKSI válido ou com AKA nova.

### 5.9 [Não IPv6] Item 3.3 f) 9.2.3.3.5a — LU periódico — **M**, F4
> **Valida IPv6:** não. Temporizador de LU periódico 3G.

1. Na 3G, T3212 curto no SIB1 (ex.: 6 min) e attach **GPRS only**. O celular fica com o LU
   periódico armado.
2. A célula LTE vira servidora e o celular faz TAU (via Gn).
3. Esperar T3212 vencer com o celular em LTE.
4. **Aprovado se** o celular **não** faz LU periódico nem troca de RAT. O veredito vem da
   ausência de RRC/LU na 3G (log do responder) e do celular continuar em LTE (`dumpsys`).

### 5.10 [Não IPv6] Itens 3.3 b, c) 6.2.3.13 / 6.2.3.31 — reseleção 3G→4G por prioridade dedicada — **A**, F5
> **Valida IPv6:** não. Reseleção de célula por prioridade (rádio/RRC).

| Desenvolvimento | Detalhe |
|---|---|
| **SIB19** na célula 3G | prioridade UTRA, lista de frequências E-UTRA (EARFCN, prioridade, Qrxlevmin, Thresh_high/low), Thresh_serving_low. Entra no escalonamento do BCH (`cellcfg.py`) e no `gen_cpp_data.py` |
| SIB3 (Sprioritysearch1/2, Qqualmin) e SIB11 | conforme 34.108 e as tabelas do teste |
| **UTRAN MOBILITY INFORMATION** com `dedicatedPriorityInformation` (UTRA 5 / E-UTRA 4 no b; UTRA 3 / E-UTRA 4 no c) e T322 | o responder já trata o *Confirm* (CellUpdate) |
| Célula LTE: SIB3/SIB5 com prioridade, SIB6 com a UARFCN 4458 | `sib.conf` |
| Níveis T1 das tabelas (Cell 1: RS EPRE −80 dBm; Cell 5: CPICH −70 dBm) | `cellctl.set_power` calibrado com o RSRP/RSCP que o próprio celular informa (`dumpsys`), com tolerância de ±3 dB |
| Veredito "UE acampou na E-UTRA Cell 1" | 36.508 tab. 6.4.2.7A-1: TAU na célula LTE (S1AP) dentro do tempo. No 6.2.3.13 TP2, depois de uma conexão, o celular volta a usar a prioridade do SIB |

### 5.11 [Não IPv6] Item 3.3 a) 6.2.3.4 — de UTRA **CELL_PCH** para E-UTRA idle — **MA**, F5
> **Valida IPv6:** não. Estado CELL_PCH do 3G e reseleção para LTE.

O pré-requisito é a parte nova mais pesada do 3G:

| Desenvolvimento | Detalhe |
|---|---|
| Transição para **CELL_PCH** | RadioBearerReconfiguration ou PhysicalChannelReconfiguration com `rrc-StateIndicator = cell-PCH`, U-RNTI, DRX de UTRAN |
| PICH/PCH com paging de verdade | hoje o PICH é estático. Precisa de PI por U-RNTI, PCH no S-CCPCH e Paging Type 1 |
| Cell Update a partir de CELL_PCH | já há CellUpdateConfirm (DCCH); adaptar a causa |
| A partir daí | igual ao §5.10 (SIB19 + níveis T1), sem mensagens RRC depois do CELL_PCH (nota 1 do teste) |

---

## 6. Desvios em relação ao procedimento oficial (declarar no relatório)
1. **O "SS" é uma rede real** (Open5GS + core 3G), não um simulador com scripts TTCN-3. As
   mensagens default do 36.508/34.108 são aproximadas pela configuração. Campos fora do nosso
   controle ficam registrados como "não verificável".
2. **Sem Neighbor Discovery no enlace celular.** A Common Test Setup do IPv6 Ready é adaptada (§4.2).
3. **Níveis de potência** calibrados pela medida do próprio celular, não por medidor calibrado.
4. **10.3.1** sem *test loop* quando o aparelho não aceitar test mode. O TFT é verificado por
   tráfego real.
5. **Pré-ensaio**, sem rastreabilidade metrológica. O valor está em reprovar cedo e em mostrar
   a evidência.

---

## 7. Fases, entregáveis e critérios de saída

| Fase | Natureza | Conteúdo | Saída (critério) | Estimativa |
|---|---|---|---|---|
| **F0** Bancada 4G + fundação | comum | B210 (ou Pluto/Tezuka 2º) com srsENB na caixa; mesmo IMSI nos dois cores (HSS + `subscribers_mongo`); `uectl` básico; capturas padronizadas (`lab/capture.sh`) | celular **attach LTE IPv4v6 + ping6** na caixa; o mesmo SIM registra no 3G | 3–5 d |
| **F1** Suíte IPv6 sobre 4G | **IPv6** | injetor A/B, sniffer, 13 testes V6LC, ETSI (4G), ping; perfil `TerminalMovel` no AutoBECR6; laboratório emulado com srsUE | VAL-F1 todos verdes; relatório PDF de 1 celular real em 4G | 10–15 d |
| **F2** Core 3G unificado + IPv6 no 3G | **IPv6** (exceto UEA1) | `gtp1c`, `gn_ggsn` (SMF), `gtpu` (UPF), UEA1, GSMTAP | celular em 3G com **PDP IPv4v6** do SMF, RA recebido, ping6; suíte F1 roda em 3G | 8–12 d |
| **F3** Sinalização 4G | Misto / Não IPv6 | `test_hooks` no MME, `rx-trigger`, testes 10.5.1 / 10.5.3 / 10.3.1, veredito NAS | 3 testes com veredito automático e evidência | 6–10 d |
| **F4** Interfuncionamento 3G↔4G | Não IPv6 | `gn_mme` (servidor e cliente), mapeamento de identidades, RAU com identidade mapeada, UE Capability Enquiry; testes 9.2.3.3.1, 9.2.2.1.10, 9.2.3.3.5a | TAU 3G→4G com SGSN Context aceito pelo MME; RAU 4G→3G; 3 testes automáticos | 12–20 d |
| **F5** Reseleção inter-RAT | Não IPv6 | SIB19, prioridade dedicada, `cellctl.set_power` calibrado, CELL_PCH + paging; testes 6.2.3.13, 6.2.3.31, 6.2.3.4 | 3 testes com reseleção observada (TAU na Cell 1) dentro do tempo | 15–25 d |
| **F6** Produto | comum | template PDF "Ato 7971 – Seção 3", execução em sequência dos 29 itens, manual de bancada, regressão | relatório completo de 2 aparelhos diferentes, repetido 3× com o mesmo resultado | 5–8 d |

Ordem e dependências: F0 → F1 → (F2 ∥ F3) → F4 → F5 → F6. F1 já entrega valor sozinha (os
itens 3.4, 3.5 e 3.6.3 cobrem a maior parte do Ato). Os itens 3G de reseleção ficam no fim
porque são os de maior risco.

---

## 8. Testes de validação

A validação mostra que **o testador está certo**: aprova o que deve aprovar e reprova o que deve
reprovar, pelo motivo certo. São três níveis.

### 8.1 Nível 1 — unitários (pytest, sem hardware, rodam em CI)

| ID | Componente | Teste | Critério |
|---|---|---|---|
| VAL-U-01 | `sendmsgs_movel` | cada pacote V6LC é comparado byte a byte com o golden (`tests/golden/v6lc_*.bin`) gerado a partir das tabelas do IPv6 Ready | igualdade; ponteiros esperados (0x28, 0x30, 0x32, 0x04) calculados e conferidos |
| VAL-U-02 | veredito IPv6 | para cada teste, capturas sintéticas de resposta correta / errada / ausente | APROVADO / REPROVADO / REPROVADO com o motivo certo |
| VAL-U-03 | `gtp1c` | ida e volta (encode → decode) de todas as mensagens Gn usadas + decodificação por `tshark` (dissector GTP do Wireshark) sem *malformed* | campos iguais; 0 erros de dissector |
| VAL-U-04 | `gtp1c` × Open5GS | decodificar mensagens geradas pelo `lib/gtp/v1` do Open5GS (capturadas em VAL-I) e o inverso | decodificação sem erro nos dois sentidos |
| VAL-U-05 | mapeamento GUTI ⇄ RAI/P-TMSI | exemplos do TS 23.003 §2.8.2 + comparação com `guti_to_rai_ptmsi()` do Open5GS (vetores tirados do C) | bit-exato |
| VAL-U-06 | SIB19 / UTRAN Mobility Information | ASN.1 UPER (asn1tools, 25.331) ida e volta + decodificação pelo Wireshark (GSMTAP) | sem erro; valores iguais aos da tabela do teste |
| VAL-U-07 | UEA1 (f8) | vetores de teste oficiais do TS 35.203/35.204 | todos iguais |
| VAL-U-08 | `subscribers_mongo` | Mongo de teste: leitura de K/OPc, incremento atômico de SQN, resync por AUTS | SQN nunca regride; resync recupera |
| VAL-U-09 | veredito NAS (3.3) | pcaps reais de referência (gravados na F0/F3/F4) com o resultado esperado anotado à mão | veredito igual ao anotado |
| VAL-U-10 | relatório | gerar PDF a partir de resultados fictícios de todos os 29 itens | PDF abre; todos os itens presentes; anexos referenciados |

### 8.2 Nível 2 — integração emulada (sem RF; contêiner/netns, como o `emulacao/` do AutoBECR6)

| ID | Cenário | Critério |
|---|---|---|
| VAL-I-01 | srsENB + srsUE (ZMQ) + Open5GS; NUT = Linux do srsUE (netns `ue1`). Roda a suíte V6LC inteira | 13/13 APROVADO (o Linux é IPv6 Ready); duração registrada |
| VAL-I-02 | **controles negativos**: o mesmo cenário com o NUT "estragado": (a) `ip6tables -A INPUT -p icmpv6 --icmpv6-type echo-request -j DROP`; (b) `net.ipv6.conf.all.disable_ipv6=1` depois do attach; (c) NUT falso em scapy que responde a tudo, inclusive a NH=59 e a fragmentos inválidos | cada teste afetado vira REPROVADO com o motivo certo; nenhum falso APROVADO |
| VAL-I-03 | ETSI no srsUE: PDN IPv4v6, IID do NAS × link-local do RS | 6/6 APROVADO; trocar o IID no SMF (patch de teste) → 7003/7024/7030 REPROVADO |
| VAL-I-04 | srsUE com `apn_protocol = ipv4` | 10.5.1 (critério PDN type) REPROVADO "terminal só IPv4" |
| VAL-I-05 | `test_hooks` do MME: reject de PDN com causa configurada; reject de attach #8 | srsUE recebe a causa configurada (pcap) |
| VAL-I-06 | `rx-trigger` → Gx RAR → bearer dedicado modificado no srsUE | MODIFY EPS BEARER CONTEXT REQUEST/ACCEPT no pcap |
| VAL-I-07 | **Gn MME → nosso SGSN**: caso de teste C no framework de testes do Open5GS (`tests/`, UE e eNB simulados) que envia TAU com GUTI mapeado; o MME pede o contexto ao `gn_mme.py` | MME aceita o TAU; K'ASME derivado; ACK recebido pelo SGSN |
| VAL-I-08 | **Gn nosso SGSN → MME**: o UE simulado faz attach LTE; o `gn_mme.py` (cliente) pede o contexto com P-TMSI/RAI mapeados do GUTI | MME responde com IMSI, MM Context e PDN; Acknowledge fecha a transação |
| VAL-I-09 | **Gn → SMF (GGSN)**: `gn_ggsn.py` cria PDP IPv4v6 + GTP-U; um "UE" de teste no outro lado do túnel manda RS | recebe RA com o /64; ping6 TN1 ⇄ "UE" passa pelo UPF |
| VAL-I-10 | orquestrador completo com operador automático (padrão `emulacao/operador.py`): os 29 itens em sequência no emulado; os que precisam de RF aparecem como "não aplicável no emulado" | execução termina sem travar; PDF gerado |

### 8.3 Nível 3 — bancada RF (caixa blindada, celular real)

| ID | Verificação | Critério |
|---|---|---|
| VAL-B-01 | pré-checagem de segurança (antes de cada sessão): blindagem ≥ 30 dB (`shield_test.py`), atenuação medida, PLMN 001-01 | bloqueia a execução se falhar |
| VAL-B-02 | auto-teste das células: 3G (PSC 64 achado pelo RX, como no M3) e 4G (celular vê PLMN 001-01 e RSRP no `dumpsys`) | as duas visíveis antes de qualquer teste |
| VAL-B-03 | calibração de potência: varrer `set_power` e ler RSRP/RSCP no celular | curva monotônica; erro ≤ 3 dB para os níveis T1 dos testes |
| VAL-B-04 | **aparelho de referência** (celular homologado conhecido): rodar a suíte | resultado igual ao esperado e estável em **3 execuções** |
| VAL-B-05 | **aparelho de controle negativo** (ex.: APN configurada só IPv4, ou celular antigo sem IPv6) | 10.5.1 e 3.4/3.5 REPROVADO |
| VAL-B-06 | robustez: 4 h de execução contínua da suíte V6LC em 4G e 1 h em 3G | sem underflow de TX, sem perda do PDP, sem resultado INCONCLUSIVO por falha da bancada |
| VAL-B-07 | reseleção (F5): repetir 6.2.3.13/31 10× | ≥ 9/10 reselecionam no tempo; falhas atribuídas (log) |
| VAL-B-08 | rastreabilidade: cada resultado tem pcap, log do responder/srsENB/MME, versão do software (git hash) e configuração das células | conferido no PDF |

Regra do projeto (já usada no 3G): **nenhuma função nova entra sem o seu teste de nível 1**, e
nenhum item do Ato é declarado "pronto" sem VAL-I (quando emulável) e VAL-B-04/05.

---

## 9. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| LTE instável no SDR | bloqueia F1/F3–F5 em celular real | B210; teste do Pluto com Tezuka na F0; F1 segue no emulado enquanto isso |
| Android filtra ICMPv6 de entrada | 3.4 inteiro inconclusivo no aparelho | medir na F1; aparelho com root; testar módulos pela interface própria; declarar (Ato 5.1) |
| Gatilho de PDN adicional (10.5.1/10.5.3) depende do aparelho | inconclusivo | 3 métodos (ims, dun, APN via adb); critério de PDN type no attach sempre avaliado |
| *Test mode* (10.3.1) recusado | desvio | TFT verificado por tráfego real |
| CELL_PCH + paging (6.2.3.4) mais trabalhoso que o previsto | atraso da F5 | deixar por último; os itens b e c não dependem dele |
| Celular sem a combinação de bandas (UMTS V + banda LTE do B210) | não testa inter-RAT | escolher a banda LTE pelo aparelho (B210 cobre 70 MHz–6 GHz); checar `dumpsys` das bandas |
| SQN dessincroniza entre cores | falhas de AKA | SQN único no Mongo (`subscribers_mongo`) |
| Contexto EPS no USIM (EF_EPSNSC) inexistente no SIM programável | pré-condição do 9.2.3.3.1 | conferir os arquivos com pySim; senão o aparelho guarda na NV, o que é aceitável |
| Desempenho do FACH (≈ 12 kbit/s) | testes lentos no 3G | janelas maiores; DCH/HSDPA fora do escopo deste plano |

---

## 10. Próximos passos imediatos
1. **F0:** decidir o SDR da 4G (B210) ou fazer o teste de 1 dia do Pluto com Tezuka + srsENB.
2. Cadastrar o SIM programável no HSS do Open5GS com os mesmos K/OPc do `build/sim_subscribers.csv`.
3. Medir no celular: `ping6` de entrada pela rede (4G emulado não serve; usar o real assim que o
   LTE subir). Isso decide o risco nº 2.
4. Criar `ato7971/` como repositório git (sem `referencias/3gpp`, que tem 270 MB) e o esqueleto
   `AutoBECR6/rfc_scripts_movel/` com o VAL-U-01.
