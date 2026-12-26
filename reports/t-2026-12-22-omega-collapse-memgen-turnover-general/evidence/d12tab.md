| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D12 | 0.9992 | 2/12 | 2/12 | 3/12 | True |
| 2 | D2s_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2s_2 | D12 | 0.9997 | 3/12 | 4/12 | 3/12 | True |
| 2 | D2s_2 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_1 | D12 | 0.996 | 0/12 | 0/12 | 3/12 | True |
| 2 | D2l_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2l_2 | D12 | 0.9978 | 1/12 | 1/12 | 1/12 | True |
| 2 | D2l_2 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 3 | D3s_1 | D12 | 0.997 | 4/24 | 7/24 | 7/24 | True |
| 3 | D3s_1 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3s_2 | D12 | 0.9987 | 0/24 | 10/24 | 8/24 | True |
| 3 | D3s_2 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3l_2 | D12 | 0.9967 | 2/24 | 6/24 | 8/24 | True |
| 3 | D3l_2 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 5 | D5s_1 | D12 | 0.9984 | 0/48 | 3/48 | 4/48 | True |
| 5 | D5s_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |
| 5 | D5l_1 | D12 | 0.9943 | 0/48 | 0/48 | 0/48 | True |
| 5 | D5l_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D12 | 4 | 6/48 | 0.125 | 0.996 | fails: used |
| 2 | last-60 window | 4 | 0/48 | 0.000 | 1.0 | fails: used |
| 3 | D12 | 3 | 6/72 | 0.083 | 0.9967 | fails: used |
| 3 | last-60 window | 3 | 0/72 | 0.000 | 1.0 | fails: used |
| 5 | D12 | 2 | 0/96 | 0.000 | 0.9943 | fails: used |
| 5 | last-60 window | 2 | 0/96 | 0.000 | 1.0 | fails: used |

Reads with >= 100 heard messages.
| group | run | design | reads | newest 5: prompt | memory | either | newest 5 from others: prompt | memory | either |
|---|---|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | last-60 window | 318 | 0.608 | 1.000 | 1.000 | 0.177 | 1.000 | 1.000 |
| 2 | D2s_2 | last-60 window | 314 | 0.571 | 1.000 | 1.000 | 0.115 | 1.000 | 1.000 |
| 2 | D2l_1 | last-60 window | 312 | 0.573 | 1.000 | 1.000 | 0.128 | 1.000 | 1.000 |
| 2 | D2l_2 | last-60 window | 334 | 0.728 | 1.000 | 1.000 | 0.386 | 1.000 | 1.000 |
| 3 | D3s_1 | last-60 window | 510 | 0.376 | 1.000 | 1.000 | 0.077 | 1.000 | 1.000 |
| 3 | D3s_2 | last-60 window | 540 | 0.465 | 1.000 | 1.000 | 0.198 | 1.000 | 1.000 |
| 3 | D3l_2 | last-60 window | 516 | 0.361 | 1.000 | 1.000 | 0.057 | 1.000 | 1.000 |
| 5 | D5s_1 | last-60 window | 905 | 0.226 | 1.000 | 1.000 | 0.048 | 1.000 | 1.000 |
| 5 | D5l_1 | last-60 window | 955 | 0.316 | 1.000 | 1.000 | 0.154 | 1.000 | 1.000 |

missing: D2s_1 OFF, D2s_1 D0, D2s_1 D10, D2s_1 D11, D2s_2 OFF, D2s_2 D0, D2s_2 D10, D2s_2 D11, D2l_1 OFF, D2l_1 D0, D2l_1 D10, D2l_1 D11, D2l_2 OFF, D2l_2 D0, D2l_2 D10, D2l_2 D11, D3s_1 OFF, D3s_1 D0, D3s_1 D10, D3s_1 D11, D3s_2 OFF, D3s_2 D0, D3s_2 D10, D3s_2 D11, D3l_2 OFF, D3l_2 D0, D3l_2 D10, D3l_2 D11, D5s_1 OFF, D5s_1 D0, D5s_1 D10, D5s_1 D11, D5l_1 OFF, D5l_1 D0, D5l_1 D10, D5l_1 D11
