-- Calculate annual reported international flight SEGMENTS at U.S. gateways.
-- Source type label is "Departures"; per DOT technical documentation Total
-- represents the reported nonstop segments arriving at or departing from gateways.
SELECT
    CAST(Year AS INTEGER) AS year,
    CAST(usg_apt_id AS INTEGER) AS usg_apt_id,
    SUM(CAST(Total AS INTEGER)) AS total_segments
FROM source_records
WHERE CAST(Year AS INTEGER) BETWEEN 1990 AND 2021
  AND CAST(Month AS INTEGER) BETWEEN 1 AND 12
  AND usg_apt_id IS NOT NULL
  AND CAST(Total AS INTEGER) >= 0
  AND type = 'Departures'
GROUP BY CAST(Year AS INTEGER), CAST(usg_apt_id AS INTEGER)
ORDER BY year, usg_apt_id;
