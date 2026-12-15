# Proper use of dictionary and list for structured data
class SalesData:
    def __init__(self, branch_sales_data, weekly_sales_data):
        self.branch_sales_data = branch_sales_data
        self.weekly_sales_data = weekly_sales_data

    def total_sales_for_branch(self, branch):
        """Calculate total sales for a specific branch."""
        if branch not in self.branch_sales_data:
            print(f"No sales data available for Branch {branch}.")
            return 0
        total = sum(self.branch_sales_data[branch])
        print(f"Total sales for Branch {branch}: {total}")
        return total

    def total_sales_for_week(self, week):
        """Calculate total sales for a specific week."""
        if week < 1 or week > len(self.weekly_sales_data):
            print(f"Invalid week: {week}.")
            return 0
        total = self.weekly_sales_data[week - 1]
        print(f"Total sales in Week {week}: {total}")
        return total

    def overall_sales(self):
        """Calculate overall total sales."""
        total = sum(sum(sales) for sales in self.branch_sales_data.values())
        print(f"Overall total sales: {total}")
        return total


# Sample data
branch_sales_data = {
    "A": [1200, 1500],  # Sales for Branch A for Week 1, Week 2
    "B": [900, 1100],   # Sales for Branch B for Week 1, Week 2
}

weekly_sales_data = [
    1200 + 900,  # Week 1 total sales
    1500 + 1100  # Week 2 total sales
]

# Use the analyzer
sales_data = SalesData(branch_sales_data, weekly_sales_data)
sales_data.total_sales_for_branch("A")
sales_data.total_sales_for_branch("B")
sales_data.total_sales_for_week(1)
sales_data.total_sales_for_week(2)
sales_data.overall_sales()
