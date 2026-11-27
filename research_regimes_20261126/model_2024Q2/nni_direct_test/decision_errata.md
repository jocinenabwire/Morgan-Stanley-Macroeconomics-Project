# Errata for decision.md (written after the step-5 freeze; decision.md itself is NOT edited)

decision.md is frozen (SHA-256 7f5305fe54262bfa9e6d814e0fc9b604cdcd1d665eea594e8a3118b2a4a3b875, recorded in sha256.txt). This file records one wording error in its descriptive section. No number, rule result or verdict is affected.

1. Section "Descriptive only", bullet "NNI bias by lead", says F-implied NNI bias is "near zero at every lead". That is inaccurate. From `scores_by_lead.csv` (column F_NNI_bias), F-implied NNI bias runs from −0.290 at lead 1 to +0.178 at lead 9, crossing zero around lead 5. N1's NNI bias (+0.02 at lead 1 rising to +0.98 at lead 9) is as stated in decision.md.

Corrected statement: N1's NNI bias rises with horizon, while F-implied NNI bias is −0.29 at lead 1 and +0.18 at lead 9. The verdict is unchanged, because the rule uses only the PPNR criteria in PREREGISTRATION §5.
