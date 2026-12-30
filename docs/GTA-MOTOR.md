# O motor do GTA San Andreas: formatos, limites e armadilhas

Os endereços abaixo são do **executável 1.0**, como no [gta-reversed](https://github.com/gta-reversed/gta-reversed). O da Steam (`gta-sa.exe`, 5.971.456 bytes) é outra compilação: use-os para entender o código e ache o trecho equivalente por assinatura.

## Uso atual e limites

| Recurso | Limite | Uso do mod |
|---|---|---|
| Modelos simples (atomics) | 14.000 | 6.158, com os do jogo |
| Prédios (`CBuildingPool`) | 13.000 | 2.973, só os de Brasília |
| Arquivos COL | 255 | 133 |
| TXD | 5.000 | 1.939 |
| Instâncias por IPL de texto | 4.096 | 1.200 por arquivo |
| Geradores de carros | 500 | menos de 20 |
| Veículos / pedestres vivos | 110 / 140 | jogo |
| Objetos / dummies | 350 / 2.500 | jogo |

`brasilia.img` tem cerca de 296 MiB, dos quais 143 são modelos próximos, 103 são modelos distantes, 39 são texturas e 11 são colisões. O processo é de 32 bits e tem o limite de 2 GiB de endereçamento.

## Distâncias

- Modelos comuns somem perto de 300 m (`MAX_LOD_DISTANCE`). Além disso, o objeto é tratado como LOD.
- Pedestres nascem **à vista** entre 42,5 e 50,5 m do jogador, e fora da vista entre 15 e 25 m. O multiplicador vai até 1,5 com o carro rápido (`CPopulation::PedCreationDistMultiplier`, `0x6116C0`).
- Carros de vaga (`cars` do IPL) aparecem a cerca de 160 m.
- `TheCamera.m_fGenerationDistMultiplier` multiplica as distâncias de pedestres, carros de vaga e o nível de detalhe dos veículos.
- O trânsito nasce em `CCarCtrl::GenerateOneRandomCar` (`0x430050`), que o gta-reversed ainda não traduziu.
- O IDE de Brasília usa 299 m para os modelos próximos. A distância é medida a partir da origem da célula, por isso o modelo distante inclui árvores e carros estáticos.

## Streaming de Brasília

- No modo residente, `memory` e `devkit_memory` valem 409.600 KiB. Antes do fade de entrada, o script usa `REQUEST_MODEL` e `LOAD_ALL_MODELS_NOW` para os DFFs de Brasília. O streaming resolve os TXDs usados por esses modelos.
- `REQUEST_MODEL` marca o modelo como `MISSION_REQUIRED`. Esses modelos ficam fora da lista de descarte consultada por `DeleteRwObjectsBehindCamera`. O limite de 12.000 em `ms_rwObjectInstances` conta instâncias RenderWare, enquanto a pré-carga lê os recursos dos modelos.
- Os COLs seguem o fluxo regional. `CColStore::LoadCollision` remove explicitamente os arquivos fora da área necessária, mesmo com folga de memória e com o DFF correspondente residente.

## Formatos

- **DFF/TXD:** RenderWare `0x1803FFFF`. Cores da noite na extensão `0x253F2F9`. Texturas DXT1/DXT5.
- **COL3:** os deslocamentos contam a partir do byte 4 do bloco. Acima de 80 faces, exige grupos de faces. Coordenadas em 1/128 m.
- **IMG:** `VER2`, com setores de 2.048 bytes.
- **nodesN.dat:** 64 áreas de 750 m. Cada trecho aponta para o nó de endereço menor.
- **main.scm:** o código principal começa no byte 55.976. O arquivo é da Rockstar: só o alteramos na máquina do jogador.

## Armadilhas já pagas

- **Mouse morto fora do menu (corrigido na 0.1.1):** em tela cheia, o jogo destrói e recria o mouse do DirectInput ao trocar entre menu e rua, e o registro novo se perde. O remendo pula os três trechos. Recriar em modo não exclusivo **não** resolve.
- **Erro C0000135 ao abrir:** falta `xinput1_3.dll`. O instalador a extrai dos redistribuíveis da Steam.
- **Jogo parado em ~22 MB ao abrir:** é a janela "Device Selection" esperando resposta.
- **Estrelas ao sair da área inicial:** a estatística 181 precisa ser 4 (todas as cidades liberadas).
- **Cores estouradas:** o pós-processamento reforça a luz. Ajuste `BRILHO`.
- **Planos de colisão invisíveis:** a colisão é gravada em passos de 1/128 m. Uma face fina, como a do meio-fio, pode virar uma linha e ficar com normal nula. `CVector::Normalise` troca o vetor nulo por `(1, 0, 0)`. Quando os três vértices coincidem na projeção no plano YZ, o teste de arestas aceita qualquer ponto no plano vertical dentro do grupo de faces. O pacote 0.1.1 tinha 27.185 faces sem área, das quais 331 colapsavam para um ponto no plano YZ. Havia 11 em `x = 453,047`, no meio-fio norte do Eixo Monumental. `rw.col3` descarta as faces sem área e `validar.py` confere.
