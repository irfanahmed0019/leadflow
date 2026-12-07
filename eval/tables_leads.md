### rules-v1

Label accuracy 66.7% on 33 scored leads. Routing accuracy 65.9%. Dedup 4/4. Hot recall strict 22%, protected 56%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 2 | 5 | 2 |
| Warm | 0 | 5 | 4 |
| Cold | 0 | 0 | 15 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.22 | 9 |
| Warm | 0.5 | 0.56 | 9 |
| Cold | 0.71 | 1.0 | 15 |

Field accuracy: budget_inr 2/15, decision_maker 9/9, need 20/21, timeline_days 9/12

Label misses (id, mine, system, points): [('L01', 'Hot', 'Warm', 70), ('L03', 'Hot', 'Warm', 70), ('L05', 'Hot', 'Warm', 70), ('L06', 'Hot', 'Warm', 45), ('L09', 'Warm', 'Cold', 25), ('L10', 'Warm', 'Cold', 30), ('L11', 'Warm', 'Cold', 30), ('L12', 'Warm', 'Cold', 30), ('L38', 'Hot', 'Warm', 65), ('L40', 'Hot', 'Cold', 30), ('L41', 'Hot', 'Cold', 25)]

Route misses (id, expected, got): [('L01', 'hot_booking', 'hot_review'), ('L03', 'hot_booking', 'hot_review'), ('L05', 'hot_booking', 'hot_review'), ('L06', 'hot_booking', 'warm_followup'), ('L09', 'warm_followup', 'clarify'), ('L10', 'warm_followup', 'cold_park'), ('L11', 'warm_followup', 'cold_park'), ('L12', 'warm_followup', 'cold_park'), ('L38', 'hot_booking', 'warm_followup'), ('L40', 'hot_booking', 'cold_park'), ('L41', 'hot_booking', 'clarify')]

### rules-v2

Label accuracy 93.9% on 33 scored leads. Routing accuracy 85.4%. Dedup 4/4. Hot recall strict 100%, protected 100%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 7 | 2 |
| Cold | 0 | 0 | 15 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 1.0 | 9 |
| Warm | 1.0 | 0.78 | 9 |
| Cold | 0.88 | 1.0 | 15 |

Field accuracy: budget_inr 14/15, decision_maker 9/9, need 20/21, timeline_days 12/12

Label misses (id, mine, system, points): [('L09', 'Warm', 'Cold', 20), ('L11', 'Warm', 'Cold', 30)]

Route misses (id, expected, got): [('L09', 'warm_followup', 'cold_park'), ('L11', 'warm_followup', 'cold_park'), ('L25', 'warm_followup', 'hot_review')]
