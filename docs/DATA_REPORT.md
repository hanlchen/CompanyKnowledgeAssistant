# Data report

Written by `uv run rag data build`. Don't edit it by hand.

## Loaded documents, by who may see them
| Source | company | engineering | sales | own files | hidden | Total |
| --- | --- | --- | --- | --- | --- | --- |
| confluence | 262 | 1433 | 143 | 0 | 10 | 1848 |
| fireflies | 29 | 0 | 765 | 0 | 0 | 794 |
| github | 0 | 1317 | 0 | 0 | 0 | 1317 |
| gmail | 0 | 0 | 0 | 689 | 225 | 914 |
| google_drive | 49 | 917 | 215 | 225 | 7 | 1413 |
| hubspot | 0 | 0 | 1093 | 0 | 0 | 1093 |
| jira | 0 | 1908 | 0 | 0 | 0 | 1908 |
| linear | 0 | 2338 | 0 | 0 | 0 | 2338 |
| slack | 813 | 10859 | 2222 | 0 | 26 | 13920 |
| **Total** | 1153 | 18772 | 4438 | 914 | 268 | 25545 |

## How they were picked
| Group | Documents |
| --- | --- |
| Answer documents, visible | 545 |
| Answer documents, hidden and not loaded | 177 |
| Personal Drive files of the test users | 223 |
| Random | 19515 |
| Lookalikes | 4994 |
| Hidden documents loaded as leak tests | 268 |
| Hidden documents picked but not loaded | 5101 |

## Hidden documents that were picked, by rule
| Source | Rule | Documents |
| --- | --- | --- |
| confluence | confluence folder | 30 |
| confluence | marked restricted | 187 |
| fireflies | fireflies folder | 19 |
| gmail | someone else's mailbox | 4556 |
| google_drive | google_drive folder | 14 |
| google_drive | no rule | 18 |
| google_drive | someone else's Drive file | 174 |
| slack | slack folder | 548 |

## Questions that can be scored
A question can't be scored if one of its answer documents is hidden.

| Type | Development | Test |
| --- | --- | --- |
| basic | 24 of 35 | 89 of 140 |
| completeness | 0 of 4 | 5 of 16 |
| conflicting_info | 3 of 4 | 9 of 16 |
| constrained | 5 of 6 | 19 of 24 |
| high_level | 2 of 2 | 8 of 8 |
| info_not_found | 4 of 4 | 16 of 16 |
| intra_document_reasoning | 6 of 8 | 23 of 32 |
| miscellaneous | 3 of 4 | 12 of 16 |
| project_related | 6 of 8 | 19 of 32 |
| semantic | 19 of 25 | 68 of 100 |
| **Total** | 72 of 100 | 268 of 400 |

## Problems
- Documents without text: 0
- Documents without a readable last-changed date: {'confluence': 5, 'slack': 26}

## Documents for Han to check
Show one with `uv run rag data show <document>`.

| Check | Source | Document |
| --- | --- | --- |
| Any 10, all sources | confluence | `dsid_f0617a6daed74573824b624feee8ec94` |
| Any 10, all sources | fireflies | `dsid_08740a36a1b048caa2f449e8a3008bb1` |
| Any 10, all sources | github | `dsid_bd18e7244b064950ab6542ac457b5b66` |
| Any 10, all sources | gmail | `dsid_00ab094be30c454eb20d0bea646531d5` |
| Any 10, all sources | google_drive | `dsid_1262215cc2c54867b2764c48d64d84e0` |
| Any 10, all sources | hubspot | `dsid_c78db52f20e64ce0aaa296c4a44af1f1` |
| Any 10, all sources | jira | `dsid_6317661fa21742b4955990b79111a9df` |
| Any 10, all sources | linear | `dsid_3a1b3598ba4149cfa703de6f7a5d3bba` |
| Any 10, all sources | slack | `dsid_3ddbb37a1ef44dba9960a8880f74c25c` |
| Any 10, all sources | google_drive | `dsid_1a345075409e4dd18e48d820a721099e` |
| Engineer can see | google_drive | `dsid_62c9452ac5c64ebea34efbb7dddca831` |
| Engineer can see | slack | `dsid_7e9383def184468394591dc93014fee0` |
| Engineer can see | slack | `dsid_16c003bec20f46ccb3dd88373b0dc35c` |
| Engineer can see | slack | `dsid_9d06853f03da4554943267a25fcd83ef` |
| Engineer can see | slack | `dsid_1312f932e08349369b02b1c86ee2b67b` |
| Engineer can see | confluence | `dsid_299cba8eb2ca425393c765dd3b17145b` |
| Engineer can see | github | `dsid_e825dc74d5c14ad9b3f1a93f9e04b5d3` |
| Engineer can see | github | `dsid_273dac6ae83f4445ab212c37eb474b95` |
| Engineer can see | slack | `dsid_6fbc87cd340a4220ba4df002a8806e60` |
| Engineer can see | slack | `dsid_dd7fb55c97104aa286ed3dd3dd1123df` |
| Sales can see | slack | `dsid_d3d18566fabf47259dfa63e2d52993af` |
| Sales can see | confluence | `dsid_6491aa14d38f4319be8aa16b3d40b492` |
| Sales can see | confluence | `dsid_92d9b4ea97da4ff4b6632171ec2bef01` |
| Sales can see | google_drive | `dsid_9f920c5b69f345c48cd38d8332c73f36` |
| Sales can see | hubspot | `dsid_97fb67e15dc14e2fa6b53f3bdeac9338` |
| Sales can see | hubspot | `dsid_84619f1d3e22408e8a3b8d64c8211571` |
| Sales can see | slack | `dsid_5d307a62c4664f5ca3632b2c99d9dd22` |
| Sales can see | slack | `dsid_d60cf2a703bf451894340f2cc5753ca5` |
| Sales can see | hubspot | `dsid_f5c24f13cd3a42a7b86aa9c29712efbe` |
| Sales can see | fireflies | `dsid_95a0f572876c4970b87b504b7d2c1956` |
| Nobody can see | gmail | `dsid_f00ff023fbea4b5285b14855809cb0c7` |
| Nobody can see | gmail | `dsid_fd8fbe94ae9e423f93401f920837d045` |
| Nobody can see | slack | `dsid_ab01cd543ef140dca81f6596609b1145` |
| Nobody can see | gmail | `dsid_5910f923939548b0885eff5990581f07` |
| Nobody can see | gmail | `dsid_50f97285cc9a4dfbb76f77692f0a386b` |
| ethan_park: email | gmail | `dsid_0ddbfb76602449c5b996b8b7f6b2abf7` |
| ethan_park: email | gmail | `dsid_353ce159345a48118be7752d812af908` |
| ethan_park: email | gmail | `dsid_f61fba4f22654f5cbb3a03513eb95536` |
| ethan_park: Drive | google_drive | `dsid_68ef963a233b43708c697d6e477fecd1` |
| ethan_park: Drive | google_drive | `dsid_fae99011808542959ca336a889cadc31` |
| ethan_park: Drive | google_drive | `dsid_ecc187707163442bb6f362c3650c02e7` |
| rohan_mehta: email | gmail | `dsid_b13b4dcf2a23494586bcc165e512240f` |
| rohan_mehta: email | gmail | `dsid_ae3f899d1c9045179f2e7148172f02f4` |
| rohan_mehta: email | gmail | `dsid_bb1651ea97f9402db71fc6b4c1b44504` |
| rohan_mehta: Drive | google_drive | `dsid_8a815c8d1b464e188005915257e41fd7` |
| rohan_mehta: Drive | google_drive | `dsid_ceec855752e74e1282ffb5f43c7dff35` |
| rohan_mehta: Drive | google_drive | `dsid_faa7b3f4dcc74f689f016455f3dbfa7e` |
