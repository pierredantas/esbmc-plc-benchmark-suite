// scale_bays_16: 16 interlocked bays, 112 elements
OTE(Run0) := (XIC(Start0) + XIC(Run0)) * XIO(Stop0) * XIO(EStop) * XIO(Run1) * XIO(Run15) ;
OTE(Run1) := (XIC(Start1) + XIC(Run1)) * XIO(Stop1) * XIO(EStop) * XIO(Run2) * XIO(Run0) ;
OTE(Run2) := (XIC(Start2) + XIC(Run2)) * XIO(Stop2) * XIO(EStop) * XIO(Run3) * XIO(Run1) ;
OTE(Run3) := (XIC(Start3) + XIC(Run3)) * XIO(Stop3) * XIO(EStop) * XIO(Run4) * XIO(Run2) ;
OTE(Run4) := (XIC(Start4) + XIC(Run4)) * XIO(Stop4) * XIO(EStop) * XIO(Run5) * XIO(Run3) ;
OTE(Run5) := (XIC(Start5) + XIC(Run5)) * XIO(Stop5) * XIO(EStop) * XIO(Run6) * XIO(Run4) ;
OTE(Run6) := (XIC(Start6) + XIC(Run6)) * XIO(Stop6) * XIO(EStop) * XIO(Run7) * XIO(Run5) ;
OTE(Run7) := (XIC(Start7) + XIC(Run7)) * XIO(Stop7) * XIO(EStop) * XIO(Run8) * XIO(Run6) ;
OTE(Run8) := (XIC(Start8) + XIC(Run8)) * XIO(Stop8) * XIO(EStop) * XIO(Run9) * XIO(Run7) ;
OTE(Run9) := (XIC(Start9) + XIC(Run9)) * XIO(Stop9) * XIO(EStop) * XIO(Run10) * XIO(Run8) ;
OTE(Run10) := (XIC(Start10) + XIC(Run10)) * XIO(Stop10) * XIO(EStop) * XIO(Run11) * XIO(Run9) ;
OTE(Run11) := (XIC(Start11) + XIC(Run11)) * XIO(Stop11) * XIO(EStop) * XIO(Run12) * XIO(Run10) ;
OTE(Run12) := (XIC(Start12) + XIC(Run12)) * XIO(Stop12) * XIO(EStop) * XIO(Run13) * XIO(Run11) ;
OTE(Run13) := (XIC(Start13) + XIC(Run13)) * XIO(Stop13) * XIO(EStop) * XIO(Run14) * XIO(Run12) ;
OTE(Run14) := (XIC(Start14) + XIC(Run14)) * XIO(Stop14) * XIO(EStop) * XIO(Run15) * XIO(Run13) ;
OTE(Run15) := (XIC(Start15) + XIC(Run15)) * XIO(Stop15) * XIO(EStop) * XIO(Run0) * XIO(Run14) ;
