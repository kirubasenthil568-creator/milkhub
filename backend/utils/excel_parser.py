import pandas as pd

def process_excel(file):
    df = pd.read_excel(file)
    users = []

    for _, r in df.iterrows():
        total = r["milk_amount"] - r["feed_amount"]
        users.append((
            r["milk_qty"], r["fat"], r["snf"],
            r["milk_amount"], r["feed_amount"], total,
            r["phone"], r["ID"]
        ))
    return users
