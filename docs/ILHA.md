# Brasília como ilha

San Andreas inteira, com as missões, e Brasília a leste, alcançada de avião. É o caminho que o autor escolheu para substituir a conversão total, que parou na 0.2.0. Para o jogador, a ilha vai pelo Mod Loader ([MODLOADER.md](MODLOADER.md)). O instalador em Python descrito aqui cria uma cópia completa para testes e serve de referência para o plugin.

## Gerar e instalar

```bash
python -X utf8 conversor/converter.py "$SA"      # o mesmo de sempre: build/mod
python -X utf8 conversor/ilha.py                 # build/mod-ilha (uns 20 s)
python -X utf8 conversor/instalar_ilha.py --jogo "$SA10" --fla "$FLA" --destino "C:/jogos/GTA Brasilia Ilha"
python -X utf8 conversor/validar_ilha.py "C:/jogos/GTA Brasilia Ilha" "$SA10"
```

- **`$SA10`**: GTA San Andreas **1.0 US**, sem mods de mapa. O limit adjuster não funciona com o executável da Steam. O instalador reconhece a versão pelas assinaturas do executável e não faz downgrade.
- **`$FLA`**: pasta com o [fastman92 limit adjuster](https://gtaforums.com/topic/733982-fastman92-limit-adjuster/) (`$fastman92limitAdjuster.asi` e o `.ini`), as DLLs que ele importa (na 6.5 e na 7.7: `DllTricks.dll`, `MinHook.x86.dll`, `zlib1.dll`) e um carregador de ASI, como o `vorbisFile.dll` + `vorbisHooked.dll`. Tudo o que estiver nela vai para a cópia, então outros `.asi` podem ir junto.

O limit adjuster **não está no repositório nem no ZIP**: não confirmamos se a licença permite redistribuir. Sem uma das DLLs ele não abre e não avisa; o jogo cai ao ler o mapa. Por isso o instalador lê as dependências do `.asi` e para antes de copiar. Na primeira abertura o limit adjuster pode mostrar uma janela do autor dele, que é deste jeito mesmo.

Saves e configurações ficam em `Documentos\GTA Brasilia Ilha`.

## O mundo de 24 km

| | Jogo original | Ilha |
|---|---|---|
| Lado do mundo | 6.000 m | 24.000 m (`MUNDO`) |
| Rotas | 8 × 8 blocos de 750 m | 32 × 32 |
| Radar | 12 × 12 blocos de 500 m | 48 × 48 |

San Andreas continua nas mesmas coordenadas, no meio. Brasília é deslocada em **(6750, −750, +4)**: `mundo = cidade + deslocamento`. Os dois primeiros são múltiplos de 750, então cada bloco de rota da cidade vira um bloco inteiro do mundo. Os 4 m existem porque o chão mais baixo da cidade está a −1 m e o mar fica em 0. A ilha ocupa `x` de 4250 a 9350 e `y` de −3050 a 1550. A pista do aeroporto vai de (6030, −2920) a (7170, −2920).

## O que cada parte faz

**`ilha.py`** lê `build/mod` e grava `build/mod-ilha`, sem arquivos do GTA:

- renumera os modelos próprios a partir de 20000 no IDE, nos IPLs de texto e binários e nas colisões. Os modelos do jogo mantêm o id;
- desloca posições, vagas de carro e rotas, e desenha os blocos de radar da ilha;
- cria a costa e tira o muro invisível do limite (`costa.py`);
- põe um Dodo no aeroporto de Los Santos, em (1890, −2430), e outro na cabeceira da pista de Brasília, para a volta (`bsbvoo.ipl`). O jogo já tem um em (1926, −2290), mas sem prioridade: ele nem sempre aparece.

**`costa.py`** refaz a serra de `area.encosta` com a mesma semente e a liga ao mar por fora, em modelos `cstNNN` (até 299 m, com a colisão dos dois lados) e `cslNNN` (até 1.500 m). Se `encosta` mudar, a costa muda junto.

**`instalar_ilha.py`** só usa a biblioteca padrão. Confere tudo em memória antes de gravar e então:

- converte as 64 rotas e os 144 blocos de radar de San Andreas, lidos do jogo do jogador, para a numeração do mundo grande, e preenche o resto com blocos vazios e mar;
- acrescenta a ilha ao `gta.dat`, o mar e o lago ao `water.dat`, a zona `BRASIL` ao `info.zon` e o nome dela aos GXT;
- remonta os endereços de `ROADBLOX.DAT` (bloqueios da polícia);
- monta texturas e carros parados com os arquivos do jogador e ajusta as distâncias dos postes e árvores, como na conversão (`instalar.py`);
- liga no `.ini` do limit adjuster só o que está em `LIMITES` e comenta o resto.

**Não muda em San Andreas:** `main.scm`, missões, população, clima, `stream.ini`. A única peça nova lá é o Dodo. `validar_ilha.py` compara esses arquivos com o original. Do executável mudam a pasta de usuário, a correção do mouse e os dois ajustes de `VAGAS_1_0`. As distâncias de trânsito da conversão ficam de fora, porque valeriam também para as missões. **Muda nas duas cidades:** postes, semáforos e as 13 espécies de árvore usadas em Brasília aparecem de mais longe, e algumas lixeiras passam a cair.

## Formato das rotas (FLA4)

`nodesN.dat` do limit adjuster, conferido com arquivos de um mapa que já o usa:

| Parte | Tamanho | Conteúdo |
|---|---|---|
| cabeçalho | 28 | `FF FF FF FF`, `FLA4`, nós, nós de carro, nós de pedestre, trechos, ligações |
| nó | 44 | os 28 do jogo + x, y, z em `int32` × 8 + `u32` 0 |
| trecho (navi) | 24 | os 14 do jogo + 2 de folga + x, y em `int32` × 8 |
| ligação | 4 | bloco, nó |
| enchimento | 768 | igual ao do jogo |
| ligação → trecho | 4 | `bloco << 16 \| trecho`; 0 nas ligações de pedestre |
| comprimentos e cruzamentos | n + 192 cada | iguais aos do jogo |
| fim | 4 | `EOF\0` |

Bloco vazio: cabeçalho com zeros e `EOF\0`. Um bloco com nós e sem ligações leva 1.152 zeros no lugar das tabelas.

## Armadilhas

- `info.zon` tem 378 zonas; com a padrão e a nossa são 380, o limite do jogo. A próxima zona exige aumentar o limite.
- Cada canto no `water.dat` tem 7 números: x, y, z e mais 4. Com 5 no fim, o mar some sem erro.
- O motor cria carros no cone da câmera. Parado e olhando de lado para a única rua próxima, o jogador não vê trânsito; ao virar, ele aparece. Não é falha das rotas.
- O save guarda as vagas de carro dos IPLs de texto (`bsbvoo.ipl`). Mudar uma delas no mapa não tem efeito num save antigo.
- Um save de uma instalação com outro número de zonas ou modelos pode não servir. Comece um jogo novo depois de mudar o mapa.
- Uma ferramenta que escreva na memória do jogo durante o carregamento derruba o jogo no executor de scripts (`469FF7`). Conecte só com o jogo já carregado.

## Falta

- Contador de danos ao patrimônio: na conversão ele mora no `main.scm`, que a ilha não muda.
- Hospital, delegacia e ponto de salvamento em Brasília. Hoje quem morre lá volta em Los Santos.
- Céu de Brasília: é o de San Andreas.
- Textura da costa, repetitiva de perto.
- Visão geral do mapa do menu (tecla Z): mostra só San Andreas e põe o marcador do jogador no lugar errado. O mapa normal, com zoom, mostra a ilha.
- Missões do Supremo Motorista ([SUPREMO-NO-GTA.md](SUPREMO-NO-GTA.md)): o plano supõe o `main.scm` vazio da conversão e precisa ser revisto.
