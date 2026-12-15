
def analyze_price(data):
    grouped = data.groupby("product")["price"].mean()
    return grouped
