(* O PID e calculado no CLP simulado. A planta fica no Python. *)
xNovaAmostra := diSolicitacao <> diResposta;
(* MainTask = 20 ms: 200 ciclos sem nova amostra equivalem a cerca de 4 s. *)
IF xNovaAmostra THEN
    uiSemAmostra := 0;
ELSIF uiSemAmostra < 201 THEN
    uiSemAmostra := uiSemAmostra + 1;
END_IF;
xWatchdog := uiSemAmostra >= 200;
xInvalido := (rTemperatura < 0.0) OR (rTemperatura >= rLimite)
    OR (rSetpoint <= 0.0) OR (rSetpoint >= rLimite)
    OR (rDt < 0.1) OR (rDt > 3.0)
    OR (rKp < 0.0) OR (rKi < 0.0) OR (rKd < 0.0) OR (rFiltroD < 0.0);

forno(
    xPartida := xPartida,
    xParada := xParada,
    xRearme := xRearme,
    xPresenca := xPresenca,
    xZerar := xZerar,
    xFalhaAtiva := xVibracao OR xFalhaSensor OR xInvalido OR xWatchdog,
    (* Aqui, as redes de aquecimento fornecem permissao ao PID. *)
    xAbaixoLigar := TRUE,
    xAcimaDesligar := FALSE,
    xFaixaEsteira := ABS(rTemperatura - rSetpoint) <= rFaixa,
    xInicializando := xPrimeiroCiclo);
xPrimeiroCiclo := FALSE;
xHabilitado := forno.xAquecimento AND NOT forno.xAlarme;
xEsteira := forno.xEsteira;
xAlarme := forno.xAlarme;
IF forno.xLimparContagem THEN
    iPlacas := 0;
ELSIF forno.xContarPlaca AND (iPlacas < 32767) THEN
    iPlacas := iPlacas + 1;
END_IF;

IF xNovaAmostra THEN
    rPasso := LIMIT(0.1, rDt, 3.0);
    rErro := rSetpoint - rTemperatura;
    rP := rKp * rErro;
    (* Derivada na medicao, com filtro de primeira ordem: sem kick do setpoint. *)
    rDerivada := rDerivada + rPasso / (rFiltroD + rPasso)
        * ((rTemperatura - rAnterior) / rPasso - rDerivada);
    rD := -rKd * rDerivada;
    rAnterior := rTemperatura;
    IF xHabilitado THEN
        rCandidataI := rI + rKi * rErro * rPasso;
        rNaoLimitada := rP + rCandidataI + rD;
        (* Anti-windup por integracao condicional. *)
        IF ((rNaoLimitada >= 0.0) AND (rNaoLimitada <= 100.0))
            OR ((rNaoLimitada > 100.0) AND (rErro < 0.0))
            OR ((rNaoLimitada < 0.0) AND (rErro > 0.0)) THEN
            rI := LIMIT(-100.0, rCandidataI, 100.0);
        END_IF;
        rPotencia := LIMIT(0.0, rP + rI + rD, 100.0);
    ELSE
        rI := 0.0;
        rPotencia := 0.0;
    END_IF;
    diResposta := diSolicitacao;
END_IF;
IF NOT xHabilitado THEN
    rPotencia := 0.0;
    rI := 0.0;
END_IF;
xAquecimento := xHabilitado AND (rPotencia > 0.0);
