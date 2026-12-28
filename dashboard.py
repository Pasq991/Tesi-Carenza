import os
import sqlite3
import pandas as pd
import streamlit as st
import altair as alt

# ==========================================
# 1. CONFIGURAZIONE PAGINA E DATABASE
# ==========================================
st.set_page_config(
    page_title="Dashboard - Analisi Servizi",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PERCORSO_DW = os.path.join(BASE_DIR, "dw", "datawarehouse.db")

# CARICAMENTO DATI NELLA PAGINA
@st.cache_data
def carica_dati_dw() -> pd.DataFrame:
    if not os.path.exists(PERCORSO_DW):
        return pd.DataFrame()

    query = """
    SELECT 
        f.IdRichiesta,
        f.IdCliente,
        f.Importo,
        f.TempoErogazioneMinuti,
        f.StatoRichiesta,
        c.NomeCompleto AS Cliente,
        c.Zona AS ZonaCliente,
        fo.NomeAzienda AS Fornitore,
        fo.CategoriaServizio,
        o.NomeCompleto AS Operatore,
        t.Data,
        t.Anno,
        t.Trimestre,
        t.NomeMese
    FROM Fact_Richieste f
    JOIN Dim_Clienti c ON f.IdCliente = c.IdCliente
    JOIN Dim_Fornitori fo ON f.IdFornitore = fo.IdFornitore
    JOIN Dim_Operatori o ON f.IdOperatore = o.IdOperatore
    JOIN Dim_Tempo t ON f.IdTempo = t.IdTempo;
    """
    with sqlite3.connect(PERCORSO_DW) as conn:
        df = pd.read_sql_query(query, conn)

    df["Data"] = pd.to_datetime(df["Data"])
    return df


df_raw = carica_dati_dw()

if df_raw.empty:
    st.error(f"Database non trovato o vuoto al percorso: `{PERCORSO_DW}`. Esegui prima lo script ETL.")
    st.stop()

# ==========================================
# 2. SIDEBAR: FILTRI PER PERIODO E ZONA
# ==========================================
st.sidebar.header("Filtri")

# Filtro Periodo
data_min = df_raw["Data"].min().date()
data_max = df_raw["Data"].max().date()

intervallo_date = st.sidebar.date_input(
    "Intervallo",
    value=(data_min, data_max),
    min_value=data_min,
    max_value=data_max,
)

# Filtro Zona
zone_disponibili = sorted(df_raw["ZonaCliente"].unique().tolist())
zone_selezionate = st.sidebar.multiselect(
    "Seleziona Area Geografica",
    options=zone_disponibili,
    default=zone_disponibili,
)

# Filtro Categoria di Servizio (Nuovo)
categorie_disponibili = sorted(df_raw["CategoriaServizio"].unique().tolist())
categorie_selezionate = st.sidebar.multiselect(
    "Seleziona Categoria di Servizio",
    options=categorie_disponibili,
    default=categorie_disponibili,
)

# Applicazione dei filtri
if len(intervallo_date) == 2:
    start_date, end_date = intervallo_date
    mask_data = (df_raw["Data"].dt.date >= start_date) & (df_raw["Data"].dt.date <= end_date)
else:
    mask_data = df_raw["Data"].dt.date == intervallo_date[0]

mask_zona = df_raw["ZonaCliente"].isin(zone_selezionate)
mask_categoria = df_raw["CategoriaServizio"].isin(categorie_selezionate)
df = df_raw[mask_data & mask_zona].copy()

# ==========================================
# 3. INTESTAZIONE E KPI PRINCIPALI
# ==========================================
st.title("📊 Dashboard Analitica")
st.subheader("KPI")

if df.empty:
    st.warning("Nessun dato disponibile per i filtri selezionati. Prova ad ampliare il periodo o le zone.")
    st.stop()

# Calcolo KPI
totale_richieste = len(df)
stati_gestiti = {"completata", "completato", "evasa", "evaso", "chiusa", "chiuso"}
richieste_gestite = df[df["StatoRichiesta"].str.lower().isin(stati_gestiti)].shape[0]
incassi_totali = df["Importo"].sum()
tempo_medio_min = df["TempoErogazioneMinuti"].mean()

# Calcolo Retention (Clienti con > 1 richiesta nel periodo/zona filtrati)
richieste_per_cliente = df.groupby("IdCliente")["IdRichiesta"].count()
clienti_attivi = len(richieste_per_cliente)
clienti_ricorrenti = (richieste_per_cliente > 1).sum()
quota_ricorrenti = (clienti_ricorrenti / clienti_attivi * 100) if clienti_attivi > 0 else 0.0

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    label="Richieste Totali Gestite",
    value=f"{richieste_gestite:,}".replace(",", "."),
    delta=f"su {totale_richieste} totali",
    delta_color="off",
)
col2.metric(
    label="Incassi Totali",
    value=f"€ {incassi_totali:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
)
col3.metric(
    label="Tempo Medio Erogazione",
    value=f"{tempo_medio_min:.1f} min",
    delta=f"{tempo_medio_min / 60:.1f} ore",
    delta_color="off",
)
col4.metric(
    label="Clienti Ricorrenti",
    value=f"{quota_ricorrenti:.1f}%",
    delta=f"{clienti_ricorrenti} su {clienti_attivi} clienti",
    delta_color="off",
)

st.divider()

# ==========================================
# 4. ANALISI DI BASE E GRAFICI
# ==========================================
col_sx1, col_dx1 = st.columns(2)
ALTEZZA_GRAFICI = 320

with col_sx1:
    st.subheader("Andamento Richieste nel Tempo")
    mesi_it = {
        1: "Gennaio", 2: "Febbraio", 3: "Marzo", 4: "Aprile",
        5: "Maggio", 6: "Giugno", 7: "Luglio", 8: "Agosto",
        9: "Settembre", 10: "Ottobre", 11: "Novembre", 12: "Dicembre"
    }
    df_trend = (
        df.groupby(df["Data"].dt.to_period("M"))["IdRichiesta"]
        .count()
        .reset_index()
    )
    df_trend["Mese"] = df_trend["Data"].apply(
        lambda x: f"{mesi_it[x.month]} {x.year}"
    )
    df_trend = df_trend.rename(columns={"IdRichiesta": "Numero Richieste"})
    
    chart_trend = (
        alt.Chart(df_trend)
        .mark_line(color="#2ca02c", point=True)
        .encode(
            x=alt.X("Mese:N", sort=None, title="Mese"),
            y=alt.Y("Numero Richieste:Q", title="Numero Richieste")
        )
        .properties(height=ALTEZZA_GRAFICI)
    )
    st.altair_chart(chart_trend, width="stretch")
    

with col_dx1:
    st.subheader("Top 5 Fornitori per Incassi")
    
    df_top_fornitori = (
        df.groupby("Fornitore", as_index=False)["Importo"]
        .sum()
        .rename(columns={"Importo": "Incassi"})
        .sort_values(by="Incassi", ascending=False)
        .head(5)
    )
    
    chart_fornitori = (
        alt.Chart(df_top_fornitori)
        .mark_bar(color="#1f77b4")
        .encode(
            x=alt.X("Incassi:Q", title="Incassi Totali (€)"),
            y=alt.Y(
                "Fornitore:N", 
                sort="-x", 
                title="Fornitore",
                axis=alt.Axis(labelLimit=200)  # Evita che i nomi lunghi vengano troncati con "..."
            ),
            tooltip=[
                alt.Tooltip("Fornitore:N", title="Fornitore"),
                alt.Tooltip("Incassi:Q", title="Incassi (€)", format=",.2f")
            ]
        )
        .properties(height=ALTEZZA_GRAFICI)
    )
    st.altair_chart(chart_fornitori, width="stretch")

col_sx2, col_dx2 = st.columns(2)

with col_sx2:
    st.subheader("Distribuzione Richieste per Zona")
    
    df_zone = (
        df.groupby("ZonaCliente", as_index=False)["IdRichiesta"]
        .count()
        .rename(columns={"IdRichiesta": "Numero Richieste"})
        .sort_values(by="Numero Richieste", ascending=False)
    )
    
    chart_zone = (
        alt.Chart(df_zone)
        .mark_bar(color="#ff7f0e")
        .encode(
            x=alt.X(
                "ZonaCliente:N",
                sort="-y",
                title="Regioni",
                axis=alt.Axis(labels=False, ticks=False)  # Nasconde i nomi delle regioni e le tacche
            ),
            y=alt.Y("Numero Richieste:Q", title="Numero Richieste"),
            tooltip=[
                alt.Tooltip("ZonaCliente:N", title="Regione"),
                alt.Tooltip("Numero Richieste:Q", title="Richieste")
            ]
        )
        .properties(height=ALTEZZA_GRAFICI)
    )
    st.altair_chart(chart_zone, width="stretch")

with col_dx2:
    if len(categorie_selezionate) == 1:
        categoria_attiva = categorie_selezionate[0]
        st.subheader(f"Top 10 Fornitori in: {categoria_attiva}")
        
        df_dettaglio = (
            df[df["CategoriaServizio"] == categoria_attiva]
            .groupby("Fornitore", as_index=False)["IdRichiesta"]
            .count()
            .rename(columns={"IdRichiesta": "Numero Richieste"})
            .sort_values(by="Numero Richieste", ascending=False)
            .head(10)
        )
        colonna_y = "Fornitore"
        titolo_y = "Fornitore"
        chart_key = f"chart_fornitori_{categoria_attiva}"
    else:
        st.subheader("Richieste per Categoria di Servizio")
        
        # Filtriamo esplicitamente il DataFrame sulle categorie selezionate
        df_filtrato = df[df["CategoriaServizio"].isin(categorie_selezionate)] if categorie_selezionate else df
        
        df_dettaglio = (
            df_filtrato.groupby("CategoriaServizio", as_index=False)["IdRichiesta"]
            .count()
            .rename(columns={"IdRichiesta": "Numero Richieste"})
            .sort_values(by="Numero Richieste", ascending=False)
        )
        colonna_y = "CategoriaServizio"
        titolo_y = "Categoria"
        # Chiave dinamica legata alle categorie selezionate per forzare l'aggiornamento
        chart_key = f"chart_categorie_{'_'.join(sorted(categorie_selezionate))}"

    chart_categorie = (
        alt.Chart(df_dettaglio)
        .mark_bar(color="#9467bd")
        .encode(
            x=alt.X("Numero Richieste:Q", title="Numero Richieste"),
            y=alt.Y(
                f"{colonna_y}:N",
                sort="-x",
                title=titolo_y,
                axis=alt.Axis(labels=False, ticks=False)
            ),
            tooltip=[
                alt.Tooltip(f"{colonna_y}:N", title=titolo_y),
                alt.Tooltip("Numero Richieste:Q", title="Richieste")
            ]
        )
        .properties(height=ALTEZZA_GRAFICI)
    )
    
    st.altair_chart(chart_categorie, width="stretch", key=chart_key)


#st.subheader("Dettaglio Prestazioni per Categoria e Fornitore")
#df_fornitori = (
#    df.groupby(["CategoriaServizio", "Fornitore"], as_index=False)
#    .agg(
#        Richieste=("IdRichiesta", "count"),
#        Tempo_Medio_Min=("TempoErogazioneMinuti", "mean"),
#        Incassi_Euro=("Importo", "sum"),
#    )
#    .sort_values(by="Incassi_Euro", ascending=False)
#)
#df_fornitori["Tempo_Medio_Min"] = df_fornitori["Tempo_Medio_Min"].round(1)
#df_fornitori["Incassi_Euro"] = df_fornitori["Incassi_Euro"].round(2)

#st.dataframe(df_fornitori, width="stretch", hide_index=True)

