# Brasília no GTA San Andreas

Mod que acrescenta ao GTA San Andreas uma ilha com Brasília condensada: Esplanada, Congresso, Catedral, Ponte JK, Torre de TV, Eixão, superquadras e Lago Paranoá, com trânsito, pedestres e polícia. San Andreas e as missões continuam no lugar. Para chegar lá, pegue um avião em Los Santos e voe para leste.

![Um Dodo sobrevoa a Esplanada dos Ministérios no fim da tarde, com o Congresso ao fundo](docs/capa.jpg)

**[Baixar a versão mais nova](https://github.com/MatheusSaleh/brasilia-gta-sa/releases/latest)** · [Instalar](#instalar) · [Como foi feito](#como-foi-feito) · [Contribuir](#contribuir)

*English: adds a condensed Brasília as an island east of San Andreas, for the classic PC game (1.0 US). San Andreas and its missions stay. Install with Mod Loader: extract the ZIP from Releases into the game folder. It also requires fastman92 limit adjuster 6.5 or newer. You need your own copy of the game. There is a separate ZIP for the Project Eagle map. The technical write-up below is in Portuguese; the code is in [`conversor/`](conversor) (Python) and [`plugin/brasilia.c`](plugin/brasilia.c).*

## Sumário

- [Como é no jogo](#como-é-no-jogo)
- [Instalar](#instalar): [desinstalar](#desinstalar), [Project Eagle](#project-eagle), [outros mods](#outros-mods)
- [O que ainda falta](#o-que-ainda-falta)
- [Como foi feito](#como-foi-feito), para modders e programadores
  1. [Visão geral](#1-visão-geral)
  2. [Da cidade em three.js aos arquivos do GTA](#2-da-cidade-em-threejs-aos-arquivos-do-gta)
  3. [Células e níveis de detalhe](#3-células-e-níveis-de-detalhe)
  4. [Colisão](#4-colisão)
  5. [Luz por vértice](#5-luz-por-vértice)
  6. [Prédios e monumentos](#6-prédios-e-monumentos)
  7. [Árvores](#7-árvores)
  8. [Postes, semáforos e placas](#8-postes-semáforos-e-placas)
  9. [Carros parados](#9-carros-parados)
  10. [Trânsito e pedestres](#10-trânsito-e-pedestres)
  11. [A ilha e o mundo de 24 km](#11-a-ilha-e-o-mundo-de-24-km)
  12. [O plugin Brasilia.asi](#12-o-plugin-brasiliaasi)
  13. [Armadilhas do motor](#13-armadilhas-do-motor)
  14. [Como testamos](#14-como-testamos)
- [Gerar o mapa](#gerar-o-mapa)
- [Aproveitar em outro mod](#aproveitar-em-outro-mod)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Contribuir](#contribuir) e [licença](#licença)

## Como é no jogo

| Congresso Nacional | Catedral |
|---|---|
| ![Congresso Nacional visto da Esplanada](docs/congresso.jpg) | ![Catedral de Brasília com o sol baixo](docs/catedral.jpg) |
| **Supremo Tribunal Federal** | **Itamaraty** |
| ![Fachada do STF na Praça dos Três Poderes](docs/stf.jpg) | ![Palácio Itamaraty e o espelho d'água](docs/itamaraty.jpg) |
| **Palácio da Alvorada** | **Ponte JK** |
| ![Palácio da Alvorada](docs/alvorada.jpg) | ![Arcos da Ponte JK sobre o lago](docs/ponte-jk.jpg) |
| **Museu Nacional e Biblioteca** | **Estádio Mané Garrincha** |
| ![Cúpula do Museu Nacional, com a Biblioteca ao lado](docs/museu-biblioteca.jpg) | ![Estádio Mané Garrincha](docs/estadio.jpg) |
| **Memorial JK** | **Torre de TV** |
| ![Memorial JK](docs/memorial-jk.jpg) | ![Torre de TV](docs/torre-tv.jpg) |

Dá para dirigir, fugir da polícia, levar os carros dos estacionamentos e voltar de avião:

| Eixo Monumental | Na direção |
|---|---|
| ![Trânsito e pedestres no Eixo Monumental](docs/eixo-monumental.jpg) | ![CJ dirige entre os ministérios, com o Congresso ao fundo](docs/dirigindo.jpg) |
| **Quatro estrelas na W3** | **Esplanada às 22 h** |
| ![Carro da polícia persegue CJ em frente ao comércio](docs/policia.jpg) | ![Janelas e postes acesos na Esplanada](docs/noite.jpg) |
| **Superquadra** | **Ipês floridos** |
| ![Blocos sobre pilotis e estacionamento de uma superquadra](docs/superquadra.jpg) | ![Ipês amarelos e rosa entre as árvores do jogo](docs/ipes.jpg) |
| **Dodo para a volta** | **Mapa do menu** |
| ![Dodo na cabeceira da pista de Brasília](docs/aeroporto.jpg) | ![Esplanada no mapa do menu de pausa](docs/mapa.jpg) |

As fotos são da versão 0.3.1, tiradas dentro do jogo em 2560 × 1440 e reduzidas, sem retoque. A do mapa foi recortada. Um script de teste posicionou a câmera e escolheu a hora. A instalação era uma 1.0 US com Mod Loader, fastman92 limit adjuster 6.5, Essentials Pack (SilentPatch, Widescreen Fix, CLEO 4 e CLEO+) e MixSets.

## Instalar

Joga com o **Project Eagle**? O ZIP é outro: veja [abaixo](#project-eagle).

O ZIP tem 173 MB, e o mod pronto ocupa uns 600 MB. Você precisa de:

- **GTA San Andreas clássico de PC, versão 1.0 US** (`gta_sa.exe`). A versão da Steam precisa antes de um downgrade. A Definitive Edition não serve, nem uma pasta com a 0.2.0 ou anterior deste mod, que não tem mais San Andreas.
- **[Mod Loader](https://github.com/thelink2012/modloader/releases)** 0.3.7 ou mais novo.
- **[fastman92 limit adjuster](https://gtaforums.com/topic/733982-fastman92-limit-adjuster/)** 6.5 ou mais novo, com as DLLs que vêm com ele. O jogo original não aceita um mapa deste tamanho.
- Um carregador de ASI, que o Mod Loader e o limit adjuster também pedem.

Depois:

1. Baixe `brasilia-gta-sa-<versão>.zip` em [Releases](https://github.com/MatheusSaleh/brasilia-gta-sa/releases). O botão "Code > Download ZIP" traz só o código, sem o mapa.
2. Extraia o ZIP na pasta do jogo. O mod fica em `modloader\Brasilia`.
3. Abra o jogo. Se o limit adjuster for novo na pasta, ele avisa em inglês que vai criar o `.ini`; clique em **OK**. Depois o mod pergunta se pode ajustar o limit adjuster. Responda **Sim**: o jogo fecha.
4. Abra de novo e comece um **jogo novo**. Há um Dodo no aeroporto de Los Santos e outro em Brasília, para a volta.

O mod grava só na própria pasta e, com a sua permissão, no `.ini` do limit adjuster. Ele monta parte do mapa com as texturas e os modelos do seu jogo, por isso traz um `Brasilia.asi`. O arquivo não tem assinatura digital, e o antivírus pode avisar. O código está em [plugin/brasilia.c](plugin/brasilia.c).

Um save do começo do jogo, feito sem o mod, abriu no nosso teste. Nele o Dodo pode faltar, e não testamos saves adiantados. Guarde uma cópia dos seus antes de salvar por cima.

### Desinstalar

1. Apague `modloader\Brasilia`.
2. Na pasta do jogo, apague `fastman92limitAdjuster_GTASA.ini` e renomeie `fastman92limitAdjuster_GTASA.ini.antes-de-brasilia` para o nome dele. Se houver cópias com número no fim (`-2`, `-3`), use a de número maior, que é a mais recente. Sem isso, o radar e o trânsito de San Andreas ficam errados.

### Project Eagle

Baixe `brasilia-gta-sa-<versão>-project-eagle.zip`, feito para o Project Eagle 1.3. Nele Brasília fica no mar ao sul de Los Santos, e o limit adjuster não muda.

1. Instale o Project Eagle e veja se ele abre sozinho. O `CLEO+.cleo` e o modo janela do Essentials Pack o derrubam, mesmo sem Brasília: tire os dois.
2. Extraia o ZIP na pasta do jogo e comece um **jogo novo**. Há um Dodo no aeroporto de Los Santos e outro em Brasília.

**Usou a 0.3.0 nessa pasta?** Ela encolhia o mundo do Project Eagle. Apague `modloader\Brasilia` e copie de novo o `fastman92limitAdjuster_GTASA.ini` do ZIP do Project Eagle.

Para desinstalar, basta apagar `modloader\Brasilia`. O GPS do Project Eagle não traça rotas dentro de Brasília.

### Outros mods

| Mod | Situação |
|---|---|
| SilentPatch, Essentials Pack (com CLEO 4 e CLEO+), MixSets, Widescreen Fix, modo janela | testados juntos |
| Project Eagle | tem um ZIP próprio: veja [acima](#project-eagle) |
| Open Limit Adjuster | não funciona: derruba o jogo junto com o fastman92. O Brasília avisa |
| Mods que trocam o radar inteiro, as rotas ou o tamanho do mapa | devem conflitar; não testados |

Se funcionar ou falhar com outro mod, [conte numa issue](https://github.com/MatheusSaleh/brasilia-gta-sa/issues) e anexe `modloader\Brasilia\Brasilia.log`.

### E a versão que substitui San Andreas?

Até a 0.2.0 o mod trocava o mapa inteiro e tinha um `INSTALAR.bat`, que também aceita a versão da Steam. Ela continua em [Releases](https://github.com/MatheusSaleh/brasilia-gta-sa/releases/tag/v0.2.0), mas não recebe novidades.

## O que ainda falta

- Não há missões, hospital, delegacia nem ponto de salvamento em Brasília. Quem morre lá volta em Los Santos.
- Só a primeira missão de San Andreas foi testada com a ilha.
- Falta testar sessões longas e saves adiantados.
- No mapa do menu, a visão geral (tecla Z) mostra só San Andreas e põe o marcador do jogador no lugar errado. O mapa normal, com zoom, mostra Brasília.
- Com o zoom do rifle ou da câmera fotográfica, os carros parados distantes somem enquanto o zoom durar.
- O céu é o de San Andreas, e a textura da costa se repete de perto.

O objetivo é trazer tudo do Supremo Motorista com cara de GTA San Andreas. Acompanhe pelo [roteiro](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/21).

## Como foi feito

Esta parte é para quem faz mods ou programa. Ela resume o que aprendemos; os detalhes, com endereços do executável e formatos byte a byte, estão em [`docs/`](docs). As fotos de antes e depois são do desenvolvimento, de versões anteriores à ilha.

Para estudar com calma, há o [artigo técnico em PDF](docs/guia-tecnico.pdf), no formato da ABNT: 69 páginas com referências, mapas mentais, diagramas, exercícios e um roteiro para explicar o projeto a quem não é da área.

### 1. Visão geral

A cidade não foi modelada num editor 3D. Ela é gerada por código em outro projeto, o [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista), um jogo em three.js. Aqui, programas em Python a convertem para os formatos do GTA, e um plugin em C termina a montagem no computador do jogador.

```mermaid
flowchart TD
    A["Supremo Motorista<br/>createCity(1960, 7)"] --> B["exporter/<br/>navegador sem janela"]
    B -->|"build/geo: malhas, texturas, ruas"| C["conversor/converter.py<br/>modelos, luz, colisão, rotas"]
    M["modelos/gerar.py<br/>20 monumentos em GLB"] --> C
    C -->|"build/mod: a cidade sozinha"| D["conversor/ilha.py<br/>desloca a cidade e cria a costa"]
    D -->|"build/mod-ilha"| E["conversor/modloader.py<br/>compila o plugin e monta a pasta"]
    E --> F["conversor/pacote.py<br/>ZIP de Releases"]
    F --> G["Brasilia.asi, no jogo<br/>completa o mapa com os arquivos do jogador"]
```

Três regras explicam quase todas as escolhas:

1. **Nada da Rockstar no repositório nem no ZIP.** O que vem do jogo é citado pelo nome ou pelo id e montado no computador do jogador.
2. **O jogo original não é alterado.** O mod grava só em `modloader\Brasilia` e, com permissão, no `.ini` do limit adjuster.
3. **Tudo é gerado por código.** Nenhum arquivo do mapa é editado à mão, e as sementes dos sorteios são fixas.

O mapa da versão 0.3.1 em números:

| Item | Quantidade |
|---|---|
| Cidade | 4,6 × 5,1 km, 123 ruas, 894 endereços |
| Entrada | 4.724 malhas, 51.165 instâncias, 349 texturas |
| Modelos próprios | 8.235, com ids de 20000 a 28234 |
| Triângulos | 8,4 milhões, somados todos os níveis de detalhe |
| Colisão | 800.811 faces e 8.625 caixas, em 4.200 modelos |
| Objetos e plantas | 13.084, entre eles 7.726 árvores do jogo, 511 ipês, 2.444 postes e 194 semáforos |
| Carros parados | 5.426 vagas, em 1.452 grupos |
| Rotas | 1.814 nós de carro e 5.027 de pedestre |
| `ilha.img` | 540 MB no ZIP aberto e 580 MB depois de montado |
| Código | uns 5.900 linhas, das quais 616 são o plugin |

### 2. Da cidade em three.js aos arquivos do GTA

[`exporter/main.js`](exporter/main.js) chama `createCity(1960, 7)` num Edge ou Chrome sem janela. 1960 é a semente, e 7 é agosto, quando os ipês estão floridos. [`run.mjs`](exporter/run.mjs) recebe o resultado por HTTP local e grava `scene.json` (uma entrada por malha, mais ruas, endereços e vagas), `geo_N.bin` (vértices, cores e matrizes das instâncias) e `tex_N.png`.

[`converter.py`](conversor/converter.py) lê isso com numpy e troca os eixos. O three.js usa `y` para cima, e o GTA, `z`:

```
gta = (−z, −x, y)        leste = +x, norte = +y, altura = +z
```

Cada malha tem um `path`, como `cidade/ministerios` ou `cidade/postes`. É por ele que o conversor decide o que manter, trocar ou descartar: as árvores, os postes e os carros do Supremo Motorista saem da malha e viram só posições, para dar lugar aos do GTA.

Os formatos são escritos por [`rw.py`](conversor/rw.py), que tem 93 linhas e não depende de ferramentas externas:

| Formato | O que o nosso escritor faz |
|---|---|
| DFF | RenderWare `0x1803FFFF`, com as cores da noite na extensão `0x253F2F9` e a malha separada por material |
| TXD | DXT1, ou DXT5 com transparência, com todos os mipmaps. Nas folhagens, cada nível mantém a mesma área coberta |
| COL3 | caixas e faces, com os grupos que o motor exige acima de 80 faces |
| IPL binário | instâncias e geradores de carros |
| IMG | `VER2`, com os arquivos em sequência no disco |

A conversão leva uns 8 minutos, quase todos gastos na luz.

### 3. Células e níveis de detalhe

O motor carrega e descarrega modelos pela distância. Um modelo muito grande gasta memória à toa, e muitos modelos pequenos estouram os limites. Repartimos o mapa em **células de 128 m**, e cada uma vira vários modelos sobrepostos:

| Modelo | Conteúdo | Visível até |
|---|---|---|
| `bsbXXYY` | a célula de perto, com a colisão | 299 m |
| `bsdXXYY` | só o relevo fino das fachadas: recuo das janelas, peitoris, brises, aparelhos de ar. Soma-se ao `bsb` | 160 m |
| `bsaXXYY` | partes transparentes | 299 m |
| `lodXXYY` | a célula de longe, só com o que passa de 5 m | 1.500 m |
| `lovXXYY` | árvores de longe, em planos cruzados | 1.500 m |
| `locNNNN` | carros parados de longe | 600 m |
| `cstNNN` e `cslNNN` | costa, de perto e de longe | 299 m e 1.500 m |

O limite de 299 m não é estético: a partir de 300 m o motor trata o modelo como LOD.

- **Cortes na borda:** um triângulo que passa da borda da célula abre um buraco quando o modelo de longe de uma encosta no de perto da vizinha. Por isso o chão é cortado nas bordas, e nenhum triângulo tem lado maior que 90 m.
- **Texturas em cadeia:** as usadas em 6 células ou mais ficam em `bsbcom.txd`, e as outras, no TXD da célula. A ligação é por `txdp`, que aceita mais de um nível: `bsbxXXYY → bsbcom → bsbgta`. O último começa vazio e recebe 35 texturas do jogo do próprio jogador.
- **Vértices repartidos:** se cada triângulo desloca o próprio UV, os vizinhos não dividem vértices, e o DFF quase dobra. Use um deslocamento só por textura e modelo.

### 4. Colisão

A colisão vem da geometria da cidade, não dos modelos enfeitados. Postes viram caixas finas, objetos alinhados aos eixos viram caixas, e o resto vira triângulos. O asfalto leva o tipo de piso certo, para o som e a aderência.

O COL3 guarda coordenadas em passos de 1/128 m, e isso escondia o pior defeito do projeto: **paredes invisíveis no meio da rua**. Uma face fina, como a do meio-fio, virava uma linha no arredondamento. O motor troca a normal nula por `(1, 0, 0)`, e em alguns casos o teste seguinte aceita qualquer ponto daquele plano vertical. A versão 0.1.1 tinha 27.185 faces sem área. Hoje `rw.col3` as descarta, e o validador confere:

```python
q = np.round(verts * 128).astype('i8')[faces]          # como o jogo vai ler
arestas = q[:, [1, 2, 0]] - q
area_dupla = np.linalg.norm(np.cross(arestas[:, 0], arestas[:, 1]), axis=1)
lado_maior = np.sqrt((arestas ** 2).sum(2)).max(1)
fica = area_dupla > .5 * lado_maior                    # altura maior que meio passo
```

Para achar batidas sem causa visível, [`batidas.py`](conversor/batidas.py) dirige sozinho pelos trajetos principais e anota a malha que está em cada ponto de impacto.

### 5. Luz por vértice

O GTA San Andreas não calcula sombra de prédio nem luz ambiente. O que dá volume às cidades dele é a cor pintada em cada vértice, em duas versões: dia e noite. [`luz.py`](conversor/luz.py) calcula as duas:

- **Dia:** a cidade é marcada em cubos de 0,5 m. De cada vértice saem 36 raios de até 14 m, para medir quanto céu ele vê. Ficam escuros os cantos, as marquises e o vão entre os blocos. A copa de cada árvore soma uma mancha no chão.
- **Noite:** entram as janelas acesas e uma mancha de 19 m de raio embaixo de cada poste. A luz que vem no modelo do poste quase não clareia o chão, e em San Andreas também é a pintura que faz esse papel.
- **Chão mais dividido onde importa:** a sombra só aparece se houver vértices para guardá-la. Os triângulos têm até 5 m perto de prédios, 8 m perto de postes e 22 m no resto.
- **Brilho:** o pós-processamento do jogo reforça a luz, então a cor sai do conversor multiplicada por 0,5.

O cálculo é dividido em ladrilhos de 256 m e usa até 8 processos.

### 6. Prédios e monumentos

![Ruas e prédios antes e depois do novo padrão visual](docs/predios-antes-depois.jpg)

Há dois caminhos:

- **Prédios comuns**, por regra. [`materiais.py`](conversor/materiais.py) reconhece o prédio pelo `path`. A parede lisa sai, e [`fachadas.py`](conversor/fachadas.py) a refaz com janelas, brises, cobogós, letreiros e sujeira. A colisão continua a da parede original.
- **Monumentos**, em 20 arquivos GLB gerados por [`modelos/gerar.py`](modelos/gerar.py). Cada um traz três cenas: de perto (até 15 mil triângulos), de longe (até 1.500) e colisão. [`marcos.py`](conversor/marcos.py) tira o prédio antigo e encaixa o novo no mesmo terreno. O [guia dos modelos](modelos/README.md) mostra como alterar um deles.

Brasília tem ladeiras, e a cidade de origem apoiava cada prédio pela altura de um ponto só. [`embasamento.py`](conversor/embasamento.py) mede o terreno em volta e acrescenta base de concreto ou pilares até o chão. [`relevo.py`](conversor/relevo.py) alinha as 12 peças de cada viaduto do Eixão, que deixavam degraus de até 2,1 m na pista.

### 7. Árvores

![Árvores da cidade de origem e as do jogo, no mesmo lugar](docs/arvores-antes-depois.jpg)

As 7.726 árvores comuns são de 13 modelos do próprio jogo, citados pelo id. Os ipês são nossos. Elas ficam em IPLs binários, um por região de 384 m, e o motor só carrega as regiões próximas.

O modelo do jogo some a 299 m, e uma cidade-parque sem árvores ao longe ficaria pelada. Cada célula tem um `lov` com todas as árvores desenhadas em dois planos cruzados, visível até 1.500 m. Faltava escondê-lo de perto. O truque serve para qualquer mapa:

> Crie um **modelo vazio** com distância de desenho curta (o nosso `bsv`, 150 m) e diga no IPL que o LOD dele é o desenho distante. Enquanto o vazio está "na tela", o motor esconde o LOD. Quando ele some, o LOD aparece.

### 8. Postes, semáforos e placas

![Noite nas ruas antes e depois dos postes do jogo](docs/postes-antes-depois.jpg)

Um modelo com linha no `object.dat` vira objeto: cai quando é atingido. Sem essa linha, ele é prédio e fica preso no chão. Usamos os postes e semáforos do jogo como objetos, e as nossas placas ganharam linhas próprias.

- **Poste que não é desenhado não acende.** O plugin aumenta a distância de desenho de postes e semáforos de 60 para 299 m.
- **O quatérnio do IPL é lido com o sinal trocado:** `(0, 0, sen(g/2), cos(g/2))` com `g > 0` gira o objeto `−g`. Em árvore ninguém nota; em poste, sim.
- **Semáforo e rota usam a mesma lista** de cruzamentos. Assim, os carros só param onde há um semáforo de verdade.

### 9. Carros parados

![Caixas coloridas trocadas por carros do jogo nos estacionamentos](docs/carros-antes-depois.jpg)

Brasília tem muito estacionamento, e o motor aguenta poucos veículos vivos. A solução tem duas camadas:

- **Perto**, geradores de carros comuns, em 83 IPLs binários. Dá para entrar e sair dirigindo. O sorteio das vagas limita a 38 os carros a menos de 110 m de qualquer ponto.
- **Longe**, até 600 m, um modelo parado por grupo de vagas. O plugin o monta com a versão simplificada (`chassis_vlo`) dos veículos do jogador, já pintada e iluminada. O ZIP leva só a lista de ids, posições e cores.

A troca usa o truque do modelo vazio, com 44 m. O carro parado é 3% menor que o de verdade, então fica escondido dentro dele enquanto os dois existem.

Dois defeitos do executável impediam estacionamentos cheios, e o plugin corrige os dois na memória: os geradores de IPL binário nunca escapavam do limite de 5 carros parados de dia, e uma vaga vizinha ocupada impedia o carro de nascer.

### 10. Trânsito e pedestres

[`rotas.py`](conversor/rotas.py) lê as 123 ruas, corta-as nos cruzamentos e cria os nós das pistas e das calçadas. A altura de cada nó vem da colisão. O Eixo Monumental é de mão única em cada pista, e cada chegada de semáforo ganha um corte a mais, porque o motor manda parar antes do meio do trecho marcado.

O jogo original guarda a posição dos nós em 16 bits, que não alcançam um mapa grande. O fastman92 limit adjuster tem um formato estendido, o **FLA4**:

| Parte do `nodesN.dat` | Bytes | Conteúdo |
|---|---|---|
| cabeçalho | 28 | `FF FF FF FF`, `FLA4`, nós, nós de carro, nós de pedestre, trechos, ligações |
| nó | 44 | os 28 do jogo, mais x, y, z em `int32` × 8 e um `u32` zero |
| trecho | 24 | os 14 do jogo, mais 2 de folga e x, y em `int32` × 8 |
| ligação | 4 | bloco e nó |
| enchimento | 768 | igual ao do jogo |
| ligação para trecho | 4 | `bloco << 16 \| trecho`, ou 0 nas ligações de pedestre |
| comprimentos e cruzamentos | n + 192 cada | iguais aos do jogo |
| fim | 4 | `EOF\0` |

Essa tabela foi conferida com os arquivos de um mapa que já usa o formato.

### 11. A ilha e o mundo de 24 km

![San Andreas e Brasília no mesmo mundo, com o voo entre os dois aeroportos](docs/mundo.png)

San Andreas continua nas coordenadas de sempre. Brasília é somada a `(6750, −750, +4)`. Os dois primeiros números são múltiplos de 750, o lado do bloco de rotas, e assim cada bloco da cidade cai inteiro num bloco do mundo. Os 4 m existem porque o chão mais baixo da cidade está a −1 m, e o mar fica em 0.

| | Jogo original | Com a ilha |
|---|---|---|
| Lado do mundo | 6.000 m | 24.000 m |
| Blocos de rotas, de 750 m | 8 × 8 | 32 × 32 |
| Blocos de radar, de 500 m | 12 × 12 | 48 × 48 |

Num mundo maior, a numeração dos blocos muda. As 64 rotas e os 144 blocos de radar de San Andreas precisam ganhar outro número:

```c
bloco = a % 8 + 12 + 32 * (a / 8 + 12)          /* rotas: 8 x 8 no meio de 32 x 32 */
radar = i % 12 + 18 + 48 * (i / 12 + 18)        /* radar: 12 x 12 no meio de 48 x 48 */
```

Esses arquivos são da Rockstar, então quem os converte é o plugin, no computador do jogador. [`ilha.py`](conversor/ilha.py) renumera os modelos a partir de 20000, desloca tudo, e [`costa.py`](conversor/costa.py) cria a costa no lugar do muro invisível da cidade. O [Project Eagle](docs/PROJECT-EAGLE.md) já tem um mundo de 48 km e ocupa esses ids. A versão para ele usa outro lugar e ids a partir de 130000.

O jogo original não comporta isso. Estes são os principais limites que o mod pede ao limit adjuster:

| Limite | Original | Com a ilha |
|---|---|---|
| Tamanho do mundo, das rotas, do radar e da água | 6.000 m | 24.000 m |
| Ids de modelos | 20.000 | 30.000 |
| Modelos simples no IDE | 14.000 | 30.000 |
| Prédios carregados | 13.000 | 40.000 |
| Arquivos TXD, COL e IPL binário | 5.000, 255 e 256 | 8.000, 1.000 e 1.024 |
| Geradores de carros | 500 | 2.000 |
| Memória dos modelos | 50 MB | 512 MB |

A lista completa é `LIMITES`, em [`instalar_ilha.py`](conversor/instalar_ilha.py).

### 12. O plugin Brasilia.asi

[`plugin/brasilia.c`](plugin/brasilia.c) existe por causa da primeira regra: parte do mapa depende de arquivos que não podemos distribuir. É C puro, em um arquivo só, compilado em 32 bits pelo pacote `ziglang` do Python.

Ele roda no `DllMain`, antes de o jogo ler o mapa, e segue as instruções de `brasilia.dat`, um texto com um comando por linha e campos separados por tabulação. Alguns deles:

| Linha | O que manda fazer |
|---|---|
| `textura 2notherbuildsfe ws_rooftarmac1` | copiar essa textura do jogo para os prédios |
| `vista 617 299` | mudar a distância de desenho do modelo 617 para 299 m |
| `cai BinNt07_LA BinNt01_LA` | fazer a primeira peça cair, com os parâmetros da segunda |
| `grupo loc0000 1409.5 108.75 1.403` | montar um grupo de carros parados, listados nas linhas `vaga` seguintes |
| `limite minimo ColModels 40000` | exigir do limit adjuster pelo menos esse valor |

Em ordem, a cada abertura do jogo:

1. Para, com explicação, se a pasta já tiver Brasília por outra instalação ou um mundo maior que o nosso.
2. Confere o limit adjuster. Se faltar algo, pede permissão, guarda uma cópia do `.ini`, muda só as linhas necessárias e fecha o jogo.
3. Monta o mapa, se for a primeira vez ou se o `gta3.img` ou o mod tiver mudado: 1.662 arquivos em cerca de 0,15 s.
4. Aplica três remendos na memória, procurados por **assinatura de bytes**. Se ela não aparecer exatamente o número esperado de vezes, nada muda, e o registro avisa. Assim ele convive com o SilentPatch, que já faz um deles.
5. Espera o jogo pedir o ícone da janela para conferir se o Open Limit Adjuster está presente. Só nessa hora todos os outros plugins já abriram.

O registro fica em `modloader\Brasilia\Brasilia.log`. O resto entra pelo Mod Loader:

| Arquivo da pasta | Papel |
|---|---|
| `gta.dat.txt` | linhas que o Mod Loader acrescenta ao `gta.dat` |
| `models/ilha.img` | modelos, texturas, colisão, rotas e radar. Os lugares vagos são preenchidos pelo plugin |
| `data/maps/ilha/` | IDE e IPLs da ilha |
| `gta3.img/` | rotas e radar da borda do mundo, que repetem nomes do jogo |
| `brasilia.fxt` | nome da região |

### 13. Armadilhas do motor

As que mais custaram tempo, e que valem para qualquer mapa:

- **Arquivos vizinhos no IMG:** o motor lê de uma vez arquivos seguidos no índice e supõe que também estão seguidos no disco. Trocar um deles por outro no fim do IMG entrega dados errados ao vizinho. O sintoma foi "Path index 436, EOF expected". Regrave o IMG em sequência.
- **Tabelas incompletas no Mod Loader:** ele apaga do jogo as linhas que faltam no `water.dat`, no `object.dat` ou no `.ide` de um mod. O arquivo precisa ir inteiro.
- **Nome repetido entre IMGs:** vale o do primeiro IMG registrado. Arquivos soltos numa pasta `gta3.img/` têm preferência.
- **Caminho relativo num `.asi`:** o Mod Loader o desvia para a pasta do mod. Use caminho absoluto para ler os arquivos do jogo.
- **Cada canto do `water.dat` tem 7 números.** Com menos, o mar some sem erro.
- **Textura do jogo cintilando:** muitas têm só um nível. Repetidas numa fachada, cintilam de longe. O plugin cria os mipmaps que faltam.
- **Pico de prédios ao abrir:** para cada IPL de texto, o motor carrega todos os binários dele de uma vez e só depois os remove. Divida os binários entre vários IPLs de texto.
- **O `info.zon` para em 380 zonas,** e o jogo já usa quase todas. Sobrou lugar para uma.

A lista completa, com endereços e medidas, está em [docs/GTA-MOTOR.md](docs/GTA-MOTOR.md).

### 14. Como testamos

A montagem existe duas vezes: em Python, como referência, e em C, no plugin. Comparar as duas pega erros que não aparecem na tela.

| Programa | O que confere |
|---|---|
| `python -m unittest discover -s conversor` | 28 testes de monumentos, mobiliário e ilha |
| [`validar_modloader.py`](conversor/validar_modloader.py) | o que o plugin monta é idêntico, byte a byte, à referência em Python (4.549 peças na 0.3.1) |
| [`validar.py`](conversor/validar.py), [`validar_ilha.py`](conversor/validar_ilha.py) | limites do motor, ordem do IMG, faces sem área, e San Andreas intacta |
| [`validar_eagle.py`](conversor/validar_eagle.py) | choques com o Project Eagle |
| [`diagnostico.py`](conversor/diagnostico.py) | postes fora do lugar, ruas no escuro, objetos flutuando, degraus |
| [`testar.ps1`](conversor/testar.ps1) | abre o jogo, envia teclas e tira fotos |

Passar em todos não prova que o jogo funciona. Toda versão também é jogada, numa cópia do GTA.

## Gerar o mapa

Você precisa de Windows, Git Bash, Node 22+, Edge ou Chrome, Python 3.10+ e um GTA San Andreas clássico. Com este repositório e o do Supremo Motorista lado a lado:

```bash
pip install -r requirements.txt
export SM_DIR="C:/caminho/supremo-motorista"           # já com npm install
SA="C:/caminho/Grand Theft Auto San Andreas"           # só é lido

(cd exporter && node "$SM_DIR/node_modules/vite/bin/vite.js" build --config vite.config.mjs && node run.mjs)
python -X utf8 conversor/converter.py "$SA"            # uns 8 min
python -X utf8 conversor/ilha.py                       # uns 20 s
python -X utf8 conversor/modloader.py
```

O mod fica em `build/modloader/Brasilia`. Teste-o numa **cópia** do jogo. O passo a passo, com soluções para erros do exportador e um atalho que pula a conversão, está no [CONTRIBUTING.md](CONTRIBUTING.md#gerar-o-mapa).

## Aproveitar em outro mod

O código é MIT: copie o que servir, mantendo o aviso da [licença](LICENSE).

| Para | Veja |
|---|---|
| gravar DFF, TXD, COL3, IPL binário e IMG em Python | [`rw.py`](conversor/rw.py) |
| calcular sombra de contato e luz de postes por vértice | [`luz.py`](conversor/luz.py) |
| gerar rotas a partir de uma lista de ruas | [`rotas.py`](conversor/rotas.py) |
| converter `nodesN.dat` para FLA4 | `fla4`, em [`brasilia.c`](plugin/brasilia.c) |
| montar arquivos com o jogo do usuário, sem redistribuí-los | [`brasilia.c`](plugin/brasilia.c) e [`modloader.py`](conversor/modloader.py) |
| achar colisões invisíveis | [`batidas.py`](conversor/batidas.py) e `tem_area`, em [`rw.py`](conversor/rw.py) |

Um piso de 10 × 10 m, com textura, luz de dia e de noite e colisão. Rode na raiz do repositório, com numpy e Pillow:

```python
import sys; sys.path.insert(0, 'conversor')
import numpy as np, rw
from PIL import Image

ID = 19000                                                                  # troque por um id livre
pos = np.array([[-5, -5, 0], [5, -5, 0], [5, 5, 0], [-5, 5, 0]], float)     # metros, z para cima
uv  = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)
tri = np.array([[0, 1, 2], [0, 2, 3]], 'u2')                                # anti-horário, visto de fora
dia = np.full((4, 4), 255); noite = np.full((4, 4), 60); noite[:, 3] = 255  # RGBA por vértice

dff = rw.dff('meupiso', pos, uv, dia, noite, tri, np.zeros(2, 'u2'), ['meutijolo'])
txd = rw.txd([rw.tex_native('meutijolo', Image.new('RGB', (64, 64), (150, 80, 60)), False)])
col = rw.col3('meupiso', ID, pos.min(0), pos.max(0), np.zeros((0, 7)), pos, tri, np.zeros(2, 'u1'))
rw.write_img('meumapa.img', [('meupiso.dff', dff), ('meumapa.txd', txd), ('meumapa.col', col)])
```

Depois, `19000, meupiso, meumapa, 299, 0` na seção `objs` de um IDE e a posição num IPL. Conferimos que o exemplo gera o IMG, mas não o abrimos no jogo.

## Estrutura do repositório

| Pasta ou arquivo | Conteúdo |
|---|---|
| [`exporter/`](exporter) | tira a cidade do Supremo Motorista |
| [`conversor/`](conversor) | conversão, ilha, pacote, validadores e instaladores de teste. O papel de cada arquivo está no [CONTRIBUTING.md](CONTRIBUTING.md#onde-fica-cada-parte) |
| [`modelos/`](modelos) | os 20 monumentos e o código que os gera |
| [`plugin/`](plugin) | `Brasilia.asi` e os textos que vão no ZIP |
| [`docs/guia-tecnico.pdf`](docs/guia-tecnico.pdf) | artigo que explica o projeto inteiro, para estudo |
| [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) | o conversor e o instalador por dentro |
| [`docs/GTA-MOTOR.md`](docs/GTA-MOTOR.md) | formatos, limites e armadilhas do motor |
| [`docs/ILHA.md`](docs/ILHA.md) | o mundo de 24 km e o formato FLA4 |
| [`docs/MODLOADER.md`](docs/MODLOADER.md) | a pasta do mod e o plugin |
| [`docs/PROJECT-EAGLE.md`](docs/PROJECT-EAGLE.md) | a versão para o Project Eagle |
| [`docs/PLANO.md`](docs/PLANO.md) e [`docs/SUPREMO-NO-GTA.md`](docs/SUPREMO-NO-GTA.md) | o que vem a seguir |
| [`AGENTS.md`](AGENTS.md) | regras do projeto, para pessoas e IAs |

## Contribuir

Testes, correções e ideias são bem-vindos. O [CONTRIBUTING.md](CONTRIBUTING.md) explica como gerar o mapa e onde fica cada parte.

## Licença

Código sob a [licença MIT](LICENSE). A cidade vem do [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista), de Matheus Saleh; origem e licenças dos dados estão em [CREDITS.md](CREDITS.md).

Projeto de fã, gratuito e sem ligação com a Rockstar Games ou a Take-Two Interactive. Este repositório não contém arquivos do GTA. Não distribua a pasta `modloader\Brasilia` depois de abrir o jogo: o mod terá montado nela partes de arquivos da Rockstar.
