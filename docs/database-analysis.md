# Анализ БД `mdb`

Дата анализа: 2026-07-31.

## Подключение

Сервер: `localhost`
База: `mdb`
Таблиц: 10

## Таблицы

| Таблица | Строк | Назначение |
| --- | ---: | --- |
| `dbo.Transfers` | 395226 | Основная таблица операций движения |
| `dbo.mtable` | 51241 | Универсальное дерево объектов и свойств |
| `dbo.Links` | 265854 | Связи между операциями |
| `dbo.Users` | 76 | Пользователи старой системы |
| `dbo.Types` | 20 | Типы сериализованных объектов |
| `dbo.TransferTypes` | 2 | `TankFarmTrace`, `RSTrace` |
| `dbo.Icons` | 17 | Иконки |
| `dbo.dtproperties` | 7 | Служебная таблица SQL Server Designer |
| `dbo.ParentChild` | 0 | Пустая таблица связей |
| `dbo.Updates` | 0 | Пустая таблица обновлений |

## Важные связи

- `Transfers.Source -> mtable.id`
- `Transfers.Destination -> mtable.id`
- `Transfers.TransTypeID -> TransferTypes.TransferTypeID`
- `Links.TransID -> Transfers.ID`
- `mtable.pid -> mtable.id`
- `mtable.typeid -> Types.id`

## Наблюдения по операциям

В `Transfers` есть операции за 2026 год. Примеры направления:

- `304/6 -> RailTrestle.DT-E-K4`
- `308/3 -> RailTrestle.TC1`
- `StorageObject -> RailTrestle.DT-E-K4`
- `303/1 -> RB`

`EndTime = NULL` означает открытую операцию.

## Что важно для нового приложения

Старая БД хранит часть значений в `image`-полях как сериализованные .NET-объекты (`PKOP.MDB.TransModuleChildren`, `RSMDB`). Поэтому напрямую читать `MassSource`, `MassDest`, `DocumentReadyTime` из `Transfers.Data` в Python будет рискованно без отдельного декодера.

Для нового приложения выбран подход:

1. Не менять старые таблицы `dbo.*`.
2. Создать новую схему `ops`.
3. Хранить новые операции и оформление отгрузки в нормальных SQL-таблицах.
4. Старую БД использовать как справочник/пример и, при необходимости, сделать отдельный импорт.

## Поля из старых исходников

В `RSTransferClient` и `RSOperations` найдены доменные поля:

- `MassSource` - масса по источнику.
- `MassDest` - масса по приемнику.
- `MassBrutto` - масса брутто отгрузки.
- `MassNetto` - масса нетто.
- `AnalysisReadyTime` - готовность анализа.
- `DocumentReadyTime` - готовность документов.
- `Route` - маршрут.

Для первой версии приложения обязательными считаются: `MassSource`, `MassDest`, `MassBrutto`, `DocumentReadyTime`.
