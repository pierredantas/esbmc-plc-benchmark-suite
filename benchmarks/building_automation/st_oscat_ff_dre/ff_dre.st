(* FF_DRE: OSCAT BASIC function block, wrapped in a PROGRAM so the properties can name its pins.
   OSCAT (www.oscat.de), OSCAT License Agreement for the Usage of the supplied Software Package OSCAT BASIC.
   Block text is unmodified; the PROGRAM below the block is the suite wrapper. *)
FUNCTION_BLOCK FF_DRE
VAR_INPUT
	SET : BOOL;
	D : BOOL;
	CLK : BOOL;
	RST : BOOL;
END_VAR
VAR_OUTPUT
	Q : BOOL;
END_VAR
VAR
	edge : BOOL;
END_VAR


(*
version 1.2	30. oct. 2008
programmer 	hugo
tested by	oscat

D-type flip flop with set, reset and rising clock trigger

*)

IF rst OR set THEN
	Q := NOT rst;
ELSIF clk AND NOT edge THEN
	Q := D;
END_IF;
edge := CLK;

(* revision history
hm	4. aug 2006		rev 1.0
	original version

hm	27. dec 2007	rev 1.1
	changed code for better performance

hm	30. oct. 2008	rev 1.2
	optimized performance
*)
END_FUNCTION_BLOCK

PROGRAM ff_dre_main
  VAR_INPUT
    SET : BOOL;
    D : BOOL;
    CLK : BOOL;
    RST : BOOL;
  END_VAR
  VAR_OUTPUT
    Q : BOOL;
  END_VAR
  VAR
    u : FF_DRE;
  END_VAR
  u(SET := SET, D := D, CLK := CLK, RST := RST);
  Q := u.Q;
END_PROGRAM
