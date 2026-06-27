import pandas as pd
import os

path = r"C:\Scripts\bizpulse\data\superstore.csv"

print(f"File exists: {os.path.exists(path)}")
print(f"File size: {os.path.getsize(path)} bytes")

df = pd.read_csv(path, encoding='latin1')
print(f"✅ Success! Read {len(df)} rows")