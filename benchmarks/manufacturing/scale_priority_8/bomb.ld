// scale_priority_8: 8 priority arbiter, 44 elements (faulted)
OTE(G0) := XIC(Req0) ;
OTE(G1) := XIC(Req1) * XIO(G0) ;
OTE(G2) := XIC(Req2) * XIO(G0) * XIO(G1) ;
OTE(G3) := XIC(Req3) * XIO(G0) * XIO(G1) * XIO(G2) ;
OTE(G4) := XIC(Req4) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) ;
OTE(G5) := XIC(Req5) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) ;
OTE(G6) := XIC(Req6) * XIO(G0) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) ;
OTE(G7) := XIC(Req7) * XIO(G1) * XIO(G2) * XIO(G3) * XIO(G4) * XIO(G5) * XIO(G6) ;
