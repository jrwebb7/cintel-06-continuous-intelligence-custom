# Onboarding portal data card

The [onboarding portal timeline CSV](https://github.com/jrwebb7/cintel-06-continuous-intelligence-custom/blob/main/data/onboarding_portal_timeline.csv)
contains 18 simulated five-minute windows. It represents an illustrative
fellowship onboarding portal and contains synthetic service measurements.

## How the timeline was made

I used the [Module 5 synthetic portal data](https://github.com/jrwebb7/cintel-05-drift-detection-custom/blob/main/data/onboarding_portal_metrics.csv)
as the source. I ordered its three six-window periods into a single
timeline and renumbered the windows from 1 to 18. I kept the request
counts, including the twofold increase in traffic in the last 12
windows. At window 9, I set errors to 132 and total latency to 407,000
ms to simulate a short incident. All other metric values match those
in the Module 5 data.

| Windows | Simulated condition |
| --- | --- |
| 1–6 | Reference at the original traffic level |
| 7–8 | Increased traffic with reference-like performance |
| 9 | Isolated incident with 6.00% errors and 185 ms per request |
| 10–12 | Increased traffic with reference-like performance resumes |
| 13–18 | Persistent increases in latency and error rate at the higher traffic level |

## Fields

| Field | Definition |
| --- | --- |
| `window` | Positive, consecutive observation number in chronological order |
| `period` | Scenario label. Leading `reference` rows calibrate the comparison |
| `requests` | Positive number of requests in the interval |
| `errors` | Failed requests, from zero to the request count |
| `total_latency_ms` | Sum of request durations in milliseconds |

The monitor reads the `reference` label to calibrate the comparison.
It classifies subsequent windows from their measured rates.
The conditions were constructed for an exercise, so they can verify
the behavior of the rules on known examples. A production evaluation
would need a longer reference period and independently labeled incidents.
