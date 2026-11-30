(* DEC_2: OSCAT BASIC function block, wrapped in a PROGRAM so the properties can name its pins.
   OSCAT (www.oscat.de), OSCAT License Agreement for the Usage of the supplied Software Package OSCAT BASIC.
   Block text is unmodified; the PROGRAM below the block is the suite wrapper. *)
FUNCTION_BLOCK DEC_2
VAR_INPUT
	D: BOOL;
	A: BOOL;
END_VAR
VAR_OUTPUT
	Q0: BOOL;
	Q1: BOOL;
END_VAR


(*
version 1.1	3 Mar 2007
programmer 	hugo
tested by		tobias

a bit input will be decoded to the two outputs Q0 or Q1
dependent on the value of A
A=0 decodes to Q0 and A=1 decodes to Q1

*)

Q0 := D AND NOT A;
Q1 := D AND A;

(* revision history
hm 3.3.2007	rev 1.1
	rewritten in ST for better compatibility

*)
END_FUNCTION_BLOCK

PROGRAM dec_2_main
  VAR_INPUT
    D : BOOL;
    A : BOOL;
  END_VAR
  VAR_OUTPUT
    Q0 : BOOL;
    Q1 : BOOL;
  END_VAR
  VAR
    u : DEC_2;
  END_VAR
  u(D := D, A := A);
  Q0 := u.Q0;
  Q1 := u.Q1;
END_PROGRAM
