// scale_priority_16: 16 priority arbiter, 152 elements (faulted)
OTE(G0) := XIC(Req0) ;
OTE(G1) := XIC(Req1) * XIO(G0) ;
OTE(G2) := XIC(Req2) * XIO(G0) * XIO(G1) ;
OTE(G3) := XIC(Req3) * XIO(G0) * XIO(G1) * XIO(G2) ;
OTE(G4) := XIC(Req4) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) ;
OTE(G5) := XIC(Req5) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) ;
OTE(G6) := XIC(Req6) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) ;
OTE(G7) := XIC(Req7) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) ;
OTE(G8) := XIC(Req8) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) ;
OTE(G9) := XIC(Req9) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) ;
OTE(G10) := XIC(Req10) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) ;
OTE(G11) := XIC(Req11) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) * XIO(G10) ;
OTE(G12) := XIC(Req12) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) * XIO(G10) * XIO(G11) ;
OTE(G13) := XIC(Req13) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) * XIO(G10) * XIO(G11) * XIO(G12) ;
OTE(G14) := XIC(Req14) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) * XIO(G10) * XIO(G11) * XIO(G12) * XIO(G13) ;
OTE(G15) := XIC(Req15) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) * XIO(G7) * XIO(G8) * XIO(G9) * XIO(G10) * XIO(G11) * XIO(G12) * XIO(G13) * XIO(G14) ;
