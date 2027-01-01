# Como contribuir

Usa uma IA para programar? Peça que ela leia o [AGENTS.md](AGENTS.md) primeiro. O que fazer está nas [issues](https://github.com/MatheusSaleh/brasilia-gta-sa/issues), e a ordem, em [docs/PLANO.md](docs/PLANO.md).

## Sem programar

Jogue e abra uma issue com o que encontrou: lugar (de preferência com foto do mapa), o que aconteceu e a versão do seu GTA. O README lista o que ainda não foi testado.

## Gerar o mapa

Você precisa de Windows, Git Bash, Node 22+, Edge ou Chrome, Python 3.10+ e um GTA San Andreas clássico.

```bash
git clone https://github.com/MatheusSaleh/brasilia-gta-sa
git clone https://github.com/MatheusSaleh/supremo-motorista
(cd supremo-motorista && npm install)
cd brasilia-gta-sa
pip install -r requirements.txt

export SM_DIR="C:/caminho/supremo-motorista"
SA="C:/caminho/Grand Theft Auto San Andreas"
(cd exporter && node "$SM_DIR/node_modules/vite/bin/vite.js" build --config vite.config.mjs && node run.mjs)
python -X utf8 conversor/converter.py "$SA"
python -X utf8 conversor/ilha.py
python -X utf8 conversor/modloader.py
```

O mod fica em `build/modloader/Brasilia`. Copie essa pasta para o `modloader/` de uma **cópia** do GTA 1.0 US com Mod Loader e fastman92 limit adjuster. [docs/MODLOADER.md](docs/MODLOADER.md) explica como conferir.

Se o exportador disser "tempo esgotado", aumente o limite: `LIMITE_S=180 node run.mjs`. Se ele não achar o navegador, defina `NAVEGADOR` com o caminho do executável.

Para mexer só no mod, sem mudar a cidade, dá para pular o exportador e o conversor: copie a pasta `mod` do ZIP da [versão 0.2.0](https://github.com/MatheusSaleh/brasilia-gta-sa/releases/tag/v0.2.0) para `build/mod`.

## Onde fica cada parte

| Arquivo | O que faz |
|---|---|
| `exporter/` | gera a cidade do Supremo Motorista e grava a geometria em `build/geo` |
| `conversor/converter.py` | transforma a geometria em modelos, texturas, colisão e posições do GTA, em `build/mod` |
| [`modelos/`](modelos/README.md) | código e GLBs dos marcos de Brasília, com modelos próximo, distante e de colisão |
| `conversor/marcos.py` | posiciona os GLBs e troca malhas específicas sem deslocar os endereços |
| `conversor/embasamento.py` | apoia os prédios em ladeira: embasamento de concreto e pilares até o chão |
| `conversor/arvores.py` | troca as árvores da cidade pelas do jogo, faz os ipês e o desenho das árvores à distância |
| `conversor/mobiliario.py` | troca postes, placas e paradas por objetos que acendem e caem, completa as ruas escuras e põe os semáforos |
| `conversor/carros.py` | troca as caixas dos estacionamentos por carros do jogo e escolhe que vagas têm carro |
| `conversor/materiais.py` | diz que textura, escala e cor cada material recebe, e onde o estilo novo vale (`AREAS`) |
| `conversor/fachadas.py` | refaz ministérios, blocos, portarias e comércio com relevo, e veste qualquer outra parede (torres, hotéis, casas, escolas) |
| `conversor/luz.py` | sombra de contato, sombra das copas e lâmpadas, por vértice |
| `conversor/area.py` | aplica os três acima, e põe meio-fio, remendos, a serra do limite do mapa e objetos do jogo |
| `conversor/relevo.py` | alinha as peças dos viadutos do Eixão e suaviza a ladeira no leste do Eixo Monumental |
| `conversor/rw.py` | grava os formatos DFF, TXD, COL3 e IMG |
| `conversor/rotas.py` | ruas do trânsito e calçadas dos pedestres |
| `conversor/radar.py` | mapa do radar |
| `conversor/instalar.py` | copia o jogo e aplica o mod; também muda água, céu e início do jogo e monta, com arquivos do próprio jogo, o TXD de texturas e os carros parados vistos de longe |
| `conversor/ilha.py`, `costa.py` | deslocam a cidade pronta para uma ilha a leste de San Andreas, com costa, radar e rotas ([docs/ILHA.md](docs/ILHA.md)) |
| `conversor/instalar_ilha.py`, `validar_ilha.py` | instalam a ilha num GTA 1.0 com San Andreas intacta e conferem o resultado |
| `plugin/brasilia.c` | `Brasilia.asi`: monta no jogo, com os arquivos do jogador, o que não pode ir no ZIP ([docs/MODLOADER.md](docs/MODLOADER.md)) |
| `conversor/modloader.py`, `validar_modloader.py` | compilam o plugin e montam a pasta do Mod Loader; comparam o que ele monta com `instalar_ilha.py` |
| `conversor/validar.py` | confere a cópia instalada e os limites do motor |
| `conversor/diagnostico.py` | mede postes fora do lugar, ruas no escuro, objetos flutuando, degraus, ladeiras bruscas e faces de colisão sem área |
| `conversor/batidas.py` | dirige sozinho, ou acompanha quem dirige, e anota as batidas sem causa visível |
| `conversor/testar.ps1` | abre o jogo, envia teclas, tira fotos e fecha |
| `conversor/pacote.py` | monta o ZIP de Releases |

Prédios, ruas e relevo mudam no [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista), em `src/world/city/`.

Eixos: `x` do GTA = `-z` do three.js (leste), `y` = `-x` (norte), `z` = `y` (altura).

## Investigar batidas

Depois de gerar e instalar o mapa, rode `python -X utf8 conversor/batidas.py instalar "$SA" "$COPIA"`.
Comece um jogo novo na cópia e rode `python -X utf8 conversor/batidas.py registrar "$SA" "$COPIA"`.
Dirija pelo ponto suspeito e encerre o registro com Ctrl+C. O arquivo `build/batidas.json` guarda as coordenadas e as malhas de colisão próximas.

Para repetir os trajetos automáticos, acrescente `volta` ao comando de instalação do registrador e troque `registrar` por `volta` ao executá-lo. Essa modalidade também grava `build/rastro.csv`. O jogo desliga o trânsito durante o teste para isolar a colisão do mapa.

- `python -X utf8 conversor/batidas.py ponto 453 153.4 27` lista as caixas e os triângulos perto das coordenadas dadas, com o `path` da malha.
- `python -X utf8 conversor/batidas.py mapa 290 145 470 165` grava `build/mapa-colisao.png`, com faces íngremes em rosa e caixas em amarelo. Recortes aproximados também mostram as emendas de asfalto e concreto em ciano. Sem coordenadas, mostra a cidade inteira.
- `python -X utf8 conversor/instalar.py --jogo "$SA" --destino "$COPIA" --script` restaura o script normal da cópia.

## Pull requests

- Rode a verificação da tabela do [AGENTS.md](AGENTS.md) e abra o jogo antes de enviar. Diga o que você testou e em qual versão do GTA.
- **Nunca envie arquivos do GTA**, originais ou modificados: executável, `gta3.img`, `main.scm`, textos, sons ou texturas.
- Não envie modelos de outros mods sem autorização e licença registradas em `CREDITS.md`.

## Publicar uma versão

Atualize `VERSAO`, gere o mapa, rode `ilha.py`, `validar_modloader.py` e `pacote.py`, instale a partir do ZIP num jogo limpo e anexe o ZIP de `build/` a uma nova Release. Faça o mesmo com `--eagle` e `validar_eagle.py`, para o ZIP do [Project Eagle](docs/PROJECT-EAGLE.md).
