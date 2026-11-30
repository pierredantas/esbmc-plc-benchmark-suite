(* postechsv/plc-release benchmark/plcverif/cmd/workspace/benchmark8 (GPL-3.0). SCL rewritten as IEC ST: BEGIN removed, & written AND;
   variables the requirements drive as free inputs are declared VAR_INPUT (initial values dropped). *)
FUNCTION_BLOCK USER_INC
	VAR_INPUT
		In : DINT;
	END_VAR
	VAR_OUTPUT
		Out : DINT;
	END_VAR

	Out := In + 1;
END_FUNCTION_BLOCK

FUNCTION_BLOCK USER_DEC
	VAR_INPUT
		In : DINT;
	END_VAR
	VAR_OUTPUT
		Out : DINT;
	END_VAR

	Out := In - 1;
END_FUNCTION_BLOCK

PROGRAM Main
	VAR_INPUT
		Counter1 : DINT;
	END_VAR
	VAR
		A        : DINT;
		INCFUN   : USER_INC;
		DECFUN   : USER_DEC;
		CYCLE    : DINT := 0;
	END_VAR

	CYCLE := CYCLE + 1;
	INCFUN(In := Counter1);
	DECFUN(In := Counter1);
	A := INCFUN.Out - DECFUN.Out;
END_PROGRAM