import pma_query

r = pma_query.run("SELECT status, COUNT(*) AS n FROM auctions GROUP BY status")
for row in r:
    print(row)
r = pma_query.run("SELECT id, status, end_at, current_price FROM auctions WHERE status <> 'finished' ORDER BY id")
for row in r:
    print("not finished:", row)
