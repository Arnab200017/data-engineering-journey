
def clean_amount(text):
    amount_text = text.replace("৳", "").replace(",", "").strip()
    return float(amount_text)


def taka(amount):
    return f"৳ {amount:,.2f}"


def read_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


if __name__ == "__main__":
    print(clean_amount(" ৳ 1,240.50 "))
    print(taka(1240.5))
