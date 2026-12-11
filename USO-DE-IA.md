# Uso de IA generativa neste laboratório

## Versão final (projeto final, dezembro de 2026)

Ferramenta usada por Helder Barros: Claude Code (Opus 5.5).

| Integrante | Ferramenta | O que pediu | O que aceitou | O que alterou, descartou ou manteve, e por quê |
|---|---|---|---|---|
| Helder Barros | Claude Code | Criar este repositório a partir da pasta `lab-02/` do commit `4976f63` do repositório do projeto | A cópia dos arquivos e o `.gitignore` (fotos, recortes, páginas HTML e `ids.csv` fora do git) | Mantido como veio. |
| Helder Barros | Claude Code | Refazer o Lab 2 sobre a arquitetura final, seguindo a devolutiva: notebook novo (`projeto_final.ipynb`) e módulos em `src/` | O notebook, `src/dados.py`, `src/inferencia.py` e `src/leitor.py` | **Descartado:** o `lab02.ipynb` (classificador MobileNet), substituído pelo notebook da arquitetura final. **Reescrito:** `gerar_ids.py` e `v3_v4.py` foram removidos e a lógica foi para `src/dados.py`, agora com IDs lidos como texto, medidores `A/B` separados e órfãs tratadas como desconhecidas (devolutiva, C4). **Alterado:** a primeira versão do notebook tinha 3 gráficos, que viraram tabelas e texto; com isso o `matplotlib` saiu do `requirements.txt`, porque não era mais necessário. **Mantido:** `kappa.py`, e `amostrar.py` com o nome `amostrar_300.py`. |
| José Kevin | Claude Code | Retreinar o leitor com partição por lote | — | **Interrompido:** o Claude começou a retreinar e paramos porque se continuássemos, as métricas seriam diferentes do projeto principal. Ficamos com o modelo do projeto e medimos o vazamento no gabarito: zero leituras, zero medidores e zero órfãs em comum com o treino. A limitação está declarada no README. |
| Felipe Salustiano | Claude Code | Calibrar a temperatura T do leitor | O ajuste de T só nas fotos não ilegíveis da validação (T = 1,50) |**Descartada:** a primeira calibração, que usava todas as fotos da validação, inclusive as que o modelo marca como ilegíveis. Numa foto ilegível, a leitura do CSV não é o que se vê na imagem, então ela não serve para calibrar a confiança da leitura. O ponto de operação continua na confiança bruta, na escala em que o projeto definiu τ. |
| Lucas Mendes | Claude Code | Reescrever `ARQUITETURA.md` e `README.md` com os números da execução final | O texto e as tabelas, conferidos contra `metricas.json` | **Meta alterada duas vezes:** a primeira versão trazia X = 80% (proposta do Claude); voltamos a X = 50% e, depois, reformulamos para "cobertura ≥ 50% das legíveis com falso confirmado ≤ 5%", separando cobertura e risco como pediu a devolutiva. **Hipótese corrigida:** o texto gerado supunha que os 3 falsos confirmados (3 de 43) eram erros de digitação da conferência humana, o que daria 0 de 43. A reconferência às cegas por três pessoas mostrou que em 2 casos a conferência tinha errado e em 1 o modelo errou (119091 lido como 179091). O número final ficou 1 de 43 = 2,3%. |
| Lucas Rafael | Claude Code | Copiar do projeto para `modelos/` os pesos do leitor (`leitor.pt`), a partição (`split_leitor.csv`) e os resumos de treino (`leitor_summary.json` e `detector_display_summary.json`) | A cópia: pesos, a partição (nome da foto, lote, conjunto e leitura) e as configurações e métricas de treino; nenhuma foto | Mantido como veio. |
| José Kevin | Claude Code | Gerar a página de rotulagem (`ferramentas/pagina_rotulagem.py`) e a amostragem de fotos novas (`ferramentas/amostrar_novas.py`) | O código | **Alterada duas vezes:** a primeira versão gerava uma página por pessoa e por amostra; virou uma página única com as três tarefas e o progresso salvo no navegador. Depois ganhou a opção `--embutir`, para enviar o HTML com as fotos ao grupo (o HTML fica fora do git). |
| Lucas Rafael | Claude Code | Incorporar os CSVs de rotulagem ao notebook: kappa por par, consenso por maioria, reconferência e zeros | O código (funções novas em `src/rotulos.py`) e as tabelas | **Plano ampliado:** a dupla v2 era para duas pessoas e foi feita por três, com kappa por par e consenso por maioria. Entrou uma tarefa nova, a reconferência das 3 fotos. **Plano reduzido:** a transcrição dos zeros era para as 227 fotos; o grupo decidiu parar em 59, e isso está declarado como limitação. |
| Felipe Salustiano, Helder Barros, Lucas Mendes | — | Rotularam às cegas as 60 fotos da dupla v2, as 3 fotos da reconferência e 59 zeros, na página de rotulagem | — | Não usaram IA generativa na rotulagem. A página não mostra o CSV nem a sugestão do modelo. |

## Declaração

Cada integrante é capaz de explicar qualquer parte do código entregue.



