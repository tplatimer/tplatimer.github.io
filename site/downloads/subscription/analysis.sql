SELECT v.visitor_id, v.signup_week, v.offer, v.source, v.converted,
       MAX(CASE WHEN o.day BETWEEN 63 AND 89 THEN 1 ELSE 0 END) AS retained,
       SUM(CASE WHEN o.day < 14 THEN 1 ELSE 0 END) AS early_orders,
       ROUND(SUM(CASE WHEN o.day < 14 THEN o.gross-o.offer_cost-o.refund ELSE 0 END),2) AS early_net_sales,
       SUM(CASE WHEN o.day < 14 AND o.refund > 0 THEN 1 ELSE 0 END) AS early_refunds,
       ROUND(SUM(CASE WHEN o.day < 90 THEN o.gross-o.offer_cost-o.refund-o.variable_cost ELSE 0 END),2) AS contribution
FROM visitors AS v
LEFT JOIN orders AS o ON o.visitor_id = v.visitor_id
GROUP BY v.visitor_id, v.signup_week, v.offer, v.source, v.converted;
