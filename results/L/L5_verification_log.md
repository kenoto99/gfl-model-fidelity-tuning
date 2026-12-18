# L5 Verification Log

Date: 2026-10-09. Companion to `L5_Verified_Literature_Matrix.csv`.

## Environment constraints (important for interpreting statuses)

- `api.crossref.org` and `doi.org` were **blocked** by the sandbox egress proxy (HTTP 403 on CONNECT) and the WebFetch tool required an unanswered provenance permission for `api.crossref.org`, `doi.org`, `ieeexplore.ieee.org` and `scispace.com`. Direct DOI resolution was therefore impossible.
- Verification was instead done by: web search -> fetch of an institutional repository / Pure / DOAJ / publisher record that prints title, authors, venue, year and DOI. Only DOIs **printed on a fetched page** are entered in the `doi` column.
- Status meanings: `VERIFIED` = title/authors/venue/year/DOI all read from a fetched record; `VERIFIED-NO-DOI` = bibliographic details confirmed but no page printed the DOI (doi column left empty); `PARTIAL` = only part of the bibliographic data confirmed; `NOT VERIFIED` = no confirming record reached (doi empty).
- One fetch was rate-limited: `https://link.springer.com/book/10.1007/978-3-031-02499-3` (HTTP 429) — this page could not be read and was not retried.

## Per-row log

| id | URL fetched | Result |
|---|---|---|
| L01 | https://strathprints.strath.ac.uk/77059/ | verified: Wu et al.; IEEE TPWRS 36(6) 5944-5947; 2021; DOI 10.1109/TPWRS.2021.3099341 (hint DOI confirmed; title is "Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement") |
| L02 | https://home.cc.umanitoba.ca/~gole/Publications.html | verified bibliographic data (Zhou, Ding, Fan, Zhang, Gole; TPWRD 29(5) 2287-2296; 2014); DOI not printed. Also tried infona.pl record 000006521285 (abstract only), isc.ac records 71550/79056 (table-of-contents DOIs only), scienceopen/csu pages (no match) -> VERIFIED-NO-DOI |
| L03 | https://www.research.unipd.it/handle/11577/3172894 | verified; DOI 10.1109/TPEL.2015.2398192 |
| L04 | https://research.chalmers.se/en/publication/77715 | verified; DOI 10.1109/TIE.2007.904022 |
| L05 | https://vbn.aau.dk/da/publications/harmonic-stability-in-power-electronic-based-power-systems-concep | verified; DOI 10.1109/TSG.2018.2812712 |
| L06 | https://www.frontiersin.org/articles/10.3389/fenrg.2023.1184119/full (reference list) | verified via citing article's reference list: Fan & Miao; TPWRS 33(5) 5803-5804; 2018; DOI 10.1109/TPWRS.2018.2852947 (Wikipedia and ESIG PDF attempts gave nothing) |
| L07 | https://recercat.cat/handle/2117/78712?show=full | verified; DOI 10.1109/TPWRS.2014.2384596 |
| L08 | https://strathprints.strath.ac.uk/74211 | verified; DOI 10.1109/JESTPE.2020.3031203; year listed 2020 (online); volume/pages not shown |
| L09 | https://vbn.aau.dk/en/publications/design-oriented-transient-stability-analysis-of-pll-synchronized-/ | verified; DOI 10.1109/TPEL.2019.2937942 |
| L10 | https://strathprints.strath.ac.uk/73298 | verified; DOI 10.1109/TPWRD.2020.3009517 |
| L11 | https://research-repository.rmit.edu.au/articles/conference_contribution/Regions_of_active_damping_control_for_LCL_filters/27382224 | verified ECCE 2012 version; DOI 10.1109/ECCE.2012.6342412. The hinted 2014 TIA journal version could not be resolved (search for 10.1109/TIA.2013.2266892 returned unrelated isc.ac record) -> conference version used |
| L12 | https://search.isc.ac/inventory/49/51076.htm | verified Wagner et al.; TIA 50(6) 3911-3920; 2014; DOI 10.1109/TIA.2014.2313661 (substitute for the unverifiable Pan/Ruan delay paper) |
| L13 | https://www.infona.pl/resource/bwmeta1.element.ieee-art-000007410090 ; https://psecommunity.org/LAPSE:2019.1497 ; https://www.mdpi.com/1996-1073/10/5/586 ; typeset.io -> scispace.com (permission required) | only abstract text reachable; no record printed title/authors/venue/DOI -> NOT VERIFIED (doi empty) |
| L14 | https://link.springer.com/book/9783031013713 ; https://dblp.org/pid/126/5878 | title/authors/series/year confirmed (Buso & Mattavelli; 2nd ed.; 2015; Morgan & Claypool; ISBN 978-3-031-01371-3). DOI page https://link.springer.com/book/10.1007/978-3-031-02499-3 fetch returned HTTP 429 -> VERIFIED-NO-DOI |
| L15 | https://vbn.aau.dk/en/publications/passivity-based-stability-assessment-of-grid-connected-vscs-an-ov | verified; DOI 10.1109/JESTPE.2015.2490549 |
| L16 | https://ri.conicet.gov.ar/handle/11336/11762?show=full | verified; DOI 10.1109/TPWRS.2014.2327197 |
| L17 | https://ri.conicet.gov.ar/handle/11336/137284?show=full | verified; DOI 10.1109/TSTE.2020.3001907 |
| L18 | https://pure.psu.edu/en/publications/coordinated-control-of-offshore-wind-farm-and-onshore-hvdc-conver/ | verified; DOI 10.1109/TPWRS.2016.2581984 |
| L19 | https://patents.google.com/patent/US10389129 (non-patent citations) ; https://dblp.org/pid/16/3091 (entry absent) ; oa.mg (robots disallowed) | bibliographic data confirmed (Zhang et al.; TPWRS 25(2) 809-820; May 2010); DOI not printed -> VERIFIED-NO-DOI |
| L20 | https://vbn.aau.dk/da/publications/symmetrical-pll-for-siso-impedance-modeling-and-enhanced-stabilit | verified; DOI 10.1109/TPEL.2019.2917945 |
| L21 | https://scholars.georgiasouthern.edu/en/publications/robust-vector-control-of-a-very-weak-grid-connected-voltage-sourc-3/ | verified; DOI 10.1109/TPEL.2016.2546341 (issue/pages not shown) |
| L22 | https://research.aalto.fi/en/publications/a-universal-controller-for-grid-connected-voltage-source-converte/ | verified; DOI 10.1109/JESTPE.2020.3039407 |
| L23 | https://standards.nimonik.com/products/ieee/ieee-2800/ | designation/title/date confirmed (IEEE 2800-2022; April 2022); DOI not printed; search for "IEEESTD.2022.9762253" returned no matching page -> VERIFIED-NO-DOI (hint DOI not confirmed) |
| L24 | https://rwe.academia.edu/ChristianFeltes ; strathprints 45535 (ref list, different Feltes paper) ; PMC12526679 (captcha) | title + "IEEE Transactions on Power Systems, 2009" confirmed; authors/vol/pages/DOI not shown -> PARTIAL |
| L25 | none | standard without DOI; no bibliographic page fetched -> NOT VERIFIED |
| L26 | https://doaj.org/article/628b9fbee88a4344ab5b4571abd482c1 ; https://vbn.aau.dk/da/publications/grid-forming-converters-an-overview-of-control-approaches-and-fut | verified OJIA 2021 version (title "Grid-Forming Converters: Control Approaches, Grid-Synchronization, and Future Trends—A Review"; vol 2 pp 93-109; DOI 10.1109/OJIA.2021.3074028). The hinted title belongs to the ECCE 2020 paper (pp 4292-4299; DOI 10.1109/ECCE44975.2020.9236211), also verified |
| L27 | https://asu.elsevierpure.com/en/publications/definition-and-classification-of-power-system-stability-revisited/ | verified; DOI 10.1109/TPWRS.2020.3041774 (uwspace.uwaterloo.ca returned a bot-check page) |
| L28 | https://vbn.aau.dk/en/publications/grid-synchronization-stability-of-converter-based-resources-an-ov | verified; DOI 10.1109/OJIA.2020.3020392 |
| L29 | https://vbn.aau.dk/da/publications/optimal-controller-design-for-transient-stability-enhancement-of- | verified; DOI 10.1109/TPEL.2021.3066205 |
| L30 | https://doaj.org/article/4a86e54cb98b4819a71f190498248ae5 | verified; DOI 10.1109/OAJPE.2022.3175129 |

## Hints that were checked and changed

- Hint "Wu et al. Frequency converter driven oscillations in weak grids - an explanation": real title is "Low-frequency converter-driven oscillations in weak grids: explanation and damping improvement" (DOI as hinted).
- Hint "Rosso et al. ... An overview of control approaches and future trends, IEEE OJIA 2021": that title is the ECCE 2020 paper; the OJIA 2021 paper has a different title (see L26).
- Hint "Parker, McGrath, Holmes ... IEEE TIA 2014": only the ECCE 2012 version could be verified; used that.
- Hint "Yang/Pan capacitor-current-feedback with reduced computation delay": Pan et al. could not be verified (L13, NOT VERIFIED); Wagner et al. TIA 2014 (L12) added as a verified delay-compensation paper.
- IEEE 2800-2022 DOI hint 10.1109/IEEESTD.2022.9762253 could not be confirmed; left empty.
