# Organized and modular design with classes and functions
class SalesAnalyzer:
    def __init__(self, sales_data):
        self.sales_data = sales_data

    def analyze_monthly_sales(self, month):
        """Analyze sales for a specific month."""
        print(f"Monthly Sales Analysis for {month}:")
        for record in self.sales_data:
            if record["date"].startswith(month):
                print(f"Branch {record['branch']}: Sales = {record['sales']}")

    def analyze_product_price(self, price_threshold):
        """Find products with prices above a certain threshold."""
        print(f"Products with prices above {price_threshold}:")
        for record in self.sales_data:
            if record["price"] > price_threshold:
                print(f"Product {record['product']}: Price = {record['price']}")

    def analyze_weekly_sales(self, start_date, end_date):
        """Analyze sales for a specific week."""
        print(f"Weekly Sales Analysis from {start_date} to {end_date}:")
        for record in self.sales_data:
            if start_date <= record["date"] <= end_date:
                print(f"Branch {record['branch']}: Sales = {record['sales']}")

# Sample sales data
sales_data = [
    {"branch": "A", "date": "2024-12-01", "sales": 1200, "product": "P1", "price": 100},
    {"branch": "B", "date": "2024-12-01", "sales": 900, "product": "P2", "price": 50},
]

# Use the analyzer
analyzer = SalesAnalyzer(sales_data)
analyzer.analyze_monthly_sales("2024-12")
analyzer.analyze_product_price(75)
analyzer.analyze_weekly_sales("2024-12-01", "2024-12-07")
