import os
import random
import sqlite3
from faker import Faker

# Inizializza Faker in italiano
fake = Faker('it_IT')

# Cartella di destinazione del file fornitori.db
cartella_db = (
    r'G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA'
    r' 21\progetto\src\db'
)
os.makedirs(cartella_db, exist_ok=True)
percorso_db = os.path.join(cartella_db, 'fornitori.db')

# Connessione al database
conn = sqlite3.connect(percorso_db)
cursor = conn.cursor()

# Elimina la tabella se già esiste
cursor.execute('DROP TABLE IF EXISTS fornitori')

# Creazione tabella 'fornitori'
cursor.execute("""
CREATE TABLE fornitori (
    IdFornitore INTEGER PRIMARY KEY AUTOINCREMENT,
    NomeAzienda TEXT NOT NULL,
    CategoriaServizio TEXT NOT NULL,
    Zona TEXT NOT NULL
)
""")

# Lista di categorie di servizio realistiche
categorie = [
    'Logistica e Trasporti',
    'Consulenza IT e Software',
    'Forniture Ufficio',
    'Manutenzione e Pulizie',
    'Marketing e Comunicazione',
    'Servizi Legali e Contabili',
    'Produzione e Materie Prime',
    'Sicurezza e Vigilanza',
    'Energia e Telecomunicazioni',
    'Catering e Ristorazione',
]

# Generazione di 600 record
dati_fornitori = []
for _ in range(600):
  nome_azienda = fake.company()
  categoria = random.choice(categorie)
  zona = fake.random_element(elements=(
          'Abruzzo', 'Basilicata', 'Calabria', 'Campania', 'Emilia-Romagna',
          'Friuli-Venezia Giulia', 'Lazio', 'Liguria', 'Lombardia', 'Marche',
          'Molise', 'Piemonte', 'Puglia', 'Sardegna', 'Sicilia', 'Toscana',
          'Trentino-Alto Adige', 'Umbria', "Valle d'Aosta", 'Veneto'
      ))

  dati_fornitori.append((nome_azienda, categoria, zona))

# Inserimento dei dati nel database
cursor.executemany(
    """
INSERT INTO fornitori (NomeAzienda, CategoriaServizio, Zona)
VALUES (?, ?, ?)
""",
    dati_fornitori,
)

# Salvataggio e chiusura
conn.commit()
conn.close()

print(f'Database creato con successo con 600 righe in: {percorso_db}')