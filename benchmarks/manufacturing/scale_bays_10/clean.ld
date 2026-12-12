// scale_bays_10: 10 interlocked bays, 70 elements
OTE(Run0) := (XIC(Start0) + XIC(Run0)) * XIO(Stop0) * XIO(EStop) * XIO(Run1) * XIO(Run9) ;
OTE(Run1) := (XIC(Start1) + XIC(Run1)) * XIO(Stop1) * XIO(EStop) * XIO(Run2) * XIO(Run0) ;
OTE(Run2) := (XIC(Start2) + XIC(Run2)) * XIO(Stop2) * XIO(EStop) * XIO(Run3) * XIO(Run1) ;
OTE(Run3) := (XIC(Start3) + XIC(Run3)) * XIO(Stop3) * XIO(EStop) * XIO(Run4) * XIO(Run2) ;
OTE(Run4) := (XIC(Start4) + XIC(Run4)) * XIO(Stop4) * XIO(EStop) * XIO(Run5) * XIO(Run3) ;
OTE(Run5) := (XIC(Start5) + XIC(Run5)) * XIO(Stop5) * XIO(EStop) * XIO(Run6) * XIO(Run4) ;
OTE(Run6) := (XIC(Start6) + XIC(Run6)) * XIO(Stop6) * XIO(EStop) * XIO(Run7) * XIO(Run5) ;
OTE(Run7) := (XIC(Start7) + XIC(Run7)) * XIO(Stop7) * XIO(EStop) * XIO(Run8) * XIO(Run6) ;
OTE(Run8) := (XIC(Start8) + XIC(Run8)) * XIO(Stop8) * XIO(EStop) * XIO(Run9) * XIO(Run7) ;
OTE(Run9) := (XIC(Start9) + XIC(Run9)) * XIO(Stop9) * XIO(EStop) * XIO(Run0) * XIO(Run8) ;
