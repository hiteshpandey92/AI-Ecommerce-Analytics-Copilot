
from database import run_read_only_query

query = """
SELECT
    Product,
    RANK() OVER (ORDER BY SUM(Revenue) DESC) AS product_rank
FROM orders
WHERE LOWER(Payment_Status) = 'completed'
GROUP BY Product;
"""

result = run_read_only_query(query)

print(result)
