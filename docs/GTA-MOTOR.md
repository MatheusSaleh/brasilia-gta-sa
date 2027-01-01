# O motor do GTA San Andreas: formatos, limites e armadilhas

Os endereços abaixo são do **executável 1.0**, como no [gta-reversed](https://github.com/gta-reversed/gta-reversed). O da Steam (`gta-sa.exe`, 5.971.456 bytes) é outra compilação: use-os para entender o código e ache o trecho equivalente por assinatura.

## Uso atual e limites

| Recurso | Limite | Uso do mod |
|---|---|---|
| Modelos simples (atomics) | 14.000 | 11.264, com os do jogo |
| Prédios (`CBuildingPool`) | 13.000 | 7.990 fixos e até 11.525 com as árvores e os carros parados: 2 × o que cabe perto do jogador, ou o maior IPL de texto ao abrir |
| IPLs binários | 256 | 232: 149 regiões de árvores e objetos e 83 de carros parados |
| Arquivos COL | 255 | 136 |
| TXD | 5.000 | 1.978 |
| Instâncias por IPL de texto | 4.096 | até 1.742 por arquivo |
| Geradores de carros | 500 | até 440 carregados ao mesmo tempo, de 5.426 |
| Veículos vivos | 110 | até 38 parados e 64 do trânsito |
| Pedestres vivos | 140 | jogo |
| Objetos / dummies | 350 / 2.500 | até 30 objetos a menos de 80 m do jogador e 1.870 dummies |
| Parâmetros diferentes no `object.dat` | 160 | 158, com os do jogo |
| Brilhos na tela (*coronas*) | 64 | até 24 de postes e semáforos; o resto é dos faróis |
| Memória no modo residente | 512 MiB | 365 |

`brasilia.img` tem cerca de 538 MiB depois de instalado, dos quais 251 são modelos próximos, 132 são o relevo fino das fachadas (`bsd`), 67 são modelos distantes, 30 são carros parados à distância (`loc`, montados na instalação), 4 são árvores à distância, 43 são texturas e 10 são colisões. No modo residente ficam na memória os próximos, os distantes, as árvores e as texturas. Dividir mais o chão pesa ali: com triângulos de 5,5 m perto dos postes e o modelo distante também dividido, eram 460 MiB. O processo é de 32 bits e tem o limite de 2 GiB de endereçamento.

## Distâncias

- Modelos comuns somem perto de 300 m (`MAX_LOD_DISTANCE`). Além disso, o objeto é tratado como LOD.
- No executável original, pedestres nascem **à vista** entre 42,5 e 50,5 m do jogador, e fora da vista entre 15 e 25 m. O multiplicador de velocidade vai até 1,5 com o carro rápido (`CPopulation::PedCreationDistMultiplier`, `0x6116C0` na 1.0).
- Carros de vaga (`cars` do IPL) aparecem a cerca de 160 m no jogo original e a 100 m em Brasília. Veja "Carros parados", abaixo.
- `TheCamera.m_fGenerationDistMultiplier` multiplica as distâncias de pedestres, carros de vaga e o nível de detalhe dos veículos.
- O IDE de Brasília usa 299 m para os modelos próximos. A distância é medida a partir da origem da célula.

### Trânsito e pedestres na Steam

Endereços virtuais da compilação de 5.971.456 bytes, com base de imagem `0x400000`. Os valores em metros são anteriores aos multiplicadores do motor.

| Trecho da Steam | Original | Brasília |
|---|---|---|
| `CCarCtrl::GenerateOneRandomCar` (`0x431FB0`, equivalente a `0x430050` na 1.0) | `GenerateCarCreationCoors2` (`0x425A60`) recebe raio de 160 m. À vista, o gerador verifica um teto por modelo de pelo menos 170 m e mínimos de 150 m do centro do jogador e 120 m da câmera. | Raio de 270 m, teto por modelo de pelo menos 320 m e mínimos de 250 m do jogador e da câmera. |
| `CCarCtrl::PossiblyRemoveVehicle` (`0x426990`) | 170 m à vista, com fator por modelo. Veículos fora da tela podem sair antes. | 350 m à vista, com o mesmo fator por modelo. |
| Geradores de vaga (`0x6F4334`) | Janela de 20 m antes do limite de 160 m, multiplicado pela câmera. | Janela de 20 m antes do limite de 100 m, sem o multiplicador. |
| Geração contínua de pedestres (instruções a partir de `0x6346AF`) | 42,5–50,5 m à vista. A Steam lê os valores em precisão dupla. | 120–140 m à vista, incluindo o recálculo para policiais em `0x632500`. |
| Remoção de pedestres (comparações a partir de `0x62FB93`) | 54,5 m para comuns e 65 m para os marcados para permanecer mais longe. | 250 e 270 m. |
| `CVisibilityPlugins::SetRenderWareCamera` (`0x766FE0`) | O LOD distante dos veículos usa 150 m. LOD e fade dos pedestres usam 60 e 70 m. | 350 m para veículos e 225/250 m para pedestres. |

Os limites de geração de carros em uso, carros aleatórios e pedestres civis passam de 12/45/25 para 64/60/55, respectivamente. O `popcycle.dat` duplica as duas primeiras colunas de cada horário, até 70 pedestres e 54 carros. `vehicles` no `stream.ini` passa de 12 para 22 modelos. Os pools continuam em 110 veículos e 140 pedestres.

O instalador só aplica o conjunto se todas as assinaturas aparecerem nas quantidades esperadas e as constantes conferirem. Ele reconhece duas compilações, a da Steam e a 1.0 US. Em qualquer outra, avisa e conserva população e streaming de veículos do jogo original.

### Trânsito e pedestres na 1.0 US

Os valores são os mesmos da Steam. Mudam os endereços e a precisão das constantes, que aqui é simples.

| Trecho da 1.0 | Instruções alteradas |
|---|---|
| `CCarCtrl::GenerateOneRandomCar` (`0x430050`) | raio `0x43040D`, teto por modelo `0x4319FA`, mínimos do jogador `0x431A22` e da câmera `0x431A7A` |
| `CCarCtrl::GenerateRandomCars` (`0x4341C0`) | limite de carros aleatórios `0x434222` |
| `CCarCtrl::PossiblyRemoveVehicle` (`0x424F80`) | `0x4250EE` |
| `CCarGenerator::CheckIfWithinRangeOfAnyPlayers` (`0x6F2F40`) | `0x6F30BB` |
| Geração de pedestres (`0x616650`) | `0x61677D`, `0x616792`, `0x616804` e `0x616820` |
| `CPopulation::AddToPopulation` (`0x614720`), policiais | `0x61488B` e `0x61489D` |
| `CPopulation::ManagePed` (`0x611FC0`) | `0x6120FD` e `0x612126` |
| `CVisibilityPlugins::SetRenderWareCamera` (`0x7328C0`) | `0x73293E`, `0x73295C` e `0x732976` |
| Limites iniciais de carros e pedestres | `0x56D166`, `0x56D170` e `0x610E78` |

- O teto por modelo é um imediato (`push 170.0f`), e não uma constante da `.rdata`.
- O executável "Hoodlum" de 14.383.616 bytes tem duas seções `.text`. O código do jogo está na primeira.
- Medido com CLEO, Mod Loader, SilentPatch, Open Limit Adjuster e MixSets, em 40 s de Eixo Monumental e Eixão: o carro mais próximo a surgir à vista passou de 147 para 241 m, e o pedestre, de 44 para 169 m. O MixSets pode sobrescrever parte destes valores se as opções `VehLimit`, `VehDespawnOnScr`, `VehDrawDist` ou `PedLimit` forem ativadas.

### Carros parados

Só cabem 110 veículos vivos, então os carros das vagas são de verdade apenas perto do jogador. Mais longe, um modelo parado (`locNNNN`, até 600 m) ocupa o lugar de cada grupo de vagas.

| Distância | O que se vê |
|---|---|
| até 44 m do grupo | só carros de verdade: o modelo vazio `bsbvag` está na tela e, por ser o LOD dele, o motor esconde o parado |
| 44 a 100 m | os dois juntos; o parado é 3% menor e fica por dentro |
| acima de 110 m | só o parado: o motor já removeu o carro de verdade |

A opção "distância de visão" multiplica os 44 m por até 1,8. Com o raio do grupo (20 m), a troca ainda acontece antes dos 100 m.

O instalador remenda estes trechos nos dois executáveis:

| Trecho | Original | Brasília |
|---|---|---|
| `CFileLoader::LoadCarGenerator`, IPL binário | passa `opções & 2` a quem só guarda o bit 0. Por esse defeito, nenhum gerador escapa do limite de 5 carros parados de dia e 10 de noite | `opções & 1` |
| `CCarGenerator::CheckIfWithinRangeOfAnyPlayers` | alcance de 160 m × zoom da câmera | 100 m fixos |
| `CCarCtrl::PossiblyRemoveVehicle` | carro de vaga à vista dura tanto quanto os do trânsito | sai a 110 m, à vista ou não |
| `CCarGenerator::CheckForBlockage` | raio do tamanho do carro: a vaga vizinha ocupada impede o carro de nascer | raio negativo, que só recusa sobreposição |
| `CStreaming::Init2` | volta o limite de memória para 50 MB depois de ler o `stream.ini` | 512 ou 200 MiB, conforme o modo |

**Zoom:** a distância dos modelos é multiplicada por 70 / campo de visão. Na mira do rifle ou na câmera fotográfica, o modelo parado some além dos 100 m e as vagas distantes parecem vazias enquanto durar o zoom.

## Objetos que caem, postes e semáforos

- **Quem é objeto:** um modelo com linha no `object.dat` nasce como *dummy*. A menos de 80 m do jogador ele vira objeto de verdade. Sem linha, é prédio: fica preso no chão e ocupa vaga no pool de prédios.
- **`object.dat`:** a leitura para na primeira linha que começa com `*`, no meio do arquivo. Linha nova entra antes dela. Cabem 160 conjuntos de parâmetros, e modelos com parâmetros iguais dividem o mesmo.
- **Dano ao patrimônio:** o motor soma de 30 a 60 à estatística 125 (`STAT_COST_OF_PROPERTY_DAMAGED`) quando o carro bate noutro carro parado, mas não quando derruba um objeto. Quem conta as quedas é um script paralelo posto pelo instalador (`instalar.patrimonio`): a variável global do byte 5.000 recebe 1 por peça, e a 125 recebe de 30 a 60. Uma missão guarda o valor da variável no começo e compara no fim.
- **Objeto quebrado, para o script:** `0716` e `07F0` só enxergam o que o `object.dat` manda despedaçar (efeito 200) ou trocar de modelo (efeito 1). O que é apenas arrancado (efeito 0, como as lixeiras grandes) não aparece para nenhum dos dois. `095B: HAS_OBJECT_BEEN_UPROOTED` vê, mas exige um objeto criado pelo script.
- **Arrancar e quebrar são contas separadas:** a peça sai do chão quando a batida passa do limite dela (6º número da linha) e só quebra quando batida × multiplicador (7º) passa de 150. Com o limite em 100 e o multiplicador em 1, a placa de ônibus às vezes voava inteira e não contava. O instalador acerta os dois números em tudo o que conta como dano, para a mesma batida arrancar e quebrar.
- **Rumo de uma instância:** o motor lê o quatérnio dos IPLs com o sinal trocado: `(0, 0, sen(g/2), cos(g/2))` com `g > 0` gira o objeto `−g`. Em árvore não se nota; em poste, sim. Use `mobiliario.giro`.
- **Origem do modelo:** nos postes do jogo ela fica no meio, e não no pé. Em `mlamppost`, o pé está 1,4 m para um lado e a lâmpada, 1,4 m para o outro.
- **Luz do poste:** é um efeito 2dfx do modelo, com brilho, mancha no chão e luz nos carros. Só funciona enquanto o objeto é desenhado, e o brilho some a 100 m. A mancha no chão só aparece até 40 m da câmera, com 30% da força: em San Andreas, quem clareia a rua são as cores noturnas pintadas nos vértices, e aqui também. Cabem 64 brilhos na tela, contando os faróis. `lamppost2` tem três por lâmpada e foi evitado.
- **Semáforo:** o eixo `+y` do modelo aponta para onde o carro vai. A vez vem do rumo do objeto: norte-sul de 60° a 150° e de 240° a 330°; no resto, leste-oeste.
- **Marca nas rotas:** no trecho (`navi`), os 2 bits baixos do último campo dizem a vez (1 norte-sul, 2 leste-oeste), e o bit 6 das faixas diz se ela vale para quem vai para o nó de `attachedTo` (1) ou vem dele (0). O carro para até 12 m antes do meio do trecho.
- **Pedestres:** o bit 1 da travessia faz o pedestre esperar a vez dele.

## Streaming de Brasília

- O `memory` do `stream.ini` sozinho não vale durante o jogo, porque `CStreaming::Init2` o desfaz. O executável da cópia leva o mesmo valor. Sem isso, com o mapa residente acima de 50 MB, cada modelo de carro era descartado ao chegar.
- No modo residente, `memory` e `devkit_memory` valem 524.288 KiB. Antes do fade de entrada, o script usa `REQUEST_MODEL` e `LOAD_ALL_MODELS_NOW` para os DFFs de Brasília, menos os de relevo (`bsd*`) e os carros parados (`loc*`), que carregam por distância nos dois modos. O streaming resolve os TXDs usados por esses modelos.
- `REQUEST_MODEL` marca o modelo como `MISSION_REQUIRED`. Esses modelos ficam fora da lista de descarte consultada por `DeleteRwObjectsBehindCamera`. O limite de 12.000 em `ms_rwObjectInstances` conta instâncias RenderWare, enquanto a pré-carga lê os recursos dos modelos.
- Os COLs seguem o fluxo regional. `CColStore::LoadCollision` remove explicitamente os arquivos fora da área necessária, mesmo com folga de memória e com o DFF correspondente residente.

## Formatos

- **DFF/TXD:** RenderWare `0x1803FFFF`. Cores da noite na extensão `0x253F2F9`. Texturas DXT1/DXT5.
- **COL3:** os deslocamentos contam a partir do byte 4 do bloco. Acima de 80 faces, exige grupos de faces. Coordenadas em 1/128 m.
- **IPL binário (`bnry`):** cabeçalho de 0x4C bytes, com o número de instâncias no byte 4, o de geradores de carros no 0x14, o início das instâncias no 0x1C e o dos geradores no 0x3C, e 40 bytes por instância: posição, quatérnio, id, interior/flags e LOD, que é a linha do modelo distante no IPL de texto. Cada gerador tem 48 bytes: posição, rumo em radianos, modelo, duas cores, opções, alarme, porta trancada e atrasos. O nome precisa ser `<IPL de texto>_streamN.ipl`. O limite é de 256 IPLs, porque o índice cabe em um byte.
- **IMG:** `VER2`, com setores de 2.048 bytes. A ordem dos dados no disco tem de ser a do índice (veja "Arquivos vizinhos").
- **nodesN.dat:** 64 áreas de 750 m. Cada trecho aponta para o nó de endereço menor.
- **main.scm:** o código principal começa no byte 55.976. O arquivo é da Rockstar: só o alteramos na máquina do jogador.

## Armadilhas já pagas

- **Arquivos vizinhos no IMG:** o motor lê de uma vez arquivos seguidos no índice (`m_NextIndexOnCd`) e supõe que também são seguidos no disco, sem buracos. Trocar um arquivo por outro no fim do IMG, ou repetir o setor de um arquivo em vários nomes, entrega ao vizinho os dados errados. Com o limit adjuster isso apareceu como "Path index 436, EOF expected". `instalar.junta_img` regrava tudo em sequência, e os validadores conferem. A 0.2.0 saiu com 6 quebras dessas no `brasilia.img`.
- **Textura do jogo cintilando:** muitas texturas do `gta3.img` têm um nível só. Repetidas numa fachada, cintilam ao longe. O instalador cria os mipmaps que faltam.
- **TXD pai em cadeia:** `TxdStoreFindCB` sobe pelos pais recursivamente e o streaming pede todos, então `txdp` pode ter mais de um nível.
- **Buraco entre células:** se um triângulo grande passa da borda da célula, o modelo distante de uma não encosta no próximo da vizinha enquanto ele carrega. Corte na borda.
- **DFF grande sem motivo:** se cada triângulo desloca o próprio UV, vizinhos não repartem vértices e o arquivo quase dobra. `model` usa um deslocamento só por textura e modelo.
- **Engasgo falso em teste:** `LOAD_SCENE` (03CB) para o jogo até carregar tudo em volta. Num roteiro que o repete, o FPS cai a zero sem que haja problema ao dirigir. Para medir, mova o jogador em passos pequenos e chame-o uma vez só, no começo.
- **Céu por região:** o motor escolhe o clima pela posição em San Andreas (Los Santos, deserto, San Fierro...). Sem igualar o `timecyc`, cada parte de Brasília teria um céu.

- **Pico de prédios ao abrir:** ao ler cada IPL de texto, `CIplStore::SetupRelatedIpls` carrega de uma vez todos os binários dele e só depois os remove. Por isso as árvores se dividem entre três IPLs de texto, e `validar.py` calcula o pico.
- **Modelo do jogo com pedaço de cenário:** `vgs_palm04` traz 3 m de calçada de Las Vegas no pé. `PRATO`, em `arvores.py`, enterra esse trecho.
- **Mouse morto fora do menu (corrigido na 0.1.1):** em tela cheia, o jogo destrói e recria o mouse do DirectInput ao trocar entre menu e rua, e o registro novo se perde. O remendo pula os três trechos. Recriar em modo não exclusivo **não** resolve.
- **Erro C0000135 ao abrir:** falta `xinput1_3.dll`. O instalador a extrai dos redistribuíveis da Steam.
- **Jogo parado em ~22 MB ao abrir:** é a janela "Device Selection" esperando resposta.
- **Estrelas ao sair da área inicial:** a estatística 181 precisa ser 4 (todas as cidades liberadas).
- **Cores estouradas:** o pós-processamento reforça a luz. Ajuste `BRILHO`.
- **Planos de colisão invisíveis:** a colisão é gravada em passos de 1/128 m. Uma face fina, como a do meio-fio, pode virar uma linha e ficar com normal nula. `CVector::Normalise` troca o vetor nulo por `(1, 0, 0)`. Quando os três vértices coincidem na projeção no plano YZ, o teste de arestas aceita qualquer ponto no plano vertical dentro do grupo de faces. O pacote 0.1.1 tinha 27.185 faces sem área, das quais 331 colapsavam para um ponto no plano YZ. Havia 11 em `x = 453,047`, no meio-fio norte do Eixo Monumental. `rw.col3` descarta as faces sem área e `validar.py` confere.
