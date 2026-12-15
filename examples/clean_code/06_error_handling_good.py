# Good error handling
class SalesData:
    def __init__(self, branch_sales_data, weekly_sales_data):
        self.branch_sales_data = branch_sales_data
        self.weekly_sales_data = weekly_sales_data

    def total_sales_for_branch(self, branch):
        """Calculate total sales for a specific branch."""
        if branch not in self.branch_sales_data:
            raise ValueError(f"Branch '{branch}' does not exist.")
        return sum(self.branch_sales_data[branch])

    def total_sales_for_week(self, week):
        """Calculate total sales for a specific week."""
        if week < 1 or week > len(self.weekly_sales_data):
            raise IndexError(f"Week {week} is out of range.")
        return self.weekly_sales_data[week - 1]


# Unit Testing
import unittest

class TestSalesData(unittest.TestCase):
    def setUp(self):
        self.sales_data = SalesData(
            {"A": [1000, 1500], "B": [1200, 800]},  # Sales data for branches
            [2200, 2300]                            # Weekly totals
        )

    def test_total_sales_for_branch(self):
        self.assertEqual(self.sales_data.total_sales_for_branch("A"), 2500)
        self.assertEqual(self.sales_data.total_sales_for_branch("B"), 2000)
        with self.assertRaises(ValueError) as context:
            self.sales_data.total_sales_for_branch("C")
        self.assertEqual(str(context.exception), "Branch 'C' does not exist.")

    def test_total_sales_for_week(self):
        self.assertEqual(self.sales_data.total_sales_for_week(1), 2200)
        self.assertEqual(self.sales_data.total_sales_for_week(2), 2300)
        with self.assertRaises(IndexError) as context:
            self.sales_data.total_sales_for_week(3)
        self.assertEqual(str(context.exception), "Week 3 is out of range.")

    def test_edge_cases(self):
        # Empty data handling
        empty_data = SalesData({}, [])
        with self.assertRaises(ValueError):
            empty_data.total_sales_for_branch("A")
        with self.assertRaises(IndexError):
            empty_data.total_sales_for_week(1)


if __name__ == "__main__":
    unittest.main()
