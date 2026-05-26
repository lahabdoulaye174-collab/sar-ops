import pyodbc

SERVER = "SAR-IP21-V12"
TAG = "10FI027B"
CONN_STRING = f"DRIVER={{AspenTech SQLplus}};HOST={SERVER}"

conn = pyodbc.connect(CONN_STRING)
cursor = conn.cursor()

print("=== Noms des colonnes HISTORY ===")
cursor.execute(f"SELECT * FROM HISTORY WHERE NAME = '{TAG}'")
cols = [desc[0] for desc in cursor.description]
print(cols)
row = cursor.fetchone()
for i, (col, val) in enumerate(zip(cols, row)):
    print(f"  col[{i}] {col} = {val}")

print("\n=== Métadonnées du tag ===")
meta_fields = [
    "IP_DESCRIPTION",
    "IP_ENG_UNITS", 
    "IP_HIGH_LIMIT",
    "IP_LOW_LIMIT",
    "IP_INPUT_VALUE",
    "IP_INPUT_TIME",
    "IP_TREND_VALUE",
]
for field in meta_fields:
    try:
        cursor.execute(f'SELECT {field} FROM "{TAG}"')
        val = cursor.fetchone()
        print(f"✅ {field} = {val[0] if val else None}")
    except Exception as e:
        print(f"❌ {field} → {e}")

print("\n=== Liste des tags disponibles ===")
try:
    cursor.execute("SELECT NAME, IP_DESCRIPTION FROM ATCAI")
    rows = cursor.fetchmany(20)
    for r in rows:
        print(f"  {r}")
except Exception as e:
    print(f"❌ ATCAI → {e}")

conn.close()