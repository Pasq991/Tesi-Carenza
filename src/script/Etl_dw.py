import csv
from datetime import datetime
import os
import re
import sqlite3

# ==========================================
# 1. CONFIGURAZIONE PERCORSI
# ==========================================
BASE_DIR = r"G:\Altri computer\ULTIMO BACKUP\Desktop\UNIPEGASO\TESI TRACCIA 21\progetto\src"
CARTELLA_CSV = os.path.join(BASE_DIR, "csv")
CARTELLA_DW = os.path.join(BASE_DIR, "dw")
PERCORSO_DW = os.path.join(CARTELLA_DW, "datawarehouse.db")

os.makedirs(CARTELLA_DW, exist_ok=True)


# ==========================================
# FUNZIONI DI SUPPORTO E PULIZIA
# ==========================================
def leggi_csv(nome_file: str) -> list[dict]:
    percorso = os.path.join(CARTELLA_CSV, nome_file)
    if not os.path.exists(percorso):
        raise FileNotFoundError(f"File CSV non trovato: {percorso}")

    with open(percorso, mode="r", encoding="utf-8-sig", newline="") as f:
        campione = f.read(2048)
        f.seek(0)
        try:
            dialetto = csv.Sniffer().sniff(campione, delimiters=",;")
        except csv.Error:
            csv.register_dialect("fallback", delimiter=";")
            dialetto = csv.get_dialect("fallback")

        reader = csv.DictReader(f, dialect=dialetto)
        righe = []
        for row in reader:
            if not any(row.values()):
                continue
            righe.append({
                k.strip(): (v.strip() if v is not None else "")
                for k, v in row.items()
                if k
            })
    return righe


def converti_tempo_in_minuti(testo_tempo: str) -> int:
    if not testo_tempo:
        return 0

    testo_lower = testo_tempo.lower()
    minuti_totali = 0

    giorni = re.search(r"(\d+)\s*giorn", testo_lower)
    ore = re.search(r"(\d+)\s*or[ae]", testo_lower)
    minuti = re.search(r"(\d+)\s*min", testo_lower)

    if giorni:
        minuti_totali += int(giorni.group(1)) * 1440
    if ore:
        minuti_totali += int(ore.group(1)) * 60
    if minuti:
        minuti_totali += int(minuti.group(1))

    if minuti_totali == 0:
        solo_num = re.search(r"(\d+)", testo_lower)
        if solo_num:
            return int(solo_num.group(1))

    return minuti_totali


def pulisci_importo(valore_str: str) -> float:
    if not valore_str:
        return 0.0
    pulito = valore_str.replace("€", "").replace(",", ".").strip()
    try:
        return float(pulito)
    except ValueError:
        return 0.0


# ==========================================
# FASE 1: ESTRAZIONE
# ==========================================
print("1. ESTRAZIONE: Lettura dei file CSV in corso...")
raw_clienti = leggi_csv("clienti.csv")
raw_fornitori = leggi_csv("fornitori.csv")
raw_operatori = leggi_csv("operatori.csv")
raw_richieste = leggi_csv("richieste.csv")


# ==========================================
# FASE 2: TRASFORMAZIONE (Pulizia e Deduplicazione)
# ==========================================
print("2. TRASFORMAZIONE: Pulizia dati e costruzione dimensioni...")

dim_clienti_dict = {}
for c in raw_clienti:
    id_c = int(c["IdCliente"])
    nome = c["Nome"].title()
    cognome = c["Cognome"].title()
    nome_completo = f"{nome} {cognome}".strip()
    zona = c["Zona"] or "Non Specificata"
    data_iscr = c["DataIscrizione"]
    dim_clienti_dict[id_c] = (id_c, nome, cognome, nome_completo, zona, data_iscr)

dim_fornitori_dict = {}
for f in raw_fornitori:
    id_f = int(f["IdFornitore"])
    azienda = f["NomeAzienda"]
    categoria = f["CategoriaServizio"] or "Altro"
    zona = f["Zona"] or "Non Specificata"
    dim_fornitori_dict[id_f] = (id_f, azienda, categoria, zona)

dim_operatori_dict = {}
for o in raw_operatori:
    id_o = int(o["IdOperatore"])
    nome = o["Nome"].title()
    cognome = o["Cognome"].title()
    nome_completo = f"{nome} {cognome}".strip()
    ruolo = o["Ruolo"] or "Operatore"
    zona = o["Zona"] or "Non Specificata"
    dim_operatori_dict[id_o] = (id_o, nome, cognome, nome_completo, ruolo, zona)

mesi_it = {
    1: "Gennaio", 2: "Febbraio", 3: "Marzo", 4: "Aprile",
    5: "Maggio", 6: "Giugno", 7: "Luglio", 8: "Agosto",
    9: "Settembre", 10: "Ottobre", 11: "Novembre", 12: "Dicembre",
}
giorni_it = {
    0: "Lunedì", 1: "Martedì", 2: "Mercoledì", 3: "Giovedì",
    4: "Venerdì", 5: "Sabato", 6: "Domenica",
}

dim_tempo_dict = {}
fact_richieste_dict = {}
record_scartati = 0

for r in raw_richieste:
    try:
        id_r = int(r["idRichiesta"])
        id_c = int(r["cliente"])
        id_f = int(r["fornitore"])
        id_o = int(r["operatore"])

        if (
            id_c not in dim_clienti_dict
            or id_f not in dim_fornitori_dict
            or id_o not in dim_operatori_dict
        ):
            record_scartati += 1
            continue

        dt = datetime.strptime(r["data_ora"], "%Y-%m-%d %H:%M:%S")
        id_tempo = int(dt.strftime("%Y%m%d%H"))

        if id_tempo not in dim_tempo_dict:
            trimestre = (dt.month - 1) // 3 + 1
            dim_tempo_dict[id_tempo] = (
                id_tempo,
                dt.strftime("%Y-%m-%d"),
                dt.year,
                f"Q{trimestre}",
                dt.month,
                mesi_it[dt.month],
                dt.day,
                giorni_it[dt.weekday()],
                dt.hour,
            )

        importo = pulisci_importo(r["importo"])
        tempo_testo = r["tempo_erogazione"]
        tempo_minuti = converti_tempo_in_minuti(tempo_testo)
        stato = r["stato_richiesta"].capitalize()

        fact_richieste_dict[id_r] = (
            id_r, id_c, id_f, id_o, id_tempo,
            importo, tempo_minuti, tempo_testo, stato,
        )
    except (ValueError, KeyError) as e:
        record_scartati += 1
        print(f"[ATTENZIONE] Riga scartata in richieste.csv ({r}): {e}")

dim_clienti = list(dim_clienti_dict.values())
dim_fornitori = list(dim_fornitori_dict.values())
dim_operatori = list(dim_operatori_dict.values())
dim_tempo = list(dim_tempo_dict.values())
fact_richieste = list(fact_richieste_dict.values())


# ==========================================
# FASE 3: CARICAMENTO (Caricamento transazionale)
# ==========================================
print(f"3. CARICAMENTO: Creazione Data Warehouse in {PERCORSO_DW}...")

try:
    with sqlite3.connect(PERCORSO_DW) as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON;")

        cursor.executescript("""
            DROP TABLE IF EXISTS Fact_Richieste;
            DROP TABLE IF EXISTS Dim_Clienti;
            DROP TABLE IF EXISTS Dim_Fornitori;
            DROP TABLE IF EXISTS Dim_Operatori;
            DROP TABLE IF EXISTS Dim_Tempo;

            CREATE TABLE Dim_Clienti (
                IdCliente INTEGER PRIMARY KEY,
                Nome TEXT NOT NULL,
                Cognome TEXT NOT NULL,
                NomeCompleto TEXT NOT NULL,
                Zona TEXT NOT NULL,
                DataIscrizione DATE NOT NULL
            );

            CREATE TABLE Dim_Fornitori (
                IdFornitore INTEGER PRIMARY KEY,
                NomeAzienda TEXT NOT NULL,
                CategoriaServizio TEXT NOT NULL,
                Zona TEXT NOT NULL
            );

            CREATE TABLE Dim_Operatori (
                IdOperatore INTEGER PRIMARY KEY,
                Nome TEXT NOT NULL,
                Cognome TEXT NOT NULL,
                NomeCompleto TEXT NOT NULL,
                Ruolo TEXT NOT NULL,
                Zona TEXT NOT NULL
            );

            CREATE TABLE Dim_Tempo (
                IdTempo INTEGER PRIMARY KEY,
                Data DATE NOT NULL,
                Anno INTEGER NOT NULL,
                Trimestre TEXT NOT NULL,
                Mese INTEGER NOT NULL,
                NomeMese TEXT NOT NULL,
                Giorno INTEGER NOT NULL,
                GiornoSettimana TEXT NOT NULL,
                Ora INTEGER NOT NULL
            );

            CREATE TABLE Fact_Richieste (
                IdRichiesta INTEGER PRIMARY KEY,
                IdCliente INTEGER NOT NULL,
                IdFornitore INTEGER NOT NULL,
                IdOperatore INTEGER NOT NULL,
                IdTempo INTEGER NOT NULL,
                Importo REAL NOT NULL,
                TempoErogazioneMinuti INTEGER NOT NULL,
                TempoErogazioneOriginale TEXT NOT NULL,
                StatoRichiesta TEXT NOT NULL,
                FOREIGN KEY (IdCliente) REFERENCES Dim_Clienti(IdCliente),
                FOREIGN KEY (IdFornitore) REFERENCES Dim_Fornitori(IdFornitore),
                FOREIGN KEY (IdOperatore) REFERENCES Dim_Operatori(IdOperatore),
                FOREIGN KEY (IdTempo) REFERENCES Dim_Tempo(IdTempo)
            );
        """)

        cursor.executemany("INSERT INTO Dim_Clienti VALUES (?, ?, ?, ?, ?, ?);", dim_clienti)
        cursor.executemany("INSERT INTO Dim_Fornitori VALUES (?, ?, ?, ?);", dim_fornitori)
        cursor.executemany("INSERT INTO Dim_Operatori VALUES (?, ?, ?, ?, ?, ?);", dim_operatori)
        cursor.executemany("INSERT INTO Dim_Tempo VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);", dim_tempo)
        cursor.executemany("INSERT INTO Fact_Richieste VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);", fact_richieste)

        cursor.executescript("""
            CREATE INDEX idx_fact_cliente ON Fact_Richieste(IdCliente);
            CREATE INDEX idx_fact_fornitore ON Fact_Richieste(IdFornitore);
            CREATE INDEX idx_fact_operatore ON Fact_Richieste(IdOperatore);
            CREATE INDEX idx_fact_tempo ON Fact_Richieste(IdTempo);
        """)

    print("\n--- PROCEDURA ETL COMPLETATA CON SUCCESSO ---")
    print(f"Dim_Clienti caricata:    {len(dim_clienti)} record")
    print(f"Dim_Fornitori caricata:  {len(dim_fornitori)} record")
    print(f"Dim_Operatori caricata:  {len(dim_operatori)} record")
    print(f"Dim_Tempo caricata:      {len(dim_tempo)} record")
    print(f"Fact_Richieste caricata: {len(fact_richieste)} record")
    if record_scartati > 0:
        print(f"Record scartati per anomalie/chiavi mancanti: {record_scartati}")

except sqlite3.Error as err:                                        
    print(f"[ERRORE] Durante il caricamento nel Data warehouse: {err}")