# Supremo Motorista dentro do GTA San Andreas

Como cada sistema do [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista) vira GTA. As regras e os números valem do código de lá (`src/data/`); não os copie de memória.

## Princípio

A história, os personagens de apoio e as regras de trabalho vêm do Supremo Motorista. O protagonista, o tom e a linguagem são do GTA: CJ, violência, polícia, vozes, marcadores no chão, ícones no radar, telefone, textos de missão, garagem, ponto de salvamento e carros do jogo.

## Correspondência

| Supremo Motorista | Fonte | No GTA |
|---|---|---|
| Rádio do Tribunal: buscar e levar ministros | `rides.ts` | corridas com cilindro no chão, ícone no radar e cronômetro |
| Danos ao patrimônio, descontados por poste, árvore ou placa | `rides.ts` (`propPenalty`) | contador do script em `instalar.PATRIMONIO`; as árvores do GTA não caem |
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

## Decisões do autor

Tomadas em 28/12/2026. O protagonista é o CJ, e violência, polícia e dublagem seguem o GTA San Andreas, não o Supremo Motorista. O detalhamento abaixo é como o projeto aplica isso.

| Tema | Como fica |
|---|---|
| Jogador | O CJ, com o modelo e as animações do jogo. Ele assume o papel de motorista do Tribunal; o Josué não é o protagonista, e as falas dele são reescritas para o CJ. |
| Violência | A do GTA, no modo livre e nas missões: armas, brigas, atropelamentos e tiros de carro. Missões podem ter confronto. Se o passageiro morre, a missão falha. |
| Polícia | A do GTA, com estrelas, perseguição e prisão, também durante as missões. Polarização e suspeição são medidores à parte. |
| Dublagem | A do GTA: as vozes originais do CJ e dos pedestres continuam, e as missões têm falas com voz e legenda. As legendas vêm primeiro; o áudio entra depois. Não clonar a voz dos atores originais. |

## Direitos

O nome "Supremo Motorista" e os personagens são de Matheus Saleh, com direitos reservados. Os textos são CC BY-NC-SA 4.0. O uso aqui é do próprio autor: quem fizer um fork precisa seguir a [licença de conteúdo](https://github.com/MatheusSaleh/supremo-motorista/blob/main/LICENSE-CONTEUDO.md).
