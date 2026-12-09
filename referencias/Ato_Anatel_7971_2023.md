# Ato Anatel nº 7971, de 22 de junho de 2023 — seções aplicáveis a terminais móveis

Transcrição do texto fornecido pelo usuário (fonte: Boletim de Serviço Eletrônico da Anatel,
6/7/2023; obrigatório desde 08/01/2024). O texto oficial prevalece.

## 2. Referências normativas
- 2.1 3GPP TS 36.523-1 V16.11.0 (2021-12) — UE conformance, Part 1
- 2.2 ETSI TS 102 514 V2.1.1 (2008-02) — IPv6 Core Protocol; Requirements Catalogue
- 2.3 IPv6 READY CE Router Conformance Test Specification Rev 1.0.3
- 2.4 IPv6 READY Core Protocols Test Specification Rev 5.1.2
- 2.5 RFC 8200:2017 — IPv6 Specification
- 2.6 RFC 7084:2013 — Basic Requirements for IPv6 CE Routers

## 3. Terminais com interface destinada aos serviços móveis
3.1.1 Aplica-se a equipamentos com (a) interface aérea de serviço móvel, (b) função de terminal
3G e 4G, (c) comunicação IP.

3.2.1 (a) só 2G não abrangido; (b) 36.523-1, ETSI 102 514 e RFC 8200 aplicam-se a 3G e 4G;
(c) produto somente 3G: ETSI TS 102 514 e RFC 8200.

### 3.3 3GPP TS 36.523-1
| Item | Caso | Título |
|---|---|---|
| a | 6.2.3.4 | Inter-RAT cell reselection / From UTRA_CELL_PCH state to E-UTRA RRC_IDLE |
| b | 6.2.3.13 | Inter-RAT cell reselection / From UTRA_IDLE to E-UTRA RRC_IDLE according to RAT priority provided by dedicated signalling |
| c | 6.2.3.31 | Inter-RAT cell reselection / From UTRA_IDLE (low priority) to E-UTRA RRC_IDLE (high priority) according to RAT priority provided by dedicated signalling |
| d | 9.2.2.1.10 | UE initiated detach / Mapped security context |
| e | 9.2.3.3.1 | First Iu mode to S1 mode inter-system change after attach |
| f | 9.2.3.3.5a | Periodic Location Update |
| g | 10.3.1 | EPS bearer context modification / Success |
| h | 10.5.1 | UE requested PDN connectivity accepted by the network — **PDN tipo IPv4v6 ou IPv6; terminal só IPv4 não é aceito** |
| i | 10.5.3 | UE requested PDN connectivity not accepted |

3.3.1 Procedimentos: os do 36.523-1.

### 3.4 IPv6 READY Core Protocols 5.1.2 (Section 1: IPv6 Standard)
- 3.4.1 Grupo 1 (cabeçalho): V6LC.1.1.2, 1.1.4, 1.1.5, 1.1.6
- 3.4.2 Grupo 2 (extensões/opções): V6LC.1.2.1, 1.2.2, 1.2.3, 1.2.4, 1.2.5, 1.2.8 (exceto subitens G e H)
- 3.4.3 Grupo 3 (fragmentação): V6LC.1.3.1 (exceto partes C, D, E, F), 1.3.2 (exceto parte D), 1.3.3

### 3.5 ETSI TS 102 514
RQ_000_7001, 7002, 7003 (Configure Address), 7024 (Form Link-local Address),
7030 (Stateless Autoconfiguration), 7050 (Unicast Address). Procedimentos: os do 102 514.

### 3.6 Produtos com módulo
- 3.6.1 / 3.6.2 IPv6 no firmware do produto (total ou parcial): ensaios na íntegra.
- 3.6.3 Pilha IPv6 inteira no módulo homologado: declaração do fabricante +
  (a) "ping" no produto final em laboratório de terceira parte, ou (b) ensaios do item 3.4.

## 5. Disposições finais
5.1 Produto que não possa ser avaliado em IPv6: descrição técnica das limitações no relatório.
