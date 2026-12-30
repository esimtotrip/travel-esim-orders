# Travel eSIM orders, top-ups and delivery times from eSIMtoTrip

[Русский](README.md) · [Live statistics](https://esimtotrip.com/data#statistics) · [Zenodo DOI](https://doi.org/10.5281/zenodo.25804935) · [Field dictionary](FIELDS.md)

[Chart and downloads](https://esimtotrip.github.io/en/#orders) · [Kaggle](https://www.kaggle.com/datasets/esimtotrip/travel-esim-orders-top-ups-and-delivery-times) · [Hugging Face](https://huggingface.co/datasets/esimtotrip/travel-esim-orders) · [All versions on Zenodo](https://doi.org/10.5281/zenodo.25804934)

Between 8 September and 30 December 2026, eSIMtoTrip completed **761 orders**, including **82 top-ups**. The 679 new eSIM orders delivered **704 profiles**. Seventeen orders included multiple profiles and accounted for 42 eSIMs.

| Question | Finding or coverage | CSV |
|---|---|---|
| How quickly did customers receive all profiles in an order? | Median 11 seconds. Delivery took at most one minute for 671 of 679 orders | [Summary](data/summary.csv) |
| Which destinations led single-country orders? | Türkiye (119), China (107) and Thailand (88) | [Demand](data/demand.csv) |
| How many eSIMs were issued for Türkiye? | 123 profiles across 119 orders | [Profile rankings](data/profile_rankings.csv) |
| How did demand vary by week? | Nine complete weeks with eligible regional breakdowns | [Weekly data](data/weekly.csv) |
| When did customers order? | Five time bands and seven weekdays in Moscow time | [Order timing](data/order_times.csv) |

[Full aggregate JSON](data/orders.json) · [Versioned files](https://github.com/esimtotrip/travel-esim-orders/tree/v2026.12.30-183512) · [Checksums](SHA256SUMS)

## Scope and method

The final day is partial. Issuance was measured at 18:35 UTC on 30 December and top-ups were reconciled at 18:08 UTC. Each successful top-up counts as one order after refunds are excluded. Timing, demand and delivery measures cover new eSIM orders only in this edition. Delivery runs from order placement until the last profile is issued. An order containing multiple eSIMs counts once.

Demand groups below 20 orders are omitted. Rankings show up to three leading groups with at least 10 profiles each. Dimensions overlap. Regional rows are components of weekly totals. These data describe a single service and cannot establish market share or unique traveller counts. No individual transactions, customer identifiers or payment details are included.

## Reproduce the tables

Run from the repository root using Python 3.9 or later.

```sh
python3 -B scripts/build.py data/orders.json --check
python3 -B -m unittest discover -s scripts
shasum -a 256 -c SHA256SUMS
```

To write a separate copy, replace `--check` with `--output` followed by an empty directory. The [live report](https://esimtotrip.com/esimtotrip-orders.json) changes over time. Use the archived JSON to reproduce this edition.

## Citation

eSIMtoTrip (2026). *Travel eSIM orders, top-ups and delivery times from eSIMtoTrip*. Version 2026.12.30-183512. Zenodo. [10.5281/zenodo.25804935](https://doi.org/10.5281/zenodo.25804935).

[Data and documentation under CC BY 4.0, code under MIT](LICENSE.md). Credit the creator, cite the version and identify any changes.

[Retail prices by destination](https://doi.org/10.5281/zenodo.25793458) · [Travel data consumption model](https://doi.org/10.5281/zenodo.25793377) · [Data catalogue](https://esimtotrip.github.io/en/) · [Research](https://esimtotrip.com/research)
