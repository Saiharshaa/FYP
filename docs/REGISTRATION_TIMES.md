# When each prediction was public, and when its deciding run started

All times are UTC, in 2026, and come from GitHub's own clock: the push that first brought the commit to the public repository, and the start of the sandbox run whose output decides the prediction. The commit dates of the author's computer agree with the push times to within 4 seconds. Made by `scripts/registration_times.py` from the lists in `docs/registration/`.

| predictions | commit | public since | deciding run started | time between | remark |
|---|---|---|---|---|---|
| H1, H2, H3 | b45a55b | 29 Nov 16:44:41 | [29 Nov 23:29:50](https://github.com/Saiharshaa/FYP/actions/runs/46323618948) | 6 h |  |
| P1, P2 | 2dcd5da | 05 Dec 13:03:31 | [07 Dec 02:57:11](https://github.com/Saiharshaa/FYP/actions/runs/47739014661) | 37 h |  |
| X1, X2 | efd56cc | 05 Dec 14:18:02 | [07 Dec 12:55:12](https://github.com/Saiharshaa/FYP/actions/runs/47825007445) | 46 h |  |
| F1, F2, F3 | 459a1da | 14 Dec 04:36:43 | [14 Dec 04:40:23](https://github.com/Saiharshaa/FYP/actions/runs/49213931881) | 3 min | Claude was asked from 04:36:48 UTC on, 5 seconds after the push. |
| S1, S2, S3 | 4809cb6 | 14 Dec 07:26:05 | [14 Dec 07:28:59](https://github.com/Saiharshaa/FYP/actions/runs/49235567835) | 2 min | Claude was asked from 07:26:32 UTC on, 27 seconds after the push. |
| R1 | 4809cb6 | 14 Dec 07:26:05 | [14 Dec 07:40:05](https://github.com/Saiharshaa/FYP/actions/runs/49237153746) | 14 min |  |
| R2 | 4809cb6 | 14 Dec 07:26:05 | [14 Dec 07:56:22](https://github.com/Saiharshaa/FYP/actions/runs/49239519481) | 30 min |  |
| O1, O2 | 4dc5744 | 14 Dec 19:08:21 | [14 Dec 20:46:56](https://github.com/Saiharshaa/FYP/actions/runs/49388907468) | 98 min |  |
| G1, G2, G3 | 4dc5744 | 14 Dec 19:08:21 | [14 Dec 19:15:07](https://github.com/Saiharshaa/FYP/actions/runs/49370194959) | 6 min | The run that labels Claude Haiku's code. |
| L1, L2, L3, L4 | be48b38 | 14 Dec 19:17:00 | [14 Dec 21:21:09](https://github.com/Saiharshaa/FYP/actions/runs/49395805733) | 2 h | The run that labels the first repairs. |
| A1 | a684ba4 | 22 Dec 16:28:36 | [22 Dec 16:28:41](https://github.com/Saiharshaa/FYP/actions/runs/51109807645) | 5 s |  |
| B1, B2, B3, B4 | a684ba4 | 22 Dec 16:28:36 | [22 Dec 17:56:57](https://github.com/Saiharshaa/FYP/actions/runs/51129438077) | 88 min | The run that labels the candidates. No verdict can be scored before it. |
| B1g, B2g, B4g | ec84916, f3f3c43 | 22 Dec 18:08:08 | [23 Dec 01:45:08](https://github.com/Saiharshaa/FYP/actions/runs/51221369921) | 7 h | Planned on 150 problems, extended by 126 before any verdict was read. For the 150 the 7B's references ran at 22:47 UTC on 22 December, after both commits. |
| C1, C2 | 1d94a32 | 22 Dec 23:12:30 | [23 Dec 01:45:08](https://github.com/Saiharshaa/FYP/actions/runs/51221369921) | 2 h | The references for the first 150 of the 276 problems had already run (22:47 UTC on 22 December, 25 minutes before the push). Their verdicts had not been read, as the register says. |
| M1, M2 | e46dc18 | 23 Dec 17:14:51 | [25 Dec 00:52:30](https://github.com/Saiharshaa/FYP/actions/runs/51697235671) | 31 h |  |
| X3, X4 | 85a253c | 29 Dec 04:35:23 | [29 Dec 05:55:13](https://github.com/Saiharshaa/FYP/actions/runs/52460153984) | 79 min |  |
| M3, M4 | 85a253c | 29 Dec 04:35:23 | [30 Dec 14:39:15](https://github.com/Saiharshaa/FYP/actions/runs/52772039002) | 34 h |  |
| E1 | ad1db58 | 29 Dec 04:48:52 | [29 Dec 05:55:13](https://github.com/Saiharshaa/FYP/actions/runs/52460153984) | 66 min |  |
| E2 | ad1db58 | 29 Dec 04:48:52 | [30 Dec 14:39:15](https://github.com/Saiharshaa/FYP/actions/runs/52772039002) | 33 h |  |
| K1 | 3d1e878 | 29 Dec 05:09:10 | [29 Dec 05:55:13](https://github.com/Saiharshaa/FYP/actions/runs/52460153984) | 46 min |  |
| K2 | 3d1e878 | 29 Dec 05:09:10 | [30 Dec 14:39:15](https://github.com/Saiharshaa/FYP/actions/runs/52772039002) | 33 h |  |
| N1 | ee41d0f | 29 Dec 05:24:05 | [29 Dec 05:55:13](https://github.com/Saiharshaa/FYP/actions/runs/52460153984) | 31 min |  |
| O3, O4 | 5572821 | 29 Dec 06:03:14 | [30 Dec 22:31:52](https://github.com/Saiharshaa/FYP/actions/runs/52853672924) | 40 h | O4 also needs the 7B's verdicts without the skill, which take no sandbox. They were asked from 22:31 UTC on 30 December on. |
| L5, L6, L7 | 10d2818 | 29 Dec 06:25:34 | [30 Dec 08:52:57](https://github.com/Saiharshaa/FYP/actions/runs/52715698542) | 26 h | The run that labels the first repairs. |
| X5, X6 | 3495c2e | 29 Dec 07:21:04 | - | - | Decided by verdicts by reading, which need no sandbox. Only the laptop's log has their times. |
| X7 | 3495c2e | 29 Dec 07:21:04 | [30 Dec 14:39:15](https://github.com/Saiharshaa/FYP/actions/runs/52772039002) | 31 h |  |
| W1 | 2b81ac8 | 31 Dec 00:17:30 | [31 Dec 00:17:52](https://github.com/Saiharshaa/FYP/actions/runs/52869153764) | 22 s |  |
| O9, O10 | 514d834, b740be0 | 31 Dec 09:07:10 | [31 Dec 10:39:18](https://github.com/Saiharshaa/FYP/actions/runs/52949638264) | 92 min | The run that labels the first answers of the first writer. The second commit amends the first step, before a writer had answered. |
| O8 | ca43313 | 31 Dec 05:26:39 | [31 Dec 07:44:22](https://github.com/Saiharshaa/FYP/actions/runs/52925687755) | 2 h | The other side, the 7B's verdicts without the skill, is the one of O4. Four of its 1,230 turns were made before the push, as the registration says. |
| N2, N3 | ee41d0f | 29 Dec 05:24:05 | - | - | Open. |
| O5, O6 | aea7750 | 30 Dec 22:50:01 | [31 Dec 16:35:01](https://github.com/Saiharshaa/FYP/actions/runs/53000648423) | 17 h | The other side of O6, the 7B's verdicts without the skill, is the one of O4. |
| O7 | ca43313 | 31 Dec 05:26:39 | [31 Dec 16:35:01](https://github.com/Saiharshaa/FYP/actions/runs/53000648423) | 11 h | The run of the second version. The other side, the third version, is the run of O8. |
| O11, O12 | 5535472 | 31 Dec 08:16:14 | [31 Dec 15:06:50](https://github.com/Saiharshaa/FYP/actions/runs/52987468491) | 6 h | The other side of O12, the 7B's verdicts without the skill, is the one of O4, and that of O11 is the skill's third version (O7, O8). |
| W2 | 2b81ac8 | 31 Dec 00:17:30 | - | - | Open. |
| V1, V2, V3, V4, V5, V6, E3, E4, E5 | c365497 | 31 Dec 17:04:58 | - | - | Open. |
