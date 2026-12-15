# Poor use of data structures for storing sales data
sales_data = [
    {"branch": "A", "week": 1, "sales": 1200},
    {"branch": "B", "week": 1, "sales": 900},
    {"branch": "A", "week": 2, "sales": 1500},
    {"branch": "B", "week": 2, "sales": 1100},
]

# Total sales for a specific branch (inefficient lookup)
branch_a_sales = [record["sales"] for record in sales_data if record["branch"] == "A"]
total_sales_a = sum(branch_a_sales)
print(f"Total sales for Branch A: {total_sales_a}")

# Weekly sales stored directly in variables instead of a list
week_1_sales = [record["sales"] for record in sales_data if record["week"] == 1]
week_2_sales = [record["sales"] for record in sales_data if record["week"] == 2]

# Separate calculations for each week (not scalable)
print(f"Total sales in Week 1: {sum(week_1_sales)}")
print(f"Total sales in Week 2: {sum(week_2_sales)}")

# Repeated logic and no use of dictionaries or efficient data structures
