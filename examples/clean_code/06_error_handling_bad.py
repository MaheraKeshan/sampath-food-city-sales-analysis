# Poor error handling
class SalesData:
    def __init__(self, branch_sales_data, weekly_sales_data):
        self.branch_sales_data = branch_sales_data
        self.weekly_sales_data = weekly_sales_data

    def total_sales_for_branch(self, branch):
        try:
            return sum(self.branch_sales_data[branch])  # Assumes branch always exists
        except:
            print("An error occurred while calculating branch sales.")  # Bare except
            return None

    def total_sales_for_week(self, week):
        try:
            return self.weekly_sales_data[week - 1]  # Assumes week index is always valid
        except:
            print("An error occurred while calculating weekly sales.")  # Bare except
            return None

# Minimal and ineffective testing
sales_data = SalesData({"A": [1000, 1500], "B": [1200]}, [2200, 1500])
print(sales_data.total_sales_for_branch("A"))  # Works
print(sales_data.total_sales_for_branch("C"))  # Fails with vague error message
print(sales_data.total_sales_for_week(3))      # Fails with vague error message
