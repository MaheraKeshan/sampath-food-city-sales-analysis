# Good Practice: Use docstrings and inline comments
def analyze_price(data):
    """
    Analyzes the average price of products.

    Args:
        data (DataFrame): Input data containing product sales and pricing details.

    Returns:
        DataFrame: Average price of each product.
    """
    # Group by product and calculate the mean price
    grouped = data.groupby("product")["price"].mean()
    return grouped
