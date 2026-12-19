# Poker Arena

[![CI](https://github.com/nilberthsouza/poker-arena/actions/workflows/ci.yml/badge.svg)](https://github.com/nilberthsouza/poker-arena/actions/workflows/ci.yml)

Texas Hold'em No-Limit para jogar no navegador contra bots, e um laboratório para treinar a IA que vai ocupar os níveis mais altos.

Somente fichas fictícias. Não há dinheiro real nem integração com salas de poker.

**[Documentação completa na wiki](https://github.com/nilberthsouza/poker-arena/wiki)**

## Situação

| Etapa | Entrega | Situação |
|---|---|---|
| M1 · Motor do jogo | Regras completas e testadas | pronto |
| M2 · Mesa jogável | Uma mesa contra bots fácil e médio | pronto |
| M3 · Multi-mesas | Várias mesas simultâneas | planejado |
| M4 · Arena e avaliação | Medir a força dos bots | planejado |
| M5 · IA com MCCFR | Bot difícil | planejado |
| M6 · IA com Deep CFR | Bot expert | planejado |

## Como jogar

Precisa de Python 3.11+ e Node 24.

```bash
git clone https://github.com/nilberthsouza/poker-arena
cd poker-arena
python -m venv .venv
.venv\Scripts\activate          # no Linux e macOS: source .venv/bin/activate
pip install -e .
npm --prefix web install
npm --prefix web run build
python -m server
```

Abra http://localhost:8000, escolha heads-up ou 6-max e a dificuldade.

## O que já tem

- Motor de No-Limit Hold'em para 2 a 10 jogadores, com all-ins e potes laterais
- Comparação com o [PokerKit](https://github.com/uoftcprg/pokerkit) em 20 mil mãos aleatórias
- Bot fácil (regras, com erros propositais) e médio (Monte Carlo, *pot odds* e posição)
- Mesa no navegador com controle de aposta, animações e histórico
- Arena heads-up: em 2.000 mãos, o médio ganhou do fácil por 282 ± 107 bb/100

## Estrutura

```
engine/    regras do jogo
bots/      níveis de dificuldade
eval/      arena de bot contra bot
server/    mesa (FastAPI + WebSocket)
web/       interface (React + TypeScript)
tests/     testes
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

Para a interface com recarga automática, deixe `python -m server` rodando e use `npm --prefix web run dev`.
