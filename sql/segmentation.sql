WITH flagged AS (
  SELECT *,
    (PAY_0>0)+(PAY_2>0)+(PAY_3>0)+(PAY_4>0)+(PAY_5>0)+(PAY_6>0) AS n_late,
    MAX(PAY_0,PAY_2,PAY_3,PAY_4,PAY_5,PAY_6) AS worst,
    (PAY_0<=0 AND PAY_2<=0 AND PAY_3<=0) AS recent_clean
  FROM clients
), graded AS (
  SELECT *, CASE
    WHEN n_late=0 THEN 'Prime'
    WHEN n_late>0 AND recent_clean AND worst<=2 THEN 'Standard'
    ELSE 'Subprime' END AS segment
  FROM flagged
)
SELECT segment, COUNT(*) AS accounts,
       AVG("DEFAULT") AS default_rate,
       AVG(UTILISATION_AVG) AS utilisation
FROM graded GROUP BY segment
ORDER BY CASE segment WHEN 'Prime' THEN 1 WHEN 'Standard' THEN 2 ELSE 3 END;
