# Brasília no Project Eagle

O Project Eagle põe os Estados Unidos em volta de San Andreas, num mundo de 48 km. A versão normal de Brasília não funciona nele, e por isso há uma versão própria, feita com `--eagle`. Testado com o Eagle 1.3, de junho de 2026.

```bash
python -X utf8 conversor/ilha.py --eagle                       # build/mod-eagle
python -X utf8 conversor/modloader.py --eagle                  # build/modloader-eagle/Brasilia
python -X utf8 conversor/validar_eagle.py --eagle "$EAGLE"     # choques com o mapa do Eagle; só lê de $EAGLE
python -X utf8 conversor/pacote.py --eagle                     # o ZIP
```

## Por que a versão normal não serve

| | Versão normal | Project Eagle |
|---|---|---|
| `gta3.img` | tem as texturas e os carros que montamos | vazio (2 KB); o conteúdo está em uns 60 IMGs, em `S&S/CDimages` |
| Lugar da ilha | leste de San Andreas | ali estão Cordillera, Jackalope, Wichska e Redland |
| Ids dos modelos | 20000 a 28234 | 7.248 deles já são do Eagle |
| Mundo | 24 km | 48 km, com 4.096 blocos de rota e 9.216 de radar |
| IMG dentro do mod | o Mod Loader acha | o Eagle desliga essa parte (`gta3.std.stream=0`) |

A 0.3.0 parava em "o gta3.img não tem as texturas do jogo original", mas antes disso perguntava se podia ajustar o limit adjuster e **encolhia o mundo do Eagle para 24 km**. Quem respondeu Sim precisa voltar a `48000` as cinco opções `... map size` do `fastman92limitAdjuster_GTASA.ini`. Agora o plugin reconhece o Eagle, e qualquer outro mapa com mundo maior que o nosso, e para sem mudar nada.

## O que muda na versão para o Eagle

Os valores estão em [`conversor/mundo.py`](../conversor/mundo.py).

- **Lugar:** deslocamento (−750, −9750, +4), no mar ao sul de Los Santos. O sudeste também não tem peças, mas o radar do Eagle já desenha terra ali, prevista para uma versão futura.
- **Ids:** a partir de 130000, numa faixa livre de 121349 a 150269. O campo de id do COL só tem 16 bits: vai truncado, e o motor acha o modelo pelo nome, como nas colisões do próprio Eagle.
- **Fontes:** texturas e carros parados saem do primeiro IMG do `default.dat` ou do `gta.dat` que tiver o arquivo.
- **Rotas e radar:** só os blocos da ilha. Os do resto do mundo são os do Eagle, e o `ROADBLOX.DAT` também.
- **IMG na frente:** o Eagle tem blocos vazios de rota e radar com os mesmos nomes dos nossos, e vale o primeiro IMG registrado. O plugin grava na pasta do mod uma cópia do `default.dat` com o nosso IMG na primeira linha. Sem isso a cidade aparece, mas sem trânsito e com mar no radar.
- **Mar:** o do Eagle já cobre o mundo todo. O plugin só recorta nele o vão da ilha.
- **Limit adjuster:** os limites do Eagle já bastam. O `.ini` não muda.

## Mods que derrubam o Eagle

Não têm a ver com Brasília: acontece também sem ela. Os dois vêm no Essentials Pack.

- `CLEO/CLEO+.cleo`: queda ao começar um jogo novo.
- `III.VC.SA.WindowedMode.asi`: queda ao desenhar a primeira tela do jogo, dentro do `PECore.asi`.

O resto do Essentials Pack e o MixSets abriram sem problema.

## Testado

Jogo novo, trânsito, pedestres, estacionamentos, radar, noite, Dodo nos dois aeroportos, ida a cinco lugares do Eagle e volta, salvar e recarregar em Brasília. Os saves do Eagle ficam em `Documentos\Project Eagle User Files`, qualquer que seja o executável.

## Falta

- O GPS e a previsão do tempo do Eagle usam arquivos próprios (`pecore_gps_graph.pegg`, `weather_graph_grid.pewg`), que não conhecem Brasília: o GPS não traça rota na ilha.
- Testar o voo inteiro, missões, sessões longas, e saves feitos no Eagle antes de instalar Brasília.
- Cada versão nova do Eagle pode ocupar o lugar ou os ids: rode `validar_eagle.py` com ela.
