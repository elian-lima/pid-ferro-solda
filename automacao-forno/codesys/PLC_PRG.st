(* Converte a medicao virtual em contatos do Ladder. *)
forno(
    xPartida := xPartida,
    xParada := xParada,
    xRearme := xRearme,
    xPresenca := xPresenca,
    xZerar := xZerar,
    xFalhaAtiva := xVibracao OR xFalhaSensor OR (iTemperatura < 0) OR (iTemperatura >= 45),
    xAbaixoLigar := iTemperatura <= 29,
    xAcimaDesligar := iTemperatura >= 31,
    xFaixaEsteira := (iTemperatura >= 29) AND (iTemperatura <= 32),
    xInicializando := xPrimeiroCiclo);

xPrimeiroCiclo := FALSE;
xAquecimento := forno.xAquecimento;
xEsteira := forno.xEsteira;
xAlarme := forno.xAlarme;

IF forno.xLimparContagem THEN
    iPlacas := 0;
ELSIF forno.xContarPlaca AND (iPlacas < 32767) THEN
    iPlacas := iPlacas + 1;
END_IF;
