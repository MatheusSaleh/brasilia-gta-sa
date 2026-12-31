# Marcos de Brasília

Os [20 itens da revisão visual](https://github.com/MatheusSaleh/brasilia-gta-sa/issues/9#issuecomment-8261914487) têm medidas públicas e fotos de referência com licença livre. A modelagem é paramétrica. As fotos são referências visuais e ficam fora dos GLBs. As proporções foram adaptadas aos lotes condensados. A revisão do autor continua pendente.

## Como alterar um marco

1. Edite o gerador em [gerar.py](gerar.py). Use metros e os eixos do GTA, com a origem no centro do lote à altura do terreno. Em um modelo repetido, use o centro da base da instância. As faces seguem ordem anti-horária quando vistas de fora.
2. Rode `python -X utf8 modelos/gerar.py` na raiz. O comando regrava os GLBs e mostra as contagens de perto, de longe e de colisão. Versione o GLB junto com o gerador. O conversor lê os GLBs já prontos.
3. Para um prédio novo, registre o nome do marco de `scene.json` em `NOMES` e o caminho exato da malha em `TROCAS` de [marcos.py](../conversor/marcos.py). Para um caminho compartilhado, distinga os materiais e o lote em `substituir`. Não remova o grupo inteiro se ele inclui ruas ou saguões.
4. Rode `python -m unittest discover -s conversor`, converta o mapa e execute o [fluxo de verificação](../AGENTS.md). Confira o modelo de longe e de perto no jogo e compare a captura com a foto da issue do marco.

## Formato

[malha.py](malha.py) escreve glTF 2.0 binário com Y para cima. As três cenas, em ordem, são o modelo próximo, o distante e a colisão. Uma malha pode pertencer às duas cenas visuais. O limite por GLB é de 15 mil triângulos próximos e 1.500 distantes, antes do corte de faces grandes para o GTA.

O leitor implementa o formato produzido aqui. Cada nó aponta diretamente para uma malha com uma primitiva de triângulos sem índices. Os atributos são vetores de floats contíguos. O nome do material remete a `materiais.NOMES`. `COLOR_0` guarda metade do multiplicador de cor para permitir tons claros e `_NOITE` guarda a intensidade noturna. As texturas de jogo ficam na instalação do jogador.

## Onde as peças se encaixam

- Os Ministérios mantêm a fachada com letras A a P, os brises a oeste e o embasamento. O GLB acrescenta escada, passarela e anexo e substitui a colisão da lâmina. O recuo de 2,4 m e a posição dos pilares devem coincidir em `gerar.ministerios` e `fachadas.ministerio`.
- Nas superquadras de seis pavimentos o GLB acrescenta os painéis de cobogó nos núcleos de circulação. A fachada, os pilotis ajustados ao terreno e as fileiras de árvores continuam a cargo dos geradores da cidade.
- O Congresso usa a mesma superfície para o piso visual da rampa e sua colisão. `diagnostico.py` amostra três trajetos em passos de 10 cm sobre o COL3 da aproximação até a laje.
- O STF e o Planalto preservam as garagens, o saguão e o piso da praça. O Pombal e Os Candangos compartilham o modelo do mastro.
- A Ponte JK troca os arcos e acrescenta os estais. Tabuleiro, pistas e proteções laterais mantêm sua colisão. O estádio preserva arquibancada e gramado. O QG preserva o arco de quartéis e troca a concha e o obelisco.
- Nenhum gerador desloca os registros de `addresses`. Os espelhos d’água e cascatas são superfícies estáticas. Os modelos de monumentos e figuras são aproximações geométricas.
