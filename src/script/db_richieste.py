import os
import random
import sqlite3
from faker import Faker

fake = Faker('it_IT')

# Cartella di destinazione del file richieste.db
cartella_db = (
    r'G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA'
    r' 21\progetto\src\db'
)
os.makedirs(cartella_db, exist_ok=True)


# Funzione per estrarre una singola colonna direttamente da un database SQLite
def estrai_id_da_db(nome_file_db, nome_tabella, nome_colonna):
  percorso_db = os.path.join(cartella_db, nome_file_db)

  if not os.path.exists(percorso_db):
    raise FileNotFoundError(
        f'Database non trovato: {percorso_db}. Genera prima {nome_file_db}!'
    )

  # Connessione al database
  conn = sqlite3.connect(percorso_db)
  cursor = conn.cursor()

  try:
    cursor.execute(f'SELECT {nome_colonna} FROM {nome_tabella}')
    valori = [riga[0] for riga in cursor.fetchall()]
  except sqlite3.OperationalError as e:
    conn.close()
    raise ValueError(
        f"Errore nella lettura di '{nome_colonna}' da '{nome_tabella}' in"
        f' {nome_file_db}: {e}'
    )

  conn.close()

  if not valori:
    raise ValueError(
        f"Nessun dato trovato nella tabella '{nome_tabella}' di"
        f' {nome_file_db}.'
    )

  return valori


# 1. Estrazione degli ID direttamente dai file clienti.db, fornitori.db e operatori.db
lista_id_clienti = estrai_id_da_db('clienti.db', 'clienti', 'IdCliente')
lista_id_fornitori = estrai_id_da_db(
    'fornitori.db', 'fornitori', 'IdFornitore'
)
lista_id_operatori = estrai_id_da_db(
    'operatori.db', 'operatori', 'IdOperatore'
)

# 2. Creazione del database 'richieste.db' nello stesso percorso
percorso_richieste = os.path.join(cartella_db, 'richieste.db')
conn = sqlite3.connect(percorso_richieste)
cursor = conn.cursor()

# Elimina la tabella se già esiste
cursor.execute('DROP TABLE IF EXISTS richieste')

cursor.execute("""
CREATE TABLE richieste (
    idRichiesta INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente INTEGER NOT NULL,
    fornitore INTEGER NOT NULL,
    operatore INTEGER NOT NULL,
    data_ora DATETIME NOT NULL,
    importo REAL NOT NULL,
    tempo_erogazione TEXT NOT NULL,
    stato_richiesta TEXT NOT NULL
)
""")

stati = ['Completata', 'In lavorazione', 'In attesa', 'Annullata', 'Sospesa']

# 3. Generazione di 600 richieste collegate agli ID
dati_richieste = []
for _ in range(600):
  cliente = random.choice(lista_id_clienti)
  fornitore = random.choice(lista_id_fornitori)
  operatore = random.choice(lista_id_operatori)

#Inserisce gli ordini solo negli orari di apertura 9-13 e 17-20
  data_ora = fake.date_time_between(start_date='-2y', end_date='now')
  ora = random.choice([random.randint(9, 12), random.randint(16, 19)])
  minuto = random.randint(0, 59)
  secondo = random.randint(0, 59)
  data_ora.replace(hour=ora, minute=minuto, second=secondo).strftime('%Y-%m-%d %H:%M:%S')

  importo = round(random.uniform(50.0, 2500.0), 2)
  tempo_erogazione = random.choice([
      f'{random.randint(15, 55)} minuti',
      f'{random.randint(1, 8)} ore',
      f'{random.randint(1, 5)} giorni',
  ])
  stato = random.choice(stati)

  dati_richieste.append((
      cliente,
      fornitore,
      operatore,
      data_ora,
      importo,
      tempo_erogazione,
      stato,
  ))

# 4. Inserimento nel database
cursor.executemany(
    """
INSERT INTO richieste (cliente, fornitore, operatore, data_ora, importo, tempo_erogazione, stato_richiesta)
VALUES (?, ?, ?, ?, ?, ?, ?)
""",
    dati_richieste,
)

conn.commit()
conn.close()

print(f'Database creato con successo con 600 righe in: {percorso_richieste}')