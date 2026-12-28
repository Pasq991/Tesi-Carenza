import csv
import os
import sqlite3

# directory dove si trovano i database da convertire
base_dir = (
    r"G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA"
    r" 21\progetto\src\db"
)

# directory di destinazione dei file convertiti
output_dir = os.path.join(r"G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA"
    r" 21\progetto\src", "csv")
os.makedirs(output_dir, exist_ok=True)

nomi_file = ["clienti", "fornitori", "operatori", "richieste"]

for nome in nomi_file:
  db_path = os.path.join(base_dir, f"{nome}.db")

  if not os.path.exists(db_path):
    print(f"ATTENZIONE: File non trovato -> {db_path}")
    continue

  conn = sqlite3.connect(db_path)
  cursor = conn.cursor()

  # Controlla tutte le tabelle presenti nel db
  cursor.execute(
      "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name"
      " NOT LIKE 'sqlite_%';"
  )
  tabelle_presenti = [riga[0] for riga in cursor.fetchall()]

  # Sceglie la tabella che ha lo stesso nome del file (es. 'clienti' dentro 'clienti.db')
  # Se non esiste con quel nome esatto, prende la prima tabella disponibile
  if nome in tabelle_presenti:
    tabella_da_esportare = nome
  elif tabelle_presenti:
    tabella_da_esportare = tabelle_presenti[0]
    print(
        f"Nota: in {nome}.db non c'è la tabella '{nome}', esporto"
        f" '{tabella_da_esportare}' (altre presenti: {tabelle_presenti})"
    )
  else:
    print(f"Nessuna tabella trovata in {nome}.db")
    conn.close()
    continue

  cursor.execute(f"SELECT * FROM {tabella_da_esportare}")
  righe = cursor.fetchall()
  colonne = [descrizione[0] for descrizione in cursor.description]

  print(f"[{nome}.csv] Colonne esportate: {colonne}")

  file_csv = os.path.join(output_dir, f"{nome}.csv")

  with open(file_csv, mode="w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(colonne)
    writer.writerows(righe)

  print(f"Creato: {file_csv}\n")
  conn.close()

print("Operazione completata! Esportati tutti e 4 i file.")