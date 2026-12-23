# Data report

Written by `uv run rag data build`. Don't edit it by hand.

## Loaded documents, by who may see them
| Source | company | engineering | sales | own files | hidden | hidden+evaluation | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| confluence | 262 | 1433 | 143 | 0 | 10 | 49 | 1897 |
| fireflies | 29 | 0 | 765 | 0 | 0 | 14 | 808 |
| github | 0 | 1317 | 0 | 0 | 0 | 0 | 1317 |
| gmail | 0 | 0 | 0 | 689 | 225 | 57 | 971 |
| google_drive | 49 | 917 | 215 | 225 | 7 | 38 | 1451 |
| hubspot | 0 | 0 | 1093 | 0 | 0 | 0 | 1093 |
| jira | 0 | 1908 | 0 | 0 | 0 | 0 | 1908 |
| linear | 0 | 2338 | 0 | 0 | 0 | 0 | 2338 |
| slack | 813 | 10859 | 2222 | 0 | 26 | 19 | 13939 |
| **Total** | 1153 | 18772 | 4438 | 914 | 268 | 177 | 25722 |

## How they were picked
| Group | Documents |
| --- | --- |
| Answer documents, visible | 545 |
| Answer documents, hidden, for evaluation only | 177 |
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

## Questions
Every answer document is loaded, so every question can be scored.

| Type | Development | Test |
| --- | --- | --- |
| basic | 35 | 140 |
| completeness | 4 | 16 |
| conflicting_info | 4 | 16 |
| constrained | 6 | 24 |
| high_level | 2 | 8 |
| info_not_found | 4 | 16 |
| intra_document_reasoning | 8 | 32 |
| miscellaneous | 4 | 16 |
| project_related | 8 | 32 |
| semantic | 25 | 100 |
| **Total** | 100 | 400 |

## Problems
- Documents without text: 0
- Documents without a readable last-changed date: {'confluence': 5, 'slack': 26}

## Documents for Han to check
Show one with `uv run rag data show <document>`.

| Check | Source | Document |
| --- | --- | --- |
| Any 10, all sources | confluence | `dsid_fea296fcd6ec4064a00ef13353a0c72f` |
| Any 10, all sources | fireflies | `dsid_0864de961cb241b7a1c11f9f8b752bd6` |
| Any 10, all sources | github | `dsid_bd18e7244b064950ab6542ac457b5b66` |
| Any 10, all sources | gmail | `dsid_00ab094be30c454eb20d0bea646531d5` |
| Any 10, all sources | google_drive | `dsid_123559043dee4ea5881aeb965c98c1ab` |
| Any 10, all sources | hubspot | `dsid_c78db52f20e64ce0aaa296c4a44af1f1` |
| Any 10, all sources | jira | `dsid_6317661fa21742b4955990b79111a9df` |
| Any 10, all sources | linear | `dsid_3a1b3598ba4149cfa703de6f7a5d3bba` |
| Any 10, all sources | slack | `dsid_3dcceeaa45e64c12a29f10aa2e202097` |
| Any 10, all sources | slack | `dsid_19f961ca1eea470598721fc7dd31da3e` |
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
| Nobody can see | gmail | `dsid_fd8fbe94ae9e423f93401f920837d045` |
| Nobody can see | gmail | `dsid_9399d42e5f0e427a9e29d955bf784118` |
| Nobody can see | fireflies | `dsid_a9d76bcb3bc1475abc9d6f8f83a6eba8` |
| Nobody can see | slack | `dsid_993a77869d244d36972f5efc39dbc59a` |
| Nobody can see | gmail | `dsid_bd9ddea4e93b40599a75d58b32cb8239` |
| ethan_park: email | gmail | `dsid_a75c1e21e9a14aec9d65798b712d3696` |
| ethan_park: email | gmail | `dsid_5a650f95df914e1ba9d081168dada76a` |
| ethan_park: email | gmail | `dsid_5204bfc34c874b48b9acfe496708ea5f` |
| ethan_park: Drive | google_drive | `dsid_1068e15094d34cabbf2a07e7c3e80621` |
| ethan_park: Drive | google_drive | `dsid_2dad1a409170420ea426d163ef09aaae` |
| ethan_park: Drive | google_drive | `dsid_9f472ea11b6a4ea38b250a401d288a61` |
| rohan_mehta: email | gmail | `dsid_5fcd7cf7572840ddb55a249d29f4c742` |
| rohan_mehta: email | gmail | `dsid_f988b3cd464a441bb65843832d437294` |
| rohan_mehta: email | gmail | `dsid_e96ab071e2554a70ad90ceb5eb24a275` |
| rohan_mehta: Drive | google_drive | `dsid_918e030b48334f0ba9f07769e03bcce5` |
| rohan_mehta: Drive | google_drive | `dsid_8a815c8d1b464e188005915257e41fd7` |
| rohan_mehta: Drive | google_drive | `dsid_faa7b3f4dcc74f689f016455f3dbfa7e` |
