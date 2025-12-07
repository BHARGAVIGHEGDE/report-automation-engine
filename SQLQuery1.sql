DECLARE @StartDate DATE;
DECLARE @EndDate DATE;

-- Assign values
SET @StartDate = '2024-01-01';
SET @EndDate   = '2024-12-31';

-- Dummy query
SELECT *
FROM T_TEST
WHERE CAST(Test_Date AS DATE) BETWEEN @StartDate AND @EndDate;
