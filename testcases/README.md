# How we built our test cases

`python make_testset.py` draws 5,000 applications over 88 days from the generator in `sim/`, with 150 ring members in 10
rings. Sources for the numbers are in `report/ASSUMPTIONS.md`.

The honest crowd shares things too: families on one phone, returning customers, nine shops that fill forms for walk-in
customers, five workplaces that bank at one branch, and a few SIMs passed on to
someone else. A detector that flags every shared phone
will flag these people first.

Attack family: reset farm (one operator wipes the phone and buys a new SIM each time; only the retyped name, birth date and place remain)
Attack family: branch camp (recruits with their own phones, SIMs and accounts, all opened at one bank branch, filed minutes apart)
Attack family: shop cover (a ring files from a busy shop's phone, between real customers, with SIMs and accounts used in pairs)
Attack family: slow drip (one application every few days; phones and SIMs return in pairs, under edited names)
Attack family: relay (each application shares one thing with the one before it, so nothing is ever used three times)
Attack family: one till (many faces paid into a few accounts)

Every ring leaves evidence that a careful reviewer could point to; none is labelled at random.
