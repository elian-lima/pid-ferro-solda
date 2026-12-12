PROGRAM PLC_PRG
VAR
    xPartida, xParada, xRearme, xPresenca, xVibracao, xFalhaSensor, xZerar : BOOL;
    rTemperatura : REAL := 25.0;
    rSetpoint : REAL := 60.0;
    rKp : REAL := 3.0;
    rKi : REAL := 0.04;
    rKd : REAL := 10.0;
    rFiltroD : REAL := 5.0;
    rDt : REAL := 1.0;
    rLimite : REAL := 75.0;
    rFaixa : REAL := 2.0;
    diSolicitacao : DINT;
    diResposta : DINT;
    rPotencia, rErro, rP, rI, rD : REAL;
    xAquecimento, xEsteira, xAlarme : BOOL;
    iPlacas : INT;
    forno : FB_Forno;
    uiSemAmostra : UINT;
    xPrimeiroCiclo : BOOL := TRUE;
    xNovaAmostra, xHabilitado, xInvalido, xWatchdog : BOOL;
    rAnterior : REAL := 25.0;
    rDerivada, rCandidataI, rNaoLimitada, rPasso : REAL;
END_VAR
