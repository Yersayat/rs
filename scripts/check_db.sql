SELECT DB_NAME() AS db_name, SUSER_SNAME() AS login_name;

SELECT
    s.name AS schema_name,
    t.name AS table_name,
    p.rows AS row_count
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
LEFT JOIN sys.partitions AS p
    ON p.object_id = t.object_id
    AND p.index_id IN (0, 1)
ORDER BY s.name, t.name;

SELECT TOP 50
    CONVERT(varchar(36), tr.ID) AS transfer_id,
    src.name AS source_name,
    dst.name AS destination_name,
    tr.StartTime,
    tr.EndTime,
    tr.TransTypeID
FROM dbo.Transfers AS tr
JOIN dbo.mtable AS src ON src.id = tr.Source
JOIN dbo.mtable AS dst ON dst.id = tr.Destination
ORDER BY tr.StartTime DESC;
