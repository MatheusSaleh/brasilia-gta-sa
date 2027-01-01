# Contexto para IAs e novos colaboradores

Leia este arquivo inteiro antes de mexer no projeto. Os outros documentos são consulta.

## O que é

Mod de mapa para o **GTA San Andreas clássico de PC** que acrescenta uma ilha com Brasília condensada (4,6 × 5,1 km) a leste de San Andreas. É instalado pelo Mod Loader. A cidade é gerada pelo código de outro projeto do mesmo autor, o [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista) (three.js), e convertida para os formatos do GTA.

**Objetivo:** levar para o GTA tudo o que existe no Supremo Motorista (corridas, facções, Dr. Caixeta, carreira, campanha), com aparência e jeito de GTA San Andreas. A ordem do trabalho está em [docs/PLANO.md](docs/PLANO.md) e nas [issues](https://github.com/MatheusSaleh/brasilia-gta-sa/issues).

## Fluxo

```
Supremo Motorista (createCity)
  → exporter/                build/geo   malhas, texturas e scene.json
  → conversor/converter.py   build/mod   brasilia.img, .ide, .ipl, info.json
  → conversor/ilha.py        build/mod-ilha   a cidade como ilha
  → conversor/modloader.py   build/modloader/Brasilia, com plugin/brasilia.c compilado
  → conversor/pacote.py      ZIP de Releases
```

O autor decidiu em 31/12/2026 que Brasília deixa de substituir San Andreas e vira uma **ilha** num jogo intacto, com as missões, instalada pelo **Mod Loader**, sem `.bat`. A conversão total parou na 0.2.0. `instalar.py` (conversão) e `instalar_ilha.py` (ilha) continuam para testes: criam uma cópia do GTA com o mapa aplicado, e o plugin reproduz o segundo byte a byte.

`build/` não vai para o git. Os comandos completos estão em [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentos

| Arquivo | Quando ler |
|---|---|
| [docs/PLANO.md](docs/PLANO.md) | para escolher o que fazer e em que ordem |
| [docs/ARQUITETURA.md](docs/ARQUITETURA.md) | antes de mudar o conversor ou o instalador |
| [docs/ILHA.md](docs/ILHA.md) | antes de mudar a versão em que Brasília é uma ilha |
| [docs/MODLOADER.md](docs/MODLOADER.md) | antes de mudar o plugin, a pasta do Mod Loader ou o pacote |
| [docs/PROJECT-EAGLE.md](docs/PROJECT-EAGLE.md) | antes de mudar a versão para o mapa do Project Eagle (`--eagle`) |
| [docs/GTA-MOTOR.md](docs/GTA-MOTOR.md) | formatos, limites do motor e armadilhas já descobertas |
| [docs/SUPREMO-NO-GTA.md](docs/SUPREMO-NO-GTA.md) | antes de criar missões ou regras de jogo |

Decisão do autor: o jogador é o CJ, e violência, polícia e dublagem seguem o GTA San Andreas, não o Supremo Motorista.

## Regras

1. **Nenhum arquivo da Rockstar no repositório ou no ZIP**, original ou modificado: executável, `gta3.img`, `main.scm`, GXT, modelos, texturas, sons. Para usar um recurso do jogo, faça referência pelo nome ou monte-o na máquina do jogador, a partir do GTA dele: o plugin ao abrir o jogo, os instaladores em Python durante a instalação.
2. **Nunca escreva na pasta do GTA original.** O instalador só lê dela e trabalha numa cópia. Não remova as travas de `instalar.py`. O plugin roda dentro do jogo do jogador e só grava em `modloader/Brasilia`. A exceção é o `.ini` do limit adjuster, com a permissão dele e uma cópia guardada.
3. **Não toque nos saves e configurações do GTA original.** A cópia usa `Documentos\GTA Brasilia User Files`. Faça backup do `gta_sa.set` dessa pasta antes de testar e devolva depois.
4. **Não altere o Supremo Motorista** a partir daqui. O exportador só lê. Mudança na cidade em si é um PR naquele repositório.
5. **`instalar.py` e `instalar_ilha.py` usam só a biblioteca padrão do Python.** Sem numpy nem Pillow. O que mudar na montagem deles muda também em `plugin/brasilia.c`.
6. **Remendos no executável são por assinatura de bytes**, com número exato de ocorrências, e não por endereço fixo. Se a assinatura não bater, avise e siga sem o remendo.
7. Textos, commits e issues em português do Brasil.
8. Instituições reais são só cenário. Personagens, ministros e empresas das missões são fictícios, como no Supremo Motorista.

## Como verificar

| Mudou | Rode |
|---|---|
| Geometria, colisão, posições | `converter.py`, `diagnostico.py`, `instalar.py`, `validar.py` e abra o jogo |
| Ilha | `python -m unittest discover -s conversor`, `ilha.py`, `instalar_ilha.py`, `validar_ilha.py` e abra o jogo |
| Plugin ou pacote | `ilha.py`, `modloader.py`, `validar_modloader.py`, `pacote.py` e instalação a partir do ZIP num jogo com espaço e acento no caminho |
| Algo da ilha ou do plugin | também `ilha.py --eagle`, `modloader.py --eagle` e `validar_eagle.py --eagle <Project Eagle>` |
| Início do jogo ou executável | `instalar.py --script` e abra o jogo |

- `conversor/validar.py` confere estrutura e limites do motor. **Passar nele não prova que o jogo funciona.**
- `conversor/diagnostico.py` mede postes fora do lugar, ruas no escuro, objetos flutuando, degraus, ladeiras bruscas e faces de colisão sem área.
- `conversor/batidas.py` procura batidas sem causa visível dentro do jogo. `instalar <GTA> <cópia> volta` põe um script de teste na cópia; com o jogo aberto, `volta` dirige sozinho pelos trajetos principais e lista cada batida com a malha que está ali. Sem a palavra `volta` na instalação, `registrar` anota as batidas de quem estiver dirigindo. `instalar.py --script` tira o script de teste.
- `conversor/testar.ps1` abre o jogo, envia teclas e mouse, tira fotos e fecha só o processo que abriu. Exemplo de plano: `"11 tecla 0D;13 tecla 0D;17 tecla 0D;25 foto rua;26 mouse 800 0;28 foto lado"`. As três primeiras teclas (Enter) passam pelo menu até o jogo.
- `instalar.py --passeio` leva o CJ a pontos de `build/passeio.json` (`[[x, y, olhar_x, olhar_y, hora], ...]`). É só para teste: rode `--script` depois para tirar.

Diga no PR o que você viu no jogo e o que não testou.

## Coordenadas

| | GTA | three.js (Supremo Motorista) |
|---|---|---|
| leste | `+x` | `−z` |
| norte | `+y` | `−x` |
| altura | `+z` | `+y` |

Então `gta = (−z, −x, y)`. O Congresso fica em `x=900, y=0`, a Rodoviária em `x=−960, y=0` e o CJ começa em `x=620, y=30`.

## Estado atual (versão 0.3.1)

**Cidade, testada na versão da Steam com a conversão total:** cidade com colisão, radar, trânsito, pedestres, dia e noite, dirigir, câmera e clique do mouse. As árvores são as do próprio GTA, e os ipês têm modelo próprio ([arvores.py](conversor/arvores.py)). Postes, semáforos, placas, paradas e bancas são objetos: os postes iluminam a rua, os carros obedecem aos semáforos e o que cai ao ser atingido soma dano ao patrimônio numa variável do script ([mobiliario.py](conversor/mobiliario.py)). Prédios, ruas e luz seguem o padrão do GTA na cidade toda, em três níveis de detalhe ([area.py](conversor/area.py)). Os carros parados são do jogo e dá para levá-los; ao longe, um modelo parado montado na instalação ocupa o lugar deles ([carros.py](conversor/carros.py)).

**Defeitos medidos:** nenhum em aberto no `diagnostico.py`. A pista sul do Eixo ainda tem 31% de inclinação em x≈975, a oeste da praça. Os quatro viadutos do Eixão passaram no teste automatizado da Steam nos dois sentidos.

**Ilha, testada na 1.0 US com limit adjuster 7.7 e, pelo Mod Loader, também 6.5:** jogo novo, voo de Los Santos a Brasília com toque na pista, trânsito, polícia, estacionamentos, queda de postes e placas, salvar e recarregar em Brasília. A primeira missão de San Andreas foi concluída no protótipo, com o mesmo mapa e o mesmo script. **Pelo Mod Loader (0.3.7 e 0.3.10):** instalar pelo ZIP, ajustar o limit adjuster, jogo novo, salvar e recarregar, abrir um save do começo do jogo feito sem o mod, desinstalar, e uso com SilentPatch, Essentials Pack e MixSets. Não testado: outras missões, sessões longas, outros mods. O que falta está em [docs/ILHA.md](docs/ILHA.md).

**Project Eagle 1.3:** versão própria, em outro lugar do mapa e com ZIP próprio. O que foi testado e o que falta está em [docs/PROJECT-EAGLE.md](docs/PROJECT-EAGLE.md).

**Não existe ainda:** missões, ponto de salvamento, interiores além dos saguões térreos.

**Não testado:** pontes de carro, lago, bordas do mapa, morte e prisão, sessões longas, Alt+Tab.
