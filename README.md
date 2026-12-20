# Poker Arena

[![CI](https://github.com/nilberthsouza/poker-arena/actions/workflows/ci.yml/badge.svg)](https://github.com/nilberthsouza/poker-arena/actions/workflows/ci.yml)

Texas Hold'em No-Limit para jogar no navegador contra bots, e um laboratório para treinar a IA que vai ocupar os níveis mais altos.

Somente fichas fictícias. Não há dinheiro real nem integração com salas de poker.

**[Baixar para Windows](https://nilberthsouza.github.io/poker-arena/)** · **[Documentação na wiki](https://github.com/nilberthsouza/poker-arena/wiki)**

## Situação

| Etapa | Entrega | Situação |
|---|---|---|
| M1 · Motor do jogo | Regras completas e testadas | pronto |
| M2 · Mesa jogável | Uma mesa contra bots fácil e médio | pronto |
| M3 · Multi-mesas | Várias mesas simultâneas | pronto |
| M4 · Arena e avaliação | Medir a força dos bots | planejado |
| M5 · IA com MCCFR | Bot difícil | planejado |
| M6 · IA com Deep CFR | Bot expert | planejado |
| M7 · Estatísticas | Painel para achar pontos fracos | pronto |

## Capturas de tela

### Várias mesas
![Grade com várias mesas](docs/img/multimesas.jpg)

### Estatísticas
Os números destas capturas vêm de mãos geradas automaticamente para teste, não de um jogador real.

![Pontos de atenção](docs/img/estatisticas-alertas.jpg)

![Evolução do resultado e cartões](docs/img/estatisticas-evolucao.jpg)

![Tabelas por posição e modalidade](docs/img/estatisticas-posicao.jpg)

### Mesa única
Capturas da versão do M2, antes da navegação entre mesas e estatísticas.

![Mesa 6-max](docs/img/mesa-6max.jpg)

![Fim de mão com showdown](docs/img/mesa-showdown.jpg)

<img src="docs/img/mesa-celular.jpg" alt="Tela estreita" width="300">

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
- Até 6 mesas ao mesmo tempo, com tempo por ação, banco de tempo, fila e atalhos de teclado
- Painel de estatísticas por sessão, modalidade, dificuldade e posição, com pontos de atenção
- Arena heads-up: em 2.000 mãos, o médio ganhou do fácil por 282 ± 107 bb/100

## Atalhos

| Tecla | Ação |
|---|---|
| F / C / R | fold, check ou call, apostar ou aumentar |
| Q / W / E | ½ pote, ¾ pote, pote |
| N | próxima mão |
| 1 a 6 | escolher a mesa |
| Espaço | ir para a próxima mesa da fila |

## Estatísticas

VPIP, PFR, 3-bet, fold ao 3-bet, limp, roubo de blinds, flops vistos, c-bet no flop e no turn, fold à c-bet, donk bet, check-raise, agressividade, showdown e resultado por posição. As mãos ficam em `data/poker.db`, só no seu computador.

As faixas de referência são guias aproximados de jogo entre humanos; contra os bots, desviar delas pode dar lucro. Só há alerta com pelo menos 30 oportunidades.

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

## Sons

Cartas, fichas, aviso de tempo, all-in e mão vencida, gerados pelo navegador. A caixa **Som** silencia.

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE): pode usar, estudar e modificar para uso pessoal; uso comercial ou para ganhar dinheiro não é permitido.
