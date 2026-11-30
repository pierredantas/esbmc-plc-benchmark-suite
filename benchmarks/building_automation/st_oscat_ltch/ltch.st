(* LTCH: OSCAT BASIC function block, wrapped in a PROGRAM so the properties can name its pins.
   OSCAT (www.oscat.de), OSCAT License Agreement for the Usage of the supplied Software Package OSCAT BASIC.
   Block text is unmodified; the PROGRAM below the block is the suite wrapper. *)
FUNCTION_BLOCK LTCH
VAR_INPUT
	D : BOOL;
	L : BOOL;
	RST : BOOL;
END_VAR
VAR_OUTPUT
	Q : BOOL;
END_VAR


(*
version 1.2	30. oct. 2008
programmer 	hugo
tested by	oscat

Transparent Latch with asynchronous reset


*)

(* as long as L is true, the latch is transparent and and change of D is transferred to Q *)
(* of course only when there is no asynchronous reset *)
IF rst THEN				(* if asynchronous reset then Q=0 *)
	Q := FALSE;
ELSIF L THEN			(* latch is transparent *)
	Q := D;
END_IF;


(* revision history
hm	4. aug 2006		rev 1.0
	original version

hm	27. dec 2007	rev 1.1
	changed code for better performance

hm	30. oct. 2008	rev 1.2
	deleted unnecessary init with 0

*)
END_FUNCTION_BLOCK

PROGRAM ltch_main
  VAR_INPUT
    D : BOOL;
    L : BOOL;
    RST : BOOL;
  END_VAR
  VAR_OUTPUT
    Q : BOOL;
  END_VAR
  VAR
    u : LTCH;
  END_VAR
  u(D := D, L := L, RST := RST);
  Q := u.Q;
END_PROGRAM
