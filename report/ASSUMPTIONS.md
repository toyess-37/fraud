# Generator assumptions

A source shows that a thing happens; it does not prove the number we gave it, so each row says which is which.

Every number below sits in `REALISTIC` in `sim/world.py` or in `FAMILIES` in `sim/crews.py`. "Assumed" means we found
no public figure and chose one; those are the places to push back on.

## Rules that shape the data

| Rule | What it changes here | Source |
| --- | --- | --- |
| A loan is paid into the borrower's own bank account, with limited exceptions such as co-lending and payments for a stated end use | The payout account is in every row and a ring cannot avoid having some. Some honest families here still share one; we assume a joint account | RBI Digital Lending Directions 2025, para 9 [1] |
| A lending app may not read contacts, call logs, files or telephony functions | No such field exists in the generator or the detector | Same, para 12(i) [1] |

## Honest applicants

| Assumption | Value | Basis |
| --- | --- | --- |
| Ticket size | Steps from 1,000 to 50,000, mean about 12,800 | Average digital NBFC personal loan: 9,786 in FY25, 18,802 in Apr-Jun 2026 [2][3] |
| Towns | 90 Tier 2-4 sorting districts, weighted towards a few | About 40% of sanctioned value goes to Tier III and beyond [2]. The weighting is assumed |
| People share phones | 3.5% of rows come from families on one handset | 76.3% of rural women aged 15+ used a mobile in the last three months but 48.4% own one [4]. The 3.5% is assumed |
| Shops fill forms for customers | 9 shops, 6 to 45 customers each, one handset per shop | 5.8 lakh village entrepreneurs; 3,000 crore lent through them since July 2023 [5]. Shop count is assumed |
| Habits overlap | One in ten applications by families and returning customers is filed on a shop's phone | Assumed |
| Co-workers apply together | 5 workplaces, same pin and same salary branch | Assumed. Included because it is the innocent twin of the "branch camp" ring |
| Repeat applications | 4% of rows, same person and account, sometimes a new phone or SIM | Assumed |
| Birth date of 1 January | 6% | UIDAI records 1 January when only an age is known [6]. The share is assumed |
| A SIM seen on two strangers | 0.2% of rows | Assumed: a SIM lent or handed on. Reissue by the operator cannot explain it, because a number rests for at least 90 days [7] and the file spans 88 |
| Time of day and festival days | Afternoon and evening peaks, a quarter of rows on a few busy days | Assumed |

## Rings

Ring members are 3.0% of rows in the test set we submit, and 4-8% when the generator fills a file itself. Published
rates sit near the lower figure (suspected fraud in India in 2025: 3.1% at account creation, 2.6% in financial
services [8]); the contest asks for 2-10%.

| Family | What the crew does | What it cannot hide | Basis |
| --- | --- | --- | --- |
| One till | Many faces paid into a few accounts, 2 to 5 loans each | Accounts and their branches | Motivated by 8.5 lakh mule accounts found in 700+ branches [9]. Loans per account are assumed |
| Reset farm | One operator, phone wiped and new SIM each time, name and birth date retyped with small edits | The person underneath | Motivated by the telecom department's ASTR tool, which looks for one face under many names [10]. That names and birth dates alone are enough is our assumption |
| Relay | Each application shares one thing with the previous one; nothing is ever used three times | The chain | Assumed: our reading of how a crew would avoid "three on one device" rules |
| Branch camp | Recruits with their own phones, SIMs and fresh accounts, all opened at one branch | Branch, rhythm, amounts | Hypothetical. The same findings average over 1,000 accounts per branch [9], but say nothing about loans or timing |
| Shop cover | Ring applies on a busy shop's phone between real customers | Accounts and SIMs used in pairs | Assumed |
| Slow drip | A handler keeps a few SIMs and phones and files one application every few days | SIMs and phones in pairs, edited names | Motivated by a police case: handler kept the SIMs; 50-60 instant loans is a preliminary finding [11]. The slow rhythm is assumed |

## Where the generator is unrealistic

* Names, towns and banks are short hand-written lists. Real files have far more variety, which helps a detector.
* Nobody in the honest crowd is careless in odd ways: no shared family bank branch by birth year, no agents who
  mistype one customer's details into the next form.
* Crews never change habits half way, never merge, and never test the detector and adapt.
* Pin codes are the sorting district's first office plus a small offset, so a few may not be in use.
* UPI IDs are in the brief but not in the published schema, so they are not generated.

## Sources

1. RBI (Digital Lending) Directions, 2025: https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12848
2. Business Today on FACE data, 1 Oct 2026: https://www.businesstoday.in/personal-finance/story/small-ticket-loans-drive-indias-digital-lending-boom-average-ticket-size-rises-to-rs18802-says-report-559112-2026-10-01
3. IBEF on FACE data for FY25: https://www.ibef.org/news/fintech-deepens-access-to-formal-credit-with-11-crore-loans-in-fy25
4. Comprehensive Modular Survey: Telecom 2025, MoSPI, last table: https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/may/doc2025529560001.pdf
5. Ministry of Electronics and IT, Sept 2025: https://negd.gov.in/wp-content/uploads/2025/09/PIB2166898.pdf
6. Scroll on UIDAI's statement: https://scroll.in/latest/838646/scroll_in
7. LiveLaw on TRAI's reply to the Supreme Court: https://www.livelaw.in/top-stories/once-a-mobile-number-is-deactivated-it-is-not-assigned-to-a-new-user-for-90-days-trai-to-supreme-court-241506
8. Outlook Business on TransUnion, June 2026: https://www.outlookbusiness.com/news/india-digital-fraud-rate-nearly-double-global-average-at-71-says-transunion-report
9. Free Press Journal on the CBI findings, July 2025: https://www.freepressjournal.in/india/mule-accounts-case-cbi-finds-banks-ignored-address-verification-breached-kyc-norms
10. Biometric Update on ASTR, May 2023: https://www.biometricupdate.com/202305/facial-recognition-helps-indian-authorities-identify-sim-fraudsters
11. Asianet Newsable, Delhi Police case, 3 Oct 2026: https://newsable.asianetnews.com/india/delhi-police-busts-loan-fraud-racket-one-held-for-7-30l-scam-articleshow-ng9nt84
