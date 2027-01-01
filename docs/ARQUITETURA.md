# Arquitetura

## 1. Exportador (`exporter/`)

`main.js` chama `createCity(1960, 7)` do Supremo Motorista (semente 1960; mês 7 = agosto, com ipês floridos) num navegador sem janela. `run.mjs` recebe o resultado e grava em `build/geo`:

- `scene.json`: uma entrada por malha (`path`, `mats`, `count` de instâncias, `noCol`, `collider`, `surface`, `vis`), mais materiais, ruas (`roads`), endereços (`addresses`), marcos (`landmarks`), vagas da frota (`fleet`) e paradas.
- `geo_N.bin`: posições, normais, UV, cores, índices, matrizes das instâncias e cor por instância, nessa ordem, a partir de `off`.
- `tex_N.png`: texturas.

`path` identifica o objeto. Os principais: `cidade/cidade-densa/...` (quadras, comércio e as caixas das vagas, que o conversor retira), `cidade/arvores/...`, `cidade/postes` e `cidade/placas` (também retirados), `cidade/ministerios`, `cidade/congresso`.

## 2. Conversor (`conversor/converter.py`)

Leva cerca de 8 min, a maior parte na luz, e segue estas etapas:

1. Corrige o relevo das pistas (`relevo.py`, abaixo), apoia os prédios no terreno (`embasamento.py`, abaixo), aplica as matrizes e troca os eixos. Guarda triângulos visuais, triângulos de colisão e caixas.
2. Calcula a luz do dia e da noite por vértice. `BRILHO = .5` compensa o pós-processamento do GTA.
3. Divide triângulos com aresta maior que 90 m.
4. Reparte tudo em **células de 128 m**. Cada célula vira:
   - `bsbXXYY`: modelo próximo (HD), com distância de desenho de 299 m e com a colisão;
   - `lodXXYY`: modelo distante, visível até 1500 m, com objetos maiores que 5 m;
   - `bsdXXYY`: relevo fino das fachadas, visível até 160 m;
   - `bsaXXYY`: partes transparentes;
   - `lovXXYY`: árvores vistas de longe (veja "Árvores", abaixo).
5. Texturas usadas em 6 células ou mais vão para `bsbcom.txd`. As outras ficam no TXD da célula, que tem `bsbcom` como pai (`txdp`).
6. Gera radar (`radar.py`) e rotas (`rotas.py`) e grava `brasilia.img`.

### Colisão

| No Supremo Motorista | No GTA |
|---|---|
| `noCollision` | sem colisão, exceto asfalto, que dá o tipo de piso |
| `collider: 'pole'` | caixa fina na origem da instância, com raio `poleRadius` (padrão 0,22 m) × escala x, como o `poleShape` do original |
| `collider: 'box'` ou caixa alinhada menor que 100 m | caixa |
| resto | triângulos |

`rw.col3` descarta as faces que viram linha no arredondamento de 1/128 m (veja a armadilha em [GTA-MOTOR.md](GTA-MOTOR.md)). `build/colisao.npz` guarda os triângulos após esse arredondamento e a malha de origem de cada triângulo (`o`) e caixa (`ob`), que são índices em `nomes`. O registrador de batidas e o mapa de depuração usam esse arquivo.

### Marcos de Brasília (`marcos.py`)

Depois do embasamento, `Marcos.substituir` decide por caminho exato, material e lote quais malhas saem da cena. As substituições retiram visual e colisão juntos. Os complementos preservam a geometria aproveitável, como a pista da Ponte JK e os pilotis das superquadras. Os Ministérios mantêm a fachada gerada por regra, com o térreo recuado e a colisão da lâmina definida no GLB.

`Marcos.montar` usa os centros de `landmarks` e a altura do terreno. Os prédios repetidos usam a base de cada instância. `addresses` permanece como foi exportado. As faces próximas passam pela luz de `area.py`, as distantes entram no LOD e as colisões aparecem em `colisao.npz` como `cidade/marcos/<nome>`. O [guia dos modelos](../modelos/README.md) explica a geração e os limites.

### Relevo das pistas (`relevo.py`)

O Supremo Motorista sobe cada peça de viaduto (rampas, tabuleiro, faixas, guarda-corpos) pela altura de um ponto só, e em ladeira elas não se encontravam: havia paredes de até 2,1 m na pista. `relevo.py` põe as 12 peças de cada viaduto sobre uma base única, que liga a pista de um lado à do outro, e desvira as faixas que vinham de cabeça para baixo. O perfil da lombada continua o mesmo.

Ele também refaz a descida no leste do Eixo Monumental, entre o fim da praça (`x = 1302`) e a via do lago (`x = 1368`): a mesma queda, agora com inclinação constante no meio. Chão, pista, árvores e postes descem juntos. As medidas dos viadutos estão copiadas de `EIXAO`, em `layout.ts`: se mudarem lá, mude aqui.

### Árvores (`arvores.py`)

`coletar` tira da cena as árvores, as palmeiras e o buriti do Supremo Motorista e guarda só posição, tamanho e tipo. No lugar entram:

| Planta | Modelo |
|---|---|
| verdes, palmeiras e buriti | 13 modelos de `vegepart.ide`, citados pelo id. O arquivo do jogo não é copiado: o conversor só lê as medidas dos DFF no GTA de quem converte |
| ipês | `bsbipe<cor><a ou b>`, com forma e textura próprias (`bsbarv.txd`) e as cores de `props.ts` do Supremo Motorista |

- **Espécie:** `PESOS` diz o que nasce em cada lugar: copa larga em fileira ou perto de prédio, mata no Parque da Cidade e na UnB, árvore rala e arbusto no cerrado. Palmeira só onde já havia no original e nos retângulos de `PALMEIRAS` (Itamaraty, Esplanada e orla). A semente é fixa. `folga` mede a distância ao prédio mais próximo e impede copa atravessando parede.
- **Posições:** um IPL binário por região de 384 m (`bsbarvN_streamM.ipl`), dentro de `brasilia.img`. O motor só carrega as regiões perto do jogador. Os IPLs de texto `bsbarv0` a `bsbarv2` são os pais deles.
- **De perto:** o modelo do jogo aparece até 299 m. O instalador muda essa distância em `vegepart.IDE`, na cópia, só para as espécies usadas (`info['arvores']`).
- **De longe:** `lovXXYY` desenha cada árvore da célula em dois planos cruzados, com textura desenhada pelo conversor, até 1500 m. Ele é o LOD de `bsvXXYY`, um modelo vazio visível até `TROCA` (150 m): enquanto o vazio está na tela, o motor esconde os planos.
- **Colisão:** é a dos próprios modelos (`vegepart.col`, do jogo). Os ipês têm uma caixa no tronco. Em `colisao.npz`, os troncos entram como caixas `cidade/arvores`, só para o registrador de batidas.

### Carros parados (`carros.py`)

O Supremo Motorista enche os estacionamentos de caixas. `coletar` as tira da malha e da colisão e guarda posição, rumo e cor de cada vaga.

- **Que vagas têm carro:** `desimpedidas` descarta as que têm tronco, banca, ponto de ônibus ou parede em cima. `ocupar` sorteia o resto, com semente fixa: `OCUPACAO` é a fração sorteada, e `TETO` limita a 38 os carros a menos de 110 m de qualquer ponto. Por causa do teto, os pátios densos ficam mais vazios que a fração.
- **Que carro:** `QUADRA` e `MINISTERIO` dão o peso de cada modelo. A cor sai da caixa original, trocada pela mais próxima do jogo.
- **De perto:** geradores de carros em IPLs binários, um por região (`bsbcar0_streamN.ipl`), com até 100 carros cada. São carros comuns do jogo: dá para entrar e sair dirigindo.
- **De longe:** um modelo `locNNNN` por grupo de vagas, visível até 600 m. Sai vazio do conversor. O instalador o monta com os veículos do GTA do jogador, a partir de `vagas.json`, que só cita números de modelo.
- **Troca:** `bsbvag`, um modelo vazio, tem o `loc` como LOD e o esconde quando o jogador chega perto. As distâncias e os remendos do executável estão em [GTA-MOTOR.md](GTA-MOTOR.md).

### Embasamento (`embasamento.py`)

O Supremo Motorista sobe cada prédio reto pela altura de um ponto só, então em ladeira um lado ficava no ar. Antes do laço de malhas, o conversor mede o terreno ao longo da base e acrescenta malhas `cidade/embasamento/...`, que ganham colisão, luz e modelo distante como as outras:

| Prédio | Apoio |
|---|---|
| ministérios, comércio, QG, portarias, casas, quiosques | caixa de concreto 0,3 m mais larga, da base até 0,3 m abaixo do ponto mais baixo |
| saguões | o piso, as paredes e os pilares da beira descem até o chão |
| blocos sobre pilotis | cada pilar vai da laje ao chão |
| blocos em que o pilar cresceria mais de 3 m | também uma plataforma, que devolve os 3 m de altura livre |

O lado alto continua enterrado na ladeira, como no original. Prédio reto novo precisa entrar em `CHEIOS`; se faltar, `diagnostico.py` acusa.

### Prédios no padrão do GTA (`area.py`, `materiais.py`, `fachadas.py`, `luz.py`)

Vale dentro dos retângulos de `materiais.AREAS`, hoje o mapa todo. Para iterar rápido, reduza `AREAS` a uma quadra; não envie essa redução.

- **Nomes:** o exportador dá nome estável aos materiais (`road`, `walk`, `kit.parking`...). `materiais.MATERIAL` liga cada nome a textura, cor e pintura por cima. O que não tem regra continua como antes.
- **Prédios:** `materiais.gerado` reconhece o prédio pelo `path`. A casca lisa sai só do visual e `fachadas.py` a refaz a partir da caixa. **A colisão continua a original**; só os volumes do telhado ganham caixas (`cidade/telhados`). Cada quadro diz em que níveis entra.
- **Outras paredes:** `materiais.estilo` dá um estilo (`fachadas.ESTILOS`) a torres, hotéis, escolas, quartéis e casas de qualquer planta. `retangulos` transforma a casca em paredes retas e `fachada` veste cada uma, a partir da altura do terreno. `cobertura` põe casa de máquinas e antenas nas lajes.
- **Três modelos por célula:** `lodXXYY` (até 1.500 m), `bsbXXYY` (até 299 m) e `bsdXXYY` (até 160 m), só com o relevo fino: recuo das janelas, peitoris, brises e aparelhos de ar. O `bsd` se soma ao `bsb`; não o substitui.
- **Limite do mapa:** `Area.encosta` põe uma serra para fora do limite, no lugar do paredão liso. A colisão continua a parede vertical.
- **Chão:** os triângulos são cortados na borda das células de 128 m, para o próximo de uma encostar no distante da vizinha, e divididos até 5 m perto de prédio e árvore (6,5 m na grama), 8 m perto de poste e 22 m no resto. O meio-fio é só visual.
- **Luz:** `luz.oclusao` marca a cidade em voxels de 0,5 m e conta quanto céu cada vértice vê, em ladrilhos de 256 m e até 8 processos. À noite somam-se as janelas acesas e as lâmpadas.
- **Objetos do jogo** (lixeiras, bancos, orelhões): citados pelo id em `area.OBJETOS`, nos mesmos IPLs binários das árvores.
- **Texturas do jogo:** o conversor grava um `bsbgta.txd` vazio e a lista em `info['texturas']`. O instalador preenche o TXD (veja abaixo). A cadeia de pais é `bsbxXXYY → bsbcom → bsbgta`.

### Postes, semáforos, placas, paradas e bancas (`mobiliario.py`)

Essas peças saem da malha e da colisão e viram objetos soltos, nos mesmos IPLs binários das árvores.

- **Postes:** os do Supremo Motorista mantêm o lugar e o lado do braço; dos 1.475, só 25 saem, onde fica um semáforo. Pistas de 24 m usam `mlamppost` e as de 12 m, `lamppost3`. A luz já vem no modelo do jogo. `completar` acrescenta postes onde a rua fica no escuro: vias internas das superquadras, travessas e o lado das pistas largas que não tinha nenhum.
- **À distância:** o instalador aumenta de 60 para 299 m a distância de desenho dos postes e semáforos, porque o poste que não é desenhado não acende. Dali em diante, `desenha_longe` põe no `lod` um poste simples com a cabeça acesa à noite.
- **Luz na rua:** a luz do modelo quase não clareia o chão. `luz.postes` pinta uma mancha de 19 m de raio embaixo de cada lâmpada, nas cores noturnas do chão e das fachadas do modelo próximo, e o chão é dividido perto dos postes para a mancha caber nos vértices. O modelo distante e a pintura da rua ficam com os triângulos grandes, em que a mancha viraria uma ponta clara: recebem a mesma luz espalhada por igual (`MEDIA`). Dividir os dois também encheria a memória do modo residente.
- **Semáforos:** `cruzamentos` escolhe os que têm pista de 24 m, menos os viadutos do Eixão. `rotas.py` usa a mesma lista para marcar os trechos em que os carros param, então o poste e a marca nunca discordam.
- **Placas:** as 65 de endereço aproveitam a figura do Supremo Motorista, com as cores refeitas e desgaste. Ficam marrons as de `TURISTICAS`, e verdes as outras. As de `PONTOS` são novas: indicam os monumentos, com seta. Cada uma é um modelo `bsbplacaNN` ou `bsbpontoNN`.
- **Paradas e bancas:** a parada é a do jogo (`bustopm`), com a placa de ônibus ao lado. A banca é modelo próprio (`bsbbanca`) e não cai.
- **Queda:** só cai o que tem linha no `object.dat`. O instalador acrescenta as lixeiras de `DERRUBA`, copiando os parâmetros de uma peça parecida do jogo de quem instala, e as nossas placas, com a linha `PLACA_CAI`. As peças de `PATRIMONIO` e as placas contam como dano ao patrimônio (veja o instalador). Para nenhuma cair sem ser contada, `soltos` também faz com que quebrem com a mesma batida que as arranca.

Os modelos do jogo são citados por id em `JOGO`, com a posição do pé (`PE`) e da lâmpada (`LUZ`) em relação à origem.

### Rotas (`rotas.py`)

Lê `roads` e gera nós de carro e de pedestre em 64 arquivos. A altura vem da superfície de asfalto mais alta no ponto, então ruas sob viadutos precisam de atenção. O Eixo Monumental é de mão única em cada pista. Em cada chegada de um cruzamento com semáforo, a rua ganha um corte a mais: o motor manda parar antes do meio do trecho marcado, e o corte põe esse meio na linha de parada.

## 3. Instalador (`conversor/instalar.py`)

1. Acha o GTA e confere, **em memória**, se script, textos e executável são compatíveis. Só depois grava algo.
2. Copia o jogo. A pasta fica marcada com `brasilia-mod.json`, o que permite reinstalar por cima.
3. Tira de `gta.dat` e dos IMG os modelos, colisões, posições e rotas das regiões de San Andreas. Os arquivos `generic`, `interior` e `leveldes` ficam: vegetação e objetos do jogo continuam disponíveis.
4. Aplica mapa, as tabelas de objetos (`soltos`: distância de desenho em `vegepart.ide`, `dynamic.ide` e `dynamic2.ide`, e o que cai em `object.dat`), água, céu e horizonte (`timecyc`) e memória de streaming (`stream.ini`). Monta o `bsbgta.txd` com texturas do `gta3.img` do jogador, cria os mipmaps que faltam e o põe no fim do `brasilia.img` da cópia. Faz o mesmo com os carros parados: lê a versão de longe (`chassis_vlo`) de cada veículo e junta os de um grupo de vagas num só modelo, já pintado e iluminado. Se faltar alguma textura ou veículo, para antes de gravar. O céu dos climas de sol (`CEU`) é o mesmo em todas as regiões do mapa.
5. Troca o começo do `main.scm`: CJ vestido na Esplanada, sem missões, cidades liberadas. No modo residente, pede os modelos do `brasilia.ide` em lotes de 64 ainda na tela preta. O script continua ativo durante a partida e mantém os modelos pedidos. Um segundo script (`patrimonio`) conta os postes, semáforos, placas, paradas e lixeiras derrubados perto do jogador.
6. Remenda o executável da cópia para usar pasta de usuário própria, corrigir o mouse, fazer valer a memória de streaming, ampliar as distâncias de população e ajustar os carros de vaga. Quando o conjunto de assinaturas de população confere, também ajusta `popcycle.dat` e o número de modelos de veículos em `stream.ini`.

## 4. Pacote (`conversor/pacote.py`)

Junta a pasta do Mod Loader, montada por `modloader.py` a partir da ilha, e o `plugin/LEIA-ME.txt`. A versão vem do arquivo `VERSAO`. Quem monta no jogo o que depende dos arquivos da Rockstar é o plugin ([MODLOADER.md](MODLOADER.md)).

A conversão total parou na 0.2.0. `instalar.py` continua no repositório para testes e porque a ilha usa as funções dele.
