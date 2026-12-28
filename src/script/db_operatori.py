import os
import random
import sqlite3
from faker import Faker

# Inizializza Faker in italiano
fake = Faker('it_IT')

# Cartella di destinazione del file operatori.db
cartella_db = (
    r'G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA'
    r' 21\progetto\src\db'
)
os.makedirs(cartella_db, exist_ok=True)
percorso_db = os.path.join(cartella_db, 'operatori.db')

# Connessione al database
conn = sqlite3.connect(percorso_db)
cursor = conn.cursor()

# Elimina la tabella se già esiste
cursor.execute('DROP TABLE IF EXISTS operatori')

# Creazione tabella 'operatori'
cursor.execute("""
CREATE TABLE operatori (
    IdOperatore INTEGER PRIMARY KEY AUTOINCREMENT,
    Nome TEXT NOT NULL,
    Cognome TEXT NOT NULL,
    Ruolo TEXT NOT NULL,
    Zona TEXT NOT NULL
)
""")

# Lista di ruoli realistici per gli operatori
ruoli = [
    'Operatore Logistico',
    'Tecnico Manutentore',
    'Assistente Clienti',
    'Coordinatore Operativo',
    'Specialista IT',
    'Addetto Consegne',
    'Supervisore di Zona',
    'Consulente Commerciale',
]

# Generazione di 600 record
dati_operatori = []
for _ in range(600):
  nome = fake.first_name()
  cognome = fake.last_name()
  ruolo = random.choice(ruoli)
  zona = fake.random_element(elements=(
            'Abruzzo', 'Basilicata', 'Calabria', 'Campania', 'Emilia-Romagna',
            'Friuli-Venezia Giulia', 'Lazio', 'Liguria', 'Lombardia', 'Marche',
            'Molise', 'Piemonte', 'Puglia', 'Sardegna', 'Sicilia', 'Toscana',
            'Trentino-Alto Adige', 'Umbria', "Valle d'Aosta", 'Veneto'
        ))

  dati_operatori.append((nome, cognome, ruolo, zona))

# Inserimento dei dati nel database
cursor.executemany(
    """
INSERT INTO operatori (Nome, Cognome, Ruolo, Zona)
VALUES (?, ?, ?, ?)
""",
    dati_operatori,
)

# Salvataggio e chiusura
conn.commit()
conn.close()

print(f'Database creato con successo con 600 righe in: {percorso_db}')