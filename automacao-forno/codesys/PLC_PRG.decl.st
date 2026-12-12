PROGRAM PLC_PRG
VAR
    xPartida : BOOL;
    xParada : BOOL;
    xRearme : BOOL;
    xPresenca : BOOL;
    xVibracao : BOOL;
    xFalhaSensor : BOOL;
    xZerar : BOOL;
    iTemperatura : INT := 25; (* Entrada virtual, em graus Celsius. *)

    xAquecimento : BOOL;
    xEsteira : BOOL;
    xAlarme : BOOL;
    iPlacas : INT;

    forno : FB_Forno;
    xPrimeiroCiclo : BOOL := TRUE;
END_VAR
