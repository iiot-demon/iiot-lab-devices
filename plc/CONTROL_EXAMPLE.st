(* Illustrative IEC 61131-3 ST logic. I/O names must be mapped in the
   OpenPLC Editor v4 and the Modbus master plugin's I/O mapping.
   T and L are signed fixed-point input words (x100) from the sensors.
   Heater and Valve must map to the respective remote Modbus coils.
   This is a logic sketch, not an auto-deployable Editor project ZIP. *)
PROGRAM TankControl
VAR
    Temp_x100 : INT;  (* mapped from temperature FC04, address 0 *)
    Level_x100 : INT; (* mapped from level FC04, address 0 *)
    Heater : BOOL;   (* mapped to heater FC05, coil 0 *)
    Valve : BOOL;    (* mapped to valve FC05, coil 0 *)
END_VAR

IF Temp_x100 < 4500 THEN
    Heater := TRUE;
ELSIF Temp_x100 > 5000 THEN
    Heater := FALSE;
END_IF;

IF Level_x100 < 3000 THEN
    Valve := TRUE;
ELSIF Level_x100 > 7000 THEN
    Valve := FALSE;
END_IF;

IF Level_x100 <= 500 THEN
    Heater := FALSE;
END_IF;
END_PROGRAM
