# Словарь полей / Field dictionary

[Публичная статистика eSIMtoTrip / Public statistics](https://esimtotrip.com/data#statistics) · [Текущая сводка / Live report](https://esimtotrip.com/esimtotrip-orders.json)

`orders.json` содержит показатели заказов и выдачи из сводки версии 3. Пять таблиц CSV позволяют анализировать те же показатели по отдельности. Границы календарных дней указаны по Москве (UTC+3), точное время каждого среза дано в UTC. Последний день может быть неполным. CSV записаны в UTF-8 с BOM. Разделитель — запятая, десятичный знак — точка. Пустая ячейка означает, что поле неприменимо или показатель недоступен.

`orders.json` contains the order and issuance fields of the version 3 report. Five CSV tables present the same measures. Calendar days use Moscow time (UTC+3). Timestamps use UTC. The last day may be partial. CSV files use UTF-8 with BOM, comma separators and a decimal point. A blank means unavailable or inapplicable.

## summary.csv

Одна строка на выпуск. Успешное пополнение входит в число выполненных заказов один раз. Пакет из нескольких eSIM также считается одним заказом. В число выданных eSIM входят карты, которые позже отключили.

One row per edition. Each successful top-up counts as one completed order. A single purchase of multiple eSIMs also counts as one order. Issued eSIMs include those subsequently deactivated.

| CSV | JSON | Русский | English |
|---|---|---|---|
| `from_msk`, `through_msk` | `from`, `through` | Первый и последний день среза выдач, включительно | First and last issuance reporting days, inclusive |
| `issuance_as_of_utc` | `asOf` | Время среза выдач | Issuance cutoff |
| `topups_as_of_utc` | `topUpsAsOf`, иначе / else `asOf` | Время сверки пополнений | Top-up cutoff |
| `orders` | `orders` | Выполненные заказы, включая успешные пополнения | Completed orders including successful top-ups |
| `new_esim_orders` | `esimOrders` | Заказы с выдачей всех новых eSIM | Orders with every new eSIM issued |
| `topups` | `topUps` | Выполненные пополнения eSIM за вычетом возвратов | Successful eSIM top-ups excluding refunds |
| `profiles` | `profiles` | Уникальные выданные eSIM | Distinct issued eSIMs |
| `multi_profile_orders` | `multiProfileOrders` | Заказы с двумя или более eSIM | Orders for at least two eSIMs |
| `multi_profile_esims` | `multiProfileEsims` | Все eSIM в таких заказах | All eSIMs in those orders |
| `time_scope` | `orderTimesExcludeTopUps` | Состав выборки для распределений по времени | Population used for time distributions |
| `delivery_n` | `sales.delivery.n` | Число заказов с замером времени выдачи | Number of timed deliveries |
| `within_60s`, `within_120s`, `within_300s` | `sales.delivery.withinMinute`, `within2`, `within5` | Накопленные числа заказов, в которых выдали все eSIM за указанный срок | Cumulative counts of orders delivered in full within each time limit |
| `median_seconds`, `p90_seconds` | `sales.delivery.medianSec`, `p90Sec` | Медиана и 90-й процентиль времени от оформления до выдачи последней карты | Median and 90th percentile in seconds from order placement to final eSIM delivery |
| `eligible_24h` | `sales.issuance.n` | Выполненные заказы на новые карты, с оформления которых прошли сутки | Completed new eSIM orders placed at least 24 hours before cutoff |
| `issued_all_24h`, `issued_none_24h` | `sales.issuance.issued`, `withoutProfile` | Из них заказы с выдачей всех карт или ни одной в первые сутки | Of these, orders with all or no eSIMs delivered within 24 hours |

Проверочные равенства / Reconciliation checks

- `orders = new_esim_orders + topups`
- `profiles = new_esim_orders - multi_profile_orders + multi_profile_esims`

## demand.csv · weekly.csv · order_times.csv · profile_rankings.csv

Каждая строка описывает группу. Разные разбивки пересекаются. Для доли группы разделите её число заказов или eSIM на соответствующее поле `base_*`. Порог публикации групп спроса, недель и интервалов — 20 заказов. В рейтингах — 10 eSIM. Пропуск группы не означает нулевой спрос. Доли опубликованных групп могут в сумме давать меньше 100 %.

Each row represents one group. Dimensions overlap. For group shares divide the count by the matching `base_*` field. Demand, weekly and time groups require at least 20 orders. Rankings require at least 10 eSIMs. Missing groups do not imply zero demand. Published shares can add up to less than 100%.

| CSV | Русский | English |
|---|---|---|
| `dimension` | Имя разбивки в JSON | Breakdown name in JSON |
| `orders`, `base_orders` | Число заказов в группе и во всей выборке для этой разбивки | Orders in group and total eligible orders |
| `country`, `region` | Двухбуквенный код страны местного тарифа и географический регион | Two-letter local plan country code and geographic region |
| `data_mb`, `days` | Объём в МБ и срок в днях. 1 ГБ = 1 024 МБ. Ноль в `data_mb` обозначает безлимит | Allowance in MB and duration in days. 1 GB = 1,024 MB. Zero MB denotes unlimited data |
| `week_from_msk`, `week_through_msk` | Понедельник и воскресенье полной недели включительно | Monday and Sunday of a complete week, inclusive |
| `level` | `total` для всей недели, `region` для части недельного итога | `total` for the week or `region` for a subset |
| `start_hour_msk`, `end_hour_msk` | Начальный час включён, конечный исключён. 24 — полночь следующих суток | Start inclusive and end exclusive. 24 means midnight of the next day |
| `weekday_msk` | От 1 (понедельник) до 7 (воскресенье) | 1 (Monday) to 7 (Sunday) |
| `rank` | Позиция в своей тройке лидеров по числу карт | Position among the top three by issued eSIMs within that dimension |
| `profiles`, `base_profiles` | Число выданных eSIM в группе и всего | Issued eSIMs in group and overall |

- **demand.csv** — `sales.countries`, `regions`, `sizes`, `bundles`. Учитываем заказ на новые карты один раз в каждой разбивке, если признак одинаков у всех eSIM. В `bundles` совпадают и объём, и срок. / A new eSIM order contributes once per dimension when all eSIMs share the attribute. Bundles require both size and duration to match.
- **weekly.csv** — `sales.weeks`. Для динамики используйте строки `total`. Для доли региона делите `region` на `total` за ту же неделю. / Use total rows for trends. Divide each region count by the total for the same week.
- **order_times.csv** — `sales.hours`, `sales.weekdays`. При `orderTimesExcludeTopUps = true` значение `new_esim_orders` охватывает время оформления заказов на новые карты. Иначе `all_orders` включает и время выполнения пополнений. / With the flag set, `new_esim_orders` covers new eSIM order placement times. Otherwise `all_orders` also includes top-up completion times.
- **profile_rankings.csv** — `destinations`, `volumes`, `durations`. Один заказ может дать несколько карт. Безлимит в `volumes.megabytes` записан как JSON `null`. / One order may contribute several eSIMs. Unlimited volume is JSON `null` in `volumes.megabytes`.
