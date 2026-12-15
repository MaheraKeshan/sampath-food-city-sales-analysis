# Repeated logic for different branches/products
sales_data = [
    {"branch": "A", "product": "P1", "sales": 1200},
    {"branch": "B", "product": "P2", "sales": 900},
    {"branch": "A", "product": "P3", "sales": 1500},
    {"branch": "B", "product": "P1", "sales": 1100},
]

# Analyze sales for Branch A
branch_a_sales = [record["sales"] for record in sales_data if record["branch"] == "A"]
total_sales_a = sum(branch_a_sales)
print(f"Total sales for Branch A: {total_sales_a}")

# Analyze sales for Branch B
branch_b_sales = [record["sales"] for record in sales_data if record["branch"] == "B"]
total_sales_b = sum(branch_b_sales)
print(f"Total sales for Branch B: {total_sales_b}")

# Analyze sales for Product P1
product_p1_sales = [record["sales"] for record in sales_data if record["product"] == "P1"]
total_sales_p1 = sum(product_p1_sales)
print(f"Total sales for Product P1: {total_sales_p1}")

# Repeated logic makes the code hard to maintain
