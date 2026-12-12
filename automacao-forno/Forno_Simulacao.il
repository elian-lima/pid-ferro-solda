; Forno industrial didatico - Delta DVP-SS2 - somente simulacao
; 01 - Inicializa a operacao e os atuadores virtuais
LD,M1002
RST,M11
LD,M1002
RST,M12
LD,M1002
RST,M20
LD,M1002
MOV,K0,D110

; 02 - Falha bruta: vibracao, sensor invalido ou temperatura fora dos limites
LD<,D100,K0
OUT,M7
LD>,D100,K44
OUT,M8
LD,M4
OR,M5
OR,M7
OR,M8
OUT,M10

; 03 - Memoria de alarme. Rearme com partida liberada e falha ausente
LD,M2
ANI,M18
ANI,M1002
OUT,M19
LD,M2
OUT,M18
LD,M19
ANI,M0
ANI,M10
RST,M11
LD,M10
SET,M11

; 04 - Pulso na borda de partida
LD,M0
ANI,M15
ANI,M1002
OUT,M16
LD,M0
OUT,M15

; 05 - Permissao de operar. Parada e falhas tem prioridade
LD,M16
ANI,M1
ANI,M2
ANI,M11
SET,M12
LD,M1
OR,M11
RST,M12

; 06 - Aquecimento virtual. Liga ate 29 C e desliga a partir de 31 C
LD<=,D100,K29
AND,M12
SET,M20
LD>,D100,K30
ORI,M12
OR,M11
RST,M20

; 07 - Libera esteira virtual entre 29 C e 32 C, inclusive
LD>,D100,K28
AND<=,D100,K32
AND,M12
ANI,M11
OUT,M21

; 08 - Conta a borda de presenca somente com esteira liberada
LD,M3
ANI,M17
AND,M21
AND<,D110,K32767
INC,D110
LD,M3
OUT,M17

; 09 - Zera a contagem por comando com a operacao parada
LD,M6
ANI,M12
MOV,K0,D110

; 10 - Indicador virtual de alarme
LD,M11
OUT,M22
