# Poker Arena

Jogo de Texas Hold'em No-Limit para treinar contra bots de várias dificuldades, em várias mesas ao mesmo tempo. O repositório também reúne o treino da IA que joga nos níveis mais altos.

> **Status:** já dá para jogar em uma mesa no navegador contra bots fácil e médio (M1 e M2); várias mesas vêm a seguir. O andamento está nas [issues](../../issues) e nos [milestones](../../milestones).

Somente fichas fictícias. Não há dinheiro real nem integração com salas de poker.

## Objetivos

- Mesas de cash game heads-up e 6-max
- Várias mesas simultâneas, adicionadas e removidas durante a sessão
- Bots em quatro níveis de dificuldade
- Arena para medir a força de cada bot
- Treino de IA por auto-jogo (CFR e Deep CFR)

## Níveis dos bots

| Nível | Técnica |
|---|---|
| Fácil | Regras simples, com erros propositais |
| Médio | Monte Carlo, *pot odds* e posição na mesa |
| Difícil | MCCFR com abstração de cartas e de apostas |
| Expert | Deep CFR (redes neurais em PyTorch) |

## Por que CFR

O poker é um jogo de informação imperfeita: não se veem as cartas do adversário. O aprendizado por reforço comum tende a produzir estratégias exploráveis. O CFR (*Counterfactual Regret Minimization*) aprende por auto-jogo, acumulando o arrependimento de cada decisão, e em jogos de dois jogadores e soma zero a estratégia média converge para o equilíbrio de Nash. Com mais de dois jogadores essa garantia não existe, e por isso o treino começa em heads-up.

## Arquitetura planejada

```
engine/    regras do jogo, usadas pelo app e pelo treino (Python)
bots/      os níveis de dificuldade
training/  CFR e Deep CFR
eval/      arena de bot contra bot e métricas
server/    mesas simultâneas (FastAPI + WebSocket)
web/       interface (React + TypeScript)
models/    modelos treinados (fora do Git)
```

O motor de regras é único: o que o jogador enfrenta na mesa é o mesmo que a IA usa no treino.

## Roteiro

| Milestone | Entrega |
|---|---|
| M1 · Motor do jogo | Regras completas e testadas |
| M2 · Mesa jogável | Uma mesa no navegador contra bots fácil e médio |
| M3 · Multi-mesas | Várias mesas simultâneas |
| M4 · Arena e avaliação | Medir a força dos bots |
| M5 · IA com MCCFR | Bot difícil |
| M6 · IA com Deep CFR | Bot expert |

## Como jogar

Precisa de Python 3.11+ e Node 24. Na pasta do projeto:

```bash
python -m venv .venv
.venv\Scripts\activate          # no Linux e macOS: source .venv/bin/activate
pip install -e .
npm --prefix web install
npm --prefix web run build
python -m server
```

Abra http://localhost:8000.

Para medir os bots um contra o outro: `python -m eval.arena`. Em uma execução com 2.000 mãos heads-up, o médio ganhou do fácil por 282 ± 107 bb/100.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

### Escolhas de regra

- Com o big blind all-in por menos que o blind, pagar ainda custa o big blind cheio.
- Um all-in menor que um aumento completo não reabre a ação para quem já agiu.
- Cada pote lateral é dividido separadamente; fichas ímpares saem uma a uma, a partir da esquerda do botão.

Nesses pontos o PokerKit se comporta de outra forma, e o teste de comparação trata essas diferenças.

## Referências

- Zinkevich et al. (2007), *Regret Minimization in Games with Incomplete Information*
- Lanctot et al. (2009), *Monte Carlo Sampling for Regret Minimization in Extensive Games*
- Brown et al. (2019), *Deep Counterfactual Regret Minimization*
- Brown e Sandholm (2019), *Superhuman AI for multiplayer poker*
- Ferramentas: [PokerKit](https://github.com/uoftcprg/pokerkit), [OpenSpiel](https://github.com/google-deepmind/open_spiel), [RLCard](https://github.com/datamllab/rlcard)
