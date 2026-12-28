# Supremo Motorista dentro do GTA San Andreas

Como cada sistema do [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista) vira GTA. As regras e os números valem do código de lá (`src/data/`); não os copie de memória.

## Princípio

O conteúdo é do Supremo Motorista: história, personagens, regras e humor. A linguagem é do GTA: marcadores no chão, ícones no radar, telefone, textos de missão, garagem, ponto de salvamento e carros do jogo.

## Correspondência

| Supremo Motorista | Fonte | No GTA |
|---|---|---|
| Rádio do Tribunal: buscar e levar ministros | `rides.ts` | corridas com cilindro no chão, ícone no radar e cronômetro |
| Tipos de passageiro (orador, palestrante, novato, presidente, discreto) | `archetypes.ts` | regras extras na mesma corrida |
| Vermelhos e Amarelos, polarização 0–100 | `factions.ts` | duas gangues com territórios e perseguição de carro |
| Dr. Caixeta: carona e maleta | `banker.ts` | ligações no celular |
| Medidor de Suspeição, imprensa e Corregedoria | `banker.ts` | barra na tela, carro da imprensa que segue e fotografa |
| Expediente de 8 min, meta e contracheque | `career.ts` | dia de trabalho com resumo no fim |
| Oficina do Tribunal | `career.ts` | garagem com melhorias no carro |
| Campanha de 10 dias, 3 finais | `campaign.ts` | sequência de missões |
| Despachos e burocracia nos prédios | `dispatch.ts`, `bureaucracy.ts` | interiores com balcão, senha e carimbo |
| Operação Confiança Ilimitada, dias 11 a 20, 4 finais | `operation.ts` | segunda campanha |
| Endereços | `scene.json` → `addresses` | pontos de embarque e destino |

## Frota

Os carros do Supremo Motorista são fictícios. No GTA, cada um usa um carro do jogo, com a mesma função:

| Id | Papel | Sugestão no GTA |
|---|---|---|
| `corolinha` | sedã do dia a dia | Premier |
| `fusao` | sedã executivo | Admiral |
| `equinocio` | utilitário leve | Landstalker |
| `sw4` | utilitário grande | Huntley |
| `lexo` | luxo | Washington |

## Decisões em aberto

A issue do montador de missões depende das duas primeiras. O padrão vale até o autor decidir outra coisa.

| Pergunta | Padrão adotado |
|---|---|
| Quem é o jogador? | Josué, com um modelo no estilo do GTA. Até ele existir, o CJ faz o papel. |
| A violência do GTA continua? | Sim no modo livre. Nas missões nada exige matar, e o humor é o do Supremo Motorista. |
| E a polícia? | Estrelas normais no modo livre. Polarização e suspeição são medidores separados. |
| Dublagem? | Não. Só legendas, com os textos de `src/data/i18n/`. |

## Direitos

O nome "Supremo Motorista" e os personagens são de Matheus Saleh, com direitos reservados. Os textos são CC BY-NC-SA 4.0. O uso aqui é do próprio autor: quem fizer um fork precisa seguir a [licença de conteúdo](https://github.com/MatheusSaleh/supremo-motorista/blob/main/LICENSE-CONTEUDO.md).
