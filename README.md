# Brasília no GTA San Andreas

Mod que troca o mapa de San Andreas por uma Brasília condensada: Esplanada, Congresso, Catedral, Ponte JK, Torre de TV, Eixão, superquadras e Lago Paranoá, com trânsito e pedestres.

![Congresso Nacional visto da Esplanada](docs/congresso.jpg)

| Catedral | Eixo Monumental | Noite |
|---|---|---|
| ![](docs/catedral.jpg) | ![](docs/eixo-monumental.jpg) | ![](docs/noite.jpg) |

*English: a total-conversion map mod that puts a condensed Brasília into the classic GTA San Andreas (PC). Download the ZIP from Releases, extract it and run `INSTALAR.bat`. You need your own copy of the game.*

## Instalar

Você precisa do **GTA San Andreas clássico de PC** (a Definitive Edition não serve), de Windows 64 bits e de uns 6 GB livres.

1. Baixe `brasilia-gta-sa-<versão>.zip` em [Releases](https://github.com/MatheusSaleh/brasilia-gta-sa/releases). O botão "Code > Download ZIP" traz só o código, sem o mapa.
2. Extraia o ZIP inteiro.
3. Abra `INSTALAR.bat`. Ele procura o jogo na Steam e pergunta onde criar a cópia e como carregar o mapa.
4. Na pasta da cópia, abra o executável do jogo e escolha **Start Game**.

O instalador trabalha numa cópia: o seu GTA original não é alterado, e a cópia usa saves e configurações próprios, em `Documentos\GTA Brasilia User Files`. Para desinstalar, apague a pasta da cópia.

Como o arquivo não tem assinatura digital, o Windows pode mostrar um aviso. O código do instalador está em [conversor/instalar.py](conversor/instalar.py).

O modo **residente**, padrão numa instalação nova, carrega os modelos de Brasília na tela preta ao começar um jogo e configura 512 MiB de streaming. O modo **normal** carrega os modelos conforme a câmera se move e configura 200 MiB. Para trocar de modo, rode `INSTALAR.bat` de novo e informe a mesma pasta da cópia. Pela linha de comando, use `--streaming residente` ou `--streaming normal`.

### Versões do jogo

| Versão | Situação |
|---|---|
| Steam (`gta-sa.exe`) | testada |
| 1.0 e outras (`gta_sa.exe`) | instalador não testado; o mapa funcionou numa 1.0 com mods |
| Já modificada | não testada; prefira um jogo limpo |

O instalador confere os arquivos antes de copiar e para se não forem os esperados. Se funcionar ou falhar numa versão não testada, [conte numa issue](https://github.com/MatheusSaleh/brasilia-gta-sa/issues).

## O que ainda falta

- Verificar se o carregamento do mapa ainda permite colisões antes de o objeto aparecer.
- Com o zoom do rifle ou da câmera fotográfica, os carros parados distantes somem enquanto o zoom durar.
- Não há missões nem ponto de salvamento, e os postes não iluminam.
- Falta testar as pontes de carro, o lago, as bordas do mapa, a volta depois de morrer ou ser preso e sessões longas.

O objetivo é trazer tudo do Supremo Motorista com cara de GTA San Andreas. Acompanhe pelo [roteiro](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/21).

## Contribuir

Testes, correções e ideias são bem-vindos. O [CONTRIBUTING.md](CONTRIBUTING.md) explica como gerar o mapa e onde fica cada parte.

## Licença

Código sob a [licença MIT](LICENSE). A cidade vem do [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista), de Matheus Saleh; origem e licenças dos dados estão em [CREDITS.md](CREDITS.md).

Projeto de fã, gratuito e sem ligação com a Rockstar Games ou a Take-Two Interactive. Este repositório não contém arquivos do GTA. Não distribua a cópia instalada: ela contém arquivos da Rockstar.
