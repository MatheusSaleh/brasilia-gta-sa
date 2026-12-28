# Plano

A lista viva está na [issue #21](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/21). Aqui ficam a ordem e os motivos.

## O que o autor pediu depois de jogar a 0.1.1

| Pedido | Issues |
|---|---|
| Tirar as paredes invisíveis | [#1](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/1), [#2](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/2) |
| Trocar o visual de desenho pelo padrão do GTA, fiel a Brasília | [#6](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/6) a [#10](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/10) |
| Carros e pedestres prontos antes de o jogador os ver | [#5](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/5) |
| Carregar o mapa inteiro de uma vez | [#4](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/4) |
| Ministérios com os fundos flutuando | [#3](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/3) |
| Tudo o que há no Supremo Motorista, com a essência do GTA | [#11](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/11) a [#20](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/20) |

## Ordem

**0.2 Correções:** 1 → 3 → 4 → 2 → 5. As duas primeiras têm causa confirmada e correção pequena. A 4 vem antes da 2 porque pode eliminar parte das batidas em objetos ainda invisíveis.

**0.3 Visual:** 6 → 7 → 8 (área-modelo) → 10 → 9 → 8 (resto do mapa). Árvores e carros parados mudam muito a cara da cidade com pouco trabalho artístico. A área-modelo precisa da aprovação do autor antes de se espalhar.

**0.4 Corridas e facções:** 11 → 12 → 13 → 14 → 15 → 16. Sem o montador não há missão, e sem salvar não há carreira.

**0.5 Campanhas:** 17 → 18 → 19, com a 20 em paralelo.

A 0.3 e a 0.4 podem andar juntas: uma mexe no mapa e a outra no script.

## Regras do plano

- Uma issue por PR. O PR diz o que foi visto no jogo e o que não foi testado.
- Toda causa nova encontrada vira teste em `diagnostico.py` ou `validar.py`.
- Ao fechar uma issue, atualize "Estado atual" em `AGENTS.md` e os limites em `docs/GTA-MOTOR.md`.
- Hipótese é hipótese: as issues dizem o que foi medido e o que ainda é suposição.
