(* st_comp_latch_decode: composition of unmodified OSCAT BASIC blocks (SHR_4E, LTCH_4, DEC_4).
   OSCAT (www.oscat.de), OSCAT License Agreement for the Usage of the supplied Software Package OSCAT BASIC.
   Block text is copied from the suite's st_oscat_* benchmarks; the PROGRAM below the blocks is the suite wrapper. *)
FUNCTION_BLOCK SHR_4E
VAR_INPUT
	SET : BOOL;
	D0: BOOL;
	CLK: BOOL;
	RST: BOOL;
END_VAR
VAR_OUTPUT
	Q0: BOOL;
	Q1: BOOL;
	Q2: BOOL;
	Q3: BOOL;
END_VAR
VAR
	trig : R_TRIG;
END_VAR

(*
version 1.1	25. oct. 2008
programmer 	hugo
tested by		tobias

4 bit shift register with reset

*)

(* trig.Q signals a rising edge on clk *)
trig(clk := clk);

IF set OR rst THEN
	Q0 := NOT rst;
	Q1 := Q0;
	Q2 := Q0;
	Q3 := Q0;
ELSIF trig.Q THEN
	Q3 := Q2;
	Q2 := Q1;
	Q1 := Q0;
	Q0 := D0;
END_IF;



(* revision history
hm	4. aug. 2006	rev 1.0
	original version

hm	25. oct. 2008	rev 1.1
	optimized code

*)
END_FUNCTION_BLOCK

FUNCTION_BLOCK LTCH_4
VAR_INPUT
	D0 : BOOL;
	D1 : BOOL;
	D2 : BOOL;
	D3 : BOOL;
	L : BOOL;
	RST : BOOL;
END_VAR
VAR_OUTPUT
	Q0 : BOOL;
	Q1 : BOOL;
	Q2 : BOOL;
	Q3 : BOOL;
END_VAR


(*
version 1.3	14. mar. 2009
programmer 	hugo
tested by		oscat

Quad Transparent Latch with asynchronous reset


*)

(* as long as L is true, the latch is transparent and and change of D is transferred to Q *)
(* of course only when there is no asynchronous reset *)
IF rst THEN			(* if asynchronous reset then Q=0 *)
	Q0 := FALSE;
	Q1 := FALSE;
	Q2 := FALSE;
	Q3 := FALSE;
ELSIF L THEN			(* latch is transparent *)
	Q0 := D0;
	Q1 := D1;
	Q2 := D2;
	Q3 := D3;
END_IF;

(* revision history
hm	4. aug 2006	rev 1.0
	original version

hm	27. dec 2007	rev 1.1
	changed code for better performance

hm	30. oct. 2008	rev 1.2
	deleted unnecessary init with 0

hm	14. mar. 2009	rev 1.3
	removed double assignments

*)
END_FUNCTION_BLOCK

FUNCTION_BLOCK DEC_4
VAR_INPUT
	D: BOOL;
	A0: BOOL;
	A1: BOOL;
END_VAR
VAR_OUTPUT
	Q0: BOOL;
	Q1: BOOL;
	Q2: BOOL;
	Q3: BOOL;
END_VAR


(*
version 1.1	3 Mar 2007
programmer 	hugo
tested by		tobias

a bit input will be decoded to one of the 4 outputs
dependent on the Adress on A0 and A1

executioin TIME on wago 750-841 = 9us
*)

Q0 := D AND NOT A0 AND NOT A1;
Q1 := D AND A0 AND NOT A1;
Q2 := D AND NOT A0 AND A1;
Q3 := D AND A0 AND A1;

(* revision history
hm 3.3.2007	rev 1.1
	rewritten in ST for better compatibility

*)
END_FUNCTION_BLOCK

PROGRAM latch_decode_main
  VAR_INPUT
    SET : BOOL;
    D0 : BOOL;
    CLK : BOOL;
    RST : BOOL;
    L : BOOL;
    ENA : BOOL;
    A0 : BOOL;
    A1 : BOOL;
  END_VAR
  VAR_OUTPUT
    Y0 : BOOL;
    Y1 : BOOL;
    Y2 : BOOL;
    Y3 : BOOL;
    Q0 : BOOL;
    Q1 : BOOL;
    Q2 : BOOL;
    Q3 : BOOL;
  END_VAR
  VAR
    ua : SHR_4E;
    ub : LTCH_4;
    uc : DEC_4;
  END_VAR
  ua(SET := SET, D0 := D0, CLK := CLK, RST := RST);
  ub(D0 := ua.Q0, D1 := ua.Q1, D2 := ua.Q2, D3 := ua.Q3, L := L, RST := FALSE);
  uc(D := ENA, A0 := A0, A1 := A1);
  Y0 := uc.Q0 AND ub.Q0;
  Y1 := uc.Q1 AND ub.Q1;
  Y2 := uc.Q2 AND ub.Q2;
  Y3 := uc.Q3 AND ub.Q3;
  Q0 := ub.Q0;
  Q1 := ub.Q1;
  Q2 := ub.Q2;
  Q3 := ub.Q3;
END_PROGRAM
