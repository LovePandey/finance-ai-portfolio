# Month-end pack — 2025-12

_Synthetic data for the fictional Kestrel Group (9 entities), from the built-in generator. LLM: `offline`._

## Commentary (YTD)

Year to date 2025-12, group P&L vs budget. Revenue: actual €150.02M vs budget €153.81M, €3.79M below plan (-2.5%), adverse. Personnel: actual €45.13M vs budget €44.04M, €1.08M above plan (+2.5%), adverse. Marketing: actual €7.59M vs budget €7.43M, €168k above plan (+2.3%), adverse. Professional fees: actual €2.21M vs budget €2.12M, €98k above plan (+4.6%), adverse.

> Grounding check: passed after 1 attempt(s).

## EBITDA bridge (YTD)

| step | amount |
|---|---|
| Budget EBITDA | 62,920,452 |
| Revenue | -3,791,185 |
| Personnel | -1,084,121 |
| Marketing | -167,589 |
| Professional fees | -97,850 |
| IT & Software | -49,682 |
| Facilities | -18,528 |
| Travel | 8,297 |
| COGS | 210,538 |
| Actual EBITDA | 57,930,331 |

Budget EBITDA €62.92M → actual €57.93M.

## Month variance by P&L line

| pl_line | budget | actual | variance | variance_pct | favourable | material |
|---|---|---|---|---|---|---|
| Revenue | 12,993,923 | 12,483,512 | -510,411 | -3.9% | False | False |
| Marketing | 595,882 | 772,043 | 176,161 | +29.6% | False | True |
| Personnel | 3,738,550 | 3,883,803 | 145,253 | +3.9% | False | False |
| IT & Software | 514,255 | 576,726 | 62,471 | +12.1% | False | True |
| COGS | 2,244,762 | 2,186,193 | -58,570 | -2.6% | True | False |
| Professional fees | 179,581 | 174,756 | -4,825 | -2.7% | True | False |
| Facilities | 293,860 | 297,137 | 3,277 | +1.1% | False | False |
| Travel | 114,279 | 112,637 | -1,642 | -1.4% | True | False |

## GL postings to check before sign-off

| entity | account | account_name | period | actual | expected | robust_z |
|---|---|---|---|---|---|---|
| RO01 | 7000 | Software licences | 2025-12 | 76,145 | 19,569 | 113.3 |
| DE02 | 6500 | Paid media | 2025-12 | 300,172 | 117,497 | 55.9 |
| FR01 | 7900 | Legal & audit | 2025-11 | 123,905 | 32,497 | 51.8 |
| UK01 | 5000 | Hosting & third-party fees | 2025-09 | 41,339 | 250,557 | -20.5 |
| DE02 | 4100 | Transaction revenue | 2025-12 | 999,923 | 1,114,402 | -4.5 |
| DE02 | 5000 | Hosting & third-party fees | 2025-10 | 405,392 | 446,246 | -4.3 |
| DE01 | 4100 | Transaction revenue | 2025-12 | 156,748 | 175,764 | -3.7 |
| AT01 | 4100 | Transaction revenue | 2025-11 | 281,067 | 314,149 | -3.5 |

## Revenue forecast, next 3 months (model: `seasonal_naive_drift`)

| period | forecast | lower_80 | upper_80 |
|---|---|---|---|
| 2026-01 | 12,961,501 | 12,742,496 | 13,180,507 |
| 2026-02 | 13,724,757 | 13,415,036 | 14,034,478 |
| 2026-03 | 14,550,890 | 14,171,561 | 14,930,219 |

Holdout MAPE by model: naive 7.6%, moving_average_3m 4.5%, linear_trend 5.5%, seasonal_naive_drift 4.0%.

## Review chain

**Analyst.** Variances for 2025-12. Revenue: actual €150.02M vs budget €153.81M, €3.79M below plan (-2.5%), adverse. Personnel: actual €45.13M vs budget €44.04M, €1.08M above plan (+2.5%), adverse. COGS: actual €26.23M vs budget €26.44M, €211k below plan (-0.8%), favourable. Marketing: actual €7.59M vs budget €7.43M, €168k above plan (+2.3%), adverse.

**Risk reviewer.** Check before sign-off: RO01 7000 Software licences in 2025-12: actual €76k vs expected €20k; DE02 6500 Paid media in 2025-12: actual €300k vs expected €117k; FR01 7900 Legal & audit in 2025-11: actual €124k vs expected €32k.

**CFO writer.** Variances for 2025-12. Revenue: actual €150.02M vs budget €153.81M, €3.79M below plan (-2.5%), adverse. Personnel: actual €45.13M vs budget €44.04M, €1.08M above plan (+2.5%), adverse. COGS: actual €26.23M vs budget €26.44M, €211k below plan (-0.8%), favourable. Marketing: actual €7.59M vs budget €7.43M, €168k above plan (+2.3%), adverse.

Check before sign-off: RO01 7000 Software licences in 2025-12: actual €76k vs expected €20k; DE02 6500 Paid media in 2025-12: actual €300k vs expected €117k; FR01 7900 Legal & audit in 2025-11: actual €124k vs expected €32k.

> Final briefing grounding check: passed.
