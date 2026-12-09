# Relatório de progresso — bancada de pré-ensaio IPv6 (Ato Anatel 7971, seção 3)

Data: 09/12/2026 · Referência: `docs/PLANO_DESENVOLVIMENTO.md` (fases F0–F6)

## 1. Resumo executivo

- **A célula 4G funciona no próprio Pluto, sem o B210.** Escrevemos um daemon (`plutod`) que roda
  dentro do Pluto e faz em software o papel do FPGA de um B210: mantém a transmissão contínua e
  marca o tempo de cada amostra. Também escrevemos um driver novo do srsENB (`rf_plutod`).
- **Os dois celulares de teste se registram na rede 4G com IPv4 e IPv6 e trafegam dados.** O
  ping6 funciona nos dois sentidos. O ping6 vindo da rede era o principal risco do plano, porque
  é nele que se apoiam os testes IPv6 Ready por injeção.
- **Os 13 testes IPv6 Ready do item 3.4 foram implementados e executados nos dois celulares:**
  - **G9 Plus:** 29 de 29 partes aprovadas;
  - **G9 Play:** 26 aprovadas e 3 reprovadas, todas no tempo de remontagem de fragmentos
    (V6LC.1.3.2);
  - os resultados foram confirmados por duas implementações independentes (§4B).
- **Os 6 requisitos ETSI TS 102 514 do item 3.5 também foram verificados nos dois aparelhos:
  6 de 6 aprovados.** Uma versão anterior deste relatório trazia 3 reprovações por engano (§4A).
- **Fases:**
  - **F0** (bancada 4G e fundação) **concluída** em 1 dia; a estimativa era de 3 a 5 dias;
  - **F1** (suíte IPv6 sobre 4G) **com os testes concluídos**: IPv6 Ready, ETSI e ping. Falta
    integrar ao AutoBECR6 (painel e PDF).
- **Compra de hardware:** o B210 (US$ 2,3–2,9 mil) deixa de ser necessário para a 4G. Só os
  testes de reseleção 3G↔4G precisam de um 2º rádio ao mesmo tempo, e para isso basta um
  2º Pluto (cerca de US$ 200).

## 2. Bancada em operação

![Bancada em operação](img/topologia_atual.png)

| Elemento | Situação |
|---|---|
| Rádio | Pluto Nano (firmware Tezuka) + `plutod`. Célula LTE na banda 3 (EARFCN 1750), 6 PRB, PLMN de teste 001-01 |
| eNodeB | srsENB 23.04 com o driver novo `rf_plutod` |
| Core | Open5GS: MME 001-01, HSS com 3 SIMs de teste, APNs `internet` e `phone`, PDN IPv4v6, prefixo `2001:db8:cafe::/48` |
| Celulares | Moto G9 Play (IMSI …003) e Moto G9 Plus (IMSI …001), na caixa blindada fechada, Wi-Fi desligado |
| Testador IPv6 | `ato7971/tester`: o PC faz o papel de TN1 e injeta pacotes crus na `ogstun`; evidência em pcap e JSON |
| Automação | MCP "bancada", com verificação do PC, do Pluto, dos celulares, da rede 4G e dos testes |

## 3. Marcos técnicos

### 3.1 Tempo real no Pluto (o bloqueio de novembro)
No LTE, o eNodeB tem cerca de 3 ms entre receber um subquadro e transmitir a resposta. Pelo
caminho comum (libiio pela USB) medimos:

| Caminho | Ida e volta | Perda de amostras | Serve para LTE? |
|---|---|---|---|
| USB direto, buffer 10 ms | 27 ms | nenhuma | não (lento) |
| USB direto, buffer 2–4 ms, com prioridade de tempo real | 2–7 ms | várias por segundo | não |
| **`plutod` na placa, blocos de 0,5 ms** | **antecedência mínima de ~2,0–2,2 ms** | **nenhuma em 60 s (540/540 marcadores)** | **sim** |

Problemas resolvidos no caminho:
- uma falha do driver de IIO do kernel com `write()` direto, contornada com a libiio estática para ARM;
- a calibração entre TX e RX, que passou a ser feita dentro do fluxo;
- o travamento de DMA por sobrecarga da CPU0;
- serviços do Tezuka que mexiam no AD9361.

### 3.2 Rede 4G e celulares
- PRACH, RAR e Msg3 (`rrcConnectionRequest`) decodificados. Antes, o Msg3 nunca chegava.
- Attach completo nos dois aparelhos, com **PDN IPv4v6**: o celular pede os dois tipos de endereço.
- SLAAC: cada aparelho forma o endereço global a partir do /64 anunciado pela rede.

| Conectividade (pela célula) | G9 Play | G9 Plus |
|---|---|---|
| ping4 / ping6 do celular para a rede | 3/3 · 3/3 (~30 ms) | 3/3 · 3/3 (~30 ms) |
| **ping6 da rede para o celular** | **3/3** | **3/3** |
| ping4 da rede para o celular | 0/3 (o Android descarta) | 0/3 |

## 4. Resultados dos testes IPv6 Ready (item 3.4 do Ato)

Os testes foram executados pela célula 4G do Pluto. O PC faz o papel de TN1 (`2001:db8:cafe::1`)
e injeta os pacotes pela `ogstun`. Para cada teste vale a execução mais recente; os pcaps e o
`resultado.json` estão em `ato7971/tester/resultados/`.

| Teste | O que verifica | Partes | G9 Play | G9 Plus |
|---|---|---|---|---|
| V6LC.1.1.2 | Traffic Class ≠ 0 | – | ✅ | ✅ |
| V6LC.1.1.4 | Flow Label ≠ 0 | A | ✅ | ✅ |
| V6LC.1.1.5 | Payload Length ímpar/par | A, C | ✅ ✅ | ✅ ✅ |
| V6LC.1.1.6 | Next Header 59 depois do cabeçalho IPv6 | A | ✅ | ✅ |
| V6LC.1.2.1 | Next Header 0 fora de posição → PP(1, 0x28) | – | ✅ | ✅ |
| V6LC.1.2.2 | Next Header 59 depois de extensão | A | ✅ | ✅ |
| V6LC.1.2.3 | NH desconhecido 144–252 (109 valores) / NH inesperado | A, B | ✅ ✅ | ✅ ✅ |
| V6LC.1.2.4 | Ordem de processamento dos cabeçalhos | A, B, C, D | ✅ ✅ ✅ ✅ | ✅ ✅ ✅ ✅ |
| V6LC.1.2.5 | Ordem das opções desconhecidas (C: destino link-local, modo B) | A, B, C | ✅ ✅ ✅ | ✅ ✅ ✅ |
| V6LC.1.2.8 | Opções do Destination Options (sem G e H) | A–F | ✅ ×6 | ✅ ×6 |
| V6LC.1.3.1 | Remontagem em ordem direta e inversa | A, B | ✅ ✅ | ✅ ✅ |
| **V6LC.1.3.2** | **Tempo de remontagem de 60 s** (sem a D) | A, B, C, E | **❌ ❌ ❌ ✅** | ✅ ✅ ✅ ✅ |
| V6LC.1.3.3 | Fragmento com M=1 e tamanho que não é múltiplo de 8 → PP(0, 0x04) | – | ✅ | ✅ |

✅ aprovado · ❌ reprovado

| Resumo (29 partes por aparelho) | Aprovadas | Reprovadas | Inconclusivas |
|---|---|---|---|
| **G9 Plus** (IMSI …001) | **29** | 0 | 0 |
| **G9 Play** (IMSI …003) | **26** | **3** (1.3.2 A, B, C) | 0 |

A parte 1.2.5 C vai para o endereço **link-local** do celular, que o UPF não encaminha. Ela foi
executada pelo **modo B** do testador: o pacote entra em GTP-U direto no túnel de descida do
celular no eNodeB, com o TEID descoberto por captura. Nesse papel, o TN1 usa o link-local do
roteador do PDN.

**Achado no G9 Play (V6LC.1.3.2):**
- **O que se vê:** o aparelho descarta os fragmentos e manda o *Time Exceeded* cerca de **10 s**
  depois do 1º fragmento. A RFC 8200 manda esperar 60 s. Por isso ele não remonta um datagrama
  cujos fragmentos chegam com 55 s de intervalo (parte A, "must").
- **Repetibilidade:** o comportamento se repetiu em 3 execuções, com o celular conectado e sem
  interferência do paging.
- **Controle positivo:** o G9 Plus, pelo mesmo caminho e na mesma bancada, se comporta conforme a
  norma (60 s). Isso indica que o achado é do aparelho, não da bancada.
- **Contradição a investigar:** o kernel do G9 Play informa `ip6frag_time = 60`. A causa provável
  está no caminho de dados do modem (offload de hardware no rmnet/IPA), mas isso ainda é hipótese.


## 4A. Resultados ETSI TS 102 514 (item 3.5 do Ato)

Verificação **passiva** durante uma nova ativação de PDN, forçada por modo avião. O testador captura
o S1AP (NAS em claro, porque a cifragem é EEA0), o GTP-U e a `ogstun`, e compara o que a rede enviou
com o que o celular fez.

| Requisito | O que exige | G9 Play | G9 Plus | Evidência |
|---|---|---|---|---|
| RQ_000_7001 | não usar SLAAC e DHCPv6 com estado ao mesmo tempo | ✅ | ✅ | 0 DHCPv6 Solicit/Request; SLAAC em uso |
| RQ_000_7002 | suportar SLAAC | ✅ | ✅ | 3 RS do celular; RA com o prefixo /64 (M=0, O=0); endereço global formado no prefixo |
| RQ_000_7003 | link-local com o IID fornecido pela rede | ✅ | ✅ | rede: IID `::7` / `::6` no PDN Address; os Router Solicitations saem de `fe80::7` / `fe80::6` |
| RQ_000_7024 | idem, na ativação do PDP/PDN | ✅ | ✅ | idem |
| RQ_000_7030 | idem, na autoconfiguração sem estado | ✅ | ✅ | idem |
| RQ_000_7050 | IID de 64 bits no endereço global | ✅ | ✅ | endereços globais /64 |

**Correção em relação à primeira versão deste relatório (7003, 7024 e 7030).**
- **O erro:** a primeira versão marcou os três como reprovados. O testador tinha comparado o IID
  da rede com o link-local que o Android mostra **depois**, na interface (aleatório, igual ao do
  endereço global).
- **Como foi encontrado:** a verificação cruzada com a segunda implementação (módulo `autobecc6`).
- **O que a captura mostra:** a autoconfiguração (os Router Solicitations do attach) é feita com o
  link-local formado a partir do IID da rede, que é o que o requisito pede.
- **Correções:** o critério passou a ser o endereço usado no ar, e o testador antigo foi aposentado.

## 4B. Verificação cruzada: duas implementações independentes

Os itens 3.4 e 3.5 foram executados por duas implementações escritas separadamente:
- o testador de laboratório (`ato7971/tester`);
- o módulo de dispositivos móveis da família, **`autobecc6`**, que é o produto. Ele tem interface
  web no mesmo padrão do módulo SIP, registro por produto e relatório PDF.

A comparação encontrou um defeito em cada lado, e os dois foram corrigidos:

| Divergência | Causa | Lado errado | Correção |
|---|---|---|---|
| ETSI 7003, 7024, 7030 | o testador olhou o link-local da interface Android, não o usado no ar (RS) | testador | critério = endereço usado na autoconfiguração; relatório corrigido |
| V6LC.1.2.4 D | o fragmento atômico (M=0) é citado no Parameter Problem **sem** o Fragment Header (ponteiro 0x32, caso previsto na norma) | `autobecc6` | aceita também a citação do pacote remontado |

**Resultado final, com as duas implementações concordando:**

| Aparelho | 3.4 IPv6 Ready (13) | 3.5 ETSI (6) |
|---|---|---|
| G9 Plus | 13/13 | 6/6 |
| G9 Play | 12/13 (1.3.2 reprovado: remontagem expira em ~10 s) | 6/6 |

Daqui em diante os ensaios rodam pelo `autobecc6` (interface web ou linha de comando, e ferramentas
`ipv6ready`/`etsi` do MCP). O testador de laboratório fica só como referência.

## 4C. Estabilidade da célula: autocorreção do `plutod`

- **O que aconteceu:** durante uma bateria, a thread de TX do Pluto ficou sem CPU por cerca de
  12 ms, o que causou underflow no DMA. Como efeito, o TX ficou atrasado em relação ao RX e os
  celulares perderam a célula por falha de rádio.
- **O que mudou:** o `plutod` lê os sinalizadores de underflow e overflow do DMA a cada 50 ms. Ao
  detectar um, recalibra com o fluxo rodando e reposiciona o contador de TX, sem alterar a base de
  tempo do srsENB.
- **Teste:** com pausas provocadas de 20 ms a cada 5 s, cada escorregamento real (~19,7 ms) foi
  medido e corrigido.

**Paging:** com 6 PRB ele falhava sempre. Agora funciona: as ocasiões de paging foram tiradas do
subquadro dos SIBs (`nB=2T`) e cada paging é repetido em 4 ciclos. Um celular em repouso
respondeu 10/10 pings vindos da rede (1ª resposta em 0,6 s).

## 5. Situação dos 29 itens do Ato

Legenda: ✅ executado na bancada · 🟡 parcial · ⬜ não iniciado. A natureza de cada item (IPv6,
misto ou não-IPv6) está explicada no plano, §1A.

| Item | Natureza | Situação | Observação |
|---|---|---|---|
| 3.4 IPv6 Ready (13 testes) | IPv6 | ✅ | G9 Plus: 29/29 · G9 Play: 26/29, com 3 reprovações no 1.3.2 (seção 4) |
| 3.5 ETSI 102 514 (6 requisitos) | IPv6 | ✅ | 6/6 aprovados nos dois aparelhos (seção 4A) |
| 3.6.3 a) ping | IPv6 | ✅ | ping6 nos dois sentidos, nos dois aparelhos |
| 3.3 h) 10.5.1 PDN aceita | misto | 🟡 | o critério eliminatório do Ato (PDN type IPv4v6) já foi observado no attach; falta o PDN adicional com bearer dedicado |
| 3.3 g) 10.3.1 modificação de bearer | misto | ⬜ | F3 |
| 3.3 i) 10.5.3 PDN recusada | não IPv6 | ⬜ | F3 |
| 3.3 d, e, f) 3G↔4G | não IPv6 | ⬜ | F4. A 3G e a 4G já funcionam separadamente; falta a interface Gn no core 3G |
| 3.3 a, b, c) reseleção | não IPv6 | ⬜ | F5. Precisa de dois rádios ao mesmo tempo (2º Pluto) |

## 6. Validação do próprio testador

- **Testes unitários sem rede (VAL-U-01):** cada pacote foi conferido byte a byte, e o campo
  apontado por cada ponteiro esperado (0x04, 0x28, 0x2A, 0x30, 0x32, 0x3A) foi conferido contra a
  norma. Todos passam.
Erros do próprio testador encontrados e corrigidos nas execuções reais:
- **Falso positivo nos testes de silêncio (1.1.6 e 1.2.2).** O tráfego de fundo dos apps (QUIC/TCP
  do Google e do Facebook) contava como resposta. Agora só contam os pacotes do celular
  destinados ao TN1.
- **Janela errada no 1.3.2.** Depois dos fragmentos atrasados, o teste não esperava o Echo Reply,
  porque a janela era contada a partir do início. Corrigido. O teste agora também confere o
  **tempo** do *Time Exceeded* (60 s ± tolerância).
- **pcaps sem cabeçalho global** numa execução. O gravador foi corrigido e os arquivos consertados.
- **Laço infinito no leitor GTP-U do modo B** (cabeçalho de extensão com comprimento zero).
  Corrigido e coberto por teste unitário.

Os testes unitários passaram de 6 para **8**: incluem o parser GTP-U e a busca do PDN Address no NAS.

**Discriminação:** no 1.3.2 os dois aparelhos deram resultados opostos pelo mesmo caminho. Isso
mostra, na prática, que o testador aprova o que é conforme e reprova o que não é. **Ainda falta**
o controle negativo planejado (VAL-I-04), com uma pilha propositalmente não conforme, para cobrir
os demais testes.

## 7. Pendências

| # | Pendência | Fase | Esforço |
|---|---|---|---|
| 1 | ~~Parte C do 1.2.5 (modo B)~~ **concluído** | F1 | — |
| 2 | ~~ETSI 102 514~~ **concluído** (6/6 nos dois aparelhos) | F1 | — |
| 3 | Módulo de dispositivos móveis `autobecc6` (padrão do módulo SIP): motor consolidado e interface web prontos; **falta validar a execução pela web e o PDF em LaTeX** | F1 | 1–2 d |
| 4 | Controle negativo do testador (VAL-I-04) | F1 | 1 d |
| 5 | Repetir a bateria 3 vezes em cada aparelho para confirmar a repetibilidade | F1 | 0,5 d |
| 6 | Sinalização 4G: 10.5.1 (PDN adicional + bearer dedicado), 10.5.3, 10.3.1 | F3 | 6–10 d |
| 7 | IPv6 na 3G (core 3G → SMF via Gn) e os testes 3G↔4G | F2/F4 | 20–32 d |
| 8 | 2º Pluto e reseleção 3G→4G (SIB19, prioridade dedicada, CELL_PCH) | F5 | 15–25 d |
| 9 | ~~Paging na célula de 6 PRB~~ **corrigido** | — | — |
| 10 | Investigar o 1.3.2 no G9 Play: remontagem de ~10 s apesar de `ip6frag_time = 60` (caminho do modem?) | F1 | 1 d |

## 8. Riscos

| Risco | Impacto | Situação / mitigação |
|---|---|---|
| CPU do Pluto em 50–99% (rede USB RNDIS) | perda de subquadros com tráfego alto | os testes IPv6 usam pouco tráfego. Se apertar: USB em modo NCM e amostras de 12 bits empacotadas |
| Travamento intermitente do DMA na partida do `plutod` | a célula não sobe | resolvido ao mover as threads para a CPU1; os blocos menores que 960 continuam instáveis e estão fora de uso |
| Paging com 6 PRB (só 4 CCEs) | um celular em repouso não recebia dados da rede | **corrigido** (nB=2T + repetição do paging, §4C) |
| Um único Pluto para a 3G e a 4G | não dá para ter as duas células ao mesmo tempo | só afeta a reseleção (F5). Mitigação: 2º Pluto (~US$ 200) |
| Limite do Android de 1 erro ICMPv6 por segundo | Parameter Problem perdidos | 1,2 s entre as partes; nas execuções não houve perda atribuível a isso |
| Android descarta ICMP **IPv4** de entrada | — | não afeta os testes IPv6 |
| Manutenção das alterações no srsRAN (`rf_plutod`, `rf_dev.h`) | atualizações do srsRAN | alterações pequenas e isoladas; versionar como patch |
| Contador SQN do SIM dividido entre o core 3G e o HSS 4G | falha de sincronia na autenticação | o Open5GS ressincroniza sozinho (AUTS); no plano, o HSS passa a ser a fonte única |
| Validade | — | é pré-ensaio. Não substitui o laboratório acreditado (desvios no plano, §6) |

## 9. Próximos passos

1. Validar a bateria completa pela interface web do `autobecc6` e o relatório PDF em LaTeX.
2. Trocar a senha padrão e criar os usuários dos operadores.
3. Controle negativo e repetibilidade (3×). Confirmar o achado do 1.3.2 (G9 Play) com um 3º aparelho.
4. F3: sinalização 4G (10.5.1, 10.5.3, 10.3.1).
5. Compra de um 2º Pluto para os testes de reseleção da F5.

## 10. Evidências

- Resultados por execução: `ato7971/tester/resultados/<data>_<serial>/` (`resultado.json` e um
  pcap por teste).
- Logs da rede: `lab/pluto4g/enb.log`, `enb_mac.pcap`, `open5gs/install/var/log/open5gs/*.log`.
- Texto dos testes da norma: `ato7971/tester/spec/V6LC_*.txt`.
