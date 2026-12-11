# VoltLens — arquitetura profunda final

Projeto final de Deep Learning (grupo VoltLens, Neoenergia Pernambuco). É o Lab 2 refeito sobre a arquitetura **final** do sistema e corrigido a partir da devolutiva de 17/10/2026.

| Arquivo | O que é |
|---|---|
| [`ARQUITETURA.md`](ARQUITETURA.md) | Ficha de arquitetura (14 seções do guia), versão final |
| [`projeto_final.ipynb`](projeto_final.ipynb) | Notebook executado do zero, com as saídas visíveis. **Não contém nenhuma imagem** (nem foto, nem recorte, nem gráfico): só texto e tabelas. |
| [`metricas.json`](metricas.json) | Todas as métricas citadas aqui e na ficha, gravadas pela execução do notebook |
| [`rotulos/`](rotulos/) | Esquema, 300 fotos rotuladas (dupla às cegas), planilhas individuais e as amostras pendentes |
| [`modelos/`](modelos/) | Pesos do leitor de dígitos (`leitor.pt`), o split usado no treino dele e os resumos de treino |
| [`src/`](src/), [`ferramentas/`](ferramentas/) | Código usado pelo notebook e ferramentas de rotulagem |
| [`USO-DE-IA.md`](USO-DE-IA.md) | Registro obrigatório do uso de IA |

O treino dos modelos (detector de display e leitor) está no repositório do projeto. Este repositório **não retreina**: carrega os pesos, verifica e mede.

## 0. Devolutiva do Lab 2 → o que mudou

| Ponto da devolutiva | Onde está tratado |
|---|---|
| **Fotos do cliente no repositório (−30%)** | Este repositório não tem nenhuma foto, recorte ou imagem de cliente, nem no histórico. O `.gitignore` bloqueia `*.jpg`, `*.jpeg`, `*.png` e `*.html`. O notebook não contém nenhuma imagem: os diagramas (confiabilidade, cobertura × risco) estão em tabela. A página de rotulagem fica em `saidas/`, fora do git, e só aponta para as fotos no disco. O `notebooks/eda.ipynb` penalizado pertence ao repositório do projeto e não foi trazido para cá. |
| P0 Meta de confirmação defensável | V2 abaixo: 50% virou **cobertura**; o risco é o **falso confirmado**, com teto justificado pelo custo, e foi medido |
| A1 Tabelas a partir da execução final | Ficha e README citam `metricas.json` |
| A3 Recalls condicionais e denominador comum | Ficha, seção 3; notebook, célula A3 |
| C3/P1 Dupla sob a mesma versão do esquema | **Feito**: 60 fotos novas rotuladas às cegas por 3 pessoas sob a v2; κ multiclasse de 0,80 a 0,87 (C3) |
| C4/P1 Auditoria de identidade | IDs lidos como texto, medidores `A/B` decompostos, órfãs como desconhecidas e cobertura da prova (C4) |
| D1 Rede inteira aleatória | Feito: o leitor é treinado do zero, então toda a rede é aleatória |
| D2 Repetir o lote em eval | Feito, com consistência da BatchNorm verificada |
| E1 log(T) e incerteza | T otimizado como log T; ECE com IC 95% por bootstrap |
| E2 Curva da decisão final | Curva de **Leitura confirmada**, com o leitor de dígitos, sobre gabarito humano |
| V3 Contrato único | Rótulo visual × comparação com registro (V3) |
| V4/P1 Transcrever zeros e mostrar divergências reais | **Feito numa amostra**: 59 zeros transcritos por 3 pessoas; 14 divergências reais, 9 delas achadas pelo pipeline com a leitura certa, e casos ponta a ponta (V4) |
| P2 Reprodução | Versões impressas no notebook e em `requirements.txt`; seção "Como reproduzir" |
| Bônus (curva de dados) | Feito para a triagem |

## Como reproduzir

1. Coloque os dados do cliente fora do repositório, com esta estrutura: `DADOS/raw_images/<lote>/`, `DADOS/display_crops/<lote>/` (recortes e `manifest.csv` gerados pelo detector do projeto), `DADOS/sheets/` (os 4 CSVs) e `DADOS/review/` (conferência manual).
2. Instale as dependências: `pip install -r requirements.txt`.
3. Ajuste `DADOS` na primeira célula de `projeto_final.ipynb` e use **Reiniciar e executar tudo**. Leva ≈ 10 min com GPU.
4. Para as pendências de rotulagem: `python ferramentas/pagina_rotulagem.py --dados <DADOS>` gera `saidas/rotulagem.html`, uma página com as três tarefas (ver [`rotulos/esquema.md`](rotulos/esquema.md)). As amostras já estão versionadas; `ferramentas/amostrar_novas.py` as recria.

## Parte comum

### A. Ficha
Ver [`ARQUITETURA.md`](ARQUITETURA.md). Em resumo: detector de display (Faster R-CNN) → recorte → **leitor CNN + BiLSTM** (6 posições × 10 dígitos e uma cabeça de ilegibilidade) → regras. Toda escolha tem uma alternativa descartada e um número. A comparação com o valor digitado e o status final são regras, não redes.

### B. O modelo profundo
O leitor de dígitos (`src/leitor.py`). Entrada (1, 1, 48, 160) → CNN (1, 384, 1, 40) → BiLSTM (1, 40, 384) → dígitos (1, 6, 10) e ilegível (1,). A tabela camada a camada está no notebook (B1).

| Configuração | Totais | Treináveis |
|---|--:|--:|
| Ajuste fino (a usada: treino do zero) | 6.329.597 | 6.329.597 |
| Extração (CNN congelada) | 6.329.597 | 2.712.637 |

Por bloco: CNN 3.616.960 · BiLSTM 1.775.616 · cabeça de dígitos 921.660 · cabeça de ilegível 15.361.

**B3.** Dígitos: softmax por posição + `CrossEntropyLoss`. Dentro de uma posição as classes são exclusivas: `PSP_EXTRATLEITIMPL_200526_0352_20000000008802980093_000.jpg` mostra 5019 → [0,0,5,0,1,9]. Ilegível: sigmoide + `BCEWithLogitsLoss`. É binária e não é uma 11ª classe, porque a ilegibilidade é do display inteiro (`PSP_EXTRATLEITIMPL_210526_0335_20000000016202971325_000.jpg`). A perda sempre recebe logits.

### C. Rótulos e partição

**C1 e C2.** Esquema em [`rotulos/esquema.md`](rotulos/esquema.md): v2, com dois exemplos-limite por classe e o histórico de mudanças; a versão do projeto final acrescenta a transcrição da leitura. São três bases humanas:

| Base | Fotos | Rótulo | Uso |
|---|--:|---|---|
| `rotulos/rotulos.csv` | 300 (75 por lote) | classe legível / ilegível / não-medidor | triagem; r1 do produto |
| conferência `review_train_*` | 998 | leitura vista ou ilegível | treino do leitor (cabeça de ilegível e rótulos limpos) |
| conferência `review.csv` | 200 (45–55 por lote) | leitura vista ou ilegível | **gabarito de teste** (96 legíveis, 104 ilegíveis) |

Onde as bases se cruzam (30 fotos), a classe e a conferência concordam em 23.

| 300 rótulos | legível | ilegível | não-medidor |
|---|--:|--:|--:|
| treino (20/05 + 21/05) | 69 | 73 | 8 |
| validação (22/05) | 35 | 37 | 3 |
| teste (03/07) | 40 | 30 | 5 |

**C3. Kappa de Cohen**

| Comparação | n | Concordância | κ legível | κ ilegível | κ não-medidor | κ multiclasse |
|---|--:|--:|--:|--:|--:|--:|
| Lucas Mendes × Lucas Rafael (v1) | 300 | 0,750 | 0,575 | 0,514 | 0,737 | 0,562 |
| idem, 50 sorteadas | 50 | 0,700 | 0,540 | 0,419 | 0,545 | 0,487 |
| Kevin (v2) × Lucas Rafael (v1) | 300 | 0,917 | 0,831 | 0,826 | 1,000 | 0,841 |
| Kevin (v2) × Lucas Mendes (v1) | 300 | 0,747 | 0,552 | 0,500 | 0,737 | 0,545 |
| **Felipe × Helder (v2, 60 novas)** | 60 | 0,933 | 0,859 | 0,853 | 1,000 | **0,866** |
| **Felipe × Lucas Mendes (v2, 60 novas)** | 60 | 0,900 | 0,828 | 0,789 | 0,659 | **0,802** |
| **Helder × Lucas Mendes (v2, 60 novas)** | 60 | 0,933 | 0,897 | 0,860 | 0,659 | **0,868** |

Com a v1, legível e ilegível ficaram abaixo de 0,6. O esquema foi reescrito (v2), e o que mudou está em `esquema.md`. As linhas do Kevin comparam protocolos diferentes, como a devolutiva apontou. Por isso o grupo fez a **dupla sob a mesma versão**: três pessoas rotularam às cegas, com a v2, uma amostra **nova** de 60 fotos (`rotulos/dupla_v2/`, 15 por lote, sorteadas entre fotos que ninguém do grupo tinha visto). **Todos os κ ficaram acima de 0,6** e o multiclasse foi de 0,80 a 0,87, contra 0,56 na v1: a reescrita do esquema resolveu a ambiguidade legível × ilegível. O κ de não-medidor (0,66) se apoia em só 2 fotos dessa classe. Quando as duas pessoas chamaram a foto de legível, a leitura transcrita foi idêntica em 91–94% dos casos. Por maioria, as 60 fotos ficaram em 36 legíveis, 22 ilegíveis e 2 não-medidor; 50 delas tiveram classe e leitura unânimes.

**C4. Partição e identidade.** IDs lidos como texto, medidores `A/B` decompostos e órfãs com medidor desconhecido.

| Conjunto (por lote) | Fotos | Leituras | Órfãs | Medidores identificados | Registros `A/B` | Cobertura da prova |
|---|--:|--:|--:|--:|--:|--:|
| treino (20/05 + 21/05) | 6.285 | 6.285 | 427 | 6.460 | 554 | 0,932 |
| validação (22/05) | 3.063 | 3.063 | 242 | 3.085 | 241 | 0,921 |
| teste (03/07) | 2.992 | 2.992 | 197 | 3.064 | 245 | 0,934 |

| Par | Leituras em comum | Medidores em comum |
|---|--:|--:|
| treino × validação | 0 | 0 |
| treino × teste | 0 | 0 |
| validação × teste | 0 | 0 |

A prova vale para as fotos identificadas (92–93%). Para as 866 órfãs o medidor é desconhecido e nada se afirma.

**O leitor é a exceção, declarada:** ele foi treinado no projeto com 80/10/10 **por foto**, e o grupo decidiu não retreinar. Medimos o efeito no gabarito: das 200 fotos de teste, **0** compartilham leitura com o treino, **0** compartilham medidor e **0** são órfãs. A ressalva que sobra é que o teste mistura lotes vistos no treino. A triagem segue a partição por lote.

### D. Sanidade e baseline

| Verificação | Resultado |
|---|---|
| D1: perda inicial, rede **inteira** aleatória (o leitor não tem extrator pré-treinado) | dígitos 2,301 contra ln 10 = 2,303 · ilegível 0,693 contra ln 2 = 0,693 |
| D2: sobreajuste de 16 recortes reais | 2,30 → 0,0000 em < 100 passos; **repetido em modo eval**: perda 0,0000 e 16/16 certas (BatchNorm consistente) |

**D3. Bloco profundo × baseline não profunda.** Mesmos conjuntos, mesma métrica.

| Modelo | Validação: exata contra o CSV | Validação: por dígito | Teste: exata (legíveis, humano) | Teste: por dígito |
|---|--:|--:|--:|--:|
| Leitor CNN + BiLSTM | 0,391 | 0,696 | **0,615** | **0,878** |
| HOG + regressão logística por posição | 0,001 | 0,331 | 0,000 | 0,330 |

A baseline acerta um dígito em cada três, o que é pouco mais que o zero à esquerda, e nunca a leitura inteira. Sem localizar cada dígito, um descritor global não separa as posições. O leitor não foi retreinado, então não há três sementes para ele.

As três sementes foram feitas na **triagem em modo extração**, a alternativa do Lab 2: F1 da decisão "legível × não", em fotos que nenhuma parte do sistema usou para treinar.

| Triagem | Validação F1 | Teste F1 | Não-legível que passou como legível (val) |
|---|--:|--:|--:|
| MobileNetV3-Small em extração + cabeça linear (3 sementes) | 0,744 ± 0,013 | 0,837 ± 0,027 | 0,279 ± 0,056 |
| Baseline: histograma + Laplaciano (LR) | 0,491 | 0,526 | 0,270 |
| **Pipeline final (sem recorte → não; P(ilegível) ≥ 0,5 → não)** | **0,857** | 0,824 | **0,189** |

Na validação, onde a escolha é feita, o pipeline final vence a MobileNet e deixa passar menos fotos ilegíveis, que é o erro caro. No teste os dois empatam dentro do desvio. Por isso o classificador separado saiu da arquitetura: ele custaria uma rede a mais sem ganho.

### E. Confiança e recusa

**E1.** A temperatura é ajustada na validação do leitor (601 fotos que não treinaram, com leitura no CSV, que o modelo não marcou como ilegíveis), otimizando **log T**. Resultado: **T = 1,50**.

| Conjunto | ECE antes | ECE depois | IC 95% depois |
|---|--:|--:|---|
| Validação (contra o CSV) | 0,095 | 0,069 | [0,047; 0,107] |
| Teste (legíveis, contra o humano, n = 96) | 0,125 | 0,120 | [0,091; 0,204] |

A temperatura melhora a validação, mas quase nada no teste, e com 96 fotos o intervalo é largo. O rótulo da validação é o CSV, que erra: o modelo parece mais confiante do que acerta, e isso empurra T para cima. T muda a escala da confiança, não a ordem das fotos. Por isso o ponto de operação usa a confiança bruta, na escala em que o projeto fixou τ.

**E2. Cobertura × risco da decisão final.** A curva completa (τ de 0,0 a 0,9) está em tabela no notebook, com uma coluna que marca se a meta é cumprida. Os valores abaixo são o cálculo direto contra o gabarito, antes da reconferência; com τ = 0,7, o falso confirmado corrigido é 1 de 43 = 2,3% (ver V2).

| τ | Aceitas | Cobertura das legíveis [IC 95%] | Erro de leitura entre as aceitas | Confirmadas | **Falso confirmado** [IC 95%] | Divergências (reais) |
|--:|--:|--:|--:|--:|--:|--:|
| **0,7** | 56 | **0,573** [0,47; 0,67] | 0,143 | 43 | **0,070** [0,00; 0,16] | 13 (8) |
| 0,9 | 30 | 0,312 [0,22; 0,41] | 0,033 | 28 | 0,000 | 2 (1) |

Os três status contra o gabarito humano, com τ = 0,7 (200 fotos de teste, antes da reconferência; nela, 2 dos 3 falsos confirmados eram erro do gabarito):

| Status \ verdade | ilegível | legível, CSV certo | legível, CSV errado |
|---|--:|--:|--:|
| Leitura confirmada | 0 | 40 | 3 |
| Divergência | 1 | 3 | 9 |
| Analista: leitura suspeita | 11 | 25 | 6 |
| Impedimento: ilegível | 92 | 5 | 5 |

**Divergências reais, ponta a ponta** (registrado no CSV → lido pelo modelo → visto pela pessoa): `…030726_0121_20000000007703010142_000`: 48797 → 9297 → 9297; `…200526_0352_00000000000211747107_000`: 17155 → 77155 → 77155; `…210526_0335_20000000000152968582_000`: 248379 → 240379 → 240379. A lista completa está no notebook (E2b).

## Parte específica — VoltLens

### V1. Três status → arquitetura
| Status | Sub-tarefas aprendidas | Regra |
|---|---|---|
| Leitura confirmada | display, dígitos, ilegível | não ilegível ∧ confiança ≥ τ ∧ tem registro ∧ lida == digitada |
| Divergência | display, dígitos, ilegível | não ilegível ∧ confiança ≥ τ ∧ tem registro ∧ lida ≠ digitada |
| Impedimento-inconclusivo | display, ilegível | sem display ∨ ilegível ∨ sem registro (órfã ou valor 0) |
| (analista) | dígitos | confiança < τ |

Foram comparadas duas versões, por estágios e ponta a ponta. A escolhida foi por **estágios**, porque não existe rótulo final para treinar a versão ponta a ponta (ver a ficha, seção 3).

### V2. A meta em número
"Assertividade em ao menos 50% das fotos legíveis" fica assim: **cobertura ≥ 50% das fotos legíveis com falso confirmado ≤ 5%**.

- **Os 50% são cobertura**, não precisão, como a devolutiva pediu: o sistema decide sozinho em pelo menos metade das fotos legíveis.
- **O risco é o falso confirmado**: uma *Leitura confirmada* errada vira fatura errada. Uma leitura errada que difere do CSV vira *Divergência* e custa só uma conferência, então não entra nesse risco.
- **Por que 5%.** Confirmar sozinho economiza uma conferência (custo c, cerca de 1 minuto de analista). Errar custa C: refaturamento, atendimento e reclamação. Confirmar sozinho só compensa se P(erro) × C < c, ou seja, P(erro) < c/C. Com a hipótese C ≈ 20 c, isso dá **5%**. Essa razão é hipótese do grupo `[EST]` e precisa ser negociada com a Neoenergia.

**Resultado: a meta é cumprida com τ = 0,7.**

- **Cobertura: 57% das legíveis** (IC 47–67%), acima dos 50% pedidos.
- **Falso confirmado: 2,3% (1 de 43)**, abaixo do teto de 5%.

O cálculo direto deu 7% (3 de 43). Nos 3 casos, modelo e CSV concordavam e só a conferência humana discordava. As três fotos foram **reconferidas por três pessoas**, e as três concordaram entre si:

| Foto | CSV | Modelo | Conferência antiga | Reconferência |
|---|--:|--:|--:|--:|
| `…030726_0121_20000000004153011394_000` | 179091 | 179091 | 11909 | **119091** — o modelo errou |
| `…030726_0121_20000000014653004086_000` | 18054 | 18054 | 48054 | **18054** — a conferência errou |
| `…210526_0335_20000000008002970527_000` | 999999 | 999999 | 99999 | **999999** — a conferência errou |

Há uma ressalva. Só foram reconferidas as fotos em que a conferência discordava do modelo, então um erro da conferência a favor do modelo não seria achado. As três leituras da reconferência foram cegas: a página de rotulagem não mostra o CSV nem a sugestão do modelo. Com τ = 0,9 o falso confirmado é 0, mas a cobertura cai para 31%. A troca se faz mudando o limiar τ (`TAU_OP` no notebook), sem retreinar.

### V3. Pareamento foto ↔ registro
**Contrato único:**
1. O **rótulo visual** (classe e leitura vista) depende só da foto e vale para qualquer foto, inclusive órfã. Por isso as 14 órfãs das 300 continuam rotuladas.
2. A **comparação com o registro** só existe para foto pareada por nome de arquivo idêntico. A foto órfã nunca vira Leitura confirmada nem Divergência; vai para *Impedimento-inconclusivo (sem registro)*.

| Medida | Valor |
|---|--:|
| Fotos (jpg) nos 4 lotes | 12.340 |
| Registros nos CSVs | 13.669 |
| Registros com foto / sem foto ("NA") | 11.474 / 2.195 |
| Registros cuja foto não existe · nomes duplicados | 0 · 0 |
| **Fotos órfãs** | **866 (7,0%)**: 208 em 20/05, 219 em 21/05, 242 em 22/05, 197 em 03/07 |
| Órfãs cujo id de leitura existe no CSV | 0, ou seja, são leituras inteiras sem linha, não fotos extras |
| Registros com medidor composto `A/B` | 1.316 |

Há 14 órfãs entre as 300 rotuladas, nenhuma entre as conferidas e nenhuma no teste.

### V4. Os zeros como teste difícil
Há 347 leituras registradas como 0. Delas, 227 têm foto, e nenhuma treinou o leitor, porque o treino exclui leitura 0. Rodamos o pipeline final com τ = 0,7 nos zeros e num controle de 227 leituras diferentes de 0:

| Status | Zeros | Controle (≠ 0) |
|---|--:|--:|
| leitura aceita | 44 | 61 |
| leitura suspeita | 79 | 46 |
| ilegível | 75 | 77 |
| sem leitura (display não detectado) | 29 | 43 |

**32 zeros saem com leitura aceita diferente de 0**: são as candidatas a Divergência. Exemplos: `…220526_0408_20000000000452943942_000` registrado 0, lido 5273 (confiança 0,98); `…030726_0121_20000000000252995765_001` registrado 0, lido 2014 (0,97). **O pipeline chega lá:** um registro 0 com foto legível e leitura aceita cai em Divergência pela regra, sem nenhum caso especial.

**Transcrição humana.** Três pessoas transcreveram 59 zeros, as primeiras fotos da lista em ordem de nome, todas do lote 03/07. A amostra **não foi sorteada**. O acordo entre elas foi de 0,90, com κ multiclasse de 0,78 a 0,80. Pelo consenso:

| Verdade (humano) \ pipeline (τ = 0,7) | apontou divergência | leu 0 | suspeita | ilegível | sem leitura |
|---|--:|--:|--:|--:|--:|
| display mostra 0: **o registro estava certo** | 1 | 4 | 10 | 9 | 0 |
| display ≠ 0: **divergência real** | 10 | 0 | 3 | 1 | 0 |
| não legível | 0 | 0 | 1 | 12 | 8 |

- **O zero nem sempre é erro.** Em 24 das 38 fotos legíveis o display mostra mesmo 0, um medidor zerado ou trocado. Só 14 são divergência real.
- **Quando aponta divergência, o pipeline acerta:** 10 das 11 apontadas eram reais, e em 9 delas ele leu o mesmo número que as pessoas. Exemplos, ponta a ponta (registrado → modelo → humano): `…030726_0121_20000000000252995765_001`: 0 → 2014 → 2014; `…030726_0121_20000000009102983605_000`: 0 → 3417 → 3417; `…030726_0121_20000000011102990326_000`: 0 → 999999 → 999999.
- **Ele deixa passar 4 das 14**: 3 vão ao analista (suspeita) e 1 sai como ilegível. Nenhuma vira Leitura confirmada errada.
- O grupo **encerrou a transcrição em 59 fotos** (decisão do grupo). A amostra basta para mostrar divergências reais ponta a ponta e medir a precisão do que o pipeline aponta (10 de 11). As contagens não devem ser extrapoladas para os 227 zeros, porque a amostra é de um lote só e não foi sorteada.

### Bônus — curva de dados (triagem)
F1 "legível × não" na validação (MobileNetV3 em extração, 3 sementes): 50 rótulos → 0,712 ± 0,028; 100 → 0,743 ± 0,026; 135 → 0,733 ± 0,003. A curva satura perto de 100 rótulos. Rotular mais fotos de **classe** não compensa; o que compensa é rotular **leituras** (conferência), que é o que treina o bloco que mais perde (r3).

## Limitações

- **O leitor não foi retreinado com partição por lote** (decisão do grupo). O vazamento de identidade no gabarito é zero, mas o teste mistura lotes vistos no treino.
- O teste do leitor tem 200 fotos, 96 delas legíveis. Os intervalos são largos: no cálculo direto (3 de 43), o falso confirmado vai de 0 a 16%, e o valor corrigido (1 de 43) também se apoia em apenas 43 confirmadas.
- A validação do leitor tem só o CSV como rótulo, o que distorce a temperatura.
- O detector de display viu o lote 03/07 no treino; r1 foi medido nos outros três lotes.
- A latência da cascata em CPU é ≈ 1,4 h por lote de ≈ 3.100 fotos só com o display (≈ 3,9 h com o serial). O volume mensal do cliente não foi medido.
- A transcrição dos zeros foi encerrada em 59 de 227 fotos (decisão do grupo), todas do lote 03/07 e sem sorteio.
- Na reconferência, só as 3 fotos em que a conferência discordava do modelo foram revistas.
