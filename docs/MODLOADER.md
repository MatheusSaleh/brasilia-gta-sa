# Brasília pelo Mod Loader

É a forma de distribuir o mod desde a 0.3.0. O jogador extrai o ZIP na pasta do jogo e tudo fica em `modloader/Brasilia`. O mapa é o da [ilha](ILHA.md).

## Gerar e conferir

```bash
python -X utf8 conversor/converter.py "$SA"            # build/mod
python -X utf8 conversor/ilha.py                       # build/mod-ilha
python -X utf8 conversor/modloader.py                  # build/modloader/Brasilia, com o plugin compilado
python -X utf8 conversor/validar_modloader.py "$SA10"  # monta sem abrir o jogo e compara com instalar_ilha.py
python -X utf8 conversor/pacote.py                     # build/brasilia-gta-sa-<versão>.zip
```

O compilador é o pacote `ziglang` do `requirements.txt`. Para testar no jogo, copie `build/modloader/Brasilia` para o `modloader/` de uma **cópia** do GTA 1.0 US com Mod Loader e fastman92 limit adjuster.

## Quem faz o quê

| Peça | Como entra |
|---|---|
| modelos, posições e colisão da ilha | `models/ilha.img` e `data/maps/ilha/`, citados em `gta.dat.txt`. O Mod Loader acrescenta ao `gta.dat` as linhas que acha em qualquer `.txt` do mod |
| nome da região | zona em `bsbzona.ipl` e texto em `brasilia.fxt`. O `info.zon` e os GXT não mudam |
| rotas e radar da borda do mundo | soltos em `gta3.img/`, vazios e de mar |
| rotas e radar de San Andreas, texturas, carros parados distantes | `Brasilia.asi` monta no `ilha.img`, com o `gta3.img` do jogador |
| `water.dat`, `object.dat`, `ROADBLOX.DAT` e três `.ide` | `Brasilia.asi` grava inteiros na pasta do mod |
| remendos do executável | `Brasilia.asi`, na memória, por assinatura |

`main.scm`, `gta3.img`, textos e `data/` do jogo não são gravados.

## O plugin (`plugin/brasilia.c`)

Roda no `DllMain`, antes de o jogo ler o mapa, e segue `brasilia.dat`, que `modloader.py` gera a partir de `info.json` e `vagas.json`. A montagem leva cerca de 0,1 s e só se repete se o `gta3.img` ou os arquivos do mod mudarem (`montado.txt`). O registro fica em `Brasilia.log`.

Antes de montar, ele confere o fastman92 limit adjuster. Se faltar alguma opção de `LIMITES`, pede permissão, guarda o `.ini` como `.antes-de-brasilia` (ou `-2`, `-3`..., se já houver uma cópia), muda só essas linhas e fecha o jogo, porque o limit adjuster já leu o arquivo. Um limite maior que o nosso fica como está; os de `EXATOS` (tamanho do mundo) têm de ser iguais. Os de `OPCIONAIS` podem faltar: a 6.5, que é a mais fácil de achar para baixar, não tem `Fix crashes on newer systems`. O ZIP dela também não traz o `.ini`; o próprio limit adjuster o cria ao abrir.

Antes disso, ele olha o `gta.dat` do jogo. Se Brasília já estiver lá, a pasta é a conversão total ou uma cópia de `instalar_ilha.py`, e o plugin explica e fecha o jogo.

A lógica de montagem existe duas vezes: em C no plugin e em Python em `instalar.py` e `instalar_ilha.py`. **Mude as duas juntas.** `validar_modloader.py` compara o resultado byte a byte.

## Armadilhas

- **Tabelas incompletas:** o Mod Loader apaga do jogo as linhas que faltam no `water.dat`, `object.dat` ou `.ide` de um mod. Não dá para distribuir só as novas.
- **Nome repetido entre IMGs:** vale o do primeiro IMG. Os `nodes0` a `nodes63` e `radar00` a `radar143` do mundo grande repetem nomes do `gta3.img`, então vão soltos, que têm preferência.
- **Caminho relativo:** o Mod Loader desvia os do plugin para a pasta do mod. `data\water.dat` abria o nosso, não o do jogo. Use caminho absoluto.
- **Ordem do IMG:** veja "Arquivos vizinhos" em [GTA-MOTOR.md](GTA-MOTOR.md). Os lugares vagos ficam no fim do índice, na ordem em que o plugin os preenche.
- **Open Limit Adjuster:** derruba o jogo junto com o fastman92. O plugin avisa quando o jogo pede o ícone da janela. `CreateWindowExA` não serve para isso, porque os mods de modo janela trocam o mesmo ponto.
- **SilentPatch** já aplica o nosso remendo do mouse. O registro diz "já estava aplicado".
- **Desinstalar** exige voltar o `.ini` do limit adjuster: sem o mod, um mundo de 24 km deixa San Andreas com rotas e radar nos lugares errados.
- **Mapas maiores:** se o `.ini` já tem um mundo maior que o nosso, é de outro mapa, e o plugin para sem mudá-lo. A 0.3.0 o encolhia. O Project Eagle tem versão própria: [PROJECT-EAGLE.md](PROJECT-EAGLE.md).

## Falta

- Confirmar se a licença do limit adjuster permite distribuí-lo. Hoje o jogador o baixa à parte.
- Testar missões além da primeira, sessões longas e saves adiantados. Um save do começo do jogo, feito sem o mod, abriu e Brasília apareceu. Nele pode faltar o Dodo, porque o save guarda as vagas dos IPLs de texto.
