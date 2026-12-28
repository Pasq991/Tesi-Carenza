import os
import sqlite3
from faker import Faker

# Inizializza Faker in italiano
fake = Faker('it_IT')

# Cartella di destinazione del file clienti.db
cartella_db = (
    r'G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA'
    r' 21\progetto\src\db'
)
os.makedirs(cartella_db, exist_ok=True)  # Se la cartella non esiste, viene creata

# Unisci il percorso della cartella con il nome del file
percorso_db = os.path.join(cartella_db, 'clienti.db')

# Connessione al database
conn = sqlite3.connect(percorso_db)
cursor = conn.cursor()

# Creazione tabella 'clienti'
cursor.execute("""
    CREATE TABLE IF NOT EXISTS clienti (
        IdCliente INTEGER PRIMARY KEY AUTOINCREMENT,
        Nome TEXT NOT NULL,
        Cognome TEXT NOT NULL,
        Zona TEXT NOT NULL,
        DataIscrizione DATE NOT NULL
    )
""")

# Generazione di 600 record
dati_clienti = []
for _ in range(600):
    nome = fake.first_name()
    cognome = fake.last_name()
    zona = fake.random_element(elements=(
        'Abruzzo', 'Basilicata', 'Calabria', 'Campania', 'Emilia-Romagna',
        'Friuli-Venezia Giulia', 'Lazio', 'Liguria', 'Lombardia', 'Marche',
        'Molise', 'Piemonte', 'Puglia', 'Sardegna', 'Sicilia', 'Toscana',
        'Trentino-Alto Adige', 'Umbria', "Valle d'Aosta", 'Veneto'
    ))
    data_iscrizione = fake.date_between(
        start_date='-4y', end_date='today'
    ).isoformat()
    dati_clienti.append((nome, cognome, zona, data_iscrizione))

# Inserimento dei dati nel database
cursor.executemany(
    """
    INSERT INTO clienti (Nome, Cognome, Zona, DataIscrizione)
    VALUES (?, ?, ?, ?)
    """,
    dati_clienti,
)

# Salvataggio e chiusura
conn.commit()
conn.close()

print(f"Database creato con successo con 600 righe in: {percorso_db}")