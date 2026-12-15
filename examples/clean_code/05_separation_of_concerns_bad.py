# Example with unorganized logic and poor structure
sales_data = [
    {"branch": "A", "date": "2024-12-01", "sales": 1200, "product": "P1", "price": 100},
    {"branch": "B", "date": "2024-12-01", "sales": 900, "product": "P2", "price": 50},
]

# All logic in one place, no separation of concerns
for record in sales_data:
    if record["date"].startswith("2024-12"):
        print(f"Monthly sales for {record['branch']}: {record['sales']}")

for record in sales_data:
    if record["price"] > 75:
        print(f"Product {record['product']} is expensive with price {record['price']}.")

for record in sales_data:
    if "2024-12-01" <= record["date"] <= "2024-12-07":
        print(f"Weekly sales for {record['branch']}: {record['sales']}")

# No reusable functions or classes
