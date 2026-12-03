SELECT m.market_id, m.pair_id, m.treated, o.channel,
       CASE WHEN o.week < 8 THEN 'pre' ELSE 'test' END AS period,
       COUNT(*) AS orders, SUM(o.refund) AS refunds,
       ROUND(SUM(o.gross-o.discount-o.refund), 2) AS net_sales,
       ROUND(SUM(o.gross-o.discount-o.refund-o.cogs-o.variable_cost), 2) AS contribution
FROM orders AS o
JOIN markets AS m ON o.market_id = m.market_id
GROUP BY m.market_id, m.pair_id, m.treated, o.channel, period;
