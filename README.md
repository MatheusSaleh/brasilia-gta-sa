# Brasília no GTA San Andreas

Mod que acrescenta ao GTA San Andreas uma ilha com Brasília condensada: Esplanada, Congresso, Catedral, Ponte JK, Torre de TV, Eixão, superquadras e Lago Paranoá, com trânsito, pedestres e polícia. San Andreas e as missões continuam no lugar. Para chegar lá, pegue um avião em Los Santos e voe para leste.

![Congresso Nacional visto da Esplanada](docs/congresso.jpg)

| Catedral | Eixo Monumental | Noite |
|---|---|---|
| ![](docs/catedral.jpg) | ![](docs/eixo-monumental.jpg) | ![](docs/noite.jpg) |

*English: adds a condensed Brasília as an island east of San Andreas, for the classic PC game (1.0 US). San Andreas and its missions stay. Install with Mod Loader: extract the ZIP from Releases into the game folder. It also requires fastman92 limit adjuster 6.5 or newer. You need your own copy of the game. There is a separate ZIP for the Project Eagle map.*

## Instalar

Joga com o **Project Eagle**? O ZIP é outro: veja [abaixo](#project-eagle).

Você precisa de uns 600 MB livres e de:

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
| SilentPatch, Essentials Pack, MixSets, modo janela | testados juntos |
| Project Eagle | tem um ZIP próprio: veja [acima](#project-eagle) |
| Open Limit Adjuster | não funciona: derruba o jogo junto com o fastman92. O Brasília avisa |
| Mods que trocam o radar inteiro, as rotas ou o tamanho do mapa | devem conflitar; não testados |

Se funcionar ou falhar com outro mod, [conte numa issue](https://github.com/MatheusSaleh/brasilia-gta-sa/issues) e anexe `modloader\Brasilia\Brasilia.log`.

### E a versão que substitui San Andreas?

Até a 0.2.0 o mod trocava o mapa inteiro e tinha um `INSTALAR.bat`, que também aceita a versão da Steam. Ela continua em [Releases](https://github.com/MatheusSaleh/brasilia-gta-sa/releases/tag/v0.2.0), mas não recebe novidades.

## O que ainda falta

- Não há missões, hospital, delegacia nem ponto de salvamento em Brasília. Quem morre lá volta em Los Santos.
- Só a primeira missão de San Andreas foi testada com a ilha.
- Com o zoom do rifle ou da câmera fotográfica, os carros parados distantes somem enquanto o zoom durar.
- Falta testar sessões longas e saves adiantados.

O objetivo é trazer tudo do Supremo Motorista com cara de GTA San Andreas. Acompanhe pelo [roteiro](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/21).

## Contribuir

Testes, correções e ideias são bem-vindos. O [CONTRIBUTING.md](CONTRIBUTING.md) explica como gerar o mapa e onde fica cada parte.

## Licença

Código sob a [licença MIT](LICENSE). A cidade vem do [Supremo Motorista](https://github.com/MatheusSaleh/supremo-motorista), de Matheus Saleh; origem e licenças dos dados estão em [CREDITS.md](CREDITS.md).

Projeto de fã, gratuito e sem ligação com a Rockstar Games ou a Take-Two Interactive. Este repositório não contém arquivos do GTA. Não distribua a pasta `modloader\Brasilia` depois de abrir o jogo: o mod terá montado nela partes de arquivos da Rockstar.
