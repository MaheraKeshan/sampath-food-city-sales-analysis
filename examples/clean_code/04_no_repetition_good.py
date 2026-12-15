# Organized and reusable logic with functions and a class
class SalesAnalyzer:
    def __init__(self, sales_data):
        self.sales_data = sales_data

    def total_sales_by_branch(self, branch):
        """Calculate total sales for a specific branch."""
        branch_sales = [record["sales"] for record in self.sales_data if record["branch"] == branch]
        total = sum(branch_sales)
        print(f"Total sales for Branch {branch}: {total}")
        return total

    def total_sales_by_product(self, product):
        """Calculate total sales for a specific product."""
        product_sales = [record["sales"] for record in self.sales_data if record["product"] == product]
        total = sum(product_sales)
        print(f"Total sales for Product {product}: {total}")
        return total

    def total_sales(self):
        """Calculate overall total sales."""
        total = sum(record["sales"] for record in self.sales_data)
        print(f"Overall total sales: {total}")
        return total

# Sample sales data
sales_data = [
    {"branch": "A", "product": "P1", "sales": 1200},
    {"branch": "B", "product": "P2", "sales": 900},
    {"branch": "A", "product": "P3", "sales": 1500},
    {"branch": "B", "product": "P1", "sales": 1100},
]

# Use the analyzer
analyzer = SalesAnalyzer(sales_data)
analyzer.total_sales_by_branch("A")
analyzer.total_sales_by_branch("B")
analyzer.total_sales_by_product("P1")
analyzer.total_sales()
