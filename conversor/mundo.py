"""Em que mundo a ilha entra. Padrão: San Andreas intacta, num mundo de 24 km. Com --eagle: o mapa do Project Eagle, de 48 km.

O Project Eagle ocupa o lugar e os ids da versão normal, então a dele tem outra posição e outra numeração. Veja docs/PROJECT-EAGLE.md."""
import sys
EAGLE = '--eagle' in sys.argv
MUNDO = 48000 if EAGLE else 24000  # lado do mundo, em metros; San Andreas fica nos 6.000 do meio
# Deslocamento da cidade: múltiplos de 750, o lado do bloco de rota. A cidade tem chão a -1 m, e o mar do GTA fica em 0: daí os 4 m.
# No Eagle, o mar ao sul de Los Santos: sem peças, rotas nem terra desenhada no radar (a sudeste há terra prevista para versões futuras)
DX, DY, DZ = (-750, -9750, 4) if EAGLE else (6750, -750, 4)
ID0 = 130000 if EAGLE else 20000   # San Andreas usa ids abaixo de 20000; o Eagle 1.3 não usa os de 121349 a 150269
MAR = (112, 135, 173) if EAGLE else (115, 137, 172)  # cor do mar no radar
PASTA = 'mod-eagle' if EAGLE else 'mod-ilha'; PRONTA = 'modloader-eagle' if EAGLE else 'modloader'  # em build/
