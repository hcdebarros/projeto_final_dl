# Ficha de arquitetura — VoltLens (versão final)

> Todos os números desta ficha saem da execução de `projeto_final.ipynb` (gravados em `metricas.json`), salvo os marcados `[projeto]`, que vêm dos `summary.json` de treino do repositório do projeto (copiados em `modelos/`), e os marcados `[EST]`, que são estimativas com a origem declarada.

## 1. Decisão apoiada

| Pergunta | Resposta |
|---|---|
| Decisão | Para cada foto de leitura: **Leitura confirmada / Divergência / Impedimento-inconclusivo** |
| Unidade de análise | Uma foto pareada a um registro de leitura (nome de arquivo idêntico à coluna `Foto do medidor`) |
| Quem age | O analista, no painel web: confere divergências, leituras suspeitas e uma amostra das confirmadas |
| Erro mais caro | **Falso confirmado**: confirmar uma leitura errada vira fatura errada. Uma divergência falsa só custa uma conferência. |
| Onde roda | Em lote, depois da coleta, em CPU, sem GPU presumida |

## 2. Sub-tarefas

| Sub-tarefa | Aprendida ou regra? | Tipo | Saída | Ativação | Perda | Rótulo |
|---|---|---|---|---|---|---|
| Localizar o display | **Aprendida** (Faster R-CNN) | Detecção, 1 classe | caixa + score | softmax por proposta | entropia cruzada + Smooth L1 | caixas no CVAT (lote 03/07) + pseudo-rótulos |
| Ler os dígitos | **Aprendida** (bloco da parte B) | 6 posições fixas | 6 × 10 | softmax por posição | entropia cruzada por posição | CSV (ruidoso) + 1.000 conferidas à mão |
| Display ilegível? | **Aprendida** (cabeça do leitor) | Binária | P(ilegível) | sigmoide | BCE, só nas conferidas | "ilegível" da conferência |
| Leitura lida == digitada | **Regra** | Comparação | igual / diferente | — | — | — |
| Foto tem registro? | **Regra** | Pareamento por nome | sim / não | — | — | — |
| Status final | **Regra** | Tabela de decisão | status | — | — | — |

Regras sobre as saídas aprendidas, avaliadas nesta ordem:

| Status | Condição |
|---|---|
| Impedimento: sem leitura | o detector não achou o display |
| Impedimento: ilegível | P(ilegível) ≥ 0,5 |
| Analista: leitura suspeita | confiança da leitura < τ |
| Impedimento: sem registro | foto órfã ou registro com valor 0 |
| **Leitura confirmada** | leitura lida == leitura digitada |
| **Divergência** | leitura lida ≠ leitura digitada |

## 3. Pipeline

```
Estágios (escolhido):
foto ─► [detector de display] ─► recorte ─► [leitor: dígitos + ilegível] ─► regra(conf ≥ τ) ─► regra(== CSV) ─► status
Ponta a ponta (descartado):
(foto, valor digitado) ─► rede ─► status
```

**Escolha: estágios.** Não existe rótulo final (nenhuma decisão de analista registrada), então a versão ponta a ponta não tem alvo. Os estágios permitem rotular cada etapa e medir onde o erro acontece.

**Produto das taxas.** As taxas são condicionais, todas sobre o mesmo denominador, as fotos **legíveis**. τ = 0,7:

| Taxa | Definição | Valor | Origem |
|---|---|--:|---|
| r1 | P(detectar o display \| legível) | 0,990 | 104 legíveis rotuladas dos lotes 20/05, 21/05 e 22/05; o detector nunca viu esses lotes |
| r2 | P(não marcar ilegível \| legível, detectado) | 0,896 | 96 legíveis conferidas do teste |
| r3 | P(confiança ≥ τ \| legível, detectado, não ilegível) | 0,640 | idem |
| r4 | P(leitura certa \| aceita, legível) | 0,873 | idem |
| **r1·r2·r3** | cobertura das legíveis | **0,567** | produto |
| **r1·r2·r3·r4** | legíveis lidas certo, sem humano | **0,495** | produto |

Com τ = 0,9: r3 = 0,349 e r4 = 0,967, o que dá cobertura de 0,309 e 0,299 das legíveis lidas certo. O estágio que mais perde é r3, a recusa por confiança baixa. É uma perda escolhida: o leitor prefere mandar ao analista a arriscar.

## 4. Contrato de entrada

| Modelo | Tamanho | Proporção | Normalização | Canais |
|---|---|---|---|---|
| Detector de display | foto 480 × 360, redimensionada pelo modelo para lado menor 480, maior ≤ 640 | mantida | média/desvio ImageNet (interna ao Faster R-CNN) | RGB |
| Leitor (parte B) | recorte do display + 10% de margem → **48 × 160** | esticada | por imagem: (x − média) / desvio | cinza |

O recorte é feito na foto **original colorida** e só então convertido para cinza. A normalização por imagem compensa o brilho, que varia muito entre fotos. 48 px de altura deixam cada dígito com cerca de 30 px.

## 5. Espinha dorsal

| Bloco | Escolhida | Descartada | Motivo, com número |
|---|---|---|---|
| Leitor | **CNN estilo VGG + BiLSTM de 2 camadas, do zero (6,33 M parâmetros)** | baseline HOG + regressão logística | leitura exata no teste: 0,615 contra 0,000; por dígito: 0,878 contra 0,330 |
| | | ResNet-18 pré-treinada como extrator | testada no projeto, não melhorou `[projeto]`. Dígitos de 7 segmentos em 48 × 160 não se parecem com o ImageNet. |
| | | EasyOCR pré-treinado | 3% de acerto `[projeto]` |
| Triagem legível × não | **detector + cabeça de ilegibilidade do leitor (0 parâmetros a mais)** | MobileNetV3-Small em extração + cabeça linear (Lab 2) | F1 legível × não na validação: 0,857 contra 0,744 ± 0,013. Não-legível que passa como legível: 0,189 contra 0,279. |
| Detector | Faster R-CNN ResNet50-FPN v2, COCO (43,3 M) | YOLO (Ultralytics) | licença AGPL-3.0; torchvision é BSD |

## 6. Cabeças

| Cabeça | Nº saídas | Ativação | Perda | Classes exclusivas? Por quê |
|---|--:|---|---|---|
| Dígitos | 6 × 10 | softmax por posição (só na inferência) | `CrossEntropyLoss` por posição, sobre logits | **Sim, dentro da posição.** Exemplo: `PSP_EXTRATLEITIMPL_200526_0352_20000000008802980093_000.jpg`, lida como 5019 → alvo [0,0,5,0,1,9]; cada posição tem um único dígito. As 6 posições são independentes. |
| Ilegível | 1 | sigmoide (só na inferência) | `BCEWithLogitsLoss`, só nas conferidas | Binária. Não é uma 11ª classe por posição, porque a ilegibilidade é do display inteiro. A foto ilegível não tem alvo de dígito. Exemplo: `PSP_EXTRATLEITIMPL_210526_0335_20000000016202971325_000.jpg`. Usa `detach`: sem ele, os dígitos não saíam do platô inicial. |

**Por que posições fixas e não CTC.** O CSV traz a leitura sem os zeros à esquerda (`5019`), mas o display mostra `005019`. Com CTC, a rede ficou presa emitindo "vazio" por dezenas de épocas `[projeto]`. Com 6 posições fixas e o rótulo completado com zeros, o modelo converge, e 94% das leituras legíveis têm menos de 6 dígitos.

**Confiança da leitura** = a **menor** probabilidade entre as 6 posições.

## 7. Desbalanceamento

- **Legível × ilegível:** equilibrado. No teste conferido são 96 legíveis e 104 ilegíveis; nas 1.000 conferidas de treino, 47% são ilegíveis. A BCE não usa peso.
- **Dígitos:** o zero domina as posições da esquerda. É o que o display mostra, então não há correção.
- **Ruído de rótulo:** o CSV diverge do display em 24% das legíveis do teste (23 de 96). As 1.000 conferidas substituem o CSV e entram 3 vezes por época.
- **Triagem (300 rótulos + 60 novas da dupla v2, κ 0,80–0,87):** `nao_medidor` tem só 16 + 2 fotos. A decisão de negócio é binária (legível × não), o que evita métricas instáveis nessa classe.

## 8. Capacidade × rótulos

| | Valor |
|---|---|
| Rótulos do leitor | 7.689 recortes de treino com leitura do CSV, mais 1.000 conferidos à mão |
| Parâmetros (ajuste fino, a configuração usada) | **6.329.597 totais = 6.329.597 treináveis** |
| Parâmetros (extração: CNN congelada) | 6.329.597 totais, 2.712.637 treináveis |
| Estratégia | do zero, porque há milhares de rótulos e o pré-treino em ImageNet não ajudou `[projeto]`. Melhor época 16 de 40, escolhida na validação `[projeto]`. |
| Triagem (alternativa) | 135 rótulos: a curva de dados (50 → 100 → 135) satura em F1 ≈ 0,73–0,74. Rotular mais fotos de classe não mudaria a escolha. |

## 9. Confiança e recusa

- **Regra:** aceitar a leitura se confiança ≥ τ **e** P(ilegível) < 0,5; senão a foto vai ao analista (leitura suspeita) ou vira impedimento (ilegível).
- **Calibração:** T = 1,50, ajustado na validação do leitor otimizando log T, em 601 fotos não ilegíveis rotuladas pelo CSV. ECE na validação: 0,095 → 0,069. ECE no teste (legíveis, gabarito humano): 0,125 → 0,120, com IC 95% de [0,103; 0,220] para [0,091; 0,204]. O ganho não generaliza bem. Os rótulos de validação são o CSV ruidoso, que empurra T para cima. T muda a escala da confiança, não a ordem das fotos, por isso τ é aplicado à confiança bruta, a escala em que o projeto o definiu.
- **Meta:** "assertividade em 50% das fotos legíveis" → **cobertura ≥ 50% das legíveis com falso confirmado ≤ 5%** (Y = 5%, defendido pelo custo na seção V2 do README e ainda a validar com o cliente).

| τ (fixado pelo projeto) | Cobertura das legíveis | Erro de leitura entre as aceitas | Confirmadas | Falso confirmado |
|--:|--:|--:|--:|--:|
| **0,7** | **0,573** [0,47; 0,67] | 0,143 | 43 | **0,070** [0,00; 0,16] |
| 0,9 | 0,312 [0,22; 0,41] | 0,033 | 28 | 0,000 |

**Leitura da tabela.** Com τ = 0,7 a meta é cumprida: a cobertura é de 57% das legíveis. O falso confirmado medido foi de 7% (3 em 43), mas nos 3 casos o modelo e o CSV concordavam contra a conferência humana. As 3 fotos foram reconferidas por três pessoas: em 2 a conferência antiga tinha errado, e em 1 o modelo errou (119091 lido como 179091). Com a correção, o **falso confirmado é 1 de 43 = 2,3%**, abaixo do teto de 5%. Com τ = 0,9 o risco é zero, mas a cobertura cai para 31%. A maior parte dos erros de leitura (14%) não vira fatura errada: quando a leitura errada difere do CSV, ela vira Divergência e vai ao analista.

## 10. Aumento de dados (leitor, `[projeto]`)

| Transformação | Muda o rótulo? |
|---|---|
| Rotação ±3°, cisalhamento 5°, translação até 8%, escala 0,9–1,08 | Não: imita a caixa do detector deslocada |
| Brilho e contraste ±50% | Não |
| Desfoque gaussiano σ ≤ 1,5 (p = 0,3) | Não nessa intensidade. Mais forte transformaria legível em ilegível, e por isso foi limitado. |
| Espelhamento — **proibido** | Sim: dígito espelhado |
| Recorte aleatório agressivo — **proibido** | Pode cortar um dígito |

## 11. Partição

| Bloco | Partição | Prova |
|---|---|---|
| Triagem (300 rótulos) | **por lote**: treino 20/05 + 21/05, validação 22/05, teste 03/07 | 0 leituras e 0 medidores identificados em comum, com IDs lidos como texto e os 1.316 medidores compostos `A/B` decompostos. 866 fotos órfãs (7%) têm medidor desconhecido: a prova cobre 92–93% das fotos de cada conjunto. |
| Leitor | **herdada do projeto: 80/10/10 por foto** (7.689 / 960 / 960) | Desvio da regra do enunciado, declarado. Medido: das 200 fotos conferidas do teste, **0** têm a mesma leitura no treino, **0** têm o mesmo medidor e **0** são órfãs. O sorteio não vazou identidade para o gabarito. |
| Gabarito de teste | 200 fotos de `review.csv`, todas no split de teste | Nenhuma treinou o leitor nem ajustou T ou τ |

O detector de display foi treinado com caixas do lote 03/07. Por isso r1 é medido nos outros três lotes.

## 12. Sanidade

| Verificação | Resultado |
|---|---|
| Formas | (1, 1, 48, 160) → CNN (1, 384, 1, 40) → BiLSTM (1, 40, 384) → dígitos (1, 6, 10) e ilegível (1,) |
| D1: perda inicial, rede **inteira** aleatória | dígitos 2,301 contra ln 10 = 2,303 · ilegível 0,693 contra ln 2 = 0,693 |
| D2: sobreajuste de 16 recortes reais | 2,30 → 0,0000 em menos de 100 passos; **em modo eval**: perda 0,0000 e 16/16 certas, ou seja, a BatchNorm é consistente |
| D3: leitor × baseline | leitura exata: validação (CSV) 0,391 contra 0,001 · teste (humano) 0,615 contra 0,000 |
| D3b: triagem em extração, 3 sementes | MobileNetV3 0,744 ± 0,013 · baseline histograma + Laplaciano 0,491 · pipeline final 0,857 (F1 legível × não, validação) |

## 13. Implantação

| Item | Valor |
|---|---|
| Volume | ≈ 3.100 fotos por lote (12.340 nos 4 lotes recebidos). O volume mensal com o cliente não foi medido. |
| Latência em CPU, 4 threads | leitor: p50 11 ms, p95 14 ms · detector de display: p50 1,6 s, p95 1,7 s · detector de serial: p50 2,7 s |
| Lote de 3.100 fotos em CPU | ≈ 1,4 h só com o display; ≈ 3,9 h com o serial. Roda em lote, à noite. GPU é opcional. |
| Saída | `readings.csv` → Supabase → painel web |
| Exportação | ONNX não foi feito (fica no item 14) |
| Licenças | PyTorch/torchvision BSD, pesos COCO e ImageNet do torchvision; sem YOLO/AGPL |

## 14. O que decidimos não fazer

- **Rede ponta a ponta (foto → status):** não há rótulo final.
- **Rede para comparar valores:** a comparação é uma regra determinística.
- **Classificador de triagem separado (MobileNetV3, Lab 2):** a cabeça de ilegibilidade do leitor, somada à ausência de detecção, triou melhor (0,857 contra 0,744 de F1 na validação) e não custa uma rede a mais.
- **Retreinar o leitor com partição por lote:** decisão do grupo nesta entrega. O vazamento medido no gabarito é zero (seção 11), mas o teste mistura lotes vistos no treino. É o primeiro item a refazer.
- **Retreino automático com as correções do painel:** uma correção errada contaminaria o modelo; as decisões ficam gravadas para um treino manual.
- **ONNX:** a paridade < 1e-4 não foi verificada.
