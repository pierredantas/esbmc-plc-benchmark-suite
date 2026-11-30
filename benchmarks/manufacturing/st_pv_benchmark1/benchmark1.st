(* postechsv/plc-release benchmark/plcverif/cmd/workspace/benchmark1 (GPL-3.0). SCL rewritten as IEC ST: BEGIN removed, & written AND;
   variables the requirements drive as free inputs are declared VAR_INPUT (initial values dropped). *)
PROGRAM Main
	VAR_INPUT
		aaa : DINT;
	END_VAR
	VAR
		bbb : DINT := 0;
		OUT : DINT;
		CYCLE : DINT := 0 ;
	END_VAR

    CYCLE := CYCLE + 1 ;
    
    IF aaa = bbb THEN
        aaa := aaa + 1;
    ELSIF aaa > bbb THEN
        bbb := bbb + 1;
    ELSIF aaa < bbb THEN
        aaa := aaa + 1;
    ELSE
        aaa := aaa + 1;
    END_IF;
    
    OUT := aaa - bbb;
END_PROGRAM