(* postechsv/plc-release benchmark/plcverif/cmd/workspace/benchmark12 (GPL-3.0). SCL rewritten as IEC ST: BEGIN removed, & written AND;
   variables the requirements drive as free inputs are declared VAR_INPUT (initial values dropped). *)
PROGRAM Main
	VAR_INPUT
		Activate : BOOL;
	END_VAR
	VAR
		Index    : DINT;
		Output   : DINT;
		CYCLE    : DINT := 0;
	END_VAR
	CYCLE := CYCLE + 1;
	IF Activate THEN
		Index := 1;
	ELSE
		Index := 10;
	END_IF;

	Output := 100 / Index;

	IF Activate THEN
		Index := -1;
	ELSE
		Index := 10;
	END_IF;

	Output := 100 / Index;

	IF Activate THEN
		Index := 0;
	ELSE
		Index := 10;
	END_IF;

	Output := 100 / Index;
END_PROGRAM