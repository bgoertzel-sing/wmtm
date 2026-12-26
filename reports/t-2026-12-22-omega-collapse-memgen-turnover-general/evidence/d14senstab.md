| group | run | design | recency min | used | recalled | held | valid |
|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D14.share025 | 0.865 | 2/12 | 4/12 | 4/12 | True |
| 2 | D2s_1 | D14.share100 | 0.9669 | 0/12 | 0/12 | 0/12 | True |
| 2 | D2s_1 | D14.show025 | 1.0 | 0/12 | 2/12 | 6/12 | True |
| 2 | D2s_1 | D14.show100 | 1.0 | 3/12 | 4/12 | 6/12 | True |
| 2 | D2s_1 | last-60 window | 1.0 | 0/12 | 0/12 | 0/12 | True |
| 3 | D3s_1 | D14.share025 | 0.8216 | 6/24 | 7/24 | 8/24 | True |
| 3 | D3s_1 | D14.share100 | 0.9579 | 0/24 | 0/24 | 0/24 | True |
| 3 | D3s_1 | D14.show025 | 0.9986 | 3/24 | 5/24 | 10/24 | True |
| 3 | D3s_1 | D14.show100 | 0.9986 | 8/24 | 10/24 | 10/24 | True |
| 3 | D3s_1 | last-60 window | 1.0 | 0/24 | 0/24 | 0/24 | True |
| 5 | D5s_1 | D14.share025 | 0.7878 | 1/48 | 3/48 | 8/48 | True |
| 5 | D5s_1 | D14.share100 | 0.978 | 0/48 | 0/48 | 0/48 | True |
| 5 | D5s_1 | D14.show025 | 0.9976 | 0/48 | 3/48 | 8/48 | True |
| 5 | D5s_1 | D14.show100 | 0.9976 | 3/48 | 4/48 | 8/48 | True |
| 5 | D5s_1 | last-60 window | 1.0 | 0/48 | 0/48 | 0/48 | True |

| group | design | runs | used, pooled | share | lowest recency | marks |
|---|---|---|---|---|---|---|
| 2 | D14.share025 | 1 | 2/12 | 0.167 | 0.865 | fails: recency, used, under 20 callbacks |
| 2 | D14.share100 | 1 | 0/12 | 0.000 | 0.9669 | fails: used, under 20 callbacks |
| 2 | D14.show025 | 1 | 0/12 | 0.000 | 1.0 | fails: used, under 20 callbacks |
| 2 | D14.show100 | 1 | 3/12 | 0.250 | 1.0 | fails: used, under 20 callbacks |
| 2 | last-60 window | 1 | 0/12 | 0.000 | 1.0 | fails: used, under 20 callbacks |
| 3 | D14.share025 | 1 | 6/24 | 0.250 | 0.8216 | fails: recency, used |
| 3 | D14.share100 | 1 | 0/24 | 0.000 | 0.9579 | fails: used |
| 3 | D14.show025 | 1 | 3/24 | 0.125 | 0.9986 | fails: used |
| 3 | D14.show100 | 1 | 8/24 | 0.333 | 0.9986 | fails: used |
| 3 | last-60 window | 1 | 0/24 | 0.000 | 1.0 | fails: used |
| 5 | D14.share025 | 1 | 1/48 | 0.021 | 0.7878 | fails: recency, used |
| 5 | D14.share100 | 1 | 0/48 | 0.000 | 0.978 | fails: used |
| 5 | D14.show025 | 1 | 0/48 | 0.000 | 0.9976 | fails: used |
| 5 | D14.show100 | 1 | 3/48 | 0.062 | 0.9976 | fails: used |
| 5 | last-60 window | 1 | 0/48 | 0.000 | 1.0 | fails: used |

Reads with >= 100 heard messages.
| group | run | design | reads | newest 5: prompt | memory | either | newest 5 from others: prompt | memory | either |
|---|---|---|---|---|---|---|---|---|---|
| 2 | D2s_1 | D14.share025 | 318 | 0.608 | 0.125 | 0.665 | 0.177 | 0.126 | 0.282 |
| 2 | D2s_1 | D14.share100 | 318 | 0.608 | 0.163 | 0.676 | 0.177 | 0.164 | 0.317 |
| 2 | D2s_1 | D14.show025 | 318 | 0.608 | 0.128 | 0.664 | 0.177 | 0.130 | 0.286 |
| 2 | D2s_1 | D14.show100 | 318 | 0.608 | 0.000 | 0.608 | 0.177 | 0.000 | 0.177 |
| 2 | D2s_1 | last-60 window | 318 | 0.608 | 1.000 | 1.000 | 0.177 | 1.000 | 1.000 |
| 3 | D3s_1 | D14.share025 | 510 | 0.376 | 0.117 | 0.454 | 0.077 | 0.123 | 0.195 |
| 3 | D3s_1 | D14.share100 | 510 | 0.376 | 0.164 | 0.482 | 0.077 | 0.174 | 0.242 |
| 3 | D3s_1 | D14.show025 | 510 | 0.376 | 0.122 | 0.458 | 0.077 | 0.130 | 0.202 |
| 3 | D3s_1 | D14.show100 | 510 | 0.376 | 0.000 | 0.376 | 0.077 | 0.000 | 0.077 |
| 3 | D3s_1 | last-60 window | 510 | 0.376 | 1.000 | 1.000 | 0.077 | 1.000 | 1.000 |
| 5 | D5s_1 | D14.share025 | 905 | 0.226 | 0.095 | 0.304 | 0.048 | 0.102 | 0.147 |
| 5 | D5s_1 | D14.share100 | 905 | 0.226 | 0.159 | 0.356 | 0.048 | 0.166 | 0.209 |
| 5 | D5s_1 | D14.show025 | 905 | 0.226 | 0.097 | 0.305 | 0.048 | 0.103 | 0.148 |
| 5 | D5s_1 | D14.show100 | 905 | 0.226 | 0.000 | 0.226 | 0.048 | 0.000 | 0.048 |
| 5 | D5s_1 | last-60 window | 905 | 0.226 | 1.000 | 1.000 | 0.048 | 1.000 | 1.000 |

missing: D2s_1 OFF, D2s_1 D0, D2s_1 D10, D2s_1 D11, D3s_1 OFF, D3s_1 D0, D3s_1 D10, D3s_1 D11, D5s_1 OFF, D5s_1 D0, D5s_1 D10, D5s_1 D11
