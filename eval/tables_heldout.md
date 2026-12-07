### rules-v1

Label accuracy 61.5% on 13 scored leads. Routing accuracy 66.7%. Dedup 0/0. Hot recall strict 25%, protected 50%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 1 | 2 | 1 |
| Warm | 0 | 1 | 2 |
| Cold | 0 | 0 | 6 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.25 | 4 |
| Warm | 0.33 | 0.33 | 3 |
| Cold | 0.67 | 1.0 | 6 |

Field accuracy: budget_inr 1/5, decision_maker 3/3, need 8/8, timeline_days 4/5

Label misses (id, mine, system, points): [('H01', 'Hot', 'Warm', 65), ('H02', 'Hot', 'Warm', 70), ('W01', 'Warm', 'Cold', 30), ('W02', 'Warm', 'Cold', 30), ('N01', 'Hot', 'Cold', 30)]

Route misses (id, expected, got): [('H01', 'hot_booking', 'warm_followup'), ('H02', 'hot_booking', 'hot_review'), ('W01', 'warm_followup', 'cold_park'), ('W02', 'warm_followup', 'cold_park'), ('N01', 'hot_booking', 'cold_park')]

### rules-v2

Label accuracy 84.6% on 13 scored leads. Routing accuracy 86.7%. Dedup 0/0. Hot recall strict 75%, protected 75%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 3 | 1 | 0 |
| Warm | 0 | 2 | 1 |
| Cold | 0 | 0 | 6 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.75 | 4 |
| Warm | 0.67 | 0.67 | 3 |
| Cold | 0.86 | 1.0 | 6 |

Field accuracy: budget_inr 5/5, decision_maker 3/3, need 8/8, timeline_days 4/5

Label misses (id, mine, system, points): [('W02', 'Warm', 'Cold', 30), ('N01', 'Hot', 'Warm', 63)]

Route misses (id, expected, got): [('W02', 'warm_followup', 'cold_park'), ('N01', 'hot_booking', 'warm_followup')]
