# Results

All numbers come from `evaluate.py`, `testset_report.py`, `replay.py`, `cv.py` and `compare.py`; `python tables.py`
writes this page.

## Which model ships

Five-fold cross-validation, split by whole file type: each fold holds out a fifth of our files and two or three of the
outside generator's twelve open file types. The home model learns from our files only, the mixed model from ours and the
outside generator's. These files are scored without the final step that joins pieces of a chain.

| Trained on | Scored on | Mean of 5 folds | Worst fold |
| --- | --- | --- | --- |
| Home | our files | 91.8 | 90.3 |
| Home | outside types never seen | 90.1 | 84.6 |
| Mixed | our files | 91.4 | 89.5 |
| Mixed | outside types never seen | 95.5 | 89.7 |

Head-to-head on files none of the models trained on. The home model learned from our 500 files; the mixed model also
from 180 of the outside generator's files with honest counter-cases added; the shipped model averages the two. The
mixed model alone reports small pieces of long chains and honest shops spread over many pin codes as rings; the
average keeps most of its gain and less of that cost. Honest shops spread over many pin codes remain our weakest case.

| Files | Count | Home: score (recall + ring precision + ring recall) | Average (shipped): score (recall + ring precision + ring recall) | Mixed: score (recall + ring precision + ring recall) |
| --- | --- | --- | --- | --- |
| Independent benchmark, seeds 940-959 | 20 | 99.0 (49.6 + 25.0 + 24.4) | 99.9 (50.0 + 25.0 + 24.9) | 99.6 (50.0 + 24.9 + 24.7) |
| Five styles, seeds 64-67 | 20 | 95.4 (49.6 + 23.9 + 21.9) | 94.5 (49.5 + 23.2 + 21.8) | 92.9 (49.5 + 21.5 + 21.8) |
| Outside generator, 12 open types x2 | 24 | 91.6 (46.4 + 23.3 + 22.0) | 99.3 (49.9 + 25.0 + 24.4) | 99.7 (50.0 + 24.9 + 24.8) |
| Tiny rings of 3 to 5 | 4 | 94.4 (50.0 + 22.7 + 21.7) | 95.2 (50.0 + 22.9 + 22.3) | 94.6 (50.0 + 22.6 + 22.1) |
| Shops serving many pin codes | 4 | 80.1 (49.7 + 7.5 + 22.9) | 75.1 (49.5 + 2.6 + 22.9) | 74.8 (49.4 + 2.5 + 22.9) |

## Locked test

Three of the outside generator's fifteen file types were drawn at random before any training and run once, after the
shipped model was chosen. The home model is shown for reference.

| Files | Count | Average (shipped): score (recall + ring precision + ring recall) | Home: score (recall + ring precision + ring recall) |
| --- | --- | --- | --- |
| Low prevalence | 5 | 100.0 (50.0 + 25.0 + 25.0) | 100.0 (50.0 + 25.0 + 25.0) |
| Households sharing phones | 5 | 99.6 (50.0 + 25.0 + 24.6) | 98.4 (50.0 + 24.6 + 23.8) |
| Dense local market | 5 | 98.3 (50.0 + 25.0 + 23.3) | 94.2 (49.6 + 25.0 + 19.6) |

## Files in styles never used for training

Four files per style. We wrote these styles too, and fixed weaknesses after seeing an earlier batch, so this is a
development result and not a blind test. The files scored here use seeds 40-43 and the
whole detector. The head-to-head above uses four other files per style, seeds 64-67, so its average differs a little.

| Style | Score | Recall at 2% FPR | Ring precision | Ring recall | kit baseline | shared id within 3 days | isolation forest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| textbook | 96.3 | 100% | 92% | 94% | 89.5 | 90.7 | 86.4 |
| crowded | 92.1 | 99% | 83% | 88% | 20.4 | 31.7 | 30.5 |
| quiet | 97.8 | 98% | 96% | 98% | 0.0 | 0.0 | 38.6 |
| chained | 81.0 | 98% | 67% | 61% | 75.8 | 66.9 | 74.5 |
| cloned | 99.1 | 100% | 100% | 96% | 3.6 | 18.4 | 17.8 |

| Style | Attack family | Applications caught | Rings found |
| --- | --- | --- | --- |
| textbook | device farm | 100% | 29 of 29 |
| textbook | shared account | 100% | 26 of 26 |
| textbook | sim rotation | 99% | 10 of 14 |
| crowded | device farm | 100% | 24 of 24 |
| crowded | mule accounts | 99% | 32 of 40 |
| quiet | one branch burst | 100% | 24 of 24 |
| quiet | synthetic identity | 95% | 23 of 24 |
| quiet | velocity burst | 100% | 16 of 16 |
| chained | chain | 99% | 39 of 48 |
| chained | slow mule pool | 95% | 0 of 16 |
| cloned | cafe cover | 100% | 22 of 24 |
| cloned | cloned fingerprint | 100% | 32 of 32 |

## One attack family left out

Separate small models, each trained on 20 files holding the other five families and tested on four files holding only
the sixth. The right half is the same test for a model trained on 20 files covering all six families. The model we ship saw
500 files with mixed habits, so this table describes the method and not that model. Scored
without the final step that joins pieces of a chain.

| Family | Score, never seen | Applications caught | Rings found | Score, seen in training | Applications caught | Rings found |
| --- | --- | --- | --- | --- | --- | --- |
| one till | 79.1 | 100% | 37 of 52 | 94.9 | 99% | 45 of 52 |
| reset farm | 91.1 | 100% | 37 of 52 | 99.4 | 100% | 52 of 52 |
| relay | 59.2 | 86% | 22 of 52 | 99.4 | 100% | 52 of 52 |
| branch camp | 96.8 | 95% | 50 of 52 | 96.9 | 96% | 52 of 52 |
| shop cover | 73.1 | 99% | 19 of 52 | 99.0 | 100% | 52 of 52 |
| slow drip | 54.9 | 97% | 15 of 52 | 99.0 | 100% | 52 of 52 |

## Our own test set

Made by the generator the detector was trained on, so our own score here has a home advantage.

| Detector | Score | Recall at 2% FPR | Ring precision | Ring recall |
| --- | --- | --- | --- | --- |
| this detector | 97.7 | 100% | 91% | 100% |
| kit baseline | 9.1 | 0% | 6% | 30% |
| shared id within 3 days | 9.5 | 7% | 5% | 20% |
| isolation forest | 19.9 | 33% | 4% | 10% |

## Deciding as applications arrive

The same test set, replayed in time order. Each applicant is judged with only earlier applications in view, and stopped
if they rank in the top 3% so far. The first 200 rows are skipped, because there is too little to compare with; three of
the 150 ring members fall there, which leaves 147.

| Who | Stopped on arrival | Count |
| --- | --- | --- |
| Ring member number 1 | 0% | 9 |
| Ring member number 2 | 11% | 9 |
| Ring member number 3 | 44% | 9 |
| Ring member number 4-5 | 60% | 20 |
| Ring member number 6-10 | 71% | 48 |
| Ring member number 11 and later | 83% | 52 |
| All ring members | 64% | 147 |
| Honest applicants (sample) | 0.5% | 400 |

Worst time for one full pass over the file, five running at once: 34 s.
